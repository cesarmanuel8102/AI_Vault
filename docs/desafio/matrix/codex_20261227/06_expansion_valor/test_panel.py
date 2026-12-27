from pathlib import Path
from types import SimpleNamespace as Obj
from datetime import date,datetime,timedelta
import numpy as np
def algo():
    ctx={'QCAlgorithm':object}
    exec(Path('EXP.py').read_text().replace('from AlgorithmImports import *',''),ctx)
    return Obj(**ctx)
def test_shared():
    assert len({Path(k+'.py').read_text().replace("ARM='"+k+"'","ARM='x'") for k in ('EXP','VAL','BOTH')})==1
def test_thresholds():
    a=algo()
    assert a.relative(2,[1]*59)==None
    assert a.relative(2,[5]*100+[1]*60)==2
    assert not a.sale_worth(1.02,1,.8)
    assert not a.sale_worth(1.02,.8,1)
    assert a.sale_worth(1.03,.9,1)
def test_gate():
    a=algo()
    for e in [True,False]:
        for x in [True,False]:
            for y in [True,False]:
                assert a.admitab('EXP',e,x,y)==(e and x)
                assert a.admitab('VAL',e,x,y)==(e and y)
                assert a.admitab('BOTH',e,x,y)==(e and x and y)
def test_uniform_day():
    a=algo()
    rows=[(1,[1],3)]*100+[(2,[1],1)]
    assert abs(a.estimateab([1],a.fitab(rows))-2)<1.e-8
def test_chronology():
    a=algo()
    t=a.MFMovimiento();t.us={'SPY':'s'};t.earlybars={};t.x0={};t.xrel={};t.fore={};t.beginab={}
    t.rvsets={'SPY':([.01]*60,[.02]*60)};t.available=[];t.test=False;t.lastday=date(2021,8,2);t.abrows={'A':[]}
    for i in range(1,123):
        t.time=datetime(2021,8,2,9,30)+timedelta(minutes=i)
        b=Obj(is_fill_forward=False,end_time=t.time,close=100+i*.01,open=100)
        t.evidence_ab(Obj(bars={'s':b}),t.time.hour*100+t.time.minute)
        if i<122:assert not len(t.abrows['A'])
    assert len(t.abrows['A'])==1 and len(t.earlybars['SPY'])==61
    assert abs(t.abrows['A'][0][2]-np.log(101.22/100.62)/.02)<1.e-8

