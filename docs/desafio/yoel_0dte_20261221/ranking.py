from AlgorithmImports import *
from collections import defaultdict, deque
from datetime import timedelta, date
from math import log
from statistics import stdev
import json


class Ranking(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2024, 11, 1)
        self.set_end_date(2026, 10, 25)
        self.spy = self.add_equity('SPY', Resolution.DAILY)
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.rank)
        self.prices = defaultdict(lambda: deque(maxlen=21))
        self.months = defaultdict(dict)
        self.session = 0

    def rank(self, data):
        effective = self.time
        while not self.spy.exchange.hours.is_date_open(effective):
            effective += timedelta(days=1)
        if effective.date() > date(2026, 10, 25):
            return []
        if getattr(self, 'previous_effective', None) != effective.date():
            self.session += 1
        self.previous_effective = effective.date()
        caps = sorted(((float(f.market_cap), f) for f in data if f.has_fundamental_data and f.market_cap > 0), key=lambda x: -x[0])
        companies = {}
        for cap, f in caps[:450]:
            if f.company_reference.country_id != "USA" or f.security_reference.security_type != "ST00000001":
                continue
            symbol = f.symbol.value
            if f.adjusted_price > 0:
                if self.prices[symbol] and self.prices[symbol][-1][0] == self.session:
                    self.prices[symbol].pop()
                self.prices[symbol].append((self.session, float(f.adjusted_price)))
            company = str(f.company_reference.company_id)
            if not company: raise ValueError("Missing issuer")
            vol = float(f.dollar_volume)
            record = companies.setdefault(company, [cap, vol, symbol])
            if vol > record[1]:
                record[1:] = [vol, symbol]
        if effective.year < 2025:
            return []
        selected = [s for _, _, s in sorted(companies.values(),key=lambda x: (-x[0], x[2]))[:50]]
        volatility = {}
        for s in selected:
            hist = self.prices[s]
            if len(hist) == 21 and hist[-1][0] - hist[0][0] == 20:
                p = [row[1] for row in hist]
                volatility[s] = stdev(log(b/a) for a,b in zip(p,p[1:]))
        if len(selected) != 50 or len(volatility) < 10: raise ValueError(f"Incomplete ranking {len(selected)}/{len(volatility)}")
        top = sorted(volatility, key=lambda s: (-volatility[s],s))[:10]
        day = effective.strftime('%Y%m%d')
        self.months[day[:6]][day] = [selected, top, len(volatility)]
        return []

    def on_end_of_algorithm(self):
        for month, rows in self.months.items():
            prev, last_vol = set(), set()
            changes = []
            for day, (cap, vol, count) in sorted(rows.items()):
                active, hot = set(cap), set(vol)
                changes.append([day[-2:],sorted(active-prev),sorted(prev-active),sorted(hot-last_vol),sorted(last_vol-hot),count])
                prev, last_vol = active, hot
            self.set_runtime_statistic('M'+month,json.dumps(changes,separators=(',',':')))
        flat = [r for rows in self.months.values() for r in rows.values()]
        self.set_runtime_statistic("Calendar sessions", str(len(flat)))
        self.set_runtime_statistic("RV coverage min", str(min(r[2] for r in flat)))
        self.set_runtime_statistic("Valid group sizes", str(all(len(set(r[0]))==50 and len(set(r[1]))==10 for r in flat)))
        self.object_store.save(str(self.project_id)+'/rankings-v2.json',json.dumps(self.months,separators=(',',':')))
