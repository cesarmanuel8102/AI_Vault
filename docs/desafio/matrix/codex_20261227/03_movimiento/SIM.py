from AlgorithmImports import *
from datetime import timedelta
from collections import Counter
import numpy as np
import hashlib
import math

MODE='SIM'
PILOT=MODE=='PIL'
# 07e0e9c54cfaf2e0dbedda27a6d2dd33c5b17db90879ac78100c467c41f1d478
def model_fit(rows,flag):
    X=np.array([v[flag] for v in rows],float)
    w=np.array([v['w'] for v in rows],float)
    m=np.average(X,axis=0,weights=w)
    sd=np.sqrt(np.average((X-m)**2,axis=0,weights=w))
    sd[sd<1e-9]=1.
    X=(X-m)/sd
    y=np.array([[v['r'],float(v['r']<=-.50)] for v in rows])
    base=np.average(y,axis=0,weights=w)
    beta=np.linalg.solve((X.T*w)@X+20*np.eye(X.shape[1]),(X.T*w)@(y-base))
    return m,sd,base,beta

def logistic(obs):
    x,y=np.array(obs,float).T
    mu=x.mean()
    sd=max(x.std(),1e-9)
    X=np.column_stack([np.ones(len(y)),(x-mu)/sd])
    reg=np.diag([0.,20.])
    b=np.zeros(2)
    for _ in range(18):
        p=1/(1+np.exp(-np.clip(X@b,-30,30)))
        d=np.linalg.solve((X.T*(p*(1-p)))@X+reg+1e-10*np.eye(2),X.T@(y-p)-reg@b)
        b+=d
        if np.linalg.norm(d)<1e-9:break
    return mu,sd,b

def predict(v,models):
    key=v['key']
    scores={}
    for mode in ('V2','SIM'):
        m,sd,base,beta=models[mode]
        rr,tail=base+((np.array(v[mode])-m)/sd)@beta
        tail=float(np.clip(tail,0,1))
        scores[mode]=rr if mode=='SIM' else (rr-tail if tail<=base[1] else -2.)
    mu,sd,b=models['log']
    prob=1/(1+math.exp(-float(np.clip(b[0]+b[1]*(v['x']-mu)/sd,-30,30))))
    mm=models['means'].get(key)
    scores['MOV']=mm[1]*prob+mm[0]*(1-prob)-v['cost'] if mm is not None else -2.
    return scores,prob

def pick(seq,mode,limit,mask):
    ok=[v for v in seq if v['score'][mode]>0 and v['risk']+1<=limit and not (mask=='NS' and v['q']<0) and not (mask=='NZ' and v['key']=='D')]
    if ok:return min(ok,key=lambda v:(-v['score'][mode],v['name']))

class MFMovimiento(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020,11,1)
        self.set_end_date(*((2021,3,31) if PILOT else (2023,12,31)))
        self.set_cash(10000)
        self.set_time_zone("America/New_York")
        self.us={}
        self.hist={}
        for k in ('IWM','QQQ','SPY'):
            u=self.add_equity(k,Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW)
            u.set_fee_model(ConstantFeeModel(1))
            self.us[k]=u.symbol
            self.hist[k]=[]
        self.lastday=None
        self.period=None
        self.opts=[]
        self.training_rows=[]
        self.ys=[]
        self.reg=None
        self.c=Counter()
        self.digest=hashlib.sha256()
        self.position_symbol=None
        self.stopout=None
        self.mkt=None
        self.done=set()
        self.prevprices={}
        self.sens={k:[0,0.,0.,0.] for k in ['NS','NZ','ALL']}
        self.sumerr=0.
        self.errn=0
        self.correct=0
        self.last_dec=None

    def mark(self,*args):
        self.digest.update((repr(args)+'\n').encode())

    def fit(self):
        if len(self.training_rows)<5 or len(self.ys)<5:return
        r=self.training_rows
        stats={}
        for k in ('U','D','W'):
            vals=[[v['grossmid'] for v in r if v['key']==k and v.get('cont')==b] for b in (0,1)]
            if min(map(len,vals))>0:stats[k]=[np.mean(z) for z in vals]
        self.reg={'V2':model_fit(r,'V2'),'SIM':model_fit(r,'SIM'),'log':logistic(self.ys),'means':stats}
        self.c['fits']+=1
        self.mark('fit',self.period,len(r),len(self.ys))

    def daystart(self):
        if self.position_symbol is not None or self.portfolio.invested or self.transactions.get_open_orders():
            raise RuntimeError('overnight residual')
        for s in self.opts:self.remove_security(s)
        self.opts=[]
        for k,p in self.prevprices.items():
            self.hist[k].append(p)
        self.prevprices={}
        self.done=set()
        self.op={}
        self.pool=[]
        self.available=[]
        self.choices={}
        self.lastday=self.time.date()
        self.year=self.time.year
        self.test=self.year>=2022 or (PILOT and self.time.month==3 and self.year==2021)
        per=(self.year,(self.time.month-1)//3)
        if self.test and (self.period!=per or (PILOT and not self.reg)):
            self.period=per
            self.fit()
            if not self.reg:raise RuntimeError('no training inputs')
        if self.test:self.c['sessions']+=1

    def quote(self,data,s):
        a=data.quote_bars.get(s)
        if a is None or a.bid is None or a.ask is None or a.is_fill_forward or a.end_time!=self.time:return None
        b,h=float(a.bid.close),float(a.ask.close)
        if 0<b<=h and min(a.last_bid_size,a.last_ask_size)>=1:
            return b,h
        return None

    def prepare(self,data):
        spy=np.asarray(self.hist['SPY'],float)
        if len(spy)<29:return
        sr=spy[1:]/spy[:-1]-1
        self.mkt=[spy[-1]/spy[-29]-1,sr[-28:].std(ddof=1),spy[-1]/spy[-8]-1,sr[-7:].std(ddof=1),spy[-1]/spy[-63:].max()-1]
        for k,s in self.us.items():
            t=data.bars.get(s)
            hist=np.asarray(self.hist[k],float)
            if k not in self.op or t is None or t.is_fill_forward or t.end_time!=self.time or len(hist)<21:
                self.c['no_momentum']+=1
                continue
            spot=float(t.close)
            r=spot/self.op[k]-1
            vol=(hist[-20:]/hist[-21:-1]-1).std(ddof=1)
            if not r or not vol:
                self.c['flat']+=1
                continue
            d=1 if r>0 else -1
            base=dict(k=k,d=d,x=abs(r)/vol,spot=spot)
            self.pool.append(dict(base,s=s,key='U',dte=0,money=0.,q=d,mul=1,name=k+'U'))
            typ=OptionRight.CALL if d>0 else OptionRight.PUT
            chain=self.option_chain_provider.get_option_contract_list(s,self.time)
            choices={}
            for opt in chain:
                if opt.id.option_right!=typ:continue
                dt=(opt.id.date.date()-self.lastday).days
                if dt!=0 and not 5<=dt<=10:continue
                key='D' if dt==0 else 'W'
                st=float(opt.id.strike_price)
                rank=(abs(dt-7),dt,abs(st-spot),st,str(opt))
                if key not in choices or rank<choices[key][0]:choices[key]=(rank,opt)
            if not choices:self.c['empty_chain']+=1
            for key in ('D','W'):
                if key not in choices:
                    self.c['no_'+key]+=1
                    continue
                rank,opt=choices[key]
                sec=self.add_option_contract(opt,Resolution.MINUTE)
                sec.set_fee_model(ConstantFeeModel(1))
                self.opts.append(opt)
                if float(sec.symbol_properties.contract_multiplier)!=100:
                    self.c['multiplier']+=1
                    continue
                self.pool.append(dict(base,s=opt,key=key,dte=rank[1],money=rank[3]/spot-1,q=1,mul=100,name=k+key))

    def decide(self,data):
        for v in self.pool:
            q=self.quote(data,v['s'])
            if not q:
                self.c['no_dec_quote']+=1
                continue
            bid,ask=q
            p=ask if v['q']>0 else bid
            risk=p*v['mul']
            cost=((ask-bid)*v['mul']+2)/risk
            d=v['d']
            t,vol,short,v7,fall=self.mkt
            v.update(risk=risk,cost=cost,quote=q)
            v['SIM']=[cost,float(v['key']=='D')]
            v['V2']=[d,math.log1p(v['dte']),v['q']*math.log1p(p),math.log1p((ask-bid)/p),math.log1p(risk),t,vol,v['money'],0.,short,v7,fall,d*short,cost]+[float(v['key']==a) for a in ('D','U','W')]
            self.mark(str(self.lastday),v['name'],str(v['s']),q,v['x'],v['V2'])
            if self.test:
                v['score'],v['p']=predict(v,self.reg)
                self.c['cand_'+v['key']]+=1
            self.available.append(v)
        if self.test:
            mode=MODE if not PILOT else 'MOV'
            for mask in self.sens:
                self.choices[mask]=pick(self.available,mode,min(10000.,float(self.portfolio.cash)) if mask=='ALL' else min(10000.,10000+self.sens[mask][1]),mask)
            if self.choices['ALL'] is None:self.c['cash']+=1
            else:self.c['picks']+=1

    def enter(self,data):
        for v in self.available:
            q=self.quote(data,v['s'])
            if not q or (q[1] if v['q']>0 else q[0])*v['mul']+1>10000:
                self.c['no_entry_quote']+=1
                self.mark('miss',v['name'])
                continue
            v['entry']=q
            self.mark('entry',v['name'],q)
        if not self.test:return
        v=self.choices['ALL']
        if v is None:return
        if 'entry' not in v or max(v['entry'])*v['mul']+1>float(self.portfolio.cash):
            self.c['failed_pick']+=1
            return
        mode=MODE if not PILOT else 'MOV'
        tag='E|{}|{}|{}|{}|{}|{:.7f}|{:.7f}|{:.7f}'.format(v['name'],v['d'],v['dte'],*v['quote'],v['score'][mode],v['p'],v['risk'])
        self.market_order(v['s'],v['q'],tag=tag)
        self.position_symbol=v['s']
        self.c['orders_in']+=1

    def exits(self,data,hm):
        for v in self.available:
            if 'entry' not in v or 'end' in v:continue
            q=self.quote(data,v['s'])
            if q is None:continue
            v['end']=q
            if hm!=1132:self.c['delayed']+=1
            self.mark('exit',hm,v['name'],q)
            if self.position_symbol==v['s']:
                if self.transactions.get_open_orders(v['s']):raise RuntimeError('pending entry')
                qty=int(self.portfolio[v['s']].quantity)
                if qty!=v['q']:raise RuntimeError('unconfirmed entry')
                self.market_order(v['s'],-qty,tag='X|'+v['name'])
                self.c['orders_out']+=1
                if hm!=1132:self.c['late_trade']+=1
                self.position_symbol=None

    def record(self):
        per=Counter()
        obs={}
        finished=[]
        for v in self.available:
            if 'entry' not in v:continue
            if 'end' not in v:
                self.c['missing_exit']+=1
                continue
            eb,ea=v['entry'];xb,xa=v['end']
            mid=v['mul']*v['q']*(xb+xa-eb-ea)/2
            net=v['mul']*(xb-ea if v['q']>0 else eb-xa)-2
            stress=net-2-(ea-eb+xa-xb)*v['mul']/2
            v.update(grossmid=mid/v['risk'],r=net/v['risk'])
            if v['key']=='U':
                obs[v['k']]=int(mid>0)
                self.ys.append((v['x'],int(mid>0)))
                if self.test:
                    self.sumerr+=(v['p']-int(mid>0))**2
                    self.errn+=1
                    self.correct+=int((v['p']>.5)==(mid>0))
            per[v['k']]+=1
            finished.append(v)
            if self.test:
                for mask,chosen in self.choices.items():
                    if chosen is v:
                        row=self.sens[mask]
                        row[0]+=1;row[1]+=net;row[2]+=stress;row[3]=min(row[3],net)
        for v in finished:
            if v['k'] in obs:v['cont']=obs[v['k']]
            v['w']=1/per[v['k']]
            self.training_rows.append({key:v[key] for key in ('w','cont','key','V2','SIM','r','grossmid') if key in v})
        self.available=[]
        self.pool=[]

    def on_data(self,data):
        hm=self.time.hour*100+self.time.minute
        if hm<931 or hm>1600:return
        if self.lastday!=self.time.date():self.daystart()
        if hm in self.done:return
        for k,s in self.us.items():
            b=data.bars.get(s)
            if b is not None and not b.is_fill_forward:
                self.prevprices[k]=float(b.close)
                if hm==931:self.op[k]=float(b.open)
        if self.year==2020:return
        if hm==1030:self.prepare(data)
        if hm==1031:self.decide(data)
        if hm==1032:self.enter(data)
        if 1132<=hm<=1259 and self.available:
            self.exits(data,hm)
            if all('entry' not in v or 'end' in v for v in self.available):self.record()
        if hm==1259 and self.available:self.record()
        self.done.add(hm)

    def on_end_of_algorithm(self):
        for k,v in self.c.items():self.set_runtime_statistic(k,str(v))
        self.set_runtime_statistic('Tape',self.digest.hexdigest())
        self.set_runtime_statistic('Remaining',str(int(self.portfolio.invested)+len(self.transactions.get_open_orders())))
        self.set_runtime_statistic('Direction','%s %s %.8f'%(self.errn,self.correct,self.sumerr))
        for k,v in self.sens.items():self.set_runtime_statistic('Cash'+k,' '.join(str(round(n,5)) for n in v))

