from AlgorithmImports import *
from collections import deque
from statistics import median
from math import floor
import json
import pandas as pd
import hashlib


BASE = """ticker grupo falta_pre rango_pre elegido_pre lado_pre gap_pb vol_rel gap_spy_pb score_pre_pb
falta_graf rango_graf elegido_graf lado_graf score_graf compresion ubicacion
falta_conf rango_conf elegido_conf primera_diaria ultima_diaria ultimo_minuto_pre barras_pre""".split()
WINDOWS = ["apertura", "espera", "comun"]
FIELDS = ["abs_pb", "ret_largo_pb", "exc_pb", "pnl_largo", "capital_largo", "pnl_corto", "capital_corto"]
COLS = BASE + [f"{w}_{col}" for w in WINDOWS for col in FIELDS] + ["ruptura"]


class PreopenScreen(QCAlgorithm):
    def initialize(self):
        self.set_time_zone("America/New_York")
        self.set_start_date(2019, 11, 15)
        self.set_end_date(2026, 12, 18)
        self.set_cash(100000)
        self.etfs = sorted("SPY QQQ DIA GLD USO IWM".split())
        names=self.etfs
        self.picks={}
        self.symbols = {}
        for name in names:
            sec = self.add_equity(name, Resolution.MINUTE, fill_forward=False,
                                  extended_market_hours=True, data_normalization_mode=DataNormalizationMode.RAW)
            self.symbols[name] = sec.symbol
        self.set_benchmark(self.symbols["SPY"])
        self.volumes = {name: deque(maxlen=10) for name in names}
        self.daily = {name: deque(maxlen=20) for name in names}
        self.prev = {}
        self.day = None
        self.count = 0
        self.records = 0
        self.frames = []

    def start_session(self, day):
        self.day = day
        self.regular = {}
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
        if 570 < minute <= self.close_min:
            for name, sym in self.symbols.items():
                bar = data.bars.get(sym)
                if bar is None or bar.is_fill_forward:
                    continue
                hi, lo, cl = float(bar.high), float(bar.low), float(bar.close)
                rec = self.regular.get(name)
                if rec is None:
                    self.regular[name] = [minute, minute, hi, lo, cl, 1]
                else:
                    rec[1] = minute
                    rec[2] = max(rec[2], hi)
                    rec[3] = min(rec[3], lo)
                    rec[4] = cl
                    rec[5] += 1
        if minute == self.close_min:
            self.prev = {}
            for name, sym in self.symbols.items():
                b = data.bars.get(sym)
                if b is not None and not b.is_fill_forward and b.close > 0:
                    self.prev[name] = float(b.close)
                rec = self.regular.get(name)
                valid = (rec and rec[0] == 571 and rec[1] == self.close_min and
                         rec[5] >= .90 * (self.close_min - 570) and rec[3] > 0)
                self.daily[name].append((day, *rec[2:5]) if valid else None)

    def clear_splits(self, splits):
        for s in splits.values():
            if s.type == SplitType.SPLIT_OCCURRED:
                for name, sym in self.symbols.items():
                    if sym == s.symbol:
                        self.prev.pop(name, None)
                        self.volumes[name].clear()
                        self.daily[name].clear()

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
        if day < "20200101":
            return
        spy = gaps.get("SPY")
        for group, names, quota in [("ETF", self.etfs, 1)]:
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
            self.picks[day]=min(scored)[1] if scored else ""
    def on_end_of_algorithm(self):
        assert len(self.picks)>1700
        path=str(self.project_id)+"/yoel-frozen-0925.json"
        data=json.dumps(self.picks,sort_keys=True)
        assert self.object_store.save(path,data) and self.object_store.read(path)==data
        self.set_runtime_statistic("Days",str(len(self.picks)))
        self.set_runtime_statistic("Missing",str(sum(not name for name in self.picks.values())))
