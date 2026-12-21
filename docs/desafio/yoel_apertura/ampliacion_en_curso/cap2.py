from AlgorithmImports import *
from datetime import timedelta
import json

class Capital(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2019,12,1)
        self.set_end_date(2026,12,18)
        self.spy=self.add_equity('SPY',Resolution.DAILY)
        self.universe_settings.resolution=Resolution.DAILY
        self.add_universe(self.select)
        self.days={};self.symbols={}
    def select(self,data):
        day=self.time
        while not self.spy.exchange.hours.is_date_open(day):day+=timedelta(days=1)
        if day.year<2020 or day.strftime('%Y%m%d')>'20261218':return []
        keep={}
        for f in data:
            if not f.has_fundamental_data or f.market_cap<10_000_000_000:continue
            if f.company_reference.country_id!='USA' or f.security_reference.security_type!='ST00000001':continue
            cid=f.company_reference.company_id
            if not cid: continue
            id=str(f.symbol.id);name=f.symbol.value
            item=(float(f.dollar_volume),name,id)
            if cid not in keep or item>keep[cid]:keep[cid]=item
        ids=[]
        for _,n,k in keep.values():
            if k not in self.symbols:self.symbols[k]=len(self.symbols)
            ids.append([self.symbols[k],n])
        if ids:self.days[day.strftime('%Y%m%d')]=ids
        return []
    def on_end_of_algorithm(self):
        assert len(self.days)>1700
        counts=[len(row) for row in self.days.values()]
        previous=set();changes={}
        for day, vals in sorted(self.days.items()):
            current=set((i,n) for i,n in vals)
            changes[day]=[sorted(current-previous),sorted(previous-current)]
            previous=current
        data=json.dumps(dict(changes=changes,sids=self.symbols),separators=(',',':'))
        for y in range(2020,2027):
            for month in range(1,13):
                prefix=f"{y}{month:02d}"
                part={d:v for d,v in changes.items() if d.startswith(prefix)}
                if part:self.set_runtime_statistic("M"+prefix,json.dumps(part,separators=(',',':')))
        self.set_runtime_statistic('Days',str(len(counts)));self.set_runtime_statistic('Min',str(min(counts)));self.set_runtime_statistic('Max',str(max(counts)))
        self.set_runtime_statistic('Distinct',str(len(self.symbols)))
