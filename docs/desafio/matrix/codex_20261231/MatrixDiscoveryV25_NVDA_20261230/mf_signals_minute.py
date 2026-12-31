import numpy as np
from collections import defaultdict
import mf_signals_path as P
import mf_signals_joint as J

def alive(r,h):
    return next((i for i in range(1,6) if i not in r or abs(r[i])>=h),6)
def mix(p,u,a,b):
    return np.array([1-p,p*u*a,p*u*(1-a),p*(1-u)*b,p*(1-u)*(1-b)])
def ap(y,s,w):
    i=np.argsort(-s)
    den=w[i].cumsum();num=(y[i]*w[i]).cumsum()
    j=np.r_[np.diff(s[i])!=0,True]
    return (np.diff(np.r_[0,num[j]])@(num[j]/den[j]))/num[-1] if num[-1] else None
def sigmoid(a):return 1/(1+np.exp(-np.clip(a,-35,35)))
def solve(a,y,w):
    if min(y.sum(),len(y)-y.sum())<20:return
    x=np.c_[np.ones(len(y)),a];v=np.zeros(x.shape[1])
    reg=.1*np.eye(len(v));reg[0,0]=0
    w=w/w.sum()
    for _ in range(10):
        p=sigmoid(x@v)
        step=np.linalg.solve(x.T@((w*p*(1-p))[:,None]*x)+reg,x.T@(w*(p-y))+reg@v)
        v-=step
        if abs(step).max()<1e-8:break
    return v
def features(w,b,j,q):
    m=w['t']+j;r=b['NVDA']
    if not all(i in r for i in range(m-30,m+1)):return
    z=np.array([r[i][:2] for i in range(m-30,m+1)],float)
    s,v=z.T
    if min(s)<=0 or v[-15:].sum()<=0:return
    x=np.log(s);d=np.log(s[-1]/w['spot'])/max(w['bar'],1e-9)
    def ret(k):
        a=b.get(k,{})
        if m in a and m-5 in a and a[m-5][0]>0 and a[m][0]>0:return np.log(a[m][0]/a[m-5][0])
        return np.nan
    keys=w['c'][0]['keys'];a=J.quote(keys,q)
    if a is None:return
    u=np.mean([(q[k][2]-q[k][3])/max(1,q[k][2]+q[k][3]) for k in keys])
    f=np.array([x[-1]-x[-6],x[-1]-x[-16],x[-16]-x[0],np.linalg.norm(np.diff(x[-16:])),
        v[-5:].sum()/v[-15:].sum(),s[-1]/np.average(s[-15:],weights=v[-15:])-1,d,abs(d),
        ret('QQQ'),ret('SMH'),(a[1]-a[0])/a[1],u,w['ty']==2,w['ty']==4,w['ok'],j/5],float)
    if np.isfinite(f).all():return f
def designs(z):
    return [np.concatenate([z[...,:8],z[...,-2:]],axis=-1),z,np.concatenate([z,z[...,:-1]*z[...,-1:]],axis=-1)]
def fit(history,q):
    h=[r for r in history if q-8<=r[0]<q]
    if len(h)<100:return
    counts=np.zeros((6,2,5));groups=defaultdict(list);rows=[]
    for _,ok,y,obs,pay in h:
        usable=sum(x is not None for x in obs)
        for j,x in enumerate(obs):
            counts[j,int(ok),y]+=1
            if x is not None:rows.append((x,y,1/usable))
            for g,u in pay.items():
                if u[j] is not None:groups[g,j].append((y,[u[j]]))
    if sum(any(x is not None for x in r[3]) for r in h)<100:return
    x,y,w=map(np.array,zip(*rows))
    mu=np.average(x,axis=0,weights=w);sd=np.sqrt(np.average((x-mu)**2,axis=0,weights=w));sd[sd<1e-9]=1
    cond=[(y>=0,y>0),(y>0,y<=2),((y==1)|(y==2),y==1),(y>=3,y==3)]
    models=[]
    for a in designs((x-mu)/sd):
        models.append([solve(a[i],t[i].astype(float),w[i]) if min(sum(t[i]*w[i]),sum((~t[i])*w[i]))>=20 else None for i,t in cond])
    return counts,mu,sd,models,{k:P.payment(v)[:,0] for k,v in groups.items() if len(v)>=30}
def predict(model,ok,j,x):
    counts,mu,sd,models,pay=model
    c=counts[j];u=c.sum(0)
    if not u.sum():u=counts[0].sum(0)
    v=c[int(ok)]+30*u/u.sum();v/=v.sum()
    def frac(a,b):return a/b if b else .5
    prior=[v[1:].sum(),frac(v[1:3].sum(),v[1:].sum()),frac(v[1],v[1:3].sum()),frac(v[3],v[3:].sum())]
    result=[v];coef=None
    if x is None:return np.tile(v,(4,1)),coef
    z=(x-mu)/sd
    for a,mod in zip(designs(z),models):
        result.append(mix(*[p if beta is None else sigmoid(beta[0]+a@beta[1:]) for p,beta in zip(prior,mod)]))
    beta=models[-1][0]
    if beta is not None:coef=beta[1:16]+beta[17:]*z[-1]
    return np.array(result),coef
class Research(P.Research):
    def __init__(self):
        super().__init__()
        self.hist25=[];self.records=[];self.audit=[];self.scores=[];self.weights=[]
    def refresh(self,q):
        super().refresh(q)
        self.hist25=[r for r in self.hist25 if q-8<=r[0]<q]
        self.m25=fit(self.hist25,q)
    def begin(self,trial,day,t,origin,b,v,dl):
        super().begin(trial,day,t,origin,b,v,dl)
        w=self.window;w.update(obs=[],dec=[None]*6,fore=[])
        self.observe(w,b,0,origin[4])
    def observe(self,w,b,j,q):
        x=features(w,b,j,q);w['obs'].append(x)
        if self.m25 is None:return
        a,coef=predict(self.m25,w['ok'],j,x)
        w['fore'].append((a,coef))
        for k,i in enumerate([0,1,2,3,3,3]):
            if w['dec'][k] is not None or (k==4 and j!=0) or (k==5 and j!=5):continue
            menu=[(a[i]@self.m25[-1][c['group'],j],l) for l,c in enumerate(w['c']) if (c['group'],j) in self.m25[-1]]
            u=P.V.pick([s for s,l in menu])
            if u>=0:w['dec'][k]=(menu[u][1],j)
    def step(self,m,b,quotes):
        w=self.window;j=m-w['t']
        if 1<=j<=5 and len(w['obs'])==j and m in b['NVDA'] and w['bar']>0 and abs(np.log(b['NVDA'][m][0]/w['spot']))<w['bar']:
            q=quotes(w['legs']);self.observe(w,b,j,q)
            return super().step(m,b,lambda _:q)
        super().step(m,b,quotes)
    def finish(self,w,b):
        super().finish(w,b)
        ok=w['ok'];d=w['day'];t=w['t'];a=b['NVDA'];cs=w['c'];c=cs[0];u=c['p'][0]
        def result(c,j):
            p=c['p']
            if j+1 in p and p[j+1][2] and max(p)<60:return None
            return J.trade(p,j+1,60,len(c['keys']))
        def out(h):
            if h is None:return (0,0,0,0)
            v=result(cs[h[0]],h[1]);assert v is not None
            return v
        base=[result(c,5),self.accounts[-1][1][9] if ok else (0,0,0,0)]
        self.records.append((d,int(ok),np.array(base+[out(h) for h in w['dec']]),[-1 if h is None else h[1] for h in w['dec']]))
        if w['bar']<=0 or not all(t+j in a for j in range(1,61)):return
        z=np.log(np.array([a[t+j][0] for j in range(1,61)])/w['spot'])
        y,m=P.label(z,w['bar'])
        assert len(w['obs'])==min(6,m or 6)
        self.audit.append((self.q,t,w['ty'],w['reg'],int(ok),int(y>0),abs(z).max()*1e4,m,(abs(z)>=w['bar']).sum(),u[1],u[1]-u[0],result(c,0)[0],result(c,5)[0],int(result(c,0)[2]>0),int(result(c,5)[2]>0)))
        for j,(p,coef) in enumerate(w['fore']):
            self.scores.append((d,int(ok),j,1/len(w['obs']),y,1-p[:,0],int(w['obs'][j] is not None)))
            if coef is not None:self.weights.append((j,coef))
        def net(v):return None if v is None else v[0]
        self.hist25.append((self.q,ok,y,w['obs'],{c['group']:[net(result(c,j)) for j in range(len(w['obs']))] for c in cs}))

