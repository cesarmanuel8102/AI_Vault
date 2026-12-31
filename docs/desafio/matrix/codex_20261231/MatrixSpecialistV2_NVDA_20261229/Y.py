from AlgorithmImports import *
from QuantConnect.DataSource import TiingoNews
from datetime import datetime,timedelta
from collections import Counter, defaultdict, deque
import numpy as np,hashlib
import mf_signals_model as L
import mf_signals_econ as E
def flat(a):
    return ','.join(str(int(x)) if x==int(x) else str(round(float(x),7)) for x in a)
class SpecialistTwo(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020,1,1)
        self.set_end_date(2026,12,28)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.syms={s:self.add_equity(s,Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol for s in L.ALL}
        self.stock_=self.syms['NVDA']
        self.ticker_=self.add_data(TiingoNews,self.stock_,fill_forward=False).symbol
        self.news_=deque();self.titles_=set()
        self.day_=None;self.dates_=[];self.q_=None;self.rows_=[];self.fit_=None;self.records_=[]
        self.legs_={};self.K_={};self.set_=set();self.picks_={}
        self.ac_=E.Accounts()
        self.months_=defaultdict(lambda:np.zeros(52))
        self.audit_=defaultdict(Counter)
        self.pending_={};self.hash_=hashlib.sha256()
    def start_(self,day):
        assert not self.ac_.opened
        self.day_=day;self.dt_=day.year*10000+day.month*100+day.day
        self.dates_.append(self.dt_)
        self.ct_=self.audit_[day.year]
        self.ct_['days']+=1
        self.seen_=set();self.bars_={s:{} for s in L.ALL}
        self.pending_.clear()
        self.ch_=None
        self.hours_=self.securities[self.stock_].exchange.hours
        close=self.hours_.get_next_market_close(self.time,False)
        self.close_=close.hour*60+close.minute
        q=day.year*4+(day.month-1)//3
        if q!=self.q_:
            self.q_=q
            self.rows_=[r for r in self.rows_ if r[0]>=q-8]
            if day.year>=2022:
                self.fit_=E.train(self.rows_,q)
                assert self.fit_[2][3]<self.dt_
                self.records_.append('F,'+flat([q,self.dt_,*self.fit_[2]]))
    def chain_(self,m):
        self.picks_={}
        if self.ac_.opened:return
        self.legs_={};self.K_={};self.mins_=60
        if m+60>self.close_ or m-2 not in self.bars_['NVDA']:return
        if self.ch_ is None:
            pool=defaultdict(dict)
            for s in self.option_chain_provider.get_option_contract_list(self.stock_,self.time):
                day=s.id.date.date()
                if day<self.day_ or (day-self.day_).days>10:continue
                side=1 if s.id.option_right==OptionRight.CALL else -1
                pool[day][float(s.id.strike_price),side]=s
            if not pool:return
            expiry=min(pool)
            self.ch_=pool[expiry]
            self.strikes_=sorted(k for k,j in self.ch_ if j==1 and (k,-1) in self.ch_)
            self.more_=0;cur=self.time
            while cur.date()<expiry:
                cur+=timedelta(days=1)
                if self.hours_.is_date_open(cur):self.more_+=390
        if not self.strikes_:return
        self.mins_=self.close_-m+self.more_
        self.k_=min(self.strikes_,key=lambda k:(abs(k-self.bars_['NVDA'][m-2][0]),k))
        idx=self.strikes_.index(self.k_)
        for key,j,r in [('c',idx,1),('p',idx,-1),('C',idx+1,1),('P',idx-1,-1)]:
            if j<0 or j>=len(self.strikes_):continue
            strike=self.strikes_[j];s=self.ch_[strike,r]
            if s not in self.set_:
                sec=self.add_option_contract(s,Resolution.MINUTE,fill_forward=False)
                self.set_.add(s)
            if float(self.securities[s].symbol_properties.contract_multiplier)!=100:continue
            self.K_[key]=strike;self.legs_[key]=s
    def quotes_(self,d):
        quotes={}
        for k,s in list(self.legs_.items())+[('s',self.stock_)]:
            x=d.quote_bars.get(s)
            if x is None or x.is_fill_forward or x.end_time!=self.time or x.bid is None or x.ask is None:continue
            quotes[k]=(float(x.bid.close),float(x.ask.close),int(x.last_bid_size),int(x.last_ask_size))
        return quotes
    def origin_(self,d,m,now):
        self.picks_={}
        if m+60>self.close_:return
        i=L.SLOTS.index(m)
        b=self.bars_
        good={k:571 in a and all(t in a for t in range(m-30,m+1)) for k,a in b.items()}
        if not all(good[k] for k in L.CTX):return
        for j,s in enumerate(L.ASSETS):
            if not good[s]:continue
            x=L.transform(b,s,m,i);price=b[s][m][0]
            ps=ex=None
            if j==0:
                self.ct_['orig']+=1
                q={} if self.ac_.opened else self.quotes_(d)
                if self.legs_ and min(self.strikes_,key=lambda k:(abs(k-price),k))!=self.k_:
                    self.ct_['atmchange']+=1
                    q={k:a for k,a in q.items() if k=='s'}
                if 'c' in q and 'p' in q:self.ct_['pair']+=1
                nf=E.news_features(self.news_,now,self.dates_,self.dt_)
                self.ct_['news24']+=int(nf[0]>0)
                self.ct_['filings']+=int(nf[-1])
                ex=E.extra(b,m,q,self.K_,self.mins_,nf)
                for f,block in enumerate(ex):
                    if block is not None:self.ct_['H'+str(f+1)]+=1
                if self.fit_:
                    ps,ks=E.predict(self.fit_,x,ex)
                    self.ct_['full']+=int(ks[7]==7)
                    self.picks_=E.choose(ps,ks,ex,self.K_,q,price,self.mins_,self.ac_.bal,self.ct_)
            self.pending_[s,i]=(j,x,ps,price,ex)
    def label_(self,m):
        i=L.SLOTS.index(m-60)
        for s in L.ASSETS:
            r=self.pending_.pop((s,i),None)
            if not r:continue
            j,x,ps,price,ex=r
            b=self.bars_[s]
            if not all(t in b for t in range(m-59,m+1)):continue
            y=L.labels(price,[b[t][0] for t in range(m-59,m+1)])
            self.rows_.append((self.q_,j,i,self.dt_,x,y,ex))
            if ps is None:continue
            vec=[1,y[0],y[2],y[4]]
            for p in ps:vec+=L.metrics(L.decode(p),y)[:6]
            assert np.isfinite(vec).all()
            self.months_[self.dt_//100]+=vec
            self.hash_.update(flat([self.dt_,m,*vec]).encode())
    def on_data(self,d):
        now=(self.utc_time.replace(tzinfo=None)-datetime(2019,1,1)).total_seconds()
        if d.contains_key(self.ticker_):
            item=d[self.ticker_]
            title=str(getattr(item,'title','') or item.description or '').strip().lower()
            if title and not item.is_fill_forward and title not in self.titles_:
                self.titles_.add(title)
                self.news_.append((now,int(any(v in title for v in ['earnings','revenue','results','guidance'])),int(any(v in title for v in ['chip','semiconductor','gpu','amd']))))
                self.audit_[self.time.year]['news']+=1
        if self.time.second or not len(d.bars):return
        m=self.time.hour*60+self.time.minute
        if m<571 or m>960:return
        if not any(d.bars.get(s) is not None for s in self.syms.values()):return
        day=self.time.date()
        if self.day_!=day:self.start_(day)
        if m in self.seen_:return
        self.seen_.add(m)
        while self.news_ and now-self.news_[0][0]>604800:self.news_.popleft()
        if m<=915:
            for k,s in self.syms.items():
                a=d.bars.get(s)
                if a is not None and not a.is_fill_forward and a.end_time==self.time and a.close>0 and a.open>0:
                    self.bars_[k][m]=(float(a.close),int(a.volume),float(a.open))
        if m+2 in L.SLOTS:self.chain_(m+2)
        if m in L.SLOTS:self.origin_(d,m,now)
        if m-1 in L.SLOTS and self.picks_:self.ac_.enter(self.picks_,self.quotes_(d),self.dt_,m-1)
        if m-60 in L.SLOTS:self.label_(m)
        if self.ac_.opened and any(m>=a[3]+60 for a in self.ac_.opened.values()):self.ac_.exit(self.quotes_(d),m)
        if self.set_ and m>=min(915,self.close_-1) and not self.ac_.opened:
            for sym in self.set_:self.remove_security(sym)
            self.set_.clear()
    def on_end_of_algorithm(self):
        assert not self.ac_.opened
        lines=self.records_[:]
        for yr,c in sorted(self.audit_.items()):
            lines.append('A,'+str(yr)+','+','.join(str(k)+'='+str(v) for k,v in sorted(c.items())))
        t=sum(self.months_.values());assert t[0]>0
        for m,r in sorted(self.months_.items()):
            eco=self.ac_.mo.get(m,np.zeros((16,3)))
            lines.append('M,'+flat([m,*r,*eco.flatten()]))
        for i,z in enumerate(self.ac_.r):
            lines.append('R,'+flat([i,*z]))
            assert abs(z[16]+10000-self.ac_.bal[i])<1e-5
            self.set_runtime_statistic('arm'+str(i),flat([sum(z[18:25]),z[16],z[2],z[17]]))
        self.set_runtime_statistic('nObs',str(int(t[0])))
        self.set_runtime_statistic('baseV1',flat(t[4:10]/np.array([t[0]]*5+[t[2]])))
        raw='|'.join(lines)
        self.set_runtime_statistic('predMS','p'+str(int(self.hash_.hexdigest()[:13],16)))
        self.set_runtime_statistic('lenMS',str(len(raw)))
        self.set_runtime_statistic('digestMS','m'+str(int(hashlib.sha256(raw.encode()).hexdigest()[:13],16)))
        for j in range(0,len(raw),800):self.log('MSNV %04d '%(j//800)+raw[j:j+800])

