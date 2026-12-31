from mf_signals_motion import *
def test_peak():
    p={6:(90,100,True),7:(130,140,True),11:(110,120,True),12:(200,210,True)}
    assert np.allclose(peak(p,6,11,1),[.2,4,.08])
    assert peak(p,6,11,5) is None
def test_regime():
    assert regime([(1,0,-1)]*10+[(2,0,99)]*50,2)==([True,False],True)
    assert regime([(1,0,-1)]*9,2)==([False,False],False)
def test_iv():
    a=greek(100,100,1,2,390)
    b=greek(100,100,1,2,780)
    assert np.isclose(a[2]/b[2],np.sqrt(2))
    assert a[0]>0 and a[1]>0 and greek(100,100,-1,2,390)[0]<0
def test_rescue():
    assert accept(3,False,True,True) and not accept(3,True,True,True)
    assert not accept(0,False,True,True)
    assert accept(0,False,False,False)

