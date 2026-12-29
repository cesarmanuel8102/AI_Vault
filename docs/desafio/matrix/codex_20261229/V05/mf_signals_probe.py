import math

def folded(a,sd):
    a=abs(a)
    if sd==0:return a
    return sd*math.sqrt(2/math.pi)*math.exp(-.5*(a/sd)**2)+a*math.erf(a/(sd*math.sqrt(2)))

def forecast(spot,strike,mins,prices,vol):
    if not spot or mins<=0:return None,None
    a=spot-strike
    h=100*folded(a,spot*vol*math.sqrt(mins/390))
    if len(prices)!=13 or min(prices)<=0:return None,h
    rv=sum(math.log(y/x)**2 for x,y in zip(prices,prices[1:]))
    return 100*folded(a,spot*math.sqrt(rv*mins/60)),h

def keep(mode,rec):
    if mode=='CTRL':return True
    return rec.get(mode) is not None and rec.get('cost') is not None and rec[mode]>rec['cost']+1.e-8

def collect(q,data,hm):
    if not q.assess or not q.signal:return
    if hm==931:q.obs={}
    if hm!=931 and (hm%5 or hm>1030):return
    for s in set(q.univ)|{q.us[q.signal[1]]}:
        t=data.bars.get(s)
        if t and t.end_time==q.time and not t.is_fill_forward:
            q.obs.setdefault(s,[]).append(float(t.open if hm==931 else t.close))

def bind(q,b,chain):
    if 'ATM' not in b['pool']:return
    same=next(iter(b['pool']['ATM']['legs']))
    s=chain.get((-b['d'],0,round(float(same.id.strike_price)*1000)))
    if s and q.subscribe(s):b['pair']=(same,s)

def pair(q,data,b):
    if not b.get('pair'):return
    a,c=[q.shot(data,s) for s in b['pair']]
    return (a,c) if a and c else None

def start(q,data,b,mode):
    if not b:return
    s=b['s']
    close=q.securities[s].exchange.hours.get_next_market_close(q.time,False)
    t=int((close-q.time).total_seconds()/60)
    r=dict(i=q.signal[0],key=b['k'],side=b['d'],mins=t,src=int('group' in b))
    q.follow=(b,r,close)
    if not b.get('pair'):
        if mode!='CTRL':
            if 'group' in b:q.newpick=None
            else:b['pick']=None
        return
    k=float(b['pair'][0].id.strike_price)
    r['k']=k
    ref=q.quote(data,s)
    if ref:
        px=sum(ref)/2
        r['RV'],r['HIST']=forecast(px,k,t,q.obs.get(s,[]),b['vol'])
        r['gap']=100*(px-k)
    pp=pair(q,data,b)
    if pp:
        a,c=pp
        r.update(cost=a[1]+c[1]+2,mid=(sum(a[:2])+sum(c[:2]))/2,liquid31=int(a[2]>=1 and c[2]>=1))
        r['initial']=pp
    if not keep(mode,r):
        if 'group' in b:q.newpick=None
        else:b['pick']=None

def measure(q,data,hm,liquid):
    if not q.follow:return
    b,r,close=q.follow
    if hm==1032:
        pp=pair(q,data,b)
        if b.get('ref'):r['base']=b['ref']
        if pp:
            r['paid']=sum(x[1] for x in pp)
            first=r.get('initial')
            r['depthok']=int(bool(first) and all(liquid(x) and liquid(y,x[1]-x[0]) for x,y in zip(first,pp)) and max(r['paid'],r['cost']-2)<=q.signal[5]+1.e-8)
    if b.get('closed') and 'at' not in r:
        r['at']=hm
        a=q.quote(data,b['s'])
        if a and r.get('base'):r['dirH']=b['d']*100*(sum(a)/2-r['base'])
    if hm==1132:
        pp=pair(q,data,b)
        if pp and 'paid' in r:r['str60']=sum(x[0] for x in pp)-r['paid']-4
        a=q.quote(data,b['s'])
        if a and r.get('base'):r['dir60']=b['d']*100*(sum(a)/2-r['base'])
    if q.time==close:
        t=data.bars.get(b['s'])
        if t and not t.is_fill_forward and t.end_time==q.time and 'k' in r:
            r['terminal']=100*(float(t.close)-r['k'])
        finish(q)

fields='i key side mins src RV HIST cost mid gap liquid31 paid depthok at dirH str60 dir60 terminal'.split()
def finish(q):
    if q.follow:
        b,r,_=q.follow
        def fmt(x):
            if x is None:return '-'
            return str(x) if isinstance(x,str) else str(round(float(x),6))
        q.trace.append(','.join(fmt(r.get(k)) for k in fields))
        q.follow=None
