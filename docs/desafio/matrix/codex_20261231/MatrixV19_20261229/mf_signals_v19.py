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


def pairwise(a,b):
    u,v=a['b'],b['b']
    if u.get('dates') is None or u['dates']!=v.get('dates'):return 2000001
    x,y=[np.diff(t['past13'])/np.asarray(t['past13'][:-1]) for t in (u,v)]
    if min(np.std(x),np.std(y))<=1e-14:return 2000001
    z=float(np.corrcoef(x,y)[0,1])
    return int(z*1000000) if math.isfinite(z) else 2000001
def sectorok(a,b):
    x,y=a['sec'],b['sec']
    return x!=0 and y!=0 and (x<0 or y<0 or x!=y)
def select(rows,mask,ex,used,prior,extra,cap):
    if not rows:return []
    picks=[];left=cap-used
    for i,r in enumerate(rows[:1 if mask<0 else (4 if mask&1 else 2)]):
        if i and not picks:break
        if r['name'] in prior or (ex and r['name']=='NVDA'):continue
        if r['tag'] and r['d']>0 and r['alarm']:continue
        k='b' if r['tag'] else 'w'
        if k not in r['tr'] or (k=='w' and r['e']!=1):continue
        if i and picks[0][1]!=k:continue
        if mask>=0 and mask&2 and any(not sectorok(r,v) or abs(r['cs'][v['rank']])>=700000 for v,_ in picks):continue
        p=r['tr'][k]['a']
        if p>left+1e-8:continue
        left-=p
        picks.append((r,k))
    if picks and mask>=0 and mask&4 and not extra:
        r,k=max(picks,key=lambda item:item[0]['tr'][item[1]]['score'])
        z=r['tr'][k]
        if z['score']>0 and z['deep'] and z['a']<=left+1e-8:picks.append((r,k))
    return picks
class Study:
    def __init__(self):
        self.logs=[]
        self.books=[[[] for m in range(17)] for j in range(2)]
        self.a=[];self.bars={}
    def reset(self):
        assert not self.a
        self.bars={};self.used={(j,m):[0,set(),False] for j in range(2) for m in range(-1,16)}
    def bar(self,q,data,t):
        for s in set(q.us.values())|set(q.univ):
            a=data.bars.get(s)
            if a and a.end_time==q.time and not a.is_fill_forward:
                self.bars.setdefault(s,{})[t]=(float(a.high),float(a.low),float(a.close),int(a.volume),float(a.open))
    def freeze(self,q,data,pm):
        assert not self.a
        orig=q.work[q.signal[1]] if not pm else None
        rows=[orig] if orig and orig['pick'] else q.ranks
        for idx,b in enumerate(rows):
            k=b['pick'] if b is orig else b['rep']
            v=b['pool'][k];s=next(iter(v['legs']))
            h=b['past13'] if 'past13' in b else q.hist[b['k']][-21:]
            bars=self.bars.get(b['s'],{})
            d=b['d']
            alarm=628 in bars and 631 in bars and round((bars[631][2]-bars[628][2])*d*1e6)<0
            r=dict(b=b,k=k,v=v,s=s,bars=bars,name=b['k'],d=d,tag=scanner(h,d),alarm=alarm,e=-1,tr={},rank=idx,sec=q.sec19.get(b['s'],-1),sent=0)
            r['cs']=[pairwise(r,v) for v in self.a]
            r['deep']=self.deep(q,data,r,q.shot(data,s))
            self.a.append(r)
    def deep(self,q,data,r,qt):
        return bool(qt and qt[2]>=2 and q.depth(data,r['v'])>=2)
    def enter(self,q,data,r,key,m,qt,ref,deep):
        assert ref and qt and qt[1]<=r['v']['cap']+1e-8
        w=qt[1]-qt[0]
        score=round((float(r['v']['usd'])-w-2)*100000)
        r['tr'][key]=dict(t=m,a=qt[1],w=w,ref=ref,target=692,deep=deep and self.deep(q,data,r,qt),score=score,out=[])
    def watch(self,q,data,r,key,v,m,ref):
        if len(v['out'])==2 or m<=v['t']:return
        if m<v['target']:
            if ref and (ref/v['ref']-1)*r['d']>=r['b']['vol']*math.sqrt(60/390):v['target']=m+1
            return
        qt=q.shot(data,r['s'])
        if not qt:return
        n=min(int(data.quote_bars[r['s']].last_bid_size),2-len(v['out']))
        for _ in range(n):
            unit=len(v['out'])
            v['out'].append([qt[0],qt[1]-qt[0],m,m-v['target']])
            if r['sent']>unit and key==r['sendkey']:
                assert q.portfolio[r['s']].quantity==r['sent']-unit
                q.send(r['v'],-1)
    def handle(self,q,data,r,m,liquid):
        b=r['b'];tr=r['tr']
        if m<632 or not b['actual']:return
        ref=ent.mid(q,data,b['s'])
        if m==632:
            assert b['actual']==r['k']
            self.enter(q,data,r,'b',m,q.shot(data,r['s']),ref,r['deep'])
        if m==637:
            r['e']=stage(r['bars'],m,tr['b']['ref'],r['d'])[0]
            a=q.shot(data,r['s'])
            if ref and q.original_ok(data,b) and ok(a,b['limit'],liquid,tr['b']['w']):
                r['pre']=a[1]-a[0];r['predeep']=self.deep(q,data,r,a)
        if m==638 and 'pre' in r and ref:
            a=q.shot(data,r['s'])
            if q.original_ok(data,b) and ok(a,b['limit'],liquid,r['pre']):
                self.enter(q,data,r,'w',m,a,ref,r['predeep'])
        for key,v in tr.items():self.watch(q,data,r,key,v,m,ref)
    def run(self,q,data,m,pm,liquid):
        if m==631:self.freeze(q,data,pm)
        if not self.a:return
        for r in self.a:self.handle(q,data,r,m,liquid)
        if m in (632,638):
            if (m==632)==bool(self.a[0]['tag']):
                for j in range(2):
                    for mask in range(8 if pm else -1,16):
                        x=self.used[j,mask]
                        orders=select(self.a,mask,j,*x,q.signal[5])
                        for r,k in orders:
                            v=r['tr'][k]
                            assert v['t']==m
                            unit=int(r['name'] in x[1])
                            x[0]+=v['a'];x[1].add(r['name'])
                            if unit:
                                assert not x[2]
                                x[2]=True
                            assert x[0]<=q.signal[5]+1e-8
                            self.books[j][mask+1].append((v,unit))
                            if j==0 and mask==15:
                                assert q.portfolio.cash>=v['a']+1
                                r['sent']+=1;r['sendkey']=k
                                q.send(r['v'],1)
        if m==749:
            first=self.a[0]
            potential=bool(('b' in first['tr'] and first['tag'] and not(first['alarm'] and first['d']>0)) or ('w' in first['tr'] and first['e']==1 and not first['tag']))
            if pm:self.cpm=getattr(self,'cpm',0)+1
            for r in self.a:
                if (pm or r['rank']>=2) and not potential:
                    assert not r['sent']
                    continue
                def render(k):
                    if (pm or r['rank']>=2) and k!=('b' if r['tag'] else 'w'):return '-'
                    if k not in r['tr']:return '-'
                    v=r['tr'][k];out=v['out']
                    assert out
                    return join([v['a'],v['w'],int(v['deep']),v['score']]+out[0]+(out[1] if len(out)>1 and out[0]!=out[1] else []))
                h=[q.signal[0],int(pm),r['rank'],r['name'],r['d'],r['tag'],round(float(r['s'].id.strike_price)*1000),r['e'],int(r['alarm']),r['sec']]+r['cs']
                self.logs.append('/'.join([join(h),render('b'),render('w')]))
                if r['sent']:assert not q.portfolio[r['s']].invested
            self.a=[]
    def finish(self,q):
        assert not self.a
        for j in range(2):
            for k in range(5):
                out=[]
                for rows in self.books[j][k*4:k*4+4]:
                    pn=[v['out'][unit][0]-v['a']-2 for v,unit in rows]
                    out.append(join([len(pn),sum(pn),min(pn,default=0)]))
                q.set_runtime_statistic('m'+str(j)+str(k),';'.join(out))
        raw='|'.join(self.logs).encode()
        s=raw.decode()
        q.set_runtime_statistic('rankpm',str(getattr(self,'cpm',0)))
        q.set_runtime_statistic('len19',str(len(s)))
        q.set_runtime_statistic('sig19','t'+str(int(hashlib.sha256(raw).hexdigest()[:12],16)))
        for i in range(0,len(s),800):q.log('MV19 %04d '%(i//800)+s[i:i+800])

