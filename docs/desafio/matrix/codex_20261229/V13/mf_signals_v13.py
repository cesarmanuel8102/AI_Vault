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
def orb(bars,d):
    if len(bars)!=60:return -1
    x=[bars[i] for i in range(571,631)]
    level=max(d*(b[0] if d>0 else b[1]) for b in x[:15])
    vol=sum(b[3] for b in x[:15])
    if not vol:return -1
    tag=0
    for n in range(20,61,5):
        if x[n-1][2]*d>level:
            tag=1
            if sum(b[3] for b in x[n-5:n])*2>=vol:return 2
    return tag
def touch(d,ref,vol,hi,lo):
    level=vol*math.sqrt(60/390)
    a,b=sorted([d*(v/ref-1) for v in [hi,lo]])
    return -1 if a<=-level else int(b>=level)
def stats(rows):return [len(rows),sum(x[2] for x in rows),sum(x[3] for x in rows)]
def memory(p):return int(p[0]>=5 and min(p[1:])>0)
def votes(r,j,mask):return sum((mask>>i)&x for i,x in enumerate(r['features'][j]))
def choose(pool,j,m):
    return min(pool,key=lambda r:(-votes(r,j,m),-r['p'][j],r['name']))
def plans(rows,j,base):
    pool=[r for r in rows if not(j and r['name']=='NVDA')]
    rank=[choose(pool,j,m) for m in range(8)]
    top=rank[-1]
    return [base,base if base['p'][j]>0 else None]+rank+[base if votes(base,j,m)==bin(m).count('1') else None for m in range(1,8)]+[top if votes(top,j,7)>=v else None for v in (2,3)]+[base if base['orb']>=1 else None,base if memory(base['own']) else None,base if memory(base['fam'][j]) else None]
class Study:
    def __init__(self):
        self.entry=ent.Study()
        self.rows=[]
        self.logs=[]
        self.net=[[[] for _ in range(22)] for _ in range(2)]
        self.uses=Counter()
        self.sent=None
        self.past=[]
        self.bars={}
        self.batch=[]
    def bar(self,q,data,t):
        if getattr(self,'today',None)!=q.day:
            self.today=q.day
            self.bars={}
        m=mins(t)
        for s in set(q.us.values())|set(q.univ):
            a=data.bars.get(s)
            if a and a.end_time==q.time and not a.is_fill_forward:
                self.bars.setdefault(s,{})[m]=(float(a.high),float(a.low),float(a.close),int(a.volume))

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
            name=b['k']
            h=b['past13'] if 'past13' in b else q.hist[name][-21:]
            tag=scanner(h,b['d'])
            e=orb(self.bars.get(b['s'],{}),b['d']) if getattr(self,'today',None)==q.day else -1
            his=[x for x in self.past if 0<q.c['sessions']-x[0]<=60 and ent.family(x[1])==ent.family(name)]
            own=stats([x for x in his if x[1]==name])
            fam=[stats([x for x in his if x[1]!=name and not(j and x[1]=='NVDA')]) for j in (0,1)]
            features=[[int(tag>0),int(e==2),memory(own if own[0]>=5 else fam[j])] for j in (0,1)]
            r=dict(b=b,s=s,k=k,name=name,a=a,p=pred,flags=int(b is origin),ok=False,H=692,tag=tag,orb=e,own=own,fam=fam,features=features)
            self.rows.append(r)
        self.base=next(r for r in self.rows if r['flags']==1)
        self.nr=1 if self.base['name']=='NVDA' else 2
        self.picks=[plans(self.rows,j,self.base) for j in range(self.nr)]
        for j,pp in enumerate(self.picks):
            pp[2]['flags']+=2<<j
            pp[9]['flags']+=8<<j
            if pp[1]:self.base['flags']+=32<<j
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

            elif 'ok' in b:ok=b['ok']
            else:ok=spot and q.original_ok(data,b) and liquid(a,r['a'][1]-r['a'][0]) and a[1]<=b['limit']+1e-8
            if not ok:continue
            b['ref']=spot
            r.update(ok=True,entry=a[1],width=a[1]-a[0])
            if r is self.picks[0][9]:
                assert self.sent is None and not q.portfolio.invested and q.portfolio.cash>=a[1]+1
                self.sent=r
                q.send(b['pool'][k],1)
    def watch(self,q,data,t):
        m=mins(t)
        for r in self.rows:
            if not r['ok'] or 'real' in r:continue
            b,s=r['b'],r['s']
            if m<r['H']:
                px=ent.mid(q,data,b['s'])
                if px and (px/b['ref']-1)*b['d']>=b['vol']*math.sqrt(60/390):r['H']=m+1
                continue
            a=q.shot(data,s)
            if not a:continue
            r['real']=[a[0]-r['entry']-2,r['entry'],r['width']+a[1]-a[0],m,m-r['H']]
            if self.sent is r:
                assert q.portfolio[s].quantity==1 and not q.transactions.get_open_orders(s)
                q.send(b['pool'][r['k']],-1)
                self.sent=None
    def record(self,q):
        assert self.sent is None
        if not self.rows:return
        out=[]
        for r in self.rows:
            if r['ok']:
                assert 'real' in r
                if r is self.base:
                    assert r['b']['closed'] and mins(r['b']['baseEnd'])==r['real'][3]
            out.append(join([r['name'],r['flags'],r['b']['d'],round(r['p'][0]*1e6),round(r['p'][1]*1e6),r['tag'],r['orb'],*r['own'],*r['fam'][0],*r['fam'][1],*r.get('real',[])]))
        self.logs.append(str(q.signal[0])+';'+';'.join(out))
        for j,plans0 in enumerate(self.picks):
            for k,r in enumerate(plans0):
                if r and r['ok']:self.net[j][k].append(r['real'][0])
        self.rows=[]
    def step(self,q,data,t,structure,liquid,call):
        self.entry.pre(q,data,t,structure,liquid,call)
        self.entry.follow(q,data,t,liquid)
        if t==1031 and q.assess and q.signal:self.freeze(q,data,liquid)
        if self.rows:
            if t==1032:self.enter(q,data,liquid)
            if t>1032:self.watch(q,data,t)
        if t==1032:
            self.batch=[r for r in self.rows if r['ok']] if q.assess else self.entry.pending[:]
        if 1032<t<=1132:
            for r in self.batch:
                if r.get('touch'):continue
                b=r['b']
                a=data.bars.get(b['s'])
                if not a or a.is_fill_forward or a.end_time!=q.time:r['gap13']=True
                else:r['touch']=touch(b['d'],b['ref'],b['vol'],float(a.high),float(a.low))
        if t==1259:
            n=q.c['sessions']
            self.past=[x for x in self.past if n-x[0]<60]
            for r in self.batch:
                if r.get('gap13') or 'touch' not in r or not ('real' in r or 'end' in r):
                    self.uses['gap']+=1
                    continue
                net=r['real'][0] if 'real' in r else r['end'][1]-r['ask']-2
                self.past.append((n,r['b']['k'],net,r['touch']))
                self.uses['labels']+=1
            self.batch=[]
            self.record(q)
    def finish(self,q):
        assert not self.rows and not self.sent
        for j in range(2):
            for k in range(6):
                q.set_runtime_statistic('arms'+str(j)+str(k),';'.join(join([len(v),sum(v),min(v,default=0)]) for v in self.net[j][k*4:k*4+4]))
        q.set_runtime_statistic('learn13',join([len(self.entry.books[0].h),len(self.entry.books[1].h),self.uses['labels'],self.uses['gap'],self.uses['days'],self.uses['missing']]))
        text='|'.join(self.logs)
        q.set_runtime_statistic('mtHash',hashlib.sha256(text.encode()).hexdigest()[:14])
        q.set_runtime_statistic('pieces',str((len(text)+799)//800))
        q.set_runtime_statistic('chars',str(len(text)))
        for i in range(0,len(text),800):q.log('MV13 %04d '%(i//800)+text[i:i+800])
