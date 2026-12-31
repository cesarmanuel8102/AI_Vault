import numpy as np
import mf_signals_v14 as P
import mf_signals_v7 as H
import mf_signals_v9 as V

def oriented(ty,p,p0):
    return p-p0 if ty==1 else p0-p if ty==2 else abs(p-p0)

def check(i,ty,spot,e,bids,state):
    # first B and C trigger targets, D target (zero while still possible)
    if i not in (59,64,69) and not (25<=i<=55 and i%5==0):return
    a,_,n=e
    def available(k):return k in bids and k in spot
    def g(k):return bids[k][0]-a-200*n
    def u(k):return oriented(ty,spot[k],spot[0])
    if i<=55:
        if not (available(i) and available(i-5)):return
        if g(i)>=g(i-5) or u(i)>=u(i-5):return
        if not state[0] and g(i)<0 and (ty==4 or u(i)<0):
            state[0]=i+1
        if not state[1] and i>=30 and g(i)>0 and available(i-10) and g(i-5)<g(i-10) and u(i-5)<u(i-10):
            state[1]=i+1
        return
    if state[2]:return
    if not (available(i) and available(i-5) and 59 in spot and g(i)>0 and g(i)>g(i-5)):
        state[2]=i+1
        return
    side=1 if ty==1 else -1 if ty==2 else int(spot[59]>spot[0])-int(spot[59]<spot[0])
    if (spot[i]-spot[i-5])*side<=0:state[2]=i+1
    elif i==69:state[2]=75

def rule(mask,state):
    u=state[2] if mask&8 else 60
    if mask&2 and state[0]:u=min(u,state[0])
    if mask&4 and state[1]:u=min(u,state[1])
    return u

def high(tape,a,b):
    if not all(k in tape for k in range(a,b+1)):return
    k=max(range(a,b+1),key=lambda i:tape[i][0])
    return [k,tape[k][0]]

class Trial(P.Trial):
    def __init__(self):
        super().__init__()
        self.f15=[];self.b15=np.zeros((16,8));self.c15=np.full(16,10000.);self.p15=self.c15.copy()
        self.old15={};self.stamp15=None
    def pre(self,pick,b,K,q,mins,nf,end):
        super().pre(pick,b,K,q,mins,nf,end)
        if not self.scan or not self.active:return
        tr,r,keys,legs,_,_,_=self.scan
        prior=H.money(keys,{k:self.old15.get(s) for k,s in legs.items()},True) if self.stamp15==(tr[1],tr[2]-5) else None
        self.ask15=V.cents(H.money(keys,q,True)[0])
        self.prior=None if not prior else V.cents(prior[0])
        self.wait15=5 if self.prior is not None and self.ask15>self.prior else 0
        self.spot={0:round(1e6*b['NVDA'][tr[2]][0])}
        self.trigger={j:[0,0,0] for j in (0,5)}
    def watch(self,m,quotes,b):
        if not self.scan or not self.active:
            super().watch(m,quotes,b)
            return
        tr,r,keys,legs,_,_,end=self.scan
        i=m-tr[2]
        super().watch(m,quotes,b)
        if m in b['NVDA']:self.spot[i]=round(1e6*b['NVDA'][m][0])
        for j in (0,5):
            if j in self.ent:
                state=self.trigger[j]
                if not state[2] and i>59:
                    for u in (59,64,69):
                        if i>u and u not in self.spot:
                            state[2]=u+1
                            break
                check(i,tr[3],self.spot,self.ent[j],self.tape,state)
        if self.scan is not None:return
        assert i>=90
        def sale(u):
            for k in range(u,i+1):
                if k in self.tape:return [k,*self.tape[k]]
            raise ValueError('No sale quote')
        shots=[];due=set()
        for j in (0,5):
            e=self.ent.get(j);state=self.trigger[j]
            if e:
                assert state[2] in (60,65,70,75)
                due.update((30,60,75))
                due.update(k for k in state if k>0)
            shots.append([e,state])
        px={u:sale(u) for u in sorted(due)}
        peaks=[high(self.tape,7,60),high(self.tape,60,75),high(self.tape,2,60)]
        self.f15.append([tr[1],tr[2],self.prior,self.ask15,shots,[[u,*v] for u,v in px.items()],peaks])
        for k in range(16):
            j=self.wait15 if k&1 else 0
            e=self.ent.get(j)
            if not e:continue
            a,h,f=e;u=rule(k,self.trigger[j])
            lag,bid,sp=px[u]
            assert self.c15[k]>=a/100+f and tr[2]+lag<end and lag>j+1
            z=(bid-a)/100-2*f;stress=z-2*f-(sp+h)/200
            self.c15[k]+=z;self.p15[k]=max(self.p15[k],self.c15[k])
            row=self.b15[k];row[:5]+=[1,z,stress,z>0,a/100+f]
            row[5]=max(row[5],1-self.c15[k]/self.p15[k]);row[6]=min(row[6],z);row[7]+=lag>u
    def stats(self):
        old=super().stats()
        assert len(self.f15)==len(self.result) and np.allclose(self.c15,10000+self.b15[:,1])
        assert np.allclose(self.b15[0],self.b14[0])
        return [self.f15,self.b15.tolist()]+old
