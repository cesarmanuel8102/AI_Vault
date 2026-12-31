import mf_signals_model as l
import numpy as np
def test_labels():
    assert l.labels(100,[100]*60)==(0,0,0,0,0,0,0,1)
    assert l.labels(100,[100]*59+[99.5])==(0,50,1,0,1,60,-1,0)
    assert l.labels(100,[100.5]*3+[99]*57)==(0,100,1,3,0,1,1,0)
    assert l.labels(100,[100]*3+[105]*57)==(1,500,1,56,1,4,1,0)
def test_fits():
    rows=[(q,j,i,100*q+j,(j,i,q,i*q),l.labels(100,[100+(q-3)*j/10]*60)) for q in range(8) for j in range(7) for i in range(3)]
    a,n=l.train(rows+[(8,0,0,9999,(),())],8)
    assert n==(168,24,24,706)
    assert l.balance(rows,24)==l.balance(rows,24)
    x=(100,2,8,16)
    v=l.curve(a[1],x)
    assert np.all(np.diff(v[3:403])<=0) and np.all(np.diff(v[403:])<=0)
    assert v.max()<=1 and v.min()>=0 and v[403]<=v[1]
    p=l.forecast(a,x,2)
    assert p[3]==l.decode((v+l.curve(a[2],x))*.5)
    assert p[0]==(0,0,0,0,0,0)
def test_features():
    b={s:{i:(100+i/100,1,100) for i in range(571,616)} for s in l.ALL}
    x=l.transform(b,'NVDA',615,0)
    b['NVDA'][616]=(999,1,100)
    assert x==l.transform(b,'NVDA',615,0) and len(x)==50
def test_metrics():
    assert l.metrics((.5,10,.25,2,3,.2),l.labels(100,[100]*60))[:7]==[.25,1,10,2,.0625,0,0]
def test_lean_day(monkeypatch):
    import datetime,types,sys
    from types import SimpleNamespace as NS
    a=types.ModuleType('AlgorithmImports')
    a.QCAlgorithm=object
    a.Resolution=NS(MINUTE=1)
    a.DataNormalizationMode=NS(RAW=1)
    monkeypatch.setitem(sys.modules,'AlgorithmImports',a)
    import NVDA
    t=NVDA.MatrixSpecialistNVDA()
    t.set_cash=t.set_start_date=t.set_end_date=t.set_time_zone=lambda *x: None
    t.add_equity=lambda s,*args,**kw:NS(symbol=s)
    t.securities={'SPY':NS(exchange=NS(hours=NS(get_next_market_close=lambda d,f:d.replace(hour=16,minute=0))))}
    t.initialize()
    for k in range(571,916):
        t.time=datetime.datetime(2020,1,2)+datetime.timedelta(minutes=k)
        b=NS(is_fill_forward=False,open=100,close=100,volume=3,end_time=t.time)
        t.on_data(NS(bars=dict.fromkeys(l.ALL,b),quote_bars={}))
    t.finishday_()
    assert len(t.rows_)==21
    assert t.cover_[2020,'NVDA',0][5]==1

