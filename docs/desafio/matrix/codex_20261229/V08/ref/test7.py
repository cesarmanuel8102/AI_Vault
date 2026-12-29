from mf_signals_v7 import *
assert choose(False,False,100,100,1)==('eligible',0,1)
for d in [-1,1]:
    assert choose(False,False,100,100+d,d)[2]==0
    assert choose(False,False,100,100-d,d)[2]==1
    assert choose(False,True,100,100-d,d)[2]==0
    assert choose(True,True,100,100-d,d)[2]==0
    assert choose(False,False,100,None,d)[2]==0
a=[dict(ticker=t,year=2024,status=s,cut=c) for t in ['NVDA','SPY'] for s,c in [('eligible',1),('eligible',0),('pending',0),('closed',0)]]
m=draws(a)
assert np.array_equal(m,draws(a)) and (m.sum(1)==2).all() and (m[:,:4].sum(1)==1).all()
assert not m[:,[2,3,6,7]].any()
from types import SimpleNamespace as Obj
class Mock:
    signal=[1]
    year=2025
    def shot(self,data,s):return None if self.hm==1048 else [100,101,7]
    def quote(self,data,s):return [99,99]
    def send(self,v,side):
        assert side==-1
        self.calls.append(self.hm)
    portfolio={'test':Obj(quantity=1)}
    transactions=Obj(get_open_orders=lambda s:[])
for h,trigger,expected in [(1038,1037,1038),(1049,1047,1049),(1132,None,1049)]:
    q=Mock()
    q.trace=[];q.calls=[];q.hm=1032
    b=dict(actual='ATM',pool=dict(ATM=dict(legs={'test':1})),ref=100,d=1,k='QQQ',s='s',closed=False,trigger=None)
    study=Study()
    study.start(q,None,b)
    for t in range(632,780):
        q.hm=hm=t//60*100+t%60
        if hm==trigger:b['trigger']=hm
        if hm==h:b.update(closed=True,baseEnd=h)
        study.step(q,None,hm)
    assert q.calls==[expected] and study.rows[0]['Hhm']==h and len(q.trace)==1
print('OK signed cutoff, H3 priority, no duplicate, missing quote, statistical control')
