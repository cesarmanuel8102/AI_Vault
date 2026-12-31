import numpy as np
from math import sqrt,log,erf
def ndtr(x):
    return .5+.5*np.array([erf(y) for y in x/sqrt(2)])
import mf_signals_model as L
FILES=[20251119,20250827,20250528,20250226,20240828,20240529,20240221,20231121,20230828,20230526,20230224,20221118,20220527,20220318,20210820,20210526,20201118,20200819,20200521,20200220]
LEGS=({}, {'c':1},{'p':1},{'c':1,'p':1},{'C':1,'P':1},{'c':1,'C':-1},{'p':1,'P':-1},{'s':1})
def good(q,n=1,entry=True):
    if not q:return False
    b,a,l,r=q
    return 0<b<=a and min(l,r)>=n and (not entry or a-b<=(a+b)*.05+1e-8)
def mid(q):return (q[0]+q[1])*.5
def news_features(news,now,dates,today):
    rows=[r for r in news if 900<=now-r[0]<=86400]
    last=[d for d in dates if d<today]
    known=int(today<=20251130)
    return [log(1+len(rows)),log(1+sum(now-r[0]<=3600 for r in rows)),log(1+sum(r[1] for r in rows)),log(1+sum(r[2] for r in rows)),float(any(900<=now-r[0]<=604800 for r in news)),known,known*int(any(f in last[-6:-1] for f in FILES))]
def extra(b,m,qs,K,mins,nf):
    s=b['NVDA'][m][0];a=u=v=None
    if good(qs.get('c')) and good(qs.get('p')):
        c,p=mid(qs['c']),mid(qs['p'])
        a=[(c+p)/s*1e4*sqrt(60/mins),(c-p)/(c+p),(K['c']/s-1)*1e4,log(mins)]
    def avail(k,n):return all(t in b[k] for t in range(m-n,m+1))
    def ret(k,j,l):return (b[k][m-j][0]/b[k][m-l][0]-1)*1e4
    if all(avail(k,30) for k in ['AMD','INTC']):
        u=list(nf)
        for n in [5,30]:
            x,y=ret('AMD',0,n),ret('INTC',0,n)
            u+=[x,y,ret('NVDA',0,n)-.5*(x+y)]
    if avail('AMD',15):
        v=[]
        for j in [0,5,10]:
            r=ret('NVDA',j,j+5);v.append(r)
            for k in ['AMD','SMH','QQQ']:
                z=ret(k,j,j+5);v.extend([z,z-r])
    return a,u,v
def augment(x,E,k):
    out=list(x)
    for i in range(3):
        if k&(1<<i):
            if E[i] is None:return None
            out.extend(E[i])
    return tuple(out)
def train(rows,q):
    base,stat=L.train(rows,q)
    pool=[a for a in rows if a[1]==0 and q-8<=a[0]<q]
    models={0:base[2]};counts=[]
    for k in range(1,8):
        r=[]
        for a in pool:
            x=augment(a[4],a[6],k)
            if x is not None:r.append((*a[:4],x,a[5]))
        if len(r)>=100:models[k]=L.fit(r)
        counts.append(len(r))
    return base[1],models,stat+tuple(counts)
def predict(f,x,E):
    g,mods,_=f
    b=L.curve(g,x)
    ps=[];ks=[]
    for k in range(8):
        mask=sum(1<<j for j in range(3) if E[j] is not None and (k&(1<<j)))
        if mask not in mods:mask=0
        ks.append(mask)
        ps.append((b+L.curve(mods[mask],augment(x,E,mask)))*.5)
    return ps,ks
def varfit(s,k,c,px):
    if px<=max(0,c*(s-k)):return None
    a,b=1.e-7,1.
    for _ in range(28):
        v=(a+b)*.5
        d=log(s/k)/v+v*.5
        val=c*(s*(1+erf(c*d/sqrt(2)))-k*(1+erf(c*(d-v)/sqrt(2))))*.5
        if val<px:a=v
        else:b=v
    return v if v<.999 else None
def mark(s,k,c,v):
    d=np.log(s/k)/v+v*.5
    return c*(s*ndtr(c*d)-k*ndtr(c*(d-v)))
def dist(v):
    p=v[0]
    m=-np.diff(np.r_[1.,v[3:403],0.])
    return np.r_[m*p,m*(1-p)]
def amount(i,n,q,entry):
    cost=fees=half=0.
    for k,j in LEGS[i].items():
        sz=n if k=='s' else 100
        b,a=q[k][:2]
        cost+=sz*j*(a if (j>0)==entry else b)
        half+=sz*(a-b)*.5
        fees+=max(1.,.005*n) if k=='s' else 1.
    return cost,fees,half
def viable(i,n,q,entry=True):
    return all(good(q.get(k),n if k=='s' else 1,entry) for k in LEGS[i])
def choose(curves,ks,E,K,q,s,mins,balances,ct):
    # Replacement values with remaining total standard deviation scaled to t+60.
    step=np.arange(401)/1e4
    terminal=s*np.r_[1+step,1-step]
    marks={};paths={}
    for k in q:
        if k=='s' or not good(q[k]):continue
        c=1 if k.lower()=='c' else -1
        v=varfit(s,K[k],c,mid(q[k]))
        if v:marks[k]=mark(terminal,K[k],c,v*sqrt(max(0,mins-60)/mins)) if mins>60 else np.maximum(0.,c*(terminal-K[k]))
    for i in range(1,7):
        if not all(k in marks for k in LEGS[i]):continue
        a,f,h=amount(i,1,q,True)
        paths[i]=100*sum(j*marks[k] for k,j in LEGS[i].items())-a-h-2*f
    picks={}
    for mask in range(16):
        j=mask%8;v=curves[j]
        allow=not (ks[j]&1) or L.decode(v)[1]>E[0][0]
        lim=min(1000.,balances[mask])
        best=0.
        if mask<8:
            i=1 if v[0]>.55 else 2 if v[0]<.45 else 0
            if not i:ct['weak']+=1;continue
            if not allow:ct['veto']+=1;continue
            if not viable(i,1,q):ct['illiquid']+=1;continue
            a,f,h=amount(i,1,q,True)
            if 0<a and a+f<=lim:picks[mask]=(i,1)
            else:ct['capital']+=1
            continue
        w=dist(v)
        for i in range(1,8):
            if i==7:
                if not good(q.get('s')):continue
                n=min(int(max(0.,lim-1)/q['s'][1]),int(min(q['s'][2:])))
                if n<=0:continue
                a,f,h=amount(i,n,q,True)
                path=terminal*n-a-h-2*f
            else:
                if not allow or i not in paths:continue
                n=1
                a,f,h=amount(i,n,q,True)
                path=paths[i]
            if a<=0 or a+f>lim:continue
            mu=w@path
            utility=mu-(w@((path-mu)**2))/20000.
            if utility>best:best=utility;picks[mask]=(i,n)
    return picks
class Accounts:
    def __init__(self):
        self.bal=[10000.]*16
        self.opened={};self.ct=[0]*16
        self.r=np.zeros((16,32))
        self.r[:,0]=10000
        self.mo={}
    def enter(self,picks,q,date,m):
        for k,(i,n) in picks.items():
            if k in self.opened:self.r[k,3]+=1;continue
            if not viable(i,n,q):self.r[k,4]+=1;continue
            a,f,h=amount(i,n,q,True)
            if a<=0 or a+f>min(1000,self.bal[k]):self.r[k,5]+=1;continue
            self.opened[k]=(i,n,date,m,a,f,h)
    def exit(self,q,m):
        for k,(i,n,date,t,a,f,h) in list(self.opened.items()):
            if m<t+60 or not viable(i,n,q,False):continue
            b,g,j=amount(i,n,q,False)
            z=b-a-f-g;stress=z-f-g-h-j
            self.bal[k]+=z
            row=self.r[k];row[0]=max(row[0],self.bal[k]);row[1]=max(row[1],1-self.bal[k]/row[0])
            if z<row[2]:row[2]=z;row[6:10]=[date,t,i,n]
            row[10:18]+=[z>0,f+g,h+j,a+f,m>t+60,m-t-60,z,stress]
            row[18+i-1]+=1;row[25+i-1]+=z
            self.mo.setdefault(date//100,np.zeros((16,3)))[k]+=[1,z,stress]
            del self.opened[k]

