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
        self.set_start_date(2024, 11, 15)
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
        if day in self.members and 571 <= minute <= 661 and self.locked and not self.done:
            if minute <= 601 or minute >= 631:
                for name in self.features:
                    self.observe(name, data, minute)
            if minute == 661:
                self.emit(day)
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
            charts = []
            confirms = []
            for name in names:
                history = self.daily[name]
                pattern = None
                if len(history) == 20 and all(history):
                    ranges = [(hi-lo)/cl for _, hi, lo, cl in history]
                    hi = max(r[1] for r in history)
                    lo = min(r[2] for r in history)
                    if hi > lo and median(ranges[-5:]) > 0 and median(ranges) > 0:
                        close = history[-1][3]
                        location = (close-lo)/(hi-lo)
                        compression = median(ranges[-5:])/median(ranges)
                        side = 1 if location > .5 else -1 if location < .5 else 0
                        if side and minute == 565:
                            score = abs(2*location-1)/compression
                            pattern = (side, score, compression, location, hi, lo)
                side = 0
                score = compression = location = None
                why = "hist_grafico"
                confirm = "hist_grafico"
                if pattern:
                    side, score, compression, location, hi, lo = pattern
                    why = ""
                    charts.append((-score, name))
                    self.windows[name] = {"level": hi if side > 0 else lo, "side": side}
                    confirm = self.features[name][1]
                    if not confirm and side*gaps[name] <= 0:
                        confirm = "gap_contrario"
                    if not confirm and rel[name] < 1:
                        confirm = "volumen"
                    if not confirm and side*spy < 0:
                        confirm = "SPY_contrario"
                    if not confirm:
                        confirms.append((-score, name))
                last = self.pre.get(name)
                self.features[name].extend([
                    why, None, None, side, ratio(score), ratio(compression), ratio(location),
                    confirm, None, None, history[0][0] if pattern else None,
                    history[-1][0] if history and history[-1] else None,
                    last[2] if last else None, last[3] if last else 0])
            for candidates, offset in [(charts, 10), (confirms, 17)]:
                for rank, (_, name) in enumerate(sorted(candidates), 1):
                    self.features[name][offset:offset+2] = [rank, int(rank <= quota)]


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
                probe = self.metric(state, a, b, 1)
                short = self.metric(state, a, b, -1)
                metrics.extend(probe + short[3:])
            false_break = None
            path = state.get(-571)
            if path and path[0] == 30 and 601 in state and "level" in state:
                level, side = state["level"], state["side"]
                crossed = path[2] > level if side > 0 else path[1] < level
                false_break = ("revierte" if side*(state[601][0]-level) < 0 else "sostiene") if crossed else "sin_cruce"
            rows.append([name] + features + metrics + [false_break])
        frame = pd.DataFrame(rows, columns=COLS)
        frame.insert(0, "fecha", day)
        frame.insert(1, "decision_et", self.time.replace(hour=9, minute=25).isoformat())
        frame["score_conf"] = frame.score_graf.where(frame.falta_conf == "")
        self.frames.append(frame)
        self.done = True
        self.count += 1
        self.records += len(rows)

    def on_end_of_algorithm(self):
        self.set_runtime_statistic("Sessions exported", str(self.count))
        self.set_runtime_statistic("Symbol sessions", str(self.records))
        if self.count != 454 or self.records != 454 * 56:
            raise ValueError(f"Incomplete session export: {self.count}, {self.records}")
        frame = pd.concat(self.frames, ignore_index=True)
        assert not frame.duplicated(["fecha", "ticker"]).any()
        assert frame.groupby("fecha").size().eq(56).all()
        for col in ("primera_diaria", "ultima_diaria"):
            v = frame.dropna(subset=[col])
            assert v[col].lt(v.fecha).all()
        assert frame.ultimo_minuto_pre.dropna().le(565).all()
        key = str(self.project_id) + "/preapertura-v1/listas_por_fecha_ticker.csv"
        payload = frame.to_csv(index=False)
        if not self.object_store.save(key, payload):
            raise RuntimeError("Error al guardar listas")
        digest = hashlib.sha256(payload.encode()).hexdigest()
        assert hashlib.sha256(self.object_store.read(key).encode()).hexdigest() == digest
        self.set_runtime_statistic("Archivo QC", key)
        self.set_runtime_statistic("SHA256 CSV", digest)
        flags_key = str(self.project_id) + "/preapertura-v1/pertenencia_0925.csv"
        flags = frame[["fecha","ticker","grupo","decision_et"]].copy()
        for arm in ("graf","conf","pre"):
            flags["elegible_"+arm] = frame["falta_"+arm].eq("").astype(int)
            flags["elegido_"+arm] = frame["elegido_"+arm].fillna(0).astype(int)
        flag_text = flags.to_csv(index=False)
        assert self.object_store.save(flags_key, flag_text)
        assert self.object_store.read(flags_key) == flag_text
        self.set_runtime_statistic("Pertenencia QC", flags_key)
        self.set_runtime_statistic("SHA256 pertenencia", hashlib.sha256(flag_text.encode()).hexdigest())
        self.cross_open(frame)
        for group, g in frame.groupby("grupo"):
            for arm in ("graf", "conf", "pre"):
                self.summarize(group, g, arm)

    def cross_open(self, frame):
        key = "41378051/result.json"
        if not self.object_store.contains_key(key):
            self.set_runtime_statistic("Cruce 1030", "Sin archivo")
            return
        rows = json.loads(self.object_store.read(key))["symbols"]
        cmp = pd.DataFrame(rows, columns=["fecha","ticker","cohorte","hot","lado1030",
                                         "expande","evento","firmado1030","pnl1030"])
        assert not cmp.duplicated(["fecha","ticker"]).any()
        joined = frame.merge(cmp, on=["fecha","ticker"], how="left", validate="one_to_one")
        for group, subset in joined.groupby("grupo"):
            for arm in ("graf","conf","pre"):
                picked = subset[subset["elegido_"+arm].eq(1)]
                observed = picked.dropna(subset=["hot"])
                stats = {"elegidos":len(picked), "observados":len(observed)}
                for flag in (0,1):
                    sample = observed[observed.hot.eq(flag)]
                    stats[str(flag)] = [len(sample), rounded(sample.firmado1030.mean()),
                                         int(sample.pnl1030.count()), rounded(sample.pnl1030.mean())]
                self.stat(group, arm, "cruce1030", stats)

    def summarize(self, group, frame, arm):
        why = "falta_" + arm
        selected = "elegido_" + arm
        side = "lado_pre" if arm == "pre" else "lado_graf"
        valid = frame[frame[why].eq("")].copy()
        quota = 1 if group == "ETF" else 10
        sizes = valid.groupby("fecha")[selected].agg(["sum","count"])
        assert (sizes["sum"] == sizes["count"].clip(upper=quota)).all()
        assert valid[selected].eq(valid["rango_"+arm].le(quota).astype(int)).all()
        counts = frame[why].value_counts().to_dict()
        self.stat(group, arm, "cobertura", counts)
        for w in WINDOWS:
            valid[w+"_firmado"] = valid[w+"_ret_largo_pb"] * valid[side]
            for col in ("pnl", "capital"):
                valid[w+"_"+col] = valid[w+"_"+col+"_largo"].where(
                    valid[side].eq(1), valid[w+"_"+col+"_corto"])
            valid[w+"_neto_pb"] = valid[w+"_pnl"] / valid[w+"_capital"] * 10000
        valid["adelanto_pb"] = valid.comun_neto_pb - valid.espera_neto_pb
        terms = ["apertura_abs_pb", "apertura_exc_pb", "apertura_firmado", "apertura_neto_pb",
                 "espera_abs_pb", "espera_exc_pb", "espera_firmado", "espera_neto_pb", "adelanto_pb"]
        for year in ("2025","2026"):
            annual = valid[valid.fecha.str.startswith(year)]
            report = {}
            for flag, sample in annual.groupby(selected):
                means = sample.groupby("fecha")[terms].mean().mean()
                report[str(int(flag))] = {"n":len(sample),"dias":sample.fecha.nunique(),
                                          **{t:rounded(means[t]) for t in terms}}
            annual_means = annual.groupby(["fecha",selected])[terms].mean()
            if {0,1}.issubset(set(annual[selected])):
                diff = annual_means.xs(1,level=1) - annual_means.xs(0,level=1)
                report["delta"] = {t:rounded(diff[t].mean()) for t in terms}
            self.stat(group, arm, year, report)
        for flag, subset in valid.groupby(selected):
            tag = "elegidos" if flag else "resto"
            stats = {"n": len(subset), "dias": subset.fecha.nunique()}
            for term in terms:
                stats[term] = rounded(subset.groupby("fecha")[term].mean().mean())
                stats["n_"+term] = int(subset[term].count())
            known = subset.ruptura.value_counts().to_dict()
            stats["ruptura"] = known
            for w in WINDOWS:
                stats[w+"_pnl_usd"] = rounded(subset[w+"_pnl"].sum(min_count=1))
            self.stat(group, arm, tag, stats)
        daily = valid.groupby(["fecha",selected])[terms].mean()
        spreads = {}
        if {0,1}.issubset(set(valid[selected])):
            paired = daily.xs(1,level=1) - daily.xs(0,level=1)
            for term in terms:
                spreads[term] = rounded(paired[term].mean())
                spreads["dias_"+term] = int(paired[term].count())
        self.stat(group, arm, "diferencial", spreads)

    def stat(self, group, arm, name, value):
        self.set_runtime_statistic("Ensayo "+group+" "+arm+" "+name,
                                   json.dumps(value, separators=(",", ":"), default=int))


def rounded(value):
    return None if pd.isna(value) else round(float(value), 4)



def bp(value):
    return None if value is None else round(value * 10000, 2)


def ratio(value):
    return None if value is None else round(value, 4)


