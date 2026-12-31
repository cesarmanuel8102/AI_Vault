from prep import *
import pandas as pd,numpy as np
p=Path('resultado')
def df(name):return pd.read_csv(p/(name+'.csv'))
a=df('operaciones')
b=df('comparacion').set_index('modelo')
assert len(b)==19 and not a.duplicated(['modelo','id']).any()
assert a.minuto.isin([615,735,855]).all() and a.fecha.between(20220101,20261228).all()
assert a.desembolso.between(0,1000).all()
assert np.allclose(a.neto,a.bruto-a.comision-a.spread) and np.allclose(a.estres,a.neto-a.comision-a.spread)
for k,r in b.iterrows():
    x=a[a.modelo==k].sort_values('id')
    assert np.allclose([len(x),x.neto.sum(),x.neto.min(),x.estres.sum(),100*(x.neto>0).mean()],[r.ops,r.neto,r.peor,r.estres,r.win])
    e=np.r_[10000,10000+x.neto.cumsum()]
    assert np.isclose(100*max(1-e/np.maximum.accumulate(e)),r.DD)
for _,r in df('cambios').iterrows():
    i,k=r.contraste.split(' vs ')
    assert np.isclose(b.loc[i].neto-b.loc[k].neto,r.delta_par+r.neto_extra-r.ganancia_sacrificada+r.perdida_evitada)
for k in ['D','D_pareado','D_ratio']:
    x=a[a.modelo==k].set_index('id')
    y=a[a.modelo=='V5-B'].set_index('id').loc[x.index]
    assert (x.tipo==y.tipo).all() and (x.desembolso<=y.desembolso+.00001).all()
    if k=='D_pareado':assert (abs(x.delta.abs()-y.delta.abs())<=.1*y.delta.abs()+.0001).all()
for k in ('A','B','AB'):
    iv=df('intervalos')
    d=iv[(iv.contraste==k+' vs V5-B') & (iv.metrica=='signo')].iloc[0]
    v=df('prediccion').set_index('modelo')
    assert np.isclose((v.loc[k].signo-v.loc['V5-B'].signo)/100,d.cambio,atol=1e-8)
assert (df('conciliacion').drop(columns='id').abs().sum()<.001).all()
assert all((p/u).exists() for u in re.findall(r'\]\(([^)]+)\)',read(p/'INFORME.md')) if not u.startswith('http'))
print('PASS',len(a),'ledger rows',a.id.nunique(),'executed times, 19 arms')

