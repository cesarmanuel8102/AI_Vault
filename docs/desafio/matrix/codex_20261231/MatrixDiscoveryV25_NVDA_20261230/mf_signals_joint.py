import numpy as np
from math import log,sqrt,erf,pi,exp
from collections import defaultdict
import mf_signals_econ as E
import mf_signals_v7 as H
from mf_signals_pattern import first

F=['put','doble','interior','exterior','log_minutos','apertura','mediodia']
D=['r5','r15','RV15','VWAP','vol_firmado','QQQ','SMH_QQQ','pares_SMH','ancho','presion','prima_spot','distancia','cambio5','caida','reloj']
nf=len(F);nd=len(D);N=nf+1+nd
GROUPS={'propio':[0,1,2,3,4],'mercado':[5],'sector':[6,7],'micro':[8,9]}
MODE=['M','A','X','R','propio','sinMercado','sinSector','sinMicro']
TASK=['I','E','S','NVDA','Prima']
def design(x,k):
    if k==0:return x[:,:0]
    d=x[:,nf+1:]
    if k==4:return d[:,0:5]
    if k>=5:d=np.delete(d,list(GROUPS.values())[k-4],axis=1)
    a=[x[:,:nf+1],d]
    if k>=2:a.append((x[:,:nf,None]*d[:,None,:]).reshape(len(x),-1))
    if k>=3:a.append(x[:,nf:nf+1]*d)
    return np.column_stack(a)
def fit(history,q):
    ar=[a for t,a in history if q-8<=t<q and a]
    if len(ar)<100:return
    x,y,w=zip(*[(x,y,1/(len(ar)*len(a))) for a in ar for x,y in a])
    x=np.asarray(x);y=np.array(y);w=np.array(w)
    mu=w@x;sd=np.sqrt(w@((x-mu)**2));sd[sd<1e-9]=1
    u=(x-mu)/sd
    avg=w@y
    params=[]
    for k in range(len(MODE)):
        z=design(u,k)
        m=w@z;z=z-m
        v=np.sqrt(w@(z*z));v[v<1e-9]=1
        z=z/v
        b=np.linalg.solve((z.T*w)@z+.1*np.eye(len(m)),z.T@(w*(y-avg)))/v if len(m) else np.zeros(0)
        assert np.isfinite(b).all()
        params.append((b,avg-m@b))
    return mu,sd,params,len(ar)
def estimate(model,x):
    if model is None or x is None:return np.full(len(MODE),np.nan)
    mu,sd,p,_=model
    u=((x-mu)/sd)[None,:]
    return np.array([(design(u,k)[0]@b)+a for k,(b,a) in enumerate(p)])
def weights(model):
    mu,sd,p,n=model
    b=p[3][0]
    slopes=b[nf+1:nf+1+nd]
    fixed=b[nf+1+nd:-nd].reshape(nf,nd)
    return np.array([slopes+b[-nd:]*(k-mu[nf])/sd[nf] for k in (0,1)]),fixed
def choose(scores):
    return int(np.argmax(np.where(np.isfinite(scores),scores,-np.inf)))
def quote(keys,q):
    if not all(E.good(q.get(k),1,False) for k in keys):return
    a,b=(round(sum(q[k][i]*100 for k in keys),2) for i in (1,0))
    return b,a,a+len(keys)<=1000 and all(E.good(q[k]) for k in keys)
def trade(p,i,t,f):
    if i not in p or not p[i][2]:return (0.,0.,0.,0)
    u=next(h for h in range(t,max(p)+1) if h in p)
    cost=p[i][1]
    net=round(p[u][0]-cost-2*f,2)
    return (net,round(net-2*f-.5*(cost-p[i][0]+p[u][1]-p[u][0]),3),cost,u)
def scenario(r,m):
    w=np.diff(np.log([r[i][0] for i in range(m-30,m+1)]))
    return int(w[-15:]@w[-15:]>w[:15]@w[:15])
def exposure(s,keys,K,q):
    delta=gamma=0
    for k in keys:
        sign=1 if k in ('c','C','I','U') else -1
        v=E.varfit(s,K[k],sign,E.mid(q[k]))
        if v is None:return None
        z=log(s/K[k])/v+v/2
        delta+=.5*sign*(1+erf(sign*z/sqrt(2)))
        gamma+=exp(-z*z/2)/(sqrt(2*pi)*s*v)
    return abs(s*delta),gamma*.005*s*s
def factors(w,c,b,j,q):
    t=w['t'];m=t+j;r=b['NVDA'];keys=c['keys'];ty=w['ty']
    if not all(h in r for h in range(m-15,m+1)):return
    def ret(k):
        z=b[k]
        if m-5 not in z or m not in z:return np.nan
        return 1e4*log(z[m][0]/z[m-5][0])
    prices=np.array([r[i][0] for i in range(m-15,m+1)])
    s=prices[-1];v=np.array([r[i][1] for i in range(m-14,m+1)])
    h=1e4*np.diff(np.log(prices))
    if not v.sum():return
    ask=c['p'][j][1];bid=c['p'][j][0];mid=.5*(ask+bid)
    sp=ret('SMH');mk=ret('QQQ')
    pressure=np.mean([(q[k][2]-q[k][3])/(q[k][2]+q[k][3]) for k in keys])
    prev=.5*sum(c['p'][j-5][:2]) if j else mid
    width=(ask-bid)/mid
    dist=(s-np.mean([w['K'][k] for k in keys]))/s
    rev=0 if not j else (max(z[0] for u,z in c['p'].items() if 6<=u<=j)-bid)/mid
    x=np.array([ty==2,ty==4,c['code']==1 and ty!=4,c['code']>0 and (ty==4 or c['code']==2),log(w['mins']),t==615,t==735,w['reg'],
        h[-5:].sum(),h.sum(),np.linalg.norm(h),1e4*log(s*v.sum()/(v@prices[1:])),np.sign(h)@v/v.sum(),mk,sp-mk,.5*(ret('AMD')+ret('AVGO'))-sp,width,pressure,mid/(100*s),dist,mid/prev-1,rev,j],float)
    if np.isfinite(x).all():return x

# Per-policy row: net, stress, premium, lag, switched, chosen_1, early_exit, delta, gamma, exposure_valid, availability
POL=[(-1,0),(-1,1)]+[(k,b) for k in range(4) for b in range(1,8)]
class Research:
    def __init__(self):
        self.window=None;self.history=[[] for _ in TASK];self.led=[];self.Eval=[]
        self.fits=[];self.count=defaultdict(int);self.id=[]
    def refresh(self,q):
        self.q=q
        self.models=[]
        for k,ar in enumerate(self.history):
            ar[:]=[(a,r) for a,r in ar if q-8<=a<q]
            f=fit(ar,q);self.models.append(f)
            if f:self.fits.append((k,q,f[3],*weights(f)))
    def endday(self,b):
        if self.window:
            assert not self.window['ok']
            self.count['unresolvedBroad']+=1;self.window=None
    def begin(self,trial,day,t,origin,b):
        if self.window:self.endday(b)
        tr,r,keys,legs,K,mins,end=trial.scan
        ty=tr[3];assert tuple(keys)==H.LEG[ty][0]
        z=dict(day=day,t=t,ty=ty,mins=mins,K=K,legs=origin[3],ok=trial.group==0,c=[],reg=scenario(b['NVDA'],t),spot=b['NVDA'][t][0])
        q=origin[4];self.window=z
        self.count['broad']+=1
        for code,ks in enumerate(H.LEG[ty]):
            cur=quote(ks,q)
            if not cur or not cur[2]:continue
            c=dict(keys=ks,code=code,p={0:cur},j=None,exitx=None,exp=exposure(z['spot'],ks,K,q))
            c['x']=factors(z,c,b,0,q)
            z['c'].append(c)
        assert z['c'] and z['c'][0]['code']==0
        if z['ok']:
            self.count['admitted']+=1;self.count['choices']+=len(z['c'])
        # Freeze selection and entry decisions at signal time.
        pred=[estimate(self.models[0],c['x']) for c in z['c']]
        pred[0]=np.zeros(len(MODE))
        z['choices']=[choose([a[k] for a in pred]) for k in range(4)]
        for c in z['c']:c['entry']=estimate(self.models[1],c['x'])
    def step(self,m,b,quotes):
        w=self.window;j=m-w['t']
        if j<=0:return
        q=quotes(w['legs']);ready=True
        for c in w['c']:
            p=c['p'];a=quote(c['keys'],q)
            if a:
                p[j]=a
                if c['j'] is None and 16<=j<=58 and j-5 in p and a[0]<p[j-5][0] and sum(a[:2])<sum(p[j-5][:2])-1e-7:
                    c['j']=j;c['exitx']=factors(w,c,b,j,q)
                    c['leave']=estimate(self.models[2],c['exitx'])
            if j>=60 and not any(h>=60 for h in p) and any(i in p and p[i][2] for i in range(1,7)):
                ready=False
        if j<60 or not ready:return
        self.window=None
        self.finish(w,b)
    def finish(self,w,b):
        day,t,ty=w['day'],w['t'],w['ty'];cs=w['c'];ref=cs[0]
        rows=[[] for _ in TASK]
        def collect(k,x,y):
            if x is not None and np.isfinite(y):rows[k].append((x,y))
        for a,c in enumerate(cs):
            p=c['p'];f=len(c['keys']);x=c['x']
            one=trade(p,1,60,f);six=trade(p,6,60,f)
            c['both']=(1 if one[2] else 0)+(2 if six[2] else 0)
            c['y']=six[0]
            if a:collect(0,x,six[0]-ref['y'])
            collect(1,x,one[0]-six[0])
            if c['j'] and c['both']:
                i=6 if six[2] else 1
                collect(2,c['exitx'],round(trade(p,i,c['j']+1,f)[0]-trade(p,i,60,f)[0],2))
        if t+60 in b['NVDA']:collect(3,ref['x'],1e4*log(b['NVDA'][t+60][0]/w['spot']))
        collect(4,ref['x'],ref['y'])
        for k,r in enumerate(rows):
            if not r:continue
            self.history[k].append((self.q,r))
            if self.models[k]:
                for x,y in r:
                    self.Eval.append((day,k,w['ok'],w['reg'],1/len(r),y,estimate(self.models[k],x)))
        if not w['ok']:return
        p=ref['p'];u=next((h for h in p if h>=60),None)
        def px(h):
            b,a=p[h][:2]
            return [int(round(100*a)),int(round(100*(a-b)))]
        self.id.append([day,t,ty,[px(i) if i in p and p[i][2] else None for i in (1,6)],None if not ref['both'] else [u,int(round(p[u][0]*100)),px(u)[1]]])
        result=[]
        for k,mask in POL:
            a=w['choices'][k] if k>=0 and mask&1 else 0;c=cs[a]
            i=1 if (k<0 and mask) or (k>=0 and mask&2 and c['entry'][k]>0) else 6
            goal=c['j']+1 if k>=0 and mask&4 and c['j'] and c['leave'][k]>0 else 60
            net,stress,paid,lag=trade(c['p'],i,goal,len(c['keys']))
            ex=c['exp'] if paid else None
            result.append([net,stress,paid,lag,int(a>0),int(i==1),int(0<lag<60),*(ex or [0.,0.]),int(ex is not None),c['both']])
        self.led.append((day,w['reg'],result))

