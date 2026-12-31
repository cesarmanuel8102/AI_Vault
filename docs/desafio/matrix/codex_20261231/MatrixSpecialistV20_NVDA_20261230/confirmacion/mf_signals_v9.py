import numpy as np
from collections import Counter
from math import log
import mf_signals_econ as E
import mf_signals_model as L
import mf_signals_v5 as W
import mf_signals_v7 as H

N=19
STEP=np.r_[np.arange(401),-np.arange(401)]*.0001

def fit(x,y):
    if len(y)<100:return
    x=np.array(x,float);y=np.array(y,float)
    mu=x.mean(0);sd=x.std(0);sd[sd<1e-9]=1.
    z=(x-mu)/sd
    return mu,sd,np.linalg.solve(z.T@z+.1*len(z)*np.eye(len(mu)),z.T@(y-y.mean())),y.mean()
def estimate(f,x):
    m,s,w,c=f
    return float((np.asarray(x)-m)/s@w+c)
def ridge_x(ev,ask,spread):return [ev,ask,spread]
def build(hist,q):
    # q, date, slot, type, realized volatility, ask, spread, model B inputs, realized bid, net, forecast
    hist=[r for r in hist if q-8<=r[0]<q]
    F={'n':len(hist),'last':max((r[1] for r in hist),default=0)}
    b=[x for x in hist if x[7] is not None]
    F['B']=fit([x[7] for x in b],[x[8] for x in b])
    F['nb']=len(b)
    for j in (0,2):
        F['A',j]=fit([ridge_x(x[10][j],x[5],x[6]) for x in hist],[x[9]-x[10][j] for x in hist])
    if not hist:return F
    res=np.array([x[9]-x[10][:8] for x in hist])
    t=np.array([x[2] for x in hist]);rv=np.array([x[4] for x in hist])
    high=np.zeros(len(hist),bool)
    for k in set(t):
        F['cut',k]=np.percentile(rv[t==k],75)
        high[t==k]=rv[t==k]>F['cut',k]
    for i in (1,2,4):
        use=np.array([x[3]==i for x in hist])
        n=int(use.sum())
        if n<50:continue
        avg=res[use].mean(0)
        if len({x[1]//100 for x in hist if x[3]==i})>=6:
            F['C',i]=n/(n+100)*(avg[:4]-res[:,:4].mean(0))
        for flag in (False,True):
            cell=use&(high==flag)
            if cell.sum()>=50:F['D',i,flag]=.5*(res[cell].mean(0)-avg)
    return F

def forecast(F,i,t,rv,ask,spread,x,raw):
    # bit order A B C D. component 16 is the unmixed B diagnostic
    y=np.full(17,float(raw));bm=0
    if x is not None and F.get('B') is not None:
        y[16]=max(0.,estimate(F['B'],x))-ask-2*(2 if i==4 else 1)
        y[2]=.5*(raw+y[16]);bm|=2
    for j in (0,2):
        y[1+j]=y[j]
        f=F.get(('A',j))
        if f is not None:
            y[1+j]+=estimate(f,ridge_x(y[j],ask,spread));bm|=1
    y[4:8]=y[:4]
    if ('C',i) in F:
        y[4:8]+=F['C',i];bm|=4
    y[8:16]=y[:8];reg=-1
    if ('cut',t) in F:
        reg=int(rv>F['cut',t])
        if ('D',i,reg) in F:
            y[8:16]+=F['D',i,reg];bm|=8
    assert np.isfinite(y).all()
    return y,bm,reg
def cents(x):return int(round(100*x))
class Ledger:
    def __init__(self):
        self.live=None;self.history=[];self.model={}
        self.q=None;self.out=[];self.trainlog=[];self.count=Counter()
        self.r=np.zeros((N,8));self.bal=np.full(N,10000.);self.top=self.bal.copy()
    def refresh(self,q):
        self.q=q
        self.history=[x for x in self.history if q-8<=x[0]<q]
        self.model=build(self.history,q)
        self.trainlog.append([q,self.model['n'],self.model['nb'],self.model['last'],sum(x[9]<=0 for x in self.history),sum(x[10][0]<=0 for x in self.history)])
    def decide(self,dt,t,s,v,dl,rv,gate,data):
        self.count['origin']+=1
        if not data:return
        dte,m,K,legs,q=data
        p=float(v[0])
        i=1 if p>.55 else 2 if p<.45 else 4
        keys=H.LEG[i][0]
        status,vals=H.price(keys,q,K,m,s,dl,E.dist(v),s*(1+STEP))
        if status:
            self.count['reject'+str(status)]+=1;return
        raw=vals[1];a,f,h=H.money(keys,q,True)
        iv=W.iv(s,K,q,m)
        mag=float(v[3:403].sum())
        x=None if iv is None else [a,2*h,iv,log(m),dl,p,mag,float(v[152]),int(i==2),int(i==4)]
        y,bits,reg=forecast(self.model,i,t,rv,a,2*h,x,raw)
        old=raw>0 and (gate is None or L.decode(v)[1]>gate)
        wide=raw>0 and (gate is None or mag>gate)
        record=None;flags=0
        if old or wide:
            self.count['union']+=1
            flags=sum(1<<j for j in range(17) if y[j]>0)+(int(old)<<17)+(int(wide)<<18)
            record=[dt,t,i,dte,[K[k] for k in keys],cents(a),bits,reg,flags,[cents(u) for u in y],None,None]
            self.out.append(record)
        self.count['priced']+=1
        train=(self.q,dt,t,i,rv,a,2*h,x)
        return train,record,keys,{k:legs[k] for k in keys},flags,y
    def enter(self,pick,quotes,cl):
        tr,rec,keys,legs,flags,y=pick
        if self.live:raise RuntimeError('Concurrent inventory')
        e=H.money(keys,quotes(legs),True)
        if not e or e[0]+e[1]>1000:
            self.count['no_entry']+=1
            if rec is not None:rec[10]=-1 if not e else -2
            return
        if rec is not None:
            rec[10]=[cents(e[0]),round(200*e[2])]
        self.live=pick,e
    def close(self,m,quotes,b):
        (tr,rec,keys,legs,flags,y),(a,f,h)=self.live
        lag=m-tr[2]
        if lag<60:return
        e=H.money(keys,quotes(legs),False)
        if e is None:
            if rec is None:
                self.live=None;self.count['missing_bid']+=1
            return
        value,_,l=e
        z=round(value-a-2*f,8);stress=z-2*f-h-l
        if lag==60:
            self.history.append((*tr,value,z,y));self.count['labels']+=1
        else:self.count['late']+=1
        if rec is not None:
            rec[11]=[lag,cents(value),round(200*l)]
            for j in range(N):
                if not flags&(1<<j):continue
                assert a+f<=self.bal[j]
                self.bal[j]+=z;self.top[j]=max(self.top[j],self.bal[j])
                u=self.r[j];u[:5]+=[1,z,stress,z>0,a+f]
                u[5]=max(u[5],1-self.bal[j]/self.top[j]);u[6]=min(u[6],z);u[7]+=lag>60
        self.live=None
    def stats(self):
        assert not self.live and np.allclose(self.bal,10000+self.r[:,1])
        assert self.count['priced']==sum(self.count[k] for k in ['labels','no_entry','missing_bid','late'])
        assert all(x[10] is not None for x in self.out)
        return [self.trainlog,dict(self.count),self.r.tolist(),self.out]

