import numpy as np
from math import log,exp,sqrt
import mf_signals_v9 as V
import mf_signals_econ as E

def payoff(s,v,dl,data,keys,raw):
    _,m,K,legs,q=data
    a,f,h=V.H.money(keys,q,True)
    y=s*(1+V.STEP);w=E.dist(v)
    g=np.full(len(w),-float(a+2*f+h))
    for k in keys:
        c=1 if k in ('c','C') else -1
        vol=E.varfit(s,K[k],c,E.mid(q[k]))
        g+=100*E.mark(y,K[k],c,vol*exp(dl)*sqrt((m-60)/m))
    assert abs(w@g-raw)<1e-6 and g.min()>-10000
    win=float(w@(g>0));loss=float(w@(g<0))
    gain=float(w@np.maximum(g,0))/win if win else 0.
    cost=float(w@np.maximum(-g,0))/loss if loss else 0.
    score=float(w@np.log1p(g/10000))*10000
    return score,win,gain,loss,cost

def inputs(tr,ev):
    _,_,_,typ,rv,a,sp,x=tr[:8]
    if x is None:return None,None
    iv,lm,p,mag=x[2],x[3],x[5],x[6]
    return np.array([ev/a,sp/a,iv,lm,rv,abs(p-.5),int(typ==2),int(typ==4)]),np.array([iv,lm,a,sp/a,mag])

def scale(X):
    mu=X.mean(0);sd=X.std(0);sd[sd<1e-10]=1.
    return mu,sd,(X-mu)/sd

def logistic(X,y):
    y=np.asarray(y,float);n=len(y)
    if n<100 or min(y.sum(),n-y.sum())<20:return
    mu,sd,Z=scale(np.asarray(X,float));Z=np.column_stack((np.ones(n),Z))
    penalty=.1*np.eye(Z.shape[1]);penalty[0,0]=0.
    b=np.zeros(Z.shape[1]);b[0]=log(y.mean()/(1-y.mean()))
    for _ in range(80):
        p=1/(1+np.exp(-np.clip(Z@b,-40.,40.)))
        H=(Z.T*(p*(1-p)))@Z/n+penalty
        step=np.linalg.solve(H,Z.T@(p-y)/n+penalty@b)
        b-=step
        if abs(step).max()<1e-9:break
    else:raise ValueError('logit convergence')
    return mu,sd,b,float(y.mean())
def fit_cases(history,q):
    rows=[r for r in history if q-8<=r[0]<q and r[7] is not None]
    y=[int(r[9]<=-.5*r[11]) for r in rows]
    feat=[inputs(r,r[10][0]) for r in rows]
    tail=logistic([z[0] for z in feat],y)
    peers={}
    for typ in (1,2,4):
        idx=[j for j,r in enumerate(rows) if r[3]==typ]
        if len(idx)<30:continue
        mu,sd,z=scale(np.stack([feat[j][1] for j in idx]))
        peers[typ]=(mu,sd,z,np.array([rows[j][9] for j in idx]))
    return tail,peers,len(rows),sum(y)
def classify(fit,tr,ev):
    tail,peers=fit[:2];x,z=inputs(tr,ev)
    p=freq=avg=None
    if x is not None and tail is not None:
        mu,sd,b,freq=tail
        p=float(1/(1+np.exp(-np.clip(b[0]+((x-mu)/sd)@b[1:],-40.,40.))))
    if z is not None and tr[3] in peers:
        mu,sd,Z,result=peers[tr[3]]
        ids=np.argsort(np.sum((Z-(z-mu)/sd)**2,axis=1),kind='stable')[:30]
        avg=float(result[ids].mean())
    return p,freq,avg
def rules(score,bid,p,avg):
    cover=1+2*int(bid is not None)+4*int(p is not None)+8*int(avg is not None)
    veto=int(score<=0)+2*int(bid is not None and bid<0)+4*int(p is not None and p>=.25)+8*int(avg is not None and avg<0)
    return cover,veto
def active(old,veto):
    return [k for k in range(32) if (k<16 or old) and not ((k%16)&veto)]

class Ledger(V.Ledger):
    def __init__(self):
        super().__init__()
        self.book=np.zeros((32,8))
        self.cash=np.full(32,10000.);self.peak=self.cash.copy()
    def refresh(self,q):
        super().refresh(q)
        self.fit10=fit_cases(self.history,q)
        self.trainlog[-1].extend(self.fit10[2:])
    def decide(self,dt,t,s,v,dl,rv,gate,data):
        z=super().decide(dt,t,s,v,dl,rv,gate,data)
        if not z or z[1] is None:return z
        tr,rec,keys,legs,flags,y=z
        score,win,gain,loss,cost=payoff(s,v,dl,data,keys,y[0])
        bid=float(y[16]) if rec[6]&2 else None
        p,freq,avg=classify(self.fit10,tr,y[0])
        cov,veto=rules(score,bid,p,avg)
        rec[9]=[V.cents(y[0]),V.cents(y[16])]
        rec.extend([cov,veto,score,win,gain,loss,cost,p,freq,avg])
        return z
    def enter(self,pick,quotes,cl):
        super().enter(pick,quotes,cl)
        if self.live and pick[1] is not None:
            r=pick[1]
            use=active(bool(r[8]&(1<<17)),r[13])
            assert all(self.cash[u]>=sum(self.live[1][:2]) for u in use)
    def close(self,m,quotes,b):
        pick,(a,f,h)=self.live
        r=pick[1];n=len(self.history)
        super().close(m,quotes,b)
        if len(self.history)>n:
            self.history[-1]=self.history[-1]+(a+f,)
        if self.live or r is None:return
        lag,c,l=r[11];val=c/100.
        z=round(val-a-2*f,8);stress=z-2*f-h-l/200
        for u in active(bool(r[8]&(1<<17)),r[13]):
            self.cash[u]+=z;self.peak[u]=max(self.peak[u],self.cash[u])
            row=self.book[u]
            row[:5]+=[1,z,stress,z>0,a+f]
            row[5]=max(row[5],1-self.cash[u]/self.peak[u])
            row[6]=min(row[6],z);row[7]+=lag>60
    def stats(self):
        out=super().stats()
        assert np.allclose(self.cash,10000+self.book[:,1])
        return out+[self.book.tolist()]

