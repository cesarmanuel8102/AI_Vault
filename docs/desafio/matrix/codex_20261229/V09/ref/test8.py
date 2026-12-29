from mf_signals_v8 import *
from types import SimpleNamespace as Obj
for d in (1,-1):
    assert choose(False,False,100,100-d,d)[2]==1
    for i in (-1,0,1):
        for j in (-1,0,1):assert recovery(d,100,100+i,1,1+j*.01)[2]==int(d*i>0 and j>0)
    for k in range(4):
        args=[99,99+d,1.,1.1]
        args[k]=None
        assert not recovery(d,*args)[2]
a=[dict(ticker=t,year=2024,cut=c,retain=r) for t in ['NVDA','SPY'] for c,r in [(1,1),(1,0),(0,0),(0,0)]]
m=draws(a)
assert np.array_equal(m,draws(a)) and (m.sum(1)==2).all() and (m[:,:4].sum(1)==1).all()
assert not m[:,[2,3,6,7]].any()
class Mock:
    signal=[1]
    year=2025
    def shot(self,data,s):return None if self.hm==1048 else [100,101,7]
    def quote(self,data,s):
        if s=='s':return [100-self.d*(2 if self.hm==1042 else 1)]*2
        if self.hm==1042:return [.95,1]
        return [self.bid,self.bid+.02] if self.bid else None
    def send(self,v,side):
        assert side==-1
        self.calls.append(self.hm)
    portfolio={'test':Obj(quantity=1)}
    transactions=Obj(get_open_orders=lambda s:[])
for d in (1,-1):
 for h,trigger,bid,expected in [(1038,1037,1.03,1038),(1049,1047,1.03,1049),(1132,None,1.00,1049),(1132,None,None,1049),(1132,None,1.01,1132),(1103,1102,1.01,1103)]:
    q=Mock()
    q.trace=[];q.calls=[];q.hm=1032;q.bid=bid;q.d=d
    b=dict(actual='ATM',pool=dict(ATM=dict(legs={'test':1})),ref=100,d=d,k='QQQ',s='s',closed=False,trigger=None)
    study=Study()
    study.start(q,None,b)
    for t in range(632,780):
        q.hm=hm=t//60*100+t%60
        if hm==trigger:b['trigger']=hm
        if hm==h:b.update(closed=True,baseEnd=h)
        study.step(q,None,hm)
    assert q.calls==[expected] and study.rows[0]['Hhm']==h and len(q.trace)==1
    q.set_runtime_statistic=lambda k,v:None
    study.finish(q)
print('OK signed rebound, strict bid test, H3 priority, no duplicate, missing data, random control')
