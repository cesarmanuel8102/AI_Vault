import pandas as pd
import pytest
from auditar16 import describe
def pares():
    v=pd.DataFrame(dict(dia=['2022-01-03','2022-01-04','2022-01-05','2022-01-06'],neto=[25,-50,-25,100],estres=[21,-54,-29,96],trade=[1]*4,vetada=[0]*4,S=[1,1,0,1],demora=[0]*4))
    z=v.copy()
    z.loc[[0,1],['neto','estres','trade']]=0
    z.loc[[0,1],'vetada']=1
    return v,z
def test_cuenta():
    v,z=pares()
    r=describe(z,v)
    assert r['sacrifica']==r['evitadas']==1 and r['renuncia']==25 and r['ahorra']==50
    assert r['delta']==25 and r['delta_estres']==33 and r['sin_mejor']==-25
    assert r['peor']==r['dd']==-25 and r['dd_pct']==-.25
def test_rescate():
    v,z=pares()
    z.loc[2,'vetada']=1
    with pytest.raises(AssertionError):describe(z,v)
def test_order():
    v,z=pares()
    with pytest.raises(AssertionError):describe(z.iloc[::-1],v)

