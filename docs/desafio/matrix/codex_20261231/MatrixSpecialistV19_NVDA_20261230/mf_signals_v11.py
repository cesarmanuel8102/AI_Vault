from statistics import median
from math import log,sqrt
import numpy as np
import mf_signals_v7 as H
import mf_signals_v9 as V
import mf_signals_v5 as W

def early(pnl,kind,move,mag,vol):
    a=None if None in pnl else 0>pnl[0]>pnl[1]>pnl[2]
    b=None if move is None else (move<=0 if kind==1 else move>=0 if kind==2 else abs(move)<mag/2)
    c=None if None in vol else vol[1]<vol[0] and vol[3]<vol[2]
    return [None if x is None else int(x) for x in (a,b,c)]
def extend(p,allowed):
    if not allowed or len(p)!=30 or None in p:return None
    return int(p[-1]>median(p[15:])>median(p[:15])>0)
def horizon(j,signals,allowed):
    if j==16:return 16
    if j==17:return 90 if allowed else 60
    if any(j&(1<<i) and signals[i] for i in range(3)):return 16
    return 90 if j&8 and signals[3] else 60
def realized(b,t):
    if not all(i in b for i in range(t-15,t+1)):return
    return sqrt(sum(log(b[i][0]/b[i-1][0])**2 for i in range(t-14,t+1)))
def measures(b,t,legs,K,m,mid,quotes):
    if t+15 not in b:return None,[realized(b,t),None,mid,None]
    s=b[t+15][0]
    return (s/b[t][0]-1)*10000,[realized(b,t),realized(b,t+15),mid,W.iv(s,K,quotes(legs),m-15)]

class Trial:
    def __init__(self):
        self.book=np.zeros((36,8))
        self.cash=np.full(36,10000.);self.peak=self.cash.copy()
        self.rows=[];self.active=False
    def begin(self,live,snap,mag,end):
        if not live:return
        pick,(a,f,h)=live
        tr,r,keys,contracts,flags,y=pick
        if r is None or not flags&(1<<17):return
        assert not self.active
        self.active=True
        self.r=r;self.t=tr[2];self.a=a;self.f=f;self.h=h
        self.end=end;self.allowed=self.t+90<end
        self.snap=snap;self.mag=mag
        self.contracts=contracts;self.keys=keys
        self.v=[None]*3;self.late=[None]*30
        self.mv=None;self.vol=[None]*4;self.signals=[None]*4
        self.fills={};self.targets=[16,60]+([90] if self.allowed else [])
        self.eligible=18 if r[13]&4 else 36
        assert all(self.cash[:self.eligible]>=a+f)
    def watch(self,m,quotes,b):
        if not self.active:return
        i=m-self.t
        if m>=self.end:raise RuntimeError('Missing close '+str(self.r[:2]))
        due=[u for u in self.targets if i>=u and u not in self.fills]
        if not due and i not in (5,10,15) and not 30<=i<=59:return
        z=H.money(self.keys,quotes(self.contracts),False)
        pnl=None if z is None else V.cents(z[0])-V.cents(self.a)-200*self.f
        if i in (5,10,15):self.v[i//5-1]=pnl
        if i==15:
            ix,K,legs,mins,dl=self.snap
            self.mv,self.vol=measures(b,self.t,legs,K,mins,None if ix is None else ix[0],quotes)
            self.signals[:3]=early(self.v,self.r[2],self.mv,self.mag,self.vol)
        if 30<=i<=59:
            self.late[i-30]=pnl
            if i==59:self.signals[3]=extend(self.late,self.allowed)
        if z:
            for u in due:self.fills[u]=[i,V.cents(z[0]),round(200*z[2])]
        if len(self.fills)==len(self.targets):
            self.finish()
    def finish(self):
        r=self.r
        assert r[11]==self.fills[60]
        self.rows.append([*r[:5],r[10],r[13],self.mag,self.mv,self.vol,self.v,self.late,self.signals,
                          [self.fills.get(u) for u in (16,60,90)]])
        for j in range(self.eligible):
            u=horizon(j%18,self.signals,self.allowed)
            lag,bid,sp=self.fills[u]
            net=round(bid/100-self.a-2*self.f,8)
            stress=net-self.h-sp/200-2*self.f
            self.cash[j]+=net;self.peak[j]=max(self.cash[j],self.peak[j])
            w=self.book[j]
            w[:5]+=[1,net,stress,net>0,self.a+self.f]
            w[5]=max(w[5],1-self.cash[j]/self.peak[j])
            w[6]=min(w[6],net);w[7]+=lag>u
        self.active=False
    def stats(self):
        assert not self.active and np.allclose(self.cash,10000+self.book[:,1])
        return [self.rows,self.book.tolist()]
