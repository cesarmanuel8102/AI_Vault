from auditar import *
def auc(y,p):
    n=y.sum()
    if not n or n==len(y):return np.nan
    return (pd.Series(p).rank().values[y].sum()-n*(n+1)/2)/(n*(len(y)-n))
def dd(z):
    path=np.r_[10000,10000+np.cumsum(z)]
    top=np.maximum.accumulate(path)
    return round((100*(1-path/top)).max(),4)
def quality(s):
    return s.neto.sum()/s.prima.sum() if s.prima.sum() else np.nan
def score(df,pool,lab):
    path={k:g.set_index('i').sort_index() for k,g in df.groupby('metodo',sort=False)}
    n=len(path['V4'])
    rng=np.random.default_rng(122912)
    base=path['V4']
    month=np.array([base.mes.values==t for t in pd.period_range('2024-01','2026-12',freq='M').astype(str)]).astype(float)
    assert month.sum()==n
    ms=rng.multinomial(36,np.ones(36)/36,size=20000)@month
    days=rng.multinomial(749,np.r_[np.ones(n),749-n]/749,size=20000)[:,:n].astype(float)
    denom={};surplus={};sums={};stats=[];pares=[];hyp=[];ann=[];random=[];rank=[]
    for k,t in path.items():
        y=t.neto.values
        assert np.all(10000+np.r_[0,y.cumsum()[:-1]]>=t.prima+t.n)
        active=t[t.trade==1];i=active.neto.idxmin()
        inp=t[t.valid]
        hit=inp.h3.values>0
        a=inp.score.values
        choice=inp.trade.values.astype(bool)
        denom[k]=days@t.prima.values
        numerator=days@t.estres.values
        surplus[k]=np.divide(numerator,denom[k],out=np.full(len(numerator),np.nan),where=denom[k]>0)
        sums[k]=ms@y
        stats.append(dict(muestra=lab,metodo=k,n=t.trade.sum(),contratos=t.n.sum(),ganan=(y>0).sum(),acierto=(y>0).sum()/len(active),neto=y.sum(),peor=y.min(),dia=t.dia.loc[i],ticker=t.ticker.loc[i],dd=dd(y),estres=t.estres.sum(),demora=t.demora.sum(),prima=t.prima.sum(),neto_por_100=100*quality(t),expectativa=y.sum()/len(active),nvda=y[t.ticker=='NVDA'].sum(),sin_mejor=y.sum()-y.max(),elegibles=len(inp),correctas=(hit==choice).sum(),exactitud=(hit==choice).mean(),auc=auc(hit,a),mae=abs(a-inp.h3.values).mean(),pred_signo=(hit==(a>0)).mean(),salen_tarde=(active.salida=='T').sum(),salen_antes=(active.salida=='F').sum()))
        for yr,g in t.groupby('year'):
            ann.append(dict(muestra=lab,metodo=k,year=yr,n=g.trade.sum(),contratos=g.n.sum(),neto=g.neto.sum(),peor=g.neto.min(),estres=g.estres.sum()))
    for k,t in path.items():
        for b in ['V4','V10R','V10','V11R','V11','efectivo']:
            if k==b:continue
            old=path.get(b,None)
            z=t.neto.values
            before=old.neto.values if old is not None else np.zeros(n)
            low,high=np.quantile(sums[k]-sums.get(b,0),[.025,.975])
            pares.append(dict(muestra=lab,metodo=k,vs=b,diferencia=(z-before).sum(),inf95=low,sup95=high,ganan_nuevas=((z>0)&(before<=0)).sum(),sacrificadas=((z<=0)&(before>0)).sum(),sin_mejor_dia=(z-before).sum()-(z-before).max(),delta_estres=t.estres.sum()-(old.estres.sum() if old is not None else 0)))
    for j,f in enumerate('ABCD'):
        for m in range(16):
            if m&(1<<j):continue
            p=maskname(m);k=maskname(m+(1<<j));t=path[k];s=path[p]
            low,high=np.quantile(sums[k]-sums[p],[.025,.975])
            bs=surplus[k]-surplus[p]
            assert np.isfinite(bs).all()
            hyp.append(dict(muestra=lab,factor=f,referencia=p,prueba=k,delta=t.neto.sum()-s.neto.sum(),delta_estres=t.estres.sum()-s.estres.sum(),delta_demora=t.demora.sum()-s.demora.sum(),cambios=(t.neto!=s.neto).sum(),delta_100=100*(quality(t)-quality(s)),inferior_ajustado_estres_por_100=100*np.quantile(bs,.05/64),inf95=low,sup95=high,delta_dd=dd(t.neto)-dd(s.neto)))
    # Exposure control for B. Preserve eligibility, year, asset group and premium band.
    for m in range(16):
        if m&2:continue
        b=maskname(m);k=maskname(m+2)
        t=path[k].copy();s=path[b]
        valid=t[(t.doble_posible==1)&(t.trade==1)]
        trial=np.zeros(10000);cash=np.zeros(10000);movable=0
        for _,g in valid.groupby([valid.year,valid.ticker=='NVDA',(s.loc[valid.index,'prima']//50)]):
            count=(g.n==2).sum()
            if not count:continue
            if count<len(g):movable+=count
            which=rng.random((len(trial),len(g))).argsort(axis=1)[:,:count]
            trial+=g.segunda.values[which].sum(axis=1)
            cash+=s.loc[g.index,'prima'].values[which].sum(axis=1)
        add=t.neto.sum()-s.neto.sum()
        assert add==t.segunda[t.n==2].sum()
        random.append(dict(muestra=lab,factor='B',metodo=k,n=(t.n==2).sum(),mueven=movable,incremento=add,media=trial.mean(),p95=np.quantile(trial,.95),igual_supera=np.mean(trial>=add),capital_extra=t.prima.sum()-s.prima.sum(),capital_medio=cash.mean(),igual_supera_por_dolar=np.mean((s.neto.sum()+trial)/(s.prima.sum()+cash)>=quality(t))))
    # Test D against extra time regardless of the acceleration trigger.
    ok=base[(base.trigger>0)&(base.trigger<1131)].index
    bumps=path['Ext'].neto.loc[ok]-base.neto.loc[ok]
    count=int(path['D'].loc[ok,'extiende'].sum())
    pick=rng.random((10000,len(ok))).argsort(axis=1)[:,:count]
    sim=bumps.values[pick].sum(axis=1)
    actual=path['D'].neto.sum()-base.neto.sum()
    random.append(dict(muestra=lab,factor='D',metodo='D',n=count,mueven=len(ok),incremento=actual,media=sim.mean(),p95=np.quantile(sim,.95),igual_supera=np.mean(sim>=actual)))
    # Unconditional reranking placebo. A selected invalid contract yields cash, with no second pick.
    rn=np.zeros(10000)
    for i,g in pool.groupby('i'):
        z=g.h3.fillna(0).values
        rn+=rng.choice(z,len(rn))
        a=path['A'].loc[i];b=base.loc[i]
        valid=g[g.valid]
        eligible=len(valid)>=2 and a.valid
        rank.append(dict(muestra=lab,i=i,dia=a.dia,ofertas=len(g),validas=len(valid),original=b.ticker,mejor=a.ticker,cambio=a.ticker!=b.ticker,v4=b.trade,A=a.trade,neto_v4=b.neto,neto_A=a.neto,delta=a.neto-b.neto,compite=eligible,vence_media=a.neto>valid.h3.mean() if eligible else None,supera_media=a.neto-valid.h3.mean() if eligible else None,pares_gana=(valid.h3<a.neto).sum() if eligible else 0,pares_pierde=(valid.h3>a.neto).sum() if eligible else 0))
    random.append(dict(muestra=lab,factor='A',metodo='A',n=sum(i['cambio'] for i in rank),mueven=sum(i['ofertas']>1 for i in rank),incremento=path['A'].neto.sum()-base.neto.sum(),media=rn.mean()-base.neto.sum(),p95=np.quantile(rn,.95)-base.neto.sum(),igual_supera=np.mean(rn>=path['A'].neto.sum())))
    return stats,pares,hyp,ann,random,rank
def main():
    a=refdata();days=readlog();check(a,days)
    total=[]
    for lab in labels:
        df,pool=reconstruct(days,lab)
        # V11 joint native and its matched controls retain H3 only.
        ext=df[df.metodo=='V4'].copy()
        pred=pd.read_csv('ref/predicciones_'+lab+'.csv').set_index('i')
        ext['metodo']='V11'
        ext['score']=ext.i.map(pred.RFO)
        ext.loc[~(ext.score>0),['trade','n','prima','neto','estres','demora','minuto','segunda']]=0
        ext.loc[ext.trade==0,'salida']='-'
        assert ext.neto.sum()==(458 if lab=='all' else -693)
        total.append(score(pd.concat([df,ext],ignore_index=True),pool,lab))
    for ls,name in zip(zip(*total),['resumen','pares','factores','anual','azar','ranking']):
        t=pd.DataFrame(ls[0]+ls[1]);save(t,name)
        if name=='resumen':print(t[['muestra','metodo','n','contratos','ganan','neto','peor','estres','demora','dd','exactitud','auc']].to_string(index=False))
if __name__=='__main__':main()
