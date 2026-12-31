from AlgorithmImports import *
from datetime import datetime,timedelta
import json
import mf_signals_score as score
import mf_signals_exit as X
TAPE=[[20190124, 855, 1, 1, [157.5]], [20190912, 615, 1, 1, [187.5]], [20190924, 855, 1, 3, [172.5]], [20191003, 615, 2, 1, [172.5]], [20200219, 855, 2, 2, [310]], [20200221, 855, 2, 0, [290]], [20200527, 615, 1, 2, [332.5]], [20200821, 615, 1, 0, [495]], [20200821, 735, 1, 0, [505]], [20200903, 735, 1, 1, [530]], [20200918, 735, 2, 0, [490]], [20201113, 615, 2, 0, [535]], [20210104, 735, 1, 4, [525]], [20210122, 615, 1, 0, [550]], [20210423, 615, 1, 0, [605]], [20210507, 615, 1, 0, [595]], [20210528, 615, 1, 0, [640]], [20210618, 615, 4, 0, [770, 760]], [20210819, 615, 2, 1, [192.5]], [20210820, 615, 4, 0, [205, 202.5]], [20211216, 615, 1, 1, [295]]]
class NvdaStateStudy(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2019,1,1)
        self.set_end_date(2021,12,31)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.nv_=self.add_equity('NVDA',Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol
        self.calendar_={(d,m):(int(side),int(dte),k) for d,m,side,dte,k in TAPE}
        self.livepath_=None;self.done_=[];self.active_=set();self.current_=None
        self.study_={};self.delayed_=0;self.months20_=[201901, 201902, 201903, 201904, 201905, 201906, 201907, 201908, 201909, 201910, 201911, 201912, 202001, 202002, 202003, 202004, 202005, 202006, 202007, 202008, 202009, 202010, 202011, 202012, 202101, 202102, 202103, 202104, 202105, 202106, 202107, 202108, 202109, 202110, 202111, 202112]
    def on_data(self,d):
        if self.time.second or not len(d.bars):return
        day=self.time.date()
        dt=day.year*10000+day.month*100+day.day
        tm=self.time.hour*60+self.time.minute
        if self.current_!=dt:
            assert self.livepath_ is None
            self.current_=dt;self.seen20_=set()
            for s in self.active_:self.remove_security(s)
            self.active_=set()
        if tm in self.seen20_:return
        self.seen20_.add(tm)
        if (dt,tm+17) in self.calendar_:
            assert self.livepath_ is None
            side,dte,K=self.calendar_[dt,tm+17]
            expiry=day+timedelta(days=dte)
            chain={(round(float(s.id.strike_price),4),1 if s.id.option_right==OptionRight.CALL else 2):s for s in self.option_chain_provider.get_option_contract_list(self.nv_,self.time) if s.id.date.date()==expiry}
            legs=[chain[(k,side if side!=4 else i+1)] for i,k in enumerate(K)]
            for s in legs:
                if s not in self.active_:self.add_option_contract(s,Resolution.MINUTE,fill_forward=False)
                self.active_.add(s)
                assert float(self.securities[s].symbol_properties.contract_multiplier)==100
            cl=self.securities[self.nv_].exchange.hours.get_next_market_close(self.time,False)
            self.livepath_=[dt,tm+17,side,K,legs,cl.hour*60+cl.minute,{},[]]
        if not self.livepath_:return
        day0,t,side,K,legs,close,path,buys=self.livepath_
        j=tm-t
        if j<0:return
        last=min(90,close-t-1)
        assert dt==day0 and tm<close
        spot=d.bars.get(self.nv_)
        b=a=0.;valid=True;ok=True
        for s in legs:
            x=d.quote_bars.get(s)
            if x is None or x.is_fill_forward or x.end_time!=self.time or x.bid is None or x.ask is None or min(x.last_bid_size,x.last_ask_size)<1:
                valid=False;break
            u,v=float(x.bid.close),float(x.ask.close)
            if not 0<u<=v:valid=False;break
            b+=u;a+=v
            if v-u>(u+v)*.05+1e-8:ok=False
        if valid:
            val=None
            if spot is not None and not spot.is_fill_forward and spot.end_time==self.time and spot.close>0:
                val=round(X.orient(side,float(spot.close),K),5)
            path[j]=[val,round(b*100,2),round(a*100,2)]
            if j in (1,6) and ok and a*100+len(K)<=1000:buys.append(j)
        else:path[j]=None
        if j<last or (not valid and buys):return
        goals=X.targets(path,last)
        books={}
        for i,entry in enumerate((1,6)):
            if entry not in buys:continue
            books[i]=[X.trade(path,entry,goal,len(K)) for goal in goals]
            self.delayed_+=sum(a[0]>u for a,u in zip(books[i],goals))
        self.done_.append((dt,books))
        if 6 in buys:
            peak=max((path[u][1],-u) for u in range(17,last+1) if path.get(u))
            where=-peak[1]
            for z in (-5,0,5):
                u=where+z
                if u<15 or u>last or any(not path.get(v) or path[v][0] is None for v in (u,u-5,u-10)):continue
                r=self.study_.setdefault((side,z),[0]*5)
                r[0]+=1
                flags=X.detectors(path,u)
                for n in range(4):r[1+n]+=int(bool(flags&(1<<n)))
        self.livepath_=None
    def on_end_of_algorithm(self):
        assert len(self.done_)==len(TAPE) and self.livepath_ is None
        for row in score.aggregate(self.done_,self.months20_):
            metric=json.dumps(row,allow_nan=False)
            self.log('Performance '+metric)
            self.set_runtime_statistic('Profit '+str(row['entry'])+' '+str(row['mask']),str(row['net']))
        for (side,z),r in self.study_.items():
            self.log('SignalCounts '+json.dumps([side,z]+r))
        self.set_runtime_statistic('DelayedExits',str(self.delayed_))
        self.set_runtime_statistic('nObs',str(len(TAPE)))

