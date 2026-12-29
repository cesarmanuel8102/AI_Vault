from mf_signals_v10 import *
from mf_signals_learn import *
from types import SimpleNamespace as Obj
from datetime import date
x=(1100,2300,0,5,-200,0,5000,20000)
data=[(i,'SPY',x,i,'W') for i in range(20)]
assert fit(data[:-1]) is None and predict(fit(data),x)==9.5
assert keep(None) and not keep(0) and not keep(-1) and keep(1)
assert predict(fit(data+[data[0]]),x)==9.5
school=School()
school.history=data+[(19,'NVDA',x,-61,'A')]
pred=school.forecast(Obj(day=20),x)
assert pred==[7.5]*6+[9.5]*6,pred
try:
    school.forecast(Obj(day=19),x)
except AssertionError:pass
else:raise AssertionError('leak')
class Mock:
    sector10={'SPY':0,'QQQ':1,'XLK':2}
    ctxret={'SPY':.001,'XLK':-.001}
    signal=[1]
    year=2024
    day=date(2024,1,3)
    assess=True
    probes=[]
    def shot(self,data,s):return [self.bid,103,1]
    def quote(self,data,s):
        if s=='a':return [100-self.d*(2 if self.hm==1042 else 1)]*2
        return [1.,1.03]
    def send(self,v,side):
        assert side==-1
        self.calls.append(self.hm)
    def set_runtime_statistic(self,k,v):pass
s=Obj(id=Obj(strike_price=100))
class Sym:
    id=s.id
s=Sym()
for d in (1,-1):
 for h,trigger,prediction,expected in [(1038,1037,-1,1038),(1048,1047,-1,1048),(1132,None,None,1132),(1132,None,0.,1048),(1132,None,1.,1132),(1103,1102,-1.,1048)]:
    q=Mock()
    q.transactions=Obj(get_open_orders=lambda s:[])
    q.portfolio={s:Obj(quantity=1)}
    q.trace=[];q.calls=[];q.hm=1032;q.bid=101;q.d=d
    b=dict(actual='ATM',pool=dict(ATM=dict(legs={s:1})),ref=100,d=d,k='QQQ',s='a',closed=False,trigger=None,vol=.02)
    study=Study()
    study.school.forecast=lambda q,x:[prediction]*12
    study.start(q,None,b)
    for t in range(632,780):
        q.hm=hm=t//60*100+t%60
        q.bid=102 if hm>1100 else 99
        if hm==trigger:b['trigger']=hm
        if hm==h:b.update(closed=True,baseEnd=h)
        study.step(q,None,hm)
        study.school.watch(q,None,hm,None,None,None)
        if hm<1259:assert not study.school.history
    assert q.calls==[expected] and study.rows[0]['Hhm']==h and len(q.trace)==1
    if trigger is None or trigger>1047:
        assert study.school.history[0][3]==3
        assert study.school.history[0][2][1]>0
    study.finish(q)
print('Day weights, 20-session gate, no future, no NVDA, signed rules, H3, timed release OK')

assert context(1,98,100,101,.003,[0,.01,.02,-.01])==(100000,70000,25000)
assert context(-1,101,100,99,.003,[0,.01,.02,-.01])==(100000,130000,-25000)
assert context(1,100,100,101,.003,[1])[0]==0
assert context(1,100,100,101,.003,[None])==(None,)*3
assert score(train(data),x[:5]+(None,)*3)==[9.5]*6
assert len(scores)==12 and fields[-1]=='keep10'
assert augment(Mock(),dict(k='SPY',d=1),100,101,102)==(None,)*3
print('Context OK')
