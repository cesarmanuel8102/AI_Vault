from evaluar import *
import pytest
def test_reference():
    hist=pd.read_csv('ref/decisiones.csv')
    orders=js('ref/V3.orders.json')
    for j,(i,z) in enumerate(hist[hist.V3].iterrows()):
        r=reconstruct('VB',i,pd.Series(dict(lado=z.lado,dia=z.dia,ticker=z.ticker,dte=z.dte,strike=z.strike,D=z.max_previo,W=z.max_previo,grupo='P')),orders[j*2:j*2+2],None)
        assert same(r['neto'],z.neto) and same(r['tension'],z.tension)
def test_freq():
    x=pd.Series(np.ones(36))
    assert np.allclose(paired(x,x*0),[36,36])
    assert np.allclose(paired(x,x),[0,0])
def test_dates():
    a=pd.DataFrame(dict(dia=[1,2,4],contrato=['x','v','z'],neto=[3,5,-4]))
    b=pd.DataFrame(dict(dia=[2,3,4],contrato=['v','w','u'],neto=[5,2,1]))
    diff=contrasts('x','y',{'x':a,'y':b})
    assert list(diff.tipo)==['nueva','igual','omitida','sustitucion'] and same(diff.delta.sum(),-4)

