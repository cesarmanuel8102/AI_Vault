"""Tests for the read-only quote-timestamp probe (Task 1)."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from ibkr_paper_30d.screener_trial.probe_quotes import (
    ProbeSpec,
    classify,
    run_probe,
)


class _Event:
    def __init__(self):
        self.handlers = []

    def __iadd__(self, handler):
        self.handlers.append(handler)
        return self

    def __isub__(self, handler):
        self.handlers.remove(handler)
        return self

    def emit(self, *args):
        for handler in list(self.handlers):
            handler(*args)


class _Wrapper:
    """Mimics ib_insync Wrapper: stores lastTime, discards the raw server time."""

    def __init__(self, ib):
        self.ib = ib
        self.lastTime = None

    def tickByTickBidAsk(self, reqId, time, bidPrice, askPrice, bidSize, askSize, attrib):
        source = getattr(self, "reqId2Ticker", None) or self.ib._tmap
        ticker = source[reqId]
        ticker.bid, ticker.ask, ticker.bidSize, ticker.askSize = bidPrice, askPrice, bidSize, askSize
        ticker.tickByTicks.append(SimpleNamespace(time=self.lastTime, bidPrice=bidPrice, askPrice=askPrice))

    def tickString(self, reqId, tickType, value):
        pass


class FakeIB:
    def __init__(self, *, ticks=(), errors=(), market_data_type=1):
        self.wrapper = _Wrapper(self)
        self.errorEvent = _Event()
        self._tmap = {}
        self.tickers = self._tmap
        self._ticks = list(ticks)
        self._errors = list(errors)
        self._mdt = market_data_type
        self.calls = []
        self.client = SimpleNamespace(placeOrder=self._forbidden)

    def _forbidden(self, *a, **k):  # pragma: no cover - must never run
        raise AssertionError("placeOrder must never be called by the probe")

    def reqMarketDataType(self, value):
        self.calls.append(("reqMarketDataType", value))

    def qualifyContracts(self, contract):
        contract.conId = 12345
        contract.localSymbol = contract.symbol + ".USD"
        return [contract]

    def reqMktData(self, contract, genericTickList="", snapshot=False, regulatorySnapshot=False):
        self.calls.append(("reqMktData", genericTickList, snapshot))
        ticker = SimpleNamespace(contract=contract, bid=None, ask=None, bidSize=None, askSize=None,
                                 time=None, marketDataType=self._mdt, tickByTicks=[], rtTime=None)
        self._tmap[1] = ticker
        return ticker

    def reqTickByTickData(self, contract, tickType, numberOfTicks=0, ignoreSize=False):
        self.calls.append(("reqTickByTickData", tickType))
        return self._tmap[1]

    def cancelTickByTickData(self, contract, tickType):
        self.calls.append(("cancelTickByTickData", tickType))

    def cancelMktData(self, contract):
        self.calls.append(("cancelMktData",))

    def sleep(self, seconds):
        for code, msg in self._errors:
            self.errorEvent.emit(1, code, msg, None)
        for t in self._ticks:
            self.wrapper.lastTime = datetime(2026, 12, 5, 15, 0, 2, tzinfo=timezone.utc)
            self.wrapper.tickByTickBidAsk(1, t, 100.0, 100.5, 1.0, 2.0, None)


def _spec(**kw):
    base = dict(family="CRYPTO", label="BTC", contract={"secType": "CRYPTO", "symbol": "BTC",
                                                         "exchange": "PAXOS", "currency": "USD"},
                session_expected_open=True)
    base.update(kw)
    return ProbeSpec(**base)


def test_raw_callback_time_is_kept_separately_from_wrapper_time():
    ib = FakeIB(ticks=[1765000000])
    (record,) = run_probe(ib, [_spec()], seconds=0.01)
    tick = record["tick_by_tick"][0]
    assert tick["raw_callback_time_epoch"] == 1765000000
    assert tick["wrapper_stored_time"] == "2026-12-05T15:00:02+00:00"
    assert "local_receipt_utc" in tick
    assert record["classification"] == "TICKS_RECEIVED"
    assert record["contract"]["conId"] == 12345
    assert record["market_data_type"] == 1
    assert "exchange_time" not in str(record).lower()
    assert ("reqMarketDataType", 1) in ib.calls
    assert ("reqTickByTickData", "BidAsk") in ib.calls
    assert ("cancelTickByTickData", "BidAsk") in ib.calls


def test_raw_ticks_survive_real_ib_insync_shapes():
    """Real ib_insync: ``ib.tickers`` is a method and the map is ``wrapper.reqId2Ticker``."""
    ib = FakeIB(ticks=[1765000001, 1765000002])
    tickers_map = ib._tmap
    ib.wrapper.reqId2Ticker = tickers_map
    ib.tickers = lambda: list(tickers_map.values())  # method, like ib_insync.IB.tickers
    (record,) = run_probe(ib, [_spec()], seconds=0.01)
    assert [t["raw_callback_time_epoch"] for t in record["tick_by_tick"]] == [1765000001, 1765000002]
    assert record["tick_by_tick"][0]["wrapper_stored_time"] == "2026-12-05T15:00:02+00:00"
    assert record["classification"] == "TICKS_RECEIVED"


def test_max_ticks_bounds_the_sample():
    ib = FakeIB(ticks=list(range(1765000000, 1765000010)))
    (record,) = run_probe(ib, [_spec()], seconds=0.01, max_ticks=3)
    assert len(record["tick_by_tick"]) == 3
    assert record["ticks_seen_total"] == 10


def test_permission_error_is_classified():
    ib = FakeIB(errors=[(354, "Requested market data is not subscribed")])
    (record,) = run_probe(ib, [_spec()], seconds=0.01)
    assert record["classification"] == "NO_PERMISSION"
    assert record["errors"][0]["code"] == 354


def test_delayed_data_is_never_live():
    ib = FakeIB(ticks=[1765000000], market_data_type=3)
    (record,) = run_probe(ib, [_spec()], seconds=0.01)
    assert record["live_data_evidence"] is False


def test_no_ticks_with_open_session_vs_closed_session():
    assert classify(error_codes=[], ticks=0, session_expected_open=True) == "NO_TICKS_IN_SAMPLE"
    assert classify(error_codes=[], ticks=0, session_expected_open=False) == "SESSION_CLOSED"
    assert classify(error_codes=[10197], ticks=0, session_expected_open=True) == "CHANNEL_UNAVAILABLE"

