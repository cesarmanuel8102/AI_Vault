import sys
from pathlib import Path
import pandas as pd,numpy as np
def rankdata(x):return pd.Series(x).rank(method='average').to_numpy()
tag=sys.argv[1];R=Path('resultado')/tag
def auc(p,y):
    pos=y>0
    n=sum(pos);m=len(y)-n
    if not n*m:return np.nan
    return (sum(rankdata(p)[pos])-n*(n+1)/2)/(n*m)
def rho(p,y):
    if len(p)<2 or np.ptp(p)==0 or np.ptp(y)==0:return np.nan
    return np.corrcoef(rankdata(p),rankdata(y))[0,1]
t=pd.read_csv(R/'cinta.csv')
r=[]
for name,v in [('V5-B',t),('V10-C',t[t['T']==1])]:
    for c in ['D','S']:
        w=v.dropna(subset=['p'+c,'y'+c])
        p=w['p'+c].values; y=w['y'+c].values
        r.append(dict(base=name,factor=c,n=len(p),casos=sum(y),minimo=p.min() if len(p) else np.nan,maximo=p.max() if len(p) else np.nan,
         mediana=np.median(p) if len(p) else np.nan,auc=auc(p,y),auc_top4=auc(p,w[c+'top'].values),rho_rango=rho(p,-w[c+'rango'].values),rho_neto=rho(p,w.neto.values),rho_ventaja=rho(p,w[c+'delta_mediana'].values)))
d=pd.DataFrame(r);d.to_csv(R/'ordenacion.csv',index=False)
print(d.round(4).to_string(index=False))
