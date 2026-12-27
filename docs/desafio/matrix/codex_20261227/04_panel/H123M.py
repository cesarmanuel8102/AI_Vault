from AlgorithmImports import *
from datetime import timedelta
from collections import Counter
import numpy as np
import hashlib
import math

MODE='H123'
PILOT=False
CORE=('IWM','QQQ','SPY')
EXTRA=('DIA','XLF','XLE','XLK','AAPL','MSFT','AMZN','GOOGL','FB')
WIDE=MODE in ('H1','H123')
MAG=MODE in ('H2','H123')
EARLY=MODE in ('H3','H123')
CHECK=MODE=='H3'
# Shadow only. Never modify candidate order or place trades here.
GROUPS={'simple':(0,), 'all':(0,1,2,3),'no_contract':(0,2,3),'no_impulse':(0,1,3),'no_regime':(0,1,2)}
def scorefit(rows):
    # targets in return on premium, and indicator of losing >=50% of premium
    y=np.asarray([[r['r'],float(r['r']<=-.5)] for r in rows])
    result={}
    for name,ids in GROUPS.items():
        x=np.array([[z for i in ids for z in r['features'][i]] for r in rows])
        m=x.mean(axis=0);sd=x.std(axis=0);sd[sd<1e-9]=1.
        x=(x-m)/sd
        b=np.linalg.solve(x.T@x+20*np.eye(x.shape[1]),x.T@(y-y.mean(axis=0)))
        result[name]=(m,sd,b,y.mean(axis=0))
    for k in ('D','W'):
        obs=[float(r['r']<=-.5) for r in rows if r['key']==k]
        result[k]=np.mean(obs) if obs else None
    return result
def scoreone(features,model):
    out={}
    for name,ids in GROUPS.items():
        m,sd,b,base=model[name]
        x=np.array([z for i in ids for z in features[i]])
        r,p=base+((x-m)/sd)@b
        out[name]=(float(r),float(np.clip(p,0.,1.)))
    return out
def magnitude(rows,mu,sd):
    ans={}
    for k in ('U','D','W'):
        pairs=[]
        for c in [0,1]:
            raw=[((r['x']-mu)/sd,r['grossmid']) for r in rows if r['key']==k and r.get('cont')==c]
            if not raw:break
            x,y=np.array(raw).T
            a=x-x.mean()
            slope=(a@(y-y.mean()))/(a@a+20.)
            pairs.append((y.mean()-x.mean()*slope,slope))
        if len(pairs)==2:ans[k]=pairs
    return ans
def target_reached(entry,now,d,vol):
    return (now/entry-1)*d>=vol*math.sqrt(60/390)


# 0e5b3406b72c05edd4f3f4aaf8641df2eb1c8230fd95fe875823ada2ec7479b0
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
    if MAG and key in models['magnitude']:
        mm=[a+sl*(v['x']-mu)/sd for a,sl in models['magnitude'][key]]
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
        for k in CORE+(EXTRA if WIDE else ()):
            u=self.add_equity('META' if k=='FB' else k,Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW)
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
        self.rawstats=Counter()
        self.corehash=hashlib.sha256()
        self.spl_done=set()
        self.early_at=None
        self.early_quote=None
        self.eligible_by_k=Counter()
        self.veto=Counter()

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
        if MAG:self.reg['magnitude']=magnitude(r,*self.reg['log'][:2])
        if CHECK:self.shmodel=scorefit([v for v in r if v['key']!='U'])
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
        self.early_at=None
        self.early_quote=None
        self.watch=None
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
            if k not in CORE and not self.test:continue
            t=data.bars.get(s)
            hist=np.asarray(self.hist[k],float)
            if k not in self.op or t is None or t.is_fill_forward or t.end_time!=self.time or len(hist)<21:
                self.c['no_momentum']+=1
                continue
            spot=float(t.close)
            if self.test:
                self.eligible_by_k[k]+=1
                if k=='FB':
                    early=self.lastday.isoformat()<'2022-06-09'
                    self.c['META_pre' if early else 'META_post']+=1
                    if early and not self.c['first_mapped']:
                        self.c['first_mapped']=round(spot,3)
            r=spot/self.op[k]-1
            vol=(hist[-20:]/hist[-21:-1]-1).std(ddof=1)
            if not r or not vol:
                self.c['flat']+=1
                continue
            d=1 if r>0 else -1
            base=dict(k=k,d=d,x=abs(r)/vol,spot=spot,volprev=vol,gap=self.op[k]/hist[-1]-1,impulse=r)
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
            if v['key']!='U' and CHECK:
                v['features']=[v['SIM'],[v['dte'],v['money']*d,math.log1p(p),math.log1p((ask-bid)/p)], [d,v['x'],v['volprev'],v['gap']*d,abs(v['impulse'])],[t,vol,short,v7,fall,d*short]]
                if self.test:v['estimates']=scoreone(v['features'],self.shmodel)
            if self.test:
                v['score'],v['p']=predict(v,self.reg)
                self.c['cand_'+v['key']]+=1
                if v['k'] in CORE:
                    self.c['core_candidates']+=1
                    self.corehash.update(repr((str(self.lastday),v['name'],v['d'],v['spot'],q,v['x'])).encode())
            self.available.append(v)
        if self.test:
            mode='MOV'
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
        mode='MOV'
        if EARLY:
            uq=self.quote(data,self.us[v['k']])
            if uq:self.watch=(v,sum(uq)/2)
            else:self.c['no_reference']+=1
        tag='E|{}|{}|{}|{}|{}|{:.7f}|{:.7f}|{:.7f}'.format(v['name'],v['d'],v['dte'],*v['quote'],v['score'][mode],v['p'],v['risk'])
        self.market_order(v['s'],v['q'],tag=tag)
        self.position_symbol=v['s']
        self.c['orders_in']+=1

    def check_early(self,data,hm):
        if not self.watch or self.position_symbol is None:return
        v,ref=self.watch
        if self.early_at is None:
            q=self.quote(data,self.us[v['k']])
            if q and target_reached(ref,sum(q)/2,v['d'],v['volprev']):
                self.early_at=hm
                self.c['triggers']+=1
            return
        if hm<=self.early_at:return
        q=self.quote(data,v['s'])
        if q is None:return
        if self.transactions.get_open_orders(v['s']):raise RuntimeError('pending early')
        qty=int(self.portfolio[v['s']].quantity)
        if qty!=v['q']:raise RuntimeError('entry not filled')
        self.market_order(v['s'],-qty,tag='T|'+v['name']+'|'+str(self.early_at))
        self.position_symbol=None
        self.early_quote=q
        self.c['early_closes']+=1
        self.c['orders_out']+=1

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

    def scorecheck(self,v,net,stress):
        if not CHECK or not self.test or v['key']=='U':return
        k=v['key']
        loss=int(v['r']<=-.5)
        self.rawstats[k+'n']+=1
        self.rawstats[k+'loss']+=loss
        for g,(pred,p) in v['estimates'].items():
            self.rawstats[k+g+'M']+=(v['r']-pred)**2
            self.rawstats[k+g+'B']+=(loss-p)**2
        est,prob=v['estimates']['all']
        alarm=self.shmodel[k] is not None and prob>self.shmodel[k]
        if alarm:
            self.rawstats[k+'warnings']+=1
            self.rawstats[k+'caught']+=loss
        if self.choices['ALL'] is v and (est<=0 or alarm):
            self.veto['removed']+=1
            self.veto['winners']+=int(net>.000001)
            self.veto['net']+=net
            self.veto['stress']+=stress
            self.veto['alarmOnly']+=int(alarm)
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
                if v['k'] in CORE:self.ys.append((v['x'],int(mid>0)))
                if self.test:
                    self.sumerr+=(v['p']-int(mid>0))**2
                    self.errn+=1
                    self.correct+=int((v['p']>.5)==(mid>0))
            self.scorecheck(v,net,stress)
            per[v['k']]+=1
            finished.append(v)
            if self.test:
                for mask,chosen in self.choices.items():
                    if chosen is v:
                        if self.early_quote and mask=='ALL':
                            xb,xa=self.early_quote
                            net=v['mul']*(xb-ea if v['q']>0 else eb-xa)-2
                            stress=net-2-(ea-eb+xa-xb)*v['mul']/2
                        row=self.sens[mask]
                        row[0]+=1;row[1]+=net;row[2]+=stress;row[3]=min(row[3],net)
        for v in finished:
            if v['k'] not in CORE:continue
            if v['k'] in obs:v['cont']=obs[v['k']]
            v['w']=1/per[v['k']]
            self.training_rows.append({key:v[key] for key in ('w','cont','key','V2','SIM','r','grossmid','x','features') if key in v})
        self.available=[]
        self.pool=[]

    def on_data(self,data):
        if WIDE and len(data.splits)>0:
            for k in EXTRA:
                split=data.splits.get(self.us[k])
                key=(k,self.time.date())
                if split is not None and split.type==SplitType.SPLIT_OCCURRED and key not in self.spl_done:
                    self.spl_done.add(key)
                    f=float(split.split_factor)
                    self.hist[k]=[pr*f for pr in self.hist[k]]
                    if k in self.prevprices:self.prevprices[k]*=f
                    self.c['split_'+k]+=1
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
        if EARLY and 1032<hm<1132:self.check_early(data,hm)
        if 1132<=hm<=1259 and self.available:
            self.exits(data,hm)
            if all('entry' not in v or 'end' in v for v in self.available):self.record()
        if hm==1259 and self.available:self.record()
        self.done.add(hm)

    def on_end_of_algorithm(self):
        self.set_runtime_statistic('CoreHash',self.corehash.hexdigest()[:24])
        if WIDE:
            self.set_runtime_statistic('FB_end',self.us['FB'].value)
            self.set_runtime_statistic('meta_root',str(self.us['FB'].id.symbol))
            for k,v in self.eligible_by_k.items():self.set_runtime_statistic('valid_'+k,str(v))
        for k,v in self.c.items():self.set_runtime_statistic(k,str(v))
        for k,v in self.rawstats.items():self.set_runtime_statistic('S_'+k,str(round(v,9)))
        for k,v in self.veto.items():self.set_runtime_statistic('Veto_'+k,str(round(v,7)))
        self.set_runtime_statistic('Tape',self.digest.hexdigest()[:24])
        self.set_runtime_statistic('Remaining',str(int(self.portfolio.invested)+len(self.transactions.get_open_orders())))
        self.set_runtime_statistic('Direction','%s %s %.8f'%(self.errn,self.correct,self.sumerr))
        for k,v in self.sens.items():self.set_runtime_statistic('Cash'+k,' '.join(str(round(n,5)) for n in v))

