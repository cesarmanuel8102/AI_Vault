from datetime import datetime, timezone

import pytest
from ibapi.message import OUT

from trial.paper_bidask_probe import BidAskProbeClient, QuoteWire, make_contract
from ibkr_paper_30d.ibkr_readonly_session import ReadOnlyTransportViolation


NOW = datetime(2026, 12, 10, 21, tzinfo=timezone.utc)


def client():
    return BidAskProbeClient(make_contract("BTC"), now=lambda: NOW)


def tick(probe, req=10001, stamp=None, bid=100, ask=101):
    probe.tickByTickBidAsk(req, int(NOW.timestamp()) if stamp is None else stamp, bid, ask, 2, 3, None)


def test_only_realtime_exact_bidask_callback_can_certify_direct_quote():
    probe = client()
    tick(probe)
    assert probe.quotes_captured == []
    probe.marketDataType(10000, 1)
    probe.tickByTickAllLast(10001, 1, int(NOW.timestamp()), 100, 1, None, "", "")
    tick(probe, req=10002)
    tick(probe, stamp=int(NOW.timestamp()) - 6)
    tick(probe, bid=102, ask=100)
    assert probe.quotes_captured == []
    tick(probe)
    assert probe.quotes_captured == [{
        "market_data_type": 1, "source_time_epoch_s": int(NOW.timestamp()),
        "local_receipt_utc": NOW.isoformat(), "bid": "100", "ask": "101",
    }]


def test_wrong_contract_or_delayed_mode_does_not_become_evidence():
    probe = client()
    probe.marketDataType(10000, 1)
    probe.marketDataType(10000, 3)
    tick(probe)
    assert probe.quotes_captured == []
    with pytest.raises(ValueError, match="UNSUPPORTED_DIRECT_CONTRACT"):
        make_contract("NVDA")


def test_socket_guard_allows_handshake_once_and_blocks_order_and_unrelated_reads():
    sent = []
    wire = QuoteWire(sent.append)

    def frame(value):
        return len(value).to_bytes(4, "big") + value

    handshake = b"API\0" + frame(b"v157..176")
    wire.send(handshake)
    with pytest.raises(ReadOnlyTransportViolation):
        wire.send(handshake)
    start = frame(f"{OUT.START_API}\0".encode())
    wire.send(start)
    quote = frame(f"{OUT.REQ_MKT_DATA}\0".encode())
    wire.send(quote)
    for forbidden in (OUT.PLACE_ORDER, OUT.REQ_EXECUTIONS):
        with pytest.raises(ReadOnlyTransportViolation):
            wire.send(frame(f"{forbidden}\0".encode()))
    with pytest.raises(ReadOnlyTransportViolation):
        wire.send(quote + quote)
    assert sent == [handshake, start, quote]
