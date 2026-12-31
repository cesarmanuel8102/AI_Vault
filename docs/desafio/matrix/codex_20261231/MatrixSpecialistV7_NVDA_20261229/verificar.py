from prep import *
import pandas as pd
import numpy as np
import sys
tag=sys.argv[1]
p=Path("resultado")
def df(k):return pd.read_csv(p/(k+'.csv'))
x=df('operaciones');c=df('comparacion').set_index('modelo')
q=js(tag+".qc.json")["runtimeStatistics"]
assert sha(tag+".datos")==read(tag+'.sha256')
assert read('V7.py').replace('self.label_(m)','self.label_(d,m)')==read(tag+'.py')
assert not x.duplicated(['id','modelo']).any()
assert (x.fecha.between(20220101,20261228)).all()
assert (x.minuto.isin([615,735,855])).all()
assert (x.salida.between(60,389)).all()
assert (x.desembolso>0).all()
if Path(tag+'.alt').exists():
    assert sha(tag+".alt")==read(tag+'.alt.sha256')
    a=df('candidatos')
    z=x.merge(a,on=['id','banda','strike','dte'],how='left',suffixes=('','2'),validate='many_to_one')
    assert (z.estado.isin(['valorable','IV ausente'])).all()
    assert (z.K.astype(str)==z.K2.astype(str)).all()
    assert np.allclose(z[z.estado=='valorable'].EV,z[z.estado=='valorable'].ev,atol=.0001)
for k,r in c.iterrows():
    u=x[x.modelo==k].sort_values('id')
    assert len(u)==r.ops
    assert np.allclose([u.neto.sum(),u.neto.min(),u.estres.sum(),u.neto.gt(0).mean()*100],[r.neto,r.peor,r.estres,r.win],equal_nan=True)
    eq=10000+np.r_[0,u.neto.cumsum()]
    assert abs(100*max((np.maximum.accumulate(eq)-eq)/np.maximum.accumulate(eq))-r.DD)<1e-5
    if 'D' in k and 'DTE' not in k:
        w=x[x.modelo==(k[:-1] or 'V5-B')].sort_values('id')
        cols=['id','desembolso','K','dte']
        assert u[cols].reset_index(drop=True).equals(w[cols].reset_index(drop=True))
        s=df('extensiones')
        assert np.isclose(u.neto.sum()-w.neto.sum(),s.loc[s.modelo==k,'cambio'].sum())
for _,r in df('cambios').iterrows():
    a,b=r.contraste.split(' vs ')
    assert np.isclose(c.loc[a].neto-c.loc[b].neto,r.delta_par+r.neto_extra-r.neto_excluido)
print('PASS',len(c),'arms',len(x),'rows',x.id.nunique(),'signal times',len(df('intervalos')),'contrasts')
