import numpy as np
from collections import Counter
from math import log
import mf_signals_v12 as P
import mf_signals_v7 as H
import mf_signals_v9 as V
import mf_signals_v10 as J

def market(b,t):
    if any(t not in b[k] or t-15 not in b[k] for k in ('NVDA','SPY','QQQ','SMH')):return
    if not all(j in b['NVDA'] for j in range(t-15,t+1)):return
    x=[(b[k][t][0]/b[k][t-15][0]-1)*10000 for k in ('NVDA','SPY','QQQ','SMH')]
    s=b['NVDA']
    r=np.diff(np.log([s[j][0] for j in range(t-15,t+1)]))
    v=[s[j][1] for j in range(t-14,t+1)]
    return x+[float(np.linalg.norm(r)*10000),sum(v[-5:])/max(1,sum(v))]

def logistic(X,y,weight=None):
    n=len(y)
    if n<100:return
    z=np.asarray(y,float)
    w=np.ones(n) if weight is None else np.array(weight,float)
    if w[z==0].sum()<=0 or w[z==1].sum()<=0:return
    w/=w.mean()
    mu,sd,X=J.scale(np.array(X,float));X=np.column_stack((np.ones(n),X))
    penalty=np.eye(X.shape[1])*.1;penalty[0,0]=0
    v=np.zeros(X.shape[1])
    for _ in range(80):
        p=1/(1+np.exp(-np.clip(X@v,-40,40)))
        grad=X.T@(w*(p-z))/n+penalty@v
        h=(X.T*(w*p*(1-p)))@X/n+penalty
        step=np.linalg.solve(h,grad)
        v-=step
        if np.max(abs(step))<1e-9:break
    else:raise ValueError('logistic convergence')
    return mu,sd,v

def prob(f,x):
    if f is None or x is None:return
    mu,sd,v=f
    return float(1/(1+np.exp(-np.clip(v[0]+((x-mu)/sd)@v[1:],-40,40))))

def peers(rows):
    if len(rows)<100:return
    mu,sd,Z=J.scale(np.array([r[0] for r in rows],float))
    return mu,sd,Z,np.array([r[1] for r in rows],float)
def nearby(model,x):
    if model is None or x is None:return None,None
    mu,sd,Z,y=model
    ix=np.argsort(np.sum((Z-(x-mu)/sd)**2,axis=1),kind='stable')[:30]
    return int(y[ix].sum()),float(y.mean())
def fit(rows,q):
    r=[u for u in rows if q-8<=u[0]<q]
    f={};y=[int(u[3]>u[4]) for u in r];evt=sum(y)
    if min(evt,len(y)-evt)>=20:f['C']=logistic([u[6] for u in r],y)
    b=[u for u in r if u[5] is not None]
    f['B']=logistic([u[5] for u in b],[int(u[3]>0) for u in b],[abs(u[3]) for u in b])
    logrow=[q,len(r),max([u[1] for u in r],default=0),len(b),evt]
    for ty in (1,2,4):
        g=[u for u in r if u[2]==ty]
        if g:f['C',ty]=float(np.mean([u[3]>u[4] for u in g]))
        for k,j in [('D',7),('S',9)]:
            a=[(u[j],u[j+1]) for u in g if u[j] is not None and u[j+1] is not None]
            f[k,ty]=peers(a);logrow.append(len(a))
    return f,logrow

def decide(mask,values):
    if not mask:return True
    if any(mask&(1<<j) and values[j] is None for j in range(4)):return True
    core=[values[j] for j in (0,1,3) if mask&(1<<j)]
    if not core:return not values[2]
    if mask&4 and not values[2]:return True
    return 2*sum(core)<=len(core)
def label(net,entry):
    if len(net)!=16 or None in net:return
    return int((net[0]>0 or not entry) and net[0]>sorted(net[1:])[7])
def amount(z):
    return None if z is None or z[0]+z[1]>1000 else V.cents(z[0])

class Trial(P.Trial):
    def __init__(self):
        super().__init__()
        self.past=[];self.tr13=[];self.result=[];self.obs=Counter()
        self.b13=np.zeros((32,8));self.c13=np.full(32,10000.);self.h13=self.c13.copy()
    def refresh(self,q):
        super().refresh(q)
        self.past=[r for r in self.past if q-8<=r[0]<q]
        self.f,logrow=fit(self.past,q)
        self.tr13.append(logrow)
    def pre(self,pick,b,K,q,mins,nf,end,v):
        super().pre(pick,b,K,q,mins,nf,end)
        if not pick:return
        _,x,can90,score,actions,_=self.pending
        tr,r,keys,legs,flags,y=pick
        t=tr[2];ty=tr[3]
        xb=P.design(x,15,1) if x[2] is not None else None
        xc=[float(y[0])/tr[5],x[0][3],log(mins),tr[6]/tr[5],float(v[152]),abs(float(v[0])-.5),int(ty==2),int(ty==4)]
        xd=xb+market(b,t) if xb is not None else None
        self.input13=xb,xc,xd
        if actions is None:return
        a=None if score is None else int(actions[15]==0)
        f=self.f
        pb=prob(f['B'],xb);pc=prob(f.get('C'),xc);rc=f.get(('C',ty))
        nd,rd=nearby(f['D',ty],xd)
        votes=[a,None if pb is None else int(pb<.5),None if pc is None or rc is None else int(pc<=rc),None if nd is None else int(nd<15)]
        self.bits=sum(1<<j for j in range(16) if decide(j,votes))
        self.decision=[self.bits,votes,pb,pc,rc,nd,rd]
    def begin(self,live):
        super().begin(live)
        if live:
            self.buy=[None]*16;self.buy[0]=V.cents(self.e[0])
            self.sell=[None]*16;self.path=[];self.available=True
            self.xs=None;self.shadow=(None,None);self.completed13=False
    def watch(self,m,quotes,b):
        if self.cur is None:return
        (tr,r,keys,legs,flags,y),x,can90,score,actions,end=self.cur
        i=m-tr[2]
        if 2<=i<=16 or i in (30,45,59) or 60<=i<=75:
            q=quotes(legs)
            if i<=16:
                val=amount(H.money(keys,q,True))
                if self.available:self.buy[i-1]=val
                self.available=val is not None
            if i in (15,30,45,59) or i>=60:
                sell=H.money(keys,q,False)
                bid=V.cents(sell[0]) if sell else None
                if i>=60:self.sell[i-60]=bid
                else:
                    a,f,h=self.e
                    self.path.append(None if bid is None else (bid/100-a-2*f)/(a+f))
                    if i==59 and len(self.path)==4 and None not in self.path:
                        ctx=market(b,m)
                        if ctx is not None:
                            self.xs=self.path+[2*sell[2]/sell[0]]+ctx
                            self.shadow=nearby(self.f['S',tr[3]],self.xs)
        if not self.completed13 and (not self.selected or r[11] is not None) and (i>=75 or (not can90 and i>=60)):
            self.complete13()
        super().watch(m,quotes)
    def complete13(self):
        self.completed13=True
        (tr,r,keys,legs,flags,y),x,can90,score,actions,end=self.cur
        a,f,h=self.e
        ty=tr[3]
        xb,xc,xd=self.input13
        ne=[None if b is None or c is None else c-b-200*f for b,c in zip(self.buy,self.sell)]
        ns=[None if c is None else c-self.buy[0]-200*f for c in self.sell]
        de=label(ne,True);ds=label(ns,False)
        self.obs['entered']+=1
        if ne[0] is not None:
            self.obs['punctual']+=1
            if de is not None:self.obs['entry_grid']+=1
            if ds is not None:self.obs['exit_grid']+=1
            self.past.append((self.q,tr[1],ty,ne[0],self.buy[0]+100*f,xb,xc,xd,de,self.xs,ds))
        if not self.selected:return
        assert r[11] is not None
        lag,bid,sp=r[11]
        self.result.append([*r[:5],r[10],r[13],r[11],self.decision,self.shadow,ne,ns,xd,self.xs])
        z=(bid-self.buy[0])/100-2*f
        stress=z-2*f-h-sp/200
        for j in range(16 if r[13]&4 else 32):
            if not self.bits&(1<<(j%16)):continue
            assert self.c13[j]>=a+f
            self.c13[j]+=z;self.h13[j]=max(self.h13[j],self.c13[j])
            row=self.b13[j];row[:5]+=[1,z,stress,z>0,a+f]
            row[5]=max(row[5],1-self.c13[j]/self.h13[j]);row[6]=min(row[6],z);row[7]+=lag>60
    def stats(self):
        parent=super().stats()
        assert len(self.out)==len(self.result) and np.allclose(self.c13,10000+self.b13[:,1])
        return [self.result,self.b13.tolist(),self.tr13,dict(self.obs),parent[1],parent[2],parent[3]]

