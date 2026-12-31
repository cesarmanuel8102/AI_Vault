import numpy as np
import mf_signals_path as P
def test_labels():
    for k in range(5):
        r=np.zeros(60)
        if k:r[3:]=(1 if k<3 else -1)*1.1
        if k in (2,4):r[-1]=0
        assert P.label(r,1)[0]==k
    assert P.label([1,-3],1)[0]==2
def test_select():
    assert P.select([])==15
    assert P.select([(202001+i,np.ones(16)) for i in range(6)])==0
def test_coverage():
    assert P.fit([(np.ones(20),1)]*99) is None
def test_pay():
    assert P.payment([(1,np.ones(4))]*29) is None
    assert np.allclose(P.payment([(1,np.ones(4))]*30),1)

