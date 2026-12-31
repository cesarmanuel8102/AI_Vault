from collections import defaultdict,Counter
import numpy as np
from math import log
import mf_signals_model as L
import mf_signals_econ as E
import mf_signals_v3 as V
CLOCK=tuple(range(615,886,15))
PAIRS=('TSM','AVGO','AMD')
LEX=(('beat','surge','upgrade','record','rally','outperform','raises','jump'),('miss','cut','down','drop','lower','plunge','ban','restrict','risk','weak'),('gpu','chip','blackwell','hopper','data center','ai ','cuda'))
def nearest(m):return min(range(3),key=lambda i:(abs(m-L.SLOTS[i]),i))
def fire(b,m):
    c=[b[t][0] for t in range(m-15,m)]
    return (b[m][0]>max(c) or b[m][0]<min(c)) and sum(b[t][1] for t in range(m-4,m+1))>sum(b[t][1] for t in range(m-9,m-4))
def inputs(b,m,news,now,nf):
    if not nf[4]:return None
    if not all(all(t in b[s] for t in range(m-15,m+1)) for s in PAIRS):return None
    vals=[]
    for n in (5,15):
        r=(b['NVDA'][m][0]/b['NVDA'][m-n][0]-1)*1e4
        for s in PAIRS:
            a=(b[s][m][0]/b[s][m-n][0]-1)*1e4
            vals.extend((a,a-r))
    ns=[x for x in news if 900<=now-x[0]<=86400]
    return vals+[log(1+sum(x[j] for x in ns)) for j in (3,4,5)]
def fit(rows,q):
    v,st=V.train(rows,q)
    rows=[r for r in rows if r[1]==0 and q-8<=r[0]<q and r[7] is not None]
    fs={}
    for k in range(8):
        xx=[];yy=[]
        for r in rows:
            x=E.augment(r[4],r[6],k)
            if x is not None:xx.append(x+tuple(r[7]));yy.append(r[5][0])
        if len(xx)<100:continue
        x=np.array(xx);y=np.array(yy,float)
        mu=x.mean(0);sd=x.std(0);sd[sd<1e-9]=1.
        z=(x-mu)/sd
        w=np.linalg.solve(z.T@z+len(z)*.1*np.eye(z.shape[1]),z.T@y)
        fs[k]=(mu,sd,w,y.mean())
    return (v,fs),st+[len(rows)]
def forecast(models,x,ex,slot,features):
    v,f=models
    pred=V.predict(v,'NVDA',x,ex,slot)
    base,h,k=pred
    extra=base.copy()
    used=features is not None and k in f
    if used:
        u,sd,w,b=f[k]
        p=np.clip(((np.asarray(E.augment(x,ex,k)+tuple(features))-u)/sd)@w+b,0.,1.)
        extra[0]=.5*(p+L.curve(v[0],x)[0])
    return pred,(extra,h,k),used
def allow(j,fixed,trigger,offer,above):
    if offer is None:return 0
    i,conf,original,positive,cost=offer
    if not original:return 0
    if j==17 or (j<16 and j&4):
        if j!=17 and not trigger:return 0
    elif not fixed:return 0
    if i==4 and (j==16 or not positive or (j<16 and j&1 and not above)):return 0
    return i
def change(j):return int(j<16 and j&2>0)
def protect(j):return bool((j<16 and j&8) or j==18)
def extend(j):return bool((j<16 and j&8) or j==19)
def metrics(a,b,y):
    u=L.metrics(L.decode(a[0]),y)
    w=L.metrics(L.decode(b[0]),y)
    event=int(y[1]>=150)
    p,h=a[0][152],a[1][152]
    return np.array([1,y[0],y[2],event,u[0],u[1],w[0],w[1],u[2],u[3],u[4],(p-event)**2,(h-event)**2,int(p>h),int(p>h)*event])
class Trade:
    def __init__(self,j,i,t,money,fee,spread,legs,dt,cl):
        self.j=j;self.i=i;self.t=t;self.debit=money;self.fee=fee;self.spread=spread;self.dt=dt;self.legs=legs;self.cl=cl
        self.due=t+60;self.armed=False;self.ext=False;self.stop=False;self.prev=None
    def step(self,m,q):
        lag=m-self.t
        if lag<2 or not E.viable(self.i,1,q,False):return
        v,g,l=E.amount(self.i,1,q,False)
        net=round(v-self.debit-g-self.fee,8)
        strong=net+1.e-8>=.25*(self.debit+self.fee)
        if m>=self.due:return net,g,l
        if lag==54:self.prev=net
        if protect(self.j):
            if strong:self.armed=True
            if self.armed and net<=0:
                self.stop=True;self.due=m+1
                return
        if lag==59 and extend(self.j) and strong and self.prev is not None and net>self.prev and self.t+90<self.cl:
            self.ext=True;self.due=self.t+90
class Book:
    def __init__(self):
        self.live={};self.bal=np.full(20,10000.);self.high=self.bal.copy()
        self.r=np.zeros((20,36));self.by=np.zeros((20,3,3))
        self.month=defaultdict(lambda:np.zeros((20,3)))
        self.days=defaultdict(lambda:np.zeros((20,2)))
        self.sel=np.zeros((20,9));self.entered=defaultdict(list)
    def signal(self,j,i):
        z=self.r[j];z[0]+=1
        if j in self.live:z[1]+=1;return False
        return True
    def enter(self,j,i,q,dt,t,legs,cl):
        z=self.r[j]
        assert j not in self.live
        if not E.viable(i,1,q):z[2]+=1;return
        a,f,h=E.amount(i,1,q,True)
        if a<=0 or a+f>min(1000,self.bal[j]):z[3]+=1;return
        self.live[j]=Trade(j,i,t,a,f,h,legs,dt,cl)
        self.entered[dt,t].append((j,i))
    def score(self,dt,t,ps,y):
        for j,i in self.entered.pop((dt,t),[]):
            p=ps[change(j)][0]
            ev=int(y[1]>=150)
            self.sel[j]+=[1,*L.metrics(L.decode(p),y)[:5],ev,(p[152]-ev)**2,int(i==4)*ev]
    def close(self,j,m,q):
        u=self.live[j];v=u.step(m,q)
        if v is None:return
        z=self.r[j];net,g,l=v;f=g+u.fee;h=l+u.spread
        stress=net-f-h
        self.bal[j]+=net;self.high[j]=max(self.high[j],self.bal[j])
        z[4:14]+=[1,net,stress,int(net>0),u.debit+u.fee,f,h,int(m>u.due),m-u.due,int(net<0)]
        z[14]=max(z[14],1-self.bal[j]/self.high[j])
        if net<z[15]:z[15:19]=[net,u.dt,u.t,u.i]
        z[19]=max(z[19],net);z[20]=min(z[20],stress)
        z[21:30]+=[u.armed,u.stop,u.ext,u.stop and net<0,net if u.stop else 0,net if u.ext else 0,m-u.t,m<u.t+60,m>u.t+60]
        self.month[u.dt//100][j]+=[1,net,stress]
        self.days[u.dt][j]+=[net,stress]
        self.by[j,{1:0,2:1,4:2}[u.i]]+=[1,net,stress]
        del self.live[j]
    def stats(self):
        assert not self.live
        d=np.array(list(self.days.values()))
        for j,z in enumerate(self.r):
            assert z[0]==sum(z[1:5]) and abs(self.bal[j]-10000-z[5])<1e-5
            z[30:36]=[d[:,j,0].max(),d[:,j,0].min(),d[:,j,1].max(),np.sort(d[:,j,0])[-3:].sum(),np.sort(d[:,j,1])[-3:].sum(),self.sel[j,0]]
        return d
