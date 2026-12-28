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
def fitab(rows):
    ct=Counter(day for day,_,_ in rows)
    w=np.array([1./ct[day] for day,_,_ in rows])
    X=np.asarray([x for _,x,_ in rows],float)
    y=np.asarray([v for _,_,v in rows],float)
    m=np.average(X,axis=0,weights=w)
    sd=np.sqrt(np.average((X-m)**2,axis=0,weights=w))
    sd[sd<1.e-9]=1.
    X=(X-m)/sd
    base=np.average(y,weights=w)
    b=np.linalg.solve((X.T*w)@X+20*np.eye(X.shape[1]),X.T@(w*(y-base)))
    return m,sd,base,b

def estimateab(x,model):
    m,sd,base,b=model
    return float(base+((np.asarray(x)-m)/sd)@b)

def admitab(name,e,a,b):
    assert name in ('EXP','VAL','BOTH')
    return e and (name=='VAL' or a) and (name=='EXP' or b)

def sale_worth(bid_est,ask1,ask2):
    return (bid_est-max(ask1,ask2))*100>2.+1.e-9

def relative(x,past):
    if len(past)<60:return None
    ref=float(np.median(past[-60:]))
    if not ref>0:return None
    return x/ref


ARM='VAL'

TYPES={'S':(0,), 'G':(0,1,2,3,4),'R':(0,1,2,3,4),'C':(0,2,3,4),'I':(0,1,3,4),'M':(0,1,2,4),'L':(0,1,2,3)}
def design(blocks,h,a,g):
    z=[e for i in TYPES[g] for e in blocks[i]]
    if g not in ('S','G'):
        z=z+[h,a,h*a]+[f*x for f in (h,a,h*a) for x in z]
    return np.array(z,float)
def expanded(rows):
    out={}
    y=np.asarray([r[0] for r in rows])
    mean=y.mean(axis=0)
    for k in ('D','W'):
        ix=[i for i,r in enumerate(rows) if r[1]==k]
        out[k]=(max(rows[i][2] for i in ix if rows[i][3]),float(y[ix,2].mean()))
    for g in TYPES:
        X=np.asarray([design(*r[4:],g) for r in rows])
        m=X.mean(axis=0)
        sd=X.std(axis=0);sd[sd<1e-9]=1.
        X=(X-m)/sd
        b=np.linalg.solve(X.T@X+20*np.eye(X.shape[1]),X.T@(y-mean))
        out[g]=(m,sd,b,mean)
    return out
def forecast(feat,params):
    out={}
    for g in TYPES:
        m,sd,b,mean=params[g]
        y=mean+((design(*feat,g)-m)/sd)@b
        y[0]=min(1.,max(0.,y[0]))
        y[1]=max(0.,y[1])
        y[2]=min(1.,max(0.,y[2]))
        out[g]=y
    return out
def code(v,params):
    cap,freq=params[v['key']]
    pred=v['vpred']
    exposure=max(v['risk'],v['entry'][1]*100)<=cap+1e-8
    def good(g):return pred[g][3]>0 and pred[g][2]<=freq
    flags=[exposure,good('S'),good('G'),good('R'),pred['R'][3]>0,pred['R'][2]<=freq]
    return sum(1<<j for j,ok in enumerate(flags) if ok)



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


# 31dd8e0ec01d1b49ef2775261111def085a8c711131b0cebed80a50076dff450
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
        self.set_end_date(*((2021,3,31) if PILOT else (2026,12,24)))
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
        self.vrows=[]
        self.trace=[]
        self.abrows={g:[] for g in 'ADW'}
        self.aberr={g+str(yr):np.zeros(3) for g in 'AB' for yr in range(2022,2027)}
        self.rvsets={k:([],[]) for k in self.us}
        self.errors={}
        from datetime import date
        self.vstart=date(2022,1,1)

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
        self.vparam=expanded(self.vrows)
        self.modelsab={g:fitab(rows) for g,rows in self.abrows.items()}
        assert all(max(r[0] for r in rows)<self.lastday for rows in self.abrows.values())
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
        self.vopen={}
        self.raw=None
        self.earlybars={}
        self.x0={}
        self.xrel={}
        self.fore={}
        self.beginab={}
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
        if self.year>=2024:self.c['eval']+=1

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
            if v['key']!='U':
                qb=data.quote_bars.get(v['s'])
                sizeb,sizea=float(qb.last_bid_size),float(qb.last_ask_size)
                qty,weighted,high,low=self.vopen[v['k']]
                spot=v['spot']
                vw=weighted/qty if qty else spot
                blocks=[v['SIM'],[v['dte'],v['money']*d,math.log1p(p),math.log1p((ask-bid)/p)],
                  [d,v['x'],v['volprev'],v['gap']*d,abs(v['impulse']),d*(spot/vw-1),math.log1p(qty),d*(spot-low-(high-low)/2)/max(.01,high-low)],
                  [t,vol,short,v7,fall,d*short],[math.log1p(sizeb),math.log1p(sizea),(sizeb-sizea)/(sizeb+sizea)]]
                v['vf']=(blocks,int(v7>vol),int(d*short>0))
                v['bx']=[d,v['x'],v['volprev'],v['money']*d,v['dte'],math.log1p(ask),(ask-bid)/ask]
                if self.test:
                    v['br']=estimateab(v['bx'],self.modelsab[v['key']])
                    v['vpred']=forecast(v['vf'],self.vparam)
            if self.test:
                v['score'],v['p']=predict(v,self.reg)
                self.c['cand_'+v['key']]+=1
                if v['k'] in CORE:
                    self.c['core_candidates']+=1
                    self.corehash.update(repr((str(self.lastday),v['name'],v['d'],v['spot'],q,v['x'])).encode())
            self.available.append(v)
        if self.test:
            mode='MOV'
            self.raw=pick(self.available,mode,10000.,'ALL')
            self.choices={'ALL':None}
            v=self.raw
            kind='P'
            if v is None or v['key']=='U':
                alt=[z for z in self.available if z['key']=='D' and z['risk']<=self.vparam['D'][0]+1.e-8]
                self.c['unranked']+=1
                self.c['examined']+=len(alt)
                v=min(alt,key=lambda z:(-z['x']/(1+z['cost']),z['name'])) if alt and self.year>=2024 else None
                kind='S'
            if v is not None:
                self.c['tape'+kind]+=1
                self.log('MFT '+str(self.lastday)+' '+kind+' '+v['k']+' '+str(v['d'])+' '+str(v['dte'])+' '+str(round(v['s'].id.strike_price*1000))+' '+str(round(self.vparam['D'][0],6))+' '+str(round(self.vparam['W'][0],6)))
            if self.raw is not None:self.c['raw']+=1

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
        v=self.raw
        if v is None:return
        if v['key']=='U':
            self.c['rawU']+=1
            return
        if 'entry' not in v:
            self.c['rawMiss']+=1
            return
        self.vflags=code(v,self.vparam)
        e=bool(self.vflags&1)
        a=self.fore.get(v['k'],-1.)>1.
        bid_est=v['br']*v['quote'][1]
        b=sale_worth(bid_est,v['quote'][1],v['entry'][1])
        v['detail']=dict(day=self.lastday,e=int(e),a=int(a),b=int(b),v3=int(self.vflags&9==9),fa=self.fore.get(v['k'],-1.),y=-1.,margin=100*(bid_est-max(v['quote'][1],v['entry'][1]))-2)
        self.trace.append(v['detail'])
        if self.year<2024 or not (self.vflags&9==9 and b):return
        self.c['picks']+=1
        if v['entry'][1]*100+1>float(self.portfolio.cash):
            self.c['failed_pick']+=1
            return
        self.choices['ALL']=v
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
            if v['key']!='U':
                underlying=next((u for u in self.available if u['key']=='U' and u['k']==v['k']),None)
                if underlying is not None:self.learn(v,underlying,net,stress)
                else:self.c['no_u']+=1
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
                if hm<=1030:
                    acc=self.vopen.setdefault(k,[0.,0.,0.,1.e12])
                    acc[0]+=float(b.volume)
                    acc[1]+=float(b.volume)*float(b.close)
                    acc[2]=max(acc[2],float(b.high))
                    acc[3]=min(acc[3],float(b.low))
        if self.year==2020:return
        self.evidence_ab(data,hm)
        if hm==1030:self.prepare(data)
        if hm==1031:self.decide(data)
        if hm==1032:self.enter(data)
        if EARLY and 1032<hm<1132:self.check_early(data,hm)
        if 1132<=hm<=1259 and self.available:
            self.exits(data,hm)
            if all('entry' not in v or 'end' in v for v in self.available):self.record()
        if hm==1259 and self.available:self.record()
        self.done.add(hm)

    def evidence_ab(self,data,hm):
        if hm<=1030 or hm in (1032,1132):
            for k,s in self.us.items():
                b=data.bars.get(s)
                if b is None or b.is_fill_forward or b.end_time!=self.time:continue
                px=float(b.close)
                if px<=0:continue
                if hm<=1030:
                    seq=self.earlybars.setdefault(k,[])
                    if hm==931:seq.append(float(b.open))
                    seq.append(px)
                    if hm==1030 and len(seq)==61 and min(seq)>0:
                        rv=float(np.linalg.norm(np.diff(np.log(seq))))
                        self.x0[k]=rv
                        xr=relative(rv,self.rvsets[k][0])
                        if xr is not None:
                            self.xrel[k]=xr
                            if self.test:self.fore[k]=estimateab([xr],self.modelsab['A'])
                elif hm==1032:
                    self.beginab[k]=px
                elif k in self.beginab and k in self.x0:
                    obs=abs(math.log(px/self.beginab[k]))
                    hx,hy=self.rvsets[k]
                    yr=relative(obs,hy)
                    if yr is not None and k in self.xrel:
                        self.abrows['A'].append((self.lastday,[self.xrel[k]],yr))
                        if self.test:
                            self.aberr['A'+str(self.year)]+=np.array([1.,(self.fore[k]-yr)**2,(yr-1)**2])
                            if self.raw is not None and self.raw['k']==k and 'detail' in self.raw:
                                self.raw['detail']['y']=yr
                    hx.append(self.x0[k])
                    hy.append(obs)
        if hm==1132:
            for v in self.available:
                if v['key']=='U' or 'entry' not in v:continue
                q=self.quote(data,v['s'])
                if not q:continue
                ratio=q[0]/v['quote'][1]
                self.abrows[v['key']].append((self.lastday,v['bx'],ratio))
                if self.test:
                    self.aberr['B'+str(self.year)]+=np.array([1.,(v['br']-ratio)**2,(v['quote'][0]/v['quote'][1]-ratio)**2])


    def learn(self,v,u,net,stress):
        if 'entry' not in u or 'end' not in u:
            self.c['no_u']+=1
            return
        r=(sum(u['end'])/sum(u['entry'])-1)
        ret=net/(v['entry'][1]*100)
        y=np.array([float(r*v['d']>0),abs(r)/v['volprev'],float(ret<=-.5),ret])
        self.vrows.append((y,v['key'],v['risk'],v['k'] in CORE,*v['vf']))
    def on_end_of_algorithm(self):
        self.set_runtime_statistic('Remaining',str(int(self.portfolio.invested)+len(self.transactions.get_open_orders())))
        for k in ['orders_in','orders_out','failed_pick','sessions','picks','missing_exit','delayed','fits','no_u','no_entry_quote','no_dec_quote','raw','rawU','rawMiss','core_candidates','cand_D','cand_W','META_pre','META_post']:
            self.set_runtime_statistic(k,str(self.c[k]))
        self.set_runtime_statistic('CashALL',' '.join(str(round(n,5)) for n in self.sens['ALL']))
        for key in ['eval','unranked','examined','tapeP','tapeS','invalid','rawMiss','late_trade','rawU']:
            self.set_runtime_statistic(key,str(self.c[key]))
        self.set_runtime_statistic('LastDay',str(self.lastday))
    def on_order_event(self,event):
        if event.status==OrderStatus.INVALID:self.c['invalid']+=1
