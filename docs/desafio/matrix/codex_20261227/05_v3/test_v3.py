import numpy as np,math,struct,base64
from pathlib import Path
from types import SimpleNamespace as Obj
from datetime import date
from collections import Counter
def engine():
    ctx={'QCAlgorithm':object}
    exec(Path('V3.py').read_text().replace('from AlgorithmImports import *',''),ctx)
    return Obj(**ctx)
def fake():
    return [([1.,i/3,i%2,-i/10],key,i+1,i<5,[[i,1.],[2.],[i/3],[i%3],[i**2]],i%2,i//2%2) for key in ('D','W') for i in range(12)]
def test_model():
    e=engine()
    rows=fake()
    par=e.expanded(rows)
    assert par['D']==(5,0.5) and par['W']==(5,0.5)
    first=e.forecast(rows[0][4:],par)
    assert all(0<=s[0]<=1 and 0<=s[2]<=1 and s[1]>=0 for s in first.values())
    rows[-1][0][1]=50000.
    assert np.array_equal(first['R'],e.forecast(rows[0][4:],par)['R'])
def test_exposure():
    e=engine()
    v=dict(key='W',risk=500,entry=(4.5,5),vpred={g:[0,0,.1,.1] for g in 'SGR'})
    assert e.code(v,{'W':(500,.1)})==63
    assert e.code(v,{'W':(499,.1)})==62
    v['entry']=(4.,5.01)
    assert e.code(v,{'W':(500,.1)})==62
    v['vpred']['R']=[1,1,.11,0]
    assert e.code(v,{'W':(500,.1)})==6
def test_control():
    e=engine()
    f=fake()[0][4]
    assert np.array_equal(e.design(f,1,1,'G'),e.design(f,0,0,'G'))
    assert not np.array_equal(e.design(f,1,1,'R'),e.design(f,0,0,'R'))
def test_trace():
    e=engine()
    a=e.MFMovimiento()
    a.sens={'ALL':[0,0,0,0]}
    a.vrows=[];a.c=Counter();a.trace=[];a.errors={}
    a.test=True;a.year=2022;a.lastday=a.vstart=date(2022,1,1)
    a.portfolio=Obj(invested=False);a.transactions=Obj(get_open_orders=lambda:[])
    stats={}
    a.set_runtime_statistic=stats.__setitem__
    a.vparam=e.expanded(fake())
    v=dict(s=Obj(id=Obj(strike_price=100)),k='SPY',key='D',dte=0,d=1,risk=4,entry=(.03,.04),volprev=.02,vf=fake()[0][4:])
    v['vpred']=e.forecast(v['vf'],a.vparam)
    a.raw=v;a.vflags=e.code(v,a.vparam)
    a.learn(v,{'entry':(100,101)},-2,-4)
    assert not a.vrows
    for _ in range(63):a.learn(v,{'entry':(100,101),'end':(102,103)},-2,-4)
    a.on_end_of_algorithm()
    assert len(stats)<60 and max(map(len,stats.values()))<=190
    assert a.errors['D'][0,1]==63
    assert len(list(struct.iter_unpack('<HBBbBIf8f',base64.b64decode(stats['Rec00']))))==3
def test_no_substitution():
    e=engine()
    a=e.MFMovimiento()
    a.test=True;a.c=Counter()
    a.quote=lambda data,s:(1,2.)
    a.available=[dict(name='SPYD',s=1,k='SPY',key='D',q=1,mul=100,risk=99,vpred={g:[0,0,0,.1] for g in 'SGR'}),dict(name='QQQD',s=2,k='QQQ',q=1,mul=100)]
    a.raw=a.available[0]
    a.choices={'ALL':None}
    a.mark=lambda *args:None
    a.vparam={'D':(150,.4)}
    a.enter(None)
    assert not a.choices['ALL'] and a.c['picks']==0


