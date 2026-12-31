import mf_signals_v4 as W
import mf_signals_v3 as V
import mf_signals_model as L
import numpy as np
def q(v):return {'c':(v,v,1,1)}
def init(j):
    x=W.Book()
    assert x.signal(j,1)
    x.enter(j,1,q(1.),20260102,615,{},960)
    return x
def test_arm():
    x=init(8);x.close(8,620,q(1.3));x.close(8,621,q(1.02))
    assert x.live[8].due==622
    x.close(8,622,{})
    x.close(8,623,q(.80))
    assert x.r[8,5]==-22 and x.r[8,24]==1 and x.r[8,11]==1
def test_extension():
    for j in [0,8,18,19]:
        x=init(j);x.close(j,669,q(1.3));x.close(j,674,q(1.4));x.close(j,675,q(1.5))
        assert bool(x.live)==(j in (8,19))
        if x.live:
            assert not x.signal(j,1)
            x.close(j,705,q(1.6));assert x.r[j,5]==58
        x.stats()
def test_mask():
    for j in range(20):
        assert W.change(j)==(j<16 and j&2!=0)
    p=(4,.03,True,True,300)
    assert W.allow(0,True,False,p,False)==4
    assert W.allow(16,True,False,p,True)==0
    assert W.allow(1,True,False,p,False)==0
    assert W.allow(4,False,True,p,False)==4
    assert W.allow(17,False,False,p,False)==4
def test_gate():
    b={i:(100.,1,100.) for i in range(571,616)}
    assert not W.fire(b,615)
    b[615]=(101.,1,100.)
    assert not W.fire(b,615)
    b[615]=(101.,2,100.)
    assert W.fire(b,615)
    assert len(W.CLOCK)==19 and W.nearest(675)==0
def test_forecast():
    rows=[(q,j,i,100*q+j,(j,i,q,i*q),L.labels(100,[100+(q-3)/2]*60),([1],[2],[3]),[1,2,3]) for q in range(8) for j in range(7) for i in range(3) for _ in range(5)]
    m,_=W.fit(rows,8);x=(3,2,8,16);ex=(None,[2],[3])
    o=V.predict(m[0],'NVDA',x,ex,2)
    a,b,used=W.forecast(m,x,ex,2,[1,2,3])
    assert used and np.array_equal(a[0],o[0]) and np.array_equal(a[0][1:],b[0][1:])
    assert W.forecast(m,x,ex,2,None)[2]==False
    assert 0<=a[0][152]<=1 and a[1][152]==3/8
def test_two_legs():
    x=W.Book();q2={'C':(1,1.01,1,1),'P':(1,1.02,1,1)}
    assert x.signal(8,4)
    x.enter(8,4,q2,20260102,615,{},960)
    x.close(8,675,{'C':q2['C']});assert x.live
    x.close(8,676,q2);assert not x.live and x.r[8,5]==-7
def test_news_time():
    b={s:{k:(100,10,100) for k in range(600,616)} for s in ['NVDA','TSM','AVGO','AMD']}
    assert W.inputs(b,615,[(99,0,0,1,0,0),(101,0,0,0,1,1)],1000,[1]*7)[-3:]==[np.log(2),0,0]
    assert W.inputs(b,615,[],1000,[0]*7) is None
def test_sparse():
    rows=[(q,j,i,100*q+j,(j,i,q,i*q),L.labels(100,[100+(q-3)/2]*60),([1],[2],[3]) if j==0 else (None,None,None),[1,2,3] if j==0 else None) for q in range(8) for j in range(7) for i in range(3) for _ in range(5)]
    m,_=W.fit(rows,8);x=(3,2,8,16);ex=(None,[2],[3])
    o=V.predict(m[0],'NVDA',x,ex,2)
    a,b,used=W.forecast(m,x,ex,2,[1,2,3])
    assert used and np.array_equal(a[0],o[0]) and np.array_equal(a[0][1:],b[0][1:])
    assert W.forecast(m,x,ex,2,None)[2]==False
    assert 0<=a[0][152]<=1 and a[1][152]==3/8

