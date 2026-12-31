from prep import *
import pandas as pd,numpy as np
import sys
R=Path('resultado')/sys.argv[1]
def df(k):return pd.read_csv(R/(k+'.csv'))
d=df('operaciones')
c=df('comparacion').set_index('modelo')
assert len(c)==32 and not d.duplicated(['modelo','id']).any()
assert np.allclose(d.bruto-d.spread-d.comision,d.neto)
assert np.allclose(d.neto-d.spread-d.comision,d.estres)
for k,u in d.groupby('modelo'):
    u=u.sort_values('id')
    assert all(u.minuto.isin([615,735,855]))
    assert all(u.fecha.between(*[(20220101,20261228),(20190101,20211231)][int(sys.argv[1]=='ANT')]))
    assert all(u.desembolso.between(0,1000))
    eq=np.r_[10000,10000+np.cumsum(u.neto)]
    assert all(eq[:-1]>=u.desembolso)
    assert all((u.fecha!=u.fecha.shift(1))|(u.minuto>=u.minuto.shift(1)+u.salida.shift(1)))
    r=c.loc[k]
    assert np.allclose([len(u),u.neto.sum(),u.neto.min(),u.estres.sum(),100*(1-eq/np.maximum.accumulate(eq)).max(),(u.neto>0).mean()*100],[r.ops,r.neto,r.peor,r.estres,r.DD,r.win])

    assert np.allclose(u.bid-u.ask-u.comision,u.neto)
    assert u.salida.min()>=60
for _,r in df('atribucion').iterrows():
    assert np.isclose(c.loc[r.modelo].neto-c.loc[r.base].neto,r.evita-r.sacrifica)
    assert np.isclose(c.loc[r.modelo].estres-c.loc[r.base].estres,r.delta_x2)
    assert r.descarta+c.loc[r.modelo].ops==c.loc[r.base].ops
tab=df('cinta').set_index('id')
g=df('rejillas')
for lab in ['D','S']:
    for _,r in g[g.instante==lab].iterrows():
        x=tab.loc[r.id]
        v=np.array([r['m'+str(t)] for t in range(16)])
        if np.isnan(v).any():
            assert pd.isna(x['y'+lab]);continue
        assert v[0]==x.neto
        assert x[lab+'rango']==1+(v>v[0]).sum()
        assert x['y'+lab]==int((v[0]>0 or lab=='S') and v[0]>np.median(v[1:]))
for _,r in df('prediccion').iterrows():
    sel=tab if r.base=='V5-B' else tab[tab['T']==1]
    p='p'+r.factor;y='y'+r.factor;h='ref'+r.factor
    z=sel.dropna(subset=[p,y,h])
    assert len(z)==r.pares
    if len(z):
        assert np.isclose(np.mean((z[p]-z[y])**2),r.brier)
        assert np.isclose(np.mean((z[h]-z[y])**2),r.referencia)
for j,r in enumerate(c.itertuples()):
    ids=tab[(tab.acepta&(1<<(j%16))>0)&((j<16)|(tab['T']==1))].index
    assert np.array_equal(ids,d[d.modelo==r.Index].id)
if sys.argv[1]=='V13':assert (df('conciliacion').drop(columns=['id','modelo']).abs().sum()<.001).all()
print('PASS',len(c),'portfolios',len(d),'rows',d.id.nunique(),'timestamps',len(df('intervalos')),'contrasts')
