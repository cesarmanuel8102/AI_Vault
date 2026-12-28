from ver import *
def profile(t):
    v=t.neto
    rec=dict(n=len(t),ganan=(v>0).sum(),neto=v.sum(),peor=v.min(),mejor=v.max(),sin_mejor=v.sum()-max(0.,v.max()),tension=t.tension.sum(),medio=t.medio.sum(),coste=t.ejecucion.sum(),fee=t.fee.sum())
    if len(t):
        rec['fecha_peor']=t.loc[v.idxmin(),'dia']
        rec['contrato_peor']=t.loc[v.idxmin(),'contrato']
    assert same(rec['medio']-rec['coste']-rec['fee'],rec['neto'])
    return rec
def changes(k,b,d):
    x=d[k].set_index('i');y=d[b].set_index('i')
    out=[]
    for i in sorted(set(x.index)|set(y.index)):
        cat='nueva' if i not in y.index else 'omitida' if i not in x.index else 'mismo' if x.loc[i,'contrato']==y.loc[i,'contrato'] else 'sustitucion'
        row=dict(arm=k,ref=b,i=i,tipo=cat)
        for a,t in [('nuevo',x),('antes',y)]:
            row[a]=t.loc[i,'neto'] if i in t.index else 0.
            if i in t.index:row.update(dia=t.loc[i,'dia'],grupo=t.loc[i,'grupo'],ticker=t.loc[i,'ticker'])
        row['delta']=row['nuevo']-row['antes']
        if cat=='mismo':
            row['entrada']=100*(y.loc[i,'compra']-x.loc[i,'compra'])
            row['salida']=100*(x.loc[i,'venta']-y.loc[i,'venta'])
            assert same(row['entrada']+row['salida'],row['delta'])
            if k=='LIQ' and b=='SCAN':assert same(row['delta'],0)
        out.append(row)
    a=pd.DataFrame(out)
    assert same(a.delta.sum(),x.neto.sum()-y.neto.sum())
    return a
def main():
    audit()
    _,_,meta=refs('AUD')
    p=proposal_table()
    d={};ev=[];runs=[meta]
    for k in ['SCAN','LIQ','LIM','BOTH']:
        t,e,m=check(k,p)
        d[k]=t.sort_values('dia');ev.append(e);runs.append(m)
        assert t.dia.is_unique and (t.compra*100+1<=10000+t.neto.cumsum().shift(1,fill_value=0)).all()
    from pareo import pares
    pares(d,dict(zip(d,ev)))
    save(pd.DataFrame(runs),'corridas')
    save(pd.concat(d.values()),'operaciones')
    save(pd.concat(ev),'eventos')
    s=pd.DataFrame([dict(arm=k,**profile(t)) for k,t in d.items()]).set_index('arm')
    s['delta_n']=s.n-s.loc['SCAN','n'];s['vs_SCAN']=s.neto-s.loc['SCAN','neto']
    save(s.reset_index(),'economia')
    years=[];groups=[];split=[]
    mont=pd.DataFrame(index=pd.period_range('2024-01','2026-12',freq='M').astype(str))
    for k,t in d.items():
        mont[k]=t.groupby('mes').neto.sum().reindex(mont.index,fill_value=0.)
        for y in ['2024','2025','2026']:
            years.append(dict(arm=k,anio=y,**profile(t[t.anio==y])))
        for g in ['P','S']:
            r=t[t.grupo==g]
            mont[k+g]=r.groupby('mes').neto.sum().reindex(mont.index,fill_value=0.)
            groups.append(dict(arm=k,grupo=g,**profile(r)))
            for y in ['2024','2025','2026']:split.append(dict(arm=k,grupo=g,anio=y,**profile(r[r.anio==y])))
    ann=pd.DataFrame(years)
    save(ann,'anual');save(pd.DataFrame(groups),'grupos_economia');save(pd.DataFrame(split),'grupos_anual')
    mont['CASH']=0.
    save(mont.rename_axis('mes').reset_index(),'mensual')
    tab=pd.concat([changes(x,y,d) for x,y in [('LIQ','SCAN'),('LIM','SCAN'),('BOTH','LIQ'),('BOTH','SCAN')]])
    save(tab,'cambios')
    save(tab.groupby(['arm','ref','tipo']).agg(n=('i','size'),previo=('antes','sum'),nuevo=('nuevo','sum'),delta=('delta','sum'),efecto_entrada=('entrada','sum'),efecto_salida=('salida','sum')).reset_index(),'atribucion')
    ix=np.random.default_rng(20261227).integers(0,36,(10000,36))
    cols=[]
    for k in list(d)+['LIQS','LIQP']:
        for b in ['CASH','SCAN','LIQ']:
            if k==b or (k.endswith(('S','P')) and b!='CASH'):continue
            delta=(mont[k]-mont[b]).to_numpy()
            lo,hi=np.quantile(delta[ix].sum(1),[.025,.975])
            cols.append(dict(arm=k,ref=b,delta=delta.sum(),inf=lo,sup=hi))
    ci=pd.DataFrame(cols)
    save(ci,'intervalos')
    v={}
    for k in ['LIQ','LIM','BOTH']:
        v[k]=bool(s.loc[k,'n']>=12 and s.loc[k,'sin_mejor']>0 and (ann.loc[ann.arm==k,['neto','tension']]>0).all().all() and ci.loc[(ci.arm==k)&ci.ref.isin(['CASH','SCAN']),'inf'].min()>0)
    (D/'veredicto.json').write_text(json.dumps(v,indent=2))
    print(s.to_string());print(v)
if __name__=='__main__':main()

