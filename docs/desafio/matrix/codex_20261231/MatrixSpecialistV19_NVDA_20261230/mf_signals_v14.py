import numpy as np
from math import log,sqrt
import mf_signals_v12 as P
import mf_signals_v9 as V
import mf_signals_v7 as H
import mf_signals_econ as E

def feature(b,m,ty,keys,K,q,mins):
    a=H.money(keys,q,True)
    if not a or a[0]+a[1]>1000 or mins<=60:return
    r=b['NVDA'];y=b['SMH']
    if any(k not in r or k not in y for k in range(m-30,m+1)):return
    s=r[m][0];iv=ex=0.
    for k in keys:
        side=1 if k in ('c','C') else -1
        p=E.mid(q[k]);sig=E.varfit(s,K[k],side,p)
        if sig is None:return
        iv+=sig*sqrt(252*390/mins)/len(keys)
        ex+=100*(p-max(0.,side*(s-K[k])))
    z=[int(ty==2),int(ty==4),a[0],iv,ex/a[0],mins,m,2*a[2]+2*a[1]]
    v=[r[k][0] for k in range(m-30,m+1)]
    dr=[log(w/u) for u,w in zip(v,v[1:])]
    vol=[r[k][1] for k in range(m-29,m+1)]
    sv=[w if u>0 else -w if u<0 else 0 for u,w in zip(dr,vol)]
    for i in (5,10,15,30):
        h=log(s/v[-i-1])
        d=1 if ty==1 else -1 if ty==2 else int(h>0)-int(h<0)
        z.extend([d*h,d*(h-log(y[m][0]/y[m-i][0])),sqrt(sum(x*x for x in dr[-i:])),d*sum(sv[-i:])/max(1,sum(vol[-i:]))])
    return z

def norm(x,w):
    mu=w@x;sd=np.sqrt(w@((x-mu)**2));sd[sd<1e-9]=1.
    return mu,sd
def interact(x):
    return np.stack([x[...,i]*x[...,j] for i,j in ((16,19),(17,16),(18,3),(4,5))],axis=-1)
def fit14(history,out):
    pools=[r[2+out] for r in history if r[2+out]]
    if len(pools)<100:return
    x=np.array([a for p in pools for a,y in p],float)
    y=np.array([y for p in pools for a,y in p],float)
    w=np.array([1/len(p) for p in pools for _ in p])/len(pools)
    mu,sd=norm(x,w);z=(x-mu)/sd
    if not out:
        c=interact(z);u,v=norm(c,w)
        z=np.column_stack((z,(c-u)/v))
    else:u=v=None
    t=z.T*w;g=t@z+.1*np.eye(z.shape[1]);c0=w@y;h=t@(y-c0)
    weights=[]
    for i in range(1 if out else 4):
        cols=list(range(z.shape[1] if out else 24 if i&2 else 8))
        if i&1:cols.extend(range(24,28))
        beta=np.zeros(len(h));beta[cols]=np.linalg.solve(g[np.ix_(cols,cols)],h[cols])
        weights.append(beta)
    return mu,sd,u,v,c0,np.array(weights)
def score14(f,x):
    if f is None or x is None:return
    mu,sd,u,v,c0,beta=f
    z=(np.array(x)-mu)/sd
    if u is not None:z=np.concatenate((z,(interact(z)-u)/v))
    r=c0+beta@z
    assert np.isfinite(r).all()
    return r.tolist()
def late(j,e,tape):
    if not e or any(i not in tape for i in range(j+1,j+60)):return
    a=e[0]
    v=[(tape[i][0]-a-200*e[2])/(a+100*e[2]) for i in range(j+1,j+60)]
    p,q,r,s=[v[u-1] for u in (15,30,45,59)]
    bid,sp=tape[j+59]
    return [p,q,r,s,max(v)-s,(s-r)/14-(r-q)/15,sp/(bid+sp*.5)]
def coins(z):return [V.cents(z[0]),round(200*z[2]),int(z[1])]
def decide(ch,p,j):
    for i in range(1,8):
        if ch[i]<0 and (not j or i&1) and p is not None and p[i//2]>0:ch[i]=j

class Trial(P.Trial):
    def __init__(self):
        super().__init__()
        self.scan=None;self.archive=[];self.train14=[];self.result=[]
        self.b14=np.zeros((16,8));self.c14=np.full(16,10000.);self.p14=self.c14.copy()
    def refresh(self,q):
        assert self.scan is None
        super().refresh(q)
        self.archive=[r for r in self.archive if q-8<=r[0]<q]
        self.fit14=fit14(self.archive,0);self.dfit=fit14(self.archive,1)
        self.train14.append([q,max([r[1] for r in self.archive],default=0)]+[sum(int(bool(x[i])) for x in self.archive) for i in (2,3)]+[sum(len(x[i]) for x in self.archive) for i in (2,3)])
    def pre(self,pick,b,K,q,mins,nf,end):
        super().pre(pick,b,K,q,mins,nf,end)
        assert self.scan is None
        if not pick:return
        tr,r,keys,legs,flags,y=pick
        _,x,can90,score,actions,_=self.pending
        self.active=bool(actions is not None and not r[13]&4 and actions[15])
        self.scan=(tr,r,keys,legs,K,mins,end)
        self.v13=None if score is None else V.cents(score[15][1])
        self.ch=[0]+([-1]*7 if self.fit14 else [0]*7)
        self.x14={};self.ent={};self.tape={};self.liquid=set();self.dx={};self.dv={};self.ev14={}
        self.snap(0,b,q)
    def snap(self,j,b,q):
        tr,r,keys,legs,K,mins,end=self.scan
        a=H.money(keys,q,True)
        if a and a[0]+a[1]<=1000:self.liquid.add(j)
        z=feature(b,tr[2]+j,tr[3],keys,K,q,mins-j)
        if z is None:return
        self.x14[j]=z
        if self.active:
            p=score14(self.fit14,z)
            if p is not None:
                self.ev14[j]=[V.cents(x) for x in p]+[sum(1<<i for i,x in enumerate(p) if x>0)]
                decide(self.ch,p,j)
    def watch(self,m,quotes,b):
        super().watch(m,quotes)
        if self.scan is None:return
        tr,r,keys,legs,K,mins,end=self.scan
        i=m-tr[2]
        if i<=0:return
        if m>=end:raise ValueError('unresolved V14')
        q=quotes(legs)
        if i<=15:self.snap(i,b,q)
        if i<=16:
            e=H.money(keys,q,True)
            if e and e[0]+e[1]<=1000:self.ent[i-1]=coins(e)
        v=H.money(keys,q,False)
        if v:self.tape[i]=coins(v)[:2]
        if 59<=i<=74:
            j=i-59
            x=late(j,self.ent.get(j),self.tape)
            if x is not None:
                self.dx[j]=x
                if self.active and self.dfit and m+16<end:
                    self.dv[j]=score14(self.dfit,x)[0]
        if i<90:return
        self.finish14()
    def finish14(self):
        tr,r,keys,legs,K,mins,end=self.scan
        js=sorted(set(self.ch+[15])-{-1}) if self.active else []
        def at(u):
            for k in range(u,max(self.tape,default=0)+1):
                if k in self.tape:return [k,*self.tape[k]]
        good={j for j in js if j in self.ent and (j!=15 or j in self.liquid)}
        if any(at(j+60) is None or (self.dv.get(j,0)>0 and at(j+75) is None) for j in good):return
        self.scan=None
        xx=[];dd=[]
        for j,e in self.ent.items():
            if j+60 not in self.tape:continue
            p=self.tape[j+60][0]
            if j in self.x14:xx.append((self.x14[j],(p-e[0])/100-2*e[2]))
            if j in self.x14 and j in self.dx and j+75 in self.tape:
                dd.append((self.dx[j],(self.tape[j+75][0]-p)/100))
        if xx or dd:self.archive.append((self.q,tr[1],xx,dd))
        if not self.active:return
        assert (0 in self.ent)==isinstance(r[10],list)
        if 0 in self.ent:assert r[10]==self.ent[0][:2] and r[11]==at(60)
        def info(j):
            dv=self.dv.get(j)
            return [j,self.ent.get(j),self.ev14.get(j),None if dv is None else V.cents(dv),int(dv is not None and dv>0),at(j+60),at(j+75),int(j in self.x14),int(j in self.liquid),int(j in self.dx)]
        self.result.append([*r[:5],self.ch,self.v13,[info(j) for j in js]])
        for i in range(16):
            j=self.ch[i%8]
            if j not in self.ent:continue
            a,h,f=self.ent[j]
            u=j+(75 if i&8 and self.dv.get(j,0)>0 else 60)
            lag,bid,sp=at(u)
            z=round((bid-a)/100-2*f,8);stress=z-2*f-(h+sp)/200
            assert self.c14[i]>=a/100+f and lag<end-tr[2]
            self.c14[i]+=z;self.p14[i]=max(self.p14[i],self.c14[i])
            row=self.b14[i];row[:5]+=[1,z,stress,z>0,a/100+f]
            row[5]=max(row[5],1-self.c14[i]/self.p14[i]);row[6]=min(row[6],z);row[7]+=lag>u
    def stats(self):
        assert self.scan is None and np.allclose(self.c14,10000+self.b14[:,1])
        return [self.result,self.b14.tolist(),self.train14]+super().stats()[1:]
