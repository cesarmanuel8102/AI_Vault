import numpy as np
import mf_signals_value as V
def test_retrace():
    p={i:(v,100,True) for i,v in enumerate([0,90,120,120,70,85,300])}
    assert np.allclose(V.retrace(p,1,5),[.35,2,.15])
def test_residual():
    x=V.residual(100,100,100,1,2,2,100)
    assert x>0 and np.isclose(V.residual(100,100,100,1,2,3,100)-x,100)
    assert V.residual(110,100,100,1,2,3,100) is None
def test_counterfactual():
    p={12:(62,),15:(71,),60:(80,)}
    assert np.allclose(V.labels(p,[11,13,14],[True,False,True]),[9,0,9] # both orders first see a bid at minute 15
    )
def test_once():
    assert V.policy([11,13,14],[True,False,True],[False,True,True])==(14,15)
    assert V.policy([11,13,14],[False,True,True],[True,False,True])==(12,12)
def test_fit():
    x=np.zeros((300,4));w=np.ones(300);y=np.tile([-10.,0,1],100)
    r=V.fit(x,y,w,np.arange(300))
    assert np.allclose(V.forecast(r,x[:3]),-3,atol=.001)
    assert V.fit(x,y,w,np.arange(300)%99) is None

def test_heterogeneous():
    rng=np.random.default_rng(91)
    for k in (4,6,9):
        x=rng.normal(size=(1600,k));y=np.sign(x[:,2])*rng.integers(1,100,len(x))
        y[5]=0
        model=V.fit(x,y,np.ones(len(y)),np.arange(len(y))//8)
        assert np.isfinite(V.forecast(model,x)).all()
        assert np.mean(y*V.forecast(model,x))>0

