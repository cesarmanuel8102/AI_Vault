from auditar import *
def auc(y,p):
    n=y.sum()
    return (pd.Series(p).rank().values[y].sum()-n*(n+1)/2)/(n*(len(y)-n))
def evaluate(a,df,ex):
    label='ex' if ex else 'all'
    h=a.Hnet.values
    truth=h>0
    n=len(h)
    cut=a.cut.values==1
    rng=np.random.default_rng(11229)
    blocks=[a.index.get_indexer(g) for g in a.groupby(['year',a.ticker=='NVDA']).groups.values()]
    perm=[rng.random((10000,len(idx))).argsort(axis=1).argsort(axis=1) for idx in blocks]
    months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
    mx=np.array([a.mes.values==m for m in months]).astype(int)
    assert mx.sum()==n
    wb=rng.multinomial(36,np.ones(36)/36,20000)
    sb=rng.multinomial(749,np.r_[np.ones(n),749-n]/749,20000)[:,:n]
    paths={};stress={};lag={};masks={}
    ones=np.ones(n,dtype=bool)
    for name in ['V4','V8','V10R','V10']+arms:
        sel=(df[name].values>0) if name in arms else ones
        fast=np.zeros(n,dtype=bool)
        if name=='V8':fast=cut&(a.retain.values==0)
        if name in ('V10','V10R'):
            suffix='joint' if name=='V10' else 'rel'
            fast=cut&(a[('e' if ex else '')+suffix].values<=0)
        masks[name]=sel
        paths[name]=sel*np.where(fast,a.Fnet,h)
        stress[name]=paths[name]-sel*(2+np.where(fast,a.Fcross,a.Hcross))
        lag[name]=sel*np.where(fast,a.FLnet,a.HLnet)
        assert (10000+np.r_[0,paths[name].cumsum()[:-1]] >= np.where(sel,a.compra.values*100+1,0)-1e-6).all()
    ref=pd.read_csv('ref/detalle.csv')
    for k,c in [('V4','V4'),('V8','V8'),('V10R','R'),('V10','PRA')]:
        sr=ref[(ref.muestra==label)&(ref.metodo==c)].set_index('i')
        assert sr.index.equals(a.index)
        for key,series in [('neto',paths),('estres',stress),('demora',lag)]:
            np.testing.assert_allclose(sr[key],series[k])
    tabs=[[] for _ in range(6)]
    resumen,pareadas,anual,detalle,familias,placebo=tabs
    for k,z in paths.items():
        head=dict(muestra=label,metodo=k)
        sel=masks[k]
        win=(z>0).sum()
        saved=-h[(~sel)&(h<0)].sum()
        lost=h[(~sel)&truth].sum()
        assert k not in arms or saved-lost==z.sum()-h.sum()
        pred=df[k].values if k in arms else None
        # Sign accuracy for all previous variants is the implicit buy-all control, not an entry forecast by them.
        first=np.argmin(np.where(sel,z,np.inf))
        resumen.append(dict(**head,n=n,compras=sel.sum(),ganan=win,acierto_compras=win/sel.sum() if sel.any() else None,neto=z.sum(),peor=z[first] if sel.any() else None,activo=a.ticker.iloc[first] if sel.any() else None,dia=a.dia.iloc[first] if sel.any() else None,
            aciertos_signo=(sel==truth).sum(),exactitud=(sel==truth).mean(),auc=auc(truth,pred) if pred is not None else .5,mae=abs(h-pred).mean() if pred is not None else None,
            sacrificadas=(~sel&truth).sum(),evitadas=(~sel&(h<0)).sum(),ahorro=saved,renuncia=lost,estres=stress[k].sum(),demora=lag[k].sum(),sin_mejor_dia=z.sum()-z.max(),nvda=z[a.ticker=='NVDA'].sum(),esperanza=z.sum()/sel.sum() if sel.any() else None))
        if k in arms:
            sim=np.zeros(10000)
            for idx,v in zip(blocks,perm):
                sim+=((v<sel[idx].sum())*h[idx]).sum(axis=1)
            placebo.append(dict(**head,media_azar=sim.mean(),p95=np.quantile(sim,.95),iguala_supera=np.mean(sim>=z.sum())))
            for b in ['V4','V8','V10R','V10','B','FIX','PERM','O','R','F','efectivo']:
                if b==k:continue
                zz=paths.get(b,np.zeros(n))
                changes=z-zz
                changes_stress=stress[k]-stress.get(b,np.zeros(n))
                ic=np.quantile(wb@(mx@changes),[.025,.975])
                row=dict(**head,vs=b,delta=changes.sum(),delta_estres=changes_stress.sum(),delta_demora=(lag[k]-lag.get(b,np.zeros(n))).sum(),
                         ganadoras_nuevas=((z>0)&(zz<=0)).sum(),pierde_ganadoras=((z<=0)&(zz>0)).sum(),sin_mejor_dia=changes.sum()-changes.max(),
                         inf95=ic[0],sup95=ic[1])
                if b=='V4':
                    for l,arr in [('estres',changes_stress),('base',changes)]:
                        row['inf_simult_mes_'+l]=np.quantile(wb@(mx@arr),.05/8)
                        row['inf_simult_dia_'+l]=np.quantile(sb@arr,.05/8)
                pareadas.append(row)
        for yr in (2024,2025,2026):
            ok=a.year.values==yr
            anual.append(dict(**head,anio=yr,compras=sel[ok].sum(),neto=z[ok].sum(),peor=z[ok&sel].min() if (ok&sel).any() else None))
        for g,nm in enumerate(['acciones','ETF_acciones','renta_fija','materias_primas']):
            ok=a.ticker.map(family).values==g
            familias.append(dict(**head,familia=nm,compras=sel[ok].sum(),neto=z[ok].sum(),peor=z[ok&sel].min() if (ok&sel).any() else None))
        for j,i in enumerate(a.index):
            t=a.loc[i]
            detalle.append(dict(**head,i=i,dia=t.dia,ticker=t.ticker,contrato=t.contrato,compra=int(sel[j]),pronostico=pred[j] if pred is not None else None,neto=z[j],estres=stress[k][j],demora=lag[k][j],H3=h[j]))
    return tabs
def main():
    a=references();rows=parse()
    both=[]
    for ex in (False,True):
        part,df,learn=validate(rows,a,ex)
        both.append(evaluate(part,df,ex))
    for f,t in zip(['resumen','comparaciones','anual','detalle','familias','azar'],zip(*both)):
        tab=pd.DataFrame(t[0]+t[1]);save(tab,f)
        if f=='resumen':print(tab.to_string(index=False))
if __name__=='__main__':main()
