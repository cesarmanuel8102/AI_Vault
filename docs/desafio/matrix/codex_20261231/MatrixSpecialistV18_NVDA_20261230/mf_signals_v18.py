from math import log
import numpy as np
import mf_signals_v16 as Q
H,price=Q.H,Q.price
ORDER=(1,2,3,0,4,8,5,6,7,9,10,11,12,13,14,15)
# Index 16 direct ridge for H1+H2. 17..24 cross-only fits.
def spec(i):return (3 if i==16 else i-17 if i>=17 else i%8)
def cols(i):
    h=spec(i)
    return list(range(7))+(list(range(7,13)) if h&1 else [])+([13,14] if h&4 else [])
def design(x,y,h,w):
    z=np.column_stack((np.ones(len(x)),x))
    if h&2:
        yy=np.column_stack((np.maximum(y,0),np.maximum(-y,0),y))
        beta=np.linalg.solve(z.T@(w[:,None]*z)+.1*np.diag([0.]+[1.]*(z.shape[1]-1)),z.T@(w[:,None]*yy))
        assert np.allclose(beta[:,0]-beta[:,1],beta[:,2])
    else:
        beta=Q.logistic(z,(y>0).astype(float),w[None,:])[0]
    assert np.isfinite(beta).all()
    return beta

def fit(rows,q):
    pools=[[a for a in rows if a[2]==g and q-8<=a[0]<q] for g in (0,1)]
    note=[[len(p),max((a[1] for a in p),default=0)] for p in pools]+[[]]
    mat=[(np.array([a[3] for a in p]),np.array([a[4] for a in p])) for p in pools]
    model={}
    for i in ORDER:
        if i>=8:continue
        valid=[];stats=[]
        for x,y in mat:
            if len(y):
                ok=np.isfinite(x[:,cols(i)]).all(axis=1);x=x[ok][:,cols(i)];y=y[ok]
            n=len(y);pos=int(sum(y>0));neg=int(sum(y<0))
            stats.extend([n,pos,neg])
            if n<100 or min(pos,neg)<20:
                valid.append(None);continue
            mu=x.mean(0);sd=x.std(0);sd[sd<1e-9]=1
            valid.append((mu,sd,(x-mu)/sd,y,np.full(n,1/n)))
        note[2].append([i]+stats)
        if valid[0] is None:continue
        n=valid[0];a=valid[1]
        bn=design(*n[2:4],i,n[4])
        model[i]=(n[:2],bn)
        model[i+8]=model[i]
        if i==3:model[16]=model[i]
        if a is None:continue
        bx=design(np.vstack((n[2],a[2])),np.r_[n[3],a[3]],i,np.r_[n[4],a[4]]*.5)
        ba=design(*a[2:4],i,a[4])
        model[i+8]=(n[:2],bx)
        model[i+17]=(n[:2],ba)
        model[i+25]=(a[:2],bn)
        model[i+33]=(a[:2],ba)
    return model,note

def infer(model,x,amd):
    values=np.full(25,np.nan);sell=np.zeros(25,dtype=int)
    if x is None:return values,sell
    for i in (ORDER+(16,)+tuple(range(17,25)) if not amd else tuple(range(8))+tuple(range(17,25))):
        k=i if not amd else 33+i if i<8 else 25+i-17
        if k not in model:continue
        (mu,sd),beta=model[k];a=x[cols(i)]
        if not np.isfinite(a).all():continue
        z=np.r_[1.,(a-mu)/sd]@beta
        if spec(i)&2:
            v=z[2] if i==16 else max(0.,z[0])-max(0.,z[1])
            values[i]=v;sell[i]=int(v>0)
        else:
            v=Q.sigmoid(z);values[i]=v;sell[i]=int(v>.5)
    return values,sell

class Path18:
    def __init__(self,date,t,ty,keys,legs,mins,asset):
        self.date=date;self.t=t;self.ty=ty;self.keys=keys;self.legs=legs;self.mins=mins;self.asset=asset
        self.bids={};self.press={};self.sn={};self.buy=False;self.mid=None
    def observe(self,j,q,b,models):
        a=H.money(self.keys,q,False)
        if a:
            self.bids[j]=price(a)[0]
            self.press[j]=sum((q[k][2]-q[k][3])/(q[k][2]+q[k][3]) for k in self.keys)/len(self.keys)
            if j==0:self.mid=(a[0]+a[2])*100.
        if j in (1,6):
            z=H.money(self.keys,q,True)
            if z and z[0]+z[1]<=1000:self.buy=True
        if j in (29,44):
            x=self.features(j,b[self.asset])
            self.sn[j]=(x,*infer(models[j],x,self.asset=='AMD'))
    def features(self,j,r):
        t=self.t;m=t+j;ty=self.ty
        if self.mid is None or j not in self.bids or t not in r or m not in r:return
        s=r[t][0]
        core=[ty==2,ty==4,t==615,t==735,log(self.mins),self.mid/(10000*s),(self.bids[j]-self.bids[0])/self.mid]
        traj=[np.nan]*6;press=[np.nan]*2
        if all(i in self.bids and t+i in r for i in range(j+1)):
            steps=[0,j//3,(2*j)//3,j]
            px=np.array([log(r[t+i][0]/s) for i in steps])
            dp=np.diff(np.abs(px) if ty==4 else px*(1 if ty==1 else -1))
            traj=list(np.diff([self.bids[i] for i in steps])/self.mid)+list(dp)
        if all(i in self.press and t+i in r and t+i-1 in r for i in range(j-4,j+1)):
            vol=sum(r[t+i][1] for i in range(j-4,j+1))
            orient=1 if ty==1 else -1 if ty==2 else np.sign(r[m][0]-s)
            if vol>0:
                press=[sum(self.press[i] for i in range(j-4,j+1))/5,
                    orient*sum(r[t+i][1]*np.sign(r[t+i][0]-r[t+i-1][0]) for i in range(j-4,j+1))/vol]
        return np.array(core+traj+press,float)

def initial(p,j):
    return p.sn[j] if j in p.sn else (None,np.full(25,np.nan),np.zeros(25,dtype=int))

class Trial(Q.Trial):
    def __init__(self):
        super().__init__()
        self.scan18=None;self.p18=[];self.hist18={29:[],44:[]};self.tr18=[]
        self.rec18=[];self.b18=np.zeros((3,17,9));self.peak18=np.full((3,17),10000.)
        self.t18=np.zeros((3,2,25,8));self.nc18=np.zeros((3,2,5),int)
        self.flow18=np.zeros(6,int)
    def refresh(self,q):
        super().refresh(q)
        self.mod18={};notes=[]
        for j,h in self.hist18.items():
            h[:]=[row for row in h if q-8<=row[0]<q]
            self.mod18[j],note=fit(h,q);notes.append(note)
        self.tr18.append([q,notes])
    def start18(self,b,q,amd,quotes):
        if self.scan is None:return
        tr,r,keys,legs,K,mins,end=self.scan
        self.flow18[0]+=1
        p=Path18(tr[1],tr[2],tr[3],keys,legs,mins,'NVDA')
        self.scan18=p;self.p18=[p]
        p.observe(0,q,b,self.mod18)
        if not amd:return
        self.flow18[1]+=1
        al,ak,atm,am,strikes=amd
        if am!=mins or tr[2] not in b['AMD'] or not all(k in al for k in keys):return
        self.flow18[2]+=1
        if min(strikes,key=lambda k:(abs(k-b['AMD'][tr[2]][0]),k))!=atm:return
        self.flow18[3]+=1
        aq=quotes(al)
        if not H.money(keys,aq,True):return
        self.flow18[4]+=1
        a=Path18(tr[1],tr[2],tr[3],keys,al,am,'AMD')
        a.observe(0,aq,b,self.mod18)
        self.p18.append(a)
    def watch(self,m,quotes,b):
        for p in self.p18:
            j=m-p.t
            if 0<j<=60:p.observe(j,quotes(p.legs),b,self.mod18)
            if j>=60:self.labels18(p)
        if self.p18 and m-self.p18[0].t>=60:self.p18=[]
        super().watch(m,quotes,b)
    def labels18(self,p):
        isamd=p.asset=='AMD';g=2 if isamd else self.group
        if isamd and p.buy:self.flow18[5]+=1
        for j,idx in [(29,0),(44,1)]:
            row=self.nc18[g,idx];row[0]+=1
            if not p.buy or not p.mid or j+1 not in p.bids or 60 not in p.bids:continue
            row[1]+=1
            y=(p.bids[j+1]-p.bids[60])/p.mid
            x,v,s=initial(p,j)
            if x is None:continue
            self.hist18[j].append((self.q,p.date,int(isamd),x,y))
            row[2]+=np.isfinite(x[7:13]).all();row[3]+=np.isfinite(x[13:]).all()
            if not np.isfinite(x).all():continue
            row[4]+=1
            for k in np.flatnonzero(np.isfinite(v)):
                gain=(p.bids[j+1]-p.bids[60])/100
                error=v[k]-(y if spec(k)&2 else int(y>0))
                self.t18[g,idx,k]+=[1,y>0,s[k],int(y>0)*s[k],error**2,abs(error),s[k]*gain,v[k]]
    def done16(self,now):
        tr,_,keys,_,_,_,end=self.scan
        super().done16(now)
        if self.group:return
        p=self.scan18
        assert tr[1]==p.date and tr[2]==p.t and p.buy==bool(self.ent16)
        rec=self.records16[-1];px=rec[6]
        pairs=[initial(p,j) for j in (29,44)]
        flags=[Q.pack(s[:17]) for x,v,s in pairs]
        raw=[[None if not np.isfinite(v[i]) else float(v[i]) for i in (0,1,2,3,4,8,15,16)] for x,v,s in pairs]
        self.rec18.append(rec[:8]+[flags,raw])
        for mode,enter in enumerate((1,6,6 if rec[7][0]&(1<<15) else 1)):
            for k in ORDER+(16,):
                row=self.b18[mode,k]
                if enter not in self.ent16:
                    row[8]+=1;continue
                u=30 if flags[0]&(1<<k) else 45 if flags[1]&(1<<k) else 60
                lag,bid,sp=px[(30,45,60).index(u)]
                a,h=self.ent16[enter];f=len(keys)
                assert lag>=u and tr[2]+lag<end and 10000+row[1]>=a/100+f
                net=(bid-a)/100-2*f;stress=net-2*f-(sp+h)/200
                row[:5]+=[1,net,stress,int(net>0),int(u<60)]
                equity=10000+row[1]
                self.peak18[mode,k]=max(self.peak18[mode,k],equity)
                row[5]=max(row[5],1-equity/self.peak18[mode,k])
                row[6]=min(row[6],net);row[7]+=lag>u
    def stats(self):
        super().stats()
        assert self.flow18[0]==sum(self.num) and len(self.rec18)==self.num[0]
        assert np.allclose(self.b18[:,:,0]+self.b18[:,:,8],self.num[0])
        return [self.rec18,self.b18.tolist(),self.b16[0].tolist(),self.num,self.t18.tolist(),self.nc18.tolist(),self.tr18,self.flow18.tolist()]

