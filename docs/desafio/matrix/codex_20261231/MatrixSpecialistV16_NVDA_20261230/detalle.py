from prep import *
import pandas as pd,numpy as np,sys
tag=sys.argv[1]
R=Path('resultado')/tag
def data(k):return pd.read_csv(R/(k+'.csv'))
def summary(df,index):print(df.loc[index].round(4).to_string())
c=data('comparacion').set_index('modelo')
g=data('descartadas').set_index('modelo')
p=data('prediccion')
def pick(grp,task='TOTAL'):return p[(p.cohorte==grp)&(p.pregunta==task)].set_index('modelo')
s=pick('V13');v=pick('Resto')
a=c[['neto','estres']].join(s[['n','equilibrado','brier']]).join(g[['neto','estres']],rsuffix='_resto').join(v[['equilibrado','brier']],rsuffix='_resto')
a.to_csv(R/'factores.csv')
print(a.round(4).to_string())
print('Prueba primaria')
summary(c[['neto_13_lo','neto_13_hi','neto_5_lo','neto_5_hi','estres_13_aj_lo','estres_13_aj_hi','estres_5_aj_lo','estres_5_aj_hi','sin_dia0','sin_dia1','pierde_gan0','recupera0']],['ABCD','AB','Espera5','Comun','Contexto','AB_Contexto'])
sel=['ABCD','Comun','V13-A','Espera5']
w=data('operaciones')
if len(w):
    print(w.groupby(['modelo','tipo']).neto.sum().unstack().loc[sel])
    print(w.groupby(['modelo','objetivo']).operada.sum().unstack().loc[sel])
    print(data('anual').pivot(index='mes',columns='modelo',values='neto')[sel])
    print(p[(p.pregunta!='TOTAL')&(p.cohorte=='V13')&(p.modelo.isin(sel))][['pregunta','modelo','n','actua','equilibrado','acierto','brier']].round(3).to_string(index=False))
    for lab in ['V13-A','Espera5']:
        b=w[w.modelo==lab].set_index('id');z=w[w.modelo=='ABCD'].set_index('id')
        both=(b.operada>0)&(z.operada>0)
        e=(b.ask-z.ask)[both];l=(z.bid-b.bid)[both]
        print(lab,'paired',both.sum(),'buy',e.sum(),'sell',l.sum(),'fill effect',(z.neto-b.neto)[~both].sum())

