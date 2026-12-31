import numpy as np
import mf_signals_pattern as m
def test_first():
    q={i:[1.,2.] for i in range(60)}
    q[15]=[.5,1];q[16]=[.9,2.1];q[18]=[.9,2.];q[19]=[.7,1.]
    assert m.first(q)==18
    del q[13]
    assert m.first(q)==19
def test_no_peek():
    train=[(i//40,np.array([i%11,2.]),np.array([i%11+1,3.]),np.array([i%7,3.]),np.array([2.])) for i in range(120)]
    a=m.fit(train,3)
    b=m.fit(train+[(3,np.array([1.,1.]),np.array([1000.,999.]),np.zeros(2),np.ones(1))]*100,3)
    assert np.allclose(m.apply(a,*train[1][1:])[0],m.apply(b,*train[1][1:])[0])
    assert np.allclose(m.apply(a,*train[1][1:])[0],0,atol=1e-6)
    assert m.fit(train[:99],3) is None
    assert m.fit(train,11) is None
def test_neighbors():
    d=np.arange(40,dtype=float)
    y=np.where(d<30,-1.,1.)
    assert m.near(d,y)==-1
    assert np.isnan(m.near(d[:29],y[:29]))
    d[:11]=np.nan
    assert np.isnan(m.near(d,y))
def test_entry_exits():
    assert m.exitgoal(16,-0.1)==17
    assert m.exitgoal(16,0.)==60
    assert m.exitgoal(16,float('nan'))==60
    assert m.exitgoal(None,-1.)==60
