"""Recalcular con la evidencia publicada sin conexión a QC."""
from pathlib import Path
import numpy as np
import pandas as pd
from itertools import combinations

D=Path(__file__).resolve().parent/'resultado'
def table(name):return pd.read_csv(D/(name+'.csv'))
def agree(x,y):
    if not np.allclose(x,y,atol=1.e-5,rtol=1.e-6,equal_nan=True):raise ValueError((x,y))
def ranking(d,score):
    days=[]
    for _,s in d.groupby('i'):
        pairs=[]
        for (a,y),(b,z) in combinations(s[[score,'neto']].values,2):
            if y!=z:pairs.append(.5+.5*np.sign((a-b)*(y-z)))
        if pairs:days.append(np.mean(pairs))
    return np.mean(days)
def run():
    t=table('comparables')
    t['zero']=0.
    g=table('diagnostico')
    h=t.dropna(subset=['EV_estimado','ESC_estimado','EXT_estimado'])
    for k,s in [('AMP','pred'),('CERO','zero'),('EV','EV_estimado'),('ESC','ESC_estimado'),('COL','COL_estimado'),('EXT','EXT_estimado'),('CLASE','CLASE_estimado')]:
        sub='transferencia' if k=='CLASE' else 'comun'
        d=t.dropna(subset=[s]) if k=='CLASE' else h
        r=g[(g.metodo==k)&(g.segmento==sub)].iloc[0]
        agree(len(d),r.n)
        agree((d[s]-d.neto).abs().mean(),r.mae)
        agree(((d[s]>0)==(d.neto>0)).mean(),r.signo)
        agree(ranking(d,s),r.orden)
        if k not in ('AMP','CERO'):
            agree(((d[k+'_p']-(d.neto>0).astype(float))**2).mean(),r.brier)
            agree(((d[k+'_pt']-d.cola)**2).mean(),r.brier_cola)
        print(k,len(d),round(r.mae,3),round(r.signo,4),round(r.orden,4))
    for k in ['EV','ESC','COL','EXT']:
        s=table('pred_'+k)
        d=table('cartera')
        d=d[(d.brazo==k)&d.nueva]
        key=['i','ticker','tipo','neto']
        if set(map(tuple,s[s.opera==1][key].values))!=set(map(tuple,d[key].values)):raise ValueError(k)
        s['q']=pd.to_datetime(s.dia).dt.to_period('Q')
        for (quarter,symbol),b in s.groupby(['q','ticker' if k=='EXT' else 'brazo']):
            old=s[s.admisible&(s.q<quarter)]
            if k=='EXT':old=old[old.ticker!=symbol]
            if len(old)>=20 and (old.neto>0).nunique()==2:
                agree(b.nfit,len(old));agree(b.p0,(old.neto>0).mean())
            elif b.nfit.notna().any():raise ValueError(k)
        v=s[s.estimado>0]
        if k in ('COL','EXT'):v=v[v.pt<=v.pt0]
        pick=v.sort_values(['i','estimado','ticker'],ascending=[True,False,True]).drop_duplicates('i')
        if set(pick.index)!=set(s[s.candidato==1].index):raise ValueError(k)
    print('OK')
if __name__=='__main__':run()
