from AlgorithmImports import *
from collections import Counter
from datetime import datetime, timedelta
from statistics import median
import json


# EndTime ET. Source: AUDITORIA_PERDIDAS_EXTREMAS.md, sections 4-6.
# Unique verticals; F1 and F3 share the same SPY observations.
CASES = [
    ("SPY_MAR", "SPY", "20260402", "P", 662, 643, "03231030",
     [("03240941", 1, 8.16), ("03241053", 1, 6.63)], 5.43),
    ("SPY_LOSS", "SPY", "20260414", "P", 655, 635, "04011030",
     [("04080931", 2, .71)], 5.47),
    ("SPY_APR", "SPY", "20260424", "C", 682, 694, "04101030",
     [("04141321", 1, 8.43), ("04171232", 1, 11.24)], 5.62),
    ("IWM_LOSS", "IWM", "20260702", "C", 295, 303, "06171030",
     [("06171401", 4, .30)], 3.28),
    ("IWM_JUN", "IWM", "20260702", "C", 293, 301, "06181030",
     [("06220957", 1, 5.11), ("06230931", 1, 3.27)], 3.40),
]


def moment(stamp):
    return datetime.strptime("2026" + stamp, "%Y%m%d%H%M")


def emit(algo, key, values):
    algo.set_runtime_statistic(key, json.dumps(values, separators=(",", ":")))


class QuoteDiagnosis(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2026, 3, 23)
        self.set_end_date(2026, 6, 23)
        self.set_cash(100000)
        self.set_time_zone(TimeZones.NEW_YORK)
        self.states = []
        equities = {}
        for key, ticker, expiry, side, long_k, short_k, entry, exits, debit in CASES:
            if ticker not in equities:
                equities[ticker] = self.add_equity(
                    ticker, Resolution.MINUTE, data_normalization_mode=DataNormalizationMode.RAW
                ).symbol
            equity = equities[ticker]
            rights = OptionRight.PUT if side == "P" else OptionRight.CALL
            legs = [Symbol.create_option(equity, Market.USA, OptionStyle.AMERICAN,
                                         rights, k, datetime.strptime(expiry, "%Y%m%d"))
                    for k in (long_k, short_k)]
            for symbol in legs:
                self.add_option_contract(symbol, Resolution.MINUTE, fill_forward=True)
            events = {moment(t): (qty, ref) for t, qty, ref in exits}
            self.states.append(dict(key=key, equity=equity, legs=legs, start=moment(entry),
                                    end=max(events), events=events, debit=debit,
                                    counts=Counter(), widths=[], previous=None,
                                    entry_mid=None, entry_spot=None))

    def on_data(self, data):
        for s in self.states:
            if s["start"] <= self.time <= s["end"]:
                hours = self.securities[s["equity"]].exchange.hours
                if hours.is_open(self.time - timedelta(minutes=1), self.time, False):
                    self.measure(s, data)

    def measure(self, s, data):
        c = s["counts"]
        c["slices"] += 1
        etf = data.bars.get(s["equity"])
        bars = [data.quote_bars.get(symbol) for symbol in s["legs"]]
        flags = []
        for label, bar in zip(("U", "L", "S"), [etf] + bars):
            flag = "missing" if bar is None else ("ff" if bar.is_fill_forward else "real")
            flags.append(flag)
            c[label + "_" + flag] += 1
        spot = float(etf.close) if etf is not None else None
        if self.time == s["start"]:
            s["entry_spot"] = spot
        event = s["events"].get(self.time)
        info = dict(flags=flags)
        if all(b is not None and b.bid is not None and b.ask is not None for b in bars):
            lb, sb = [float(b.bid.close) for b in bars]
            la, sa = [float(b.ask.close) for b in bars]
            if 0 < lb <= la and 0 < sb <= sa:
                liq = lb - sa
                mid = (lb + la - sb - sa) / 2
                width = sa - sb
                if self.time == s["start"]:
                    s["entry_mid"] = mid
                c["valid"] += 1
                c["nonpositive"] += int(liq <= 0)
                if s["start"] < self.time < s["end"] and etf is not None:
                    c["prior_stop"] += int(0 < liq <= s["debit"] / 2)
                if event:
                    qty, ref = event
                    info.update(delta_ref=round(liq-ref, 4),
                                halfspread_usd=round((mid-liq)*qty*100, 2),
                                short_width_fraction=round(width/(width+la-lb), 4)
                                if width+la-lb > 0 else None,
                                size_ok=[bars[0].last_bid_size >= qty,
                                         bars[1].last_ask_size >= qty])
                    if s["entry_mid"] is not None:
                        info["mid_move_usd"] = round((mid-s["entry_mid"])*qty*100, 2)
                    if s["widths"] and median(s["widths"]) > 0:
                        info["short_width_multiple"] = round(width/median(s["widths"]), 2)
                    if s["previous"]:
                        t, last, prev_spot = s["previous"]
                        info.update(elapsed_min=int((self.time-t).total_seconds()/60),
                                    liq_change=round(liq-last, 4),
                                    prior_above_stop=last > s["debit"]/2)
                        if spot and prev_spot:
                            info["spot_step_pct"] = round(100*(spot/prev_spot-1), 4)
                s["previous"] = self.time, liq, spot
                s["widths"].append(width)
        if event:
            if spot and s["entry_spot"]:
                info["spot_since_entry_pct"] = round(100*(spot/s["entry_spot"]-1), 4)
            prefix = s["key"] + "_" + self.time.strftime("%m%d%H%M")
            # QC truncates long runtime statistics. Keep each JSON object small.
            groups = (("flags", "size_ok", "delta_ref"),
                      ("halfspread_usd", "short_width_fraction", "mid_move_usd",
                       "short_width_multiple"),
                      ("elapsed_min", "liq_change", "prior_above_stop",
                       "spot_step_pct", "spot_since_entry_pct"))
            for index, keys in enumerate(groups):
                emit(self, prefix + "_" + str(index), {k: info[k] for k in keys if k in info})

    def on_end_of_algorithm(self):
        for s in self.states:
            hours = self.securities[s["equity"]].exchange.hours
            t = s["start"]
            expected = 0
            while t <= s["end"]:
                expected += int(hours.is_open(t-timedelta(minutes=1), t, False))
                t += timedelta(minutes=1)
            s["counts"]["expected"] = expected
            emit(self, s["key"], s["counts"])
