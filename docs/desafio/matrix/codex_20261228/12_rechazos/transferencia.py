from cinta import *
def intervals():
    x=pd.read_csv(D/'operaciones.csv')
    v=pd.read_csv(D/'revalidaciones.csv')
    comp=pd.read_csv(D/'elecciones.csv')
    concord=pd.read_csv(D/'concordancia.csv')
    cfg=['MEC','APR','ORD']
    months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
    rnd=np.random.default_rng(20261228).integers(0,36,(10000,36))
    rows=[]
    def band(label,t,z):
        f=pd.DataFrame({'x':np.asarray(z,dtype=float),'m':t.dia.str[:7].to_numpy()})
        agg=f.groupby('m').x.agg(['size','sum']).reindex(months,fill_value=0)
        n=agg['size'].to_numpy()[rnd].sum(1)
        s=agg['sum'].to_numpy()[rnd].sum(1)
        l,h=np.quantile(s[n>0]/n[n>0],[.025,.975]) if (n>0).any() else (np.nan,np.nan)
        rows.append(dict(medida=label,n=len(f),media=f.x.mean(),inf=l,sup=h))
    band('acierto_orden_matrix',concord,concord.pred)
    band('acierto_orden_impulso',concord,concord.impulso)
    band('diferencia_orden',concord,concord.pred-concord.impulso)
    band('diferencia_orden_apr',concord,concord.ajustada-concord.pred)
    for l,z in [('todas',comp),('discrepan',comp[comp.distinto]),('ambas_discrepan',comp[comp.distinto&comp.ambos])]:
        band('USD_ORD_MEC_'+l,z,z.ventaja_orden)
    band('USD_APR_SIN',comp,comp.ventaja_aprendizaje)
    band('mejora_error_vs_cero',v,v.neto.abs()-(v.neto-v.pred).abs())
    w=v[v.n>0]
    band('mejora_error_apr_con_historia',w,(w.neto-w.pred).abs()-(w.neto-w.ajustada).abs())
    save(pd.DataFrame(rows),'intervalos_diagnostico')
    components=[]
    for k in cfg:
        a=x[(x.brazo==k)&x.nueva]
        for group,b in [('todos',a),*a.groupby('grupo'),*a.groupby('anio')]:
            components.append(dict(brazo=k,grupo=group,n=len(b),activos=b.ticker.nunique(),medio=b.medio.sum(),cruce=b.cruce.sum(),comisiones=2*len(b),neto=b.neto.sum(),peor=b.neto.min(),ganadoras=(b.neto>0).sum()))
            assert equal(b.medio.sum()-b.cruce.sum()-len(b)*2,b.neto.sum())
    save(pd.DataFrame(components),'atribucion')
    con=concord.groupby(concord.dia.str[:4]).agg(sesiones=('i','size'),pares=('pares','sum'),matrix=('pred','mean'),mecanico=('impulso','mean'),ajustada=('ajustada','mean')).reset_index()
    save(con,'orden_anual')
    # Comparing forecast-based ranking to a mechanical rule on shared dates.
    h=x[x.nueva & (x.brazo.isin(['MEC','ORD']))]
    cols=['i','ticker','contrato','neto','compra','venta','entrada','salida']
    shared=h[h.brazo=='MEC'][cols].merge(h[h.brazo=='ORD'][cols],on='i',suffixes=['_M','_O'])
    same=shared[shared.ticker_M==shared.ticker_O]
    for col in cols[2:]:assert same[col+'_M'].eq(same[col+'_O']).all()
    print('MEC ORD comunes',len(shared),'idénticas',len(same),'discrepan',len(shared)-len(same))
    split=[]
    for lbl,r in [('misma',comp[~comp.distinto]),('solo MEC',comp[comp.MEC_tipo.notna() & comp.ORD_tipo.isna()]),('solo ORD',comp[comp.ORD_tipo.notna() & comp.MEC_tipo.isna()]),('distinta con ambas',comp[comp.distinto & comp.ambos]),('distinta sin entrar',comp[comp.distinto & comp.MEC_tipo.isna() & comp.ORD_tipo.isna()])]:
        split.append(dict(tipo=lbl,n=len(r),mec=r.MEC.sum(),ord=r.ORD.sum(),ventaja=r.ventaja_orden.sum()))
    assert sum(s['n'] for s in split)==len(comp)
    save(pd.DataFrame(split),'comparacion_pareada')
if __name__=='__main__':intervals()

