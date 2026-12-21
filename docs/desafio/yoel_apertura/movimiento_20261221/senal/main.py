from AlgorithmImports import *
from collections import defaultdict, deque
from datetime import timedelta
from math import log, ceil
import json
from first_rebound_core import select_first_rebound
from casos import CASES


class FirstPassage(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2021, 8, 2)
        self.set_end_date(2026, 12, 16)
        self.set_time_zone("America/New_York")
        self.set_cash(100000)
        self.events = {(d, t, h): (i, s) for i, d, t, h, s in CASES}
        self.slots = defaultdict(set)
        self.hourly = defaultdict(lambda: deque(maxlen=210))
        self.meta = {}
        self.minutes = defaultdict(dict)
        self.past = defaultdict(lambda: deque(maxlen=20))
        self.pool = defaultdict(list)
        self.used = set()
        self.day = None
        self.session = 0
        self.count = 0
        for _, _, t, h, _ in CASES:
            self.slots[t].add(h)
        for t in self.slots:
            sec = self.add_equity(t, Resolution.MINUTE, fill_forward=False,
                                  data_normalization_mode=DataNormalizationMode.RAW)
            con = TradeBarConsolidator(timedelta(hours=1), start_time=timedelta(hours=9, minutes=30))
            con.data_consolidated += lambda sender, bar, ticker=t: self.hour(ticker, bar)
            self.subscription_manager.add_consolidator(sec.symbol, con)

    def hour(self, t, b):
        buf = self.hourly[t]
        buf.append((float(b.open),float(b.high),float(b.low),float(b.close),float(b.volume)))
        h = b.end_time.hour
        if h not in self.slots[t] or b.end_time.minute != 30 or len(buf) < 202:
            return
        bars = list(buf)
        op, hi, lo, cl, vol = bars[-1]
        closes = [r[3] for r in bars]
        levels = {p:sum(closes[-p:])/p for p in (20,40,100,200)}
        seq = [cl, *levels.values()]
        sign = 1 if all(a>b for a,b in zip(seq,seq[1:])) else -1 if all(a<b for a,b in zip(seq,seq[1:])) else 0
        atr = sum(max(z[1]-z[2], abs(z[1]-p[3]), abs(z[2]-p[3])) for p,z in zip(bars[-15:-1],bars[-14:]))/14
        def width(x):
            avg = sum(x)/20
            return 4*(sum((a-avg)**2 for a in x)/20)**0.5
        avgvol = sum(x[4] for x in bars[-21:-1])/20
        setup = select_first_rebound(direction=sign,daily_direction=sign,open=op,high=hi,low=lo,close=cl,
            previous_low=bars[-2][2],previous_high=bars[-2][1],atr=atr,bb_mid=levels[20],
            bb_mid_previous=sum(closes[-21:-1])/20,bb_width=width(closes[-20:]),
            bb_width_previous=width(closes[-21:-1]),relative_volume=vol/avgvol if avgvol else 0,
            levels=levels,used_levels=set())
        self.meta[(b.end_time.date().isoformat(),t,h)] = (cl,atr,sign if setup else 0)

    def on_data(self, data):
        day = self.time.date().isoformat()
        if day != self.day:
            if self.day:
                self.finish_day()
            self.day = day
            self.session += 1
            self.minutes.clear()
        for split in data.splits.values():
            if split.split_factor != 1:
                self.hourly[split.symbol.value].clear()
        minute = self.time.hour*60+self.time.minute
        for sym,b in data.bars.items():
            t = sym.value
            if t in self.slots and not b.is_fill_forward:
                self.minutes[t][minute] = (float(b.high),float(b.low),float(b.close))

    @staticmethod
    def outcome(bars, k, stop, price, sign, dist):
        for m in range(k+1,stop+1):
            if m not in bars:
                return 'M'
            hi,lo,_ = bars[m]
            up,down = hi >= price+dist, lo <= price-dist
            if up and down:
                return 'B'
            if up or down:
                return 'F' if up == (sign==1) else 'A'
        return 'N'

    def evaluate(self, bars, k, price, atr, noise, sign):
        immediate = self.outcome(bars,k,k+30,price,sign,atr/2)
        prev = False
        for j in range(1,6):
            if k+j not in bars or noise is None:
                return [immediate,'M',None]
            close = bars[k+j][2]
            outside = sign*(close/price-1)>noise
            if outside and prev:
                return [immediate,self.outcome(bars,k+j,k+30,close,sign,atr/2),j]
            prev = outside
        return [immediate,'O',None]

    def finish_day(self):
        d = self.day
        if not any(self.minutes.values()):
            self.session -= 1
            return
        for t, slots in self.slots.items():
            bars = self.minutes[t]
            for h in slots:
                key = t,h
                k = h*60+30
                hist = self.past[key]
                noise = None
                if len(hist)==20 and sum(map(len,hist))>=80:
                    moves = sorted(v for m in hist for v in m)
                    noise = moves[ceil(.9*len(moves))-1]
                moves = [abs(bars[i][2]/bars[i-1][2]-1) for i in range(k+1,k+6) if i in bars and i-1 in bars]
                hist.append(moves)
                meta = self.meta.pop((d,t,h),None)
                event = self.events.get((d,t,h))
                if not meta or k not in bars:
                    if event:
                        i,s = event
                        self.log('PAIR|'+json.dumps([i,d,t,h,s,None,None,noise,['M','M',None],None,'missing close']))
                        self.count += 1
                    continue
                price,atr,setup = meta
                rel = atr/price
                pool = self.pool[key]
                pool[:] = [c for c in pool if self.session-c[0]<=60]
                if event:
                    i,s = event
                    if setup != s or abs(bars[k][2]-price)>0.00001:
                        self.log('PAIR|'+json.dumps([i,d,t,h,s,price,atr,noise,['M','M',None],None,'unverified setup']))
                        self.count += 1
                        continue
                    candidates = [c for c in pool if (t,h,c[1]) not in self.used and abs(log(c[2]/rel))<=log(1.20)]
                    match = min(candidates,key=lambda c:(abs(log(c[2]/rel)),-c[0]),default=None)
                    control = None
                    if match:
                        self.used.add((t,h,match[1]))
                        control = [match[1],match[2],match[3],match[4][s]]
                    result = [i,d,t,h,s,price,atr,noise,self.evaluate(bars,k,price,atr,noise,s),control]
                    self.log('PAIR|'+json.dumps(result,separators=(',',':')))
                    self.count += 1
                elif setup == 0 and rel>0 and noise is not None:
                    pool.append((self.session,d,rel,noise,{s:self.evaluate(bars,k,price,atr,noise,s) for s in (-1,1)}))

    def on_end_of_algorithm(self):
        self.finish_day()
        self.set_runtime_statistic('Cases',str(self.count))
        if self.count!=61:
            raise ValueError('Expected 61, got '+str(self.count))


