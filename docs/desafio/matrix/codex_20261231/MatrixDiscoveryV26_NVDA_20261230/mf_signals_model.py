import numpy as np
import math
ASSETS=('NVDA','AMD','INTC','MSFT','AAPL','AMZN','TSLA')
CTX=('SPY','QQQ','SMH')
ALL=ASSETS+CTX
SLOTS=(615,735,855)
MODELS=('B','G','S','H','T')
def labels(start,prices):
    assert start>0 and len(prices)==60 and min(prices)>0
    ret=[round((x/start-1)*1e4,8) for x in prices]
    h=next((i for i,x in enumerate(ret,1) if abs(x)>=50),0)
    d=1 if h and ret[h-1]>0 else -1 if h else 0
    stop=next((i for i in range(h+1,61) if ret[i-1]*d<50),0) if h else 0
    dur=(stop or 60)-h if h else 0
    return (int(ret[-1]>0),abs(ret[-1]),int(bool(h)),dur,int(h>0 and not stop),h,d,int(ret[-1]==0))
def transform(bars,s,m,slot):
    def closes(sym):return np.asarray([bars[sym][i][0] for i in range(m-30,m+1)],float)
    c=closes(s); r=np.diff(c)/c[:-1]*1e4
    ret=[(c[-1]/c[-1-j]-1)*1e4 for j in (5,15,30)]+[(c[-1]/bars[s][571][2]-1)*1e4]
    spread=float(c.max()-c.min())
    vol=[bars[s][i][1] for i in range(m-29,m+1)]
    features=[float(slot==0),float(slot==1)]+ret+[abs(y) for y in ret]
    features+=[np.std(r),np.std(r[-10:]),np.abs(r).mean(),(c[-1]-c.min())/spread if spread else .5,
        sum(vol[-5:])/max(1,sum(vol)),sum(vol[-15:])/max(1,sum(vol)),sum(r>0)/30.]
    for key in CTX:
        b=closes(key)
        z=[(b[-1]/b[-1-j]-1)*1e4 for j in (5,15,30)]+[(b[-1]/bars[key][571][2]-1)*1e4]
        features+=z+[abs(y) for y in z]+[ret[1]-z[1],ret[3]-z[3],np.std(np.diff(b)/b[:-1])*1e4]
    return tuple(map(float,features))
def balance(rows,n):
    from collections import defaultdict
    cells=defaultdict(list)
    for x in rows:cells[(x[0],x[1])].append(x)
    keys=sorted(cells)
    num={k:0 for k in keys}
    remaining=n
    while remaining:
        before=remaining
        for k in keys:
            if num[k]<len(cells[k]):
                num[k]+=1;remaining-=1
                if not remaining:break
        assert remaining<before
    out=[]
    for k in keys:
        L=cells[k]
        out.extend(L[int((j+.5)*len(L)/num[k])] for j in range(num[k]))
    assert len(out)==n
    return out
def targets(rows):
    y=np.asarray([a[5] for a in rows],float)
    # up, touch, first crossing up, absolute return tail, duration tail
    return np.column_stack([y[:,0],y[:,2],y[:,6]>0,y[:,1,None]>=np.arange(1,401),y[:,3,None]>=np.arange(1,61)])
def fit(rows):
    X=np.asarray([a[4] for a in rows],float)
    mu=X.mean(0);sd=X.std(0);sd[sd<1e-9]=1.
    z=(X-mu)/sd
    Y=targets(rows)
    w=np.linalg.solve(z.T@z+len(z)*.1*np.eye(z.shape[1]),z.T@Y)
    return mu,sd,w,Y.mean(0)
def curve(f,x):
    mu,sd,w,b=f
    v=np.clip(((np.asarray(x)-mu)/sd)@w+b,0.,1.)
    v[2]=min(v[2],v[1])
    v[3:403]=np.minimum.accumulate(v[3:403])
    v[403:]=np.minimum.accumulate(np.minimum(v[1],v[403:]))
    return v
def decode(v):
    return (float(v[0]),int((v[3:403]>.5).sum()),float(v[1]),int((v[403:]>.5).sum()),int((v[403:]>.5*v[1]).sum()),float(v[2]))
def train(rows,q):
    L=[a for a in rows if q-8<=a[0]<q]
    assert len(set(a[0] for a in L))==8
    S=[a for a in L if a[1]==0]
    T=balance(L,len(S))
    B=[targets([a for a in S if a[2]==slot]).mean(0) for slot in range(3)]
    return (B,fit(L),fit(S),fit(T)),(len(L),len(S),len(T),max(a[3] for a in L))
def forecast(f,x,slot):
    B,G,S,T=f
    a=curve(G,x);b=curve(S,x)
    return [decode(v) for v in [B[slot],a,b,(a+b)*.5,curve(T,x)]]
def metrics(p,y):
    u,m,e,d,c,k=p
    up,mag,event,dur,cens,h,first,tie=y
    return [(u-up)**2,int((u>.5)==bool(up)),abs(m-mag),abs(d-dur),(e-event)**2,event*abs(c-dur),
            int(event and (k>e*.5)==(first>0)),u,m,e,d,event*c]

