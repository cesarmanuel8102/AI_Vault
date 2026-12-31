from AlgorithmImports import *
from QuantConnect.DataSource import TiingoNews
from datetime import datetime,timedelta
from collections import Counter, defaultdict, deque
import numpy as np,hashlib
import mf_signals_model as L
import mf_signals_econ as E
import mf_signals_v3 as V
import mf_signals_v5 as F
import mf_signals_v6 as W
def flat(a):
    return ','.join(str(int(x)) if x==int(x) else str(round(float(x),7)) for x in a)
class SpecialistSix(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020,1,1)
        self.set_end_date(2026,12,28)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.syms={s:self.add_equity(s,Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol for s in L.ALL+('TSM','AVGO')}
        self.news_syms={s:self.add_data(TiingoNews,self.syms[s],fill_forward=False).symbol for s in ('NVDA',)}
        self.news_=defaultdict(deque);self.titles_=defaultdict(set)
        self.day_=None;self.dates_=[];self.q_=None;self.rows_=[];self.fit_=None;self.records_=[]
        self.ac_=W.Book();self.returns_=[];self.sessions_=[];self.bars_={}
        self.months_=defaultdict(lambda:np.zeros(39));self.hist_=[];self.snap_={};self.ivfit_=None
        self.audit_=defaultdict(Counter)
        self.pending_={};self.hash_=hashlib.sha256()
        self.set_=set()
    def start_(self,day):
        if self.ac_.live:raise RuntimeError('Unresolved '+str(self.dt_)+str(list(self.ac_.live)))
        if self.day_ is not None:
            b=self.bars_['NVDA']
            self.returns_.append(np.log(b[self.close_][0]/b[571][2]) if 571 in b and self.close_ in b else np.nan)
        self.trend_=np.expm1(sum(self.returns_[-20:])) if len(self.returns_)>=20 else np.nan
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
            if day.year>=2022:
                
                self.fit_,stat=V.train(self.rows_,q)
                self.ivfit_,n=F.train(self.hist_,q)
                self.regime_=W.specialist(self.rows_,q);self.lg_=W.logistic(self.hist_,q)
                stat.extend([n,*[int(any(k in par[2] for par,mdl in self.regime_[1].values())) for k in range(5)]])
                assert stat[2]<self.dt_
                self.records_.append('F,'+flat(stat))

        if day.day<=4 and day.month in (1,4,7,10):self.set_runtime_statistic('dateNV',str(self.dt_))
    def chain_(self,name,m):
        if m+60>=self.close_ or m-2 not in self.bars_[name]:return
        if name not in self.ch_:
            pool=defaultdict(dict)
            for s in self.option_chain_provider.get_option_contract_list(self.syms[name],self.time):
                day=s.id.date.date()
                if day<self.day_ or (day-self.day_).days>10:continue
                side=1 if s.id.option_right==OptionRight.CALL else -1
                pool[day][float(s.id.strike_price),side]=s
            if not pool:return
            expiry=min(pool);ch=pool[expiry]
            strikes=sorted(k for k,j in ch if j==1 and (k,-1) in ch)
            more=0;cur=self.time
            while cur.date()<expiry:
                cur+=timedelta(days=1)
                if self.hours_.is_date_open(cur):more+=390
            self.ch_[name]=(ch,strikes,more)
        ch,strikes,more=self.ch_[name]
        if not strikes:return
        k=min(strikes,key=lambda k:(abs(k-self.bars_[name][m-2][0]),k))
        idx=strikes.index(k)
        K={};legs={}
        for key,j,r in [('c',idx,1),('p',idx,-1),('C',idx+1,1),('P',idx-1,-1),('I',idx-1,1),('J',idx+1,-1)]:
            if j<0 or j>=len(strikes):continue
            strike=strikes[j];s=ch[strike,r]
            if s not in self.set_:
                self.add_option_contract(s,Resolution.MINUTE,fill_forward=False)
                self.set_.add(s)
            if float(self.securities[s].symbol_properties.contract_multiplier)!=100:continue
            K[key]=strike;legs[key]=s
        legs["s"]=self.syms[name]
        self.pre_[name]=(legs,K,k,self.close_-m+more)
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
        if not all(good[k] for k in L.CTX):return
        for j,s in enumerate(L.ASSETS):
            if not good[s]:continue
            x=L.transform(b,s,m,slot);price=b[s][m][0]
            feature=None;ps=None;ex=(None,None,None)
            if j==0:
                legs,K,k,mins=self.pre_.get(s,({'s':self.syms[s]},{},None,61))
                q=self.quotes_(d,legs)
                if k is not None and min(self.ch_[s][1],key=lambda a:(abs(a-price),a))!=k:
                    q={u:z for u,z in q.items() if u=='s'}
                ex,nf=V.extra(s,b,m,q,K,mins,self.news_[s],now,self.dates_)
                ix=F.iv_x(price,K,q,mins,x)
                logratio=F.delta(self.ivfit_,ix)
                feature=W.raw(b,m,self.trend_,nf)
                probs=(None,None)
                if self.fit_:
                    probs=W.prob(self.lg_,ix,slot)
                    org=V.predict(self.fit_,s,x,ex,slot)
                    alt,h=W.special(self.regime_,self.fit_[0],org,x,ex,slot,feature)
                    ps=(org,alt)
                    self.picks_,audit=W.select(price,K,q,mins,ex,ps,logratio,probs[0])
                    self.orderdata_=(K,self.dt_,m,legs,probs[0])
                    mm=self.months_[self.dt_//100]
                    mm[6:8]+=[1,ix is not None];mm[28:33]+=h;mm[33:]+=audit
                self.snap_[m]=(ix,K,legs,mins,logratio,probs)
            self.pending_[s,m]=(j,x,ps,price,ex,feature)
    def label_(self,d,m):
        t=m-60
        for s in L.ASSETS:
            r=self.pending_.pop((s,t),None)
            if not r:continue
            j,x,ps,price,ex,feature=r
            b=self.bars_[s]
            if not all(a in b for a in range(t+1,m+1)):continue
            y=L.labels(price,[b[a][0] for a in range(t+1,m+1)])
            self.rows_.append((self.q_,j,L.SLOTS.index(t),self.dt_,x,y,ex,feature))
            if j:continue
            ix,K,legs,mins,dl,(p,r0)=self.snap_.pop(t)
            mm=self.months_[self.dt_//100] if ps is not None else None
            if ix is not None:
                v1=F.iv(b[m][0],K,self.quotes_(d,legs),mins-60)
                if v1 is not None:
                    l=np.log(v1/ix[0]);self.hist_.append((self.q_,(ix,l)))
                    if mm is not None and p is not None:
                        y1=int(l>0);u=int(dl>0);e=int(p>.5);h=int(r0>.5)
                        mm[8:23]+=[1,abs(l),abs(l-dl),int(u==y1),y1,u,u*y1,e,e*y1,h,h*y1,(p-y1)**2,(r0-y1)**2,p,r0]
            if ps is None:continue
            vec=[1,*L.metrics(L.decode(ps[0][0]),y)[:5]]
            mm[:6]+=vec
            mm[23:28]+=L.metrics(L.decode(ps[1][0]),y)[:5]
            self.ac_.score(self.dt_,t,ps,y)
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
        if m<=960:
            for k,s in self.syms.items():
                a=d.bars.get(s)
                if a is not None and not a.is_fill_forward and a.end_time==self.time and a.close>0 and a.open>0:
                    self.bars_[k][m]=(float(a.close),int(a.volume),float(a.open))
        clock=L.SLOTS
        for j,u in list(self.ac_.live.items()):
            if m>=u[4]+60:
                self.ac_.close(j,m,self.quotes_(d,u[5]),self.bars_['NVDA'].get(m,(None,))[0])
        if m+2 in clock:
            self.pre_={};self.picks_={}
            self.chain_('NVDA',m+2)
        if m in clock:self.origin_(d,m,now)
        if m-1 in clock and self.picks_:
            self.ac_.enter(self.picks_,self.quotes_(d,self.orderdata_[3]),*self.orderdata_)
        if m-60 in clock:self.label_(d,m)
        if self.set_ and m>=min(945,self.close_-1) and not self.ac_.live:
            for sym in self.set_:self.remove_security(sym)
            self.set_.clear()
    def on_end_of_algorithm(self):
        a=self.ac_;daily=a.stats()
        lines=self.records_[:]
        def diff(j,dt):
            lines.append('D,'+flat([j,*dt.max(0),*np.sort(dt,axis=0)[-3:].sum(0)]))
        for j in range(W.N):
            diff(j,daily[:,j]-daily[:,0]);diff(25+j,daily[:,j]-daily[:,16]);diff(50+j,daily[:,j]-daily[:,17]);diff(75+j,daily[:,j])
        diffs=[]
        for p,(i,j) in enumerate(W.pairs()):
            y=daily[:,j]-daily[:,i];diffs.append(y)
            diff(100+p,y)
            lines.append('S,'+flat([i,j,*a.switch(i,j)]))
        for k in range(4):diff(140+k,np.mean(diffs[8*k:8*k+8],axis=0))
        for x in a.cohort:lines.append('L,'+flat(x))
        for m,r in sorted(self.months_.items()):
            lines.append('M,'+flat([m,*r,*a.mae[m],*a.mo[m].flatten()]))
        for i,z in enumerate(a.r):
            lines.append('R,'+flat([i,*z,*a.by[i].flatten(),*a.selected[i]]))
            self.set_runtime_statistic('arm'+str(i),flat([z[4],z[5],z[15],z[6],z[14]]))
        self.set_runtime_statistic('minCash',str(float(a.low)))
        t=sum(self.months_.values())
        self.set_runtime_statistic('nObs',str(int(t[0])))
        raw='|'.join(lines)
        self.set_runtime_statistic('predMS','p'+str(int(self.hash_.hexdigest()[:13],16)))
        self.set_runtime_statistic('lenMS',str(len(raw)))
        self.set_runtime_statistic('digestMS','m'+str(int(hashlib.sha256(raw.encode()).hexdigest()[:13],16)))
        for j in range(0,len(raw),800):self.log('MSNV %04d '%(j//800)+raw[j:j+800])

