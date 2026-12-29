from math import sqrt,erf,exp,pi
KIN=('ATM','ITM','OTM')
cols='ev delta gamma ask at net cross'.split()
fields='i key side mins past base chosen move intr spot time edge boundary'.split()+[k+'_'+x for k in KIN for x in cols]
def phi(y):
    return exp(-y*y/2)/sqrt(2*pi)
def Phi(y):
    return .5*(1+erf(y/sqrt(2)))
def val(m,sd):
    if sd<=0:return max(m,0.)
    z=m/sd
    return m*Phi(z)+sd*phi(z)
def invert(m,p):
    if p<=max(m,0.):return 0.
    l,h=0.,4*(abs(m)+p)
    for _ in range(36):
        t=(l+h)/2
        if val(m,t)<p:l=t
        else:h=t
    return (l+h)/2
def implied(x,d,k,t,quote):
    m=d*(x-k)
    sd=invert(m,sum(quote[:2])/200)
    return sd/x*sqrt(390/t)
def score(x,d,k,t,quote,vol,library):
    m=d*(x-k)
    iv=implied(x,d,k,t,quote)
    sd=iv*x*sqrt(t/390)
    delta=Phi(m/sd) if sd else float(m>0)
    gamma=phi(m/sd)/sd if sd else None
    profits=[]
    for u,n,dv in library:
        h=x*(1+d*u*vol)
        sig=max(0.,iv+dv)*h*sqrt(max(0,t-1-n)/390)
        bid=max(0.,100*val(d*(h-k),sig)-(quote[1]-quote[0])/2)
        profits.append(bid-quote[1]-2)
    return dict(ev=sum(profits)/len(profits) if profits else None,delta=delta,gamma=gamma)
def learn(x,y,d,k,t,n,first,last,vol):
    iv=implied(x,d,k,t,first)
    out=implied(y,d,k,t-n,last)
    m=d*(x-k)
    h=d*(y-k)
    init=val(m,iv*x*sqrt(t/390))
    after=val(h,iv*y*sqrt(t/390))
    decay=val(h,iv*y*sqrt((t-n)/390))
    spot=100*(after-init)
    clock=100*(decay-after)
    edge=(sum(last[:2])-sum(first[:2]))/2-spot-clock
    return ((y/x-1)*d/vol,n,out-iv),dict(move=100*(y-x)*d,intr=100*(max(h,0)-max(m,0)),spot=spot,time=clock,edge=edge,boundary=int(iv==0 or out==0))
def bind(q,b,chain,x):
    d=b['d']
    strikes=[k for side,n,k in chain if side==d and n==0]
    b['six']={}
    for name,sign in zip(KIN,(0,-1,1)):
        ks=[k for k in strikes if sign==0 or (k-x*1000)*d*sign>0]
        if not ks:continue
        k=min(ks,key=lambda h:(abs(h-1000*x*(1+.01*d*sign)),h))
        sym=chain[d,0,k]
        if q.subscribe(sym):b['six'][name]=sym
def choose(base,rows,n):
    if n<20 or rows[base].get('ev') is None:return base
    return max(rows,key=lambda k:(rows[k]['ev'],k==base))
def fmt(x):
    if x is None:return '-'
    if isinstance(x,str):return x
    return str(round(float(x),6)).removesuffix('.0')
class Router:
    def __init__(self):
        self.history=[]
        self.current=None
        self.pnl=0
    def plan(self,q,data,b,liquid):
        assert self.current is None
        if b is None:return
        base=b['rep'] if 'group' in b else b['pick']
        s=b['s']
        t=int((q.securities[s].exchange.hours.get_next_market_close(q.time,False)-q.time).total_seconds()/60)
        p=q.quote(data,s)
        r=dict(i=q.signal[0],key=b['k'],side=b['d'],mins=t,past=len(self.history),base=base)
        rows={}
        for k,sym in b['six'].items():
            a=q.shot(data,sym)
            if not liquid(a) or a[1]>q.signal[5]+1e-8:continue
            row=dict(sym=sym,a=a,k=float(sym.id.strike_price))
            if p:row.update(score(sum(p)/2,b['d'],row['k'],t,a,b['vol'],self.history))
            rows[k]=row
        assert base in rows and rows[base]['sym']==next(iter(b['pool'][base]['legs']))
        r['chosen']=choose(base,rows,len(self.history))
        self.current=(r,b,rows)
    def step(self,q,data,hm,liquid):
        if not self.current:return
        r,b,rows=self.current
        if b['actual']:
            for k,g in rows.items():
                s=g['sym']
                active=r['chosen']==k
                v=dict(units=1,kind=k,legs={s:1})
                if hm==1032:
                    a=q.shot(data,s)
                    if not liquid(a,g['a'][1]-g['a'][0]) or a[1]>q.signal[5]+1.e-8:continue
                    g.update(entry=a,ask=a[1])
                    if active:
                        if q.portfolio.invested or q.transactions.get_open_orders() or q.portfolio.cash<a[1]+1:raise RuntimeError('inventory')
                        q.send(v,1)
                    continue
                if 'entry' not in g or 'net' in g:continue
                if hm<1132 and (b['trigger'] is None or hm<=b['trigger']):continue
                last=q.shot(data,s)
                if not last:continue
                a=g['entry']
                g.update(at=hm,net=last[0]-a[1]-2,cross=(a[1]-a[0]+last[1]-last[0])/2)
                if active:
                    if q.transactions.get_open_orders(s) or int(q.portfolio[s].quantity)!=1:raise RuntimeError('entry incomplete')
                    q.send(v,-1)
                    self.pnl+=g['net']
                if k==r['base']:
                    end=q.quote(data,b['s'])
                    if end and b['ref']:
                        elapsed=60*(hm//100-10)+hm%100-32
                        obs,dec=learn(b['ref'],sum(end)/2,b['d'],g['k'],r['mins']-1,elapsed,a,last,b['vol'])
                        self.history.append(obs)
                        r.update(dec)
        if hm==1259:
            if b['actual']:assert rows[r['base']]['at']==b['baseEnd']
            for k,g in rows.items():
                if 'entry' in g and 'net' not in g:raise RuntimeError('unpriced exit '+k)
                for c in cols:r[k+'_'+c]=g.get(c)
            q.trace.append(','.join(fmt(r.get(f)) for f in fields))
            self.current=None
