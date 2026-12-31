from control16 import *
from pathlib import Path
import ast
BASE=Path('D:/MatrixE40_20261229')
D=Path('resultado')
D.mkdir(exist_ok=True)
names=['V14-E','S','B','M','SB']
def check():
    m,q=js('V16.id.json'),js('V16.qc.json')
    assert sha('PROTOCOLO.md')=='4f759b246fae812300009750b6c90b1c79ada3e1a0e3b59f1de4595f9742bb50'==m['protocol']
    assert sha('V16.py')==m['sha256'] and all(sha(k)==h for k,h in m['modules'].items())
    assert all(m[k]==q[k] for k in ['projectId','backtestId']) and q['completed'] and q['status']=='Completed.' and q['progress']==1
    rt=q['runtimeStatistics']
    for k in ['Remaining','invalid','missing','no_universe','stale_universe']: assert int(rt[k])==0,(k,rt[k])
    assert rt['LastDay']=='2026-12-28' and rt['YearDays']=='251,250,252,250,248' and int(rt['signals'])==1174
    assert sha('V16.datos').startswith(rt['mtHash']) and len(read('V16.datos'))==int(rt['chars'])
    assert sha(BASE/'E40.datos').startswith('0fdeb7102a328a')
    print('QC',m['projectId'],m['backtestId'],rt['YearDays'],rt['signals'])
    return q,rt
def rebuild(q,rt):
    tape=sum([ast.literal_eval(read(f'mf_signals_{y}.py').split('=',1)[1]) for y in range(2022,2027)],[])
    assert len(tape)==1174
    lines=read('V16.datos').split('|')
    orig=read(BASE/'E40.datos').split('|')
    assert len(lines)==len(orig)==288
    hist=[[],[]];obs=[];tr=[];ids=[]
    for l,old in zip(lines,orig):
        header,a,b=l.split('/')
        c=old.split('/');h=c[0].split(',')
        k,t,d,tag,strike,e,x,spy,qqq,spread,p0,p1,*f=header.split(',')
        assert [k,t,d,tag,strike,e,a,b]==[h[0],h[1],h[2],h[3],h[5],h[8],c[1],c[4]],(header,c)
        i=int(k);ids.append(i)
        day=tape[i][0];direct=int(tag)!=0
        neg=lambda u: u!='x' and int(u)<0
        s=neg(x);br=neg(spy) and neg(qqq)
        for j,label in enumerate(['all','ex']):
            if j and t=='NVDA':continue
            p=sorted(hist[j][-60:])[53] if len(hist[j])>=60 else None
            assert p==(None if (p0,p1)[j]=='x' else float((p0,p1)[j]))
            wide=spread!='x' and p is not None and float(spread)>p
            if spread!='x':hist[j].append(float(spread))
            flags=[False,s,br,wide,s and br]
            assert list(map(int,f[5*j:5*j+5]))==flags
            if a=='-':continue
            if not direct and (e!='1' or b=='-'):continue
            px=a if direct else b
            start=632 if direct else 638
            ask,bid,w,end,lag=map(int,px.split(','))
            assert min(ask,bid)>0 and start<end-lag<=692 and min(w,lag)>=0
            meta=dict(i=i,dia=day,universo=label,ticker=t,tipo='call' if d=='1' else 'put',strike=int(strike),S=int(direct),tag=int(tag))
            obs.append(dict(**meta,faltaS=int(x=='x'),faltaB=int('x' in (spy,qqq)),faltaM=int(p is None or spread=='x'),vS=int(s),vB=int(br),vM=int(wide),vSB=int(s and br),neto=bid-ask-2,estres=bid-ask-4-w/2))
            for arm,flag in zip(names,flags):
                veto=int(direct and flag)
                tr.append(dict(**meta,metodo=arm,trade=1-veto,entrada=start,fin=end,demora=lag,prima=ask,sale=bid,ancho=w,neto=(bid-ask-2)*(1-veto),estres=(bid-ask-4-w/2)*(1-veto),vetada=veto))
    assert ids==sorted(set(ids))
    data=pd.DataFrame(tr);obs=pd.DataFrame(obs)
    for j,label in enumerate(['all','ex']):
        u=data[data.universo==label]
        assert not u.duplicated(['dia','metodo']).any()
        for k,arm in enumerate(names):
            z=u[(u.metodo==arm)&(u.trade==1)]
            ctl=list(map(int,rt[f'arms{j}{k//4}'].split(';')[k%4].split(',')))
            assert [len(z),z.neto.sum(),z.neto.min()]==ctl,(label,arm,ctl)
            assert sum(z.S==0)==(30 if j==0 else 20)
    fills(data[data.universo=='all'],rt,q)
    print('Reproducción exacta de los 288 registros y las 10 carteras')
    obs.to_csv(D/'senales.csv',index=False)
    data.drop(columns=['prima','sale','ancho']).to_csv(D/'carteras.csv',index=False)
    return data,obs

def describe(u,base,weights=None):
    assert list(u.dia)==list(base.dia)
    r=summary(u)
    r['win_pct']=round(100*r['gana']/r['n'],3) if r['n'] else None
    direct=base.S.eq(1).to_numpy()
    veto=u.vetada.eq(1).to_numpy()
    assert not (veto&~direct).any()
    v=base.neto.to_numpy()
    avoided=-v[veto&(v<0)].sum();lost=v[veto&(v>0)].sum()
    n=int(veto.sum());keep=direct&~veto
    def rate(mask):return round(100*(v[mask]<0).mean(),3) if mask.any() else np.nan
    r.update(vetos=n,evitadas=int((v[veto]<0).sum()),sacrifica=int((v[veto]>0).sum()),neutras=int((v[veto]==0).sum()),ahorra=avoided,renuncia=lost,delta=avoided-lost,delta_estres=r['estres']-base.estres.sum(),perd_veto=rate(veto),perd_directas_conservadas=rate(keep),sin_mejor=avoided-lost-max([0,*-v[veto]]))
    assert r['delta']==r['neto']-base.neto.sum()
    if weights is not None:
        m=pd.period_range('2022-01','2026-12',freq='M').astype(str)
        def series(col):
            return pd.Series(u[col].to_numpy()-base[col].to_numpy(),index=u.dia.str[:7]).groupby(level=0).sum().reindex(m,fill_value=0).to_numpy()
        lo,hi,lim=np.quantile(weights@series('neto'),[.025,.975,.05/16])
        limstress=np.quantile(weights@series('estres'),.05/16)
        cmp=summary(base)
        r.update(lo=lo,hi=hi,lim=lim,lim_estres=limstress,aprueba=int(r['perd_veto']>r['perd_directas_conservadas'] and min(lim,limstress,r['sin_mejor'],r['delta'],r['delta_estres'])>0 and r['peor']>=cmp['peor'] and r['dd']>=cmp['dd'] and r['dd_pct']>=cmp['dd_pct']))
    return r
def process(df,obs):
    weights=np.random.default_rng(162912).multinomial(60,[1/60]*60,50000)
    rows=[];annual=[];diag=[];attrib=[]
    for lab in ['all','ex']:
        h=obs[(obs.universo==lab)&(obs.S==1)]
        print('Directas',lab,len(h),'ganadoras',int((h.neto>0).sum()),'neto',h.neto.sum(),'no evaluables',h[['faltaS','faltaB','faltaM']].sum().to_dict())
        q=df[df.universo==lab]
        for period,subset in [('total',q),('2022-23',q[q.dia<'2024']),('2024-26',q[q.dia>='2024'])]+list(q.groupby(q.dia.str[:4])):
            base=subset[subset.metodo=='V14-E']
            for method in names:
                u=subset[subset.metodo==method]
                row=dict(universo=lab,metodo=method,**describe(u,base,weights if period=='total' else None))
                if period=='total':rows.append(row)
                else:annual.append(dict(periodo=period,**row))
        for method in names[1:]:
            for name,sub in [('call',h[h.tipo=='call']),('put',h[h.tipo=='put']),('ambos',h)]:
                if method=='SB':sub=sub[(sub.faltaS==0)&(sub.faltaB==0)]
                else:sub=sub[sub['falta'+method]==0]
                rej=sub['v'+method]==1
                a=sub[rej];b=sub[~rej]
                diag.append(dict(universo=lab,metodo=method,tipo=name,evaluables=len(sub),vetos=len(a),perd_veto=(a.neto<0).mean(),perd_pasan=(b.neto<0).mean(),delta=-a.neto.sum(),delta_estres=-a.estres.sum()))
            for name,sub in h[h['v'+method]==1].groupby('ticker'):
                attrib.append(dict(universo=lab,metodo=method,ticker=name,vetos=len(sub),sacrifica=int((sub.neto>0).sum()),delta=-sub.neto.sum()))
    for fname,arr in [('resumen',rows),('periodos',annual),('diagnostico',diag),('atribucion',attrib)]:
        pd.DataFrame(arr).to_csv(D/(fname+'.csv'),index=False,float_format='%.8g')
    print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__':
    q,r=check()
    process(*rebuild(q,r))

