import pandas as pd
from pathlib import Path
import numpy as np
R=Path("resultado")
d=pd.read_csv(R/'operaciones.csv')
def arm(k):
    t=d[d.modelo==k].set_index('id')[['fecha','minuto','tipo','K','dte','desembolso','neto','estres','comision','spread','bruto','ev_ref','ev_max']]
    return t
p=arm("V5-B")
tabs=[]
for k in ['ABCD','A','B','C','D','C_media']:
    u=arm(k)
    j=u.join(p,lsuffix='_8',rsuffix='_5',how='outer')
    j['dif']=j.neto_8.fillna(0)-j.neto_5.fillna(0)
    j['modelo']=k
    assert np.isclose(j.dif.sum(),u.neto.sum()-p.neto.sum())
    j['tipo_5']=j.tipo_5.fillna('efectivo');j['tipo_8']=j.tipo_8.fillna('efectivo')
    tabs.append(j)
allrows=pd.concat(tabs).reset_index()
allrows.to_csv(R/'atribucion.csv',index=False)
allrows.groupby(['modelo','tipo_5','tipo_8']).dif.agg(['sum','size']).to_csv(R/'transiciones.csv')
for k in ['A','B','C','ABCD','C_media']:
    z=arm(k)
    z=z.loc[z.index.difference(p.index)]
    print(k,len(z),z.neto.sum(),(z.neto>0).sum(),z.bruto.sum(),z.comision.sum(),z.spread.sum(),z.estres.sum(),z.ev_ref.sum())
z=arm('D');s=(z.K!=p.K)|(z.dte!=p.dte)
print('D switched',s.sum(),(z[s].ev_max-z[s].ev_ref).sum(),(z[s].neto-p[s].neto).sum())

