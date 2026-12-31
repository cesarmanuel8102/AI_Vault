from prep import *
import pandas as pd,numpy as np,sys
R=Path('resultado')/sys.argv[1]
a=pd.read_csv(R/'efecto.csv')
a=a[a.operada==1].copy()
sc=['diferencial_predicho','beneficio_rel','pendiente15','retroceso','edad_pico','aceleracion']
cut=[];win=[]
for mode,g in a.groupby('compra'):
    valid=g.diferencial_predicho.notna()
    for k,q in {'antes':g[(g.grupo=='antes')&valid],'todas':g[valid]}.items():
        for v in sc:
            x=q[v];y=q.efecto
            r=x.rank().corr(y.rank()) if x.nunique()>1 and y.nunique()>1 else None
            cut.append(dict(compra=mode,grupo=k,variable=v,n=x.count(),mediana=x.median(),ayuda=x[y>0].median(),perjudica=x[y<0].median(),rho_efecto=r))
    for name,q in [('total',g),('sin_prediccion',g[~valid]),('senal_temprana',g[(g.grupo=='antes')&valid]),('positivo',g[g.beneficio_rel>0]),('no_positivo',g[g.beneficio_rel<=0])]:
        if not len(q):continue
        t=q.minuto_pico-q.objetivo
        win.append(dict(compra=mode,grupo=name,n=len(q),mejor=(q.efecto>0).sum(),peor=(q.efecto<0).sum(),mejora=q.efecto.sum(),pico_igual=(q.brecha==0).sum(),antes_pico=q.antes.sum(),despues_pico=q.despues.sum(),mediana_adelanto=t.median(),mediana_brecha=q.brecha.median(),brecha=q.brecha.sum(),prediccion_ausente=q.diferencial_predicho.isna().sum()))
for f,k in [(cut,'variables'),(win,'avisos')]:
    d=pd.DataFrame(f)
    d.to_csv(R/(k+'.csv'),index=False,float_format='%.10g')
    print(d[(d.compra=='Compra6')&(d.grupo!='todas')].round(4).to_string(index=False))
b=a[a.compra=='Compra6'].sort_values('efecto')
print(b.iloc[[0,-1]][['fecha','tipo','t','objetivo','neto','base','pico','minuto_pico']+sc].round(4).to_string(index=False))
