import numpy as np
import mf_signals_joint as J

def test_history():
    x=np.zeros(J.N)
    h=[(i,[(x,float(i))]) for i in [10]*100+[2,11,20]]
    m=J.fit(h,11)
    assert np.allclose(J.estimate(m,x),10)
    assert J.fit(h[:99],11) is None

def test_mass():
    x=np.zeros(J.N)
    h=[(9,[(x,20.)]*3),(9,[(x,0.)])]*50
    assert np.allclose(J.estimate(J.fit(h,10),x),10)
def test_decisions():
    assert J.choose([0,0,-1])==0 and J.choose([0,-1,4])==2
    assert J.choose([0,np.nan,1])==2
    assert J.choose([0,np.nan])==0
def test_spread():
    assert J.quote(('p',),{'p':(10,10.05,2,2)})[2]==False
    assert J.quote(('p',),{'p':(1,1.20,1,1)})[2]==False
    assert J.quote(('p',),{'p':(1,1.01,0,1)}) is None
def test_timing():
    p={1:(110,112,True),6:(98,100,False),17:(108,112,True),60:(150,151,True)}
    assert J.trade(p,6,60,1)[0]==0
    assert J.trade(p,1,60,1)[:2]==(36,32.5)
    assert J.trade(p,1,16,1)[0]==-6
def test_trigger():
    assert J.first({11:(105,106,True),16:(104,108,True)}) is None
    assert J.first({11:(105,106,True),16:(104,105,True)})==16
def test_interactions():
    x=np.zeros((2,J.N)); x[1,:]=1
    assert J.design(x,3).shape[1]>J.design(x,2).shape[1]>J.design(x,1).shape[1]
    assert (J.design(x,3)[0]==0).all()
