import numpy as np
from math import sqrt
import mf_signals_econ as E
import mf_signals_model as L
import mf_signals_v7 as J
from collections import defaultdict
N=19
X=np.arange(401)
STEP=np.r_[X,-X]*.0001
def side(p):return 1 if p>.55 else 2 if p<.45 else 4
def bins(w):return np.array([w[:150].sum(),w[150:401].sum(),w[401:551].sum(),w[551:].sum()])
def sign(w):return float(w[:401].sum())
def scale(z):
    sd=z.std(0);sd[sd<1e-9]=1.
    return z.mean(0),sd
def features(b,t,d):
    c=np.array([b[m][0] for m in range(t-30,t+1)])
    vol=np.array([b[m][1] for m in range(t-14,t+1)])
    r=np.diff(np.log(c))
    rg=np.ptp(c[:16]);vx=vol[-10:-5].sum()
    a=np.array([np.ptp(c[-16:])/rg if rg else 1.,vol[-5:].sum()/vx if vx else 1.,vol@np.sign(np.diff(c[-16:]))/max(1.,vol.sum())])
    if not d or r.std()<1e-12:return a,None
    e=d*r[-15:].sum()/(r.std()*sqrt(15))
    z=d*(r[-10:-5].sum()-r[-5:].sum())/(r.std()*sqrt(10))
    return a,np.array([e,z,e*z])
def train(hist,q):
    sets={}
    for k in L.SLOTS:
        h=[r for r in hist if q-8<=r[0]<q and r[1]==k]
        if len(h)<50:continue
        z=np.stack([r[2] for r in h]);mu,sd=scale(z)
        sets[k]=(mu,sd,(z-mu)/sd,np.stack([r[3] for r in h]))
    h=[r for r in hist if q-8<=r[0]<q and r[4] is not None]
    if len(h)>=100:
        z=np.stack([r[4] for r in h]);m,s=scale(z)
        z=(z-m)/s;y=np.array([r[5] for r in h])
        w=np.linalg.solve(z.T@z+.1*len(h)*np.eye(3),z.T@y)
        sets['B']=(m,s,w,y.mean())
    return sets
def revise(w,fit,t,a,b,d):
    u=w.copy()
    if t in fit:
        m,s,z,err=fit[t]
        near=np.argsort(np.sum((z-(a-m)/s)**2,1),kind='stable')[:50]
        f=bins(w);p=np.where(f>0,np.maximum(0,f+.5*err[near].mean(0)),0.)
        if p.sum()>0:
            p/=p.sum()
            for j,(l,r) in enumerate([(0,150),(150,401),(401,551),(551,802)]):
                if f[j]>0:u[l:r]*=p[j]/f[j]
    def adjust(y):
        if b is None or 'B' not in fit:return y
        m,s,h,c=fit['B'];v=sign(y)
        if not 1e-12<v<1-1e-12:return y
        p=np.clip(v+d*((b-m)/s@h+c),0,1)
        return np.r_[y[:401]*(p/v),y[401:]*((1-p)/(1-v))]
    return [w,u,adjust(w),adjust(u)]
def summary(w):
    p=sign(w);mass=w[:401]+w[401:]
    return p,int((np.cumsum(mass[::-1])[:-1]>.5).sum()),float(mass@X)
def choose(i,w,s,dl,data,ref,limits):
    # (band,strike,dte,legs,contract names,stat,cost,strikes)
    arr=[];step=s*(1+STEP)
    for g,(dte,m,K,legs,q,valid) in data.items():
        if not valid:continue
        for j,keys in enumerate(J.LEG[i]):
            state,stat=J.price(keys,q,K,m,s,dl,w,step)
            if state or stat[1]<=0:continue
            a,f,_=J.money(keys,q,True)
            arr.append((g,j,dte,{k:legs[k] for k in keys},keys,stat,a+f,[K[k] for k in keys]))
    orig=next((x for x in arr if x[0]==ref and x[1]==0),None)
    if orig is None:return None
    pool=[x for x in arr if x[6]<=orig[6]+1e-8]
    def pick(z,ratio=False):
        return max(z,key=lambda x:(x[5][1]/(x[6] if ratio else 1),x is orig,-x[2],-x[1]))
    best=pick(pool)
    detail=[orig,best]
    if limits:
        val=abs(orig[5][5])
        tight=[x for x in pool if x[6]>=orig[6]*.9-1e-8 and .9*val-1e-8<=abs(x[5][5])<=1.1*val+1e-8]
        detail.extend([pick(pool,True),pick(tight)])
    return detail,len(pool)
class Book:
    def __init__(self):
        self.live={};self.bal=np.full(N,10000.);self.high=self.bal.copy()
        self.r=np.zeros((N,9));self.out=[];self.hist=[];self.fit={}
        self.metrics=defaultdict(lambda:np.zeros((4,7)))
        self.ready=defaultdict(lambda:np.zeros(5));self.pending={}
    def refresh(self,q):
        self.hist=[x for x in self.hist if q-8<=x[0]<q]
        self.fit=train(self.hist,q)
    def order(self,dt,t,s,v,dl,data,ref,b,gate):
        d={1:1,2:-1,4:0}[side(v[0])]
        a,h=features(b,t,d)
        ww=revise(E.dist(v),self.fit,t,a,h,d)
        sm=[summary(w) for w in ww]
        assert abs(sm[0][0]-v[0])<1e-8 and sm[0][1]==L.decode(v)[1]
        mid=ask=None
        if gate is not None:
            m=data[ref][1];q=data[ref][4]
            mid=gate;ask=1e4*sum(q[k][1] for k in 'cp')/s*sqrt(60/m)
        state=[dt,t,[],[],[],None]
        self.pending[t]=(ww,sm,d,a,h,mid,state)
        picks={}
        if not data or ref not in data:return
        for l,(p,mag,avg) in enumerate(sm):
            passed=mid is None or mag>mid
            ctest=ask is None or mag>ask
            alt=l==0 and (mid is None or avg>mid)
            if not (passed or ctest or alt):continue
            i=side(p)
            options=choose(i,ww[l],s,dl,data,ref,l==0)
            if options is None:continue
            pair,n=options
            orig,best=pair[:2]
            for j,valid in [(l,passed),(l+4,ctest)]:
                if not valid:continue
                picks[j]=(i,orig,orig)
                picks[j+8]=(i,best,orig)
            if l==0 and passed:
                for j in [17,18]:picks[j]=(i,pair[j-15],orig)
            if alt:picks[16]=(i,orig,orig)
            state[2].append([l,i,round(p,6),mag,n,round(orig[5][1],3),round(best[5][1],3)])
        if not picks:return
        self.out.append(state)
        return picks,state
    def score(self,dt,t,y):
        ww,sm,d,a,h,mid,state=self.pending.pop(t)
        q=dt//10000*4+(dt//100%100-1)//3
        real=np.eye(4)[int(y[1]>=150)+2*int(not y[0])]
        self.hist.append((q,t,a,real-bins(ww[0]),h,d*(y[0]-sm[0][0])))
        r=self.ready[dt//100]
        r+=[int(t in self.fit),int('B' in self.fit and h is not None),int(mid is not None),int(mid is not None and y[1]>mid),int(h is not None)]
        for l,(p,mag,avg) in enumerate(sm):
            self.metrics[dt//100][l]+=[1,(p-y[0])**2,int((p>.5)==bool(y[0])),abs(mag-y[1]),sum((bins(ww[l])-real)**2),abs(avg-y[1]),int(side(p)!=side(sm[0][0]))]
        if state[2]:state[5]=[y[0],round(y[1],3),round(mid,3) if mid is not None else -1]
    def enter(self,order,quotes,cl):
        picks,state=order
        dt,t=state[:2];cache={};fail={}
        for j,(i,p,orig) in picks.items():
            band,k,dte,legs,keys,stat,cost,K=p
            w=J.money(keys,quotes(legs),True)
            w0=J.money(orig[4],quotes(orig[3]),True) if p is not orig else w
            bad=0
            if j in self.live:bad=4
            elif not w:bad=1
            elif not w0:bad=2
            elif w[0]+w[1]>min(1000,self.bal[j],w0[0]+w0[1])+1e-8:bad=3
            if bad:
                code=(bad,i,band,k,dte)
                fail[code]=fail.get(code,0)|(1<<j)
                continue
            a,f,h=w
            key=(i,band,k)
            if key not in cache:
                record=[0,i,band,k,dte,K,a,h,stat[5],stat[3],stat[6],None]
                cache[key]=record;state[3].append(record)
            raw=cache[key];raw[0]|=1<<j
            self.live[j]=(t,keys,legs,raw)
        state[4]=[[v,*k] for k,v in fail.items()]
    def close(self,m,quotes,b):
        for j,(t,keys,legs,raw) in list(self.live.items()):
            lag=m-t
            if lag<60:continue
            v=J.money(keys,quotes(legs),False)
            if v is None:continue
            val,f,l=v;a,h=raw[6:8]
            net=round(val-a-2*f,8);stress=net-2*f-h-l
            raw[-1]=[lag,val,l]
            z=self.r[j];self.bal[j]+=net;self.high[j]=max(self.bal[j],self.high[j])
            z[:5]+=[1,net,stress,net>0,a+f]
            z[5]=max(z[5],1-self.bal[j]/self.high[j]);z[6]=min(z[6],net)
            z[7]+=lag>60;z[8]+=h+l
            del self.live[j]
    def stats(self):
        assert not self.live and np.allclose(self.bal,10000+self.r[:,1])
        return [[m,*self.ready[m],*r.ravel()] for m,r in sorted(self.metrics.items())]

