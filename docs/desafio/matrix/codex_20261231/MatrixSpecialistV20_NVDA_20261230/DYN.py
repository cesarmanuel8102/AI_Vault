from AlgorithmImports import *
from datetime import datetime,timedelta
import json
import mf_signals_score as score
import mf_signals_exit as X
TAPE=[[20220114, 615, 2, 0, [270]], [20220225, 615, 2, 0, [237.5]], [20220420, 615, 2, 2, [217.5]], [20220427, 615, 1, 2, [185]], [20220429, 615, 4, 0, [200, 195]], [20220504, 855, 1, 2, [192.5]], [20220511, 615, 1, 2, [172.5]], [20220519, 615, 1, 1, [172.5]], [20220527, 615, 2, 0, [185]], [20220601, 615, 1, 2, [187.5]], [20220602, 615, 1, 1, [190]], [20220603, 615, 4, 0, [192.5, 187.5]], [20220706, 615, 1, 2, [149]], [20220812, 615, 2, 0, [185]], [20220826, 615, 1, 0, [177.5]], [20220902, 615, 4, 0, [140, 138]], [20220916, 615, 1, 0, [129]], [20221014, 615, 1, 0, [114]], [20221021, 615, 4, 0, [124, 122]], [20221104, 615, 2, 0, [141]], [20221118, 615, 2, 0, [155]], [20221201, 615, 1, 1, [167.5]], [20221214, 855, 1, 2, [177.5]], [20221216, 615, 4, 0, [170, 165]], [20221223, 615, 4, 0, [152.5, 149]], [20230106, 615, 1, 0, [143]], [20230120, 615, 2, 0, [170]], [20230126, 615, 1, 1, [195]], [20230127, 615, 2, 0, [200]], [20230203, 615, 1, 0, [215]], [20230210, 615, 1, 0, [217.5]], [20230223, 615, 2, 1, [237.5]], [20230414, 615, 1, 0, [267.5]], [20230519, 615, 2, 0, [310]], [20230601, 615, 1, 1, [390]], [20230629, 615, 4, 1, [415, 405]], [20230804, 615, 4, 0, [450, 445]], [20230810, 615, 2, 1, [432.5]], [20230824, 615, 2, 1, [490]], [20230901, 615, 4, 0, [492.5, 487.5]], [20230906, 615, 2, 2, [470]], [20230908, 615, 4, 0, [462.5, 457.5]], [20230915, 615, 4, 0, [450, 445]], [20230929, 615, 4, 0, [442.5, 437.5]], [20231026, 615, 4, 1, [412.5, 405]], [20231208, 615, 4, 0, [477.5, 472.5]], [20231208, 735, 1, 0, [472.5]], [20231213, 615, 2, 2, [485]], [20231229, 615, 2, 0, [497.5]], [20240105, 615, 4, 0, [490, 485]], [20240112, 615, 4, 0, [550, 545]], [20240223, 615, 4, 0, [810, 800]], [20240328, 615, 4, 0, [905, 900]], [20240419, 855, 2, 0, [790]], [20241025, 615, 4, 0, [144, 142]], [20241108, 615, 4, 0, [148, 146]], [20241227, 615, 4, 0, [136, 134]], [20250110, 615, 4, 0, [136, 134]], [20250207, 615, 2, 0, [128]], [20250227, 615, 1, 1, [128]], [20250820, 615, 4, 2, [172.5, 167.5]], [20250822, 615, 1, 0, [177.5]], [20251010, 735, 2, 0, [190]], [20251017, 615, 1, 0, [182.5]], [20251114, 615, 2, 0, [185]], [20260109, 615, 2, 0, [185]], [20260209, 615, 4, 0, [195, 190]], [20260213, 615, 1, 0, [182.5]], [20260220, 615, 1, 0, [187.5]], [20260223, 615, 2, 0, [192.5]], [20260402, 615, 1, 0, [175]], [20260410, 615, 2, 0, [187.5]], [20260527, 615, 2, 0, [210]], [20260609, 735, 2, 1, [202.5]], [20260626, 615, 4, 0, [197.5, 192.5]], [20260630, 615, 2, 1, [197.5]], [20260702, 615, 2, 0, [200]], [20260710, 615, 4, 0, [210, 205]], [20260717, 615, 1, 0, [205]], [20260722, 615, 4, 0, [210, 205]], [20260724, 615, 2, 0, [207.5]], [20260731, 615, 2, 0, [195]], [20260803, 615, 1, 0, [205]], [20260819, 735, 2, 0, [220]], [20260824, 615, 2, 0, [210]], [20260925, 615, 1, 0, [225]], [20260930, 615, 2, 0, [230]], [20261007, 615, 2, 0, [237.5]], [20261012, 615, 4, 0, [227.5, 222.5]], [20261012, 855, 2, 0, [227.5]], [20261021, 615, 4, 0, [220, 215]], [20261106, 615, 2, 0, [192.5]], [20261116, 615, 1, 0, [160]], [20261221, 615, 2, 0, [143]]]
class NvdaStateStudy(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2022,1,1)
        self.set_end_date(2026,12,28)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.nv_=self.add_equity('NVDA',Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol
        self.calendar_={(d,m):(int(side),int(dte),k) for d,m,side,dte,k in TAPE}
        self.livepath_=None;self.done_=[];self.active_=set();self.current_=None
        self.study_={};self.delayed_=0;self.months20_=[202201, 202202, 202203, 202204, 202205, 202206, 202207, 202208, 202209, 202210, 202211, 202212, 202301, 202302, 202303, 202304, 202305, 202306, 202307, 202308, 202309, 202310, 202311, 202312, 202401, 202402, 202403, 202404, 202405, 202406, 202407, 202408, 202409, 202410, 202411, 202412, 202501, 202502, 202503, 202504, 202505, 202506, 202507, 202508, 202509, 202510, 202511, 202512, 202601, 202602, 202603, 202604, 202605, 202606, 202607, 202608, 202609, 202610, 202611, 202612]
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

