from evaluar import *
def summary(z):
    t=z.neto
    out=dict(n=len(z),ganan=int((t>0).sum()),neto=t.sum(),peor=t.min(),mejor=t.max(),sin_mejor=t.sum()-max(0,t.max()),estres=z.estres.sum(),fees=len(t)*2)
    if len(t):out.update(dia_peor=z.loc[t.idxmin(),'dia'],contrato_peor=z.loc[t.idxmin(),'contrato'])
    return out
def close():
    d={};runs=[]
    for k in ['LIQ','BOTH','AMP','MAG','HIB']:
        t,m=verify(k)
        d[k]=t.set_index('i',drop=False)
        runs.append(m)
    old=d['LIQ'];pre=d.pop('BOTH')
    assert set(old.index)<=set(d['AMP'].index) and set(old.index)>=set(d['MAG'].index)
    assert set(d['HIB'].index)==set(pre.index)
    months=pd.DataFrame(index=pd.period_range('2024-01','2026-12',freq='M').astype(str))
    monthidx=np.random.default_rng(20261227).integers(0,36,(10000,36))
    changes=[];ann=[];econ=[];ci=[]
    for k,t in d.items():
        months[k]=t.groupby('mes').neto.sum().reindex(months.index,fill_value=0.).astype(float)
        for i in sorted(set(old.index)|set(t.index)):
            cat='nueva' if i not in old.index else 'omitida' if i not in t.index else 'comun'
            if cat=='comun':
                a=old.loc[i];b=t.loc[i]
                assert a.contrato==b.contrato and (a.salida,a.venta)==(b.salida,b.venta)
                ref=pre.loc[i] if k=='HIB' else a
                assert (ref.entrada,ref.compra)==(b.entrada,b.compra)
            if cat=='nueva':assert k=='AMP' and t.loc[i].origen in ['F','A'] and prior[i][3]=='CASH'
            x=old.loc[i].neto if i in old.index else 0.
            y=t.loc[i].neto if i in t.index else 0.
            changes.append(dict(brazo=k,i=i,dia=panel.loc[i].dia,tipo=cat,anterior=x,nuevo=y,diferencia=y-x))
        years=[]
        for y in range(2024,2027):years.append(dict(brazo=k,anio=y,**summary(t[t.anio==y])))
        ann.extend(years)
        lo=[]
        for base in ['CASH','LIQ']:
            if base==k:continue
            z=(months[k]-(0. if base=='CASH' else months[base])).to_numpy()
            sim=z[monthidx].sum(1)
            l,h=np.quantile(sim,[.025,.975])
            lo.append(l)
            ci.append(dict(brazo=k,referencia=base,delta=z.sum(),inf=l,sup=h,fraccion_positiva=(sim>0).mean()))
        r=summary(t)
        ok=k!='LIQ' and r['n']>=12 and min(lo)>0 and r['sin_mejor']>0 and all(min(j['neto'],j['estres'])>0 for j in years)
        econ.append(dict(brazo=k,**r,nuevas=len(set(t.index)-set(old.index)),omitidas=len(set(old.index)-set(t.index)),delta=r['neto']-old.neto.sum(),pasa=ok))
    h=hybrid().set_index('i').sort_index()
    assert h.neto.equals(d['HIB'].neto.sort_index()) or np.allclose(h.neto,d['HIB'].neto.sort_index())
    save(pd.DataFrame(econ),'economia');save(pd.DataFrame(ann),'anual')
    save(pd.DataFrame(changes),'diferencias');save(pd.DataFrame(ci),'intervalos')
    save(months.rename_axis('mes').reset_index(),'mensual');save(pd.DataFrame(runs),'corridas')
    save(pd.concat(d.values()),'operaciones')
    save(pd.DataFrame([dict(origen=src,**summary(d['AMP'][d['AMP'].origen==src])) for src in 'PSAF']),'origen')
    print(pd.DataFrame(econ).to_string(index=False))
if __name__=='__main__':close()

