from prep import *
import ast
import numpy as np
import pandas as pd
P=Path('../MatrixV17_20261229')
D=Path('resultado')
D.mkdir(exist_ok=True)
U=['con','sin']
def name(mask):
    if mask<0:return 'V14-E'
    if mask==0:return 'V17'
    return '+'.join('H'+str(i+1) for i in range(4) if mask&(1<<i))
def usd(t):return float(t.replace('$','').replace(',',''))
def check():
    r=js('V18.id.json');q=js('V18.qc.json');rt=q['runtimeStatistics']
    assert sha('PROTOCOLO.md')==r['protocol']=='acaaf31ef5e664a1d13374464e28ce1b1d23b145c37761c74973a676a7f61e06'
    assert r['sha256']==sha('V18.py') and all(sha(k)==v for k,v in r['modules'].items())
    assert all(q[k]==r[k] for k in ['projectId','backtestId']) and q['completed'] and q['status']=='Completed.' and q['progress']==1
    assert all(int(rt[k])==0 for k in ['Remaining','invalid','missing','no_universe','stale_universe'])
    assert rt['LastDay']=='2026-12-28' and rt['YearDays']=='251,250,252,250,248' and int(rt['signals'])==1174
    for k in '01':
        f=f'V18.{k}.datos'
        assert len(read(f))==int(rt['size'+k]) and sha(f).startswith(rt.get('traceid'+k) or read(f'V18.{k}.sha256'))
    assert sha(P/'V17.0.datos')=='69066938f251db0491321e5d4268485bb9d252357ca3b18e074bfa36c78b3bcd'
    print('QC',q['projectId'],q['backtestId'],rt['signals'],rt['YearDays'])
    return q,rt

def fills(data,q,rt):
    rows=data[(data.uni=='con')&(data.maskid==15)]
    z={(t.i,t.ticker):t for t in rows.itertuples()}
    orders=js('V18.orders.json')
    assert len(orders)==len({o['id'] for o in orders})==int(q['statistics']['Total Orders'])==len(z)*2==2*len(rows)
    assert len(orders)==-usd(rt['Fees'])
    pos={};cash=10000;seen=set();peak=0
    for o in orders:
        e=o['events'][-1]
        assert e['status']=='filled' and sum(t['fillQuantity']!=0 for t in o['events'])==1
        side,i,k=o['tag'].split('|');i=int(i);assert k in ('ATM','ITM')
        t=pd.Timestamp(e['time'],unit='s',tz='UTC').tz_convert('America/New_York')
        sym=o['symbol']['value'];ticker=sym[:-15].strip()
        key=(i,ticker)
        if key not in z and ticker=='META':key=(i,'FB')
        x=z[key]
        assert t==pd.Timestamp(o['time']) and str(t.date())==x.dia
        assert sym[-15:-9]==t.strftime('%y%m%d') and int(sym[-8:])==x.strike and sym[-9]==x.tipo[0].upper()
        if side=='E':
            assert key not in seen and len(pos)<2
            pos[key]=sym;seen.add(key);qty=1;minute=x.entrada;px=x.prima
            peak=max(peak,len(pos))
        else:
            assert side=='X' and pos.pop(key)==sym
            qty=-1;minute=x.fin;px=x.sale
        assert t.hour*60+t.minute==minute
        assert o['type']==0 and o['quantity']==e['fillQuantity']==qty and e['orderFeeAmount']==1
        quote=o['orderSubmissionData']
        assert 0<quote['bidPrice']<=quote['askPrice']
        assert abs(e['fillPrice']-quote['askPrice' if qty==1 else 'bidPrice'])<1e-7 and abs(100*e['fillPrice']-px)<1.e-5
        cash-=qty*px+1
        assert cash>=0
    assert set(z)==seen and not pos and usd(rt['Holdings'])==0
    assert cash==usd(rt['Equity'])==usd(q['statistics']['End Equity'])==10000+rows.neto.sum()
    print('Órdenes conciliadas',len(orders),'saldo nativo',cash,'comisiones',rt['Fees'],'max contratos',peak)

def read_traces():
    tape=sum([ast.literal_eval(read(f'mf_signals_{y}.py').split('=',1)[1]) for y in range(2022,2027)],[])
    assert len(tape)==1174
    orig=read(P/'V17.0.datos').split('|')
    obs=[];data=[{},{}];diffs=[]
    for rank in range(2):
        lines=read(f'V18.{rank}.datos').split('|')
        print('Puesto',rank+1,len(lines))
        if not rank:assert len(lines)==len(orig)==288
        ids=[]
        for idx,z in enumerate(lines):
            h,a,b=z.split('/')
            fields=h.split(',')
            if not rank:
                old,A,B,*_=orig[idx].split('/')
                if [fields[:7],a,b]!=[old.split(',')[:7],A,B]:diffs.append([z,orig[idx]])
            t=fields.pop(1)
            i,d,tag,strike,e,alarm,align,r4,r15,spy,up,dn=map(int,fields)
            ids.append(i)
            if rank:assert i in data[0] and t!=data[0][i]['ticker']
            assert spy in (-1,0,1,9) and r4 in (-1,0,1,9) and r15 in (-1,0,1,9)
            assert (spy==9 and up==dn==-1) or (0<=up<=11 and 0<=dn<=11 and up+dn<=11)
            limit=tape[i][5];start=632 if tag else 638
            o=dict(i=i,dia=tape[i][0],ticker=t,d=d,tipo='call' if d>0 else 'put',strike=strike,rankid=rank+1,tag=tag,E=e,alerta=alarm,alineada=align,r4=r4,r15=r15,spy=spy,suben=up,bajan=dn,cap=limit,entrada=start)
            val=a if tag else b if e==1 and a!='-' else '-'
            o['estado']='ok' if val!='-' else ('revalidacion32' if a=='-' else 'sinE' if e!=1 else 'revalidacion38')
            if val!='-':
                p,x,w,end,lag=map(int,val.split(','))
                assert min(p,x)>0 and p<=limit+1e-8 and start<end-lag<=692 and min(w,lag)>=0
                o.update(prima=p,sale=x,ancho=w,fin=end,demora=lag,neto=x-p-2,estres=x-p-4-w/2)
            obs.append(o);data[rank][i]=o
        assert ids==sorted(set(ids))
    if diffs:print('No coinciden',len(diffs),diffs[:1])
    assert not diffs
    pd.DataFrame(obs).to_csv(D/'oportunidades.csv',index=False)
    return data,tape
def eligible(t,m):
    if t['estado']!='ok':return False
    if m<0:return True
    call=t['d']>0
    veto=t['alerta'] and call and t['tag']
    if veto and (not (m&1) or not t['alineada']):return False
    if m&2 and (t['r4'],t['r15'])==((-1,-1) if call else (1,1)):return False
    if m&4 and ((call and t['spy']==-1 and t['bajan']>=6) or (not call and t['spy']==1 and t['suben']>=6)):return False
    return True
def book(q,rt):
    (prime,second),tape=read_traces()
    trades=[];pairs=[]
    for j,uni in enumerate(U):
        for m in range(-1,16):
            keys=dict(uni=uni,maskid=m,metodo=name(m))
            pnls=[]
            for i,v in prime.items():
                if (j and v['ticker']=='NVDA') or not eligible(v,m):continue
                trades.append(dict(**keys,**v));pnls.append(v['neto'])
                if m<8:continue
                t=second.get(i)
                if not t:reason='sin_ranking'
                elif j and t['ticker']=='NVDA':reason='exNVDA'
                elif t['estado']!='ok':reason=t['estado']
                elif not eligible(t,m):reason='veto'
                elif v['entrada']!=t['entrada']:reason='hora'
                elif t['prima']+v['prima']>v['cap']+1e-8:reason='cap'
                else:
                    reason='ok'
                    trades.append(dict(**keys,**t));pnls.append(t['neto'])
                pairs.append(dict(**keys,i=i,dia=v['dia'],primero=v['ticker'],candidato=t['ticker'] if t else '',razon=reason,neto1=v['neto'],neto2=t['neto'] if reason=='ok' else None,mismo_sentido=int(t['d']==v['d']) if t else None))
            k=m+1
            r=rt[f'm{j}{k//4}'].split(';')[k%4].split(',')
            assert list(map(int,r))==[len(pnls),sum(pnls),min(pnls,default=0)],(m,j,r,len(pnls),sum(pnls))
    data=pd.DataFrame(trades)
    assert not data.duplicated(['uni','maskid','dia','ticker']).any()
    data.to_csv(D/'operaciones.csv',index=False)
    pd.DataFrame(pairs).to_csv(D/'pares.csv',index=False)
    fills(data,q,rt)
    return data,tape
def evaluate(data,tape):
    days=[v[0] for v in tape]
    assert days==sorted(set(days))
    rows=[];daily={};sets={};pieces=[];attribution=[];ann=[];marg=[];boot={}
    for (uni,m),t in data.groupby(['uni','maskid'],sort=False):
        keys=dict(uni=uni,maskid=m,metodo=name(m))
        t=t.copy()
        t['minutos']=t.fin-t.entrada
        g=t.groupby('dia',sort=True)
        assert (g.prima.sum()<=g.cap.first()+1e-8).all() and g.size().max()<=2
        daily[uni,m]=v=g[['neto','estres','prima']].sum().reindex(days,fill_value=0)
        pieces.append(v.assign(**keys).rename_axis('dia').reset_index())
        nav=np.r_[10000,10000+v.neto.cumsum()]
        assert np.all(nav[:-1]>v.prima+2)
        peak=np.maximum.accumulate(nav)
        byid=t.set_index(['dia','ticker']).neto
        sets[uni,m]=byid
        for ref in [-1,0]:
            if ref>m:continue
            old=sets[uni,ref];ix=old.index.difference(byid.index)
            dropped=old.loc[ix];added=byid.loc[byid.index.difference(old.index)]
            common=old.index.intersection(byid.index)
            assert (old.loc[common]==byid.loc[common]).all()
            assert byid.sum()-old.sum()==added.sum()-dropped.sum()
            attribution.append(dict(**keys,vs=name(ref),omitidas=len(dropped),sacrificadas=(dropped>0).sum(),gana_omitido=dropped[dropped>0].sum(),evitadas=(dropped<0).sum(),ahorro=-dropped[dropped<0].sum(),nuevas=len(added),nuevas_ganan=(added>0).sum(),neto_nuevas=added.sum(),delta=added.sum()-dropped.sum()))
        if m>=1:
            for metric in ('neto','estres'):
                x=v[metric]-daily[uni,0][metric]
                boot[uni,m,metric]=x.groupby(pd.to_datetime(x.index).to_period('M')).sum().reindex(pd.period_range('2022-01','2026-12',freq='M'),fill_value=0).to_numpy()
        for yr,a in v.groupby(v.index.str[:4]):
            ann.append(dict(**keys,year=yr,n=len(t[t.dia.str.startswith(yr)]),neto=a.neto.sum(),estres=a.estres.sum()))
        p=t[t.rankid==2]
        rows.append(dict(**keys,n=len(t),dias=len(g),gana=(t.neto>0).sum(),neto=t.neto.sum(),estres=t.estres.sum(),peor=t.neto.min(),peor_dia=v.neto.min(),fecha_peor_dia=v.neto.idxmin(),dd=min(nav-peak),dd_pct=round(100*min(nav/peak-1),4),adicionales=len(p),neto_segundas=p.neto.sum(),perdidas_dobles=int(((g.size()==2)&(g.neto.max()<0)).sum()),prima_max=v.prima.max(),prima_total=v.prima.sum(),minutos=t.minutos.sum(),comisiones=2*len(t),retrasos=(t.demora>0).sum(),falta4=(t.r4==9).sum(),falta_reg=(t.spy==9).sum()))
    for u in U:
        for h in range(4):
            for m in range(16):
                if m&(1<<h):continue
                b=m+(1<<h)
                diff=daily[u,b]-daily[u,m]
                d=sets[u,b].sum()-sets[u,m].sum()
                assert diff.neto.sum()==d
                marg.append(dict(uni=u,regla='H'+str(1+h),referencia=name(m),candidato=name(b),n=len(sets[u,b])-len(sets[u,m]),delta=d,delta_estres=diff.estres.sum(),sin_mejor=d-diff.neto.max(),sin_mejor_estres=diff.estres.sum()-diff.estres.max()))
    rng=np.random.default_rng(172912)
    w=rng.multinomial(60,[1/60]*60,50000)
    a=np.array(list(boot.values())).T
    bs=w@a
    sd=bs.std(axis=0,ddof=1)
    keep=sd>1e-7
    crit=np.quantile(np.max(np.abs((bs[:,keep]-a.sum(axis=0)[keep])/sd[keep]),axis=1),.95) if keep.any() else float('nan')
    ci=[]
    for j,((u,m,k),vals) in enumerate(boot.items()):
        l,h=np.quantile(bs[:,j],[.025,.975])
        err=crit*sd[j] if keep[j] else float('nan')
        d=daily[u,m][k]-daily[u,0][k]
        ci.append(dict(uni=u,maskid=m,metodo=name(m),variable=k,total=vals.sum(),sin_mejor=vals.sum()-d.max(),meses_cambio=(vals!=0).sum(),ic025=l,ic975=h,sim_inf=vals.sum()-err,sim_sup=vals.sum()+err))
    df=pd.DataFrame(rows)
    for k,lab in [('V14-E','14'),('V17','17')]:
        tmp=pd.DataFrame([o for o in attribution if o['vs']==k])[['uni','maskid','sacrificadas','delta']].rename(columns={'sacrificadas':'sacr'+lab,'delta':'vs'+lab})
        df=df.merge(tmp,how='left',on=['uni','maskid'])
    prior=pd.read_csv(P/'resultado/resumen.csv')
    for u,grp in zip(U,['all','ex']):
        for m,old in [(-1,'V14-E'),(0,'Cancelar')]:
            x=prior[(prior.lista=='ORI')&(prior.universo==grp)&(prior.metodo==old)].iloc[0]
            y=df[(df.uni==u)&(df.maskid==m)].iloc[0]
            for k in ['n','neto','peor','dd','estres','gana']:assert x[k]==y[k],(k,x[k],y[k])
    for k,v in dict(resumen=df,atribucion=attribution,anual=ann,diario=pd.concat(pieces),marginal=marg,intervalos=ci).items():pd.DataFrame(v).to_csv(D/(k+'.csv'),index=False)
    print('Verificadas',len(rows),'carteras y',len(marg),'comparaciones marginales. Máximo estandarizado',crit)
    print(df[df.maskid.isin([-1,0,1,2,4,8,15])][['uni','metodo','n','neto','vs14','vs17','estres','peor','peor_dia','dd','sacr14','sacr17']].to_string(index=False))

if __name__=='__main__':
    q,rt=check()
    evaluate(*book(q,rt))

