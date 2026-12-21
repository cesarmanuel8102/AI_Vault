from AlgorithmImports import *
from collections import deque
from datetime import timedelta,date
import json

class UnderlyingLiquidity(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2024,11,1)
        self.set_end_date(2026,10,25)
        self.spy=self.add_equity('SPY',Resolution.DAILY)
        self.universe_settings.resolution=Resolution.DAILY
        self.days={}
        self.history_days=deque(maxlen=20)
        self.last_date=None
        self.add_universe(self.rank)

    def rank(self, data):
        effective=self.time
        while not self.spy.exchange.hours.is_date_open(effective):
            effective+=timedelta(days=1)
        if effective.date()>date(2026,10,25):return []
        # Composite US market prior-session stock/ETF dollar turnover. No fundamentals gate (includes ETFs).
        rows={f.symbol.value:float(f.dollar_volume) for f in data if f.dollar_volume>0 and f.price>0}
        if not rows:return []
        if self.last_date==effective.date(): self.history_days.pop()
        self.history_days.append(rows)
        self.last_date=effective.date()
        if effective.year<2025:return []
        if len(self.history_days)!=20:raise ValueError('Incomplete liquidity lookback')
        common=set.intersection(*(set(day) for day in self.history_days))
        ranked=sorted(common,key=lambda s:(-sum(d[s] for d in self.history_days),s))[:100]
        assert len(ranked)==100
        self.days[effective.strftime('%Y%m%d')]=ranked
        return []

    def on_end_of_algorithm(self):
        if len(self.days)!=454:raise ValueError('Trading days: '+str(len(self.days)))
        self.object_store.save(str(self.project_id)+'/liquid100.json',json.dumps(self.days))
        names=set.union(*(set(v) for v in self.days.values()))
        self.set_runtime_statistic('Sessions',str(len(self.days)))
        self.set_runtime_statistic('Distinct symbols',str(len(names)))
