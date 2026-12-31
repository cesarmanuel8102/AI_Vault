from prep import *
import numpy as np,pandas as pd,ast
P=Path('../MatrixV18_20261229')
D=Path('resultado');D.mkdir(exist_ok=True)
U=['con','sin']
def name(m):
    if m<0:return 'V17'
    if not m:return 'V18-H4'
    return '+'.join('H'+str(i+1) for i in range(4) if m&(1<<i))
def usd(x):return float(x.replace('$','').replace(',',''))
def check():
    r=js('V19.id.json');q=js('V19.qc.json');rt=q['runtimeStatistics']
    assert sha('PROTOCOLO.md')==r['protocol']=='d88645078df2cf94f656a33f06a46a57576f6aa864890a1a2666c85e54ff2439'
    assert r['sha256']==sha('V19.py') and all(sha(k)==v for k,v in r['modules'].items())
    assert all(q[k]==r[k] for k in ['projectId','backtestId']) and q['completed'] and q['status']=='Completed.' and q['progress']==1
    assert all(int(rt[k])==0 for k in ['Remaining','invalid','missing','no_universe','stale_universe'])
    assert rt['LastDay']=='2026-12-28' and rt['YearDays']=='251,250,252,250,248' and int(rt['signals'])==1174
    assert sha('V19.datos')==read('V19.sha256')
    if rt.get('sig19'): assert rt['sig19']=='t'+str(int(sha('V19.datos')[:12],16))
    for k in '01':assert sha(P/f'V18.{k}.datos')==read(P/f'V18.{k}.sha256')
    print('QC',q['projectId'],q['backtestId'],rt['signals'],rt['YearDays'],rt['pm19'],rt['rankpm'])
    return q,rt
def decode(slot,offset):
    if slot=='-':return
    a,w,deep,score,p,ws,t,lag,*extra=map(int,slot.split(','))
    assert min(a,p)>0 and min(w,ws,lag)>=0 and deep in [0,1]
    assert len(extra) in [0,4]
    if extra:
        p2,w2,t2,lag2=extra
        assert t2>t and t2-lag2==t-lag
    else:p2,w2,t2,lag2=p,ws,t,lag
    return dict(prima=a,deep=deep,score=score,ancho=w,exits=[(p,ws,t+offset,lag),(p2,w2,t2+offset,lag2)])
def oldfmt(v):
    if v is None:return '-'
    p,w,t,lag=v['exits'][0]
    return ','.join(map(str,[v['prima'],p,w+v['ancho'],t,lag]))
def traces():
    tape=sum([ast.literal_eval(read(f'mf_signals_{y}.py').split('=',1)[1]) for y in range(2022,2027)],[])
    assert len(tape)==1174
    old=[read(P/f'V18.{k}.datos').split('|') for k in '01']
    match=[0,0]
    book={};obs=[]
    for line in read('V19.datos').split('|'):
        h,early,late=line.split('/')
        h=h.split(',');t=h.pop(3)
        i,pm,rank,d,tag,K,e,alarm,sector,*cs=map(int,h)
        assert len(cs)==rank and 0<=rank<4
        x=decode(early,120*pm);y=decode(late,120*pm)
        if not pm and rank<2:
            hh,a,b=old[rank][match[rank]].split('/')
            assert hh.split(',')[:7]==list(map(str,[i,t,d,tag,K,e,alarm])) and (oldfmt(x),oldfmt(y))==(a,b),(i,line,hh,a,b)
            match[rank]+=1
        val=x if tag else y if e==1 else None
        reason='ok'
        if val is None:reason='sin_compra'
        elif d==1 and alarm and tag:reason='veto'
        z=dict(i=i,dia=tape[i][0],pm=pm,rankid=rank+1,ticker=t,d=d,tipo='call' if d>0 else 'put',strike=K,sector=sector,tag=tag,confirm=e,alerta=alarm,estado=reason,cap=tape[i][5],entrada=120*pm+(632 if tag else 638))
        obs.append(dict(**z,corr=','.join(map(str,cs)),b=early,w=late))
        v=book.setdefault((i,pm),[])
        assert len(v)==rank and t not in [y[0]['ticker'] for y in v]
        v.append((z,val,cs))
    print('Coincidencias ORI y puesto 2',match)
    assert match==[288,202]
    pd.DataFrame(obs).to_csv(D/'candidatas.csv',index=False)
    return book,tape
def choose(rows,m,j,spent,seen,extra):
    proposed=[];why=[]
    for idx,(z,v,cs) in enumerate(rows):
        if idx>= (1 if m<0 else 4 if m&1 else 2):break
        if idx and not proposed:break
        reason=z['estado']
        if j and z['ticker']=='NVDA':reason='exNVDA'
        elif z['ticker'] in seen:reason='repite'
        elif reason=='ok':
            if idx and z['entrada']!=proposed[0][0]['entrada']:reason='hora'
            elif idx and m&2:
                for prev,p in proposed:
                    if 0 in (prev['sector'],z['sector']):reason='desconocido';break
                    if prev['sector']==z['sector'] and z['sector']>0:reason='sector';break
                    co=cs[prev['rankid']-1]
                    if abs(co)>=700000:reason='correlacion' if abs(co)<=1000000 else 'datos';break
            if reason=='ok' and (spent+v['prima']>z['cap']+1e-8):reason='prima'
        why.append((z,reason))
        if reason=='ok':
            proposed.append((z,v));spent+=v['prima']
    slot=None
    if proposed and m>=0 and m&4 and not extra:
        z,v=sorted(proposed,key=lambda x:(-x[1]['score'],x[0]['rankid']))[0]
        if v['score']>0 and v['deep'] and spent+v['prima']<=z['cap']+1e-8:
            slot=z['rankid']
    return proposed,slot,why

def simulate(q,rt):
    days,tape=traces()
    outcomes=[];tests=[]
    for j,u in enumerate(U):
        for m in range(-1,16):
            meta=dict(uni=u,maskid=m,metodo=name(m))
            pn=[]
            for i in range(len(tape)):
                seen=set();spent=0;extra=False
                for pm in range(1+int(m>=8)):
                    rows=days.get((i,pm),[])
                    buys,slot,why=choose(rows,m,j,spent,seen,extra)
                    for z,reason in why:tests.append(dict(**meta,i=i,pm=pm,rankid=z['rankid'],ticker=z['ticker'],motivo=reason))
                    if slot is not None:
                        assert not extra
                        extra=True
                    for z,v in buys:
                        assert z['ticker'] not in seen
                        seen.add(z['ticker'])
                        for unit in range(1+int(z['rankid']==slot)):
                            p,w,t,lag=v['exits'][unit]
                            assert min(p,v['prima'])>0 and z['entrada']<t-lag<=692+pm*120
                            cost=w+v['ancho'];net=p-v['prima']-2
                            spent+=v['prima']
                            assert spent<=z['cap']+1e-8
                            pn.append(net)
                            outcomes.append(dict(**meta,**z,unit=unit+1,prima=v['prima'],score=v['score']/100000,profunda=v['deep'],sale=p,ancho=cost,fin=t,demora=lag,neto=net,estres=net-2-cost/2))
            k=m+1
            exp=list(map(int,rt[f'm{j}{k//4}'].split(';')[k%4].split(',')))
            assert [len(pn),sum(pn),min(pn)]==exp,(u,m,exp,len(pn),sum(pn))
    data=pd.DataFrame(outcomes)
    assert not data.duplicated(['uni','maskid','dia','ticker','unit']).any()
    data.to_csv(D/'contratos.csv',index=False)
    pd.DataFrame(tests).to_csv(D/'filtros.csv',index=False)
    return data,tape
def audit_fills(data,q,rt):
    df=data[(data.uni=='con')&(data.maskid==15)]
    z={(x.i,x.ticker,x.unit):x for x in df.itertuples()}
    orders=js('V19.orders.json')
    assert len(orders)==len({o['id'] for o in orders})==int(q['statistics']['Total Orders'])==len(z)*2
    assert len(orders)==-usd(rt['Fees'])
    pos={};cash=10000;peak=0;seen=set();counter={}
    for o in orders:
        e=o['events'][-1]
        assert e['status']=='filled' and sum(t['fillQuantity']!=0 for t in o['events'])==1
        side,i,k=o['tag'].split('|');i=int(i);assert k in ('ATM','ITM')
        t=pd.Timestamp(e['time'],unit='s',tz='UTC').tz_convert('America/New_York')
        sym=o['symbol']['value'];ticker=sym[:-15].strip()
        if (i,ticker,1) not in z and ticker=='META':ticker='FB'
        a=(i,ticker,side)
        counter[a]=counter.get(a,0)+1
        key=(i,ticker,counter[a]);x=z[key]
        assert t==pd.Timestamp(o['time']) and str(t.date())==x.dia
        assert sym[-15:-9]==t.strftime('%y%m%d') and int(sym[-8:])==x.strike and sym[-9]==x.tipo[0].upper()
        if side=='E':
            assert key not in seen and len(pos)<5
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
    assert cash==usd(rt['Equity'])==usd(q['statistics']['End Equity'])==10000+df.neto.sum()
    print('Órdenes conciliadas',len(orders),'saldo nativo',cash,'comisiones',rt['Fees'],'max contratos',peak)
def stats(df,tape):
    days=[v[0] for v in tape]
    assert days==sorted(set(days))
    summary=[];marg=[];daily={};boots={};comp=[];year=[];opdict={};pieces=[];ticker=[]
    trades=df.groupby(['uni','maskid','metodo','dia','pm','ticker','tipo','rankid'],as_index=False).agg(contratos=('unit','size'),neto=('neto','sum'),estres=('estres','sum'),prima=('prima','sum'),entrada=('entrada','min'),salida=('fin','max'),parcial=('fin','nunique'))
    trades['parcial']-=1
    trades.to_csv(D/'operaciones.csv',index=False)
    for u in U:
        for m in range(-1,16):
            keys=dict(uni=u,maskid=m,metodo=name(m))
            c=df[(df.uni==u)&(df.maskid==m)]
            t=trades[(trades.uni==u)&(trades.maskid==m)]
            g=t.groupby('dia')
            v=g[['neto','estres','prima']].sum().reindex(days,fill_value=0)
            daily[u,m]=v;pieces.append(v.assign(**keys).rename_axis('dia').reset_index())
            nav=np.r_[10000,10000+v.neto.cumsum()];peak=np.maximum.accumulate(nav)
            assert np.all(nav[:-1]>v.prima+10)
            a=t.set_index(['dia','pm','ticker','tipo']).neto
            opdict[u,m]=a
            b=t.groupby('ticker').prima.sum()
            for s,z in t.groupby('ticker'):
                ticker.append(dict(**keys,ticker=s,n=len(z),unidades=z.contratos.sum(),neto=z.neto.sum(),prima=z.prima.sum()))
            v17=t[t.pm==1];extra=c[c.unit==2]
            q=dict(**keys,n=len(t),unidades=len(c),dias=len(g),ganan=int((a>0).sum()),neto=t.neto.sum(),estres=t.estres.sum(),peor=a.min(),peor_unidad=c.neto.min(),peor_dia=v.neto.min(),fecha_peor=v.neto.idxmin(),dd=int(min(nav-peak)),dd_pct=round(100*min(nav/peak-1),4),total_prima=t.prima.sum(),prima_max=v.prima.max(),costes=len(c)*2,por_prima=round(100*a.sum()/t.prima.sum(),3),hhi=round(((b/b.sum())**2).sum(),5),nvda=round(100*b.get('NVDA',0)/b.sum(),2),tardes=len(v17),neto_pm=v17.neto.sum(),extras=len(extra),neto_extra=extra.neto.sum(),parciales=t.parcial.sum(),retrasos=int((c.demora>0).sum()))
            summary.append(q)
            for y,z in v.groupby(v.index.str[:4]):
                year.append(dict(**keys,year=y,n=sum(t.dia.str.startswith(y)),neto=z.neto.sum(),estres=z.estres.sum()))
            if m>0:
                for metric in ['neto','estres']:
                    delta=v[metric]-daily[u,0][metric]
                    boots[u,m,metric]=delta.groupby(pd.to_datetime(delta.index).to_period('M')).sum().reindex(pd.period_range('2022-01','2026-12',freq='M'),fill_value=0).to_numpy()
    def diff(u,ref,m):
        a,b=opdict[u,ref],opdict[u,m]
        dropped=a.loc[a.index.difference(b.index)]
        added=b.loc[b.index.difference(a.index)]
        common=a.index.intersection(b.index)
        r=daily[u,m]-daily[u,ref]
        assert r.neto.sum()==added.sum()-dropped.sum()+b.loc[common].sum()-a.loc[common].sum()
        return dict(uni=u,maskid=m,metodo=name(m),vs=name(ref),delta_n=len(b)-len(a),nuevas=len(added),nuevas_ganan=sum(added>0),neto_nuevas=added.sum(),omitidas=len(dropped),sacrificadas=sum(dropped>0),neto_omitido=dropped.sum(),cambio_comunes=b.loc[common].sum()-a.loc[common].sum(),delta=r.neto.sum(),delta_estres=r.estres.sum(),sin_mejor=r.neto.sum()-r.neto.max(),sin_mejor_estres=r.estres.sum()-r.estres.max())
    for q in summary:
        for ref,label in [(-1,'17'),(0,'18')]:
            r=diff(q['uni'],ref,q['maskid']);comp.append(r)
            q['op'+label]=r['delta_n'];q['vs'+label]=r['delta']
    for u in U:
        for h in range(4):
            for m in range(16):
                if not m&(1<<h):
                    marg.append(dict(regla='H'+str(h+1),**diff(u,m,m+(1<<h))))
    a=np.array(list(boots.values())).T
    w=np.random.default_rng(172912).multinomial(60,[1/60]*60,50000)
    bs=w@a;sd=bs.std(axis=0,ddof=1)
    keep=sd>1e-7
    crit=np.quantile(np.max(np.abs((bs[:,keep]-a.sum(axis=0)[keep])/sd[keep]),axis=1),.95) if keep.any() else float('nan')
    ci=[]
    for j,((u,m,k),vals) in enumerate(boots.items()):
        l,h=np.quantile(bs[:,j],[.025,.975])
        err=crit*sd[j] if keep[j] else float('nan')
        d=daily[u,m][k]-daily[u,0][k]
        ci.append(dict(uni=u,maskid=m,metodo=name(m),variable=k,total=vals.sum(),sin_mejor=vals.sum()-d.max(),meses_cambio=(vals!=0).sum(),ic025=l,ic975=h,sim_inf=vals.sum()-err,sim_sup=vals.sum()+err))
    r=pd.DataFrame(summary)
    prior=pd.read_csv(P/'resultado/resumen.csv')
    for u in U:
        for m,old in [(-1,0),(0,8)]:
            x=prior[(prior.uni==u)&(prior.maskid==old)].iloc[0]
            y=r[(r.uni==u)&(r.maskid==m)].iloc[0]
            for k in ['n','neto','peor','dd','estres','peor_dia']:assert x[k]==y[k],(u,k,x[k],y[k])
            assert x.prima_total==y.total_prima
    for k,v in dict(resumen=r,atribucion=comp,anual=year,diario=pd.concat(pieces),marginal=marg,intervalos=ci,activos=ticker).items():pd.DataFrame(v).to_csv(D/(k+'.csv'),index=False)
    print('Verificadas',len(summary),'carteras y',len(marg),'contrastes marginales. Máximo',crit)
    print(r[r.maskid.isin([-1,0,1,2,4,8,15])][['uni','metodo','n','unidades','neto','vs17','vs18','estres','peor','peor_dia','dd','neto_pm','neto_extra']].to_string(index=False))
if __name__=='__main__':
    q,rt=check()
    data,tape=simulate(q,rt)
    audit_fills(data,q,rt)
    stats(data,tape)

