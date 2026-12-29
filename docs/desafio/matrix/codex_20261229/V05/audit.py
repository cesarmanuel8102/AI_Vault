from evaluar import *
x=decode('CTRL').loc[bench.index].join(bench[['medio','cruce','neto','compra','venta','contrato','salida']])
assert x.dirH.notna().all()
x['favor']=x.dirH>0
x['gana']=x.neto>0
x['excede']=x.terminal.abs()>x.cost
save(x[x.favor&~x.gana].reset_index(),'direccion_favorable_perdidas')
for f in ['favor','excede']:
    save(x.groupby([f,'gana']).neto.agg(['size','sum','mean','min','max']).reset_index(),'cruce_'+f)
for tag in tags:
    d=pd.read_csv(D/('ordenes_'+tag+'.csv'))
    r=pd.read_csv(D/'economia.csv').set_index('tag').loc[tag]
    g=pd.read_csv(D/'anual.csv').query('tag==@tag')
    assert d.neto.sum()==r.neto==g.neto.sum() and d.neto.min()==r.peor==g.peor.min()
    assert d.estres.sum()==r.estres==g.estres.sum() and g.cambio.sum()==r.cambio
    assert np.allclose(d.neto.cumsum()+10000,d.saldo)
    assert np.allclose(d.medio-d.cruce-2,d.neto)
    assert not d.duplicated('dia').any()
    print(tag,len(d),r.neto,r.peor)
print('OK',pd.read_csv(D/'corridas.csv').ordenes.sum(),'ordenes')
