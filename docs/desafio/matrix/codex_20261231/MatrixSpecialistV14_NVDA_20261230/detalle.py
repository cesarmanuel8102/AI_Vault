import sys,pandas as pd
from pathlib import Path
t=sys.argv[1];p=Path('resultado')/t
d=pd.read_csv(p/'operaciones.csv')
b=d.loc[d.modelo=='V13-A'].set_index('id')
r=[]
for a in ['A','B','C','AC','ABC','D','ABCD','Ridge_t']:
    w=d.loc[d.modelo==a].set_index('id')
    n=w.operada==0
    v=b.neto[n]
    late=(w.j>0)&~n
    z=w.neto-b.neto
    r.append(dict(modelo=a,excluye_G=(v>0).sum(),importe_G=v[v>0].sum(),excluye_P=(v<0).sum(),importe_P=v[v<0].sum(),espera=late.sum(),difEspera=z[late].sum(),difResto=z[~n&~late].sum(),mayor_sacrificio=v.max(),salva=((w.neto>0)&(b.neto<0)).sum(),invierte=((w.neto<0)&(b.neto>0)).sum()))
a=pd.DataFrame(r)
print(a.to_string(index=False))
a.to_csv(p/'atribucion.csv',index=False)
c=pd.read_csv(p/'comparacion.csv').set_index('modelo')
print(c.loc[['ABC','ABCD','D','AC'],['neto_lo','neto_hi','estres_aj_lo','estres_aj_hi','estres_sin_mejor']].round(2))
print(pd.read_csv(p/'anual.csv').pivot(index='mes',columns='modelo',values='neto')[['V13-A','ABC','C','AC','D','ABCD']])
print(b.nlargest(4,'neto')[['tipo','neto']]);print(b.nsmallest(1,'neto')[['tipo','neto']]);print('missing',d.retraso.sum())

