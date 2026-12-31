import numpy as np
import mf_signals_minute as M
def test_alive():
    assert M.alive({1:0.01,2:0.03,3:0},0.02)==2
    assert M.alive({1:0.01,3:0},0.02)==2
    assert M.alive({i:0 for i in range(1,6)},0.02)==6
def test_mix():
    p=M.mix(.6,.75,.5,.25)
    assert np.allclose(p,[.4,.225,.225,.0375,.1125])
def test_ap():
    assert np.isclose(M.ap(np.array([1,0,1]),np.ones(3),np.ones(3)),2/3)
def test_weights():
    a=np.arange(102.).reshape(51,2)
    assert M.solve(a,np.zeros(51),np.ones(51)) is None
def test_rolling():
    assert M.fit([(20,1,1,[],{})]*100,20) is None

