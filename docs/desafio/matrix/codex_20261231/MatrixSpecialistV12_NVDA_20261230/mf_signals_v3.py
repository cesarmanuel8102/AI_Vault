import numpy as np
from math import sqrt
from collections import defaultdict
import mf_signals_model as L
import mf_signals_econ as E
SYMS=('NVDA','AMD','TSLA','META')
TARGETS=L.ASSETS+('META',)
FILINGS={"NVDA":[20251119,20250827,20250528,20250226,20240828,20240529,20240221,20231121,20230828,20230526,20230224,20221118,20220527,20220318,20210820,20210526,20201118,20200819,20200521,20200220],"AMD":[20251105,20250806,20250507,20250205,20241030,20240731,20240501,20240131,20231101,20230802,20230503,20230227,20221102,20220803,20220504,20220203,20211027,20210728,20210428,20210129,20201028,20200729,20200429,20200204],"TSLA":[20251023,20250724,20250423,20250130,20241024,20240724,20240424,20240129,20231023,20230724,20230424,20221024,20220725,20220425,20211025,20210428,20210208,20201026,20200728,20200430,20200213],"META":[20251030,20250731,20250501,20250130,20241031,20240801,20240425,20240202,20231026,20230727,20230427,20230202,20220728,20210729,20210429,20210128,20201030,20200731,20200430,20200130]}
assert FILINGS['NVDA']==E.FILES
def extra(s,b,m,qs,K,mins,news,now,dates):
    nf=E.news_features(news,now,dates,dates[-1])
    nf[-1]=nf[-2]*int(any(f in dates[-7:-2] for f in FILINGS[s]))
    a=dict(b);a['NVDA']=b[s]
    if s=='AMD':a['AMD']=b['NVDA']
    return E.extra(a,m,qs,K,mins,nf),nf
def train(rows,q):
    g=[r for r in rows if r[1]<7 and q-8<=r[0]<q]
    assert len(set(r[0] for r in g))==8
    gen=L.fit(g)
    models={};stat=[q,len(g),max(r[3] for r in g)]
    for s in SYMS:
        rs=[r for r in rows if r[1]==TARGETS.index(s) and q-8<=r[0]<q]
        stat.append(len(rs))
        if len(rs)<100:continue
        base=[L.targets([r for r in rs if r[2]==i]).mean(0) for i in range(3)]
        fs={}
        for mask in range(8):
            use=[]
            for r in rs:
                x=E.augment(r[4],r[6],mask)
                if x is not None:use.append((*r[:4],x,r[5]))
            if len(use)>=100:fs[mask]=L.fit(use)
        models[s]=(base,fs)
    return (gen,models),stat
def predict(model,s,x,ex,slot):
    g,mods=model
    if s not in mods:return None
    base,fs=mods[s]
    k=sum(1<<i for i in range(3) if ex[i] is not None)
    if k not in fs:k=0
    return (L.curve(g,x)+L.curve(fs[k],E.augment(x,ex,k)))*.5,base[slot],k
def positive(v,s,K,q,mins,i):
    w=E.dist(v)
    step=np.arange(401)/1e4
    terminal=s*np.r_[1+step,1-step]
    a,f,h=E.amount(i,1,q,True)
    price=0.
    for key in E.LEGS[i]:
        c=1 if key.lower()=='c' else -1
        sig=E.varfit(s,K[key],c,E.mid(q[key]))
        if not sig:return False
        future=E.mark(terminal,K[key],c,sig*sqrt((mins-60)/mins)) if mins>60 else np.maximum(0.,c*(terminal-K[key]))
        price+=100*(w@future)
    return price>a+2*f+h
def offer(pred,s,ex,K,q,mins):
    v,_,mask=pred
    i=1 if v[0]>.55 else 2 if v[0]<.45 else 4
    if not E.viable(i,1,q):return None
    a,f,h=E.amount(i,1,q,True)
    if not 0<a or a+f>1000:return None
    old=not(mask&1) or L.decode(v)[1]>ex[0][0]
    val=positive(v,s,K,q,mins,i)
    return (i,abs(v[0]-.5),old,val,a+f)
def pick(j,offers,bal):
    eligible=[]
    for s,p in offers.items():
        if not p:continue
        i,conf,old,val,cost=p
        if cost>bal:continue
        if j>=16:
            if s!=SYMS[j-15]:continue
        elif s!='NVDA' and not (j&4):continue
        if (j<16 and j&2) and i==1:continue
        if i==4 and (j>=16 or not j&8 or not val):continue
        if not (val if j<16 and j&1 else old):continue
        eligible.append((int(s!='NVDA'),-conf,s,i))
    if eligible:return min(eligible)[2:]
    return None
class Book:
    def __init__(self):
        self.live={}
        self.bal=np.full(19,10000.)
        self.high=self.bal.copy()
        self.r=np.zeros((19,27))
        self.mo=defaultdict(lambda:np.zeros((19,3)))
        self.days=defaultdict(lambda:np.zeros((19,2)))
        self.by=np.zeros((19,7,3))
        self.tried=defaultdict(list);self.sel=np.zeros((19,7))
    def enter(self,j,s,i,q,dt,t,legs):
        z=self.r[j];z[0]+=1
        if j in self.live:z[1]+=1;return
        if not E.viable(i,1,q):z[2]+=1;return
        a,f,h=E.amount(i,1,q,True)
        if not 0<a or a+f>min(1000,self.bal[j]):z[3]+=1;return
        self.live[j]=(s,i,dt,t,a,f,h,legs)
        self.tried[dt,t,s].append(j)
    def score(self,dt,t,s,p,y):
        for j in self.tried.pop((dt,t,s),[]):
            self.sel[j]+=[1,*L.metrics(L.decode(p),y)[:5],y[2]]
    def close(self,j,q,m):
        s,i,dt,t,a,f,h,legs=self.live[j]
        if m<t+60 or not E.viable(i,1,q,False):return
        b,g,l=E.amount(i,1,q,False)
        net=b-a-f-g;stress=net-f-g-h-l
        self.bal[j]+=net
        self.high[j]=max(self.high[j],self.bal[j])
        z=self.r[j]
        z[4:14]+=[1,net,stress,int(net>0),a+f,f+g,h+l,int(m>t+60),m-t-60,int(net<0)]
        z[14]=max(z[14],1.-self.bal[j]/self.high[j])
        if net<z[15]:z[15:20]=[net,dt,t,SYMS.index(s),i]
        z[20]=max(z[20],net)
        z[21]=max(z[21],m-t-60)
        z[22]=min(z[22],stress)
        self.mo[dt//100][j]+=[1,net,stress]
        self.days[dt][j]+=[net,stress]
        for k in [SYMS.index(s),{1:4,2:5,4:6}[i]]:self.by[j,k]+=[1,net,stress]
        del self.live[j]
    def stats(self):
        assert not self.live
        d=np.asarray(list(self.days.values()))
        for j,z in enumerate(self.r):
            assert z[0]==sum(z[1:5])
            assert abs(self.bal[j]-10000-z[5])<.01
            z[23:27]=[max(d[:,j,0]),min(d[:,j,0]),max(d[:,j,1]),int(self.sel[j,0])]

