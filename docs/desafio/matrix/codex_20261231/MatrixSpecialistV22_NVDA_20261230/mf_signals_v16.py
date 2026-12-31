import numpy as np
from math import log, sqrt, erf, pi, exp
import mf_signals_v12 as P
import mf_signals_econ as E
import mf_signals_v7 as H
import mf_signals_v9 as V

STEPS=(0,29,44,59)
CLOSE=(30,45,60,75)
N=30
# 0..15 factorial, 16 reference, 17 delayed, 18:28 AB leave one out, 28 context, 29 AB+context
COLS=[list(range(6))+(list(range(6,12)) if i&1 else [])+(list(range(12,16)) if i&2 else []) for i in range(4)]
COLS+=[[i for i in range(16) if i!=j] for j in range(6,16)]+[list(range(6))+list(range(16,20)),list(range(20))]

def greek(s,k,c,sig,mins):
    d=log(s/k)/sig+.5*sig
    pdf=exp(-.5*d*d)/sqrt(2*pi)
    return np.array([.5*c*(1+erf(c*d/sqrt(2)))*s,.5*pdf*s*.0001/sig,
                     s*pdf*sqrt(mins/(252*390))*.01,-s*pdf*sig*7.5/mins])

def snap(b,m,ty,keys,K,q,mins,mids):
    r=b['NVDA']
    quote=H.money(keys,q,False)
    if m not in r or not quote or mins<=0:return
    s=r[m][0];premium=(quote[0]+quote[2])/100
    core=[int(ty==2),int(ty==4),int(m<710),int(710<=m<830),log(mins),premium/s]
    a=[np.nan]*6;seq=[np.nan]*4;extra=[np.nan]*4
    if all(j in r for j in range(m-15,m+1)):
        prices=[r[j][0] for j in range(m-15,m+1)]
        vol=[r[j][1] for j in range(m-14,m+1)]
        h=log(s/prices[0]);g=np.zeros(4);sigmas=[]
        for k in keys:
            c=1 if k in ('c','C') else -1
            sig=E.varfit(s,K[k],c,E.mid(q[k]))
            if sig is None:break
            sigmas.append(sig);g+=greek(s,K[k],c,sig,mins)
        if len(sigmas)==len(keys):
            g[0]=abs(g[0])
            a=list(g/premium)+[2*quote[2]/(100*premium),abs(h)/(sum(sigmas)/len(keys)*sqrt(15/mins))]
        if all(j in mids for j in range(m-15,m+1)):
            x=[log(p/prices[0]) for p in prices[::5]]
            u=np.diff(np.abs(x) if ty==4 else x)*(1 if ty!=2 else -1)
            v=np.diff(np.log([mids[j] for j in range(m-15,m+1,5)]))
            seq=[(u[2]-u[0])/2,sum(u>0),(v[2]-v[0])/2,sum(v>0)]
        if sum(vol) and all(m in b[k] and m-15 in b[k] for k in ('SMH','QQQ')):
            rel=[h-log(b[k][m][0]/b[k][m-15][0]) for k in ('SMH','QQQ')]
            extra=rel+[sum(vol[-5:])/sum(vol),log(s*sum(vol)/np.dot(vol,prices[1:]))]
    return np.array(core+a+seq+extra,float)

def sigmoid(v):return 1/(1+np.exp(-np.clip(v,-30,30)))
def logistic(z,y,w):
    # All rows of w are monthly reweightings, plus an unweighted central fit.
    n,d=z.shape
    reg=.1*np.eye(d);reg[0,0]=1e-8
    mat=(z[:,:,None]*z[:,None,:]).reshape(n,d*d)
    beta=np.zeros((len(w),d))
    for k in range(10):
        p=sigmoid(beta@z.T)
        grad=(w*(p-y))@z+beta@reg
        hes=((w*p*(1-p))@mat).reshape(-1,d,d)+reg
        step=np.linalg.solve(hes,grad[:,:,None])[:,:,0]
        beta-=step
        if np.max(abs(step))<1e-7:break
    return beta

def learn(history,q,decision):
    pool=[r for r in history if q-8<=r[0]<q]
    if not pool:return {},[0,0,0,0]
    x=np.array([r[3] for r in pool]);y=np.array([r[4] for r in pool],float)
    t=np.array([r[2] for r in pool]);month=np.array([r[1]//100 for r in pool])
    rng=np.random.default_rng(1600+q*7+decision)
    models={}
    for i,col in enumerate(COLS):
        f=np.isfinite(x[:,col]).all(axis=1);n=sum(f)
        if n<100 or min(y[f].sum(),n-y[f].sum())<20:continue
        sub=x[f][:,col];mu=sub.mean(0);sd=sub.std(0);sd[sd<1e-9]=1.
        z=(sub-mu)/sd
        tm,inv=np.unique(month[f],return_inverse=True)
        w=np.ones((1,n))
        if i<4 and len(tm)>=12:
            cnt=rng.multinomial(len(tm),np.ones(len(tm))/len(tm),100)
            w=np.vstack((w,cnt[:,inv]))
        w=w/w.sum(axis=1,keepdims=True)
        beta=logistic(np.column_stack((np.ones(n),z)),y[f],w)
        assert np.isfinite(beta).all()
        models[i]=(mu,sd,beta,z,y[f],t[f],w)
    return models,[len(pool),int(y.sum()),max(r[1] for r in pool),len(models)]

def votes(models,x,ty,entry=False):
    change=np.zeros(N,dtype=int);change[17]=int(entry)
    prob=np.full(N,np.nan);prob[16:18]=[0.,float(entry)]
    near=None
    if x is not None:
        for i,(mu,sd,beta,z,y,kind,w) in models.items():
            a=x[COLS[i]]
            if not np.isfinite(a).all():continue
            v=(a-mu)/sd
            p=sigmoid(beta[:,0]+beta[:,1:]@v)
            if i>=4:
                idx=14+i
                prob[idx]=p[0];change[idx]=int(p[0]>.5)
                continue
            adj=p
            good=np.where(kind==ty)[0]
            if len(good)>=100:
                d=np.sum((z[good]-v)**2,axis=1)
                ix=good[np.argsort(d,kind='stable')[:30]]
                wt=w[:,ix];den=wt.sum(axis=1)
                adj=.5*(p+np.divide(wt@y[ix],den,out=p.copy(),where=den>0))
                if i==3 and len(np.unique(y[good]))==2:
                    near=[float(sqrt(min(d[y[good]==flag]))) for flag in (0,1)]
            for j,r in ((i,p),(i+4,adj)):
                prob[j]=prob[j+8]=r[0]
                change[j]=int(r[0]>.5)
                if len(r)>1:change[j+8]=int(np.percentile(r[1:],5)>.5)
    return change,prob,near

def pack(c):return sum(1<<i for i,v in enumerate(c) if v)
def price(z):return [V.cents(z[0]),round(200*z[2])]

class Trial(P.Trial):
    def __init__(self):
        super().__init__()
        self.scan=None;self.early={}
        self.history16=[[] for _ in STEPS];self.train16=[]
        self.b16=np.zeros((2,N,10));self.cap16=np.full((2,N),10000.);self.top16=self.cap16.copy()
        self.tally=np.zeros((2,4,N,7))
        self.coverage=np.zeros((2,4,7))
        self.records16=[];self.periods={};self.num=[0,0]

    def refresh(self,q):
        assert self.scan is None
        super().refresh(q)
        self.models=[];notes=[]
        for i,h in enumerate(self.history16):
            h[:]=[r for r in h if q-8<=r[0]<q]
            model,note=learn(h,q,i)
            self.models.append(model);notes.append(note)
        self.train16.append([q,notes])

    def pre(self,pick,b,K,q,mins,nf,end):
        super().pre(pick,b,K,q,mins,nf,end)
        assert self.scan is None
        if not pick:return
        tr,r,keys,legs,flags,y=pick
        actions=self.pending[4]
        self.group=0 if actions is not None and not r[13]&4 and actions[15] else 1
        self.scan=(tr,r,keys,legs,K,mins,end)
        self.mids={};self.ent16={};self.bid16={};self.snap16={}
        for m in range(tr[2]-15,tr[2]):
            prev=self.early.get((tr[1],m),{})
            qp={k:prev.get(s) for k,s in legs.items()}
            h=H.money(keys,qp,False)
            if h:self.mids[m]=h[0]+h[2]
        self.observe(0,b,q)

    def observe(self,j,b,q):
        tr,r,keys,legs,K,mins,end=self.scan
        m=tr[2]+j;h=H.money(keys,q,False)
        if h:
            self.mids[m]=h[0]+h[2]
            self.bid16[j]=price(h)
        if j in (1,6):
            e=H.money(keys,q,True)
            if e and e[0]+e[1]<=1000:self.ent16[j]=price(e)
        if j in STEPS:
            i=STEPS.index(j)
            x=snap(b,m,tr[3],keys,K,q,mins-j,self.mids)
            self.snap16[j]=(x,*votes(self.models[i],x,tr[3],i==0))

    def watch(self,m,quotes,b):
        super().watch(m,quotes)
        if self.scan is None:return
        tr,r,keys,legs,K,mins,end=self.scan
        i=m-tr[2]
        if i<=0:return
        if m>=end:raise ValueError('V16 missing exit at market close')
        self.observe(i,b,quotes(legs))
        if i<75:return
        if self.ent16 and max(self.bid16,default=0)<75:return
        self.done16(i)

    def done16(self,now):
        tr,r,keys,legs,K,mins,end=self.scan
        group=self.group;self.num[group]+=1
        date=tr[1];t=tr[2]
        self.scan=None
        if not group:
            assert (1 in self.ent16)==isinstance(r[10],list)
            if 1 in self.ent16:assert r[10]==self.ent16[1]
        def first(u):
            for k in range(u,now+1):
                if k in self.bid16:return [k,*self.bid16[k]]
        px={j:first(j) for j in CLOSE}
        decisions=[];ylog=[];nearlog=[]
        for i,j in enumerate(STEPS):
            x,c,p,near=self.snap16.get(j,(None,*votes({},None,0,i==0)))
            decisions.append(c);nearlog.append(near)
            if i==0:
                y=int(self.ent16[6][0]<self.ent16[1][0]) if len(self.ent16)==2 else None
            else:
                u=(0,30,45,75)[i]
                y=int(self.bid16[u][0]>self.bid16[60][0]) if self.ent16 and u in self.bid16 and 60 in self.bid16 else None
            ylog.append(y)
            cv=self.coverage[group,i]
            cv[0]+=1;cv[1]+=y is not None
            if y is None or x is None:continue
            self.history16[i].append((self.q,date,tr[3],x,y))
            cv[2]+=np.isfinite(p[0]);cv[3]+=np.isfinite(p[1]);cv[4]+=np.isfinite(p[2]);cv[5]+=np.isfinite(p[3]);cv[6]+=near is not None
            if not np.isfinite(p).all():continue
            g=self.tally[group,i]
            g[:,0]+=1;g[:,1]+=y;g[:,2]+=c;g[:,3]+=y*c
            g[:,4]+=(c==y);g[:,5]+=(p-y)**2;g[:,6]+=p
        if not group:
            self.records16.append([date,t,tr[3],r[3],r[4],[self.ent16.get(x) for x in (1,6)],
                                [px[k] for k in CLOSE],[pack(c) for c in decisions],ylog,nearlog])
        choice,b1,b2,b3=decisions
        assert choice[17] and not (b1[17] or b2[17] or b3[17])
        months=self.periods.setdefault(date//100,np.zeros((2,4,2)))
        for k in range(N):
            enter=6 if choice[k] else 1
            row=self.b16[group,k]
            if enter not in self.ent16:
                row[8]+=1
                continue
            u=30 if b1[k] else 45 if b2[k] else 75 if b3[k] else 60
            lag,bid,sp=px[u]
            a,h=self.ent16[enter];f=len(keys)
            assert lag>=u and t+lag<end
            if not group:assert self.cap16[group,k]>=a/100+f
            net=(bid-a)/100-2*f;stress=net-2*f-(sp+h)/200
            self.cap16[group,k]+=net;self.top16[group,k]=max(self.cap16[group,k],self.top16[group,k])
            row[:5]+=[1,net,stress,int(net>0),a/100+f]
            row[5]=max(row[5],1-self.cap16[group,k]/self.top16[group,k]);row[6]=min(row[6],net);row[7]+=lag>u;row[9]+=enter==6
            if k in (0,15,16,17):months[group,(0,15,16,17).index(k)]+=[net,stress]

    def stats(self):
        old=super().stats()
        assert self.scan is None and self.num[0]==len(self.records16)
        assert sum(self.num)==self.count['priced']
        assert np.allclose(self.cap16,10000+self.b16[:,:,1])
        assert np.allclose(self.b16[:,:,0]+self.b16[:,:,8],np.array(self.num)[:,None])
        return [self.records16,self.b16.tolist(),self.tally.tolist(),self.coverage.tolist(),self.train16,[[k,v.tolist()] for k,v in sorted(self.periods.items())],self.num]+old[1:]

