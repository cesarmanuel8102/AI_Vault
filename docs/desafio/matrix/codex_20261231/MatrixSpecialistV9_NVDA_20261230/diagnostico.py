from pathlib import Path
import pandas as pd
import numpy as np
p=Path("resultado")
d=pd.read_csv(p/'cinta.csv')
rows=[]
for name,j in [('AB',3),('ABCD',15)]:
    for z,b in [('Union',d),('Extras',d[(d.mascara&(1<<17))==0]),('V5-B',d[(d.mascara&(1<<17))>0])]:
        flag=(b.mascara&(1<<j))>0
        active=(b.cobertura&j)==j
        for key,m in [('total',flag|~flag),('con cobertura',active),('sin cobertura completa',~active),('2023-26',b.fecha>=20230101)]+[(str(y),b.fecha//10000==y) for y in range(2022,2027)]:
            u=b[flag&m]
            rows.append(dict(modelo=name,grupo=z,periodo=key,n=m.sum(),ops=len(u),neto=u.neto.sum(),estres=u.estres.sum(),mejor=u.neto.max(),peor=u.neto.min(),sin_mejor_dia=u.neto.sum()-u.groupby('fecha').neto.sum().max(),acierto=(flag[m]==(b.neto[m]>0)).mean()*100,siempre_no=(b[m].neto<=0).mean()*100))
r=pd.DataFrame(rows);r.to_csv(p/'diagnostico.csv',index=False,float_format='%.8g')
print(r[((r.grupo=='Union') | (r.grupo=='Extras')) & r.periodo.isin(['total','2023-26','sin cobertura completa','con cobertura'])].round(2).to_string(index=False))
print(d.nsmallest(2,'neto')[['fecha','minuto','tipo','K','dte','neto','cobertura','ev_AB','ev_ABCD']])
print(d.nlargest(3,'neto')[['fecha','minuto','tipo','K','dte','neto','cobertura','ev_AB','ev_ABCD']])
