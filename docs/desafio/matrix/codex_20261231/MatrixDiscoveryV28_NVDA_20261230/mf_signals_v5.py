import numpy as np
from collections import defaultdict
from math import sqrt,log,exp
import mf_signals_model as L
import mf_signals_econ as E
import mf_signals_v3 as V
N=19
TYPES=(7,1,2,8,9,5,6,4)
LEGS=E.LEGS+({'I':1},{'J':1})
def size(i,n,q,entry):
    if not all(E.good(q.get(k),n if k=='s' else 1,entry) for k in LEGS[i]):return
    a=h=0.
    for k,j in LEGS[i].items():
        b,r=q[k][:2];sz=n if k=='s' else 100
        a+=sz*j*(r if (j>0)==entry else b)
        h+=sz*(r-b)*.5
    return a,float(len(LEGS[i])),h
def valid(i,s,K,capital):
    if s is None:return False
    a,f,h=s
    if a<=0 or a+f>min(1000,capital):return False
    if i in (5,6):
        k,l=LEGS[i]
        if a+f>=100*abs(K[k]-K[l]):return False
    return True
def iv(s,K,q,m):
    if m<=0 or not all(E.good(q.get(k)) for k in 'cp'):return
    z=[E.varfit(s,K[k],c,E.mid(q[k])) for k,c in zip('cp',(1,-1))]
    if None not in z:return sum(z)/2*sqrt(252*390/m)
def iv_x(s,K,q,m,x):
    v=iv(s,K,q,m)
    if v is None:return
    return (v,log(m),x[0],x[1],x[4],x[10],sum((q[k][1]-q[k][0])/E.mid(q[k]) for k in 'cp')*.5)
def train(hist,q):
    r=[v for a,v in hist if q-8<=a<q]
    if len(r)<100:return None,len(r)
    X=np.array([x for x,y in r]);Y=np.array([y for x,y in r])
    m=X.mean(0);s=X.std(0);s[s<1e-9]=1.
    z=(X-m)/s
    w=np.linalg.solve(z.T@z+len(z)*.1*np.eye(len(m)),z.T@Y)
    return (m,s,w,Y.mean()),len(r)
def delta(f,x):
    if x is None or f is None:return 0.
    m,s,w,b=f
    return float(((np.array(x)-m)/s)@w+b)
def es(g,w):
    ix=np.argsort(g);p=w[ix]
    a=np.minimum(np.cumsum(p),.05)
    return max(1.,-float(np.diff(np.r_[0.,a])@g[ix])/.05)
def path(k,s,K,q,mins,ratio,term):
    if k=='s':return term
    if not E.good(q.get(k)):return
    c=1 if k in 'cCI' else -1
    sig=E.varfit(s,K[k],c,E.mid(q[k]))
    if not sig:return
    return E.mark(term,K[k],c,sig*ratio*sqrt((mins-60)/mins))
def rescue(s,K,q,mins,returns):
    a=size(4,1,q,True)
    if a is None or not len(returns):return None
    p,f,h=a;val=0.
    for k in 'CP':
        v=path(k,s,K,q,mins,1.,s*(1+returns))
        if v is None:return None
        val+=100*v.mean()
    return val-p-4*f-3*h
def menu(s,K,q,m,v,ratio):
    w=E.dist(v)
    step=np.arange(401)/1.e4
    y=s*np.r_[1+step,1-step]
    paths=[{k:path(k,s,K,q,m,b,y) for k in q} for b in (1.,ratio)]
    opts={}
    for i in TYPES:
        n=1
        if i==7:
            if not E.good(q.get('s')):continue
            n=int(min(999./q['s'][1],*q['s'][2:]))
            if not n:continue
        t=size(i,n,q,True)
        if not valid(i,t,K,1000.):continue
        a,f,h=t
        mu=[];score=[]
        for d in paths:
            if any(d.get(k) is None for k in LEGS[i]):
                mu.append(None);score.append(None);continue
            g=sum((n if k=='s' else 100)*j*d[k] for k,j in LEGS[i].items())
            if i in (5,6):
                k,l=LEGS[i]
                g=np.clip(g,0.,100*abs(K[k]-K[l]))
            g=g-a-2*f-h
            ev=float(w@g)
            mu.append(ev);score.append(ev/es(g,w))
        opts[i]=(n,a+f,mu,score)
    return opts
def select(opts,original,p,tail,emp):
    direct=1 if p>.55 else 2 if p<.45 else 4
    picks={}
    for j in range(N):
        a,b,c,d=[bool(j<16 and j&r) for r in (1,2,4,8)]
        if not a and not original:continue
        best=None
        for i in (TYPES if c else (direct,)):
            if i not in opts:continue
            n,cost,mu,sc=opts[i]
            if i==4 and (j==16 or (j==17 and not tail) or (d and not tail and (emp is None or emp<=0))):continue
            if a or b or c or i==4 or j==18:
                if mu[int(b)] is None or mu[int(b)]<=0:continue
            key=(sc[int(b)] if c else 1.,-cost)
            if best is None or key>best:
                best=key;picks[j]=(i,n,mu)
    return picks
def pairs():
    return [(j,j+(1<<k)) for k in range(4) for j in range(16) if not j&(1<<k)]+[(0,8),(17,8),(18,2),(0,15),(16,15)]
class Book:
    def __init__(self):
        self.low=10000.;self.live={};self.bal=np.full(N,10000.);self.high=self.bal.copy()
        self.r=np.zeros((N,25));self.by=np.zeros((N,10,3))
        self.mo=defaultdict(lambda:np.zeros((N,3)))
        self.days=defaultdict(lambda:np.zeros((N,2)))
        self.selected=np.zeros((N,6));self.cohort=[];self.trades=[{} for j in range(N)]
        self.start={};self.mae=defaultdict(lambda:np.zeros(3))
    def enter(self,picks,q,K,dt,t,legs,tail,emp):
        for j,(i,n,mu) in picks.items():
            z=self.r[j];z[0]+=1
            if j in self.live:z[1]+=1;continue
            a=size(i,n,q,True)
            if a is None:z[2]+=1;continue
            if not valid(i,a,K,self.bal[j]):z[3]+=1;continue
            self.live[j]=(i,n,mu,dt,t,legs,a,tail,emp,K)
            self.start.setdefault((dt,t),[]).append(j)
    def score(self,dt,t,v,y):
        for j in self.start.pop((dt,t),[]):self.selected[j]+=[1,*L.metrics(L.decode(v),y)[:5]]
    def close(self,j,m,q):
        i,n,mu,dt,t,legs,(a,f,h),tail,emp,K=self.live[j]
        x=size(i,n,q,False)
        if x is None:return
        b,g,l=x
        net=round(b-a-f-g,8);stress=net-f-g-h-l
        self.bal[j]+=net;self.low=min(self.low,self.bal[j]);self.high[j]=max(self.high[j],self.bal[j])
        z=self.r[j];z[4:14]+=[1,net,stress,net>0,a+f,f+g,h+l,m>t+60,m-t-60,net<0]
        z[14]=max(z[14],1-self.bal[j]/self.high[j])
        if net<z[15]:z[15:19]=[net,dt,t,i]
        pred=mu[int(j<16 and bool(j&2))]
        if pred is not None:z[19:24]+=[1,pred,net,abs(net-pred),int((pred>0)==(net>0))]
        z[24]=min(z[24],stress)
        self.mo[dt//100][j]+=[1,net,stress]
        self.by[j,i]+=[1,net,stress];self.days[dt][j]+=[net,stress]
        self.trades[j][dt,t]=(i,net,stress)
        if j==0:
            if None not in mu:self.mae[dt//100]+=[1,abs(net-mu[0]),abs(net-mu[1])]
            if i==4:self.cohort.append([dt,t,K['C'],K['P'],int(tail),emp if emp is not None else -99999,mu[0],mu[1],a+f,net,stress])
        del self.live[j]
    def stats(self):
        assert not self.live
        for j,z in enumerate(self.r):
            assert z[0]==sum(z[1:5]) and abs(self.bal[j]-10000-z[5])<1.e-5
        return np.array(list(self.days.values()))
    def switch(self,u,v):
        a,b=self.trades[u],self.trades[v]
        z=np.zeros(8)
        for k in a.keys()|b.keys():
            if k not in a:z[:2]+=[1,b[k][1]]
            elif k not in b:z[2:4]+=[1,a[k][1]]
            elif a[k][0]!=b[k][0]:z[4:6]+=[1,b[k][1]-a[k][1]]
            else:z[6:8]+=[1,b[k][1]-a[k][1]]
        return z
