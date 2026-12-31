from prep import *
import numpy as np,pandas as pd,sys
r=Path('resultado')/sys.argv[1]
a=pd.read_csv(r/'efecto.csv')
rows=[]
for m,g in a[(a.operada==1)&(a.grupo=='antes')&a.diferencial_predicho.notna()].groupby('compra'):
    for v,cond in [('bid_maximo',g.retroceso.eq(0)),('bid_sube',g.pendiente15.gt(0)),('ganancia',g.beneficio_rel.gt(0)),('acelera',g.aceleracion.gt(0))]:
        for yes,b in g.groupby(cond):
            y=b.efecto
            rows.append(dict(compra=m,variable=v,cumple=int(yes),n=len(b),ayuda=y.gt(0).sum(),dana=y.lt(0).sum(),mejora=y.sum(),mediana=y.median(),mayor_ahorro=y.max(),mayor_coste=y.min()))
b=pd.DataFrame(rows)
b.to_csv(r/'contradicciones.csv',index=False)
print(b[b.compra=='Compra6'].to_string(index=False))
