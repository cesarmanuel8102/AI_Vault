import numpy as np
from collections import defaultdict,deque
from math import log,sqrt
import mf_signals_motion as M
C=M.C
P=M.P
E=M.E
ORDER=[0,2,8,10,1,3,9,11,4,6,12,14,5,7,13,15,18,19,20]
def orient(x,ty):return x if ty==1 else -x if ty==2 else abs(x)
def leads(b,m,ty,rev=False):
    u=m if rev else m-5
    keys=('QQQ','SMH','AMD','AVGO')
    if not all(j in b.get(k,{}) for k in keys for j in range(u-5,u+1)):return
    q,h,a,v=[log(b[k][u][0]/b[k][u-5][0]) for k in keys]
    return [orient(z,ty) for z in [q,h-q,a-h,v-h]]
def volume(a,m,ty,h):
    if len(h)!=20 or not all(i in a for i in range(m-10,m+1)):return
    med=np.median(h);v=np.array([a[i][1] for i in range(m-9,m+1)],float)
    lo=v[:5].sum();hi=v[5:].sum()
    if min(med,lo,hi)<=0:return
    d=np.diff(np.log([a[i][0] for i in range(m-5,m+1)]))
    eff=abs(d.sum())/max(1e-10,abs(d).sum())
    return [log(hi/med),log(hi/lo),log(hi/med)*(1-eff),orient(np.sign(d)@v[5:]/hi,ty)-orient(d.sum()/max(np.linalg.norm(d),1e-10),ty)]
def flow(a,m,ty,keys,q,old):
    def imbalance(z):
        return np.mean([(z[k][2]-z[k][3])/(z[k][2]+z[k][3]) for k in keys])
    if not all(E.good(z.get(k),1,False) for z in (old,q) for k in keys) or not all(i in a for i in range(m-4,m+1)):return
    v=np.array([a[i][:3] for i in range(m-4,m+1)])
    if v[:,1].sum()<=0:return
    return [imbalance(q),imbalance(q)-imbalance(old),orient(np.sign(v[:,0]-v[:,2])@v[:,1]/v[:,1].sum(),ty)]
def ivs(keys,s,K,q,mins):
    values=[]
    if mins<=0:return
    for k in keys:
        if k not in K or not E.good(q.get(k),1,False):return
        v=E.varfit(s,K[k],1 if k.lower()=='c' else -1,E.mid(q[k]))
        if v is None:return
        values.append(v*sqrt(252*390/mins))
    return values
def shape(v):return np.array([v[2]-v[3],(v[2]+v[3]-v[0]-v[1])/2])
def fit(x,y):
    if len(y)<100:return
    m=x.mean(0);s=x.std(0);s[s<1e-9]=1
    z=(x-m)/s
    return m,s,y.mean(),np.linalg.solve(z.T@z+np.eye(len(m))*.1*len(y),z.T@(y-y.mean()))
def predict(model,x):
    m,s,a,b=model
    return a+((np.asarray(x)-m)/s)@b
def vector(blocks,k):
    cols=([7,5] if k==18 else [0,3,6]+([8] if k==20 else []) if k>=19 else [0]+[j+1 for j in range(4) if k&(1<<j)])
    if all(blocks[i] is not None for i in cols):return sum([blocks[i] for i in cols],[])
class Research(M.Research):
    def __init__(self):
        super().__init__();self.volhist=defaultdict(lambda:deque(maxlen=20))
        self.training=[];self.rows29=[];self.audit29=[];self.extra29={};self.oi29=defaultdict(int)
    def roll(self,b):
        for t in (615,735,855):
            for m in range(t,t+6):
                self.volhist[m].append(sum(b[i][1] for i in range(m-4,m+1)) if all(i in b for i in range(m-4,m+1)) else np.nan)
    def refresh(self,q):
        super().refresh(q)
        self.training=[r for r in self.training if q-8<=r[0]<q];self.mods29={}
        for k in ORDER:
            rows=[(v,y) for _,a,y in self.training if (v:=vector(a,k)) is not None]
            if len(rows)>=100:self.mods29[k]=fit(*map(np.array,zip(*rows)))
    def begin(self,trial,day,t,origin,b,v,dl):
        super().begin(trial,day,t,origin,b,v,dl)
        w=self.window;w['q0']=origin[4]
        z=getattr(trial,'early',{}).get((day,t-1),{})
        w['qprev']={k:z.get(sym) for k,sym in w['legs'].items()}
    def inputs(self,w,b,j):
        ty=w['ty'];a=b['NVDA'];m=w['t']+j
        q=w['legs27'].get(j,{}) if j else w['q0']
        prev=w['legs27'].get(j-1,{}) if j>1 else w['q0'] if j else w['qprev']
        k=w['c'][0]['keys'];quote=M.J.quote(k,q)
        core=rev=None
        if quote and all(i in a for i in range(m-5,m+1)):
            core=[orient(log(a[m][0]/a[m-5][0]),ty),int(ty==2),int(ty==4),j,int(w['t']==615),int(w['t']==735),w['reg'],int(w['ok']),quote[1],quote[1]-quote[0]]
            if all(i in a for i in range(m-10,m-4)):rev=[orient(log(a[m-5][0]/a[m-10][0]),ty)]+core[1:]
        lead=leads(b,m,ty)
        history=self.volhist.get(m,[])
        vol=volume(a,m,ty,history) if np.isfinite(list(history)).all() else None
        pressure=flow(a,m,ty,k,q,w['q0'])
        surf=term=oi=None
        if m in a and m-1 in a:
            v=ivs('cpCP',a[m][0],w['K'],q,w['mins']-j)
            u=ivs('cpCP',a[m-1][0],w['K'],prev,w['mins']-j+1)
            if v and u:
                surf=list(shape(v))+list(shape(v)-shape(u))
                if m in self.extra29:
                    K,z,mins,hh=self.extra29[m]
                    far=ivs('cp',a[m][0],K,z,mins)
                    if far:term=[np.mean(far)-np.mean(v[:2])]
                    if hh is not None:oi=[hh]
        return [core,pressure,lead,surf,vol,leads(b,m,ty,True),term,rev,oi]
    def finish(self,w,b):
        _,e,block=C.plan(w,self.pay26)[6]
        features=self.inputs(w,b,e-1)
        super().finish(w,b)
        p=w['c'][0]['p'];s=b['NVDA']
        h=60
        for j in range(11,59):
            x=C.state(p,s,w['t'],j,w['ty'],w['spot'])
            if x is not None and C.adverse(self.ridge,x):h=j+1;break
        cash=M.J.trade(p,e,h,len(w['c'][0]['keys']))
        self.training.append((self.q,features,cash[0]))
        have=sum(1<<i for i in range(4) if features[i+1] is not None)
        self.audit29.append([w['ty'],e,int(w['ok']),int(features[0] is not None),*[int(a is not None) for a in features[1:]]])
        if not w['ok']:return
        prev=self.rows27[-1][1];ref=prev[1];res=prev[3]
        assert np.allclose(cash,self.rows26[-1][1][10])
        assert np.allclose(ref,res) or not ref[2]
        out=np.zeros((40,4));out[16]=ref;out[17]=res
        stats=np.zeros((21,5))
        for k in ORDER:
            full=vector(features,k)
            target=k
            if k>15 and (full is None or k not in self.mods29):target=0 if k==18 else 4
            if target<=15:target&=have
            x=vector(features,target);model=self.mods29.get(target)
            ready=model is not None and x is not None
            pred=predict(model,x) if ready else 0.
            assert np.isfinite(pred)
            if pred>=0:
                out[k]=ref
                if k<16:out[24+k]=res
            stats[k]=[int(ready),int(ready and target==k),pred,abs(pred-cash[0]),int(pred<0)]
        self.rows29.append((w['day'],out,stats,int(not block and not self.reg27[w['reg']])))

