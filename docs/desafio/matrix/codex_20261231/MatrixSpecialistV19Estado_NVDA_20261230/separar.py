from prep import *
import numpy as np,pandas as pd,sys
r=Path("resultado")/sys.argv[1]
o=pd.read_csv(r/"operaciones.csv")
effects=[]; splits=[]
for mode in ("Compra1","Compra6"):
    ctrl=o[(o.compra==mode)&(o.modelo=='Fija60')].set_index('id')
    a=o[(o.compra==mode)&(o.operada==1)].copy()
    a['base']=a.id.map(ctrl.neto)
    a['efecto']=a.neto-a.base
    a['ahorra']=a.efecto.clip(lower=0)
    a['cede']=a.efecto.clip(upper=0)
    a['cambio_no_ganadoras']=a.efecto.where(a.base<=0,0)
    a['cambio_ganadoras']=a.efecto.where(a.base>0,0)
    a['primera']=a.objetivo.eq(17)
    a['tope']=a.objetivo.eq(90)
    a['intermedia']=~a.primera&~a.tope
    a['conserva']=a.neto.where((a.base>0)&(a.neto>0),0)
    for keys,g in a.groupby(['modelo','tipo']):
        effects.append(dict(compra=mode,modelo=keys[0],tipo=keys[1],n=len(g),**{k:g[k].sum() for k in ['base','neto','efecto','ahorra','cede','cambio_no_ganadoras','cambio_ganadoras','primera','intermedia','tope']}))
    for model,g in a.groupby('modelo'):
        for nm,q in [('total',g),('primera',g[g.primera]),('posterior',g[~g.primera])]:
            splits.append(dict(compra=mode,modelo=model,grupo=nm,n=len(q),**{k:q[k].sum() for k in ['base','neto','efecto','ahorra','cede','cambio_no_ganadoras','cambio_ganadoras','primera','intermedia','tope']}))
for file,rows in [('mecanismo',effects),('coste_aviso',splits)]:
    d=pd.DataFrame(rows)
    d.to_csv(r/(file+'.csv'),index=False)
    print(d.query('compra=="Compra6" and modelo in ["H1+H3","H1+H2+H3+H4"]').to_string(index=False))
