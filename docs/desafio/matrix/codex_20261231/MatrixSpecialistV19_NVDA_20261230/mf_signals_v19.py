from math import log,sqrt
import numpy as np
import mf_signals_v16 as Q
E,H,price=Q.E,Q.H,Q.price
ORDER=(1,4,5,0,2,8,3,6,7,9,10,11,12,13,14,15)
GOALS=(60,75,90,120)
ASSETS=('NVDA','AMD','AVGO')
# 16 external-only H1. 17 fixed. 18..20 mechanical extension.
def cols(i):
    h=1 if i==16 else i
    return list(range(7))+([7,8,9] if h&1 else [])+([10,11,12,13] if h&2 else [])+([14,15] if h&8 else [])
def solve(rows):
    z=np.vstack([p[0] for p in rows]);y=np.concatenate([p[1] for p in rows])
    w=np.concatenate([np.full(len(p[1]),1./(len(rows)*len(p[1]))) for p in rows])
    z=np.column_stack((np.ones(len(z)),z))
    beta=np.linalg.solve(z.T@(w[:,None]*z)+.1*np.diag([0.]+[1.]*(z.shape[1]-1)),z.T@(w*y))
    assert np.isfinite(beta).all()
    return beta

def fit(hist,q):
    pools=[[r for r in hist if r[2]==k and q-8<=r[0]<q] for k in range(3)]
    data=[(np.array([r[3] for r in p]),np.array([r[4] for r in p])) for p in pools]
    notes=[[len(p),max((r[1] for r in p),default=0)] for p in pools]
    nfit=[];models={}
    for i in ORDER:
        if i&4:continue
        stats=[];rows=[]
        for k,(x,y) in enumerate(data):
            if len(y):
                f=np.isfinite(x[:,cols(i)]).all(axis=1)
                x=x[f][:,cols(i)];y=y[f]
            stats.append(len(y))
            if len(y)<100:
                if k==0:break
                continue
            mu=x.mean(0);sd=x.std(0);sd[sd<1e-9]=1.
            if k==0:norm=(mu,sd)
            rows.append(((x-mu)/sd,y))
        nfit.append([i]+stats)
        if not rows:continue
        models[i]=(*norm,solve(rows[:1]))
        models[i+4]=(*norm,solve(rows)) if len(rows)>1 else models[i]
        if i==1 and len(rows)>1:models[16]=(*norm,solve(rows[1:]))
    return models,[notes,nfit]

def forecast(models,x):
    out=np.full(17,np.nan)
    if x is None:return out
    for i in ORDER+(16,):
        if i not in models:continue
        mu,sd,beta=models[i]
        a=x[cols(i)]
        if np.isfinite(a).all():out[i]=beta[0]+((a-mu)/sd)@beta[1:]
    return out

def choose(v,allowed):
    # v is horizon x model, in ascending time order.
    result=[0]*21
    for i in ORDER+(16,):
        best=0.
        for h in allowed:
            if v[h-1,i]>best:
                result[i]=h;best=v[h-1,i]
    for h in allowed:result[17+h]=h
    return result

def movements(p,r):
    j=p.t+59;mins=p.mins-59
    missing=[np.nan]*4
    if not (44 in p.legs_q and 59 in p.legs_q and j-15 in r and j in r and mins>0):return missing
    s0,s=r[j-15][0],r[j][0];dx=s-s0
    terms=np.zeros(4)
    for k in p.keys:
        side=1 if k in ('c','C') else -1
        v0=E.varfit(s0,p.K[k],side,E.mid(p.legs_q[44][k]))
        v=E.varfit(s,p.K[k],side,E.mid(p.legs_q[59][k]))
        if v0 is None or v is None:return missing
        delta,gamma,vega,theta=Q.greek(s,p.K[k],side,v,mins)
        ivdiff=(v/sqrt(mins)-v0/sqrt(mins+15))*sqrt(252*390)
        terms+=np.array([delta*dx/s,gamma*(100*dx/s)**2,vega*100*ivdiff,theta/15])
    return list(terms*10000/p.mid)

class Track:
    def __init__(self,tr,g,keys,legs,K,mins,end,asset):
        self.t=tr[2];self.date=tr[1];self.ty=tr[3];self.group=g;self.keys=keys;self.legs=legs;self.K=K
        self.mins=mins;self.end=end;self.asset=asset
        self.allowed=[i for i in (1,2,3) if self.t+GOALS[i]<end]
        self.bids={};self.asks={};self.legs_q={};self.mid=None
        self.x={};self.val={};self.actions=[[0]*21 for _ in range(2)];self.win=[False,False]
        self.last=max([GOALS[i] for i in self.allowed]+[60])
    def observe(self,j,q,b,models):
        z=H.money(self.keys,q,False)
        if z:
            self.bids[j]=price(z)
            if j==0:self.mid=(z[0]+z[2])*100.
            if j in (44,59):self.legs_q[j]={k:q[k] for k in self.keys}
        if j in (1,6):
            a=H.money(self.keys,q,True)
            if a and a[0]+a[1]<=1000:self.asks[j]=price(a)
        if j==59:self.decide(b[self.asset],models)
    def decide(self,r,models):
        if 59 not in self.bids or not self.mid:return
        t=self.t;m=t+59;ty=self.ty
        px=self.bids[59][0]
        for i,k in enumerate((1,6)):
            self.win[i]=k in self.asks and px>self.asks[k][0]+200*len(self.keys)
        if not any(self.win):return
        for i in (0,1):
            if self.win[i]:
                for h in self.allowed:self.actions[i][17+h]=h
        if t not in r or m not in r:return
        core=[ty==2,ty==4,t==615,t==735,log(self.mins),self.mid/(10000*r[t][0]),(px-self.bids[0][0])/self.mid]
        slope=dd=age=acc=np.nan
        if all(j in self.bids for j in range(1,60)):
            peak,at=max((self.bids[j][0],j) for j in range(1,60))
            slope=(px-self.bids[44][0])/self.mid
            dd=(peak-px)/self.mid;age=59-at
            if m-5 in r and m-10 in r:
                orient=1 if ty==1 else -1 if ty==2 else np.sign(r[m][0]-r[t][0])
                acc=orient*(log(r[m][0]/r[m-5][0])-log(r[m-5][0]/r[m-10][0]))
        gr=movements(self,r)
        for i,k in enumerate((1,6)):
            if not self.win[i]:continue
            gain=(px-self.asks[k][0]-200*len(self.keys))/self.mid
            v=np.full((3,17),np.nan)
            for h in self.allowed:
                x=np.array(core+[gain,slope,dd]+gr[:3]+[gr[3]*(GOALS[h]-60),age,acc],float)
                self.x[i,h]=x
                if self.asset=='NVDA':v[h-1]=forecast(models[i,h],x)
            self.val[i]=v
            self.actions[i]=choose(v,self.allowed)
    def first(self,u):
        for j in range(u,self.end-self.t):
            if j in self.bids:return [j,*self.bids[j]]

def pack(a):return sum(v<<(2*i) for i,v in enumerate(a))
class Trial(Q.Trial):
    def __init__(self):
        super().__init__()
        self.open19=[];self.closed19={}
        self.hist19={(i,h):[] for i in (0,1) for h in (1,2,3)}
        self.tr19=[];self.trial19=[];self.mod19={}
        self.flow19=np.zeros((3,6),int);self.cov19=np.zeros((4,2,3,5),int)
        self.t19=np.zeros((2,2,3,17,6))
        self.b19=np.zeros((2,21,11))
    def refresh(self,q):
        assert not self.open19
        super().refresh(q)
        notes=[]
        for key,h in self.hist19.items():
            h[:]=[r for r in h if q-8<=r[0]<q]
            self.mod19[key],note=fit(h,q);notes.append(note)
        self.tr19.append([q,notes])
    def start19(self,b,q,base_dte,peers,quotes):
        tr,r,keys,legs,K,mins,end=self.scan
        p=Track(tr,self.group,keys,legs,K,mins,end,'NVDA')
        p.observe(0,q,b,self.mod19);self.open19.append(p)
        self.flow19[0,:5]+=1
        for idx,sym in enumerate(ASSETS[1:],1):
            row=self.flow19[idx];row[0]+=1
            if sym not in peers:continue
            al,ak,atm,am,strikes,dte=peers[sym];row[1]+=1
            if am!=mins or dte!=base_dte or tr[2] not in b[sym] or not all(k in al for k in keys):continue
            row[2]+=1
            if min(strikes,key=lambda k:(abs(k-b[sym][tr[2]][0]),k))!=atm:continue
            row[3]+=1
            aq=quotes(al)
            if not H.money(keys,aq,True):continue
            row[4]+=1
            a=Track(tr,idx+1,keys,{k:al[k] for k in keys},ak,am,end,sym)
            a.observe(0,aq,b,self.mod19);self.open19.append(a)
    def watch(self,m,quotes,b):
        keep=[]
        for p in self.open19:
            j=m-p.t
            if 0<j and m<p.end and (j<=59 or j in GOALS or (j>=60 and not p.group)):
                p.observe(j,quotes(p.legs),b,self.mod19)
            if m>=p.end-1 or (j>=p.last and (p.group or not p.asks or j in p.bids)):
                self.finish19(p)
            else:keep.append(p)
        self.open19=keep
        super().watch(m,quotes,b)
    def flush19(self):
        for p in self.open19:self.finish19(p)
        self.open19=[]
    def finish19(self,p):
        k=ASSETS.index(p.asset);g=p.group
        if p.asks:self.flow19[k,5]+=1
        if not g:
            assert (p.date,p.t) not in self.closed19
            self.closed19[p.date,p.t]=p
        for i,entry in enumerate((1,6)):
            for h in p.allowed:
                row=self.cov19[g,i,h-1];row[0]+=1
                if entry not in p.asks:continue
                row[1]+=1
                if not p.win[i]:continue
                row[2]+=1
                if 60 not in p.bids or GOALS[h] not in p.bids or (i,h) not in p.x:continue
                row[3]+=1
                y=(p.bids[GOALS[h]][0]-p.bids[60][0])/p.mid
                x=p.x[i,h];self.hist19[i,h].append((self.q,p.date,k,x,y))
                if g>=2:continue
                z=p.val[i][h-1]
                if not np.isfinite(z[:16]).all():continue
                row[4]+=1
                for ix in np.flatnonzero(np.isfinite(z)):
                    v=z[ix]
                    self.t19[g,i,h-1,ix]+=[1,y>0,v>0,int(v>0 and y>0),(v-y)**2,abs(v-y)]
    def accounts19(self):
        top=np.full((2,21),10000.);free=np.zeros((2,21),dtype=np.int64)
        for rec in self.records16:
            day,t=rec[:2];p=self.closed19[day,t];f=len(p.keys)
            assert rec[5]==[p.asks.get(j) for j in (1,6)]
            px=[p.first(u) for u in GOALS]
            assert px[0]==rec[6][2] and px[1]==rec[6][3]
            trace=[]
            for i,entry in enumerate((1,6)):
                scores=[None if not np.isfinite(x) else float(x) for x in p.val.get(i,np.full((3,17),np.nan))[:,5]]
                trace.append([pack(p.actions[i]),scores])
                for k,h in enumerate(p.actions[i]):
                    row=self.b19[i,k]
                    if entry not in p.asks:
                        row[8]+=1;continue
                    if day*1000+t+entry<=free[i,k]:
                        row[9]+=1;continue
                    assert px[h] is not None and (not h or p.win[i])
                    lag,bid,sp=px[h];a,width=p.asks[entry]
                    assert lag>=GOALS[h] and t+lag<p.end and 10000+row[1]>=a/100+f
                    free[i,k]=day*1000+t+lag
                    net=(bid-a)/100-2*f;stress=net-2*f-(width+sp)/200
                    row[:5]+=[1,net,stress,int(net>0),h>0]
                    eq=10000+row[1];top[i,k]=max(eq,top[i,k])
                    row[5]=max(row[5],1-eq/top[i,k]);row[6]=min(row[6],net);row[7]+=lag>GOALS[h]
                    row[10]+=int(h>0 and net<=0)
            self.trial19.append(rec[:8]+[px,p.bids.get(59),trace])
    def stats(self):
        self.flush19()
        super().stats()
        assert self.flow19[0,0]==sum(self.num) and len(self.closed19)==self.num[0]
        self.accounts19()
        assert np.allclose(self.b19[:,:,0]+self.b19[:,:,8]+self.b19[:,:,9],self.num[0])
        return [self.trial19,self.b19.tolist(),self.b16[0].tolist(),self.num,self.t19.tolist(),self.cov19.tolist(),self.tr19,self.flow19.tolist()]

