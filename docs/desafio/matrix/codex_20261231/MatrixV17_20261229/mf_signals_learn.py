import numpy as np
from math import sqrt,isfinite
from collections import Counter
def fit(data):
    if not data:return None
    count=Counter(d[0] for d in data)
    if len(count)<20:return None
    weights=np.array([1/count[t[0]] for t in data])
    x=np.array([t[2] for t in data],float)/100000
    y=np.array([t[3] for t in data],float)
    mu=weights@x/weights.sum()
    sd=np.sqrt(weights@((x-mu)**2)/weights.sum())
    sd[sd<1e-10]=1.
    avg=float(weights@y/weights.sum())
    z=(x-mu)/sd
    beta=np.linalg.solve(z.T@(weights[:,None]*z)+20*np.eye(x.shape[1]),z.T@(weights*(y-avg)))
    return mu,sd,beta,avg
def predict(model,x,avg=False):
    if model is None or x is None:return None
    mu,sd,beta,c=model
    return round(float(c if avg else c+((np.array(x)/100000-mu)/sd)@beta),4)
def keep(pred):return int(pred is None or pred>0)
def features(q,data,b,s,entry,prev,ask):
    a=q.quote(data,b['s'])
    c=q.quote(data,s)
    if not a or not c or not prev or not ask:return None
    x=sum(a)/2
    v=b['vol']
    d=b['d']
    k=float(s.id.strike_price)
    row=[d*(x/b['ref']-1)/v,d*(x/prev-1)/v,(c[0]-ask)*100/entry,(c[1]-c[0])*2/sum(c),d*(x-k)/x/v]
    return tuple(round(u*100000) for u in row)+augment(q,b,b.get("early10"),prev,x) if all(isfinite(u) for u in row) else None
groups=((),(5,),(6,),(7,),(5,6,7))
def context(d,early,prev,now,market,sector):
    if not early or not prev or not now or market is None or not sector or any(v is None for v in sector):return (None,)*3
    p=int((prev-early)*d>0 and (now-prev)*d>0)
    r=100*d*((now/prev-1)-market)
    breadth=d*sum(1 if v>0 else (-1 if v<0 else 0) for v in sector)/len(sector)
    return tuple(round(v*100000) for v in (p,r,breadth))
def snapshot(q,data,hm):
    if hm==1042:q.ctx42={}
    for name,s in q.sector10.items():
        px=q.quote(data,s)
        mid=sum(px)/2 if px else None
        if hm==1042:q.ctx42[name]=mid
        else:
            prev=q.ctx42.get(name)
            q.ctxret[name]=mid/prev-1 if mid and prev else None
def augment(q,b,early,prev,now):
    bench='SPY' if b['k']!='SPY' else 'QQQ'
    sector=[q.ctxret.get(k) for k in q.sector10 if k not in ('SPY','QQQ',b['k'])]
    return context(b['d'],early,prev,now,q.ctxret.get(bench),sector)
def reduced(data,cols):
    return [(t,name,x[:5]+tuple(x[j] for j in cols),y,src) for t,name,x,y,src in data]
def train(data):
    complete=[p for p in data if None not in p[2]]
    base=fit(reduced(data,()))
    return [base]+[fit(reduced(complete,c)) for c in groups]
def score(models,x):
    if x is None:return [None]*6
    base=predict(models[0],x[:5])
    if None in x:return [base]*6
    return [base]+[predict(m,x[:5]+tuple(x[j] for j in c)) if m is not None else base for m,c in zip(models[1:],groups)]


class School:
    def __init__(self):
        self.cap=None
        self.history=[]
        self.log=[];self.verify=[]
        self.count=Counter()
        self.fitted=None
        self.aux=[]
        self.batch=[]
        self.warm=[]
        self.official=None
    def forecast(self,q,x):
        if self.fitted!=q.day:
            assert not self.history or self.history[-1][0]<q.day
            self.models=[train(self.history),train([p for p in self.history if p[1]!='NVDA'])]
            self.fitted=q.day
        return score(self.models[0],x)+score(self.models[1],x)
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
    def watch(self,q,data,hm,structure,liquid,call):
        if hm==1030:
            assert not self.batch and not self.aux
            self.official=None
            if not q.assess:self.prepare(q,data,structure,call)
        if hm==1031 and not q.assess:
            for b in self.warm:
                if not self.admissible(q,data,b):continue
                for sym in b['syms']:
                    a=q.shot(data,sym)
                    if liquid(a) and a[1]<=self.cap+1e-8:
                        b.update(sel=sym,spread=a[1]-a[0])
                        break
        if hm==1032:
            if not q.assess:
                for b in self.warm:
                    if 'sel' not in b or not self.admissible(q,data,b):continue
                    a=q.shot(data,b['sel'])
                    p=q.quote(data,b['s'])
                    if not p or not liquid(a,b['spread']) or a[1]>self.cap+1e-8:continue
                    b['ref']=sum(p)/2
                    self.add(b,b['sel'],a[1],'W')
            elif q.signal:
                seen={self.official}
                typ='A' if sum(bool(b['rep']) for b in q.probes)>=3 else 'B'
                for b in q.probes:
                    if not b['ok']:continue
                    if b['k'] in seen:
                        self.count['duplicate']+=1
                        continue
                    seen.add(b['k'])
                    k=b['rep']
                    sym=next(iter(b['pool'][k]['legs']))
                    self.add(b,sym,b['probe'][k][3][1],typ)
        if 1032<hm<=1259:
            for row in self.aux:
                if row.get('end'):continue
                b,s=row['b'],row['sym']
                if hm<1132 and not row.get('trig'):
                    px=q.quote(data,b['s'])
                    mid=sum(px)/2 if px else None
                    if mid and (mid/b['ref']-1)*b['d']>=b['vol']*sqrt(60/390):
                        row['trig']=hm
                        if hm<=1047:row['end']=True
                        continue
                    if hm==1037:b['early10']=mid
                    if hm==1042:
                        c=q.quote(data,s)
                        row.update(prev=mid,ask=c[1] if c else None)
                    if hm==1047:
                        if not mid or round((mid-b['ref'])*b['d']*100,7)>0:
                            row['end']=True
                            continue
                        self.count[row['src']+'cut']+=1
                        row['x']=features(q,data,b,s,row['entry'],row.get('prev'),row.get('ask'))
                        if row['x'] is None:
                            row['end']=True
                            self.count['noX']+=1
                            continue
                        row['pred']=self.forecast(q,row['x'])[0] if q.assess else None
                if hm>=1048 and row.get('x') is not None:
                    a=q.shot(data,s)
                    if not a:continue
                    if 'f' not in row:row['f']=a[0]-row['entry']-2
                    if hm>=1132 or row.get('trig',hm)<hm:
                        h=a[0]-row['entry']-2
                        self.batch.append((row['src'],b['k'],row['x'],h,row['f'],row['pred']))
                        row['end']=True
            if hm==1259:
                for r in self.aux:
                    if r.get('x') is not None and not r.get('end'):self.count['noY']+=1
                self.aux=[]
                assert len({x[1] for x in self.batch})==len(self.batch)
                for src,k,x,h,f,pred in sorted(self.batch):
                    self.history.append((q.day,k,x,h-f,src))
                    self.count[src+'fit']+=1
                    self.verify.append(','.join(map(str,[q.day.strftime('%y%m%d'),src,k,*x[:5],h,f])))
                    self.log.append(','.join(map(str,[q.day.strftime('%y%m%d'),src,k,*[v if v is not None else '-' for v in x[5:]],h,f])))
                self.batch=[]
    def add(self,b,s,ask,src):
        self.aux.append(dict(b=b,sym=s,entry=ask,src=src))
        self.count[src+'valid']+=1
