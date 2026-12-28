from AlgorithmImports import *
from QuantConnect.Orders import Leg as ComboLeg
from collections import Counter
import math
import numpy as np
import hashlib
import json
MODE='AUD'
def liquid(q,prev=None):
    return bool(q and gate(q[0]/100,q[1]/100,q[2],1e12,None if prev is None else prev/100)=='pass')
ARM='SCAN'
EQ=ARM in ('EQ','MIX')
SPLIT=True
KINDS=('ATM','ITM','SEM','DEB','CRE','SUB')
CORE=('IWM','QQQ','SPY')
EXTRA=('DIA','XLF','XLE','XLK','AAPL','MSFT','AMZN','GOOGL','FB')
SELECT=True
# Date, asset, direction, original DTE and strike in mills, prior limits D and W.
from mf_signals_2022 import ROWS_2022
from mf_signals_2023 import ROWS_2023
from mf_signals_2024 import ROWS_2024
from mf_signals_2025 import ROWS_2025
from mf_signals_2026 import ROWS_2026
SIGNALS=ROWS_2022+ROWS_2023+ROWS_2024+ROWS_2025+ROWS_2026
def admissible(b,a,nb,na,fresh):
    return fresh and 0<b<=a and min(nb,na)>=1

def structure(kind,d,spot,chain):
    # chain contains (right, days, strike in mills) keys
    typ=-d if kind=='CRE' else d
    pairs=[(days,k) for r,days,k in chain if r==typ]
    dte=0
    if kind not in ('ATM','ITM'):
        weekly=sorted(set(n for n,k in pairs if 5<=n<=10))
        if not weekly:return []
        dte=min(weekly,key=lambda n:(abs(n-7),n))
    strikes=[k for n,k in pairs if n==dte]
    if not strikes:return []
    def nearest(lst,p):return min(lst,key=lambda k:(abs(k-p*1000),k))
    if kind=='ITM':
        inside=[s for s in strikes if (s-spot*1000)*d<0]
        if not inside:return []
        return [((d,0,nearest(inside,spot*(1-.01*d))),1)]
    at=nearest(strikes,spot)
    if kind in ('ATM','SEM'):return [((d,dte,at),1)]
    wings=[s for s in strikes if (s-at)*typ>0]
    if not wings:return []
    wing=nearest(wings,spot*(1+.01*typ))
    side=1 if kind=='DEB' else -1
    return [((typ,dte,at),side),((typ,dte,wing),-side)]

def quote_cost(kind,values,width=0):
    mul=1 if kind=='SUB' else 100
    debit=sum(q*(a if q>0 else b)*mul for q,b,a in values)
    spread=sum((a-b)*mul for q,b,a in values)
    if kind in ('DEB','CRE'):
        paid=debit if kind=='DEB' else -debit
        if not 1e-6<paid<width-1e-6:return None
    capital=width+debit if kind=='CRE' else abs(debit)
    if capital<=0:return None
    return debit,capital,spread

def fits(price,limit):
    return price is not None and price[1]<=limit+1e-8

def model(rows):
    days=Counter(t for t,x,r in rows)
    w=np.asarray([1./days[t] for t,x,r in rows])
    X=np.array([x for t,x,r in rows],float)
    y=np.array([[r,float(r<=-.50)] for t,x,r in rows],float)
    mu=np.average(X,axis=0,weights=w)
    sd=np.sqrt(np.average((X-mu)**2,axis=0,weights=w))
    sd[sd<1.e-9]=1.
    X=(X-mu)/sd
    base=np.average(y,axis=0,weights=w)
    beta=np.linalg.solve((X.T*w)@X+20*np.eye(X.shape[1]),(X.T*w)@(y-base))
    return mu,sd,base,beta

def predict(feat,fit):
    m,sd,b,beta=fit
    r,p=b+((np.array(feat)-m)/sd)@beta
    return float(r),max(0.,min(1.,float(p)))

def ranking(pool):
    good=[k for k,v in pool.items() if v['usd']>0]
    return min(good,key=lambda k:(-pool[k]['usd'],k)) if good else None

def family_fit(rows,split):
    if not split:return {None:model(rows)}
    fits={}
    for j,k in enumerate(KINDS):
        sample=[z for z in rows if z[1][j]==1.]
        if sample:fits[k]=model(sample)
    return fits

def movement(records):
    out={}
    for kind in ['ATM','ITM']:
        rows=[t for t in records if t[1]==kind]
        by=[]
        for y in [0,1]:
            sums={}
            for day,k,x,hit,ret in rows:
                if hit==y:sums.setdefault(day,[]).append(ret)
            if not sums:break
            by.append(float(np.mean([np.mean(g) for g in sums.values()])))
        if len(by)==2:
            m=model([(d,x,h) for d,k,x,h,r in rows])
            out[kind]=m,by
    return out

def specialist(x,g):
    fit,by=g
    p=max(0.,min(1.,predict(x,fit)[0]))
    return p,by[1]*p+by[0]*(1-p),fit[2][0]


def gate(bid,ask,vol,pred,prev=None):
    width=ask-bid
    if width>.10000001:return 'abs'
    if width>.025*(bid+ask)+1.e-8:return 'rel'
    if vol<1:return 'vol'
    if prev is not None and width>2*max(.01,prev)+1.e-8:return 'jump'
    if pred<=width*100+2.+1.e-8:return 'cost'
    return 'pass'

def observe(data,s,time,pred,prev=None):
    q=data.quote_bars[s]
    t=data.bars.get(s)
    volume=int(t.volume) if t is not None and t.end_time==time and not t.is_fill_forward else 0
    b,a=float(q.bid.close),float(q.ask.close)
    reason=gate(b,a,volume,pred,prev)
    return reason,a-b,','.join(map(str,[round(b*100),round(a*100),int(q.last_bid_size),int(q.last_ask_size),volume,round(pred,7),reason]))


class MatrixSelect(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020 if SELECT else 2021,11,1)
        self.set_end_date(2026,12,24)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.us={}
        self.hist={}
        for k in CORE+EXTRA:
            u=self.add_equity('META' if k=='FB' else k,Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW)
            u.set_fee_model(ConstantFeeModel(1))
            self.us[k]=u.symbol
            self.hist[k]=[]
        self.plan={day:(i,k,d,dt,st,dc,wc) for i,(day,k,d,dt,st,dc,wc,src) in enumerate(SIGNALS) if src=='P' or ARM=='SCAN'}
        self.labels=[]
        self.scores={}
        self.lasttrain=[]
        self.day=None
        self.per=None
        self.prev={}
        self.opt=set()
        self.rows=[]
        self.c=Counter()
        self.splits_done=set()
        self.work={}
        self.trace=[]
        self.err={yr:np.zeros(5) for yr in range(2022,2027)}
        self.signature=hashlib.sha256()
        self.training=[]
        self.bytype=Counter()
        self.complete=Counter()

        self.univ={}
        self.univ_day=None
        self.why=Counter()
        self.learn={}
        self.memory={}
        self.actions=[]
        self.univ_source=None
        self.universe_settings.resolution=Resolution.MINUTE
        self.universe_settings.data_normalization_mode=DataNormalizationMode.RAW
        self.add_universe(self.expand_selection)

    def expand_selection(self,rows):
        effective=self.time
        if effective.year<2023 or (effective.year==2023 and effective.month<12):return []
        from datetime import timedelta
        exchange=self.securities[self.us['SPY']].exchange.hours
        while not exchange.is_date_open(effective):effective+=timedelta(days=1)
        if effective.year<2024:return []
        names=set('XLB XLC XLI XLP XLRE XLU XLV XLY TLT GLD SLV HYG EEM EFA USO'.split())
        block=set(CORE+EXTRA+('META',))
        caps=[];funds=[]
        for f in rows:
            s=f.symbol
            name=s.value
            vol=float(f.dollar_volume)
            if vol<=0 or not math.isfinite(vol):continue
            if name in names:
                funds.append((-vol,name,s))
                continue
            if f.has_fundamental_data and f.market_cap>0:
                caps.append((-float(f.market_cap),-vol,name,f))
        if not caps:return list(self.univ)
        keep={}
        for cap,v,n,f in sorted(caps,key=lambda y:y[:3]):
            if f.company_reference.country_id!='USA' or f.security_reference.security_type!='ST00000001':continue
            cid=f.company_reference.company_id
            if not cid or cid in keep:continue
            keep[cid]=(v,n,f.symbol)
            if len(keep)>=50:break
        equities=sorted([x for x in keep.values() if x[1] not in block],key=lambda t:t[:2])[:5]
        self.univ={s:'A' for v,n,s in equities}
        self.univ.update({s:'F' for v,n,s in sorted(funds,key=lambda t:t[:2])[:5]})
        self.univ_day=effective.date()
        self.univ_source=self.time.date()
        return list(self.univ)

    def additional(self,data):
        self.more=[]
        for s,group in self.univ.items():
            self.c['short'+group]+=1
            bar=data.bars.get(s)
            if s not in self.opend or bar is None or bar.is_fill_forward or bar.end_time!=self.time:
                self.c['no_open']+=1
                continue
            spot=float(bar.close)
            r=spot/self.opend[s]-1
            if not r:
                self.c['flat']+=1
                continue
            d=1 if r>0 else -1
            side=OptionRight.CALL if d>0 else OptionRight.PUT
            chain={(d,0,round(float(opt.id.strike_price)*1000)):opt for opt in self.option_chain_provider.get_option_contract_list(s,self.time) if opt.id.date.date()==self.day and opt.id.option_right==side}
            if not chain:
                self.c['no0'+group]+=1
                continue
            h=[float(x.close) for x in self.history[TradeBar](s,21,Resolution.DAILY,fill_forward=False,data_normalization_mode=DataNormalizationMode.SCALED_RAW) if x.time.date()<self.day and x.end_time<=self.time and x.close>0 and not x.is_fill_forward]
            if len(h)!=21:
                self.c['no_history']+=1
                continue
            hist=np.asarray(h)
            vol=float((hist[1:]/hist[:-1]-1).std(ddof=1))
            if not vol or not math.isfinite(vol):
                self.c['flat']+=1
                continue
            cap=self.signal[5]
            b=dict(k=s.value,s=s,d=d,x=abs(r)/vol,gap=(self.opend[s]/hist[-1]-1)*d,vol=vol,limit=cap,pool={},valid={},live={},pick=None,actual=None,trigger=None,reason='ok',pending=False,placed=0,closed=False,group=group)
            seen=set()
            for kind in ['ATM','ITM']:
                spec=structure(kind,d,spot,chain)
                if not spec:continue
                sym=chain[spec[0][0]]
                if sym in seen or not self.subscribe(sym):continue
                seen.add(sym)
                if kind=='ATM':b['orig']=sym
                b['pool'][kind]=dict(kind=kind,legs={sym:1},width=0,cap=cap,dte=0)
            if 'orig' in b:
                self.more.append(b)
                self.c['scanned'+group]+=1

    def shot(self,data,s):
        a=self.quote(data,s)
        if not a:return None
        t=data.bars.get(s)
        vol=int(t.volume) if t and t.end_time==self.time and not t.is_fill_forward else 0
        return [round(a[0]*100),round(a[1]*100),vol]

    def inspect_more(self,data,old):
        if old['pick'] is not None:return
        self.c['vacant']+=1
        self.c['considered']+=len(self.more)
        choices=[]
        for b in self.more:
            self.choose(data,b)
            if b['pick']:why='pass'
            elif b['reason']!='ok':why='atm'
            elif not b['valid']:why='unavailable'
            elif not b.get('seen'):why='model'
            else:why=b['seen'][0].split(',')[-1]
            self.why[why]+=1
            b['why']=why
            b['probe']={}
            b['rep']=None
            b['score']=0.
            b['adj']=None
            b['n']=0
            b['ok']=False
            self.probes.append(b)
            for k,v in b['pool'].items():
                s=next(iter(v['legs']))
                q=self.shot(data,s)
                pred=v.get('usd')
                b['probe'][k]=[round(float(s.id.strike_price)*1000),q,pred,None,None]
                if b['rep'] is None and pred is not None and liquid(q):
                    b['rep']=k
                    p,a,_=b['probe']['ATM'][1]
                    b['score']=b['x']/(1.+(a-p+2)/a)
                    total,n=self.memory.get((b['k'],k),(0.,0))
                    b['n']=n
                    b['adj']=pred+q[1]*total/(20+n)
            if not b['rep']:continue
            quote=b['probe'][b['rep']]
            if MODE=='APR' and b['adj']<=quote[1][1]-quote[1][0]+2+1e-8:continue
            if MODE=='AUD':continue
            score=quote[2] if MODE=='ORD' else b['score']
            choices.append((-score,b['k'],b))
        if choices:self.newpick=min(choices,key=lambda v:v[:2])[2]

    def begin_probes(self,data):
        for b in self.probes:
            q=self.quote(data,b['s'])
            b['ref']=sum(q)/2 if q else None
            for k,h in b['probe'].items():
                h[3]=self.shot(data,next(iter(b['pool'][k]['legs'])))
            k=b['rep']
            if not k or not b['ref'] or not self.original_ok(data,b):continue
            _,u,p,h,_=b['probe'][k]
            if not liquid(h,u[1]-u[0]) or h[1]>b['limit']+1.e-8:continue
            b['ok']=True
            if b is not self.newpick:continue
            if MODE=='APR' and b['adj']<=h[1]-h[0]+2+1.e-8:continue
            if self.portfolio.invested or self.transactions.get_open_orders() or self.portfolio.cash<h[1]+1:raise RuntimeError('overlap')
            b['actual']=k
            self.send(b['pool'][k],1)

    def observe_exits(self,data,hm):
        for b in self.probes:
            if not b['ref']:continue
            if hm<1132 and b['trigger'] is None:
                q=self.quote(data,b['s'])
                if q and (sum(q)/2/b['ref']-1)*b['d']>=b['vol']*math.sqrt(60/390):b['trigger']=hm
                continue
            for k,h in b['probe'].items():
                if not h[3] or h[4]:continue
                v=b['pool'][k]
                s=next(iter(v['legs']))
                q=self.quote(data,s)
                if not q:continue
                h[4]=[hm,round(q[0]*100),round(q[1]*100)]
                if b['actual']==k:
                    if self.transactions.get_open_orders(s) or int(self.portfolio[s].quantity)!=1:raise RuntimeError('entry unresolved')
                    self.send(v,-1)
                    b['closed']=True

    def finish_probes(self):
        for b in self.probes:
            k=b['rep']
            if b['actual'] and not b['closed']:raise RuntimeError('exit unresolved')
            if b['ok']:
                _,q,p,h,e=b['probe'][k]
                if e:
                    key=(b['k'],k)
                    total,n=self.learn.get(key,(0.,0))
                    self.learn[key]=(total+(e[1]-h[1]-2-p)/q[1],n+1)
            self.trace.append([self.signal[0],b['k'],b['group'],b['d'],b['why'],b['probe'],int(bool(b['ref'])),b['trigger'],k,b['score'],b['adj'],b['n'],int(b['ok'])])
        self.actions.append([self.signal[0],self.newpick['k'] if self.newpick else '-',self.newpick['actual'] if self.newpick else None])


    def startday(self):
        self.newpick=None
        self.probes=[]
        self.opend={}
        self.more=[]
        if self.portfolio.invested or self.transactions.get_open_orders():raise RuntimeError('overnight')
        if any(b.get('pending') for b in self.work.values()):raise RuntimeError('unresolved day')
        for s in self.opt:self.remove_security(s)
        self.opt=set()
        for k,v in self.prev.items():self.hist[k].append(v)
        self.prev={}
        self.day=self.time.date()
        self.year=self.day.year
        self.test=self.year>=2022
        self.signal=self.plan.get(str(self.day))
        self.assess=self.year>=2024
        self.extra=bool(self.signal and SIGNALS[self.signal[0]][7]=='S')
        if self.assess:
            self.c['eval']+=1
            if self.univ_source and self.univ_source>self.day:raise RuntimeError('future snapshot')
            if self.univ_day!=self.day:self.c['stale_universe']+=1
            if not self.univ:self.c['no_universe']+=1
        self.op={}
        self.work={}
        self.done=set()
        quarter=(self.year,(self.day.month-1)//3)
        if self.test:
            self.c['sessions']+=1
            if self.signal:self.c['signals']+=1
            if SELECT and quarter!=self.per:
                assert self.rows and max(t for t,x,r in self.rows)<self.day
                self.per=quarter
                self.memory=self.learn.copy()
                self.reg=family_fit(self.rows,SPLIT)
                assert self.labels and max(t[0] for t in self.labels)<self.day
                self.movement=movement(self.labels)
                self.lasttrain.append(len(self.labels))
                assert len(self.reg)==(6 if SPLIT else 1)
                self.c['fits']+=1
                self.training.append(len(self.rows))

    def quote(self,data,s):
        q=data.quote_bars.get(s)
        if q is None or q.bid is None or q.ask is None:return None
        b,a=float(q.bid.close),float(q.ask.close)
        if admissible(b,a,q.last_bid_size,q.last_ask_size,not q.is_fill_forward and q.end_time==self.time):return b,a
        return None

    def subscribe(self,s):
        if s not in self.opt:
            sec=self.add_option_contract(s,Resolution.MINUTE)
            sec.set_fee_model(ConstantFeeModel(1))
            self.opt.add(s)
        return float(self.securities[s].symbol_properties.contract_multiplier)==100

    def prepare(self,data,k):
        s=self.us[k]
        t=data.bars.get(s)
        hist=np.array(self.hist[k],float)
        if k not in self.op or len(hist)<21 or t is None or t.end_time!=self.time or t.is_fill_forward:
            if self.test:raise RuntimeError('base inputs missing')
            return
        spot=float(t.close)
        r=spot/self.op[k]-1
        vol=float((hist[-20:]/hist[-21:-1]-1).std(ddof=1))
        if not r or not vol:return
        d=1 if r>0 else -1
        chain={}
        for opt in self.option_chain_provider.get_option_contract_list(s,self.time):
            days=(opt.id.date.date()-self.day).days
            if days!=0 and not 5<=days<=10:continue
            right=1 if opt.id.option_right==OptionRight.CALL else -1
            chain[right,days,round(float(opt.id.strike_price)*1000)]=opt
        dc=wc=limit=10000.
        orig=None
        if self.test:
            i,key,side,dt,st,dc,wc=self.signal
            assert key==k and d==side
            orig=chain[d,dt,st]
            assert self.subscribe(orig)
            limit=dc if dt==0 else wc
        b=dict(k=k,s=s,d=d,x=abs(r)/vol,gap=(self.op[k]/hist[-1]-1)*d,vol=vol,orig=orig,limit=limit,pool={},valid={},live={},pick=None,actual=None,trigger=None,reason='ok',pending=False,plan={},check=(),placed=0,closed=False)
        self.work[k]=b
        used=set()
        for kind in KINDS:
            if self.extra and kind not in ('ATM','ITM'):continue
            if kind=='SUB':
                legs={s:d};cap=limit;width=0;dte=0
            else:
                spec=structure(kind,d,spot,chain)
                if not spec:
                    if self.test:self.c['no_contract']+=1
                    continue
                if tuple(spec) in used:
                    if self.test:self.c['duplicate']+=1
                    continue
                used.add(tuple(spec))
                legs={chain[sid]:q for sid,q in spec}
                if not all(self.subscribe(sym) for sym in legs):continue
                dte=spec[0][0][1];cap=dc if dte==0 else wc
                width=abs(spec[0][0][2]-spec[-1][0][2])/10.
            b['pool'][kind]=dict(kind=kind,legs=legs,width=width,cap=cap,dte=dte)

    def value(self,data,v,side=1):
        a=[]
        for s,q in v['legs'].items():
            p=self.quote(data,s)
            if not p:return None
            a.append((side*q,*p))
        if side==-1:
            mul=1 if v['kind']=='SUB' else 100
            return sum(mul*q*(hi if q>0 else lo) for q,lo,hi in a)
        return quote_cost(v['kind'],a,v['width'])

    def original_ok(self,data,b):
        if not self.test:return True
        q=self.quote(data,b['orig'])
        if not q:return False
        return q[1]*100<=b['limit']+1.e-8

    def depth(self,data,v):
        return min(min(data.quote_bars[s].last_bid_size,data.quote_bars[s].last_ask_size) for s in v['legs'])

    def choose(self,data,b):
        if not self.original_ok(data,b):
            b['reason']='original31'
            return
        for kind,v in b['pool'].items():
            val=self.value(data,v)
            if not fits(val,v['cap']):
                if self.test:self.c['miss31' if val is None else 'limit31']+=1
                continue
            debit,cap,spr=val
            cats=[float(kind==t) for t in KINDS]
            v['feat']=cats+[b['d'],b['x'],b['vol'],b['gap'],v['dte'],math.log1p(cap),(spr+2*len(v['legs']))/cap]+[x*b['x'] for x in cats]
            if SELECT and self.test:
                v['pred']=predict(v['feat'],self.reg[kind if SPLIT else None])
                v['units']=1
                v['usd']=v['pred'][0]*cap
                if kind in self.movement:
                    ph,rr,prior=specialist(v['feat'],self.movement[kind])
                    v['movement']=(ph,rr,prior)
                if ARM!='FAM':
                    v['usd']=v['movement'][1]*cap if 'movement' in v else 0.
            b['valid'][kind]=v
        if self.test:
            if self.assess:
                b['before']=ranking(b['valid'])
                pool={}
                for k,v in b['valid'].items():
                    if v['usd']<=0:continue
                    assert k in ('ATM','ITM')
                    g,w,rec=observe(data,next(iter(v['legs'])),self.time,v['usd'])
                    b.setdefault('seen',[]).append(k+','+rec)
                    v['w']=w
                    if g=='pass':pool[k]=v
                b['pick']=ranking(pool)
            elif ARM in b['valid']:b['pick']=ARM

    def send(self,v,side):
        n=v["units"]
        legs={s:q*side for s,q in v['legs'].items()}
        tag=('E' if side==1 else 'X')+'|'+str(self.signal[0])+'|'+v['kind']
        if len(legs)==2:self.combo_market_order([ComboLeg.create(s,int(q)) for s,q in legs.items()],n,tag=tag)
        else:
            for s,q in legs.items():self.market_order(s,int(q)*n,tag=tag)
        self.c['open' if side==1 else 'close']+=1

    def enter(self,data,b):
        if b['reason']!='ok':return
        if not self.original_ok(data,b):
            b['reason']='original32'
            return
        if self.test:self.c['passedE']+=1
        q=self.quote(data,b['s'])
        b['ref']=sum(q)/2 if q else None
        for kind,v in b['valid'].items():
            entry=self.value(data,v)
            if not fits(entry,v['cap']):
                if self.test:self.c['miss32' if entry is None else 'limit32']+=1
                continue
            v['entry']=entry
            b['live'][kind]=v
            if self.test:self.bytype[kind]+=1
        if b['pick'] in b['live']:
            v=b['live'][b['pick']]
            g,_,b['again']=observe(data,next(iter(v['legs'])),self.time,v['usd'],v['w'])
            if g!='pass':
                b['pending']=bool(b['live'])
                return
            n=v['units']
            if v['entry'][1]+len(v['legs'])>float(self.portfolio.cash):raise RuntimeError('cash limit')
            b['actual']=b['pick']
            b['placed']=1
            self.send(v,1)
        elif b['pick'] is not None:self.c['miss_pick']+=1
        b['pending']=bool(b['live'])

    def track(self,data,b,hm):
        if not b['pending']:return
        if hm<1132 and b['trigger'] is None:
            q=self.quote(data,b['s'])
            if q and b['ref'] and (sum(q)/2/b['ref']-1)*b['d']>=b['vol']*math.sqrt(60/390):b['trigger']=hm
            return
        if b['trigger'] is not None and hm<=b['trigger']:return
        for kind,v in b['live'].items():
            waiting=b['actual']==kind and not b['closed']
            if 'net' in v and not waiting:continue
            out=self.value(data,v,-1)
            if out is None:continue
            if 'net' not in v:
                v['net']=-v['entry'][0]-out-2*len(v['legs'])
                v['end']=hm
            if waiting:
                n=v['units']
                if self.depth(data,v)<n:continue
                for s,qty in v['legs'].items():
                    if self.transactions.get_open_orders(s) or int(self.portfolio[s].quantity)!=qty*n:raise RuntimeError('entry incomplete')
                b['cashnet']=(-v['entry'][0]-out)*n-2*len(v['legs'])
                b['depthx']=int(self.depth(data,v))
                b['end']=hm
                self.send(v,-1)
                b['closed']=True
        if (all('net' in v for v in b['live'].values()) and (not b['actual'] or b['closed'])) or hm==1259:
            self.record_day(b)

    def record_day(self,b):
        b['pending']=False
        loss=[]
        for kind,v in b['live'].items():
            if 'net' not in v:
                if kind==b['actual']:raise RuntimeError('no closure')
                if self.test:self.c['missing']+=1
                continue
            r=v['net']/v['entry'][1]
            hit=int(b['trigger'] is not None)
            if not self.extra:
                if kind in ('ATM','ITM') and b['ref'] is not None:
                    self.labels.append((self.day,kind,v['feat'],hit,r))
                self.rows.append((self.day,v['feat'],r))
                if self.test:self.c['updateChosen' if kind==b['actual'] else 'updateOther']+=1
            if self.assess and b['ref'] is not None and 'movement' in v:
                p,rr,prior=v['movement']
                axis=('S' if self.extra else 'P')+str(self.year)
                arr=self.scores.setdefault(axis,np.zeros(5))
                arr+=np.array([1,hit,(p-hit)**2,(prior-hit)**2,(rr-r)**2])
            if self.test:
                self.complete[kind]+=1
                self.signature.update(repr((self.signal[0],kind,round(v['net'],5),v['end'])).encode())
                if SELECT:
                    pred,tail=v['pred']
                    loss.append([(r-pred)**2,(int(r<=-.5)-tail)**2])
                if kind==b['actual']:
                    assert b['closed']
                    self.c['net']+=b['cashnet']
                    self.c['delayed']+=int(b['end']!=v['end'])
                    self.c['early']+=int(v['end']<1132)
                    self.c['late']+=int(v['end']>1132)
        if self.test and loss and not self.extra:
            a=np.asarray(loss)
            self.err[self.year]+=np.r_[1.,len(loss),a.mean(axis=0),int(len(loss)>1)]

    def on_data(self,data):
        if len(data.splits)>0:
            for k in EXTRA:
                split=data.splits.get(self.us[k])
                key=(k,self.time.date())
                if split is not None and split.type==SplitType.SPLIT_OCCURRED and key not in self.splits_done:
                    self.splits_done.add(key)
                    f=float(split.split_factor)
                    self.hist[k]=[pr*f for pr in self.hist[k]]
                    if k in self.prev:self.prev[k]*=f
        hm=self.time.hour*100+self.time.minute
        if hm<931 or hm>1600:return
        if self.day!=self.time.date():self.startday()
        if hm in self.done:return
        for k,s in self.us.items():
            t=data.bars.get(s)
            if t is not None and not t.is_fill_forward:
                self.prev[k]=float(t.close)
                if hm==931:self.op[k]=float(t.open)
        if hm==931 and self.assess:
            for s in self.univ:
                t=data.bars.get(s)
                if t and t.end_time==self.time and not t.is_fill_forward:self.opend[s]=float(t.open)
        if self.signal or (SELECT and self.year==2021):
            if hm==1030:
                for k in ([self.signal[1]] if self.test else CORE):self.prepare(data,k)
            for b in self.work.values():
                if hm==1031:self.choose(data,b)
                if hm==1032:self.enter(data,b)
                if 1032<hm<=1259:self.track(data,b,hm)
                if hm==1259 and self.test and b['pending']:self.record_day(b)
        if self.signal and self.assess and 1030<=hm<=1259:
            if hm==1030:self.additional(data)
            old=self.work[self.signal[1]]
            if hm==1031:self.inspect_more(data,old)
            if hm==1032:self.begin_probes(data)
            if 1032<hm<=1259:self.observe_exits(data,hm)
            if hm==1259:self.finish_probes()
        self.done.add(hm)

    def on_order_event(self,event):
        if event.status==OrderStatus.INVALID:self.c['invalid']+=1

    def on_end_of_algorithm(self):
        self.set_runtime_statistic('Remaining',str(int(self.portfolio.invested)+len(self.transactions.get_open_orders())))
        for key in 'signals sessions passedE invalid open close net early late miss31 limit31 miss32 limit32 miss_pick no_contract duplicate missing delayed refused updateChosen updateOther fits'.split():
            self.set_runtime_statistic(key,str(round(self.c[key],6)))
        self.set_runtime_statistic('countRows',str(len(self.rows)))
        self.set_runtime_statistic('countLabels',str(len(self.labels)))
        self.set_runtime_statistic('LastDay',str(self.day))
        self.set_runtime_statistic('Why',str(dict(self.why)))
        for key in 'considered vacant shortA shortF scannedA scannedF no0A no0F no_history flat no_open eval stale_universe no_universe'.split():self.set_runtime_statistic(key,str(self.c[key]))
        # Informe estadístico de simulación. Sin exportación de cotizaciones.
        entries=[]
        byday={}
        def pnl(h):
            if not h[3]:return 'sinE'
            if not h[4]:return 'sinX'
            return str(h[4][1]-h[3][1]-2)+','+str(h[3][1]-h[3][0]+h[4][2]-h[4][1])
        for i,k,group,d,why,pool,ref,trig,rep,x,adj,n,ready in self.trace:
            line=f'{i},{k},{why},'+(pnl(pool['ATM']) if ref else 'sinR')
            if rep:
                _,u,p,h,e=pool[rep]
                assert group in ['A','F']
                def ok(z):
                    return int(z>u[1]-u[0]+2+1.e-8)+int(bool(ready) and z>h[1]-h[0]+2+1.e-8)*2
                byday.setdefault(i,[]).append((k,x,p))
                line+=';'+','.join((rep,str(n),str(round(p,6)),str(round(adj,6)),str(ok(p)),str(ok(adj)),pnl(pool[rep]) if ready else 'veto'))
            entries.append(line)
        indexes={}
        for i,items in byday.items():
            for j,(k,x,p) in enumerate(sorted(items,key=lambda r:(-r[1],r[0]))):
                indexes[i,k]=j
        for j,(i,k,*_) in enumerate(self.trace):
            if (i,k) in indexes:entries[j]+=','+str(indexes[i,k])
        text='|'.join(entries)
        for key,data in [('tape',json.dumps(self.trace,separators=(',',':'),allow_nan=False)),('digest',text)]:
            h=hashlib.sha256(data.encode()).hexdigest()
            self.set_runtime_statistic(key+'1',h[:32])
            self.set_runtime_statistic(key+'2',h[32:])
        self.set_runtime_statistic('pieces',str((len(text)+799)//800))
        self.set_runtime_statistic('chars',str(len(text)))
        for i in range(0,len(text),800):self.log('RGA %04d '%(i//800)+text[i:i+800])

