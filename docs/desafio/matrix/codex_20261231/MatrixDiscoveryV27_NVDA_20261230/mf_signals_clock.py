import numpy as np
from collections import defaultdict
import mf_signals_minute as M
import mf_signals_joint as J
P=M.P

def choose(values):
    if not values or None in values:return 0
    v=max(values)
    return values.index(v) if values.count(v)==1 else 0
def ahead(now,later):return now>0 and now>later
def veto(start,now,prior):return now<start and max(now,prior)<0
def state(p,b,t,j,ty,spot):
    if j not in p or j-5 not in p or t+j not in b or t+j-5 not in b:return
    u,v=p[j],p[j-5]
    db=u[0]-v[0];dm=(sum(u[:2])-sum(v[:2]))/2
    if max(db,dm)>=0:return
    x,y=np.log(b[t+j][0]/spot),np.log(b[t+j-5][0]/spot)
    dz=(x-y if ty==1 else y-x if ty==2 else abs(x)-abs(y))
    if dz<0:return [j,db,dm,dz]
def design(x):return np.concatenate([x,x[...,1:]*x[...,:1]],axis=-1)
def train(h,q):
    r=[(x,y) for i,x,y in h if q-8<=i<q]
    if len(r)<100:return
    x,y=map(np.concatenate,zip(*r))
    w=np.concatenate([np.full(len(v),1/len(v)/len(r)) for v,_ in r])
    a=w@x;sd=np.sqrt(w@((x-a)**2));sd[sd<1e-9]=1
    z=design((x-a)/sd)
    z=np.c_[np.ones(len(z)),z]
    reg=np.eye(z.shape[1])*.1;reg[0,0]=0
    return a,sd,np.linalg.solve((z.T*w)@z+reg,z.T@(w*y))
def adverse(model,x):
    if model is None:return False
    a,sd,b=model
    return b[0]+design((np.array(x)-a)/sd)@b[1:]<0
def plan(w,pay):
    c=w['c'];fore=w['fore']
    def table(i,j):return pay.get((c[i]['group'],j))
    def usable(j):return len(fore)>j and w['obs'][j] is not None
    alt=0
    if usable(0):
        alt=choose([None if table(i,0) is None else fore[0][0][3]@table(i,0)[:,1] for i in range(len(c))])
    decisions=[]
    for mask in range(8):
        i=alt if mask&1 else 0
        j=5
        if mask&2:
            for k in range(5):
                a=table(i,k)
                if usable(k) and a is not None and ahead(*(fore[k][0][3]@a)):
                    j=k;break
        block=False
        if mask&4 and usable(0) and usable(j) and table(i,j) is not None:
            v=table(i,j)[:,0]
            block=veto(fore[0][0][3]@v,fore[j][0][3]@v,fore[j][0][0]@v)
        decisions.append((i,j+1,int(block)))
    return decisions
class Research(M.Research):
    def __init__(self):
        super().__init__()
        self.rows26=[];self.early=[];self.exitdata=[];self.hist26=[]
    def refresh(self,q):
        super().refresh(q)
        self.exitdata=[v for v in self.exitdata if q-8<=v[0]<q]
        self.ridge=train(self.exitdata,q)
        self.hist26=[v for v in self.hist26 if q-8<=v[0]<q]
        g=defaultdict(list)
        for _,key,n,y,returns in self.hist26:
            for j in range(n):g[key,j].append((y,[returns[j],returns[5]]))
        self.pay26={k:P.payment(a) for k,a in g.items() if len(a)>=30}
    def finish(self,w,b):
        decisions=plan(w,self.pay26) if w['ok'] else []
        super().finish(w,b)
        s=b['NVDA'];t=w['t'];ty=w['ty'];cs=w['c']
        valid=w['bar']>0 and all(t+j in s for j in range(1,61))
        if valid:y=self.hist25[-1][2]
        xy=[];stops=[]
        for c in cs:
            p=c['p'];f=len(c['keys'])
            signal=plain=60
            if max(p)>=60:
                last=p[min(i for i in p if i>=60)][0]
                for j in range(11,59):
                    x=state(p,s,t,j,ty,w['spot'])
                    if x is None:continue
                    plain=min(plain,j+1)
                    if signal==60 and adverse(self.ridge,x):signal=j+1
                    bid=p[next(i for i in range(j+1,max(p)+1) if i in p)][0]
                    xy.append((x,last-bid))
            if valid:
                self.hist26.append((self.q,c['group'],len(w['obs']),y,[J.trade(p,j,60,f)[0] for j in range(1,7)]))
            stops.append((signal,plain))
        if xy:
            x,y=map(np.asarray,zip(*xy));self.exitdata.append((self.q,x,y))
        if not w['ok']:return
        a=[];meta=[]
        for mask in range(20):
            if mask in (16,17,19):
                a.append(self.records[-1][2][1 if mask==16 else 5] if mask!=19 else np.zeros(4))
                meta.append([0]*7);continue
            i,e,blocked=decisions[0 if mask==18 else mask%8]
            c=cs[i];p=c['p']
            h=stops[i][1] if mask==18 else stops[i][0] if mask&8 else 60
            trade=J.trade(p,e,h,len(c['keys'])) if not blocked else (0,0,0,0)
            a.append(trade)
            ex=c['exp']
            meta.append([int(i!=0),e,blocked,int(h<60 and trade[2]>0),*(ex if ex is not None and trade[2]>0 else (0,0)),int(ex is None and trade[2]>0)])
        assert np.allclose(a[0],self.records[-1][2][0])
        self.rows26.append((w['day'],np.array(a),np.array(meta)))

