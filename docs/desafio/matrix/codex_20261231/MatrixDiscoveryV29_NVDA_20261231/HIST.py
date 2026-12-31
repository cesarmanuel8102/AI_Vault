from AlgorithmImports import *
from QuantConnect.DataSource import TiingoNews
from datetime import datetime,timedelta
from collections import Counter, defaultdict, deque
import numpy as np,hashlib
import mf_signals_model as L
import mf_signals_econ as E
import mf_signals_v3 as V
import mf_signals_v5 as W
import mf_signals_v10 as J
import mf_signals_v16 as T
import mf_signals_entry as R
import mf_signals_esummary as S
import mf_signals_v7 as H
import json
def flat(a):
    return ','.join(str(int(x)) if x==int(x) else str(round(float(x),7)) for x in a)
class HistoryTrial(T.Trial):
    # Only unselected counterfactuals can outlive a slot in a separate tracker.
    def __init__(self):
        super().__init__()
        self.pending16=[];self.missing16=[];self.recovered16=[]
    def shift(self,h):
        for k,v in h.items():setattr(self,k,v)
    def snapshot(self):
        return {k:getattr(self,k) for k in ('scan','group','mids','ent16','bid16','snap16')}
    def expire(self,h):
        tr=h['scan'][0]
        assert h['group']==1
        self.missing16.append([tr[1],tr[2],tr[3],max(h['bid16'],default=-1)])
        self.num[1]+=1
        self.b16[1,:,8]+=1
    def endday(self):
        for h in self.pending16:self.expire(h)
        self.pending16=[]
        if self.scan is not None and self.group==1:
            self.expire(self.snapshot());self.scan=None
    def watch(self,m,quotes,b):
        # Resolve delayed diagnostic quotes without overwriting the current window.
        if self.pending16:
            current=self.snapshot()
            unresolved=[]
            for h in self.pending16:
                tr,_,keys,legs,_,_,end=h['scan']
                z=H.money(keys,quotes(legs),False) if m<end else None
                if z:
                    self.shift(h)
                    self.bid16[m-tr[2]]=T.price(z)
                    self.done16(m-tr[2])
                    self.recovered16.append([tr[1],tr[2],m])
                else:unresolved.append(h)
            self.shift(current)
            self.pending16=unresolved
        if self.scan is not None and self.group==1 and m>=self.scan[-1]:
            self.expire(self.snapshot());self.scan=None
        super().watch(m,quotes,b)
        if self.scan is not None and m-self.scan[0][2]>=119 and self.group==1:
            self.pending16.append(self.snapshot());self.scan=None

class SpecialistEstadoHistoric(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2013,1,1)
        self.set_end_date(2018,12,31)
        self.set_cash(10000)
        self.study23_=R.Research()
        self.set_time_zone('America/New_York')
        self.syms={s:self.add_equity(s,Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol for s in L.ALL+('TSM','AVGO')}
        self.news_syms={s:self.add_data(TiingoNews,self.syms[s],fill_forward=False).symbol for s in ('NVDA',)}
        self.news_=defaultdict(deque);self.titles_=defaultdict(set)
        self.day_=None;self.dates_=[];self.q_=None;self.rows_=[];self.fit_=None;self.records_=[]
        self.ac_=J.Ledger();self.trial_=HistoryTrial();self.blocked16=[]
        self.months_=defaultdict(lambda:np.zeros(12));self.hist_=[];self.snap_={};self.ivfit_=None
        self.audit_=defaultdict(Counter)
        self.pending_={};self.hash_=hashlib.sha256()
        self.set_=set();self.peers19_={}
        self.auditq_={};self.skips_=[]
    def start_(self,day):
        self.far_data29_=None
        self.study23_.extra29={}
        if self.day_ is not None:self.study23_.roll(self.bars_['NVDA'])
        if self.day_ is not None:self.study23_.endday(self.bars_)
        self.trial_.endday()
        if self.trial_.cur is not None or self.trial_.scan is not None:raise RuntimeError('Open trial at new day')
        if self.ac_.live:raise RuntimeError('Unresolved '+str(self.dt_)+str(list(self.ac_.live)))
        self.day_=day;self.dt_=day.year*10000+day.month*100+day.day
        self.dates_.append(self.dt_)
        self.seen_=set();self.bars_={s:{} for s in self.syms}
        self.pending_.clear();self.picks_={};self.pre_={}
        self.ch_={}
        self.hours_=self.securities[self.syms['NVDA']].exchange.hours
        close=self.hours_.get_next_market_close(self.time,False)
        self.close_=close.hour*60+close.minute
        q=day.year*4+(day.month-1)//3
        if q!=self.q_:
            self.q_=q
            self.rows_=[r for r in self.rows_ if r[0]>=q-8]
            if day.year>=2015:
                
                self.ac_.refresh(q);self.trial_.refresh(q);self.study23_.refresh(q)
                pool=[r for r in self.rows_ if r[1]<7 and q-8<=r[0]<q]
                holes=sorted(set(range(q-8,q))-set(r[0] for r in pool))
                partial=[]
                for s in V.SYMS:
                    slots=[r[2] for r in pool if r[1]==V.TARGETS.index(s)]
                    if len(slots)>=100 and len(set(slots))<3:partial.append(s)
                if holes or partial:
                    self.skips_.append([q,holes,partial])
                    self.fit_=None;self.ivfit_=None
                    return
                self.fit_,stat=V.train(self.rows_,q)
                self.ivfit_,n=W.train(self.hist_,q)
                stat.append(n)
                assert stat[2]<self.dt_
                self.records_.append('F,'+flat(stat))

        if day.day<=4 and day.month in (1,4,7,10):self.set_runtime_statistic('dateNV',str(self.dt_))
    def chain_(self,name,m):
        self.expiries_={}
        if m+60>=self.close_ or m-2 not in self.bars_[name]:return
        if name not in self.ch_:
            pool=defaultdict(dict)
            for s in self.option_chain_provider.get_option_contract_list(self.syms[name],self.time):
                day=s.id.date.date()
                if day<self.day_ or (day-self.day_).days>14:continue
                side=1 if s.id.option_right==OptionRight.CALL else -1
                pool[day][float(s.id.strike_price),side]=s
            groups={}
            for band,(lo,hi) in enumerate(H.BANDS):
                expiry=min((x for x in pool if lo<=(x-self.day_).days<=hi),default=None)
                if not expiry:continue
                ch=pool[expiry]
                strikes=sorted(k for k,j in ch if j==1 and (k,-1) in ch)
                more=0;cur=self.time
                while cur.date()<expiry:
                    cur+=timedelta(days=1)
                    if self.hours_.is_date_open(cur):more+=390
                groups[band]=(ch,strikes,more,(expiry-self.day_).days)
            self.ch_[name]=groups
        if not self.ch_[name]:return
        self.ref_=min(self.ch_[name])
        for band,(ch,strikes,more,dte) in self.ch_[name].items():
            if not strikes or band!=self.ref_:continue
            k=min(strikes,key=lambda k:(abs(k-self.bars_[name][m-2][0]),k))
            idx=strikes.index(k)
            K={};legs={}
            for key,j,r in [('c',idx,1),('p',idx,-1),('C',idx+1,1),('P',idx-1,-1),('I',idx-1,1),('J',idx+1,-1),('U',idx+2,1),('V',idx-2,-1)]:
                if name!='NVDA' and key not in ('c','p','C','P'):continue
                if j<0 or j>=len(strikes):continue
                strike=strikes[j];s=ch[strike,r]
                if s not in self.set_:
                    self.add_option_contract(s,Resolution.MINUTE,fill_forward=False)
                    self.set_.add(s)
                if float(self.securities[s].symbol_properties.contract_multiplier)!=100:continue
                K[key]=strike;legs[key]=s
            self.expiries_[band]=(dte,self.close_-m+more,K,legs,k,strikes)
            if band==self.ref_ and dte<=10:self.pre_[name]=(legs,K,k,self.close_-m+more)
    def far29_(self,name,m):
        self.far_data29_=None
        for band,(ch,strikes,more,dte) in sorted(self.ch_[name].items()):
            if band<=self.ref_ or not strikes:continue
            k=min(strikes,key=lambda k:(abs(k-self.bars_[name][m-2][0]),k))
            legs={'c':ch[k,1],'p':ch[k,-1]}
            for s in legs.values():
                if s not in self.set_:
                    self.add_option_contract(s,Resolution.MINUTE,fill_forward=False)
                    self.set_.add(s)
            if all(float(self.securities[s].symbol_properties.contract_multiplier)==100 for s in legs.values()):
                self.far_data29_=({'c':k,'p':k},legs,self.close_+more)
            return
    def extra_data29_(self,d,m):
        if not self.far_data29_ or 'NVDA' not in self.pre_:return
        K,legs,end=self.far_data29_
        q=self.quotes_(d,legs)
        hh=None;counts=[];stamps=[]
        for k in 'cpCP':
            sym=self.pre_['NVDA'][0].get(k)
            if sym is None:break
            try:
                v=self.securities[sym].cache.get_data[OpenInterest]()
                if v is None:
                    self.study23_.oi29['empty']+=1
                    break
                if not timedelta(0)<=self.time-v.end_time<=timedelta(days=5) or v.value<=0 or v.is_fill_forward:
                    self.study23_.oi29['invalid']+=1
                    break
                counts.append(float(v.value));stamps.append(v.end_time)
            except (AttributeError,TypeError,NameError) as err:
                self.study23_.oi29[type(err).__name__]+=1
                break
        if len(counts)==4 and len(set(stamps))==1:
            hh=sum((x/sum(counts))**2 for x in counts)
            self.study23_.oi29['valid']+=1
            self.study23_.oi29['days'+str((self.time-stamps[0]).days)]+=1
        self.study23_.extra29[m]=(K,q,end-m,hh)


    def quotes_(self,d,legs):
        q={}
        for k,s in legs.items():
            x=d.quote_bars.get(s)
            if x is None or x.is_fill_forward or x.end_time!=self.time or x.bid is None or x.ask is None:continue
            q[k]=(float(x.bid.close),float(x.ask.close),int(x.last_bid_size),int(x.last_ask_size))
        return q
    def origin_(self,d,m,now):
        self.picks_={}
        if m+60>=self.close_:return
        slot=L.SLOTS.index(m);b=self.bars_
        good={k:571 in a and all(t in a for t in range(m-30,m+1)) for k,a in b.items()}
        keys=('NVDA',)+L.CTX
        v=self.auditq_.setdefault(self.q_,[0]*6)
        v[0]+=1
        for j,k in enumerate(keys):v[j+1]+=int(good[k])
        v[-1]+=int(all(good[k] for k in keys))
        if not all(good[k] for k in L.CTX):return
        for j,s in enumerate(L.ASSETS):
            if not good[s]:continue
            x=L.transform(b,s,m,slot);price=b[s][m][0]
            ps=None;ex=(None,None,None)
            if j==0:
                legs,K,k,mins=self.pre_.get(s,({'s':self.syms[s]},{},None,61))
                q=self.quotes_(d,legs)
                if k is not None and min(self.expiries_[self.ref_][5],key=lambda a:(abs(a-price),a))!=k:
                    q={u:z for u,z in q.items() if u=='s'}
                ex,nf=V.extra(s,b,m,q,K,mins,self.news_[s],now,self.dates_)
                ix=W.iv_x(price,K,q,mins,x)
                logratio=W.delta(self.ivfit_,ix)
                self.snap_[m]=(ix,K,legs,mins,logratio)
                if self.fit_:
                    ps=V.predict(self.fit_,s,x,ex,slot)
                    v,h,mask=ps
                    origin=None
                    if k is not None and q:
                        dte=self.expiries_[self.ref_][0]
                        origin=(dte,mins,K,legs,q)
                    
                    self.picks_=self.ac_.decide(self.dt_,m,price,v,logratio,x[10],ex[0][0] if mask&1 else None,origin)
                    self.trial_.pre(self.picks_,b,K,q,mins,nf,self.close_)
                    if self.picks_:self.study23_.begin(self.trial_,self.dt_,m,origin,b,v,logratio)
                    self.months_[self.dt_//100][6:8]+=[1,ix is not None]
            self.pending_[s,m]=(j,x,ps,price,ex)
    def label_(self,d,m):
        t=m-60
        for s in L.ASSETS:
            r=self.pending_.pop((s,t),None)
            if not r:continue
            j,x,ps,price,ex=r
            b=self.bars_[s]
            if not all(a in b for a in range(t+1,m+1)):continue
            y=L.labels(price,[b[a][0] for a in range(t+1,m+1)])
            self.rows_.append((self.q_,j,L.SLOTS.index(t),self.dt_,x,y,ex))
            if j:continue
            ix,K,legs,mins,dl=self.snap_.pop(t)
            mm=self.months_[self.dt_//100] if ps is not None else None
            if ix is not None:
                v1=W.iv(b[m][0],K,self.quotes_(d,legs),mins-60)
                if v1 is not None:
                    l=np.log(v1/ix[0]);self.hist_.append((self.q_,(ix,l)))
                    if mm is not None:mm[8:]+=[1,abs(l),abs(l-dl),int((l>0)==(dl>0))]
            if ps is None:continue
            vec=[1,*L.metrics(L.decode(ps[0]),y)[:5]]
            mm[:6]+=vec

            self.hash_.update(flat([self.dt_,m,*vec]).encode())
    def on_data(self,d):
        now=(self.utc_time.replace(tzinfo=None)-datetime(2019,1,1)).total_seconds()
        for s,t in self.news_syms.items():
            if not d.contains_key(t):continue
            item=d[t]
            if item is None:
                self.audit_[self.time.year,s]['empty']+=1
                continue
            title=str(getattr(item,'title','') or getattr(item,'description','') or '').strip().lower()
            if title and not item.is_fill_forward and title not in self.titles_[s]:
                self.titles_[s].add(title)
                self.news_[s].append((now,int(any(v in title for v in ['earnings','revenue','results','guidance'])),int(any(v in title for v in ['chip','semiconductor','gpu','amd']))))
                self.audit_[self.time.year,s]['news']+=1
        if self.time.second or not len(d.bars):return
        m=self.time.hour*60+self.time.minute
        if m<571 or m>960:return
        if not any(d.bars.get(s) is not None for s in self.syms.values()):return
        day=self.time.date()
        if self.day_!=day:self.start_(day)
        if m in self.seen_:return
        self.seen_.add(m)
        for a in self.news_.values():
            while a and now-a[0][0]>604800:a.popleft()
        if m<=945:
            for k,s in self.syms.items():
                a=d.bars.get(s)
                if a is not None and not a.is_fill_forward and a.end_time==self.time and a.close>0 and a.open>0:
                    self.bars_[k][m]=(float(a.close),int(a.volume),float(a.open))
        clock=L.SLOTS
        if self.ac_.live:self.ac_.close(m,lambda legs:self.quotes_(d,legs),self.bars_['NVDA'])
        self.trial_.watch(m,lambda legs:self.quotes_(d,legs),self.bars_)
        if m+17 in clock:
            self.trial_.early={};self.pre_={}
            self.chain_('NVDA',m+2)
        if any(t-15<=m<t for t in clock):
            self.trial_.early[self.dt_,m]=self.quotes_(d,{u:u for u in self.set_})
        if m+2 in clock:
            self.pre_={};self.picks_={}
            self.peers19_={}
            if self.fit_:
                for aux in ('AMD','AVGO'):
                    self.chain_(aux,m+2)
                    if aux in self.pre_:
                        a=self.expiries_[self.ref_]
                        self.peers19_[aux]=(*self.pre_[aux],a[5],a[0])
            self.chain_('NVDA',m+2)
            self.far_data29_=None
            if 'NVDA' in self.pre_ and self.fit_:self.far29_('NVDA',m+2)
        if any(0<=m-t<=5 for t in clock):self.extra_data29_(d,m)
        if m in clock:
            if self.ac_.live or self.trial_.cur is not None or self.trial_.scan is not None:
                self.blocked16.append([self.dt_,m])
                self.picks_={}
            else:self.origin_(d,m,now)
        if self.study23_.window is not None:
            self.study23_.step(m,self.bars_,lambda legs:self.quotes_(d,legs))
        if m-1 in clock and self.picks_:
            self.ac_.enter(self.picks_,lambda legs:self.quotes_(d,legs),self.close_)
            self.trial_.begin(self.ac_.live)
        if m-60 in clock:self.label_(d,m)
        if not self.trial_.pending16 and self.set_ and m>=min(955,self.close_-1) and not self.ac_.live and self.trial_.cur is None and self.trial_.scan is None:
            for sym in self.set_:self.remove_security(sym)
            self.set_.clear()
    def on_end_of_algorithm(self):
        S.finish(self,self.study23_,[201604, 201605, 201606, 201607, 201608, 201609, 201610, 201611, 201612, 201701, 201702, 201703, 201704, 201705, 201706, 201707, 201708, 201709, 201710, 201711, 201712, 201801, 201802, 201803, 201804, 201805, 201806, 201807, 201808, 201809, 201810, 201811, 201812])
