from construir import *
from datos import original
import numpy as np
from types import SimpleNamespace as T
import datetime
def mod(arm):
    rows=[t+('P',) for t in original()]+[('2026-04-01','SPY',1,0,560000,435.,942.,'S')]
    s=produce(arm,rows).replace('from AlgorithmImports import *','').replace('from QuantConnect.Orders import Leg as ComboLeg','')
    c=dict(QCAlgorithm=object)
    exec(s,c)
    return T(**c)
def test_h3():
    a=mod('ZERO')
    x=[1.,0.,0.]
    rows=[(1,'ATM',x,1,.8),(1,'ATM',x,1,.8),(2,'ATM',x,0,-.4),(3,'SEM',x,0,-1.)]
    f=a.movement(rows)
    assert set(f)=={'ATM'}
    assert np.allclose(a.specialist(x,f['ATM']),(.5,.2,.5))
    assert not a.movement(rows[:2])
def test_split():
    a=mod('FAM')
    r=[(1,[1.,0,0,0,0,0],1.),(1,[0.,1,0,0,0,0],-1.)]
    ans=a.family_fit(r,True)
    assert ans['ATM'][2][0]==1 and ans['ITM'][2][0]==-1
def test_mask():
    for k in ['FAM','ZERO','SCAN']:
        a=mod(k)
        assert a.SPLIT and not a.EQ and a.ARM==k
        assert [tuple(z[:-1]) for z in a.SIGNALS[:63]]==original()
        x=a.MatrixSelect()
        x.set_start_date=x.set_end_date=x.set_cash=x.set_time_zone=lambda *a:None
        x.add_equity=lambda t,*args,**kw:T(symbol=t,set_fee_model=lambda m:None)
        x.initialize.__globals__.update(Resolution=T(MINUTE=1),DataNormalizationMode=T(RAW=1),ConstantFeeModel=float)
        x.initialize()
        assert ('2026-04-01' in x.plan)==(k=='SCAN')
def test_prior():
    a=mod('FAM');x=a.MatrixSelect()
    x.test=True;x.assess=False;x.original_ok=lambda *args:True
    b={'pool':{},'pick':None,'valid':{}}
    x.choose(None,b)
    assert b['pick'] is None
def test_efectivo():
    a=mod('ZERO')
    assert a.ranking({'ATM':dict(usd=0.),'ITM':dict(usd=-.1)}) is None
    assert a.ranking({'ATM':dict(usd=1.),'ITM':dict(usd=1.5)})=='ITM'
def test_revalida():
    a=mod('SCAN');x=a.MatrixSelect()
    x.test=True;x.original_ok=lambda *args:False
    b=dict(reason='ok',actual=None,pick='ATM')
    x.enter(None,b)
    assert b['reason']=='original32' and b['actual'] is None
def test_cap():
    a=mod('FAM')
    assert a.fits((10,10,2),10)
    assert not a.fits((10,10,2),9.99)
    assert not a.admissible(2,1,1,1,True)
    assert not a.admissible(1,2,1,0,True)
    assert not a.admissible(1,2,1,1,False)


