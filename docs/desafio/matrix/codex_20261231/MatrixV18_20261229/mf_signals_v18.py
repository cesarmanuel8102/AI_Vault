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

def ok(qt,cap,liquid,prev=None):
    return bool(qt and qt[1]<=cap+1e-8 and liquid(qt,prev))

def signed(x):return int(x>1e-10)-int(x< -1e-10)
def structure(r,bars,prev):
    r.update(r4=9,r15=9)
    if len(prev)<194 or not all(i in bars for i in range(571,632)):return
    z=prev[-194:]
    if z[-1][0] not in (780,960) or any(a[0]+1!=b[0] for a,b in zip(z,z[1:])):return
    if min(z[0][1],z[-1][2],bars[571][4],bars[616][2],bars[631][2])<=0:return
    r['r4']=signed(z[-1][2]/z[0][1]*bars[616][2]/bars[571][4]-1)
    r['r15']=signed(bars[631][2]/bars[616][2]-1)
def regime(q,bars):
    signs={}
    for k,s in q.sector10.items():
        if k=='QQQ':continue
        g=bars.get(s,{})
        if 571 not in g or 631 not in g:return (9,-1,-1)
        signs[k]=signed(g[631][2]-g[571][4])
    spy=signs.pop('SPY')
    assert len(signs)==11
    return spy,list(signs.values()).count(1),list(signs.values()).count(-1)
def allowed(r,mask):
    if mask<0:return True
    if r['tag'] and r['d']==1 and r['alarm'] and not(mask&1 and r['align']):return False
    d=r['d']
    if mask&2 and r['r4']==r['r15']==-d:return False
    spy,up,dn=r['reg']
    if mask&4 and spy==-d and (dn if d>0 else up)>=6:return False
    return True
def slot(r):
    if not r:return None
    return 'b' if r['tag'] else ('w' if r['e']==1 else None)
def select(a,b,mask,skip,cap):
    k=slot(a)
    if not a or k not in a['tr'] or (skip and a['name']=='NVDA') or not allowed(a,mask):return []
    trades=[(a,k)]
    if mask<=0 or not(mask&8) or not b or slot(b)!=k or k not in b['tr']:return trades
    assert a['name']!=b['name']
    if (not skip or b['name']!='NVDA') and allowed(b,mask) and a['tr'][k]['a']+b['tr'][k]['a']<=cap+1e-8:
        trades.append((b,k))
    return trades
class Study:
    def __init__(self,wide):
        self.wide=wide
        self.r=None;self.sent=None;self.bars={};self.logs=[]
        self.net=[[[] for k in range(17)] for j in range(2)]
    def bar(self,q,data,t):
        if getattr(self,'today',None)!=q.day:
            self.today=q.day
            self.bars={}
        m=mins(t)
        for s in set(q.us.values())|set(q.univ)|set(q.sector10.values()):
            a=data.bars.get(s)
            if a and a.end_time==q.time and not a.is_fill_forward:
                self.bars.setdefault(s,{})[m]=(float(a.high),float(a.low),float(a.close),int(a.volume),float(a.open))
    def freeze(self,q,data):
        orig=q.work[q.signal[1]]
        b=q.runner if self.wide else (orig if orig['pick'] else q.newpick)
        if b is None:return
        k=b['pick'] if b is orig else b['rep']
        s=next(iter(b['pool'][k]['legs']))
        h=b['past13'] if 'past13' in b else q.hist[b['k']][-21:]
        d=b['d'];tag=scanner(h,d);bars=self.bars.get(b['s'],{})
        alarm=628 in bars and 631 in bars and round((bars[631][2]-bars[628][2])*d*1e6)<0
        r=dict(b=b,k=k,s=s,bars=bars,name=b['k'],d=d,tag=tag,alarm=alarm,e=-1,tr={},reg=regime(q,self.bars))
        self.r=r
        r['align']=571 in bars and 631 in bars and bars[631][2]>bars[571][4]>h[-1] and sum((2*i-19)*p for i,p in enumerate(h[-20:]))>0
        structure(r,bars,q.prior18(b['s']))
    def enter(self,q,key,t,a,ref):
        r=self.r;b=r['b']
        assert ref and a and key not in r['tr']
        v=b['pool'][r['k']]
        assert a[1]<=v['cap']+1e-8
        r['tr'][key]=dict(v=v,s=r['s'],d=r['d'],ref=ref,t=t,a=a[1],w=a[1]-a[0],target=692)
    def watch(self,q,data,m,ref):
        r=self.r;b=r['b']
        for key,v in r['tr'].items():
            if 'end' in v or m<=v['t']:continue
            if m<v['target']:
                if ref and (ref/v['ref']-1)*v['d']>=b['vol']*math.sqrt(60/390):v['target']=m+1
                continue
            a=q.shot(data,v['s'])
            if not a:continue
            v['end']=[v['a'],a[0],v['w']+a[1]-a[0],m,m-v['target']]
            if self.sent==key:
                assert q.portfolio[v['s']].quantity==1 and not q.transactions.get_open_orders(v['s'])
                q.send(v['v'],-1)
                self.sent=None
    def step(self,q,data,t,liquid):
        if not q.assess or not q.signal:return
        if t==1031:
            assert self.r is None
            self.freeze(q,data)
        r=self.r
        if not r:return
        m=mins(t);b=r['b'];tr=r['tr']
        if m>=632 and b['actual']:
            ref=ent.mid(q,data,b['s'])
            if m==632:
                assert b['actual']==r['k']
                self.enter(q,'b',m,q.shot(data,r['s']),ref)
            if m==637:
                r['e']=stage(r['bars'],m,tr['b']['ref'],r['d'])[0]
                a=q.shot(data,r['s'])
                if ref and q.original_ok(data,b) and ok(a,b['limit'],liquid,tr['b']['w']):r['pre']=a[1]-a[0]
            if m==638 and 'pre' in r and ref:
                a=q.shot(data,r['s'])
                if q.original_ok(data,b) and ok(a,b['limit'],liquid,r['pre']):self.enter(q,'w',m,a,ref)
            self.watch(q,data,m,ref)
    def record(self,q):
        r=self.r;tr=r['tr']
        assert self.sent is None
        if 'b' in tr:assert r['b']['closed'] and mins(r['b']['baseEnd'])==tr['b']['end'][3]
        h=[q.signal[0],r['name'],r['d'],r['tag'],round(float(r['s'].id.strike_price)*1000),r['e'],int(r['alarm']),int(r['align']),r['r4'],r['r15'],*r['reg']]
        self.logs.append('/'.join([join(h)]+[join(tr[k]['end']) if k in tr else '-' for k in 'bw']))
        self.r=None
    def finish(self,q):
        assert self.r is None and self.sent is None
        if not self.wide:
            for j in range(2):
                for k in range(5):
                    q.set_runtime_statistic('m'+str(j)+str(k),';'.join(join([len(v),sum(v),min(v,default=0)]) for v in self.net[j][k*4:k*4+4]))
        text='|'.join(self.logs)
        u=str(self.wide)
        q.set_runtime_statistic('traceid'+u,hashlib.sha256(text.encode()).hexdigest()[:16])
        q.set_runtime_statistic('size'+u,str(len(text)))
        for i in range(0,len(text),800):q.log('MV18'+u+' %04d '%(i//800)+text[i:i+800])
def joint(q,t):
    a,b=q.study.r,q.wide.r
    if not a:
        assert not b
        return
    if t in (1032,1038):
        for r,k in select(a,b,15,0,q.signal[5]):
            v=r['tr'][k]
            if v['t']!=mins(t):continue
            book=q.study if r is a else q.wide
            assert book.sent is None and q.portfolio.cash>=v['a']+1
            book.sent=k
            q.send(v['v'],1)
    if t==1259:
        for j in range(2):
            for mask in range(-1,16):
                for r,k in select(a,b,mask,j,q.signal[5]):
                    p,x,_,_,_=r['tr'][k]['end']
                    q.study.net[j][mask+1].append(x-p-2)
        q.study.record(q)
        if b:q.wide.record(q)

