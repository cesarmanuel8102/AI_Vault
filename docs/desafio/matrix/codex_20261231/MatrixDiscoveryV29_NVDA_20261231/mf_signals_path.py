import numpy as np
from collections import defaultdict
import mf_signals_discover as V
EYE=np.eye(5)
BITS=np.array([[(i>>j)&1 for j in range(4)] for i in range(16)])
def label(r,h):
    x=np.asarray(r)
    ix=np.flatnonzero(abs(x)>=h)
    if not len(ix):return (0,0)
    k=ix[0];s=np.sign(x[k])
    return (int(1+2*(s<0)+(s*x[-1]<h)),k+1)
def select(rows):
    months=sorted(set(t for t,_ in rows))
    if len(months)<6:return 15
    y=np.array([np.mean([v for t,v in rows if t==m],axis=0) for m in months])
    avg=y.mean(0);j=avg.argmin()
    keep=avg<=avg[j]+y[:,j].std(ddof=1)/np.sqrt(len(y))
    return int(min(np.flatnonzero(keep),key=lambda i:(BITS[i].sum(),avg[i],i)))
def fit(rows):
    if len(rows)<100:return
    x,y=zip(*rows);x=np.array(x);y=EYE[list(y)]
    v=x.std(0);v[v<1e-9]=1
    return x,v,y,y.mean(0)
def predict(m,x):
    a,v,y,p=m
    out=np.tile(p,(16,1))
    if x is not None:
        d=((a-x)/v)**2
        dist=BITS@np.array([g.mean(1) for g in np.split(d,[6,12,20],axis=1)])
        idx=np.argsort(dist[1:],axis=1,kind='stable')[:,:30]
        out[1:]=(y[idx].sum(1)+10*p)/40
    return out
def payment(rows):
    if len(rows)<30:return
    z,y=zip(*rows);g=EYE[list(z)]
    return (g.T@np.array(y)+10*np.mean(y,0))/(g.sum(0)[:,None]+10)
def info(b,t,c):
    def vec(k):
        a=b.get(k,{})
        if t not in a or not all(t-i in a for i in (5,15,30)):return np.full(3,np.nan)
        return np.array([np.log(a[t][0]/a[t-5][0]),np.log(a[t][0]/a[t-15][0]),np.log(a[t-15][0]/a[t-30][0])])
    if c['x'] is None:return
    q=vec('QQQ');s=vec('SMH')
    u=c['x'][8:]
    x=np.r_[q,vec('SPY'),s-q,(vec('AMD')+vec('AVGO'))/2-s,vec('NVDA'),u[:5],u[8:12],c['x'][:7]]
    if np.isfinite(x).all():return x
class Research(V.Research):
    def __init__(self):
        super().__init__()
        self.past=[];self.accounts=[];self.all24=[];self.bad=0;self.valid=[];self.missing=0
    def refresh(self,q):
        super().refresh(q)
        self.past=[r for r in self.past if q-8<=r[0]<q]
        self.valid=[r for r in self.valid if q-8<=r[0]<q]
        self.best=select([(m,v) for _,m,v in self.valid])
        self.models24=[fit([(x,y) for _,x,y,z,_ in self.past if x is not None and (g==2 or z==g)]) for g in range(3)]
        groups=defaultdict(list)
        for _,_,y,_,a in self.past:
            for k,v in a:groups[k].append((y,v))
        self.pay={k:payment(a) for k,a in groups.items()}
    def begin(self,trial,day,t,origin,b,v,dl):
        super().begin(trial,day,t,origin,b,v,dl)
        w=self.window
        w['feat']=info(b,t,w['c'][0]);w['prob']=None
        r=np.log([b['NVDA'][i][0] for i in range(t-30,t+1)])
        w['bar']=np.sqrt(2)*np.linalg.norm(np.diff(r))
        w['choices24']=[None]*4;w['spec']=0
        if self.models24[2] is None:return
        a=predict(self.models24[2],w['feat'])
        sub=self.models24[w['reg']]
        sp=a[self.best]
        if sub is not None and w['feat'] is not None:
            sp=predict(sub,w['feat'])[self.best];w['spec']=1
        w['prob']=np.vstack([a,a[self.best],sp])
        w['choices24']=[self.pick24(w,j) for j in w['prob'][[0,15,16,17]]]
    def pick24(self,w,p):
        menu=[]
        for i,c in enumerate(w['c']):
            a=self.pay.get(c['group'])
            if a is not None:menu.extend((v,i,j) for j,v in enumerate(p@a))
        k=V.pick([v for v,i,j in menu])
        return None if k<0 else menu[k][1:]
    def finish(self,w,b):
        super().finish(w,b)
        day=w['day'];t=w['t'];a=b['NVDA'];p=w['prob'];truth=None
        if w['bar']>0 and all(t+j in a for j in range(1,61)):
            z=np.log(np.array([a[t+j][0] for j in range(1,61)])/w['spot'])
            y,m=label(z,w['bar'])
            self.past.append((self.q,w['feat'],y,w['reg'],[(c['group'],c['out'][:,0]) for c in w['c']]))
            if p is not None:
                truth=self.pick24(w,EYE[y])
                loss=((p-EYE[y])**2).sum(1)
                if w['feat'] is not None:self.valid.append((self.q,day//100,loss[:16]))
                self.all24.append((day,w['ok'],y,m,abs(z).max()*1e4,z[-1]*1e4,loss,p.argmax(1),self.best,w['spec'],int(w['feat'] is not None)))
        else:
            self.bad+=1
            if w['ok']:self.missing+=1
        if not w['ok']:return
        base=self.v23[-1][1]
        out=list(base[[0,1,2,3,5,6]])
        choices=w['choices24']+[truth]
        for c in choices:out.append(np.zeros(4) if c is None else w['c'][c[0]]['out'][c[1]])
        self.accounts.append((day,np.array(out),[int(c is not None) for c in choices]))

