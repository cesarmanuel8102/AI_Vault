from AlgorithmImports import *
from collections import deque
from statistics import median
from math import floor
import json


class PreopenScreen(QCAlgorithm):
    def initialize(self):
        self.set_time_zone("America/New_York")
        self.set_start_date(2024, 12, 2)
        self.set_end_date(2026, 10, 25)
        self.set_cash(100000)
        self.etfs = sorted("SPY QQQ DIA GLD USO IWM".split())
        data = json.loads(self.object_store.read("41352874/rankings-v2.json"))
        self.members = {day: row[0] for month in data.values() for day, row in month.items()}
        assert len(self.members) == 454 and all(len(set(v)) == 50 for v in self.members.values())
        names = sorted(set(self.etfs).union(*self.members.values()))
        self.symbols = {}
        for name in names:
            sec = self.add_equity(name, Resolution.MINUTE, fill_forward=False,
                                  extended_market_hours=True, data_normalization_mode=DataNormalizationMode.RAW)
            self.symbols[name] = sec.symbol
        self.set_benchmark(self.symbols["SPY"])
        self.volumes = {name: deque(maxlen=10) for name in names}
        self.prev = {}
        self.day = None
        self.count = 0
        self.records = 0

    def start_session(self, day):
        self.day = day
        self.pre = {}
        self.features = {}
        self.windows = {}
        self.locked = False
        self.done = False
        close = self.securities[self.symbols["SPY"]].exchange.hours.get_next_market_close(
            self.time.replace(hour=9, minute=30, second=0), False)
        self.close_min = close.hour * 60 + close.minute

    def on_data(self, data):
        if data.splits.count:
            self.clear_splits(data.splits)
        minute = self.time.hour * 60 + self.time.minute
        if not (510 < minute <= 960):
            return
        day = self.time.strftime("%Y%m%d")
        if self.day != day:
            self.start_session(day)

        if 510 < minute <= 565:
            for name, sym in self.symbols.items():
                b = data.bars.get(sym)
                if b is None or b.volume <= 0 or b.close <= 0 or b.is_fill_forward:
                    continue
                p = self.pre.setdefault(name, [0, 0, 0, 0])
                p[0] += int(b.volume)
                p[1] = float(b.close)
                p[2] = minute
                p[3] += 1
        if minute >= 565 and not self.locked:
            self.freeze(day, minute)
        if day in self.members and 571 <= minute <= 661 and self.locked and not self.done:
            if minute <= 601 or minute >= 631:
                for name in self.features:
                    self.observe(name, data, minute)
            if minute == 661:
                self.emit(day)
        if minute == self.close_min:
            self.prev = {}
            for name, sym in self.symbols.items():
                b = data.bars.get(sym)
                if b is not None and not b.is_fill_forward and b.close > 0:
                    self.prev[name] = float(b.close)

    def clear_splits(self, splits):
        for s in splits.values():
            if s.type == SplitType.SPLIT_OCCURRED:
                for name, sym in self.symbols.items():
                    if sym == s.symbol:
                        self.prev.pop(name, None)
                        self.volumes[name].clear()

    def freeze(self, day, minute):
        self.locked = True
        gaps = {}
        rel = {}
        reasons = {}
        for name, history in self.volumes.items():
            p = self.pre.get(name)
            valid = p is not None and p[2] >= 561 and p[3] >= 5
            base = [x for x in history if x is not None]
            if minute != 565:
                reasons[name] = "sin_corte"
            elif not valid:
                reasons[name] = "premarket"
            elif name not in self.prev:
                reasons[name] = "cierre_previo"
            else:
                gaps[name] = p[1] / self.prev[name] - 1
                if len(base) < 8:
                    reasons[name] = "hist_vol"
                else:
                    rel[name] = p[0] / median(base)
            history.append(p[0] if valid else None)
        if day not in self.members:
            return
        spy = gaps.get("SPY")
        for group, names, quota in [("ETF", self.etfs, 1), ("TOP50", self.members[day], 10)]:
            scored = []
            for name in names:
                gap = gaps.get(name)
                rv = rel.get(name)
                why = reasons.get(name) or ("sin_SPY" if spy is None else "")
                direction = 0 if gap is None or gap == 0 else (1 if gap > 0 else -1)
                why = why or ("gap_cero" if not direction else "")
                score = None
                if not why:
                    score = abs(gap) * min(rv, 3) * (0.75 if gap * spy < 0 else 1)
                    scored.append((-score, name))
                self.features[name] = [group, why, None, None, direction,
                                       bp(gap), ratio(rv), bp(spy), bp(score)]
            for rank, (_, name) in enumerate(sorted(scored), 1):
                self.features[name][2:4] = [rank, int(rank <= quota)]

    def observe(self, name, data, minute):
        sym = self.symbols[name]
        b = data.bars.get(sym)
        if b is None or b.is_fill_forward or b.close <= 0:
            return
        state = self.windows.setdefault(name, {})
        if minute in (571, 601, 631, 661):
            q = data.quote_bars.get(sym)
            book = None
            if q is not None and not q.is_fill_forward and q.end_time == self.time and q.bid and q.ask:
                bid, ask = float(q.bid.close), float(q.ask.close)
                if 0 < bid <= ask and min(q.last_bid_size, q.last_ask_size) > 0:
                    book = (bid, ask, int(q.last_bid_size), int(q.last_ask_size))
            state[minute] = (float(b.close), book)
        start = 571 if minute <= 601 else 631
        if start < minute <= start + 30:
            path = state.setdefault(-start, [0, float("inf"), 0])
            path[0] += 1
            path[1] = min(path[1], float(b.low))
            path[2] = max(path[2], float(b.high))

    def metric(self, state, start, end, side):
        a, b = state.get(start), state.get(end)
        if a is None or b is None:
            return [None] * 5
        ret = b[0] / a[0] - 1
        path = state.get(-start)
        excursion = None
        if end == start + 30 and path and path[0] == 30:
            excursion = bp(max(path[2] / a[0] - 1, 1 - path[1] / a[0]))
        pnl = capital = None
        if side and a[1] and b[1]:
            entry, avail = (a[1][1], a[1][3]) if side > 0 else (a[1][0], a[1][2])
            exitpx, depth = (b[1][0], b[1][2]) if side > 0 else (b[1][1], b[1][3])
            qty = min(avail, floor(10000 / entry))
            if qty > 0 and qty <= depth:
                capital = round(qty * entry, 2)
                pnl = round(side * qty * (exitpx - entry) - 2 * max(1, .005 * qty), 4)
        return [bp(abs(ret)), bp(side * ret) if side else None, excursion, pnl, capital]

    def emit(self, day):
        rows = []
        for name, features in sorted(self.features.items()):
            state = self.windows.get(name, {})
            metrics = []
            for a, b in [(571, 601), (631, 661), (571, 661)]:
                metrics.extend(self.metric(state, a, b, features[4]))
            rows.append([name] + features + metrics)
        for i in range(0, len(rows), 5):
            payload = json.dumps(rows[i:i+5], separators=(",", ":"))
            self.log(f"PRE|{day}|{i}|{payload}")
        self.done = True
        self.count += 1
        self.records += len(rows)

    def on_end_of_algorithm(self):
        self.set_runtime_statistic("Sessions exported", str(self.count))
        self.set_runtime_statistic("Symbol sessions", str(self.records))
        if self.count != 454 or self.records != 454 * 56:
            raise ValueError(f"Incomplete session export: {self.count}, {self.records}")


def bp(value):
    return None if value is None else round(value * 10000, 2)


def ratio(value):
    return None if value is None else round(value, 4)


