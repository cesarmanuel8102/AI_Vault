from AlgorithmImports import *
from collections import defaultdict, deque
from statistics import median
from math import floor
import json

class OpeningExpansion(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2025,1,1)
        self.set_end_date(2026,10,25)
        self.set_cash(100000)
        self.set_time_zone("America/New_York")
        self.add_equity("SPY",Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW)
        self.set_benchmark("SPY")
        self.etfs=set("SPY QQQ IWM DIA USO GLD".split())
        data=json.loads(self.object_store.read("41352874/rankings-v2.json"))
        self.members={day:set(row[0]) for month in data.values() for day,row in month.items()}
        assert len(self.members)==454 and all(len(x)==50 for x in self.members.values())
        self.syms={}
        self.names=self.etfs.union(*self.members.values())
        self.ranges=defaultdict(lambda:deque(maxlen=20))
        self.volumes=defaultdict(lambda:deque(maxlen=20))
        for name in sorted(self.names):
            sec=self.add_equity(name,Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW,fill_forward=False)
            self.syms[name]=sec.symbol
            hour=TradeBarConsolidator(timedelta(hours=1), start_time=timedelta(hours=9,minutes=30))
            hour.data_consolidated += lambda sender,bar,n=name:self.read_hour(n,bar)
            self.subscription_manager.add_consolidator(sec.symbol,hour)
        self.obs=[]
        self.watch={}
        self.agg=defaultdict(lambda:[0.0]*12)
        self.n=0
        self.set_warm_up(timedelta(days=55))

    def read_hour(self,n,b):
        if b.time.hour!=9 or b.time.minute!=30 or b.end_time.date()!=b.time.date():return
        o=float(b.open);v=float(b.volume)
        if o<=0 or v<=0:return
        ran=float(b.high-b.low)/o
        rr=self.ranges[n];vv=self.volumes[n]
        date=b.time.strftime('%Y%m%d')
        if not self.is_warming_up and len(rr)==20 and date in self.members and (n in self.members[date] or n in self.etfs) and median(rr)>0 and median(vv)>0:
            hot=ran>=1.5*median(rr) and v>=1.5*median(vv)
            direct=1 if b.close>b.open else -1 if b.close<b.open else 0
            if direct and self.time==b.end_time:
                self.watch[n]=dict(group=('ETF' if n in self.etfs else 'ACC'),hot=hot,side=direct,date=date,scale=median(rr),event=None,maxabs=0,bars=0)
        rr.append(ran);vv.append(v)

    @staticmethod
    def quote(data,symbol,now):
        q=data.quote_bars.get(symbol)
        if q is None or q.is_fill_forward or q.end_time!=now or q.bid is None or q.ask is None:return None
        bid,ask=float(q.bid.close),float(q.ask.close)
        if not 0<bid<=ask or min(q.last_bid_size,q.last_ask_size)<=0:return None
        return bid,ask,min(int(q.last_bid_size),int(q.last_ask_size))

    def on_data(self,data):
        for sp in data.splits.values():
            if sp.type==SplitType.SPLIT_OCCURRED:
                self.ranges[sp.symbol.value].clear();self.volumes[sp.symbol.value].clear()
        if self.is_warming_up:return
        h,m=self.time.hour,self.time.minute
        if not (h==10 and m>=31 or h==11 and m<=1):return
        for n,trial in list(self.watch.items()):
            if trial['date']!=self.time.strftime('%Y%m%d'):del self.watch[n];continue
            sym=self.syms[n];bar=data.bars.get(sym);side=trial['side']
            if h==10 and m==31:
                key=(trial['date'],trial['group'],int(trial['hot']))
                self.agg[key][0]+=1
                if bar is None or bar.is_fill_forward or bar.end_time!=self.time:continue
                trial['start']=float(bar.close)
                trial['q']=self.quote(data,sym,self.time)
            elif 'start' in trial and bar is not None and not bar.is_fill_forward and bar.end_time==self.time:
                start=trial['start'];up=float(bar.high)/start-1;down=1-float(bar.low)/start
                threshold=.5*trial['scale']
                trial['bars']+=1;trial['maxabs']=max(trial['maxabs'],up,down)
                favor=(up if side>0 else down)>=threshold;adverse=(down if side>0 else up)>=threshold
                if trial['event'] is None and (favor or adverse):
                    trial['event']='A' if favor and adverse else 'F' if favor else 'D'
                if h==11 and m==1 and trial['bars']==30:
                    key=(trial['date'],trial['group'],int(trial['hot']));a=self.agg[key];a[1]+=1
                    a[2]+=trial['maxabs']>=threshold;a[3]+=trial['event']=='F';a[4]+=trial['event']=='D';a[5]+=trial['event']=='A'
                    a[6]+=side*(float(bar.close)/start-1)*10000
                    a[7]+=trial['maxabs']*10000
                    q=trial['q'];exitq=self.quote(data,sym,self.time)
                    pnl=None
                    if q and exitq:
                        entry=q[1] if side>0 else q[0];exitpx=exitq[0] if side>0 else exitq[1]
                        qty=min(floor(10000/entry),q[2])
                        if qty>0 and exitq[2]>=qty:
                            fees=2*max(1,.005*qty);pnl=qty*side*(exitpx-entry)-fees
                            a[8]+=1;a[9]+=pnl;a[10]+=int(pnl>0);a[11]+=entry*qty
                    self.obs.append([trial['date'],n,trial['group'],trial['hot'],side,trial['maxabs']>=threshold,trial['event'],round(side*(float(bar.close)/start-1)*10000,4),None if pnl is None else round(pnl,4)])
            if h==11 and m==1:del self.watch[n]

        if h==11 and m==1:
            rows=self.obs[-len(self.names):]
            payload=json.dumps([x for x in rows if x[0]==self.time.strftime('%Y%m%d')],separators=(',',':'))
            self.log('DAY|'+payload)

    def on_end_of_algorithm(self):
        self.object_store.save(str(self.project_id)+'/result.json',json.dumps({'symbols':self.obs,'daily':[[*k,*v] for k,v in sorted(self.agg.items())]},separators=(',',':')))
        for key,row in sorted(self.agg.items()):
            if row[0]:
                self.n+=int(row[0])
                self.log('SCAN|'+json.dumps([*key,*[round(v,5) for v in row]],separators=(',',':')))
        self.set_runtime_statistic('Evaluated',str(self.n))
        self.set_runtime_statistic('Rows',str(len(self.agg)))




