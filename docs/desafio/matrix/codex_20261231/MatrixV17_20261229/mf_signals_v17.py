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

NAMES=['V14-E','Cancelar','Reanudar','VetarPut','DemorarPut','Esperar','Invertir','Call33','Put33','Persistir','PersistirAmbos']
def routes(d,s,alarm,e,persist,back):
    # b original at 10:32, w original at 10:38, i opposite, c and p one minute later
    if not s:
        v='w' if e==1 else '-'
        no=alarm and persist
        return [v]*9+['-' if no and d<0 else v,'-' if no else v]
    if not alarm:return ['b']*11
    if d>0:return ['b','-','b','b','b','w' if e==1 else '-','i','c','p','b','b']
    return ['b','b','w' if back else '-','-','w']+['b']*6

def ok(qt,cap,liquid,prev=None):
    return bool(qt and qt[1]<=cap+1e-8 and liquid(qt,prev))

class Study:
    def __init__(self,wide):
        self.wide=wide
        self.r=None;self.sent=None;self.bars={};self.logs=[]
        self.net=[[[] for k in NAMES] for j in range(2)]
    def bar(self,q,data,t):
        if getattr(self,'today',None)!=q.day:
            self.today=q.day
            self.bars={}
        m=mins(t)
        for s in set(q.us.values())|set(q.univ):
            a=data.bars.get(s)
            if a and a.end_time==q.time and not a.is_fill_forward:
                self.bars.setdefault(s,{})[m]=(float(a.high),float(a.low),float(a.close),int(a.volume),float(a.open))
    def freeze(self,q,data,liquid):
        orig=q.work[q.signal[1]]
        b=orig if orig['pick'] else (q.largepick if self.wide else q.newpick)
        if b is None:return
        k=b['pick'] if b is orig else b['rep']
        s=next(iter(b['pool'][k]['legs']))
        h=b['past13'] if 'past13' in b else q.hist[b['k']][-21:]
        d=b['d'];tag=scanner(h,d);bars=self.bars.get(b['s'],{})
        alarm=628 in bars and 631 in bars and round((bars[631][2]-bars[628][2])*d*1e6)<0
        r=dict(b=b,k=k,s=s,bars=bars,name=b['k'],d=d,tag=tag,alarm=alarm,e=-1,persist=False,back=False,tr={},err='na',pk=0)
        self.r=r
        if alarm and tag and d==1:
            v=b.get('opposite')
            r['err']='chain'
            if v:
                put=next(iter(v['legs']))
                r['pk']=round(float(put.id.strike_price)*1000)
                a=q.shot(data,put)
                r['err']='q31'
                if ok(a,v['cap'],liquid):
                    r.update(put=put,pw=a[1]-a[0],err='q32')
    def enter(self,q,key,t,a,ref):
        r=self.r;b=r['b'];opp=key in ('i','p')
        assert ref and a and key not in r['tr']
        v=b['opposite'] if opp else b['pool'][r['k']]
        assert a[1]<=v['cap']+1e-8
        r['tr'][key]=dict(v=v,s=next(iter(v['legs'])),d=-1 if opp else r['d'],ref=ref,t=t,a=a[1],w=a[1]-a[0],target=692)
        if not self.wide and self.select()[6]==key:
            assert self.sent is None and not q.portfolio.invested and q.portfolio.cash>=a[1]+1
            self.sent=key
            q.send(v,1)
    def select(self):
        r=self.r
        return routes(r['d'],r['tag'],r['alarm'],r['e'],r['persist'],r['back'])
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
            self.freeze(q,data,liquid)
        r=self.r
        if not r:return
        m=mins(t);b=r['b'];tr=r['tr']
        if m>=632 and b['actual']:
            ref=ent.mid(q,data,b['s'])
            if m==632:
                assert b['actual']==r['k']
                self.enter(q,'b',m,q.shot(data,r['s']),ref)
                if 'put' in r:
                    a=q.shot(data,r['put'])
                    if ok(a,b['opposite']['cap'],liquid,r['pw']):
                        r['err']='ok'
                        self.enter(q,'i',m,a,ref)
            if m==633 and ref and r['tag'] and r['d']==1 and r['alarm']:
                a=q.shot(data,r['s'])
                if q.original_ok(data,b) and ok(a,b['limit'],liquid,tr['b']['w']):self.enter(q,'c',m,a,ref)
                if 'i' in tr:
                    a=q.shot(data,r['put'])
                    if ok(a,b['opposite']['cap'],liquid,tr['i']['w']):self.enter(q,'p',m,a,ref)
            if m==637:
                bars=r['bars']
                r['e']=stage(bars,m,tr['b']['ref'],r['d'])[0]
                if 628 in bars and 637 in bars:
                    diff=(bars[637][2]-bars[628][2])*r['d']
                    r['persist']=diff<0;r['back']=diff>0
                a=q.shot(data,r['s'])
                if ref and q.original_ok(data,b) and ok(a,b['limit'],liquid,tr['b']['w']):r['pre']=a[1]-a[0]
            if m==638 and 'pre' in r and ref:
                a=q.shot(data,r['s'])
                if q.original_ok(data,b) and ok(a,b['limit'],liquid,r['pre']):self.enter(q,'w',m,a,ref)
            if m==692:r['px']=ref
            self.watch(q,data,m,ref)
        if t==1259:self.record(q)
    def record(self,q):
        r=self.r;tr=r['tr']
        assert self.sent is None
        if 'b' in tr:
            assert r['b']['closed'] and mins(r['b']['baseEnd'])==tr['b']['end'][3]
            for j in range(1 if r['name']=='NVDA' else 2):
                for i,k in enumerate(self.select()):
                    if k in tr:
                        a,b,w,end,lag=tr[k]['end']
                        self.net[j][i].append(b-a-2)
        def scaled(v):return round(10000*v) if v else 0
        def px(t):
            z=r['bars'].get(t)
            return scaled(z[4 if t==571 else 2]) if z else 0
        header=[q.signal[0],r['name'],r['d'],r['tag'],round(float(r['s'].id.strike_price)*1000),r['e'],int(r['alarm']),int(r['persist']),int(r['back']),r['pk'],r['err']]
        if 'b' in tr and (r['tag'] or r['e']==1):
            header.extend([px(i) for i in (571,628,631,632,637,638)]+[scaled(r.get('px'))])
        self.logs.append('/'.join([join(header)]+[join(tr[k]['end']) if k in tr else '-' for k in 'bwicp']))
        self.r=None
    def finish(self,q):
        assert self.r is None and self.sent is None
        for j in range(2):
            for k in range(3):
                q.set_runtime_statistic('v'+str(self.wide)+str(j)+str(k),';'.join(join([len(v),sum(v),min(v,default=0)]) for v in self.net[j][k*4:k*4+4]))
        text='|'.join(self.logs)
        u=str(self.wide)
        q.set_runtime_statistic('hash'+u,hashlib.sha256(text.encode()).hexdigest()[:16])
        q.set_runtime_statistic('size'+u,str(len(text)))
        for i in range(0,len(text),800):q.log('MV17'+u+' %04d '%(i//800)+text[i:i+800])

