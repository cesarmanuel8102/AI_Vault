from math import log,sqrt
import numpy as np
import mf_signals_v19 as F
E,Q,H,price=F.E,F.Q,F.H,F.price
ASSETS,ORDER=F.ASSETS,F.ORDER

def cols(i):
    return F.cols(i)+[16]

def pool(rows):
    if not rows:return
    x=np.vstack([r[3] for r in rows]);y=np.vstack([r[4] for r in rows])
    ix=np.repeat(np.arange(len(rows)),[len(r[3]) for r in rows])
    return x,y,ix

def fit(hist,q):
    groups=[[r for r in hist if r[2]==j and q-8<=r[0]<q] for j in range(3)]
    notes=[[len(g),max((a[1] for a in g),default=0)] for g in groups]
    data=[pool(g) for g in groups]
    models={};coverage=[]
    for k in ORDER:
        if k&4:continue
        nvalid=[];mom=[];normalizers={}
        for j,m in enumerate(data):
            if m is None:
                nvalid.append(0);continue
            X,Y,ix=m
            a=X[:,cols(k)].T
            good=np.isfinite(a).all(0)
            ids=ix[good];cnt=np.bincount(ids)
            n=np.count_nonzero(cnt);nvalid.append(int(n))
            if n<100:continue
            x=a[:,good];y=Y[good][:,[k,k+4]]
            w=1./(n*cnt[ids])
            mu=x@w
            x-=mu[:,None]
            sd=np.sqrt(np.maximum(0,(x*x)@w));sd[sd<1e-9]=1.
            x/=sd[:,None]
            z=np.vstack((np.ones(len(w)),x))
            zw=z*w
            mom.append((zw@z.T,zw@y))
            normalizers[j]=(mu,sd)
        coverage.append([k]+nvalid)
        if nvalid[0]<100:continue
        reg=.1*np.eye(len(cols(k))+1);reg[0,0]=0
        for n,items in enumerate((mom[:1],mom)):
            beta=np.linalg.solve(sum(a for a,b in items)/len(items)+reg,sum(b[:,n] for a,b in items)/len(items))
            assert np.isfinite(beta).all()
            models[k+4*n]=(normalizers,beta)
    return models,[notes,coverage]

def forecast(m,x,asset=0):
    out=np.full((len(x),16),np.nan)
    for i in ORDER:
        if i not in m:continue
        normalizers,beta=m[i]
        if asset not in normalizers:continue
        mu,sd=normalizers[asset]
        out[:,i]=beta[0]+((x[:,cols(i)]-mu)/sd)@beta[1:]
    return out

def rule(v,mins,last):
    # Unavailable decisions revert to the fixed 60-minute reference.
    return np.where(np.isfinite(v),v<=0,mins[:,None]>=59)|(mins[:,None]==last-1)

def labels(stop,received,bid,mid):
    # Every continuation starts strictly after the current minute.
    n=len(bid)
    nxt=np.minimum.accumulate(np.where(stop,np.arange(n)[:,None],n)[::-1],axis=0)[::-1]
    assert np.all(nxt<n)
    ix=np.flatnonzero(received[:-1])
    assert (nxt[ix+1]>ix[:,None]).all()
    return ix,(bid[nxt[ix+1]]-bid[ix,None])/mid

class Track(F.Track):
    def __init__(self,*args):
        super().__init__(*args)
        self.last=min(90,self.end-self.t-1)
        self.adj={};self.rows={};self.val={};self.sell={}
    def observe(self,j,q,b,models):
        h=H.money(self.keys,q,False)
        if h:
            self.bids[j]=price(h)
            if j==0:self.mid=(h[0]+h[2])*100.
            if j<=self.last:self.legs_q[j]={k:q[k] for k in self.keys}
        if j in (1,6):
            a=H.money(self.keys,q,True)
            if a and a[0]+a[1]<=1000:self.asks[j]=price(a)
        if j>self.last:return
        r=b[self.asset]
        if self.t+j in r:self.adj[j]=r[self.t+j][0]
    def base(self):
        x=np.full((self.last-16,17),np.nan)
        r=self.adj;t=self.t
        if not self.mid or 0 not in r:return x
        vols={}
        for j in range(1,self.last):
            if j not in r or j not in self.bids:continue
            s=r[j];tm=self.mins-j
            v={k:E.varfit(s,self.K[k],1 if k in ('c','C') else -1,E.mid(self.legs_q[j][k])) for k in self.keys}
            if all(a is not None for a in v.values()):vols[j]=v
            if j<16:continue
            b=x[j-16];b[:7]=[self.ty==2,self.ty==4,t==615,t==735,log(self.mins),self.mid/(10000*r[0]),(self.bids[j][0]-self.bids[0][0])/self.mid]
            b[16]=self.last-j
            if j-15 in self.bids:b[8]=(self.bids[j][0]-self.bids[j-15][0])/self.mid
            if j-10 in r and j-5 in r:
                o=1 if self.ty==1 else -1 if self.ty==2 else np.sign(s-r[0])
                b[15]=o*(log(s/r[j-5])-log(r[j-5]/r[j-10]))
            if j not in vols or j-15 not in vols or tm<=0:continue
            dx=s-r[j-15];z=np.zeros(4)
            for k in self.keys:
                side=1 if k in ('c','C') else -1
                sigma=vols[j][k]
                ivdiff=(sigma/sqrt(tm)-vols[j-15][k]/sqrt(tm+15))*sqrt(252*390)
                d,g,w,theta=Q.greek(s,self.K[k],side,sigma,tm)
                z+=np.array([d*dx/s,g*(dx*100/s)**2,w*ivdiff*100,theta/15])
            b[10:14]=z*10000/self.mid
        return x
    def features(self,base,entry):
        a=self.asks[entry][0];x=base.copy();top=-1;at=0
        for j in range(entry,self.last):
            if j not in self.bids:continue
            bid=self.bids[j][0]
            if bid>=top:top=bid;at=j
            if j<16:continue
            x[j-16,7]=(bid-a-200*len(self.keys))/self.mid
            x[j-16,9]=(top-bid)/self.mid
            x[j-16,14]=j-at
        return x
    def path(self,models):
        if not self.asks or self.last<=16 or not self.mid:return
        raw=self.base();mins=np.arange(16,self.last)
        for i,entry in enumerate((1,6)):
            if entry not in self.asks:continue
            x=self.features(raw,entry);v=forecast(models[i],x,ASSETS.index(self.asset))
            a=rule(v,mins,self.last)
            self.rows[i]=x;self.val[i]=v;self.sell[i]=a
class Trial(Q.Trial):
    def __init__(self):
        super().__init__()
        self.open19=[];self.closed19={}
        self.hist19={0:[],1:[]}
        self.tr19=[];self.trial19=[];self.mod19={}
        self.flow19=np.zeros((3,6),int);self.cov19=np.zeros((4,2,5),int)
        self.t19=np.zeros((2,2,16,12))
        self.b19=np.zeros((2,18,11))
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
            if 0<j and m<p.end:p.observe(j,quotes(p.legs),b,self.mod19)
            if m>=p.end-1 or (j>=p.last and (not p.asks or j in p.bids)):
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
        p.path(self.mod19)
        if not g:
            assert (p.date,p.t) not in self.closed19
            self.closed19[p.date,p.t]=p
        for i,entry in enumerate((1,6)):
            cv=self.cov19[g,i];cv[0]+=1
            if entry not in p.asks:continue
            cv[1]+=1
            if i not in p.rows or not p.first(p.last):continue
            x=p.rows[i];v=p.val[i];a=p.sell[i]
            ix=np.arange(17,p.last+1)
            received=np.array([j in p.bids for j in ix],bool)
            bids=np.array([p.first(j)[1] for j in ix],float)
            idx,yy=labels(a,received,bids,p.mid)
            if not len(idx):continue
            self.hist19[i].append((self.q,p.date,k,x[idx],yy))
            cv[2]+=1;cv[3]+=len(idx)
            if g>=2 or not received[-1]:continue
            good=idx[np.isfinite(v[idx]).all(1)]
            cv[4]+=len(good)
            if not len(good):continue
            y=(bids[-1]-bids[good])/p.mid
            pred=v[good];err=pred-y[:,None]
            flags=(pred>0).astype(int);wins=(y>0).astype(int)
            table=self.t19[g,i]
            table[:,0]+=1;table[:,1]+=len(y);table[:,2]+=wins.sum();table[:,3]+=flags.sum(0)
            table[:,4]+=wins@flags;table[:,5]+=(err*err).mean(0);table[:,6]+=np.abs(err).mean(0)
            table[:,7]+=(flags==wins[:,None]).mean(0)
            table[:,8]+=(err*err).sum(0)
            target=yy[np.searchsorted(idx,good)]
            table[:,9]+=((pred-target)**2).mean(0)
            table[:,10]+=((pred>0)==(target>0)).mean(0)
            table[:,11]+=(target**2).mean(0)
    def accounts19(self):
        top=np.full((2,18),10000.);free=np.zeros((2,18),dtype=np.int64)
        for rec in self.records16:
            day,t=rec[:2];p=self.closed19[day,t];f=len(p.keys)
            assert rec[5]==[p.asks.get(j) for j in (1,6)]
            assert p.first(60)==rec[6][2]
            trace=[];quotes={}
            peak=max(((b[0],-j) for j,b in p.bids.items() if 17<=j<=p.last),default=None)
            for i,entry in enumerate((1,6)):
                if entry not in p.asks:
                    trace.append(None);self.b19[i,:,8]+=1;continue
                assert i in p.sell
                targets=list(np.argmax(p.sell[i],axis=0)+17)+[60,p.last]
                u=targets[5];x=p.rows[i][u-17];v=p.val[i][u-17,5]
                snapshot=[None if not np.isfinite(a) else float(a) for a in [v,x[7],x[8],x[9],x[14],x[15]]]
                trace.append([targets,snapshot])
                for k,u in enumerate(targets):
                    row=self.b19[i,k]
                    if day*1000+t+entry<=free[i,k]:
                        row[9]+=1;continue
                    lag,bid,sp=p.first(u);a,width=p.asks[entry]
                    quotes[int(u)]=[lag,bid,sp]
                    assert lag>=u and t+lag<p.end and 10000+row[1]>=a/100+f
                    free[i,k]=day*1000+t+lag
                    net=(bid-a)/100-2*f;stress=net-2*f-(width+sp)/200
                    row[:5]+=[1,net,stress,int(net>0),u>60]
                    eq=10000+row[1];top[i,k]=max(top[i,k],eq)
                    row[5]=max(row[5],1-eq/top[i,k]);row[6]=min(row[6],net);row[7]+=lag>u
                    row[10]+=int(u<60)
            self.trial19.append(rec[:8]+[sorted([[u]+px for u,px in quotes.items()]),peak,trace])
    def stats(self):
        self.flush19()
        super().stats()
        assert self.flow19[0,0]==sum(self.num) and len(self.closed19)==self.num[0]
        self.accounts19()
        assert np.allclose(self.b19[:,:,0]+self.b19[:,:,8]+self.b19[:,:,9],self.num[0])
        return [self.trial19,self.b19.tolist(),self.b16[0].tolist(),self.num,self.t19.tolist(),self.cov19.tolist(),self.tr19,self.flow19.tolist()]

