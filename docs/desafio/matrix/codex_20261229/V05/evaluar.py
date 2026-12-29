from auditar import *
tags=['CTRL','RV','HIST']
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
idx=np.random.default_rng(20261228).integers(0,36,(10000,36))
def bounds(x):return np.nanquantile(x,[.025,.975])
def interval(x):
    totals=x.groupby('mes').neto.sum().reindex(months,fill_value=0.).to_numpy()[idx].sum(1)
    return bounds(totals)
def freqdiff(sample):
    v=sample.assign(yes=sample.ejecutada.astype(int),win=(sample.ejecutada&sample.hit).astype(int),
                     no=(~sample.ejecutada).astype(int),other=(~sample.ejecutada&sample.hit).astype(int))
    m=v.groupby('mes')[['yes','win','no','other']].sum().reindex(months,fill_value=0.)
    y,w,n,o=m.to_numpy()[idx].sum(1).T
    u=(y>0)&(n>0)
    if not u.any():return np.nan,np.nan
    return bounds(w[u]/y[u]-o[u]/n[u])
def placebo(tag,v):
    rng=np.random.default_rng(20261228)
    book=np.zeros((10000,3))
    overlap=0
    for _,s in v.groupby(['ticker',pd.to_datetime(v.dia).dt.dayofweek]):
        n=int(s.ejecutada.sum())
        if n==0:continue
        if n<len(s):overlap+=n
        pick=np.argsort(rng.random((10000,len(s))),axis=1)[:,:n]
        book+=s[['neto','estres','hit']].values.astype(float)[pick].sum(1)
    real=v[v.ejecutada]
    r=dict(tag=tag,n=len(real),libres=overlap)
    for j,f in enumerate(('neto','estres','hit')):
        r[f]=real[f].sum()
        r[f+'_media']=book[:,j].mean()
        r[f+'_inf'],r[f+'_sup']=bounds(book[:,j])
        r[f+'_ge']=(book[:,j]>=r[f]-1e-6).mean()
    return r
def money_stats(tag,t):
    x=t[t.ejecutada]
    other=t[~t.ejecutada]
    d=t.copy()
    d['neto']=np.where(d.ejecutada,0.,-d.neto)
    lo,hi=interval(d)
    total=x.neto.sum()
    low,high=interval(x)
    best=d.groupby('ticker').neto.sum()
    nav=np.r_[10000,10000+x.neto.cumsum()]
    return dict(tag=tag,n=len(x),positivas=(x.neto>0).sum(),negativas=(x.neto<0).sum(),neto=total,peor=x.neto.min(),mejor=x.neto.max(),saldo=10000+total,
                cruce=x.cruce.sum(),comision=2*len(x),medio=x.medio.sum(),estres=x.estres.sum(),
                cambio=d.neto.sum(),cambio_estres=-other.estres.sum(),inf=lo,sup=hi,inf_cash=low,sup_cash=high,
                excluye_positivas=(other.neto>0).sum(),excluye_negativas=(other.neto<0).sum(),
                ahorra=-other.loc[other.neto<0,'neto'].sum(),sacrifica=other.loc[other.neto>0,'neto'].sum(),
                lider_delta=best.idxmax(),sin_lider_delta=d.neto.sum()-best.max(),dd=(nav-np.maximum.accumulate(nav)).min())
def diag(tag,label,t):
    p=t.dropna(subset=['str60'])
    l=p[p.depthok==1]
    return dict(tag=tag,grupo=label,n=len(t),excede=t.hit.sum(),tasa=t.hit.mean(),
                excede_mid=t.hit_mid.sum(),tasa_mid=t.hit_mid.mean(),exceso_medio=t.margen.mean(),exceso_mediano=t.margen.median(),
                supera_en_sentido=t.hit_dir.sum(),dir_h_pos=t.dirH.gt(0).sum(),dir_h_medido=t.dirH.count(),
                h3_gana=t.neto.gt(0).sum(),h3_neto=t.neto.sum(),h3_peor=t.neto.min(),excede_pero_pierde=(t.hit&(t.neto<0)).sum(),
                gana_sin_exceder=(~t.hit&(t.neto>0)).sum(),n60=len(p),gana60=(p.str60>0).sum(),suma60=p.str60.sum(),peor60=p.str60.min(),
                n60liq=len(l),gana60liq=(l.str60>0).sum(),suma60liq=l.str60.sum(),peor60liq=l.str60.min(),h3_mismos60liq=l.neto.sum())
def report():
    runs=[];money_rows=[];diagnostics=[];places=[];annual=[];diffs=[];pos=[]
    for tag in tags:
        d,sm=run(tag)
        runs.append(sm)
        t=d.loc[bench.index].copy()
        for f in ['neto','estres','medio','cruce','contrato','anio','nueva']:t[f]=bench[f]
        money_rows.append(money_stats(tag,t))
        for year,g in t.groupby('anio'):
            annual.append(dict(anio=year,**money_stats(tag,g)))
        t['margen']=t.terminal.abs()-t.cost
        t['hit']=t.margen>1e-7
        t['hit_mid']=(t.terminal.abs()-t.mid)>1e-7
        t['hit_dir']=(t.terminal*t.side-t.cost)>1e-7
        v=t.dropna(subset=['cost','terminal']+([tag] if tag!='CTRL' else [])).copy()
        groups=[('todas',v),('pasan',v[v.ejecutada]),('fallan',v[~v.ejecutada])]
        groups.extend((str(k),g) for k,g in v[v.ejecutada].groupby('anio'))
        for k,g in groups:
            if len(g):diagnostics.append(diag(tag,k,g))
        if tag!='CTRL':
            places.append(placebo(tag,v))
            lo,hi=freqdiff(v)
            diffs.append(dict(tag=tag,incluidas=len(v),diferencia=v[v.ejecutada].hit.mean()-v[~v.ejecutada].hit.mean(),inf=lo,sup=hi,
                              medias_abs=(v[tag]-v.terminal.abs()).abs().mean(),precio_abs=(v.mid-v.terminal.abs()).abs().mean()))
        for symbol,g in t.groupby('ticker'):
            pos.append(dict(ticker=symbol,**money_stats(tag,g)))
        if tag=='CTRL':
            save(t.reset_index(),'medidas_ctrl')
    for k,x in [('corridas',runs),('economia',money_rows),('exceso',diagnostics),('placebo',places),('anual',annual),('contraste',diffs),('por_activo',pos)]:save(pd.DataFrame(x),k)
if __name__=='__main__':report()
