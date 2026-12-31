import numpy as np
import mf_signals_entry as R
def test_lags():
    b={k:{j:(100.,2,100) for j in range(12)} for k in ('QQQ','SMH','AMD','AVGO')}
    b['AMD'][10]=(101.,2,100)
    assert R.leads(b,10,1)==[0]*4 and R.leads(b,10,2,True)[2]<0
    del b['SMH'][4]
    assert R.leads(b,10,1) is None
def test_model():
    x=np.ones((100,4));y=np.ones(100)*-9
    assert R.fit(x[:-1],y[:-1]) is None
    assert np.isclose(R.predict(R.fit(x,y),x[0]),-9)
def test_history():
    r=R.Research()
    r.training=[(10,[[0]]*8,-5)]*100
    r.refresh(10)
    assert not r.training
def test_flow():
    a={i:(100.,10,100) for i in range(12)}
    assert R.volume(a,10,1,[50]*19) is None
    assert np.allclose(R.volume(a,10,1,[50]*20),0)

