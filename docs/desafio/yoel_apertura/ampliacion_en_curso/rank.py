from AlgorithmImports import *
from datetime import datetime,timedelta
from collections import defaultdict,deque
from statistics import median
import json

class AperturaNativa(QCAlgorithm):
    def initialize(self):
        self.month=self.get_parameter("month") or "202001"
        y,m=int(self.month[:4]),int(self.month[4:])
        first=datetime(y,m,1)
        last=(first.replace(day=28)+timedelta(days=4)).replace(day=1)-timedelta(days=1)
        start=first-timedelta(days=24)
        last=min(last,datetime(2026,12,18))
        self.set_start_date(start.year,start.month,start.day);self.set_end_date(last.year,last.month,last.day)
        self.set_time_zone("America/New_York");self.set_cash(100000)
        self.spy=self.add_equity("SPY",Resolution.MINUTE,extended_market_hours=True,fill_forward=False).symbol
        self.six=set("SPY QQQ DIA GLD USO IWM".split())
        self.funds=set(json.loads(self.object_store.read("41381690/research-etfs-"+self.month+".json")))|self.six
        cap=json.loads(self.object_store.read("41381690/cap-deltas.json"))
        active={};self.byday={};caps={}
        for day,(adds,drops) in sorted(cap['changes'].items()):
            for i,n in drops:active.pop(i,None)
            for i,n in adds:active[i]=n
            if day.startswith(self.month):self.byday[day]=set(active.values());caps.update(active)
        self.names=self.funds|set().union(*self.byday.values())
        self.hist=defaultdict(lambda:deque(maxlen=10));self.prev_end=None
        self.picks={};self.comparable=0;self.matches=0;self.cover=[0,0]
        self.identities={};self.recent_days=deque(maxlen=10);self.mismatches=[]
        self.reference=json.loads(self.object_store.read("41381396/yoel-frozen-0925.json"))
        self.symbols={};self.resets={}
        self.universe_settings.resolution=Resolution.DAILY
        self.add_universe(self.register)
        self.schedule.on(self.date_rules.every_day(self.spy),self.time_rules.at(9,25),self.rank)

    def register(self,fund):
        found={}
        for row in fund:
            symbol=row.symbol;n=symbol.value
            if n in self.names:
                if n in self.identities and self.identities[n]!=symbol:
                    self.hist[n].clear()
                self.identities[n]=symbol
                found[n]=symbol
        found["SPY"]=self.spy
        self.symbols=found
        return []

    def query(self,names,start,end):
        names=sorted(names)
        out={}
        for offset in range(0,len(names),80):
            symbols=[self.symbols[n] for n in names[offset:offset+80]]
            hist=self.history[TradeBar](symbols,start,end,Resolution.MINUTE,fill_forward=False,extended_market_hours=True,data_normalization_mode=DataNormalizationMode.RAW)
            for group in hist:
                for b in group.values():
                    if b.is_fill_forward or b.volume<=0 or b.close<=0 or not start<b.end_time<=end:continue
                    n=b.symbol.value
                    acc=out.setdefault(n,[0,0,0,0.])
                    acc[0]+=b.volume;acc[1]+=1;acc[2]=b.end_time.hour*60+b.end_time.minute;acc[3]=float(b.close)
        return out

    def rank(self):
        now=self.time;day=now.strftime("%Y%m%d")
        old_end=self.prev_end
        self.prev_end=self.securities[self.spy].exchange.hours.get_next_market_close(now,False)
        known=self.symbols.keys() & self.names
        h=self.query(known,now.replace(hour=8,minute=30),now)
        valid={n for n,b in h.items() if b[1]>=5 and b[2]>=561}
        eligible={n for n in valid if len([x for x in self.hist[n] if x is not None])>=8}
        if day in self.byday and old_end:
            prev=self.query((eligible|{'SPY'}) & known,old_end-timedelta(minutes=1),old_end)
            gaps={n:h[n][3]/prev[n][3]-1 for n in valid & prev.keys()}
            scored=[]
            if "SPY" in gaps:
                for n in sorted(eligible & gaps.keys()):
                    gap=gaps[n]
                    if gap==0:continue
                    rv=float(h[n][0])/median(float(v) for v in self.hist[n] if v is not None)
                    score=abs(gap)*min(rv,3)*(.75 if gap*gaps["SPY"]<0 else 1)
                    scored.append((-score,n))
            scored.sort();picks=[]
            clean={}
            for family in (self.byday[day],self.funds,self.six,self.byday[day]|self.funds):
                scores=[n for _,n in scored if n in family]
                winner=None
                for n in scores:
                    if n not in clean:
                        split_dates=[p.end_time.date() for p in self.history[Split](self.symbols[n],now-timedelta(days=24),now)
                            if p.type==SplitType.SPLIT_OCCURRED and p.end_time<=now]
                        clean[n]=not split_dates or (max(split_dates)<now.date() and
                            sum(x is not None and d>=max(split_dates) for x,d in zip(self.hist[n],self.recent_days))>=8)
                    if clean[n]:winner=n;break
                picks.append([winner,str(self.symbols[winner].id)] if winner else ["",""])
            self.picks[day]=picks
            self.cover[0]+=len(known & self.byday[day]);self.cover[1]+=len(known & self.funds)
            self.comparable+=1;self.matches+=int(picks[2][0]==self.reference[day])
            if picks[2][0]!=self.reference[day]:self.mismatches.append(day)
        self.recent_days.append(now.date())
        for n in self.names:self.hist[n].append(float(h[n][0]) if n in valid else None)
    def on_end_of_algorithm(self):
        assert set(self.picks)==set(self.byday)
        self.set_runtime_statistic("Mismatch dates",",".join(self.mismatches) or "none")
        encoded=json.dumps(self.picks,separators=(',',':'))
        key=str(self.project_id)+"/native-"+self.month+".json"
        assert self.object_store.save(key,encoded) and self.object_store.read(key)==encoded
        for k,v in dict(Days=self.comparable,ControlMatches=self.matches,FundsListed=len(self.funds),CapDaily=sum(map(len,self.byday.values()))/self.comparable,FundsDaily=self.cover[1]/self.comparable).items():self.set_runtime_statistic(k,str(v))

