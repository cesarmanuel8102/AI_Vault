from mf_signals_v16 import vetoes,Study
from types import SimpleNamespace as N
from unittest.mock import patch
import pytest
def bar(end):
    r=lambda v:(0,0,v,200,100)
    return {571:r(100),628:r(100),631:r(end),632:r(150)}
@pytest.mark.parametrize("d",[1,-1])
def test_dirs(d):
    bad=bar(100-d);good=bar(100+d)
    assert vetoes(d,bad,bad,bad,[98,102],[])[0]==[0,1,1,0,1]
    assert vetoes(d,good,bad,bad,[98,102],[])[0]==[0,0,1,0,0]
    assert vetoes(d,bad,bad,good,None,[])[0]==[0,1,0,0,0]
    assert vetoes(d,bar(100),bad,{},None,[])[0]==[0]*5
def test_spread():
    f=lambda h:vetoes(1,{},{},{},[98,102],h)[0][3]
    assert not f([0.01]*59) and f([.01]*53+[.02]*7)
    assert not f([.01]*53+[.04]*7) and not f([.01]*100+[.04]*60)
@pytest.mark.parametrize('s,v,cond,expected',[(1,0,1,632),(1,1,1,None),(0,1,1,638),(0,0,0,None)])
def test_route(s,v,cond,expected):
    z=Study();calls=[]
    z.r=dict(b={'s':'SPY','limit':250,'pool':{'ATM':1}},s=1,k='ATM',S=s,flags=[[0,v]],pred=[[None]*3],cond={638:(cond,0)},trade={})
    q=N(portfolio=N(invested=False,cash=10000),shot=lambda *_:(79,80,1),send=lambda p,d:calls.append(d))
    with patch('mf_signals_v16.ent.mid',return_value=400):
        for t in (632,636,637,638,639,640,641):z.enter(q,None,t)
    assert z.sent==expected and calls==([] if expected is None else [1])

