import numpy as np
from collections import defaultdict
import mf_signals_joint as J
import json
LABELS=['espera5','V13-A','V22','efectivo','directo','E2','E3','congelado','oraculo','techo']
def regress(x,y,w):
    w=np.array(w,float);w/=w.sum()
    x=np.array(x);y=np.array(y)
    mu=w@x;sd=np.sqrt(w@((x-mu)**2));sd[sd<1e-9]=1.
    z=(x-mu)/sd;v=w@y
    beta=np.linalg.solve((z.T*w)@z+.1*np.eye(len(mu)),z.T@(w[:,None]*(y-v)))
    assert np.isfinite(beta).all()
    return mu,sd,v,beta,z,y
def learn(hist,q):
    d=defaultdict(list)
    for t,g,x,y in hist:
        if q-8<=t<q:d[g].append((x,y))
    return {g:regress(*zip(*a),np.ones(len(a))) for g,a in d.items() if len(a)>=30}
def forecast(f,x):
    mu,sd,v,b,z,y=f
    u=(x-mu)/sd
    ix=np.argsort(((u-z)**2).sum(axis=1),kind='stable')[:30]
    return np.array([v+u@b,y[ix].mean(axis=0)])
def correction(hist,q):
    a=[r for t,r in hist if q-8<=t<q and r]
    if len(a)<100:return
    return regress(*zip(*[(x,y,1/len(r)) for r in a for x,y in r]))
def pick(s):
    if len(s)==0:return -1
    a=np.array(s);i=int(a.argmax())
    return i if a[i]>0 and (a==a[i]).sum()==1 else -1
def returns(c):
    p=c['p'];f=len(c['keys']);out=[];rev=[];free=(0.,0.,0.,0)
    for i in (1,6):
        for h in (60,(c['j']+1 if c['j'] else 60)):
            r=J.trade(p,i,h,f);out.append(r)
            rev.append(round(r[0]-(sum(p[r[3]][:2])-sum(p[i][:2])),2) if r[2] else 0.)
        if r[2]:
            h=max((k for k in p if i<k<=out[-2][3]),key=lambda u:p[u][0])
            z=J.trade(p,i,h,f)
            if z[0]>free[0]:free=z
    return np.array(out),np.array(rev),free
def extra(b,m,c,v,dl):
    r=b['NVDA']
    u=np.array([r[h][0] for h in range(m-30,m+1)])
    vol=np.array([r[h][1] for h in range(m-29,m+1)])
    a=np.diff(np.log(u))*1e4
    peers=[1e4*np.log(s[m][0]/s[m-15][0]) for k,s in b.items() if k in ('AMD','AVGO','TSM','INTC','AAPL','MSFT','AMZN','TSLA') and m in s and m-15 in s]
    if len(peers)<4 or c['exp'] is None:return
    x=np.array([a[:15].sum(),a[-5:].sum()-a[-10:-5].sum(),np.linalg.norm(a[:15]),np.ptp(u)/u[-1],np.log((1+vol[-5:].sum())/(1+vol[-10:-5].sum())),np.mean(np.sign(peers)),np.std(peers),*c['exp'],v[0],sum(v[3:403]),dl],float)
    if np.isfinite(x).all():return x
class Research(J.Research):
    def __init__(self):
        super().__init__()
        self.archive=[];self.errors=[];self.v23=[];self.metrics=[];self.null=[]
    def refresh(self,q):
        super().refresh(q)
        self.archive=[a for a in self.archive if a[0]>=q-8]
        self.errors=[a for a in self.errors if a[0]>=q-8]
        self.active=(learn(self.archive,q),correction(self.errors,q))
        if q%4==0 or not hasattr(self,'frozen'):self.frozen=self.active
    def begin(self,trial,day,t,origin,b,v,dl):
        super().begin(trial,day,t,origin,b)
        w=self.window
        menus=[[] for _ in range(4)]
        for i,c in enumerate(w['c']):
            g=(w['ty'],c['code']);c['group']=g
            x=c['x'];e=extra(b,t,c,v,dl);c['plus']=e
            for l,(models,corr) in enumerate((self.active,self.frozen)):
                if g not in models or x is None:continue
                direct,local=forecast(models[g],x)
                adj=local.copy()
                if e is not None and corr is not None:
                    mu,sd,avg,beta=corr[:4]
                    adj+=avg+((e-mu)/sd)@beta
                    if l==0:c['corrected']=True
                if l==0:c['pred']=np.array([direct,local,adj])
                for n,s in ([(3,adj)] if l else enumerate((direct,local,adj))):
                    menus[n].extend((y,i,h) for h,y in enumerate(s))
        w['chosen']=[]
        for a in menus:
            best=pick([r[0] for r in a])
            w['chosen'].append(a[best][1:] if best>=0 else None)
    def finish(self,w,b):
        super().finish(w,b)
        day=w['day'];err=[];obs=[];sc=[];cash=np.zeros(4)
        ceiling=cash;opt=cash;mirror=0.
        for c in w['c']:
            out,rev,free=returns(c);c['out']=out
            mirror=max(mirror,float(rev.max()))
            if free[0]>ceiling[0]:ceiling=free
            best=out[out[:,0].argmax()]
            if best[0]>opt[0]:opt=best
            if c['x'] is not None:self.archive.append((self.q,c['group'],c['x'],out[:,0]))
            if 'pred' in c:
                pred=c['pred'];y=out[:,0]
                if c['plus'] is not None:err.append((c['plus'],y-pred[1]))
                obs.append(np.array([((pred-y)**2).mean(1),((pred>0)==(y>0)).mean(1),np.abs(pred-y).mean(1)]))
                sc.append(int(c.get('corrected',False)))
        if err:self.errors.append((self.q,err))
        if not w['ok']:return
        self.null.append(mirror)
        if obs:self.metrics.append((day,np.mean(obs,axis=0),sum(sc),len(sc)))
        base=self.led[-1][2]
        row=[base[j][:4] for j in [0,1,J.POL.index((3,7))]]+[cash]
        for choice in w['chosen']:
            row.append(cash if choice is None else w['c'][choice[0]]['out'][choice[1]])
        row.extend([opt,ceiling])
        assert max(v[0] for v in row[:-2])<=opt[0]+1e-6 and opt[0]<=ceiling[0]+1e-6
        self.v23.append((day,np.array(row),[int(a is not None) for a in w['chosen']]))

