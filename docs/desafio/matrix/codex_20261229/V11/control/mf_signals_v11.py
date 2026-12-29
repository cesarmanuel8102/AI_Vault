import math
import numpy as np
from collections import Counter,defaultdict
from datetime import timedelta
from math import sqrt,exp,log,erfc,isfinite
import hashlib
arms=['B','R','F','O','RFO','FIX','PERM']
def family(k):
    if k in 'SPY QQQ IWM DIA XLK XLC XLRE XLE XLF XLB XLY XLP XLU XLI XLV EEM EFA'.split():return 1
    if k in ('TLT','HYG'):return 2
    if k in ('GLD','SLV','USO'):return 3
    return 0
def cdf(x):return erfc(-x/sqrt(2))/2
def inv(s,k,m,d,left):
    if min(s,k,m,left)<=0 or not max(d*(s-k),0)<m<(s if d==1 else k):return 0.
    a,b=0.,6.
    for _ in range(40):
        w=(a+b)/2
        z=log(s/k)/w+w/2
        v=d*(s*cdf(d*z)-k*cdf(d*(z-w)))
        if v>m:b=w
        else:a=w
    return round((a+b)/2*sqrt(390*252/left),8)
def norm(x):
    # Normal CDF, vector approximation
    a=np.abs(x)
    t=1/(1+.2316419*a)
    p=.3989422804014327*np.exp(-.5*a*a)*t*(.319381530+t*(-.356563782+t*(1.781477937+t*(-1.821255978+1.330274429*t))))
    return np.where(x>=0,1-p,p)
def unpack(r):
    _,k,d,s,k0,b,a,left,vol,x,rel=r[:11]
    return k,d,s/10000,k0/1000,b/100,a/100,left,vol/1e7,x/1e5,rel
def scenario(r):
    k,d,s,strike,b,a,left,vol,x,rel=unpack(r)
    ask,be,ae,se,dt=r[11:16]
    if se<=0:return None
    end=se/10000
    i=inv(s,strike,(b+a)/2,d,left)
    j=inv(end,strike,(be+ae)/200,d,left-dt)
    return (r[0],d*(end/s-1)/vol,dt,j/i if i and j else 1.,family(k),int(not(i and j)))
def scenes(hist):
    if not hist:return None
    days,mov,dt,ratio,fam,bad=np.array(hist).T
    counts=Counter(days)
    w=np.array([1/counts[t] for t in days])/len(counts)
    pv=ratio.copy()
    rng=np.random.default_rng(11230+len(hist))
    for g in range(8):
        idx=np.where((fam*2+(dt>30))==g)[0]
        pv[idx]=ratio[rng.permutation(idx)]
    return mov,dt,np.array([ratio,np.ones_like(ratio),pv]),w
def features(r,hist):
    k,d,s,strike,b,a,left,vol,x,rel=unpack(r)
    iv=inv(s,strike,(b+a)/2,d,left)
    core=[d,x,vol,a*100,(a-b+.02)/a,d*(s-strike)/s/vol,iv,int(not iv)]
    relx=[rel/1e5 if rel!='-' else 0.,int(rel=='-')]
    ev=[0.]*3
    delta=gamma=move=0.
    if iv:
        t=iv*sqrt(left/(390*252))
        z=log(s/strike)/t+t/2
        delta=d*cdf(d*z)
        gamma=exp(-.5*z*z)/sqrt(2*math.pi)/s/t
        if hist is not None:
            m,dt,vr,wt=hist
            shift=m*s*vol*d
            move=float(wt@shift)
            end=np.maximum(s+shift,.0001)
            sigma=vr*iv*np.sqrt(np.maximum(left-dt,1)/(390*252))
            z=np.log(end/strike)/sigma+sigma/2
            mid=d*(end*norm(d*z)-strike*norm(d*(z-sigma)))
            cash=100*(np.maximum(mid-(a-b)/2,0)-a)-2
            ev=list(cash@wt)
    return [round(float(v),6) for v in core+relx+ev+[int(not iv or hist is None),delta,gamma,move]]
def inputs(rows):
    if not rows:return None
    counts=Counter(r[0] for r in rows)
    if len(counts)<20:return None
    w=np.array([1/counts[r[0]] for r in rows])
    X=np.array([r[2] for r in rows])
    y=np.array([r[3] for r in rows])
    mu=np.average(X,weights=w,axis=0)
    sd=np.sqrt(np.average((X-mu)**2,weights=w,axis=0))
    sd[sd<1e-9]=1.
    return w,(X-mu)/sd,y,mu,sd,np.array([family(r[1]) for r in rows])
core=list(range(8))
design=[core,core+[8,9],core,core+[10,13],core+[8,9,10,13],core+[11,13],core+[12,13]]
def predict(model,x,key):
    if model is None or x is None:return [None]*len(arms)
    w,z,y,mu,sd,labels=model
    avg=np.average(y,weights=w)
    p=(np.array(x)-mu)/sd
    keep=labels==family(key)
    values=[]
    for name,ix in zip(arms,design):
        a=z[:,ix]
        b=np.linalg.solve(a.T@(w[:,None]*a)+20*np.eye(len(ix)),a.T@(w*(y-avg)))
        v=avg+p[ix]@b
        if name in ('F','RFO') and keep.any():
            residual=(y-avg-a@b)[keep]
            u=np.column_stack((np.ones(keep.sum()),a[keep]))
            corr=np.linalg.solve(u.T@(w[keep,None]*u)+20*np.eye(u.shape[1]),u.T@(w[keep]*residual))
            v+=np.r_[1.,p[ix]]@corr
        values.append(round(float(v),4))
    return values
class Book:
    def __init__(self):
        self.h=[]
        self.sc=[]
        self.pred={}
        self.X={}
    def begin(self,t):
        assert not self.h or self.h[-1][0]<t
        self.ctx=scenes(self.sc)
        self.model=inputs(self.h)
    def finish(self,r,x):
        if not r[3]:return
        self.h.append((r[0],r[1],x,r[12]-r[11]-2))
        sc=scenario(r)
        if sc is not None:self.sc.append(sc)
def mid(q,data,s):
    a=q.quote(data,s)
    return sum(a)/2 if a else None
def capture(q,data,b,s,early,left):
    name=b['k']
    spot=mid(q,data,b['s'])
    a=q.shot(data,s)
    if not a:return None
    d=b['d']
    other=q.us['QQQ' if name=='SPY' else 'SPY']
    bench=mid(q,data,other)
    before=early.get(b['s'])
    prior=early.get(other)
    rel=round(1e7*d*(spot/before-bench/prior)) if spot and before and prior and bench else '-'
    op=q.op.get(name) if name in q.us else q.opend.get(b['s'])
    vol=b['vol']
    x=round(d*(spot/op-1)/vol*1e5) if spot and op else 0
    return [int(q.day.strftime('%y%m%d')),name,d,round(spot*1e4) if spot and op else 0,round(float(s.id.strike_price)*1000),*a[:2],left,round(vol*1e7),x,rel]
def act(y):return int(y is None or y>0)
class Study:
    def __init__(self):
        self.cap=None
        self.warm=[]
        self.logs=[]
        self.books=[Book(),Book()]
        self.pending=[]
        self.seen=set()
        self.signals=[]
        self.early={}
        self.c=Counter()
    def pre(self,q,data,hm,structure,liquid,call):
        if hm==1026:
            self.early={s:mid(q,data,s) for s in set(q.us.values())|set(q.univ)}
        if hm==1030:
            assert not self.pending
            self.seen=set()
            if not q.assess:self.prepare(q,data,structure,call)
        if hm!=1031:return
        cand=[]
        if not q.assess:
            for b in self.warm:
                if not self.admissible(q,data,b):continue
                for sym in b['syms']:
                    a=q.shot(data,sym)
                    if liquid(a) and a[1]<=self.cap+1e-8:
                        b.update(sel=sym,spread=a[1]-a[0])
                        cand.append((b,sym,False))
                        break
        elif q.signal:
            old=q.work[q.signal[1]]
            if old['pick']:
                cand.append((old,next(iter(old['pool'][old['pick']]['legs'])),True))
            for b in q.probes:
                if b['rep']:cand.append((b,next(iter(b['pool'][b['rep']]['legs'])),b is q.newpick))
        if not cand:return
        for book in self.books:book.begin(q.day.year*10000+q.day.month*100+q.day.day-20000000)
        end=q.securities[q.us['SPY']].exchange.hours.get_next_market_close(q.time,False)
        left=int((end-q.time).total_seconds()/60)
        assert 61<left<390
        for b,s,top in cand:
            r=capture(q,data,b,s,self.early,left)
            assert r is not None
            b['r11']=r
            b['x11']=[features(r,book.ctx) if r[3] else None for book in self.books]
            if top:
                b['p11']=[predict(book.model,x,r[1]) for book,x in zip(self.books,b['x11'])]
                self.c['frozen']+=1
    def openrow(self,q,b,s,a,src):
        k=b['k']
        if k in self.seen:return
        self.seen.add(k)
        self.pending.append(dict(b=b,s=s,ask=a,src=src))
        if src=='O':
            if act(b['p11'][0][4]):q.send(b['pool'][b['actual']],1)
    def follow(self,q,data,hm,liquid):
        if hm==1032:
            if not q.assess:
                for b in self.warm:
                    if 'sel' not in b or not self.admissible(q,data,b):continue
                    a=q.shot(data,b['sel'])
                    spot=mid(q,data,b['s'])
                    if not spot or not liquid(a,b['spread']) or a[1]>self.cap+1e-8:continue
                    b['ref']=spot
                    self.openrow(q,b,b['sel'],a[1],'W')
            elif q.signal:
                b=q.work[q.signal[1]]
                if not b['actual']:b=q.newpick
                if b and b['actual']:
                    s=next(iter(b['pool'][b['actual']]['legs']))
                    self.openrow(q,b,s,q.shot(data,s)[1],'O')
                src='A' if sum(bool(b['rep']) for b in q.probes)>=3 else 'B'
                for b in q.probes:
                    if b['ok']:
                        k=b['rep']
                        self.openrow(q,b,next(iter(b['pool'][k]['legs'])),b['probe'][k][3][1],src)
        if hm<=1032:return
        for row in self.pending:
            if 'end' in row:continue
            b,s=row['b'],row['s']
            p=mid(q,data,b['s'])
            if hm<1132 and not row.get('trig'):
                if p and (p/b['ref']-1)*b['d']>=b['vol']*sqrt(60/390):row['trig']=hm
                continue
            a=q.shot(data,s)
            if not a:continue
            row['end']=[row['ask'],*a[:2],round(1e4*p) if p else 0,hm//100*60+hm%100-631]
            if row['src']=='O':
                assert b['closed'] and hm==b['baseEnd']
                if act(b['p11'][0][4]):
                    assert q.portfolio[s].quantity==1
                    q.send(b['pool'][b['actual']],-1)
        if hm==1259:
            for row in self.pending:
                b=row['b'];src=row['src']
                if 'end' not in row:
                    assert src!='O'
                    self.c['missingExit']+=1
                    continue
                r=b['r11']+row['end']+[src]
                self.c[src]+=1
                if src=='O':
                    self.signals.append((r[1],r[12]-r[11]-2,b['p11']))
                    r+=[q.signal[0]]+sum(b['p11'],[])
                self.logs.append(','.join(map(str,r)))
                for j,book in enumerate(self.books):
                    if j and r[1]=='NVDA':continue
                    book.finish(r,b['x11'][j])
            self.pending=[]
    def finish(self,q):
        assert not self.pending
        for j in range(2):
            sample=[(y,p[j]) for k,y,p in self.signals if not(j and k=='NVDA')]
            for idx,arm in enumerate(arms):
                base=[y for y,p in sample if act(p[idx])]
                hit=sum(act(p[idx])==int(y>0) for y,p in sample)
                q.set_runtime_statistic('res'+str(j)+arm,','.join(map(str,[len(base),sum(base),min(base,default=0),hit])))
        q.set_runtime_statistic('Train11',str(dict(self.c)))
        raw='|'.join(self.logs).encode()
        text=raw.decode()
        key='41879202/MatrixV11_'+hashlib.sha256(raw).hexdigest()[:14]+'.txt'
        try:
            if not q.object_store.contains_key(key):q.object_store.save(key,text)
            q.set_runtime_statistic('textSaved',str(q.object_store.contains_key(key)))
        except Exception:
            q.set_runtime_statistic('textSaved','unavailable')
        q.set_runtime_statistic('mtHash',hashlib.sha256(raw).hexdigest()[:14])
        q.set_runtime_statistic('pieces',str((len(text)+799)//800))
        q.set_runtime_statistic('chars',str(len(text)))
        for i in range(0,len(text),800):q.log('MV11 %04d '%(i//800)+text[i:i+800])
    def prepare(self,q,data,structure,call):
        if q.signal:self.cap=q.signal[5]
        self.warm=[]
        if self.cap is None:return
        for k in ('SPY','QQQ','IWM'):
            s=q.us[k]
            if k not in q.op or k not in q.prev or len(q.hist[k])<21:continue
            bar=data.bars.get(s)
            if bar is None or bar.is_fill_forward or bar.end_time!=q.time:continue
            spot=float(bar.close)
            r=spot/q.op[k]-1
            if not r:continue
            d=1 if r>0 else -1
            hist=np.array(q.hist[k][-21:],float)
            vol=float((hist[1:]/hist[:-1]-1).std(ddof=1))
            if not vol or not isfinite(vol):continue
            chain={(d,0,round(float(o.id.strike_price)*1000)):o for o in q.option_chain_provider.get_option_contract_list(s,q.time) if o.id.date.date()==q.day and (o.id.option_right==call)==(d==1)}
            picks=[]
            for name in ('ATM','ITM'):
                part=structure(name,d,spot,chain)
                if not part:continue
                sym=chain[part[0][0]]
                if sym not in picks and q.subscribe(sym):picks.append(sym)
            if picks:self.warm.append(dict(k=k,s=s,d=d,vol=vol,syms=picks))
    def admissible(self,q,data,b):
        a=q.quote(data,b['syms'][0])
        return a and a[1]*100<=self.cap+1e-8
