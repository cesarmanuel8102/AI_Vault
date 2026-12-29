import numpy as np
from collections import Counter
import hashlib,math
import mf_signals_entry as ent
import mf_signals_learn as ten
def pick(pool,j):
    return min((r for r in pool if not(j and r['name']=='NVDA')),key=lambda r:(-r['p'][j],r['name']))
def extend(last,ask):
    if len(last)!=3 or any(a is None for a in last):return False
    a,b,c=last
    return c[0]-ask>2 and a[0]<b[0]<c[0] and 0<a[2]<b[2]<c[2] and 0<b[1]-a[1]<c[1]-b[1]
def p75(hist):
    return np.percentile(hist[-20:],75) if len(hist)>=20 else float('inf')
def path(r,j,m):
    if m&4 and r['fast'][j]:return 'F'
    return 'T' if m&8 and r['d'] else 'H'
def qty(r,j,m):
    if not r['ok'] or (m&4 and r['p'][j]<=0):return 0
    return 1+int(bool(m&2 and r['two'] and r['big'][j]))
def mins(t):return t//100*60+t%100
def join(x):return ','.join(map(str,x))
def exitstr(a):
    return join([a[0][0],a[0][1],a[0][2],a[1][1],a[1][2]]+([a[2][1],a[2][2]] if a[2][0]!=a[0][0] else [])+([a[3][1]] if a[3][0]!=a[1][0] else []))
def exits(r,k):
    seq=r['seq']
    idx=next(i for i,v in enumerate(seq) if v[0]>=r[k])
    first=seq[idx];later=seq[idx+1]
    second=first if first[3]>=2 else later
    last=later if later[3]>=2 else seq[idx+2]
    return first,later,second,last
class Study:
    def __init__(self):
        self.entry=ent.Study()
        self.exit=ten.School()
        self.hist=[[],[]]
        self.rows=[]
        self.logs=[]
        self.net=[[[] for _ in range(16)] for _ in range(2)]
        self.uses=Counter()
        self.sent=None
    def freeze(self,q,data,liquid):
        base=q.work[q.signal[1]]
        origin=base if base['pick'] else q.newpick
        self.rows=[]
        if origin is None:return
        cand=[]
        if base['pick']:
            cand.append((base,base['pick']))
            for b in q.more:
                q.choose(data,b)
                for k,v in b['pool'].items():
                    if v.get('usd') is None:continue
                    sym=next(iter(v['legs']))
                    if liquid(q.shot(data,sym)):
                        cand.append((b,k))
                        break
        else:cand=[(b,b['rep']) for b in q.probes if b['rep']]
        for b,k in cand:
            s=next(iter(b['pool'][k]['legs']))
            a=q.shot(data,s)
            if not a:continue
            if 'x11' not in b:
                raw=ent.capture(q,data,b,s,self.entry.early,329)
                if not raw[3]:continue
                b['x11']=[ent.features(raw,None)]*2
            if b['x11'][0] is None:
                self.uses['missing']+=1
                if b is not origin:continue
            pred=[]
            for j,book in enumerate(self.entry.books):
                y=ent.predict(book.model,b['x11'][j],b['k'])[1]
                pred.append(y if y is not None else 0.)
            assert all(t['name']!=b['k'] for t in self.rows)
            r=dict(b=b,s=s,k=k,name=b['k'],a=a,p=pred,flags=int(b is origin),big=[int(v>max(0,p75(h))) for v,h in zip(pred,self.hist)],depth=int(q.depth(data,b['pool'][k])),ok=False,two=False,fast=[0,0],alt=[0,0],trig=0,d=False,seq=[],trail=[],H=692,T=692,F=648,prev=None,ask=None,early=None,x=None)
            self.rows.append(r)
        self.base=next(r for r in self.rows if r['flags']==1)
        self.nr=1 if self.base['name']=='NVDA' else 2
        self.rank=[]
        for j in range(self.nr):
            best=pick(self.rows,j)
            best['flags']+=2<<j
            self.rank.append(best)
            self.hist[j].append(self.base['p'][j])
        self.uses['days']+=1
    def enter(self,q,data,liquid):
        for r in self.rows:
            s,b,k=r['s'],r['b'],r['k']
            a=q.shot(data,s)
            spot=ent.mid(q,data,b['s'])
            if r['flags']&1:
                ok=bool(b['actual'])
                if ok:
                    assert b['actual']==k and spot and a and b['ref']==spot
                    self.exit.official=r['name']
            elif 'ok' in b:ok=b['ok']
            else:ok=spot and q.original_ok(data,b) and liquid(a,r['a'][1]-r['a'][0]) and a[1]<=b['limit']+1e-8
            if not ok:continue
            b['ref']=spot
            dep=min(r['depth'],int(q.depth(data,b['pool'][k])),a[2],r['a'][2])
            two=bool(dep>=2 and 2*max(a[1],r['a'][1])<=b['limit']+1e-8)
            r.update(ok=True,two=two,entry=a[1],width=a[1]-a[0])
            if r is self.rank[0]:
                units=qty(r,0,15)
                if units:
                    assert self.sent is None and not q.portfolio.invested and q.portfolio.cash>=units*(a[1]+1)
                    self.sent=(r,units)
                    for _ in range(units):q.send(b['pool'][k],1)
    def watch(self,q,data,t):
        m=mins(t)
        for r in self.rows:
            if not r['ok']:continue
            b,s=r['b'],r['s']
            px=ent.mid(q,data,b['s'])
            a=q.shot(data,s)
            if m<=692 and not r['trig']:
                bar=data.bars.get(s)
                r['trail'].append((a[0],a[0]+a[1],a[2]) if a and a[2]>0 and bar.end_time==q.time else None)
                r['trail']=r['trail'][-3:]
                if m<692 and px and (px/b['ref']-1)*b['d']>=b['vol']*math.sqrt(60/390):
                    r['trig']=t
                    r['H']=m+1
                    r['T']=min(m+6,692)
                    r['d']=extend(r['trail'],r['entry'])
            if t==1037:r['early']=px
            if t==1042:r.update(prev=px,ask=a[1]/100 if a else None)
            if t==1047 and not r['trig'] and px and round((px-b['ref'])*b['d']*100,7)<=0:
                b['early10']=r['early']
                x=ten.features(q,data,b,s,r['entry'],r['prev'],r['ask'])
                r['x']=x
                vals=self.exit.forecast(q,x)
                for j in (0,1):
                    r['fast'][j]=1-ten.keep(vals[6*j+3])
                    r['alt'][j]=1-ten.keep(vals[6*j+5])
            if not a:continue
            dep=int(data.quote_bars[s].last_bid_size)
            r['seq'].append((m,a[0]-r['entry']-2,r['width']+a[1]-a[0],dep))
            if self.sent and self.sent[0] is r and m>=r[path(r,0,15)]:
                units=self.sent[1]
                assert q.portfolio[s].quantity==units and not q.transactions.get_open_orders(s)
                for _ in range(min(units,dep)):q.send(b['pool'][r['k']],-1)
                self.sent=(r,units-dep) if units>dep else None
    def record(self,q):
        assert self.sent is None
        if not self.rows:return
        result=[]
        for r in self.rows:
            info=[r['name'],r['flags'],round(10000*r['p'][0]),round(10000*r['p'][1])]
            if not r['ok']:
                result.append(join(info));continue
            b=r['b']
            h=exits(r,'H')
            if r is self.base:
                assert b['closed'] and mins(b['baseEnd'])==h[0][0]
                if r['x'] is not None:
                    self.exit.batch.append(('O',r['name'],r['x'],h[0][1],exits(r,'F')[0][1],None))
            if not r['flags']:
                result.append(join(info+[h[0][1]]));continue
            # path summary contains only net results and costs
            flags=sum(int(v)<<j for j,v in enumerate([r['two'],*r['big'],*r['fast'],*r['alt'],r['d']]))
            header=join(info+[h[0][1],flags,r['entry'],r['trig']])
            chunks=[header]
            for key in 'HFT':
                if (key=='F' and not any(r['fast']+r['alt'])) or (key=='T' and r['H']==r['T']):
                    chunks.append('');continue
                a,l,b2,l2=exits(r,key)
                chunks.append(join([a[0],a[1],a[2],l[1]]+([b2[1],b2[2],l2[1]] if b2!=a or l2!=l else [])))
            result.append('/'.join(chunks))
        self.logs.append(str(q.signal[0])+';'+ ';'.join(result))
        for j in range(self.nr):
            for mask in (0,1,2,4,8,3,5,6,7,9,10,11,12,13,14,15):
                r=self.rank[j] if mask&1 else self.base
                n=qty(r,j,mask)
                if n:
                    first,_,second,_=exits(r,path(r,j,mask))
                    self.net[j][mask].append(first[1]+(n-1)*second[1])
        self.rows=[]
    def step(self,q,data,t,structure,liquid,call):
        if t in (1042,1047):ten.snapshot(q,data,t)
        self.entry.pre(q,data,t,structure,liquid,call)
        self.entry.follow(q,data,t,liquid)
        if t==1031 and q.assess and q.signal:self.freeze(q,data,liquid)
        if self.rows:
            if t==1032:self.enter(q,data,liquid)
            if t>1032:self.watch(q,data,t)
            if t==1259:self.record(q)
        if t>=1030:self.exit.watch(q,data,t,structure,liquid,call)
    def finish(self,q):
        assert not self.rows and not self.sent
        for j in range(2):
            for k in range(4):
                q.set_runtime_statistic('arms'+str(j)+str(k),';'.join(join([len(v),sum(v),min(v,default=0)]) for v in self.net[j][k*4:k*4+4]))
        q.set_runtime_statistic('learn12',join([len(self.entry.books[0].h),len(self.entry.books[1].h),len(self.exit.history),self.uses['days'],self.uses['missing']]))
        text='|'.join(self.logs)
        q.set_runtime_statistic('mtHash',hashlib.sha256(text.encode()).hexdigest()[:14])
        q.set_runtime_statistic('pieces',str((len(text)+799)//800))
        q.set_runtime_statistic('chars',str(len(text)))
        for i in range(0,len(text),800):q.log('MV12 %04d '%(i//800)+text[i:i+800])

