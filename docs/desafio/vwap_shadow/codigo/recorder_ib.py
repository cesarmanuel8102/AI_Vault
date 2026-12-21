"""Lecturas de mercado del ensayo VWAP. Todas las horas IB llegan con zona."""
import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from math import isfinite

from ib_insync import IB, Option, Stock

HOST, PORT, CLIENT_ID = "127.0.0.1", 4002, 28372
MIN = timedelta(minutes=1)


def number(x):
    return float(x) if x is not None and isfinite(x) and abs(x) < 1e307 else None


def pick_legs(strikes, bid, ask, direction):
    spot = (Decimal(str(bid)) + Decimal(str(ask))) / 2
    keys = {Decimal(k): k for k in strikes}
    long = min(keys, key=lambda k: (abs(k - spot), direction * k))
    side = [k for k in keys if direction * (k - long) > 0]
    if not side:
        return []
    short = min(side, key=lambda k: (abs(abs(k - long) - spot / 200), abs(k - long)))
    return [keys[long], keys[short]] if 1 <= abs(short - long) <= 5 else []


async def historical_quote(ib, contract, at, notice_ts):
    cursor = at
    end = at + MIN
    while cursor < end:
        ticks = await asyncio.wait_for(ib.reqHistoricalTicksAsync(
            contract, cursor, "", 1000, "BID_ASK", True, False), 12)
        first = None
        for tick in ticks:  # IB order breaks ties within a source second
            b, a, bs, az = map(number, (tick.priceBid, tick.priceAsk, tick.sizeBid, tick.sizeAsk))
            if (at <= tick.time < end and None not in (b, a, bs, az)
                    and 0 < b <= a and min(bs, az) > 0):
                q = dict(ts=tick.time.isoformat(), bid=b, ask=a, bid_size=bs,
                            ask_size=az, conId=contract.conId, source="IB_HISTORICAL_BID_ASK")
                if first is None:
                    first = q.copy()
                    first["source_ts_before_notice"] = tick.time < notice_ts
                    first["same_second_as_notice"] = tick.time == notice_ts.replace(microsecond=0)
                    first["sensitivity_status"] = "no_comprobado"
                    first["post_notice_quote"] = None
                if tick.time > notice_ts:
                    first.update(post_notice_quote=q, sensitivity_status="observada")
                    break
        if first is not None:
            return first
        if len(ticks) < 1000:
            break
        next_second = ticks[-1].time + timedelta(seconds=1)
        if next_second <= cursor:
            raise ValueError("historical_ticks_sin_progreso")
        cursor = next_second
    raise ValueError("sin_nbbo_valida")


class Paper:
    def __init__(self):
        self.ib = IB()
        self.ib.RaiseRequestErrors = True
        self.stocks = {}
        self.qualification_errors = {}

    async def connect(self):
        await self.ib.connectAsync(HOST, PORT, clientId=CLIENT_ID, readonly=True, timeout=8)
        accounts = self.ib.managedAccounts()
        if not accounts or not all(a.startswith("DU") for a in accounts):
            raise ValueError("Gateway sin cuenta PAPER DU verificable")
        for sym in ("SPY", "IWM", "BIL"):
            stock = Stock(sym, "SMART", "USD", primaryExchange="ARCA")
            try:
                matches = await asyncio.wait_for(self.ib.qualifyContractsAsync(stock), 12)
                if len(matches) != 1:
                    raise ValueError("sin_contrato_unico")
                self.stocks[sym] = matches[0]
            except Exception as exc:
                self.qualification_errors[sym] = f"{type(exc).__name__}: {exc}"

    async def bar(self, sym, at):
        bars = await self.ib.reqHistoricalDataAsync(
            self.stocks[sym], at + 5 * MIN, "1800 S", "5 mins", "TRADES",
            True, formatDate=2, timeout=12)
        target = [b for b in bars if b.date == at]
        if len(target) != 1:
            raise ValueError("barra_ausente_o_duplicada")
        return dict(inicio=at, **dict(zip(("o","h","l","c","vol"),
                    map(number, (target[0].open, target[0].high, target[0].low,
                                 target[0].close, target[0].volume)))))

    async def chain(self, sym, day):
        stock = self.stocks[sym]
        params = await asyncio.wait_for(self.ib.reqSecDefOptParamsAsync(
            sym, "", "STK", stock.conId), 25)
        expiries = set()
        series = [s for s in params if s.exchange == "SMART" and s.tradingClass == sym
                  and s.multiplier == "100" and s.underlyingConId == stock.conId]
        if not series or not any(s.expirations for s in series):
            raise ValueError("sin_parametros_cadena")
        for s in series:
            expiries.update(datetime.strptime(v, "%Y%m%d").date() for v in s.expirations)
        eligible = [v for v in expiries if 7 <= (v - day).days <= 14]
        expires = min(eligible, key=lambda v: (abs((v-day).days-10), v)) if eligible else None
        by_right = {"P": {}, "C": {}}
        if expires:
            expiry = expires.strftime("%Y%m%d")
            query = Option(sym, expiry, exchange="SMART", currency="USD",
                           multiplier="100", tradingClass=sym)
            details = await asyncio.wait_for(self.ib.reqContractDetailsAsync(query), 45)
            for detail in details:
                c = detail.contract
                if (detail.underConId != stock.conId or c.lastTradeDateOrContractMonth != expiry
                        or c.symbol != sym or c.tradingClass != sym or c.multiplier != "100"
                        or c.secType != "OPT" or c.currency != "USD" or c.right not in by_right
                        or not c.conId or not number(c.strike) or c.strike <= 0):
                    continue
                k = str(c.strike)
                side = by_right[c.right]
                if k in side and side[k].conId != c.conId:
                    raise ValueError("strike_ambiguo")
                c.exchange = "SMART"
                side[k] = c
        return sorted(v.isoformat() for v in expiries), expires.isoformat() if expires else None, by_right

    async def quote(self, contract, at, notice_ts):
        return await historical_quote(self.ib, contract, at, notice_ts)

    async def option_info(self, c, entry):
        t = self.ib.reqMktData(c, "100,101", False, False)
        try:
            await asyncio.sleep(4)
            received = datetime.now(timezone.utc)
            if t.marketDataType != 1 or received >= entry + timedelta(hours=1):
                raise ValueError("datos_opcion_diferidos_o_tardios")
            oi = number(t.callOpenInterest if c.right == "C" else t.putOpenInterest)
            volume = number(t.callVolume if c.right == "C" else t.putVolume)
            g = t.modelGreeks if received < entry + MIN else None
            delta = number(g.delta) if g else None
            iv = number(g.impliedVol) if g else None
            return dict(oi=oi if oi is not None and oi >= 0 else None,
                        volumen=volume if volume is not None and volume >= 0 else None,
                        delta=delta if delta is not None and 0 <= delta * (1 if c.right=="C" else -1) <= 1 else None,
                        iv=iv if iv is not None and iv >= 0 else None,
                        metadata_received_utc=received.isoformat())
        finally:
            self.ib.cancelMktData(c)
