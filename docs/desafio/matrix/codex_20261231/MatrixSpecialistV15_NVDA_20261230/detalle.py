from prep import *
import pandas as pd,numpy as np,sys
t=sys.argv[1]
R=Path('resultado')/t
ops=pd.read_csv(R/'operaciones.csv')
d=ops.pivot(index='id',columns='modelo',values='neto')
def op(a):return ops.loc[ops.modelo==a].set_index('id')
b=op('V13-A')
annual=pd.read_csv(R/'anual.csv').pivot(index='mes',columns='modelo',values='neto')
print(annual[['V13-A','V14','A','B','C','D','ABCD','Espera5']])
print('comparacion')
print(pd.read_csv(R/'comparacion.csv').set_index('modelo').loc[['A','ABCD','Espera5'],['neto_lo','neto_hi','estres_lo','estres_hi','estres_aj_lo','estres_aj_hi','sin_mejor_dia','estres_sin_mejor','salvadas','invertidas']].round(2).to_string())
m=pd.read_csv(R/'marginales.csv')
print(m.groupby('factor').efecto.agg(['min','max','mean',lambda y:(y>0).sum()]))
r=[]
for k in ['A','B','C','D','ABCD','Espera5']:
    z=op(k)
    m=(b.operada==1)&(z.operada==1)
    delta=z.neto-b.neto
    y=delta[m]
    r.append(dict(arm=k,parejas=m.sum(),mejor=(y>0).sum(),peor=(y<0).sum(),ahorro=y.sum(),cobertura=delta[~m].sum(),mejor_caso=y.max(),peor_caso=y.min(),Gana_perdida=(z.neto[b.neto<0]-b.neto[b.neto<0]).sum(),Gana_ganancia=(z.neto[b.neto>0]-b.neto[b.neto>0]).sum()))
    if k=='ABCD':
        print(pd.concat([b.tipo,b.neto,z.neto.rename('v15'),z.salida,z.regla,delta.rename('dif')],axis=1).sort_values('dif').head(4))
pd.DataFrame(r).to_csv(R/'pareadas.csv',index=False)
print(pd.DataFrame(r).to_string(index=False))
print('USD',d[['V13-A','A','ABCD','Espera5']].groupby(b.tipo).sum())
print((d.Espera5-b.neto).nlargest(3))

