from prep import *
import pandas as pd,numpy as np
R=Path('resultado')
def df(k):return pd.read_csv(R/(k+'.csv'))
d=df('operaciones')
c=df('comparacion').set_index('modelo')
assert len(c)==36 and not d.duplicated(['modelo','id']).any()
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
    assert np.isclose(c.loc[r.modelo].neto-c.loc[r.base].neto,r.delta)
    assert np.isclose(c.loc[r.modelo].estres-c.loc[r.base].estres,r.delta_x2)
    assert np.isclose(r.delta,r.mejora_perdidas-r.agrava_perdidas+r.mejora_ganancias-r.devuelve+r.delta_cero)
    assert r.cambios==c.loc[r.modelo].antes+c.loc[r.modelo].extiende
tab=df('cinta').set_index('id')
assert len(tab)==103 and tab['T'].sum()==101
for name,u in d.groupby('modelo'):
    v=tab.loc[u.id]
    base='V5-B' if name.startswith('F-') or name=='V5-B' else 'V10-C'
    assert len(v)==(103 if base=='V5-B' else 101)
    if base=='V10-C':assert all(v['T']==1)
    rule=name.split('-')[1] if name!=base else ''
    def check(p):
        if rule=='16' or any(p[x]==1 for x in rule if x in 'ABC'):return 16
        if rule=='90' or ('D' in rule and p['D']==1):return 60 if pd.isna(p['salida90']) else 90
        return 60
    h=v.apply(check,axis=1).to_numpy()
    assert np.array_equal(u.objetivo,h)
    assert np.allclose((u.bid-u.ask-u.comision),u.neto)
    for t in (16,60,90):
        assert np.allclose(u.neto[h==t],v['neto'+str(t)][h==t])
for _,r in df('prediccion').iterrows():
    assert np.isclose(r.acierto-r.mantener,r.delta_pp,atol=1e-7)
    assert np.isclose((2*r.buenas-r.propuestas)*100/r.cubiertos,r.delta_pp)
    if r.factor!='D tras ABC':
        assert np.isclose(c.loc[('F-' if r.base=='V5-B' else 'T-')+r.factor].neto-c.loc[r.base].neto,r.delta_neto)
assert (df('conciliacion').drop(columns=['id','modelo']).abs().sum()<.001).all()
assert all((R/u).exists() for u in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')) if not u.startswith('http'))
print('PASS',len(c),'portfolios',len(d),'rows',d.id.nunique(),'timestamps',len(df('intervalos')),'contrasts')
