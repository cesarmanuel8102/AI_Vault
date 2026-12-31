import numpy as np
from math import log,sqrt
import mf_signals_v16 as Q
E,H,price=Q.E,Q.H,Q.price
ORDER=(2,4,6,0,1,8,3,5,7,9,10,11,12,13,14,15)
COLUMNS=[list(range(7))+(list(range(7,10)) if i&1 else [])+(list(range(10,14)) if i&2 else [])+([14,15] if i&4 else []) for i in range(16)]

def split(s,u,keys,K,a,b,mins,j):
    parts=np.zeros(4)
    for k in keys:
        side=1 if k in ('c','C','I','U') else -1
        x,y=E.mid(a[k]),E.mid(b[k])
        sig=E.varfit(s,K[k],side,x)
        final=E.varfit(u,K[k],side,y)
        if sig is None or final is None or mins<=j:return [np.nan]*4
        tau=sig*sqrt((mins-j)/mins)
        z,v=E.mark(np.array([s,u]),K[k],side,tau)
        if abs(E.mark(np.array([s]),K[k],side,sig)[0]-x)>1e-5:return [np.nan]*4
        if abs(E.mark(np.array([u]),K[k],side,final)[0]-y)>1e-5:return [np.nan]*4
        vec=np.array([z-x,v-z,y-v,(x-a[k][0])-(y-b[k][0])])
        assert abs(vec.sum()-(b[k][0]-a[k][0]))<1.e-7
        parts+=vec
    return parts

def features(tr,keys,K,mins,a,b,q,bids,j):
    t,ty=tr[2:4];m=t+j;r=b['NVDA']
    if t not in r or m not in r or not H.money(keys,a,False) or not H.money(keys,q,False):return
    s,u=r[t][0],r[m][0];mid=sum(E.mid(a[k]) for k in keys)
    delta=sum(q[k][0]-a[k][0] for k in keys)
    core=[int(ty==2),int(ty==4),int(t==615),int(t==735),log(mins),mid/s,delta/mid]
    orient=1 if ty==1 else -1 if ty==2 else np.sign(u-s)
    def path(sym):
        z=b[sym]
        if any(i not in z for i in range(m-15,m+1)):return np.full(15,np.nan)
        return np.diff(np.log([z[i][0] for i in range(m-15,m+1)]))
    iq=path('QQQ')
    ctx=[orient*.5*(iq.sum()+path('SPY').sum()),orient*(path('SMH').sum()-iq.sum()),np.linalg.norm(iq)]
    anatomy=np.array(split(s,u,keys,K,a,q,mins,j))/mid
    seq=[np.nan]*2
    if all(i in bids for i in range(j-15,j+1)):
        px=[bids[i][0]/10000 for i in range(j-15,j+1)]
        seq=[(max(px)-px[-1])/mid,(px[-1]-min(px))/mid]
    return np.array(core+ctx+list(anatomy)+seq+[np.std(path('NVDA'))],float)

def fit17(hist,q):
    data=[row for row in hist if q-8<=row[0]<q]
    models={};note=[len(data),max((r[1] for r in data),default=0),[]]
    if len(data)<100:return models,note
    x=np.array([row[3] for row in data]);slot=np.array([row[2] for row in data])
    y=np.array([row[4] for row in data])
    ok=np.isfinite(x[:,-1])
    median={k:np.median(x[(slot==k)&ok,-1]) for k in set(slot[ok])}
    regime=np.array([int(row[-1]>median[k]) if valid else -1 for k,row,valid in zip(slot,x,ok)])
    for mask in ORDER:
        col=COLUMNS[mask];f=np.isfinite(x[:,col]).all(axis=1)
        dyn=False
        if mask&8 and min(np.sum(f&(regime==k)) for k in (0,1))>=100:
            f&=ok;dyn=True
        n=int(f.sum());wins=int(y[f].sum())
        note[2].append([mask,n,wins,int(dyn)])
        if n<100 or min(wins,n-wins)<20:continue
        sub=x[f][:,col];mu=sub.mean(0);sd=sub.std(0);sd[sd<1e-9]=1.
        z=np.column_stack((np.ones(n),(sub-mu)/sd))
        if dyn:z=np.column_stack((z,z*regime[f,None]/sqrt(2)))
        beta=Q.logistic(z,y[f],np.ones((1,n))/n)[0]
        assert np.isfinite(beta).all()
        grad=z.T@(Q.sigmoid(z@beta)-y[f])/n+beta*np.r_[1e-8,np.full(len(beta)-1,.1)]
        assert np.max(np.abs(grad))<1.e-5
        models[mask]=(mu,sd,beta,median if dyn else None)
    return models,note

def predict(models,x,t):
    p=np.full(16,np.nan)
    if x is None:return p
    for i,(mu,sd,beta,med) in models.items():
        a=x[COLUMNS[i]]
        if not np.isfinite(a).all():continue
        z=np.r_[1.,(a-mu)/sd]
        if med is not None:
            if t not in med or not np.isfinite(x[-1]):continue
            z=np.r_[z,z*int(x[-1]>med[t])/sqrt(2)]
        p[i]=Q.sigmoid(z@beta)
    return p

def gate(snapshots):
    return next((j for j in (29,44) if j in snapshots and snapshots[j][1][15]),None)

class Trial(Q.Trial):
    def __init__(self):
        super().__init__()
        self.hist17={29:[],44:[]};self.train17=[]
        self.b17=np.zeros((3,16,9));self.peak17=np.full((3,16),10000.)
        self.rec17=[];self.t17=np.zeros((2,2,2,16,6));self.nb17=np.zeros((2,2,2))
        self.sn17={};self.q17={}

    def refresh(self,q):
        super().refresh(q)
        self.mod17={}
        notes=[]
        for j,h in self.hist17.items():
            h[:]=[r for r in h if q-8<=r[0]<q]
            self.mod17[j],note=fit17(h,q)
            notes.append(note)
        self.train17.append([q,notes])

    def pre(self,pick,b,K,q,mins,nf,end):
        self.sn17={};self.q17={}
        super().pre(pick,b,K,q,mins,nf,end)

    def observe(self,j,b,q):
        super().observe(j,b,q)
        tr,_,keys,_,K,mins,_=self.scan
        if j==0:self.q17={k:tuple(q[k]) for k in keys if q.get(k)}
        if j in (29,44):
            x=features(tr,keys,K,mins,self.q17,b,q,self.bid16,j)
            self.sn17[j]=(x,predict(self.mod17[j],x,tr[2]))

    def done16(self,now):
        tr,_,keys,_,_,_,end=self.scan
        super().done16(now)
        g=self.group;t=tr[2];date=tr[1];signal=gate(self.snap16)
        raw,bits=self.label17(tr,g,self.sn17,self.bid16,self.ent16,signal)
        if g:return
        rec=self.records16[-1];px=rec[6]
        self.rec17.append(rec[:8]+[signal,bits,raw])
        for mode,enter in enumerate((6 if rec[7][0]&(1<<15) else 1,1,6)):
            for k in ORDER:
                row=self.b17[mode,k]
                if enter not in self.ent16:
                    row[8]+=1;continue
                u=signal+1 if bits&(1<<k) else 60
                lag,bid,sp=px[(30,45,60).index(u)]
                a,h=self.ent16[enter];f=len(keys)
                assert lag>=u and t+lag<end and 10000+row[1]>=a/100+f
                net=(bid-a)/100-2*f;stress=net-2*f-(sp+h)/200
                row[:5]+=[1,net,stress,int(net>0),int(u<60)]
                equity=10000+row[1]
                self.peak17[mode,k]=max(self.peak17[mode,k],equity)
                row[5]=max(row[5],1-equity/self.peak17[mode,k])
                row[6]=min(row[6],net);row[7]+=lag>u

    def stats(self):
        super().stats()
        assert len(self.rec17)==self.num[0]
        assert np.allclose(self.b17[:,:,0]+self.b17[:,:,8],self.num[0])
        return [self.rec17,self.b17.tolist(),self.b16[0].tolist(),self.num,self.t17.tolist(),self.nb17.tolist(),self.train17]

    def label17(self,tr,g,sn,bids,ent,signal):
        t=tr[2];date=tr[1]
        raw=[];bits=0
        for idx,j in enumerate((29,44)):
            x,p=sn.get(j,(None,np.full(16,np.nan)))
            if j==signal:bits=Q.pack(p>.5)
            raw.append([None if not np.isfinite(v) else float(v) for v in p])
            if not ent or j+1 not in bids or 60 not in bids:continue
            y=int(bids[j+1][0]>bids[60][0])
            if x is not None:self.hist17[j].append((self.q,date,t,x,y))
            for sub in (0,1):
                if sub and j!=signal:continue
                self.nb17[g,idx,sub]+=1
                if np.isfinite(p).all():
                    c=(p>.5).astype(int)
                    a=self.t17[g,idx,sub]
                    a[:,0]+=1;a[:,1]+=y;a[:,2]+=c;a[:,3]+=c*y
                    a[:,4]+=(p-y)**2;a[:,5]+=p
        return raw,bits

