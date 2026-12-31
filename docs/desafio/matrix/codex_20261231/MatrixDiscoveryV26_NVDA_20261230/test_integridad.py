import mf_signals_minute as M
import numpy as np
from types import SimpleNamespace as NS
import mf_signals_joint as J
def test_closure():
    r=J.Research();closed=[]
    r.finish=lambda w,b:closed.append(w)
    r.window=dict(t=615,c=[dict(keys=['c'],p={3:(110,115,True)},j=None)],legs={})
    r.step(675,{},lambda _: {})
    assert not closed
    r.step(676,{},lambda _: {'c':(1,1.05,3,4)})
    assert J.trade(closed[0]['c'][0]['p'],3,60,1)==(-17,-24,115,61)
def test_weight():
    a=np.ones(16)
    m=M.fit([(20,1,1,[a,None],{})]*50+[(20,1,0,[2*a,2*a],{})]*50,21)
    assert np.allclose(m[1],1.5)
def test_decision():
    r=M.Research()
    x=np.ones(16);x[-1]=0
    r.m25=M.fit([(20,1,1,[x,x],{1:[1,5]})]*100,21)
    w=dict(spot=100,t=615,bar=.03,obs=[],fore=[],dec=[None]*6,c=[dict(keys=['c'],group=1)],ok=True,ty=1)
    b={k:{m:(100,500,100) for m in range(570,620)} for k in ['NVDA','QQQ','SMH']}
    for j in range(2):r.observe(w,b,j,{'c':(1,1.05,3,4)})
    assert w['dec']==[(0,0)]*5+[None]

