"""One bounded PAPER bid/ask source-time diagnostic. No trial dispatch."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ibapi.message import OUT
from ib_insync import IB, Contract

from ibkr_paper_30d.ibkr_readonly import expected_identity_hash
from ibkr_paper_30d.ibkr_readonly_session import (
    ExpectedPaperIdentityStore,
    ReadOnlyMessageGuard,
    ReadOnlyTransportViolation,
)


CONTRACTS = {
    "SPY": (756733, "STK", "SMART"),
    "BTC": (479624278, "CRYPTO", "PAXOS"),
    "ETH": (495759171, "CRYPTO", "PAXOS"),
}
OUTPUT_ROOT = Path(r"D:\AI_VAULT_IBKR_PROTECTED_BACKUPS")
IDENTITY_PATH = Path(r"C:\AI_VAULT_IBKR\Secrets\expected_paper_account_identity_v1.json")
ALLOWED_MESSAGES = frozenset({
    OUT.START_API, OUT.REQ_CONTRACT_DATA, OUT.REQ_CURRENT_TIME,
    OUT.REQ_MARKET_DATA_TYPE, OUT.REQ_MKT_DATA, OUT.CANCEL_MKT_DATA,
    OUT.REQ_TICK_BY_TICK_DATA, OUT.CANCEL_TICK_BY_TICK_DATA,
})
QUOTE_REQUEST = 10000
BIDASK_REQUEST = 10001
MAX_DELAY_S = 5
MAX_TICKS = 100


def make_contract(symbol: str) -> Contract:
    if symbol not in CONTRACTS:
        raise ValueError("UNSUPPORTED_DIRECT_CONTRACT")
    contract = Contract()
    contract.conId, contract.secType, contract.exchange = CONTRACTS[symbol]
    contract.symbol = symbol
    contract.currency = "USD"
    return contract


class QuoteWire:
    """Limit this isolated diagnostic at the socket write boundary."""

    def __init__(self, transport_send):
        self.transport_send = transport_send
        self.handshake_sent = False
        self.message_ids: list[int] = []

    def send(self, frame: bytes) -> None:
        handshake = frame.startswith(b"API\0")
        prefix = frame[4:] if handshake else frame
        payload = prefix[4:]
        if len(prefix) < 5 or len(payload) != int.from_bytes(prefix[:4], "big") or len(payload) > 4096:
            raise ReadOnlyTransportViolation("invalid quote frame length")
        if handshake:
            if self.handshake_sent or not re.fullmatch(rb"v[0-9]+\.\.[0-9]+", payload):
                raise ReadOnlyTransportViolation("unexpected API handshake")
            self.transport_send(frame)
            self.handshake_sent = True
            return
        if not self.handshake_sent or not payload.endswith(b"\0") or len(self.message_ids) >= 12:
            raise ReadOnlyTransportViolation("quote framing or request limit exceeded")
        try:
            message_id = ReadOnlyMessageGuard.validate(payload.decode("utf-8"))
        except UnicodeError as exc:
            raise ReadOnlyTransportViolation("invalid quote frame encoding") from exc
        if message_id not in ALLOWED_MESSAGES or (not self.message_ids) != (message_id == OUT.START_API):
            raise ReadOnlyTransportViolation("message outside direct quote observation scope")
        self.transport_send(frame)
        self.message_ids.append(message_id)


class BidAskProbeClient:
    def __init__(self, contract, *, now=None):
        self.contract = contract
        self.now_utc = now or (lambda: datetime.now(timezone.utc))
        self.market_type = None
        self.quotes_captured: list[dict] = []
        self.quote_request = QUOTE_REQUEST
        self.bidask_request = BIDASK_REQUEST

    def tickByTickAllLast(self, *_args):
        """Last-trade timestamps are not bid/ask evidence."""

    def marketDataType(self, reqId, marketDataType):
        if reqId == self.quote_request:
            self.market_type = marketDataType

    def tickByTickBidAsk(self, reqId, time_value, bidPrice, askPrice, bidSize, askSize, tickAttribBidAsk):
        if reqId != self.bidask_request or self.market_type != 1 or len(self.quotes_captured) >= MAX_TICKS:
            return
        try:
            bid, ask = Decimal(str(bidPrice)), Decimal(str(askPrice))
        except (InvalidOperation, ValueError):
            return
        receipt = self.now_utc()
        if (not bid.is_finite() or not ask.is_finite() or not 0 < bid <= ask
                or not -1 <= receipt.timestamp() - time_value <= MAX_DELAY_S):
            return
        self.quotes_captured.append({
            "market_data_type": 1,
            "source_time_epoch_s": time_value,
            "local_receipt_utc": receipt.isoformat(),
            "bid": str(bid),
            "ask": str(ask),
        })


def observe_paper(symbol: str, expected: str) -> dict:
    if not expected:
        raise ValueError("EXPECTED_PAPER_IDENTITY_REQUIRED")
    contract = make_contract(symbol)
    observer = BidAskProbeClient(contract)
    ib = IB()
    ib.RequestTimeout = 5
    wire = QuoteWire(ib.client.conn.sendMsg)
    ib.client.conn.sendMsg = wire.send
    ib.wrapper.marketDataType = observer.marketDataType
    ib.wrapper.tickByTickBidAsk = observer.tickByTickBidAsk
    codes: set[int] = set()
    ib.errorEvent += lambda request, code, message, matched: codes.add(int(code))
    started = datetime.now(timezone.utc)
    report = {
        "schema": "DAY1_PAPER_DIRECT_BIDASK_DIAGNOSTIC_V1",
        "status": "BLOCK", "symbol": symbol, "contract_id": contract.conId, "route": contract.exchange,
        "host": "127.0.0.1", "port": 4002, "client_id": 19958,
        "started_utc": started.isoformat(), "market_time_source": "IBKR_BIDASK_CALLBACK_EPOCH_SECONDS",
    }
    market = tick_stream = False
    try:
        # Client.connect avoids IB.connect's implicit account/order warm-up.
        ib.client.connect("127.0.0.1", 4002, 19958, timeout=5)
        accounts = ib.managedAccounts()
        if len(accounts) != 1 or not accounts[0].upper().startswith("DU") or expected_identity_hash(accounts[0]) != expected:
            raise RuntimeError("PAPER_IDENTITY_MISMATCH")
        report["paper_identity"] = "PASS"
        details = ib.reqContractDetails(contract)
        if len(details) != 1 or not all(
            getattr(details[0].contract, key) == getattr(contract, key)
            for key in ("conId", "symbol", "secType", "currency")
        ):
            raise RuntimeError("EXACT_CONTRACT_UNVERIFIED")
        broker_clock = ib.reqCurrentTime()
        if broker_clock is None:
            raise RuntimeError("BROKER_CLOCK_UNVERIFIED")

        ib.reqMarketDataType(1)
        quote_ticker = ib.reqMktData(contract)
        market = True
        observer.quote_request = ib.wrapper.ticker2ReqId["mktData"][quote_ticker]
        bidask_ticker = ib.reqTickByTickData(contract, "BidAsk")
        tick_stream = True
        observer.bidask_request = ib.wrapper.ticker2ReqId["BidAsk"][bidask_ticker]
        ib.sleep(8)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        reason = str(exc)
        report["reason_code"] = reason if reason.isascii() and reason.replace("_", "").isalpha() and reason.isupper() else type(exc).__name__
    finally:
        try:
            if ib.client.isReady():
                if tick_stream:
                    ib.cancelTickByTickData(contract, "BidAsk")
                if market:
                    ib.cancelMktData(contract)
        finally:
            ib.client.disconnect()

    distinct_seconds = {row["source_time_epoch_s"] for row in observer.quotes_captured}
    if "reason_code" not in report:
        if observer.market_type == 1 and len(distinct_seconds) >= 2 and not codes.intersection({
            200, 354, 502, 503, 504, 1100, 1300, 10089, 10090, 10167, 10168, 10186, 10197, 10285,
        }):
            report["status"] = "PASS"
        else:
            report["reason_code"] = "INSUFFICIENT_AUTHENTICATED_BIDASK"
    report.update(
        finished_utc=datetime.now(timezone.utc).isoformat(), market_data_type=observer.market_type,
        broker_error_codes=sorted(codes), sent_message_ids=wire.message_ids,
        distinct_source_seconds=len(distinct_seconds), bidask=observer.quotes_captured,
    )
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", required=True, choices=sorted(CONTRACTS))
    args = parser.parse_args(argv)
    expected = ExpectedPaperIdentityStore(IDENTITY_PATH).load_hash()
    report = observe_paper(args.symbol, expected)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = OUTPUT_ROOT / f"day1-v3-paper-bidask-{args.symbol}-{stamp}.json"
    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(json.dumps({**{key: value for key, value in report.items() if key != "bidask"},
                      "qualified_callbacks": len(report["bidask"]), "evidence_path": str(path)}))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
