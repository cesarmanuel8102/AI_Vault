import numpy as np
import mf_signals_discover as D
def test_future():
    a=[(8,1,np.zeros(3),np.zeros(4))]*29+[(10,1,np.ones(3),np.ones(4))]*100
    assert not D.learn(a,10)
    z=D.learn(a+[a[0]],10)
    assert np.allclose(D.forecast(z[1],np.ones(3)),0)
def test_abstain():
    assert D.pick([1,1])==-1 and D.pick([0,-5])==-1
    assert D.pick([2,1])==0 and D.pick([])==-1
def test_budget():
    c={'keys':['p'],'p':{1:(98,100,True),6:(110,112,False),17:(130,134,True),60:(115,119,True)},'j':16}
    out,rev,free=D.returns(c)
    assert out[:,0].tolist()==[13,28,0,0]
    assert rev.tolist()==[-23,-38,0,0]
    assert free[0]==28
def test_no_in_sample():
    assert D.correction([(10,[(np.ones(2),np.ones(4))])]*110,10) is None
def test_recovery():
    c={'keys':['p'],'p':{1:(98,100,True),6:(110,112,False),17:(89,93,True),35:(160,163,True),60:(145,149,True)},'j':16}
    out,rev,free=D.returns(c)
    assert free[0]==58 and out[0,0]==43

