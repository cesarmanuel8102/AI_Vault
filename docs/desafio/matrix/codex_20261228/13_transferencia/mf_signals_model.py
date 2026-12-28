import numpy as np
import math

def features(b,k,q):
    bid,ask,volume=q
    x=b['x']
    gap=b['gap']/b['vol']
    trend=b['trend']
    return [float(k=='ITM'),b['d'],math.log(ask),1-bid/ask,math.log1p(volume),float(b['group']=='F'),b['vol'],x,gap,trend,x*trend,x*gap]

def fit(x,y):
    xm=x.mean(0)
    ym=y.mean(0)
    z=x-xm
    beta=np.linalg.solve(z.T@z+20*np.eye(z.shape[1]),z.T@(y-ym))
    return (beta,ym-xm@beta)

def train(rows,mode,key=None,cls=None):
    a=[r for r in rows if r[0]!=key and r[1]!=cls]
    n=len(a)
    if n<20:return None
    m=5 if mode=='EV' else 12
    x=np.array([r[2][:m] for r in a],float)
    y=np.array([[r[3]>0,r[3]<=-0.5*r[5]] for r in a],float)
    pos=y[:,0]>0
    if not pos.any() or pos.all():return None
    g=np.array([r[4]/r[5] for r in a])
    mean=x.mean(0)
    scale=x.std(0)
    scale[scale<1e-8]=1
    z=(x-mean)/scale
    return n,mean,scale,fit(z,y),fit(z[pos],g[pos]),fit(z[~pos],g[~pos]),y.mean(0)

def estimate(fitobj,x,q):
    if fitobj is None:return None
    n,mu,sd,pr,w,l,prior=fitobj
    z=(np.array(x[:len(mu)])-mu)/sd
    p,t=np.clip(z@pr[0]+pr[1],0,1)
    good=z@w[0]+w[1]
    bad=z@l[0]+l[1]
    gross=q[1]*(p*good+(1-p)*bad)
    return [int(n),float(gross-q[1]+q[0]-2),float(p),float(t),float(prior[0]),float(prior[1])]

class Trial:
    def __init__(self,mode):
        self.mode=mode
        self.cache={}
        self.rows=[]
        self.stop=0
    def freeze(self,per):
        assert all(r[-1]<per for r in self.rows)
        self.stop=len(self.rows)
        self.cache={}
        self.per=per
    def forecast(self,b,k,q,across=False):
        key=b['k'] if self.mode=='EXT' and not across else None
        cls=b['group'] if across else None
        if (key,cls) not in self.cache:
            self.cache[key,cls]=train(self.rows[:self.stop],self.mode,key,cls)
        return estimate(self.cache[key,cls],features(b,k,q),q)
    def keep(self,y):
        return y is not None and y[1]>1.e-8 and (self.mode not in ('COL','EXT') or y[3]<=y[5])
    def add(self,b,k,q,h,e):
        net=e[1]-h[1]-2
        gross=(e[1]+e[2]-h[1]-h[0])/2
        self.rows.append((b['k'],b['group'],features(b,k,q),net,gross,q[1],self.per))
        return net
def compact(y):
    if not y:return '-'
    return ':'.join(str(round(v,6)) for v in y)
