import pandas as pd,numpy as np
from pathlib import Path
D=Path('resultado')
def score():
    t=pd.read_csv(D/'predicciones.csv')
    b=t.groupby(t.dia.str[:7])
    z=b[['mae','mae_media','signo','signo_media']].sum()
    z['n']=b.size()
    a=z.reindex(pd.period_range('2024-01','2026-12',freq='M').astype(str),fill_value=0.)
    ix=np.random.default_rng(20261227).integers(0,36,(10000,36))
    res=[]
    for metric in ['mae','signo']:
        raw=a[metric].to_numpy()[ix].sum(1)
        ref=a[metric+'_media'].to_numpy()[ix].sum(1)
        n=a.n.to_numpy()[ix].sum(1)
        if metric=='mae':
            eff=(1-a.mae.sum()/a.mae_media.sum())*100
            delta=(1-raw[ref>0]/ref[ref>0])*100
        else:
            eff=(a.signo.sum()-a.signo_media.sum())/a.n.sum()*100
            delta=(raw[n>0]-ref[n>0])/n[n>0]*100
        l,h=np.quantile(delta,[.025,.975])
        res.append(dict(metrica=metric,n=len(t),mejora=eff,inf=l,sup=h))
    s=pd.DataFrame(res)
    s.to_csv(D/'incertidumbre_prediccion.csv',index=False)
    return s
if __name__=='__main__':print(score())

