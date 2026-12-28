from AlgorithmImports import *
from QuantConnect.Orders import Leg as ComboLeg
from collections import Counter
import math
import numpy as np
import hashlib
ARM='FAM'
EQ=ARM in ('EQ','MIX')
SPLIT=ARM in ('FAM','MIX')
KINDS=('ATM','ITM','SEM','DEB','CRE','SUB')
CORE=('IWM','QQQ','SPY')
EXTRA=('DIA','XLF','XLE','XLK','AAPL','MSFT','AMZN','GOOGL','FB')
SELECT=True
# Date, asset, direction, original DTE and strike in mills, prior limits D and W.
SIGNALS=[('2022-01-06', 'FB', 1, 8, 335000, 271.0, 697.0), ('2022-01-10', 'SPY', -1, 0, 458000, 271.0, 697.0), ('2022-01-14', 'FB', 1, 0, 330000, 271.0, 697.0), ('2022-01-19', 'IWM', -1, 0, 206000, 271.0, 697.0), ('2022-01-21', 'AMZN', -1, 0, 2920000, 271.0, 697.0), ('2022-01-24', 'SPY', -1, 0, 428000, 271.0, 697.0), ('2022-01-26', 'MSFT', -1, 9, 300000, 271.0, 697.0), ('2022-01-28', 'IWM', -1, 0, 189000, 271.0, 697.0), ('2022-01-31', 'QQQ', 1, 0, 357000, 271.0, 697.0), ('2022-02-02', 'GOOGL', -1, 9, 2930000, 271.0, 697.0), ('2022-02-10', 'IWM', 1, 6, 207000, 271.0, 697.0), ('2022-02-22', 'QQQ', 1, 0, 344000, 271.0, 697.0), ('2022-02-23', 'SPY', -1, 0, 428000, 271.0, 697.0), ('2022-02-24', 'QQQ', 1, 6, 326000, 271.0, 697.0), ('2022-03-04', 'XLE', 1, 0, 74000, 271.0, 697.0), ('2022-03-07', 'QQQ', -1, 0, 331000, 271.0, 697.0), ('2022-03-16', 'IWM', 1, 0, 201000, 271.0, 697.0), ('2022-04-20', 'FB', -1, 9, 205000, 435.0, 942.0), ('2022-04-22', 'GOOGL', -1, 0, 2440000, 435.0, 942.0), ('2022-04-28', 'IWM', -1, 6, 185000, 435.0, 942.0), ('2022-05-25', 'IWM', 1, 0, 178000, 435.0, 942.0), ('2022-06-10', 'MSFT', -1, 0, 255000, 435.0, 942.0), ('2022-06-22', 'QQQ', 1, 0, 284000, 435.0, 942.0), ('2022-06-24', 'FB', 1, 0, 167500, 435.0, 942.0), ('2022-07-12', 'MSFT', -1, 10, 255000, 435.0, 942.0), ('2022-07-26', 'MSFT', -1, 10, 255000, 435.0, 942.0), ('2022-08-03', 'AAPL', 1, 9, 165000, 435.0, 942.0), ('2022-08-05', 'IWM', 1, 0, 190000, 435.0, 942.0), ('2022-08-26', 'SPY', -1, 0, 415000, 435.0, 942.0), ('2022-09-26', 'IWM', 1, 0, 168000, 435.0, 942.0), ('2022-09-29', 'SPY', -1, 6, 362000, 435.0, 942.0), ('2022-10-14', 'QQQ', -1, 0, 265000, 435.0, 942.0), ('2022-10-28', 'AAPL', 1, 0, 155000, 435.0, 942.0), ('2023-01-03', 'AAPL', -1, 10, 125000, 435.0, 942.0), ('2023-01-04', 'GOOGL', -1, 9, 88000, 435.0, 942.0), ('2023-01-20', 'GOOGL', 1, 0, 97500, 435.0, 942.0), ('2023-02-02', 'FB', 1, 8, 187500, 435.0, 942.0), ('2023-02-03', 'AAPL', 1, 0, 155000, 435.0, 942.0), ('2023-04-05', 'AMZN', -1, 9, 102000, 435.0, 942.0), ('2023-04-18', 'FB', -1, 10, 217500, 435.0, 942.0), ('2023-04-28', 'SPY', 1, 0, 415000, 435.0, 942.0), ('2023-05-02', 'SPY', -1, 0, 411000, 435.0, 942.0), ('2023-05-04', 'SPY', -1, 0, 404000, 435.0, 942.0), ('2023-05-05', 'AAPL', 1, 0, 172500, 435.0, 942.0), ('2023-05-26', 'QQQ', 1, 0, 345000, 435.0, 942.0), ('2023-06-05', 'IWM', -1, 0, 179000, 435.0, 942.0), ('2023-06-06', 'FB', 1, 10, 275000, 435.0, 942.0), ('2023-06-09', 'FB', 1, 0, 267500, 435.0, 942.0), ('2023-06-22', 'AMZN', 1, 8, 129000, 435.0, 942.0), ('2023-07-05', 'FB', 1, 9, 297500, 435.0, 942.0), ('2023-07-10', 'IWM', 1, 0, 187000, 435.0, 942.0), ('2023-07-21', 'FB', -1, 7, 297500, 435.0, 942.0), ('2023-08-10', 'SPY', 1, 0, 451000, 435.0, 942.0), ('2023-08-24', 'QQQ', -1, 0, 366000, 435.0, 942.0), ('2023-08-29', 'QQQ', 1, 0, 372000, 435.0, 942.0), ('2023-09-06', 'AAPL', -1, 9, 185000, 435.0, 942.0), ('2023-09-08', 'MSFT', 1, 0, 335000, 435.0, 942.0), ('2023-10-06', 'MSFT', 1, 0, 320000, 435.0, 942.0), ('2023-10-17', 'IWM', 1, 6, 175000, 435.0, 942.0), ('2023-10-26', 'FB', -1, 8, 285000, 435.0, 942.0), ('2023-12-05', 'AMZN', 1, 10, 147000, 435.0, 942.0), ('2023-12-07', 'FB', 1, 8, 325000, 435.0, 942.0), ('2023-12-08', 'FB', 1, 0, 332500, 435.0, 942.0)]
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

def norm(x):return .5*math.erfc(-x/math.sqrt(2.))

def signed_delta(S,K,mid,d):
    if not S>0 or not K>0 or not max(0.,d*(S-K))<mid<(S if d>0 else K):return None
    low=0.;high=16.
    logm=math.log(S/K)
    for _ in range(44):
        v=(low+high)/2
        u=logm/v+v*.5
        p=d*(S*norm(d*u)-K*norm(d*(u-v)))
        if p<mid:low=v
        else:high=v
    return d*norm(d*u)

def exact_size(target,delta,cost,cap,depth,legs,available,fixed=0):
    if target is None or target<=0:return 0,'target'
    if delta is None or delta<=0:return 0,'delta'
    low=max(1,math.ceil(.8*target/delta-1e-8))
    high=math.floor(1.2*target/delta+1e-8)
    if fixed:low=max(fixed,low);high=min(high,fixed)
    if high<low:return 0,'band'
    high=min(high,math.floor((min(cap,available-legs)+1.e-8)/cost))
    if high<low:return 0,'cap'
    high=min(high,int(depth))
    if high<low:return 0,'depth'
    return min(high,max(low,math.floor(target/delta+.5))),'ok'

def scale(p,cap,n,legs):
    return p*cap*n+2*legs*(n-1)


def update_allowed(is_seed,arm,pick,kind):
    return True

class MatrixSelect(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020 if SELECT else 2021,11,1)
        self.set_end_date(2023,12,31)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.us={}
        self.hist={}
        for k in CORE+EXTRA:
            u=self.add_equity('META' if k=='FB' else k,Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW)
            u.set_fee_model(ConstantFeeModel(1))
            self.us[k]=u.symbol
            self.hist[k]=[]
        self.plan={day:(i,k,d,dt,st,dc,wc) for i,(day,k,d,dt,st,dc,wc) in enumerate(SIGNALS)}
        self.day=None
        self.per=None
        self.prev={}
        self.opt=set()
        self.rows=[]
        self.c=Counter()
        self.splits_done=set()
        self.work={}
        self.trace=[]
        self.err={yr:np.zeros(5) for yr in (2022,2023)}
        self.signature=hashlib.sha256()
        self.training=[]
        self.bytype=Counter()
        self.complete=Counter()

    def startday(self):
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
                self.reg=family_fit(self.rows,SPLIT)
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
            if not SELECT and kind!=ARM:continue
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
        if not q:raise RuntimeError('missing original')
        return q[1]*100<=b['limit']+1.e-8

    def depth(self,data,v):
        return min(min(data.quote_bars[s].last_bid_size,data.quote_bars[s].last_ask_size) for s in v['legs'])

    def exposure(self,data,b,legs):
        q=self.quote(data,b['s'])
        if not q:return None
        S=sum(q)*.5
        total=0.
        for s,side in legs.items():
            if s==b['s']:total+=side;continue
            p=self.quote(data,s)
            if not p:return None
            r=1 if s.id.option_right==OptionRight.CALL else -1
            d=signed_delta(S,float(s.id.strike_price),sum(p)*.5,r)
            if d is None:return None
            total+=100*d*side
        return total*b['d']

    def size(self,data,b,v,cost,fixed=0):
        target=self.exposure(data,b,{b['orig']:1})
        delta=self.exposure(data,b,v['legs'])
        depth=int(self.depth(data,v))
        n,why=exact_size(target,delta,cost,v['cap'],depth,len(v['legs']),float(self.portfolio.cash),fixed)
        return n,why,round(target or 0.,6),round(delta or 0.,6),depth,round(cost,5),v['cap']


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
                plan=self.size(data,b,v,cap)
                b['plan'][kind]=plan
                v['units']=plan[0] if EQ else 1
                v['usd']=scale(v['pred'][0],cap,v['units'],len(v['legs'])) if v['units'] else 0.
            b['valid'][kind]=v
        if self.test:
            if SELECT:b['pick']=ranking(b['valid'])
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
            n=v['units']
            b['check']=self.size(data,b,v,v['entry'][1],n)
            if EQ and not b['check'][0]:self.c['refused']+=1
            else:
                if v['entry'][1]*n+len(v['legs'])>float(self.portfolio.cash):raise RuntimeError('cash limit')
                b['actual']=b['pick']
                b['placed']=n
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
            if SELECT and update_allowed(not self.test,ARM,b['actual'],kind):
                self.rows.append((self.day,v['feat'],r))
                if self.test:self.c['updateChosen' if kind==b['actual'] else 'updateOther']+=1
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
        if self.test and loss:
            a=np.asarray(loss)
            self.err[self.year]+=np.r_[1.,len(loss),a.mean(axis=0),int(len(loss)>1)]

    def report(self,b):
        if b['pending']:self.record_day(b)
        i=self.signal[0]
        best=b['pick'] or 'CASH'
        actual=b['actual'] or 'CASH'
        names=','.join(sorted(k for k,v in b['live'].items() if 'net' in v)) or 'none'
        gains=' '.join(k+'='+format(v['net'],'.6f') for k,v in sorted(b['live'].items()) if 'net' in v)
        def fmt(x):return ','.join(str(t) for t in x) or '-'
        plans=';'.join(k+':'+fmt(r) for k,r in b['plan'].items()) or '-'
        self.trace.append('DynCase %d %s %s %s %d %s %s %s %s %s %s pnl %s'%(i,b['reason'],best,actual,b['placed'],plans,fmt(b['check']),b.get('depthx',0),b.get('end',0),round(b.get('cashnet',0),6),names,gains or 'none'))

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
        if self.signal or (SELECT and self.year==2021):
            if hm==1030:
                for k in ([self.signal[1]] if self.test else CORE):self.prepare(data,k)
            for b in self.work.values():
                if hm==1031:self.choose(data,b)
                if hm==1032:self.enter(data,b)
                if 1032<hm<=1259:self.track(data,b,hm)
                if hm==1259 and self.test:self.report(b)
        self.done.add(hm)

    def on_order_event(self,event):
        if event.status==OrderStatus.INVALID:self.c['invalid']+=1

    def on_end_of_algorithm(self):
        self.set_runtime_statistic('Remaining',str(int(self.portfolio.invested)+len(self.transactions.get_open_orders())))
        for key in 'signals sessions passedE invalid open close net early late miss31 limit31 miss32 limit32 miss_pick no_contract duplicate missing delayed refused updateChosen updateOther fits'.split():
            self.set_runtime_statistic(key,str(round(self.c[key],6)))
        for k,n in self.complete.items():self.set_runtime_statistic('complete_'+k,str(n))
        for yr,a in self.err.items():
            self.set_runtime_statistic('error'+str(yr),' '.join(format(float(x),'.11g') for x in a))
        for i,n in enumerate(self.training):self.set_runtime_statistic('train'+str(i),str(n))
        for r in self.trace:self.log(r)

