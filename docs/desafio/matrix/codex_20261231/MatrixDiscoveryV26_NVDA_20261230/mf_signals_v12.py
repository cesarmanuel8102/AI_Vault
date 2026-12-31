import numpy as np
from math import sqrt,exp,pi,log,log1p
from collections import Counter
import mf_signals_v9 as V
import mf_signals_v7 as H
import mf_signals_econ as E

TIMES=(16,60,90)
STRIDE=21
MASK=tuple(range(16))+(0,15)
def features(b,t,typ,keys,K,q,mins,nf):
    r=b['NVDA']; y=b['SMH']
    s=r[t][0];s0=r[t-15][0]
    orient=1 if typ==1 else -1 if typ==2 else int(s>s0)-int(s<s0)
    prices=np.array([r[k][0] for k in range(t-15,t+1)])
    vols=np.array([r[k][1] for k in range(t-14,t+1)],float)
    delta=np.diff(prices);total=abs(delta).sum()
    v1=vols[-5:].sum();v0=vols[-10:-5].sum()
    a=[max(orient*(prices-s))/s*1e4,1-abs(s-s0)/total if total else 0.,log(v1/v0) if min(v1,v0)>0 else 0.]
    news=[nf[1],log1p(max(0,exp(nf[0])-exp(nf[1]))),float(nf[2]>0),float(nf[3]>0)] if nf[4] else None
    c=[orient*1e4*(s/s0-y[t][0]/y[t-15][0]),orient*np.sign(delta).mean(),
       orient*(np.sign(delta)@vols)/vols.sum() if vols.sum() else 0.,
       orient*1e4*(s/r[t-5][0]-r[t-5][0]/r[t-10][0])]
    ask,f,h=H.money(keys,q,True)
    iv=ext=vega=0.;carry=np.zeros(3)
    tau=sqrt(mins/(252*390))
    for k in keys:
        side=1 if k in ('c','C') else -1
        px=E.mid(q[k]);strike=K[k]
        sig=E.varfit(s,strike,side,px)
        assert sig is not None
        iv+=sig/tau/len(keys)
        ext+=100*(px-max(0.,side*(s-strike)))
        d=log(s/strike)/sig+sig/2
        vega+=s*tau*exp(-.5*d*d)/sqrt(2*pi)
        for j,u in enumerate(TIMES):
            if mins>u:carry[j]+=100*(px-float(E.mark(np.array([s]),strike,side,sig*sqrt((mins-u)/mins))[0]))
    return ([int(typ==2),int(typ==4),ask,iv,mins],a,news,c,[ext,vega,2*h+2*f],carry.tolist())
def design(x,mask,j):
    z=x[0][:]
    for i in range(4):
        if mask&(1<<i):z+=x[i+1]
    if mask&8:z.append(x[5][j])
    return z
def fit(history,qtr):
    hist=[r for r in history if qtr-8<=r[0]<qtr]
    fit={}
    for i,mask in enumerate(MASK):
        eligible=[r for r in hist if not mask&2 or r[2][2] is not None]
        if len(eligible)<100:continue
        fit[i]=[V.fit([design(r[2],mask,j) for r in eligible],
                      [r[4][j]-(r[3] if i<16 else 0.) for r in eligible]) for j in range(3)]
    if len(hist)>=100:
        fit[18]=[V.fit([design(r[2],13,j) for r in hist],[r[4][j] for r in hist]) for j in range(3)]
    return fit
def predict(model,x,ev):
    if not model:return None
    pred=[]
    for i,k in enumerate(MASK):
        use=i
        if k&2 and (x[2] is None or i not in model):
            use=i-2 if i<16 else 18
            k-=2
        vals=[V.estimate(model[use][j],design(x,k,j))+(ev if i<16 else 0.) for j in range(3)]
        assert np.isfinite(vals).all()
        pred.append(vals)
    return pred
def choose(vals,can90):
    if vals is None:return 60
    i=max([1,0,2] if can90 else [1,0],key=lambda j:vals[j])
    return TIMES[i] if vals[i]>0 else 0

class Trial:
    def __init__(self):
        self.hist=[];self.train=[];self.out=[];self.count=Counter()
        self.book=np.zeros((42,8))
        self.cash=np.full(42,10000.);self.peak=self.cash.copy()
        self.cur=None;self.pending=None
    def refresh(self,q):
        assert self.cur is None
        self.q=q
        self.hist=[r for r in self.hist if q-8<=r[0]<q]
        self.model=fit(self.hist,q)
        self.train.append([q,len(self.hist),sum(r[2][2] is not None for r in self.hist),max([r[1] for r in self.hist],default=0)])
    def pre(self,pick,b,K,q,mins,nf,end):
        self.pending=None
        if not pick:return
        assert self.cur is None
        tr,r,keys,legs,flags,y=pick
        t=tr[2];x=features(b,t,tr[3],keys,K,q,mins,nf)
        score=actions=None
        can90=t+90<end
        if flags&(1<<17):
            score=predict(self.model,x,y[0])
            actions=([choose(v,can90) for v in score] if score else [60]*18)+[16,60,90 if can90 else 60]
        self.pending=(pick,x,can90,score,actions,end)
        self.count['priced']+=1
    def begin(self,live):
        if not live:
            self.count['no_entry']+=1
            return
        pick,e=live
        assert self.pending and self.pending[0] is pick
        self.cur=self.pending;self.pending=None
        self.e=e;self.fills={}
        self.selected=self.cur[4] is not None
        if self.selected:
            assert all(self.cash>=e[0]+e[1])
    def watch(self,m,quotes):
        if self.cur is None:return
        (tr,r,keys,legs,flags,y),x,can90,score,actions,end=self.cur
        i=m-tr[2]
        if m>=end:raise ValueError('trial close missing')
        times=TIMES if can90 else TIMES[:2]
        due=[u for u in times if i>=u and u not in self.fills and (self.selected or i==u)]
        if i<16:return
        if due:
            z=H.money(keys,quotes(legs),False)
            if z:
                for u in due:self.fills[u]=[i,V.cents(z[0]),round(200*z[2])]
        if i<times[-1]:return
        if self.selected and len(self.fills)!=len(times):return
        a,f,h=self.e
        if can90 and len(self.fills)==3 and all(self.fills[u][0]==u for u in TIMES):
            net=[round(self.fills[u][1]/100-a-2*f,8) for u in TIMES]
            self.hist.append((self.q,tr[1],x,float(y[0]),net))
            self.count['labels']+=1
        else:self.count['incomplete']+=1
        self.cur=None
        if not self.selected:return
        assert r[11]==self.fills[60]
        self.out.append([*r[:5],r[10],r[13],V.cents(y[0]),int(x[2] is not None),actions,
                         [[V.cents(v) for v in p] for p in score] if score else None,
                         [self.fills.get(u) for u in TIMES]])
        for j in range(STRIDE if r[13]&4 else 2*STRIDE):
            u=actions[j%STRIDE]
            if u==0:continue
            lag,bid,sp=self.fills[u]
            z=round(bid/100-a-2*f,8);stress=z-2*f-h-sp/200
            self.cash[j]+=z;self.peak[j]=max(self.peak[j],self.cash[j])
            row=self.book[j];row[:5]+=[1,z,stress,z>0,a+f]
            row[5]=max(row[5],1-self.cash[j]/self.peak[j]);row[6]=min(row[6],z);row[7]+=lag>u
    def stats(self):
        assert self.cur is None and np.allclose(self.cash,10000+self.book[:,1])
        assert self.count['priced']==self.count['labels']+self.count['incomplete']+self.count['no_entry']
        return [self.out,self.book.tolist(),self.train,dict(self.count)]
