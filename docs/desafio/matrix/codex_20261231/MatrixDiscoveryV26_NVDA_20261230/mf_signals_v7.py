import numpy as np
from collections import defaultdict
from math import log,sqrt,pi,exp,erf
import mf_signals_model as L
import mf_signals_econ as E
N=22
BANDS=((0,0),(1,3),(4,7),(8,14))
LEG={1:[('c',),('I',),('C',)],2:[('p',),('J',),('P',)],4:[('C','P'),('U','V')]}
def test_speed(b,t,i):
    if any(j not in b for j in range(t-6,t+1)):return -1
    x,y=[log(b[j][0]/b[j-3][0]) for j in (t-3,t)]
    return int(y>max(0,x) if i==1 else y<min(0,x) if i==2 else abs(y)>abs(x))
def persist(b,t,i):
    if t not in b or any(j not in b for j in range(t+44,t+60)):return False
    s=1 if i==1 else -1 if i==2 else np.sign(b[t+59][0]-b[t][0])
    a,c,d=[s*log(b[j][0]/b[j-5][0]) for j in (t+49,t+54,t+59)]
    return 0<a<c<d
def money(keys,q,entry):
    if not all(E.good(q.get(k),1,entry) for k in keys):return
    return (100*sum(q[k][int(entry)] for k in keys),len(keys),50*sum(q[k][1]-q[k][0] for k in keys))
def price(keys,q,K,m,s,dl,w,y):
    v=money(keys,q,True)
    if v is None:return 1,None
    a,f,h=v
    if a+f>1000:return 2,None
    gamma=theta=delta=vega=u=z=0.
    for key in keys:
        k=K[key];c=1 if key in ('c','I','C','U') else -1
        sig=E.varfit(s,k,c,E.mid(q[key]))
        if sig is None:return 3,None
        d=log(s/k)/sig+sig*.5;pdf=exp(-d*d*.5)/sqrt(2*pi)
        gamma+=100*pdf/(s*sig)
        theta-=100*s*pdf*sig*30/m
        delta+=100*c*(1+erf(c*d/sqrt(2)))*.5
        vega+=s*pdf*sqrt(m/(252*390))
        vs=sig*sqrt((m-60)/m)
        u+=100*(w@E.mark(y,k,c,vs))
        z+=100*(w@E.mark(y,k,c,vs*exp(dl)))
    return 0,[u-a-h-2*f,z-a-h-2*f,(.5*gamma*(w@((y-s)**2))+theta-2*(h+f))/a,gamma,theta,delta*s,vega]
def rank(data,ref,i,s,v,dl,speed,trace=None):
    # data[band] = dte,mins,strikes,legs,quotes,atm_valid
    step=np.arange(401)/1e4
    y=s*np.r_[1+step,1-step];w=E.dist(v)
    groups={};status=[-1]*4
    for band,(dte,m,K,legs,q,ok) in data.items():
        status[band]=4
        if not ok:continue
        for j,keys in enumerate(LEG[i]):
            state,stat=price(keys,q,K,m,s,dl,w,y)
            if j==0:status[band]=state
            if trace is not None:
                trace.append([band,j,dte,state] + ([] if state not in (0,3) else [round(money(keys,q,True)[0],3),*[K[k] for k in keys],*([round(x,5) for x in stat[:3]] if stat else [])]))
            if state not in (0,3):continue
            a,f,h=money(keys,q,True)
            groups[band,j]=(band,j,dte,keys,{k:legs[k] for k in keys},a+f,stat,tuple(K[k] for k in keys))
    original=groups[ref,0]
    assert original[6] is not None and original[6][1]>0
    def best(b,change):
        if not change:return groups.get((b,0))
        alts=[a for (k,j),a in groups.items() if k==b and a[6] is not None and a[6][1]>0]
        return max(alts,key=lambda a:(a[6][2],-a[1]),default=None)
    def choose(a,c,variable=False,bound=False):
        if not c:return best(ref,a)
        r=[best(b,a) for b in ([ref] if bound else data)]
        r=[x for x in r if x and x[6] is not None and x[6][int(variable)]>0]
        return max(r,key=lambda x:(x[6][int(variable)]/x[5],-x[2]),default=None)
    picks={}
    for j in range(16):
        if j&2 and speed==0:continue
        p=choose(j&1,j&4)
        if p:picks[j]=p
    for b in range(4):
        if (b,0) in groups:picks[b+16]=groups[b,0]
    for j in (20,21):
        p=choose(False,True,j==21,j==20)
        if p:picks[j]=p
    return picks,status
class Book:
    def __init__(self):
        self.live={};self.bal=np.full(N,10000.);self.high=self.bal.copy()
        self.r=np.zeros((N,9));self.out=[];self.index={}
    def order(self,dt,t,i,s,v,data,ref,dl,b):
        speed=test_speed(b,t,i)
        trace=[]
        picks,check=rank(data,ref,i,s,v,dl,speed,trace)
        rec=[dt,t,i,s,speed,float(v[0]),int(L.decode(v)[1]),*check,None,trace,[10*p[0]+p[1] if p else -1 for p in [picks.get(j) for j in range(N)]],None,[-1]*N,[]]
        self.index[dt,t]=rec;self.out.append(rec)
        return picks,rec
    def enter(self,order,quotes,cl):
        picks,rec=order
        cache={}
        for j,p in sorted(picks.items()):
            band,ix,dte,keys,legs,cost,stat,strikes=p
            if j in self.live:rec[-2][j]=-4;continue
            v=money(keys,quotes(legs),True)
            if not v:rec[-2][j]=-2;continue
            a,f,h=v
            if a+f>min(self.bal[j],1000):rec[-2][j]=-3;continue
            key=(band,ix)
            if key not in cache:
                cache[key]=len(rec[-1])
                rec[-1].append([band,ix,dte,list(strikes),a,f,h,stat,None,None])
            k=cache[key];rec[-2][j]=k
            self.live[j]=[rec,rec[-1][k],keys,legs,cl,False]
    def close(self,m,quotes,b):
        for j,(rec,raw,keys,legs,cl,extended) in list(self.live.items()):
            t=rec[1];lag=m-t
            if lag<59 or (lag==59 and (j>=16 or not j&8)):continue
            if lag<90 and extended:continue
            v=money(keys,quotes(legs),False)
            if not v:continue
            a,f,h=raw[4:7];val,g,l=v
            net=round(val-a-f-g,8);stress=net-f-g-h-l
            if lag==59:
                if rec[14] is None:
                    rec[14]=[b[k][0] if k in b else None for k in [t+44,t+49,t+54,t+59]]+[int(persist(b,t,rec[2])),int(t+90<cl),{}]
                rec[14][-1][rec[-2][j]]=net
                if net>0 and t+90<cl and persist(b,t,rec[2]):self.live[j][5]=True
                continue
            raw[8+int(extended)]=[lag,val,l]
            z=self.r[j];self.bal[j]+=net;self.high[j]=max(self.high[j],self.bal[j])
            z[:5]+=[1,net,stress,net>0,extended]
            z[5]=max(z[5],1-self.bal[j]/self.high[j]);z[6]=min(z[6],net)
            z[7]+=lag>(90 if extended else 60);z[8]+=a+f
            if extended:rec[-2][j]+=100
            del self.live[j]
    def score(self,dt,t,y):
        if (dt,t) in self.index:self.index[dt,t][11]=[y[0],y[1],y[3]]
    def stats(self):
        assert not self.live
        assert np.allclose(self.bal,self.r[:,1]+10000)
        assert len(self.index)==len(self.out)

