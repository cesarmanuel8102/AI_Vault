from collections import defaultdict
import numpy as np
from math import log,exp,sqrt,erf,pi
import mf_signals_model as L
import mf_signals_econ as E
import mf_signals_v3 as V
import mf_signals_v5 as F
N=21
TYPES=(1,2,4,5,6,7,8)
LEGS=({}, {'c':1},{'p':1},{},{'C':1,'P':1},{'p':-1,'P':1},{'c':-1,'C':1},{'I':1,'c':-1},{'J':1,'p':-1})
def logistic(hist,q):
    r=[v for a,v in hist if q-8<=a<q]
    if len(r)<100:return
    x=np.array([a for a,b in r]);y=np.array([float(b>0) for a,b in r])
    av=x.mean(0);sd=x.std(0);sd[sd<1e-9]=1.
    z=np.column_stack((np.ones(len(x)),(x-av)/sd))
    k=z.shape[1];w=np.zeros(k);reg=np.diag([0.]+[.1*len(x)]*(k-1))
    for _ in range(30):
        p=1/(1+np.exp(-np.clip(z@w,-40,40)))
        h=z.T@((p*(1-p))[:,None]*z)+reg
        d=np.linalg.solve(h,z.T@(p-y)+reg@w)
        w-=d
        if np.max(abs(d))<1e-9:break
    ix=2-2*x[:,2]-x[:,3]
    rate=[y[ix==i].mean() if np.any(ix==i) else y.mean() for i in range(3)]
    return av,sd,w,rate
def prob(model,x,slot):
    if model is None or x is None:return None,None
    av,sd,w,r=model
    return 1/(1+exp(-float(np.clip(w[0]+w[1:]@((np.asarray(x)-av)/sd),-40,40)))),r[slot]
def raw(b,m,ret,nf):
    y=[b['NVDA'][i][0] for i in range(m-30,m+1)]
    v=np.std(np.diff(y)/np.array(y[:-1]))
    return (ret,(max(y)-min(y))/y[-1],abs(b['SMH'][m][0]/b['SMH'][m-15][0]-1),v,float(nf[2]>0))
def regime(c,x):
    return np.array([np.isfinite(x[0]) and abs(x[0])>c[0],x[1]<c[1],x[2]>c[2],x[3]>c[3],x[4]>0],float)
def aug(x,r,model):
    mu,sd,ids=model
    return tuple(x)+tuple(np.outer(r[ids],(np.array(x)-mu)/sd).ravel())
def specialist(rows,q):
    rr=[r for r in rows if r[1]==0 and q-8<=r[0]<q]
    thresholds=[]
    for t in range(3):
        a=np.array([r[7] for r in rr if r[2]==t])
        thresholds.append((np.nanstd(a[:,0]),np.percentile(a[:,1],25),np.percentile(a[:,2],95),np.percentile(a[:,3],75)))
    flags=[regime(thresholds[r[2]],r[7]) for r in rr]
    fs={}
    for k in range(8):
        use=[]
        for r,h in zip(rr,flags):
            x=E.augment(r[4],r[6],k)
            if x is not None:use.append((r,h,x))
        if len(use)<100:continue
        xx=np.asarray([u[2] for u in use]);sd=xx.std(0);sd[sd<1e-9]=1.
        par=(xx.mean(0),sd,np.where(np.sum([u[1] for u in use],axis=0)>=100)[0])
        fs[k]=par,L.fit([(*r[:4],aug(x,h,par),r[5]) for r,h,x in use])
    return thresholds,fs
def special(f,g,v,x,ex,t,z):
    h=regime(f[0][t],z)
    k=v[2];par,mdl=f[1][k]
    d=(L.curve(g,x)+L.curve(mdl,aug(E.augment(x,ex,k),h,par)))*.5
    return (d,v[1],k),h
def width(i,K):
    k,l=LEGS[i]
    return abs(K[k]-K[l])*100
def ticket(i,K,q,entry=True):
    if not all(E.good(q.get(k),1,entry) for k in LEGS[i]):return
    a=h=0.
    for k,j in LEGS[i].items():
        b,r=q[k][:2]
        a+=100*j*(r if (j>0)==entry else b)
        h+=50*(r-b)
    f=float(len(LEGS[i]))
    credit=i in (5,6)
    if entry and i>=5 and not 0<(-a if credit else a)<width(i,K):return
    risk=(width(i,K)+a if credit else a)+2*f
    if entry and (risk if i>=5 else a+f)>1000:return
    return a,f,h,risk
def estimate(i,K,q,s,m,v,ratio):
    ticket0=ticket(i,K,q)
    if ticket0 is None:return
    a,f,h,risk=ticket0
    step=np.arange(401)/10000
    mv=s*np.r_[step,-step];w=E.dist(v)
    value=np.zeros_like(mv)
    co=np.zeros(5);legs=[]
    for k,j in LEGS[i].items():
        c=1 if k in 'cCI' else -1
        sig=E.varfit(s,K[k],c,E.mid(q[k]))
        if sig is None:return
        value+=100*j*E.mark(s+mv,K[k],c,sig*ratio*sqrt((m-60)/m))
        d=log(s/K[k])/sig+sig*.5;pdf=exp(-.5*d*d)/sqrt(2*pi)
        coeff=100*j*s*pdf*sig
        co+=np.array([100*j*c*.5*(1+erf(c*d/sqrt(2))),50*j*pdf/(s*sig),-coeff*30/m,coeff,coeff/sig*sqrt(m/(252*390))])
        legs.append((k,c,sig,coeff))
    if i>=5:
        vlim=width(i,K)
        value=np.clip(value,-vlim,0.) if i<=6 else np.clip(value,0.,vlim)
    net=value-a-2*f-h
    greek=co[0]*mv+co[1]*mv*mv+co[2]+co[3]*(ratio-1)-2*(h+f)
    return (i,float(w@net),risk,float(w@(net<0)),float(w@(greek<0)),co,legs,s,m)
def attribution(r,K,q,spot):
    i,ev,risk,p,g,co,legs,s,m=r
    if spot is None:return
    vega=0.
    for k,c,sig,coeff in legs:
        if not E.good(q.get(k),1,False):return
        new=E.varfit(spot,K[k],c,E.mid(q[k]))
        if new is None:return
        vega+=coeff*(new/sig*sqrt(m/(m-60))-1)
    ds=spot-s
    return [co[0]*ds,co[1]*ds*ds,co[2],vega]
def veto(r,j,p):
    return (bool(j&1) and r[5][4]>0 and p is not None and p<=.5) or (bool(j&2) and r[4]>.5)
def select(s,K,q,m,ex,forecasts,dl,p):
    picks={};audit=np.zeros(6)
    for off,pred in enumerate(forecasts):
        v,_,mask=pred
        if mask&1 and L.decode(v)[1]<=ex[0][0]:continue
        i=1 if v[0]>.55 else 2 if v[0]<.45 else 4
        if ticket(i,K,q) is None:continue
        long=estimate(i,K,q,s,m,v,exp(dl))
        eligible=long is not None and long[1]>0
        alt=estimate(i+4,K,q,s,m,v,exp(dl)) if i!=4 else None
        if off==0:
            if eligible:
                if long[3]<=.5:picks[18]=long
                if i!=4:
                    audit[0]+=1
                    if ticket(i+4,K,q) is not None:
                        audit[1]+=1
                        if ticket(i+6,K,q) is not None:
                            picks[19]=(i+4,None);picks[20]=(i+6,None);audit[2]+=1
            if i!=4:
                audit[3]+=1
                if alt is not None:audit[4]+=1;audit[5]+=int(alt[1]>0)
            original=V.offer(pred,s,ex,K,q,m)
            if original and original[2] and (i!=4 or original[3]):
                ctrl=long if long is not None else (i,None,0.,None,None,None,None,s,m)
                picks[17]=ctrl
                if i!=4:picks[16]=ctrl
        for j in range(8*off,8*off+8):
            r=long if eligible else None
            if j&4 and alt is not None and alt[1]>0 and (r is None or alt[1]/alt[2]>r[1]/r[2]):r=alt
            if r is not None and not veto(r,j,p):picks[j]=r
    return picks,audit
def pairs():
    return [(j,j+(1<<k)) for k in range(4) for j in range(16) if not j&(1<<k)]+[(18,2),(20,19),(0,15),(16,0),(17,0)]
class Book:
    def __init__(self):
        self.low=10000.;self.live={};self.bal=np.full(N,10000.);self.high=self.bal.copy()
        self.r=np.zeros((N,26));self.by=np.zeros((N,9,3))
        self.mo=defaultdict(lambda:np.zeros((N,3)))
        self.days=defaultdict(lambda:np.zeros((N,2)))
        self.selected=np.zeros((N,6));self.cohort=[];self.trades=[{} for j in range(N)]
        self.start={};self.mae=defaultdict(lambda:np.zeros(3))
    def enter(self,picks,q,K,dt,t,legs,probability):
        for j in sorted(picks):
            r=picks[j]
            i=r[0];z=self.r[j];z[0]+=1
            if j in self.live:z[1]+=1;continue
            a=ticket(i,K,q)
            if a is None:z[2]+=1;continue
            if j>=19:
                other=ticket(picks[39-j][0],K,q)
                if 0 not in self.live or self.live[0][4]!=t or other is None:z[2]+=1;continue
                if other[3]>self.bal[39-j]:z[3]+=1;continue
            if a[3]>self.bal[j]:z[3]+=1;continue
            self.live[j]=(i,r,K,dt,t,legs,a,probability)
            self.start.setdefault((dt,t),[]).append(j)
    def score(self,dt,t,ps,y):
        for j in self.start.pop((dt,t),[]):
            v=ps[int(8<=j<16)][0]
            self.selected[j]+=[1,*L.metrics(L.decode(v),y)[:5]]
    def close(self,j,m,q,spot):
        i,r,K,dt,t,legs,(a,f,h,risk),pr=self.live[j]
        x=ticket(i,K,q,False)
        if x is None:return
        if j>=19 and ticket(i+2 if i<=6 else i-2,K,q,False) is None:return
        b,g,l,_=x
        net=round(b-a-f-g,8);stress=net-f-g-h-l
        self.bal[j]+=net;self.low=min(self.low,self.bal[j]);self.high[j]=max(self.high[j],self.bal[j])
        z=self.r[j];z[4:14]+=[1,net,stress,net>0,risk,f+g,h+l,m>t+60,m-t-60,net<0]
        z[14]=max(z[14],1-self.bal[j]/self.high[j])
        if net<z[15]:z[15:19]=[net,dt,t,i]
        pred=r[1]
        if pred is not None:z[19:24]+=[1,pred,net,abs(net-pred),int((pred>0)==(net>0))]
        z[24]=min(z[24],stress)
        if i>=5 and not -1.e-7<=(b if i>=7 else -b)<=width(i,K)+1.e-7:z[25]+=1
        self.mo[dt//100][j]+=[1,net,stress]
        self.by[j,i]+=[1,net,stress];self.days[dt][j]+=[net,stress]
        self.trades[j][dt,t]=(i,net,stress)
        if j==0 and m==t+60:
            self.mae[dt//100]+=[1,(r[3]-int(net<0))**2,(r[4]-int(net<0))**2]
            att=attribution(r,K,q,spot) if m==t+60 else None
            self.cohort.append([dt,t,i,net,stress,pr if pr is not None else -1,pred,r[3],r[4],int(att is not None),*(att or [0]*4),f+g+h+l,int(veto(r,1,pr)),int(veto(r,2,pr))])
        del self.live[j]
    def stats(self):
        assert not self.live
        for j,z in enumerate(self.r):
            assert z[0]==sum(z[1:5]) and abs(self.bal[j]-10000-z[5])<1.e-5
        return np.array(list(self.days.values()))
    def switch(self,u,v):
        a,b=self.trades[u],self.trades[v]
        z=np.zeros(12)
        for k in a.keys()|b.keys():
            if k not in a:z[:2]+=[1,b[k][1]]
            elif k not in b:z[2:4]+=[1,a[k][1]]
            elif a[k][0]!=b[k][0]:z[4:6]+=[1,b[k][1]-a[k][1]]
            else:z[6:8]+=[1,b[k][1]-a[k][1]]
        z[8:]=[sum(a[k][1]>0 for k in a.keys()-b.keys()),sum(a[k][1]<0 for k in a.keys()-b.keys()),sum(max(a[k][1],0.) for k in a.keys()-b.keys()),sum(min(a[k][1],0.) for k in a.keys()-b.keys())]
        return z
