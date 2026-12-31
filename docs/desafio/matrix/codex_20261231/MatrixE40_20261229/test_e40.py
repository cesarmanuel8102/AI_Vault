from construir import prepare
prepare()
from mf_signals_v15 import route,Study
from types import SimpleNamespace as N
from unittest.mock import patch
def fake(s=0,e=1,liquid=True):
    return dict(S=s,pred=[[None]*3]*2,cond={638:(e,0)},trade={638:{} } if liquid else {})
def test_rules():
    for k in (0,23):
        assert route(k,fake(1,0,False),0)==632
        assert route(k,fake(0,-1),0)==route(k,fake(0,0),0)==0
    assert route(0,fake(),0)==638
    assert route(23,fake(),0)==640 and route(23,fake(liquid=False),0)==0
def test_order():
    for base in (0,1):
        for year,day in [(2023,'2023-01-03'),(2024,'2024-02-02'),(2026,'2026-12-28')]:
            z=Study()
            calls=[]
            q=N(year=year,day=day,portfolio=N(invested=False,cash=10000),shot=lambda *_:(79,80,1),send=lambda v,d:calls.append((v,d)))
            z.r=dict(fake(base,1,False),b={'s':'SPY','limit':150,'pool':{'ATM':1}},s=1,k='ATM')
            with patch('mf_signals_v15.ent.mid',return_value=400):
                for m in (632,636,637,638,639,640,641):
                    z.enter(q,None,m)
                    assert len(calls)==int(year!=2024 and m>=(632 if base else 640))
            assert z.sent==(None if year==2024 else (632 if base else 640))

