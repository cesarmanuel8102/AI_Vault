import math,hashlib
from collections import Counter
import mf_signals_entry as ent
def mins(t):return t//100*60+t%100
def join(x):return ','.join(map(str,x))
def rsi(c):
    dx=[b-a for a,b in zip(c,c[1:])]
    g=sum(max(0,x) for x in dx[:14])/14
    l=sum(max(0,-x) for x in dx[:14])/14
    for x in dx[14:]:
        g=(g*13+max(0,x))/14
        l=(l*13+max(0,-x))/14
    return 100*g/(g+l) if g+l else 50
def scanner(c,d):
    assert len(c)==21 and d in (-1,1)
    x=[p*d for p in c]
    tags=[x[-1]>max(x[:-1]),d*(c[-6]/c[-16]-1)>.1 and (max(c[-5:])-min(c[-5:]))/c[-1]<.05,
          x[-2]<sum(x[:-1])/20 and x[-1]>sum(x[1:])/20,rsi(x)<30,rsi(x[:-1])<30 and x[-1]>x[-2]]
    return sum(int(v)<<i for i,v in enumerate(tags))
import numpy as np
def regimes(h,x,d):
    if len(h)<20 or sum(v[1]==d for v in h)<5:return [None]*3
    vv,dd,y=np.asarray(h,dtype=float).T
    mu=vv.mean();sd=vv.std() or 1.
    z=(vv-mu)/sd
    b=(x-mu)/sd
    X=np.column_stack((dd,z,dd*z))
    row=np.array([d,b,d*b])
    result=[]
    for n in [3,1,2]:
        Z=X[:,:n]
        delta=Z.mean(0)
        Z=Z-delta
        w=np.linalg.solve(Z.T@Z+5*np.eye(n),Z.T@(y-y.mean()))
        result.append(round(float(y.mean()+(row[:n]-delta)@w),6))
    return result
def stage(bars,t,ref,d):
    if not all(i in bars for i in range(618,t+1)):return -1,-1
    nb=t-632
    start=bars[633][4];end=bars[t][2]
    run=d*(end-start)
    base=sum(bars[m][3] for m in range(618,633))
    if not base:return -1,-1
    volume=sum(bars[m][3] for m in range(633,t+1))
    c=[start]+[bars[m][2] for m in range(633,t+1)]
    travel=sum(abs(x-y) for x,y in zip(c,c[1:]))
    hit=int(run>0 and d*(end-ref)>0 and 15*volume>=nb*base)
    return hit,int(bool(hit and travel and 2*run>=travel))
def positive(v):return v is None or v>0
def route(k,r,j):
    s=r['S'];sc=r['pred'][j]
    if k<16:
        if k&1 and not positive(sc[0]):return 0
        if s:return 632
        m=636 if k&4 else 638
        if r['cond'].get(m,(-1,-1))[int(bool(k&2))]!=1:return 0
        if k&8:
            if m not in r['trade']:return 0
            for t in (m+1,m+2):
                if t in r['trade'] and r['trade'][t]['a']<r['trade'][m]['a']:return t
            return 0
        return m
    if k in (16,17) and not positive(sc[k-15]):return 0
    if s:return 632
    if k==18:return 636
    if k==19:return 638
    if k in (20,21):return 638 if r['cond'][636][k-20]==1 else 0
    t=636 if k in (24,25) else 638
    if r['cond'][t][0]!=1:return 0
    if k in (16,17):return t
    return t+1+(k%2) if t in r['trade'] else 0
def vetoes(d,bars,spy,qqq,quote,hist):
    def at(h,t,n=2):
        return h[t][n] if t in h else None
    def signed(a,b):
        if a is None or b is None or min(a,b)<=0:return None
        return int(round((a-b)*d*1000000))
    drift=signed(at(bars,631),at(bars,628))
    a=signed(at(spy,631),at(spy,571,4))
    b=signed(at(qqq,631),at(qqq,571,4))
    s=int(drift is not None and drift<0)
    br=int(a is not None and b is not None and a<0 and b<0)
    rel=2*(quote[1]-quote[0])/(quote[1]+quote[0]) if quote and 0<quote[0]<=quote[1] else None
    cut=sorted(hist[-60:])[53] if len(hist)>=60 else None
    m=int(rel is not None and cut is not None and rel>cut)
    return [0,s,br,m,s*br],[drift,a,b,rel,cut]

def encode(v):
    return 'x' if v is None else str(v)


class Study:
    def __init__(self):
        self.r=None
        self.history=[[[],[]] for _ in range(2)]
        self.bars={}
        self.sent=None
        self.spreads=[[],[]]
        self.net=[[[] for _ in range(5)] for _ in range(2)]
        self.logs=[]

    def bar(self,q,data,t):
        if getattr(self,'today',None)!=q.day:
            self.today=q.day
            self.bars={}
        m=mins(t)
        for s in set(q.us.values())|set(q.univ):
            a=data.bars.get(s)
            if a and a.end_time==q.time and not a.is_fill_forward:
                self.bars.setdefault(s,{})[m]=(float(a.high),float(a.low),float(a.close),int(a.volume),float(a.open))

    def freeze(self,q,data):
        orig=q.work[q.signal[1]]
        b=orig if orig['pick'] else q.newpick
        if b is None:return
        k=b['pick'] if b is orig else b['rep']
        s=next(iter(b['pool'][k]['legs']))
        h=b['past13'] if 'past13' in b else q.hist[b['k']][-21:]
        tag=scanner(h,b['d'])
        spy=np.array(q.hist['SPY'][-21:],float)
        assert len(spy)==21
        x=round(math.log(float((spy[1:]/spy[:-1]-1).std(ddof=1))),12)
        pred=[regimes(hist[int(bool(tag))],x,b['d']) for hist in self.history]
        self.r=dict(b=b,k=k,s=s,S=int(bool(tag)),tag=tag,d=b['d'],name=b['k'],vol=x,pred=pred,trade={},cond={},prev={},mark=None,sign=-1)
        assert q.time.hour==10 and q.time.minute==31
        flags=[];facts=[]
        shot=q.shot(data,s)
        for j in (0,1):
            flag,fact=vetoes(b['d'],self.bars.get(b['s'],{}),self.bars.get(q.us['SPY'],{}),self.bars.get(q.us['QQQ'],{}),shot,self.spreads[j])
            flags.append(flag)
            facts.append(fact)
            if fact[3] is not None and (j==0 or b['k']!='NVDA'):self.spreads[j].append(fact[3])
        self.r.update(flags=flags,facts=facts)
    def enter(self,q,data,m):
        r=self.r;b=r['b'];s=r['s']
        a=q.shot(data,s);ref=ent.mid(q,data,b['s'])
        assert ref and a and a[1]<=b['limit']+1e-8
        r['trade'][m]=dict(ref=ref,a=a[1],w=a[1]-a[0],target=692)
        if m==632:r['w']=a[1]-a[0]
        if (r['S'] and m==632 and not r['flags'][0][1]) or (not r['S'] and m==638 and route(0,r,0)==638):
            assert not self.sent and not q.portfolio.invested and q.portfolio.cash>=a[1]+1
            self.sent=m
            q.send(b['pool'][r['k']],1)
    def watch(self,q,data,m):
        r=self.r;b=r['b'];s=r['s']
        px=ent.mid(q,data,b['s'])
        if m==641:r['mark']=px
        if m==692 and px and r['mark']:r['sign']=int((px-r['mark'])*r['d']>0)
        for t,v in r['trade'].items():
            if 'end' in v or m<=t:continue
            if m<v['target']:
                if px and (px/v['ref']-1)*r['d']>=b['vol']*math.sqrt(60/390):v['target']=m+1
                continue
            a=q.shot(data,s)
            if not a:continue
            v['end']=[v['a'],a[0],v['w']+a[1]-a[0],m,m-v['target']]
            if self.sent==t:
                assert q.portfolio[s].quantity==1 and not q.transactions.get_open_orders(s)
                q.send(b['pool'][r['k']],-1)
                self.sent=None
    def delayed(self,q,data,m,liquid):
        r=self.r;b=r['b']
        if m in (635,637):
            r['cond'][m+1]=stage(self.bars.get(b['s'],{}),m,r['trade'][632]['ref'],r['d'])
        a=q.shot(data,r['s'])
        if not (ent.mid(q,data,b['s']) and q.original_ok(data,b) and liquid(a) and a[1]<=b['limit']+1.e-8):return
        w=a[1]-a[0]
        r['prev'][m]=w
        if m==635 or m-1 not in r['prev']:return
        if m in (636,638) and r['prev'][m-1]>2*max(1,r['w']):return
        if not liquid(a,r['prev'][m-1]):return
        self.enter(q,data,m)
    def record(self,q):
        r=self.r
        assert self.sent is None
        vals={}
        for m,v in r['trade'].items():
            a,b,w,t,l=v['end'];vals[m]=b-a-2
        if 632 in vals:
            assert r['b']['closed'] and mins(r['b']['baseEnd'])==r['trade'][632]['end'][3]
            for j in range(1 if r['name']=='NVDA' else 2):
                for k in range(5):
                    t=route(0,r,j)
                    if r['S'] and r['flags'][j][k]:continue
                    if t in vals:self.net[j][k].append(vals[t])
        facts=r['facts'][0]+[r['facts'][1][-1]]
        header=[q.signal[0],r['name'],r['d'],r['tag'],round(float(r['s'].id.strike_price)*1000),r['cond'].get(638,[-1])[0],*map(encode,facts),*r['flags'][0],*r['flags'][1]]
        self.logs.append('/'.join([join(header)]+[join(r['trade'][m]['end']) if m in vals else '-' for m in (632,638)]))
        self.r=None
    def step(self,q,data,t,structure,liquid,call):
        if not q.assess or not q.signal:return
        if t==1031:
            assert self.r is None
            self.freeze(q,data)
        r=self.r
        if not r:return
        if t==1032 and r['b']['actual']:
            assert r['b']['actual']==r['k']
            self.enter(q,data,632)
        if 632 in r['trade'] and t>1032:
            m=mins(t)
            if 635<=m<=641:self.delayed(q,data,m,liquid)
            self.watch(q,data,m)
        if t==1259:self.record(q)
    def finish(self,q):
        assert self.r is None and self.sent is None
        for j in range(2):
            for k in range(2):
                q.set_runtime_statistic('arms'+str(j)+str(k),';'.join(join([len(v),sum(v),min(v,default=0)]) for v in self.net[j][k*4:k*4+4]))
        q.set_runtime_statistic('learn15',join([len(h) for p in self.history for h in p]+[len(self.logs)]))
        text='|'.join(self.logs)
        q.set_runtime_statistic('mtHash',hashlib.sha256(text.encode()).hexdigest()[:14])
        q.set_runtime_statistic('pieces',str((len(text)+799)//800))
        q.set_runtime_statistic('chars',str(len(text)))
        for i in range(0,len(text),800):q.log('MV16 %04d '%(i//800)+text[i:i+800])
