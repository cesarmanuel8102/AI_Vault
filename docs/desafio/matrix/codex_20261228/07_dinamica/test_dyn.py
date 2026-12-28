from pathlib import Path
from types import SimpleNamespace as Obj
import numpy as np
def module():
    ctx={'QCAlgorithm':object}
    src=Path('BASE.py').read_text().replace('from AlgorithmImports import *','').replace('from QuantConnect.Orders import Leg as ComboLeg','')
    exec(src,ctx)
    return Obj(**ctx)
def test_tape():
    a=module()
    assert len(a.SIGNALS)==len({r[0] for r in a.SIGNALS})==63
    assert len({Path(k+'.py').read_text().replace("ARM='"+k+"'","ARM=''") for k in ('BASE','MEM')+a.KINDS})==1
def test_verticals():
    a=module()
    x={(r,t,s) for r in (-1,1) for t in (0,7,8) for s in (99000,100000,101000)}
    assert a.structure('CRE',1,100,x)==[((-1,7,100000),-1),((-1,7,99000),1)]
    assert a.structure('DEB',-1,100,x)==[((-1,7,100000),1),((-1,7,99000),-1)]
    assert a.structure('ITM',1,100,x)==[((1,0,99000),1)]
    assert a.structure('ATM',-1,100,x)==[((-1,0,100000),1)]
    assert a.structure('SEM',1,100,x)==[((1,7,100000),1)]
def test_exposure():
    a=module()
    v=a.quote_cost('CRE',[(-1,1.2,1.25),(1,.80,.85)],100)
    assert np.isclose(v[0],-35) and np.isclose(v[1],65) and a.fits(v,65) and not a.fits(v,64)
    assert a.quote_cost('DEB',[(1,2,2.2),(-1,.5,.6)],100) is None
    assert not a.fits(None,10000)
    assert not a.fits(a.quote_cost('SEM',[(1,5.,5.01)]),500)
def test_no_trade_and_rejects():
    a=module()
    assert a.ranking({'SEM':dict(usd=0.),'ATM':dict(usd=-1)}) is None
    assert a.ranking({'SEM':dict(usd=3.),'ATM':dict(usd=4)})=='ATM'
    assert a.update_allowed(True,'BASE',None,'SUB')
    assert not a.update_allowed(False,'BASE','SEM','SUB')
    assert a.update_allowed(False,'MEM',None,'SUB')
    assert a.update_allowed(False,'BASE','SEM','SEM')
def test_wait():
    a=module()
    assert not a.admissible(1,2,3,3,False)
    assert not a.admissible(1,2,1,0,True)
    assert not a.admissible(2,1,1,1,True)
def test_equal_day():
    a=module()
    f=a.model([(1,[1.],-.6)]*60+[(2,[1.],.4)])
    assert np.allclose(a.predict([1.],f),[-.1,.5])
def test_day_entry():
    a=module();s=a.MatrixSelect()
    s.test=True;s.rows=[];s.lastday=None
    b=dict(actual=None,valid={'SEM':dict(kind='SEM',legs={1:1},cap=500,width=0)},orig=1,limit=500,reason='ok',pick='SEM',live={},s='underlying')
    from collections import Counter
    s.c=Counter();s.bytype=Counter()
    s.quote=lambda data,s:(5,5.01)
    s.enter(None,b)
    assert b['reason']=='original32' and b['actual'] is None

