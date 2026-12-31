from prep import *
import pandas as pd,numpy as np
R=Path('resultado')
def df(k):return pd.read_csv(R/(k+'.csv'))
d=df('operaciones')
c=df('comparacion').set_index('modelo')
assert len(c)==35 and not d.duplicated(['modelo','id']).any()
assert np.allclose(d.bruto-d.spread-d.comision,d.neto)
assert np.allclose(d.neto-d.spread-d.comision,d.estres)
for k,u in d.groupby('modelo'):
    u=u.sort_values('id')
    assert all(u.minuto.isin([615,735,855]))
    assert all(u.fecha.between(20220101,20261228))
    assert all(u.desembolso.between(0,1000))
    eq=np.r_[10000,10000+np.cumsum(u.neto)]
    assert all(eq[:-1]>=u.desembolso)
    assert all((u.fecha!=u.fecha.shift(1))|(u.minuto>=u.minuto.shift(1)+u.salida.shift(1)))
    r=c.loc[k]
    assert np.allclose([len(u),u.neto.sum(),u.neto.min(),u.estres.sum(),100*(1-eq/np.maximum.accumulate(eq)).max(),(u.neto>0).mean()*100],[r.ops,r.neto,r.peor,r.estres,r.DD,r.win])
for _,r in df("atribucion").iterrows():
    assert np.isclose(c.loc[r.modelo].neto-c.loc[r.base].neto,r.evita-r.sacrifica)
    assert np.isclose(c.loc[r.modelo].estres-c.loc[r.base].estres,r.delta_x2)
    assert r.ops+r.rechaza==c.loc[r.base].ops
    assert np.isclose(c.loc[r.modelo].neto,r.neto_parcial+r.neto_activo)
tab=df('cinta')
assert len(tab)==330 and tab.V5.sum()==103
assert all(tab.cola==(tab.neto<=-.5*tab.desembolso))
for _,r in df('prediccion').iterrows():
    bit=1<<'ABCD'.index(r.factor)
    z=tab[((tab.cobertura&bit)>0)&(tab.salida==60)&((tab.V5==1)|(r.base=='Amplio'))]
    assert len(z)==r.n
    e={'A':(z.win-z.p_win)**2,'B':abs(z.neto-z.B),'C':(z.cola-z.p_cola)**2,'D':abs(z.neto-z.vecinos)}[r.factor]
    assert np.isclose(e.mean(),r.error)
assert (df('conciliacion').drop(columns=['id','modelo']).abs().sum()<.001).all()
assert all((R/u).exists() for u in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')) if not u.startswith('http'))
print('PASS',len(c),'portfolios',len(d),'rows',d.id.nunique(),'timestamps',len(df('intervalos')),'contrasts')
