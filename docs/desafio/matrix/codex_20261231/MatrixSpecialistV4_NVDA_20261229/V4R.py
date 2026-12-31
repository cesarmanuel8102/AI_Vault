from AlgorithmImports import *
from QuantConnect.DataSource import TiingoNews
from datetime import datetime,timedelta
from collections import Counter, defaultdict, deque
import numpy as np,hashlib
import mf_signals_model as L
import mf_signals_econ as E
import mf_signals_v3 as V
import mf_signals_v4 as W
def flat(a):
    return ','.join(str(int(x)) if x==int(x) else str(round(float(x),7)) for x in a)
class SpecialistFour(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020,1,1)
        self.set_end_date(2026,12,28)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.syms={s:self.add_equity(s,Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol for s in L.ALL+('TSM','AVGO')}
        self.news_syms={s:self.add_data(TiingoNews,self.syms[s],fill_forward=False).symbol for s in ('NVDA',)}
        self.news_=defaultdict(deque);self.titles_=defaultdict(set)
        self.day_=None;self.dates_=[];self.q_=None;self.rows_=[];self.fit_=None;self.records_=[]
        self.ac_=W.Book()
        self.months_=defaultdict(lambda:np.zeros((3,15)))
        self.audit_=defaultdict(Counter)
        self.pending_={};self.hash_=hashlib.sha256()
        self.set_=set()
    def start_(self,day):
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
            if day.year>=2022:
                
                self.fit_,stat=W.fit(self.rows_,q)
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
        for key,j,r in [('c',idx,1),('p',idx,-1),('C',idx+1,1),('P',idx-1,-1)]:
            if j<0 or j>=len(strikes):continue
            strike=strikes[j];s=ch[strike,r]
            if s not in self.set_:
                self.add_option_contract(s,Resolution.MINUTE,fill_forward=False)
                self.set_.add(s)
            if float(self.securities[s].symbol_properties.contract_multiplier)!=100:continue
            K[key]=strike;legs[key]=s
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
        fixed=m in L.SLOTS
        slot=W.nearest(m);b=self.bars_
        good={k:571 in a and all(t in a for t in range(m-30,m+1)) for k,a in b.items()}
        if not all(good[k] for k in L.CTX):return
        for j,s in enumerate(L.ASSETS if fixed else ('NVDA',)):
            if not good[s]:continue
            x=L.transform(b,s,m,slot);price=b[s][m][0]
            ps=feat=None;ex=(None,None,None);tr=False
            if j==0:
                ct=self.audit_[self.day_.year,s];ct['orig']+=1
                tr=W.fire(b[s],m);ct['breakout']+=int(tr)
                legs,K,k,mins=self.pre_.get(s,({},{},None,60))
                q=self.quotes_(d,legs)
                if legs and min(self.ch_[s][1],key=lambda a:(abs(a-price),a))!=k:
                    ct['atmchange']+=1;q={}
                if 'c' in q and 'p' in q:ct['pair']+=1
                ex,nf=V.extra(s,b,m,q,K,mins,self.news_[s],now,self.dates_)
                feat=W.inputs(b,m,self.news_[s],now,nf)
                ct['news24']+=int(nf[0]>0);ct['filings']+=int(nf[-1])
                ct['sector']+=int(feat is not None)
                ct['atm']+=int(ex[0] is not None)
                if self.fit_:
                    ps=W.forecast(self.fit_,x,ex,slot,feat)
                    ct['usedB']+=int(ps[2])
                    if fixed:ct['usedFixed']+=int(ps[2])
                    above=ps[0][0][152]>ps[0][1][152]
                    offers=[V.offer(p,price,ex,K,q,mins) for p in ps[:2]]
                    for h in range(20):
                        i=W.allow(h,fixed,tr,offers[W.change(h)],above)
                        if i and self.ac_.signal(h,i):self.picks_[h]=(i,legs)
            self.pending_[s,m]=(j,x,ps,price,ex,feat,tr)
    def label_(self,m):
        t=m-60;fixed=t in L.SLOTS
        for s in (L.ASSETS if fixed else ('NVDA',)):
            r=self.pending_.pop((s,t),None)
            if not r:continue
            j,x,ps,price,ex,feat,tr=r
            b=self.bars_[s]
            if not all(a in b for a in range(t+1,m+1)):continue
            y=L.labels(price,[b[a][0] for a in range(t+1,m+1)])
            if fixed:self.rows_.append((self.q_,j,W.nearest(t),self.dt_,x,y,ex,feat))
            if ps is None:continue
            vec=W.metrics(ps[0],ps[1],y)
            assert np.isfinite(vec).all()
            mm=self.months_[self.dt_//100]
            if fixed:mm[0]+=vec
            mm[1]+=vec
            if tr:mm[2]+=vec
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
                self.news_[s].append((now,int(any(v in title for v in ['earnings','revenue','results','guidance'])),int(any(v in title for v in ['chip','semiconductor','gpu','amd'])),*[int(any(z in title for z in group)) for group in W.LEX]))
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
        clock=W.CLOCK if self.fit_ else L.SLOTS
        for j,u in list(self.ac_.live.items()):
            if m>=u.due or W.protect(j) or W.extend(j):
                self.ac_.close(j,m,self.quotes_(d,u.legs))
        if m+2 in clock:
            self.pre_={};self.picks_={}
            self.chain_('NVDA',m+2)
        if m in clock:self.origin_(d,m,now)
        if m-1 in clock:
            for j,(i,legs) in self.picks_.items():
                self.ac_.enter(j,i,self.quotes_(d,legs),self.dt_,m-1,legs,self.close_)
        if m-60 in clock:self.label_(m)
        if self.set_ and m>=min(945,self.close_-1) and not self.ac_.live:
            for sym in self.set_:self.remove_security(sym)
            self.set_.clear()
    def on_end_of_algorithm(self):
        a=self.ac_;daily=a.stats()
        lines=self.records_[:]
        def diff(j,dt):
            lines.append('D,'+flat([j,*dt.max(0),*np.sort(dt,axis=0)[-3:].sum(0)]))
        for j in range(20):
            diff(j,daily[:,j]-daily[:,0])
            diff(20+j,daily[:,j]-daily[:,16])
        for b in range(4):
            pairs=np.stack([daily[:,j+(1<<b)]-daily[:,j] for j in range(16) if not j&(1<<b)],1)
            diff(40+b,pairs.mean(1))
        diff(44,daily[:,4]-daily[:,17])
        for (y,s),c in sorted(self.audit_.items()):
            lines.append('A,'+str(y)+','+s+','+','.join(str(k)+'='+str(v) for k,v in sorted(c.items())))
        t=sum(self.months_.values())
        for m,r in sorted(self.months_.items()):
            lines.append('M,'+flat([m,*r.flatten(),*a.month[m].flatten()]))
        for i,z in enumerate(a.r):
            lines.append('R,'+flat([i,*z,*a.by[i].flatten(),*a.sel[i]]))
            self.set_runtime_statistic('arm'+str(i),flat([z[4],z[5],z[15],z[6],z[14]]))
        self.set_runtime_statistic('nObs',str(int(t[0,0])))
        raw='|'.join(lines)
        self.set_runtime_statistic('predMS','p'+str(int(self.hash_.hexdigest()[:13],16)))
        self.set_runtime_statistic('lenMS',str(len(raw)))
        self.set_runtime_statistic('digestMS','m'+str(int(hashlib.sha256(raw.encode()).hexdigest()[:13],16)))
        for j in range(0,len(raw),800):self.log('MSNV %04d '%(j//800)+raw[j:j+800])

