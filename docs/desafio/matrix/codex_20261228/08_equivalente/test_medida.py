import math,numpy as np
from pathlib import Path
from types import SimpleNamespace
def source():
    s=Path('EQ.py').read_text().replace('from AlgorithmImports import *','').replace('from QuantConnect.Orders import Leg as ComboLeg','')
    c={'QCAlgorithm':object}
    exec(s,c)
    return SimpleNamespace(**c)
def test_delta():
    a=source()
    for right in [1,-1]:
        for K in [95,99,100,105]:
            v=.06
            u=math.log(100/K)/v+v/2
            px=right*(100*a.norm(right*u)-K*a.norm(right*(u-v)))
            assert abs(a.signed_delta(100,K,px,right)-right*a.norm(right*u))<1.e-8
    assert a.signed_delta(100,96,3.,1) is None
    assert a.signed_delta(100,104,4.,-1) is None
def test_quantity():
    s=source().exact_size
    assert s(50,12,100,450,5,2,10000)==(4,'ok')
    assert s(50,12,100,350,5,2,10000)==(0,'cap')
    assert s(50,12,100,450,3,2,10000)==(0,'depth')
    assert s(50,39,100,450,3,1,10000)==(0,'band')
    assert s(50,10,100,450,4,2,10000,5)==(0,'cap')
    assert s(50,1,100,435,500,1,10000)==(0,'cap')
    assert s(50,1,100,8000,500,1,10000)==(50,'ok')
    assert s(50,10,100,800,8,2,500,5)==(0,'cap')
    assert s(50,10,100,800,8,2,10000,3)==(0,'band')
    assert s(50,None,100,800,8,2,10000)==(0,'delta')
def test_family():
    a=source()
    t=[(1,[1.,0,0,0,0,0],1.),(1,[0.,1,0,0,0,0],-1.)]
    f=a.family_fit(t,True)
    assert set(f)=={'ATM','ITM'}
    assert f['ATM'][2][0]==1. and f['ITM'][2][0]==-1.
    assert a.family_fit(t,False)[None][2][0]==0.
def test_scale():
    assert source().scale(-.01,100,4,2)==8
def test_same():
    t=[Path(k+'.py').read_text().replace("ARM='"+k+"'","ARM=''") for k in ('EQ','FAM','MIX')]
    assert len(set(t))==1 and len(source().SIGNALS)==63

