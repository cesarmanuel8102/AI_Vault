from AlgorithmImports import *
from datetime import datetime,timedelta
from collections import defaultdict,deque
from statistics import median
import json

class AperturaNativa(QCAlgorithm):
    def initialize(self):
        self.start_key=self.get_parameter("first")
        self.end_key=self.get_parameter("last")
        self.family=self.get_parameter("family")
        first=datetime.strptime(self.start_key,"%Y%m%d")
        last=datetime.strptime(self.end_key,"%Y%m%d")
        start=first-timedelta(days=24)
        self.set_start_date(start.year,start.month,start.day);self.set_end_date(last.year,last.month,last.day)
        self.set_time_zone("America/New_York");self.set_cash(100000)
        self.spy=self.add_equity("SPY",Resolution.MINUTE,extended_market_hours=True,fill_forward=False).symbol
        self.six=set("SPY QQQ DIA GLD USO IWM".split())
        months=[f"{y}{m:02d}" for y in range(2020,2027) for m in range(1,13) if self.start_key[:6]<=f"{y}{m:02d}"<=self.end_key[:6]]
        self.monthly={}
        if self.family=="etf":
            delta=json.loads(self.object_store.read(self.get_parameter("roster")))
            assert set(delta)==set(months)
            active=set()
            for month,(adds,drops) in sorted(delta.items()):
                active.difference_update(drops);active.update(adds)
                self.monthly[month]=active|self.six
        cap=json.loads(self.object_store.read("41381690/cap-deltas.json"))
        sid={i:s for s,i in cap["sids"].items()}
        active={};self.byday={}
        for day,(adds,drops) in sorted(cap["changes"].items()):
            for i,n in drops:active.pop(i,None)
            for i,n in adds:active[i]=n
            if self.start_key<=day<=self.end_key:
                self.byday[day]={n:sid[i] for i,n in active.items()} if self.family=="cap" else self.monthly[day[:6]]
        self.names=self.six|set().union(*(set(v) for v in self.byday.values()))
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
            family_members=self.byday[day]
            if self.family=="cap":
                family_members={n for n,i in family_members.items() if n in self.symbols and str(self.symbols[n].id)==i}
            for family in (family_members,self.six):
                scores=[n for _,n in scored if n in family]
                winner=None
                for n in scores:
                    if n not in clean:
                        split_dates=[p.end_time.date() for p in self.history[Split](self.symbols[n],now-timedelta(days=24),now)
                            if p.type==SplitType.SPLIT_OCCURRED and p.end_time<=now]
                        clean[n]=not split_dates or (max(split_dates)<now.date() and
                            sum(x is not None and d>=max(split_dates) for x,d in zip(self.hist[n],self.recent_days))>=8)
                    if clean[n]:winner=n;break
                picks.append([winner,str(self.symbols[winner].id),-next(sc for sc,sym in scored if sym==winner)] if winner else ["","",0])
            self.picks[day]=picks
            self.cover[0]+=len(known & set(family_members));self.cover[1]+=sum(n in family_members for _,n in scored)
            self.comparable+=1;self.matches+=int(picks[1][0]==self.reference[day])
            if picks[1][0]!=self.reference[day]:self.mismatches.append(day)
        self.recent_days.append(now.date())
        for n in self.names:self.hist[n].append(float(h[n][0]) if n in valid else None)
    def on_end_of_algorithm(self):
        assert set(self.picks)==set(self.byday)
        self.set_runtime_statistic("Mismatch dates",",".join(self.mismatches) or "none")
        encoded=json.dumps(self.picks,separators=(',',':'))
        key=self.get_parameter("storage_project")+"/"+self.family+"-"+self.start_key+"-"+self.end_key+".json"
        assert self.object_store.save(key,encoded) and self.object_store.read(key)==encoded
        for k,v in dict(Days=self.comparable,ControlMatches=self.matches,NominalDaily=sum(map(len,self.byday.values()))/self.comparable,LocatedDaily=self.cover[0]/self.comparable,ScoredDaily=self.cover[1]/self.comparable).items():self.set_runtime_statistic(k,str(v))

