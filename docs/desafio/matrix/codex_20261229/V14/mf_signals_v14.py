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
def revalue(row):
    k,d,s,strike,b,a,left,vol,x,rel=ent.unpack(row)
    if not s or left<=60:return None
    iv=ent.inv(s,strike,(b+a)/2,d,left)
    if not iv:return None
    y=s*(1+d*vol*math.sqrt(60/390))
    t=iv*math.sqrt((left-60)/(390*252))
    if y<=0:return None
    z=math.log(y/strike)/t+t/2
    mid=d*(y*ent.cdf(d*z)-strike*ent.cdf(d*(z-t)))
    return round((mid-(a-b)/2-a)*100-2,6)
def nn(past,day,x,j):
    if x is None:return None,0
    h=[r for r in past if not(j and r[1]=='NVDA')]
    if h:assert h[-1][0]<day
    if len(h)<5:return None,len(h)
    a=np.array([r[2] for r in h],dtype=float)
    sd=a.std(0);sd[sd<1e-12]=1.
    ix=np.argsort(np.sum(((a-np.array(x))/sd)**2,axis=1),kind='stable')[:max(5,math.ceil(math.sqrt(len(a))))]
    return sum(h[t][3] for t in ix),len(ix)
def confirms(bars,d,ref):
    if not all(t in bars for t in range(618,638)):return -1
    x=bars[637][2]
    base=sum(bars[i][3] for i in range(618,633))
    if not base:return -1
    return int(d*(x-bars[633][4])>0 and d*(x-ref)>0 and sum(bars[i][3] for i in range(633,638))*3>=base)
def paths(S,flags,e):
    paths=[0,-1]
    for m in range(1,16):
        n=bin(m&flags&7).count('1')
        needed=min(2,bin(m).count('1'))
        paths.append(0 if n>=needed else (1 if m&8 and e==1 and n+1>=needed else -1))
    paths.extend([1,2 if e==1 else -1])
    return [0]*len(paths) if S else paths
class Study:
    def __init__(self):
        self.entry=ent.Study()
        self.r=None
        self.past=[]
        self.bars={}
        self.sent=None
        self.net=[[[] for _ in range(19)] for _ in range(2)]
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
        a=q.shot(data,s)
        row=b['r11']
        h=b['past13'] if 'past13' in b else q.hist[b['k']][-21:]
        tag=scanner(h,b['d'])
        d=b['d']
        bench=q.us['QQQ' if b['k']=='SPY' else 'SPY']
        def drift(sym):
            x=self.entry.early.get(sym)
            y=ent.mid(q,data,sym)
            return d*(y/x-1) if x and y else None
        ds=drift(b['s']);dm=drift(bench)
        cost=revalue(row)
        c=bool(ds and dm and ds>0 and dm>0 and cost is not None and cost>0)
        x=[b['vol'],math.log(a[1]),dm] if dm is not None else None
        nearest=[nn(self.past,q.day,x,j) for j in [0,1]]
        p=[r[1] for r in b['p11']]
        flags=[int(y is not None and y>0)+2*int(c)+4*int((f[0] or 0)>0) for y,f in zip(p,nearest)]
        self.r=dict(b=b,k=k,s=s,tag=tag,dir=d,name=b['k'],x=x,flags=flags,p=p,nn=nearest,ds=ds,dm=dm,cost=cost,e=-1,
                    trades=[None]*3,valid=[0,0,0],trigger=None,prior=a[1]-a[0])
    def buy(self,q,data,path,native):
        r=self.r
        b=r['b'];s=r['s']
        a=q.shot(data,s)
        px=ent.mid(q,data,b['s'])
        assert px and a and a[1]<=b['limit']+1.e-8
        r['trades'][path]=dict(ref=px,start=[632,638,639][path],entry=a[1],spread=a[1]-a[0],target=692)
        if native:
            assert self.sent is None and not q.portfolio.invested and q.portfolio.cash>=a[1]+1
            self.sent=path
            q.send(b['pool'][r['k']],1)
    def watch(self,q,data,m):
        r=self.r
        b=r['b'];s=r['s']
        for n,v in enumerate(r['trades']):
            if v is None or 'end' in v or m<=v['start']:continue
            if m<v['target']:
                spot=ent.mid(q,data,b['s'])
                if spot and (spot/v['ref']-1)*b['d']>=b['vol']*math.sqrt(60/390):v['target']=m+1
                continue
            a=q.shot(data,s)
            if not a:continue
            v['end']=[v['entry'],a[0],v['spread']+a[1]-a[0],m,m-v['target']]
            if self.sent==n:
                assert q.portfolio[s].quantity==1 and not q.transactions.get_open_orders(s)
                q.send(b['pool'][r['k']],-1)
                self.sent=None
    def delayed(self,q,data,m,liquid):
        r=self.r
        b=r['b'];s=r['s']
        a=q.shot(data,s)
        idx=m-637
        if idx==0:
            r['e']=confirms(self.bars.get(b['s'],{}),b['d'],r['trades'][0]['ref'])
        if idx and not r['valid'][idx-1]:return
        ok=bool(ent.mid(q,data,b['s']) and q.original_ok(data,b) and liquid(a,r['prior']) and a[1]<=b['limit']+1.e-8)
        if not ok:return
        r['valid'][idx]=1
        r['prior']=a[1]-a[0]
        if idx:self.buy(q,data,idx,idx==1 and r['e']==1)
    def record(self,q):
        r=self.r
        assert self.sent is None
        vals=[]
        for v in r['trades']:
            if not v:vals.append(None);continue
            a,z,sp,m,late=v['end']
            vals.append(z-a-2)
        if vals[0] is not None:
            assert r['b']['closed'] and mins(r['b']['baseEnd'])==r['trades'][0]['end'][3]
            if not r['tag'] and r['x'] is not None:self.past.append((q.day,r['name'],r['x'],vals[0]))
            for j in range(1 if r['name']=='NVDA' else 2):
                for k,path in enumerate(paths(r['tag'],r['flags'][j],r['e'])):
                    if path>=0 and vals[path] is not None:self.net[j][k].append(vals[path])
        def val(x):return 'x' if x is None else x
        def num(x):return val(round(x,14) if x is not None else None)
        info=[q.signal[0],r['name'],r['dir'],r['tag'],*r['flags'],*map(val,r['p']),num(r['ds']),num(r['dm']),val(r['cost']),num(r['b']['vol']),round(r['b']['r11'][6]),*map(val,r['nn'][0]),*map(val,r['nn'][1]),r['e'],sum(r['valid'])]
        self.logs.append('/'.join([join(info)]+[join(v['end']) if v else '-' for v in r['trades']]))
        self.r=None
    def step(self,q,data,t,structure,liquid,call):
        self.entry.pre(q,data,t,structure,liquid,call)
        self.entry.follow(q,data,t,liquid)
        if t==1031 and q.assess and q.signal:
            assert self.r is None
            self.freeze(q,data)
        r=self.r
        if not r:return
        if t==1032 and r['b']['actual']:
            assert r['b']['actual']==r['k']
            self.buy(q,data,0,bool(r['tag']))
            r['prior']=r['trades'][0]['spread']
        if r['trades'][0] and t>1032:
            m=mins(t)
            if not r['tag'] and 637<=m<=639:self.delayed(q,data,m,liquid)
            self.watch(q,data,m)
        if t==1259:self.record(q)
    def finish(self,q):
        assert self.r is None and self.sent is None
        for j in range(2):
            for k in range(5):
                q.set_runtime_statistic('arms'+str(j)+str(k),';'.join(join([len(v),sum(v),min(v,default=0)]) for v in self.net[j][k*4:k*4+4]))
        q.set_runtime_statistic('learn14',join([len(self.entry.books[0].h),len(self.entry.books[1].h),len(self.past),len(self.logs)]))
        text='|'.join(self.logs)
        q.set_runtime_statistic('mtHash',hashlib.sha256(text.encode()).hexdigest()[:14])
        q.set_runtime_statistic('pieces',str((len(text)+799)//800))
        q.set_runtime_statistic('chars',str(len(text)))
        for i in range(0,len(text),800):q.log('MV14 %04d '%(i//800)+text[i:i+800])
