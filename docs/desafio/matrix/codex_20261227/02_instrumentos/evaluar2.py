from medir import *
import time,sys
def muestras(x):
    a=x[x.arm=='ORI']
    count=x.groupby('id').arm.nunique()
    paired=x[x.id.isin(a.id)&x.id.isin(count[count>=2].index)]
    return dict(principal=paired,completas=x[x.id.isin(count[count==len(ARMS)].index)])
def precision(x):
    v=x[x.arm=='ORI'].copy()
    if not len(v):return {'n':0}
    out=dict(n=len(v))
    for k in ['v1','v2','v1congelada']:
        v['err'+k]=(v.ret-v[k])**2
        out['mse_'+k]=v['err'+k].mean()
        out['signo_'+k]=((v.ret>0)==(v[k]>0)).mean()
    out['mejora']=1-out['mse_v2']/out['mse_v1'] if out['mse_v1']>0 else np.nan
    out['brier']=((v.prob-v.cola.astype(float))**2).mean()
    out['brier_const']=((v.base-v.cola.astype(float))**2).mean()
    out['extremos']=int(v.cola.sum())
    out['extremos_detectados']=int((v.cola&(v.prob>v.base)).sum())
    out['ganadoras_vetadas_cola']=int(((v.ret>0)&(v.prob>v.base)&(v.v2>0)).sum())
    m=v.groupby(v.dia.dt.to_period('M'))[['errv1','errv2']].sum().to_numpy()
    rng=np.random.default_rng(20261226)
    boot=m[rng.integers(0,len(m),(5000,len(m)))].sum(1)
    b=boot[boot[:,0]>0]
    if len(b):out['li'],out['ls']=np.quantile(1-b[:,1]/b[:,0],[.025,.975])
    out['meses']=len(m)
    return out
def sim(x,label):
    o=x[x.arm=='ORI']
    rows=[];ops=[]
    methods=[('sin_filtro',o,'sin'),('V1_congelada',o,'v1congelada'),('V1',o,'v1'),('V2_original',o,'ajustada'),('V2',x,'rank'),('efectivo',o.iloc[:0],'sin')]
    for name,b,k in methods:
        for stress in [False,True]:
            z=cuenta(b,k,stress)
            if len(z):
                assert z.id.is_unique and np.allclose(10000+z.pnl.cumsum(),z.saldo)
                assert all(z.inicio.iloc[j]>z.fin.iloc[j-1] for j in range(1,len(z)))
                ops.append(z.assign(variante=label,modelo=name,stress=stress))
            for year,v in [('global',z),('2025',z[z.anio==2025]),('2026',z[z.anio==2026])]:
                pnl=v.pnl.astype(float)
                eq=np.r_[10000.,10000.+pnl.cumsum().to_numpy()]
                rows.append(dict(variante=label,modelo=name,stress=stress,periodo=year,n=len(v),neto=pnl.sum(),peor=pnl.min(),ganadoras=int((pnl>0).sum()),extremas=int(v.cola.sum()),comisiones=v.fee.sum(),sin_mejor=pnl.sum()-max(0,pnl.max()),dd_realizado=(eq/np.maximum.accumulate(eq)-1).min() if year=='global' else None))
    return rows,ops
def compilar():
    path=Path('resultado');path.mkdir(exist_ok=True)
    a=cinta();new=[];stats=[];log=[]
    for arm in ARMS:
        x,r,m=extraer_brazo(arm,a)
        stats.append(r);log.append(m);new.append(x)
    q=pd.DataFrame(stats)
    q.to_csv(path/'conciliacion.csv',index=False)
    pd.concat(log).to_csv(path/'cobertura.csv',index=False)
    if (q.delta.abs()>.011).any() or (q.dif_fee.abs()>.011).any() or q.sin_tag.sum() or q.residuo.sum():
        raise ValueError('Revisar conciliacion antes de usar resultados')
    x=pd.concat(new,ignore_index=True).join(a,on='id',validate='many_to_one')
    assert not x.duplicated(['id','arm']).any()
    x.to_csv(path/'episodios.csv',index=False)
    assert x.groupby('id').spot.nunique().max()==1
    x[x.tension.isna()].to_csv(path/'sin_coste_tension.csv',index=False)  # cuenta aborts if unknown cost is actually required
    pred=[];res=[];trades=[];alts=[]
    cortes=[('principal',x),('sin_Yoel',x[~x.familia.isin(['YC','YE'])]),('sin_DIR',x[x.familia!='DIR']),('sin_cortos',x[~((x.arm=='SUB')&(x.lado<0))])]
    for label,b in cortes:
        if b[(b.anio==2024)&(b.arm=='ORI')].empty:continue
        y=predecir(b)
        groups=muestras(y)
        if label=='principal':
            y.to_csv(path/'predicciones.csv',index=False)
            for arm in ARMS[1:]:
                z=y[y.arm==arm].set_index('id').join(y[y.arm=='ORI'].set_index('id')[['ret','neto','contrato']],how='inner',rsuffix='_ori')
                alts.append(dict(arm=arm,n=len(z),identicas=(z.contrato==z.contrato_ori).sum(),promedio_retorno=z.ret.mean(),retorno_original=z.ret_ori.mean(),neto_promedio=z.neto.mean(),neto_promedio_original=z.neto_ori.mean(),peor=z.neto.min(),n_tardias=sum(z.minutos>60)))
        for name,z in groups.items():
            if label!='principal' and name!='principal':continue
            var=name if label=='principal' else label
            for year,sub in [('global',z),('2025',z[z.anio==2025]),('2026',z[z.anio==2026])]:
                pred.append(dict(variante=var,periodo=year,**precision(sub)))
            rows,ops=sim(z,var)
            res.extend(rows);trades.extend(ops)
    pr=pd.DataFrame(pred);ca=pd.DataFrame(res);tt=pd.concat(trades,ignore_index=True)
    pr.to_csv(path/'prediccion.csv',index=False);ca.to_csv(path/'economia.csv',index=False)
    tt.to_csv(path/'cartera.csv',index=False);pd.DataFrame(alts).to_csv(path/'pares.csv',index=False)
    p=pr[pr.variante=='principal'].set_index('periodo')
    c=ca[ca.variante=='principal'].set_index(['periodo','modelo','stress'])
    ok=True
    for period in ['2025','2026','global']:
        ok=ok and p.loc[period,'mejora']>0
        for s in [False,True]:
            ok=ok and c.loc[(period,'V2',s),'neto']>max(0,c.loc[(period,'V1',s),'neto'],c.loc[(period,'V1_congelada',s),'neto'])
    lines=['# Matrix V2 · selección de instrumento sobre señales emparejadas','','2024 inicia entrenamiento. Trimestres de 2025 y 2026 hasta el 18 de diciembre evaluados solo con cierres previos. Simulación local con fills de siete backtests de QC, sin órdenes al broker. Una estructura o una acción, misma decisión y 60 minutos de horizonte objetivo. Los costes afectan al saldo y a la secuencia.','','## Predicción de retorno sobre riesgo en el contrato original','','|Año|N|Error V1|Error V2|Mejora|Acierto V1|Acierto V2|','|---|---:|---:|---:|---:|---:|---:|']
    for k,r in p.iterrows():lines.append(f'|{k}|{r.n:.0f}|{r.mse_v1:.5f}|{r.mse_v2:.5f}|{r.mejora:.2%}|{r.signo_v1:.2%}|{r.signo_v2:.2%}|')
    r=p.loc['global']
    lines+=['',f'Intervalo descriptivo de mejora del 95 % por {r.meses:.0f} meses, {r.li:.2%} a {r.ls:.2%}. Brier de pérdidas extremas {r.brier:.4f} frente a {r.brier_const:.4f} para la tasa de entrenamiento. Detectadas {r.extremos_detectados:.0f} de {r.extremos:.0f}. El control de cola excluye {r.ganadoras_vetadas_cola:.0f} ganadoras con pronóstico positivo.','','## Cuenta reconstruida con 10.000 USD, una operación simultánea','','|Método|Entradas|Neto USD|Peor USD|Neto bajo tensión USD|','|---|---:|---:|---:|---:|']
    for name in ['efectivo','sin_filtro','V1_congelada','V1','V2_original','V2']:
        b=c.loc[('global',name,False)];s=c.loc[('global',name,True)]
        lines.append(f'|{name}|{int(b.n)}|{b.neto:.2f}|{b.peor:.2f}|{s.neto:.2f}|'.replace('|nan|','|—|'))
    lines+=['','V1 congelada conserva los pronósticos históricos aunque el horizonte cambia. V1 recalibra el método de V1 al nuevo objetivo. V2 original usa el predictor de cola sobre el contrato original. V2 selecciona una estructura por puntuación positiva. Tensión repite comisiones más media horquilla adicional por lado. Efectivo al 0 %.','',
    'La condición para investigar tamaño adaptativo se cumple.' if ok else 'No se cumple la condición para aumentar tamaño. Se mantiene una unidad.',
    '','Las cuentas y el selector se reconstruyen con operaciones individuales, sin mezclar patrimonios. Las señales proceden de operaciones históricas ejecutadas, no de todas las oportunidades. No hay control prospectivo. La venta corta carece de confirmación de préstamo. Los escenarios sin sonda DIR, sin Yoel, sin venta corta del subyacente y completos permiten medir dependencia. El horizonte original de las estrategias varía y no es comparable directamente con 60 minutos. El orden de señales simultáneas sigue la regla de puntuación y desempate del protocolo.','',
    '## Corridas QC','','|Brazo|Proyecto y backtest|Cierres|Salidas posteriores a 60 min|','|---|---|---:|---:|']
    for v in stats:lines.append('|{arm}|[{projectId} / {backtestId}](https://www.quantconnect.com/project/{projectId}/{backtestId})|{cierres}|{tardias}|'.format(**v))
    lines+=['','[Protocolo](../PROTOCOLO.md) · [Conciliación](conciliacion.csv) · [Comparación pareada](pares.csv) · [Carteras](economia.csv) · [Predicción](prediccion.csv) · [Cobertura](cobertura.csv)']
    (path/'INFORME.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print('FIN',r.n,'tamaño',ok,flush=True)
if __name__=='__main__':
    if 'espera' in sys.argv:
        for _ in range(1440):
            if all(Path(k+'.orders.json').exists() for k in ARMS):break
            if any(Path(k+'.failed.json').exists() for k in ARMS):raise RuntimeError('Revisar QC')
            time.sleep(60)
        else:raise TimeoutError('24 horas')
    compilar()
