from AlgorithmImports import *
from datetime import datetime,timedelta
import json
import mf_signals_score as score
import mf_signals_exit as X
TAPE=[[20161004, 615, 2, 3, [69]], [20161006, 855, 1, 1, [67]], [20161014, 615, 1, 0, [66.5]], [20161111, 735, 1, 0, [85]], [20161202, 615, 1, 0, [86.5]], [20170210, 615, 1, 0, [114]], [20170303, 615, 1, 0, [97.5]], [20170316, 615, 1, 1, [103]], [20170317, 615, 2, 0, [104]], [20170428, 615, 2, 0, [105]], [20170517, 615, 2, 2, [133]], [20170803, 615, 4, 1, [167.5, 162.5]], [20170818, 615, 1, 0, [160]], [20170821, 615, 2, 4, [160]], [20171027, 735, 1, 0, [200]], [20171103, 615, 2, 0, [205]], [20180125, 615, 1, 1, [237.5]], [20180327, 855, 2, 2, [230]], [20180403, 615, 2, 3, [225]], [20180413, 615, 4, 0, [235, 230]], [20180418, 615, 2, 2, [235]], [20180427, 615, 4, 0, [230, 225]], [20180625, 735, 2, 4, [235]], [20180709, 615, 4, 4, [250, 245]], [20180727, 615, 2, 0, [255]], [20180727, 855, 2, 0, [252.5]], [20180803, 615, 1, 0, [252.5]], [20180914, 615, 4, 0, [280, 275]], [20180921, 855, 2, 0, [265]], [20181011, 615, 2, 1, [242.5]], [20181012, 855, 2, 0, [240]], [20181019, 615, 4, 0, [240, 235]], [20181219, 855, 2, 2, [140]]]
class NvdaStateStudy(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2016,4,1)
        self.set_end_date(2018,12,31)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.nv_=self.add_equity('NVDA',Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol
        self.calendar_={(d,m):(int(side),int(dte),k) for d,m,side,dte,k in TAPE}
        self.livepath_=None;self.done_=[];self.active_=set();self.current_=None
        self.study_={};self.delayed_=0;self.months20_=[201604, 201605, 201606, 201607, 201608, 201609, 201610, 201611, 201612, 201701, 201702, 201703, 201704, 201705, 201706, 201707, 201708, 201709, 201710, 201711, 201712, 201801, 201802, 201803, 201804, 201805, 201806, 201807, 201808, 201809, 201810, 201811, 201812]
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

