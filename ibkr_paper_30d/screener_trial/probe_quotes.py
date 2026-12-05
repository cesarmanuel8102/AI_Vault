"""Bounded, read-only quote-timestamp probe for IBKR PAPER (port 4002).

For each contract it records, separately:
- ``raw_callback_time_epoch``: the integer ``time`` argument delivered to
  ``Wrapper.tickByTickBidAsk`` by the API message (ib_insync 0.9.86 discards it
  and stores ``self.lastTime`` instead). It is NOT labelled exchange time; its
  provenance is assessed afterwards.
- ``wrapper_stored_time``: what ib_insync keeps on the tick (local receipt).
- ``local_receipt_utc``: this process' clock when the callback ran.
- ``rt_volume_raw``: raw tick 48 string (last trade, ms epoch) when present.

No order API is used. The connection is opened with ``readonly=True`` and a
dedicated clientId (19950-19959).
"""
from __future__ import annotations

import argparse
import json
import sys
import time as _time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

PERMISSION_CODES = {354, 10089, 10090, 10168, 10186}
CHANNEL_CODES = {10197, 1100, 2103, 2105, 2110}
NOT_FOUND_CODES = {200}
DELAYED_CODES = {10167}
TRIAL_CLIENT_IDS = range(19950, 19960)


def _utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class ProbeSpec:
    family: str
    label: str
    contract: dict[str, Any]
    session_expected_open: bool
    combo_legs: tuple[dict[str, Any], ...] = field(default_factory=tuple)


def classify(*, error_codes: list[int], ticks: int, session_expected_open: bool) -> str:
    codes = set(error_codes)
    if ticks > 0:
        return "TICKS_RECEIVED"
    if codes & PERMISSION_CODES:
        return "NO_PERMISSION"
    if codes & CHANNEL_CODES:
        return "CHANNEL_UNAVAILABLE"
    if codes & NOT_FOUND_CODES:
        return "CONTRACT_NOT_FOUND"
    if not session_expected_open:
        return "SESSION_CLOSED"
    return "NO_TICKS_IN_SAMPLE"


def _build_contract(spec: ProbeSpec):
    from ib_insync import ComboLeg, Contract

    contract = Contract(**spec.contract)
    if spec.combo_legs:
        contract.comboLegs = [ComboLeg(**leg) for leg in spec.combo_legs]
    return contract


def run_probe(ib: Any, specs: list[ProbeSpec], *, seconds: float,
              contract_builder: Callable[[ProbeSpec], Any] | None = None,
              now: Callable[[], datetime] = _now, max_ticks: int = 50) -> list[dict]:
    """Probe each spec sequentially. Returns one JSON-serialisable record per spec."""
    builder = contract_builder or _build_contract
    records: list[dict] = []
    for spec in specs:
        raw_ticks: list[dict] = []
        seen = [0]
        rt_volume: list[dict] = []
        errors: list[dict] = []
        original_tbt = ib.wrapper.tickByTickBidAsk
        original_ts = getattr(ib.wrapper, "tickString", None)

        def tbt(reqId, time, bidPrice, askPrice, bidSize, askSize, attrib, *rest):
            receipt = now()
            seen[0] += 1
            entry = None
            if len(raw_ticks) < max_ticks:
                entry = {
                    "raw_callback_time_epoch": int(time),
                    "wrapper_stored_time": None,
                    "local_receipt_utc": _utc(receipt),
                    "bid": bidPrice, "ask": askPrice, "bid_size": bidSize, "ask_size": askSize,
                }
                raw_ticks.append(entry)
            original_tbt(reqId, time, bidPrice, askPrice, bidSize, askSize, attrib, *rest)
            if entry is not None:
                ticker = getattr(ib.wrapper, "reqId2Ticker", {}).get(reqId)
                tick_list = getattr(ticker, "tickByTicks", None) if ticker is not None else None
                if tick_list:
                    entry["wrapper_stored_time"] = _utc(getattr(tick_list[-1], "time", None))
                elif getattr(ib.wrapper, "lastTime", None) is not None:
                    entry["wrapper_stored_time"] = _utc(ib.wrapper.lastTime)

        def ts(reqId, tickType, value, *rest):
            if original_ts is not None:
                original_ts(reqId, tickType, value, *rest)
            if tickType in (48, 77) and len(rt_volume) < max_ticks:
                rt_volume.append({"tick_type": tickType, "raw": value, "local_receipt_utc": _utc(now())})

        def on_error(reqId, code, message, contract_obj=None, *rest):
            errors.append({"code": int(code), "message": str(message), "local_utc": _utc(now())})

        ib.wrapper.tickByTickBidAsk = tbt
        if original_ts is not None:
            ib.wrapper.tickString = ts
        ib.errorEvent += on_error
        record: dict[str, Any] = {
            "family": spec.family, "label": spec.label, "requested_contract": spec.contract,
            "combo_legs": list(spec.combo_legs), "session_expected_open": spec.session_expected_open,
            "started_utc": _utc(now()), "sample_seconds": seconds,
        }
        contract = None
        ticker = None
        try:
            contract = builder(spec)
            if not spec.combo_legs:
                qualified = ib.qualifyContracts(contract)
                contract = qualified[0] if qualified else contract
            record["contract"] = {
                "conId": getattr(contract, "conId", None), "localSymbol": getattr(contract, "localSymbol", None),
                "secType": getattr(contract, "secType", None), "exchange": getattr(contract, "exchange", None),
            }
            ib.reqMarketDataType(1)
            ticker = ib.reqMktData(contract, "233", False, False)
            if not spec.combo_legs:
                ib.reqTickByTickData(contract, "BidAsk", 0, False)
            ib.sleep(seconds)
        except Exception as exc:  # recorded, never raised past the probe
            record["exception"] = f"{type(exc).__name__}: {exc}"
        finally:
            for cancel, args in (("cancelTickByTickData", (contract, "BidAsk")), ("cancelMktData", (contract,))):
                if contract is not None and not (spec.combo_legs and cancel == "cancelTickByTickData"):
                    try:
                        getattr(ib, cancel)(*args)
                    except Exception as exc:
                        record.setdefault("cancel_errors", []).append(f"{cancel}: {exc}")
            ib.wrapper.tickByTickBidAsk = original_tbt
            if original_ts is not None:
                ib.wrapper.tickString = original_ts
            ib.errorEvent -= on_error
        mdt = getattr(ticker, "marketDataType", None) if ticker is not None else None
        record.update({
            "finished_utc": _utc(now()),
            "market_data_type": mdt,
            "live_data_evidence": mdt == 1 and not any(e["code"] in DELAYED_CODES for e in errors),
            "snapshot": None if ticker is None else {
                "bid": getattr(ticker, "bid", None), "ask": getattr(ticker, "ask", None),
                "bid_size": getattr(ticker, "bidSize", None), "ask_size": getattr(ticker, "askSize", None),
                "ticker_time_local": _utc(getattr(ticker, "time", None)),
                "rtTime": _utc(getattr(ticker, "rtTime", None)) if isinstance(getattr(ticker, "rtTime", None), datetime) else getattr(ticker, "rtTime", None),
            },
            "tick_by_tick": raw_ticks,
            "ticks_seen_total": seen[0],
            "rt_volume": rt_volume,
            "errors": errors,
            "classification": classify(error_codes=[e["code"] for e in errors], ticks=seen[0],
                                       session_expected_open=spec.session_expected_open),
        })
        records.append(record)
    return records


def default_specs(families: set[str], *, regular_open: bool) -> list[ProbeSpec]:
    specs: list[ProbeSpec] = []
    if "crypto" in families:
        for sym in ("BTC", "ETH"):
            specs.append(ProbeSpec("CRYPTO", sym, {"secType": "CRYPTO", "symbol": sym, "exchange": "PAXOS",
                                                    "currency": "USD"}, True))
    if "stk" in families:
        for sym in ("SPY", "AAPL"):
            specs.append(ProbeSpec("STK", sym, {"secType": "STK", "symbol": sym, "exchange": "SMART",
                                                 "currency": "USD"}, regular_open))
    return specs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--families", default="crypto")
    parser.add_argument("--seconds", type=float, default=20.0)
    parser.add_argument("--client-id", type=int, default=19950)
    parser.add_argument("--regular-open", action="store_true")
    parser.add_argument("--max-ticks", type=int, default=50)
    parser.add_argument("--extra-spec", action="append", default=[],
                        help="JSON ProbeSpec (family,label,contract,session_expected_open,combo_legs)")
    args = parser.parse_args(argv)
    if args.client_id not in TRIAL_CLIENT_IDS:
        raise SystemExit("clientId must be in 19950-19959")
    families = {f.strip().lower() for f in args.families.split(",") if f.strip()}
    specs = default_specs(families, regular_open=args.regular_open)
    for raw in args.extra_spec:
        d = json.loads(raw)
        d["combo_legs"] = tuple(d.get("combo_legs", ()))
        specs.append(ProbeSpec(**d))

    from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox

    toolbox = IBKRResearchToolbox(client_id_min=19950, client_id_max=19959, persistent_session=False)
    started = _time.monotonic()
    ib = toolbox._connect_authenticated(client_id=args.client_id, readonly=True)
    try:
        records = run_probe(ib, specs, seconds=args.seconds, max_ticks=args.max_ticks)
    finally:
        ib.disconnect()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as fh:
        for rec in records:
            rec["client_id"] = args.client_id
            rec["ibkr_requests"] = 3 if not rec.get("combo_legs") else 1
            fh.write(json.dumps(rec, default=str, sort_keys=True) + "\n")
    print(json.dumps({"records": len(records), "elapsed_s": round(_time.monotonic() - started, 1),
                      "classifications": [r["classification"] for r in records]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

