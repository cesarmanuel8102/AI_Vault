import mf_signals_clock as C
import numpy as np
def test_entry():
    assert C.choose([3,3])==C.choose([1,None])==0
    assert C.choose([-3,-1])==1
    assert C.ahead(1,0) and not C.ahead(-1,-3) and not C.ahead(1,1)
    assert C.veto(0,-1,-3) and not C.veto(-2,-1,-3) and not C.veto(1,-1,0)
def test_exit():
    p={1:(98,100,True),6:(107,110,True),11:(95,100,True),13:(87,90,True),60:(80,90,True)}
    b={6:(102,),11:(100,)}
    assert C.state(p,b,0,11,1,100) is not None
    assert C.state(p,b,0,11,2,100) is None
    assert C.J.trade(p,1,12,1)[0]==-15
def test_model():
    assert C.train([(1,np.ones((1,4)),np.ones(1))]*99,2) is None
    assert C.train([(2,np.ones((1,4)),np.ones(1))]*100,2) is None
    assert C.train([(1,np.ones((1,4)),np.ones(1))]*100,2) is not None

