from validar import *
def evaluate(a,label,p,other,netnull):
    n=len(a)
    h=a.Hnet.values
    v=a.Vnet.values
    cut=a.cut.to_numpy()==1
    target=(h>0)&(v<=0)
    assert target.sum()==(16 if label=='all' else 7)
    wait={'V4':cut,'V7':np.zeros(n,bool),'V8':a.retain.values==1}
    wait.update({k:cut&~(s<=0) for k,s in zip(names,p.T)})
    net={k:np.where(w,h,v) for k,w in wait.items()}
    assert np.all(net['V8']==a.Wnet)
    rng=np.random.default_rng(101229)
    groups=a[cut].groupby(['year',a.ticker=='NVDA']).groups
    blocks=[a.index.get_indexer(g) for g in groups.values()]
    chooses=[rng.random((10000,len(ids))).argsort(axis=1).argsort(axis=1) for ids in blocks]
    months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
    assert set(a.mes)<=set(months)
    agg=np.array([a.mes.values==m for m in months]).astype(int)
    mboot=np.random.default_rng(101230).integers(0,36,(10000,36))
    rows=[];pair=[];detail=[];annual=[];pcs=[];mths=[];recs=[]
    for k,w in wait.items():
        z=net[k]
        assert (10000+np.r_[0,z.cumsum()[:-1]] >= 100*bench.loc[a.index,'compra'].values+1-1e-6).all()
        late=np.where(cut&~w,a.FLnet,a.HLnet)
        stress=z-2-np.where(cut&~w,a.Fcross,a.Hcross)
        both=late-2-np.where(cut&~w,a.FLcross,a.HLcross)
        diff=z-net['V9']
        ii=int(z.argmin())
        prefix=dict(muestra=label,metodo=k)
        rows.append(dict(**prefix,n=n,observados=cut.sum(),espera=w.sum(),ganan=(z>0).sum(),neto=z.sum(),peor=z.min(),activo=a.ticker.iloc[ii],dia=a.dia.iloc[ii],rescates=(target&w).sum(),sacrificios=((h>0)&(z<=0)).sum(),salvadas=((h<=0)&(z>0)).sum(),estres=stress.sum(),demora=late.sum(),doble=both.sum(),sin_mejor_dia_vs9=diff.sum()-diff.max(),NVDA=z[a.ticker=='NVDA'].sum(),sin_entrenar_activo=other[:,names.index(k)].sum() if k in names else z.sum(),aciertos_salidas=((w&(h>v))|(~w&(h<v))).sum(),empates=((h==v)&cut).sum(),MAE=abs((h-v)[cut]-p[cut,names.index(k)]).mean() if k in names else None))
        for year in (2024,2025,2026):
            sel=a.year.values==year
            annual.append(dict(**prefix,year=year,n=sel.sum(),neto=z[sel].sum(),peor=z[sel].min(),rescates=(target&sel&w).sum()))
        for month,s in zip(months,agg@z):
            mths.append(dict(**prefix,mes=month,neto=s))
        for ref in ['V4','V8','V9','V9C']:
            b=net[ref]
            sm=agg@(z-b)
            low,hi=np.quantile(sm[mboot].sum(axis=1),[.025,.975])
            pair.append(dict(**prefix,vs=ref,neto=(z-b).sum(),cambios=(w!=wait[ref]).sum(),recupera=((z>0)&(b<=0)).sum(),pierde=((z<=0)&(b>0)).sum(),mejoras=(z-b).clip(min=0).sum(),deterioros=(z-b).clip(max=0).sum(),inf=low,sup=hi))
        if k in names:
            rn=np.full(10000,v.sum());rr=np.zeros(10000)
            for ids,c in zip(blocks,chooses):
                pick=(c<w[ids].sum())
                rn+=(pick*(h-v)[ids]).sum(axis=1)
                rr+=(pick*target[ids]).sum(axis=1)
            r=dict(**prefix,media_azar=rn.mean(),azar_iguala_supera=np.mean(rn>=z.sum()),rescates_azar=rr.mean(),azar_igual_mas_rescates=np.mean(rr>=(target&w).sum()))
            if k in names[2:]:
                nz=netnull[:,names[2:].index(k)]
                r.update(media_permutada=nz.mean(),permutada_iguala_supera=np.mean(nz>=z.sum()),p95_permutada=np.quantile(nz,.95))
            pcs.append(r)
        for j,i in enumerate(a.index):
            row=a.loc[i]
            detail.append(dict(**prefix,i=i,dia=row.dia,ticker=row.ticker,contrato=bench.loc[i,'contrato'],revisable=int(cut[j]),sale=row.Fhm if cut[j] and not w[j] else row.Hhm,neto=z[j],estres=stress[j],demora=late[j],efecto_vs9=diff[j],pronostico=p[j,names.index(k)] if k in names else None))
    for j,i in enumerate(a.index):
        if cut[j]:recs.append(dict(muestra=label,i=i,dia=a.loc[i].dia,ticker=a.loc[i].ticker,recuperable=target[j],**{k:z[j] for k,z in net.items()}))
    return rows,pair,detail,annual,pcs,mths,recs
def main():
    a=decode()
    for tag in ['V4','V7','V8','V9','V10']:run(a,tag)
    df=assemble()
    rng=np.random.default_rng(101231)
    groups=[evaluate(*validate(a,df,ex,rng)) for ex in [False,True]]
    for f,ls in zip(['resumen','pareadas','detalle','anual','placebos','mensual','decisiones'],zip(*groups)):
        t=pd.DataFrame(ls[0]+ls[1])
        save(t,f)
        if f=='resumen':print(t.to_string(index=False))
if __name__=='__main__':main()
