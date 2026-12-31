import pandas as pd
import numpy as np
from pathlib import Path
import auditar as a

def test_52_libros_conocidos():
    t=pd.read_csv(a.V/'resultado/resumen.csv')
    for lab in ('all','ex'):
        data=pd.read_csv(a.V/f'resultado/detalle_{lab}.csv')
        for x in t[t.muestra==lab].itertuples():
            s=a.summary(data[data.metodo==x.metodo])
            assert (s['n'],s['gana'],s['neto'],s['estres'],s['dd'],s['peor'])==(x.op,x.gana,x.neto,x.estres,x.dd,x.peor)

def test_reconstruccion_de_fills(monkeypatch):
    q=a.js(a.V/'ref/V14.qc.json')
    orders=a.js(a.V/'ref/V14.orders.json')
    v=pd.read_csv(a.V/'resultado/detalle_all.csv')
    v=v[v.metodo=='V14-E'].copy()
    v['strike']=v.contrato.str[-8:].astype(int)
    v['metodo']='E40' # fixture aislado para el verificador
    monkeypatch.setattr(a,'js',lambda f: orders)
    a.fills(v,q['runtimeStatistics'],q)
    import pytest
    orders[0]['events'][-1]['fillPrice']+=.01
    with pytest.raises(AssertionError):
        a.fills(v,q['runtimeStatistics'],q)

def test_cash():
    v=pd.read_csv(a.V/'resultado/detalle_all.csv').iloc[:0]
    r=a.summary(v)
    assert r['n']==r['neto']==r['dd']==r['dd_pct']==0 and np.isnan(r['peor'])

def test_porcentaje():
    v=pd.read_csv(a.V/'resultado/detalle_all.csv').iloc[:3].copy()
    v.trade=1;v.neto=[-150,1150,-550]
    r=a.summary(v)
    assert r['dd']==-550 and r['dd_pct']==-5

