import mf_signals_econ as E
import mf_signals_model as L
import numpy as np
def test_exit():
    a=E.Accounts();q={'c':(2.,2.05,1,1),'C':(1.,1.04,1,1)}
    a.enter({0:(5,1)},q,20220103,615)
    a.exit(q,674);assert a.opened
    a.exit({'c':q['c']},675);assert a.opened
    a.exit(q,676);assert not a.opened
    assert np.isclose(a.r[0,16],-13) and np.isclose(a.r[0,17],-26)
    assert a.r[0,14]==1
def test_limit():
    a=E.Accounts();a.enter({0:(1,1)},{'c':(10.,10.,1,1)},1,1)
    assert not a.opened
    assert not E.good((2,3,5,8)) and not E.good((2,2,0,1))
def test_news():
    a=E.news_features([(99,1,0),(101,1,1)],1000,[20251119,20251120],20251120)
    assert a[0]==np.log(2) and a[-1]==0
    assert E.news_features([],1000,[20251119,20251120,20251121],20251121)[-1]==1
    assert E.news_features([],1000,[20251119,20251120,20260102],20260102)[-2:]==[0,0]
def test_mask():
    rows=[(q,j,i,100*q+j,(j,i,q,i*q),L.labels(100,[100+(q-3)*j/10]*60),([1],[2],[3])) for q in range(8) for j in range(7) for i in range(3) for _ in range(5)]
    f=E.train(rows,8)
    x=(3,2,8,16)
    ps,ks=E.predict(f,x,(None,[2],[3]))
    assert ks==[0,0,2,2,4,4,6,6]
    assert L.decode(ps[0])==L.forecast(L.train(rows,8)[0],x,2)[3]
    assert np.isclose(E.dist(ps[0]).sum(),1.)
def test_dyn():
    p=np.zeros(463);p[0]=.7;p[3:103]=1
    qs={k:(2.,2.05,1,1) for k in 'cpCP'}
    qs['s']=(100,100.01,100,100)
    picks=E.choose([p]*8,list(range(8)),([101],[],[]),{'c':100,'p':100,'C':101,'P':99},qs,100,300,[10000]*16, ECounter())
    assert picks[0]==(1,1) and 1 not in picks
    assert picks[9][0]==7
from collections import Counter as ECounter
def test_qc_time():
    from datetime import datetime,timezone
    now=datetime(2020,1,1,5,16,57)
    aware=now.replace(tzinfo=timezone.utc)
    import pytest
    with pytest.raises(TypeError): _=aware-datetime(2019,1,1)
    assert (aware.replace(tzinfo=None)-datetime(2019,1,1)).total_seconds()==(now-datetime(2019,1,1)).total_seconds()

def test_variance():
    for c in (-1,1):
        for K in [96,100,105]:
            sig=E.varfit(100,K,c,6.)
            assert abs(E.mark(np.array([100.]),K,c,sig)[0]-6)<.00001
def test_no_trade_and_cost():
    a=E.Accounts();q={'p':(2.,2.04,1,1)}
    a.enter({0:(2,1)},q,20250509,735)
    a.exit(q,795)
    assert np.isclose(a.bal[0],9994) and np.isclose(a.r[0,17],-12.)
    assert a.bal[1]==10000
def test_control_and_delayed():
    a=E.Accounts()
    a.enter({0:(1,1)},{'c':(1.1,1.12,1,1)},20250509,615)
    a.exit({'c':(0,0,0,0)},675)
    assert 0 in a.opened
    a.enter({0:(2,1)},{'p':(1.,1.01,1,1)},20250509,735)
    assert a.r[0,3]==1
    a.exit({'c':(1.3,1.35,1,1)},740)
    assert a.r[0,14]==1 and a.r[0,15]==65

