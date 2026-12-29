from mf_signals_v11 import *
from types import SimpleNamespace as O
for side in (1,-1):
    assert inv(100,100,0,side,300)==0.
    for spot in (99.,100.,101.):
        v=.3*sqrt(329/(390*252))
        z=log(spot/100)/v+v/2
        midvalue=side*(spot*cdf(side*z)-100*cdf(side*(z-v)))
        assert abs(inv(spot,100,midvalue,side,329)-.3)<1e-6
        assert abs(norm(np.array([z]))[0]-cdf(z))<1e-7
b=Book()
r=[240101,'AAPL',1,1000000,100000,100,102,329,170000,10000,-15000,102,135,137,1008000,61,'O']
assert len(r)==17
for j in range(22):
    r[0]+=1
    b.begin(r[0])
    x=features(r,b.ctx)
    v=predict(b.model,x,r[1])
    assert v==([None]*7 if j<20 else [31.]*7),v
    b.finish(r,x)
assert abs(x[10]-31)<.001 and x[10]!=x[11]
assert 0<x[14]<1 and x[15]>0 and abs(x[16]-.8)<1e-6
try:b.begin(r[0])
except AssertionError:pass
else:raise AssertionError('future')
assert not act(0) and not act(-.1) and act(.01) and act(None)
assert [family(t) for t in ('NVDA','SPY','HYG','GLD')]==[0,1,2,3]
t=Study(); t.pending=[];sym='SPY'
for val in [-1,1]:
    logs=[]
    q=O(portfolio={sym:O(quantity=1)},send=lambda a,n:logs.append(n),signal=[3],quote=lambda data,k:(101,101),shot=lambda data,k:[93,95,1])
    d=dict(r11=r[:11],x11=[x,x],p11=[[val]*7]*2,k=sym,d=1,s=sym,ref=100,vol=.01,closed=True,baseEnd=1034,actual='ATM',pool={'ATM':{}})
    t.seen=set();t.openrow(q,d,sym,102,'O')
    t.follow(q,None,1033,None);t.follow(q,None,1034,None)
    assert logs==([1,-1] if val>0 else [])
    assert len(t.books[0].h)==int(val==1)
    t.follow(q,None,1259,None)
assert len(t.books[0].h)==2
print('IV, option scenario, flags, session embargo, fit, decisions, H3 positive and veto, learning after rejection OK')
