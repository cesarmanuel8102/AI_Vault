from prep import *
def gate(*args):
    d={}
    exec(read('liq.in'),d)
    return d['gate'](*args)
def test_absolute():
    assert gate(2.70,6.70,22,800)=='abs'
    assert gate(5,5.10,100,20)=='pass'
def test_relative():
    assert gate(.1,.13,5,8)=='rel'
def test_fresh():
    assert gate(1,1.02,0,10)=='vol'
    assert gate(1,1.03,3,9,.01)=='jump'
def test_cost():
    assert gate(1,1.03,3,5)=='cost'
def test_base():
    x=prior()
    assert len(set(t['dia'] for t in x))==148 and round(sum(float(t['neto']) for t in x),2)==-2146

def policy():
    ctx=dict(ImmediateFillModel=object)
    exec(read('passive.in'),ctx)
    return ctx
def test_round():
    x=policy()
    assert x['passive'](1.,1.01,True)==1. and x['passive'](1.,1.01,False)==1.01
    assert x['passive'](2.70,6.70,True)==4.70
def test_touch():
    f=policy()['through']
    assert not f(1.,1.02,1.02,True) and not f(1.,1.02,1.,False)
    assert f(.97,.99,1.,True) and f(1.01,1.02,1.,False)
def test_fill():
    import datetime as dt
    from types import SimpleNamespace as T
    x=policy()
    tm=dt.datetime(2025,1,1,10,32)
    q=T(end_time=tm,is_fill_forward=False,bid=T(close=1.50),ask=T(close=1.55),last_bid_size=2,last_ask_size=1)
    host=T(utc_time=tm,time=tm)
    order=T(quantity=1,time=tm,limit_price=1.56)
    sec=T(cache=T(get_data={int:lambda:q}))
    x.update(OrderEvent=lambda *a:T(status=0),OrderFee=T(ZERO=0),QuoteBar=int,OrderStatus=T(FILLED=1),admissible=lambda b,a,x,y,h:h and 0<b<=a and min(x,y)>=1)
    m=x['PatientFill'](host)
    assert not m.limit_fill(sec,order).status
    host.time=host.utc_time=tm+dt.timedelta(minutes=1)
    assert not m.limit_fill(sec,order).status
    q.end_time=host.time
    assert m.limit_fill(sec,order).status==1
    q.is_fill_forward=True
    assert not m.limit_fill(sec,order).status
    q.is_fill_forward=False
    host.time=host.utc_time=q.end_time=tm+dt.timedelta(minutes=3)
    assert not m.limit_fill(sec,order).status
