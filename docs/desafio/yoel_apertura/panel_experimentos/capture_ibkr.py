"""Bounded market-data capture. Default action is offline inspection, never capture."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import time
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

CONTRACT_FIELDS = {"secType", "symbol", "exchange", "currency", "conId", "primaryExchange",
                   "lastTradeDateOrContractMonth", "strike", "right", "multiplier", "tradingClass"}
GREEKS = ("impliedVol", "delta", "optPrice", "pvDividend", "gamma", "vega", "theta", "undPrice", "tickAttrib")


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def clean(value):
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(item) for item in value]
    return value


def source_utc(value):
    return value.astimezone(timezone.utc).isoformat() if isinstance(value, datetime) and value.tzinfo else None


def normalize_bars(bars, symbol, bar_size, received):
    rows, seen, issues = [], set(), set()
    for index, bar in enumerate(bars):
        raw = clean(bar.date)
        if raw in seen:
            issues.add("duplicate_timestamp")
        seen.add(raw)
        timestamp = source_utc(bar.date)
        if isinstance(bar.date, datetime) and timestamp is None:
            issues.add("timestamp_without_timezone")
        values = {key: clean(getattr(bar, key, None)) for key in
                  ("open", "high", "low", "close", "volume", "average", "barCount")}
        prices = [values[key] for key in ("open", "high", "low", "close")]
        if any(value is None for value in prices):
            issues.add("missing_price")
        elif not (values["low"] <= min(values["open"], values["close"]) <=
                  max(values["open"], values["close"]) <= values["high"]):
            issues.add("invalid_ohlc")
        if values["volume"] is None or values["volume"] < 0:
            issues.add("invalid_volume")
        rows.append({"symbol": symbol, "bar_size": bar_size, "source_timestamp_raw": raw,
            "timestamp_utc": timestamp, "received_at_utc": received, **values,
            "volume_units": "UNKNOWN", "timestamp_start_or_end": "UNKNOWN",
            "forming_status": "UNKNOWN", "finality": "UNKNOWN", "is_last_returned": index == len(bars) - 1})
    return rows, sorted(issues)


def normalize_quote(ticker, contract, received):
    record = {"contract": contract, "received_at_utc": received,
        "ticker_time_raw": clean(getattr(ticker, "time", None)),
        "ticker_time_utc": source_utc(getattr(ticker, "time", None)),
        "ticker_time_semantics": "IB_INSYNC_TICKER_TIME_NOT_CERTIFIED_EXCHANGE_TIMESTAMP",
        "exchange_timestamp": None, "exchange_freshness": "UNKNOWN",
        "market_data_type_observed": getattr(ticker, "marketDataType", None),
        "record_kind": "POLLED_SNAPSHOT_NOT_COMPLETE_TICK_ARCHIVE"}
    record.update({key: clean(getattr(ticker, key, None)) for key in
                   ("bid", "ask", "bidSize", "askSize", "last", "lastSize", "volume")})
    for name in ("bidGreeks", "askGreeks", "lastGreeks", "modelGreeks"):
        greek = getattr(ticker, name, None)
        record[name] = {key: clean(getattr(greek, key, None)) for key in GREEKS} if greek is not None else None
    bid, ask = record["bid"], record["ask"]
    record["quote_valid"] = bid is not None and ask is not None and 0 < bid <= ask
    return record


def validate_config(config):
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    symbols, contracts = config["symbols"], config["contracts"]
    require(1 <= len(symbols) <= 6 and len(set(symbols)) == len(symbols), "require 1..6 unique symbols")
    require(all(re.fullmatch(r"[A-Z][A-Z0-9.-]{0,14}", s) for s in symbols), "invalid symbol")
    require(1 <= config["port"] <= 65535 and config["client_id"] >= 0, "invalid port or client_id")
    require(1 <= config["quote_seconds"] <= 60, "quote_seconds must be 1..60")
    require(1 <= config["max_seconds"] <= 1800, "max_seconds must be 1..1800")
    require(config["market_data_type"] in (1, 2, 3, 4), "invalid market data type")
    require(len(contracts) <= 16, "at most 16 exact option contracts")
    identities = set()
    for contract in contracts:
        require(set(contract) <= CONTRACT_FIELDS and contract.get("secType") == "OPT", "exact OPT fields required")
        require(contract.get("symbol") and contract.get("exchange") and contract.get("currency"), "contract identity incomplete")
        if not contract.get("conId"):
            require(re.fullmatch(r"\d{8}", contract.get("lastTradeDateOrContractMonth", "")) is not None,
                    "exact option expiration required")
            require(contract.get("right") in ("C", "P") and isinstance(contract.get("strike"), (int, float))
                    and math.isfinite(contract["strike"]) and contract["strike"] > 0, "invalid option right or strike")
        identity = json.dumps(contract, sort_keys=True)
        require(identity not in identities, "duplicate option contract")
        identities.add(identity)
    return config


def real_factory():
    # Import only for explicit capture. The already working Windows installation can be reused.
    from ib_insync import IB, Contract
    return IB(), Contract


def capture(config, factory=real_factory):
    validate_config(config)
    output = Path(config["output"])
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"schema": "YOEL_IBKR_DATA_CAPTURE_V1", "started_at_utc": utc_now(),
        "status": "FAILED", "historical_rows": 0, "quote_snapshots": 0, "requests": [],
        "errors": [], "quality_issues": [], "ib_events": [], "contracts_qualified": [],
        "bar_finality": "UNKNOWN", "volume_units": "UNKNOWN", "corporate_action_adjustment": "UNKNOWN",
        "historical_timestamp_start_or_end": "UNKNOWN", "quote_exchange_freshness": "UNKNOWN",
        "config": {key: str(value) if isinstance(value, Path) else value for key, value in config.items()}}
    ib, subscriptions, deadline = None, [], time.monotonic() + config["max_seconds"]

    def remaining():
        seconds = deadline - time.monotonic()
        if seconds <= 0:
            raise TimeoutError("capture wall-time budget exhausted")
        return seconds

    def error_event(req_id, code, message, contract=None):
        manifest["ib_events"].append({"received_at_utc": utc_now(), "req_id": req_id,
                                      "code": code, "message": str(message)})
        if code not in (2104, 2106, 2107, 2108, 2158):
            manifest["errors"].append({"phase": "IBKR_event", "req_id": req_id,
                                       "code": code, "error": str(message)})

    def write_history(stem, rows):
        with (output / (stem + ".jsonl")).open("x", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(clean(row), allow_nan=False) + "\n")
        if rows:
            with (output / (stem + ".csv")).open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)

    try:
        ib, make_contract = factory()
        ib.RequestTimeout = min(10, remaining())
        if getattr(ib, "errorEvent", None) is not None:
            ib.errorEvent += error_event
        ib.connect(config["host"], config["port"], clientId=config["client_id"],
                   readonly=True, timeout=min(10, remaining()))
        manifest["server_version"] = ib.client.serverVersion()
        series = [("5 D", "1 min", "1min_5D")]
        if config["warmup"]:
            series += [("1 Y", "1 hour", "1hour_1Y"), ("1 Y", "1 day", "1day_1Y")]
        for symbol in config["symbols"]:
            ib.RequestTimeout = min(10, remaining())
            qualified = ib.qualifyContracts(make_contract(secType="STK", symbol=symbol, exchange="SMART", currency="USD"))
            if len(qualified) != 1:
                manifest["errors"].append({"symbol": symbol, "error": "contract not uniquely qualified"})
                continue
            contract = qualified[0]
            manifest["contracts_qualified"].append({"symbol": symbol, "conId": contract.conId, "secType": "STK"})
            for duration, bar_size, suffix in series:
                request = {"symbol": symbol, "conId": contract.conId, "durationStr": duration,
                           "barSizeSetting": bar_size, "whatToShow": "TRADES", "useRTH": False,
                           "formatDate": 2, "endDateTime": "", "requested_at_utc": utc_now()}
                manifest["requests"].append(request)
                bars = ib.reqHistoricalData(contract, endDateTime="", durationStr=duration,
                    barSizeSetting=bar_size, whatToShow="TRADES", useRTH=False, formatDate=2,
                    timeout=min(60, remaining()))
                rows, issues = normalize_bars(bars, symbol, bar_size, utc_now())
                if not rows:
                    issues.append("empty_response")
                manifest["quality_issues"] += [{"symbol": symbol, "series": suffix, "issue": item} for item in issues]
                write_history(symbol + "_" + suffix, rows)
                manifest["historical_rows"] += len(rows)
        if config["contracts"]:
            ib.reqMarketDataType(config["market_data_type"])
            tickers = []
            for exact in config["contracts"]:
                ib.RequestTimeout = min(10, remaining())
                qualified = ib.qualifyContracts(make_contract(**exact))
                if len(qualified) != 1:
                    manifest["errors"].append({"contract": exact, "error": "option not uniquely qualified"})
                    continue
                contract = qualified[0]
                identity = {key: clean(getattr(contract, key, None)) for key in CONTRACT_FIELDS}
                manifest["contracts_qualified"].append(identity)
                subscriptions.append(contract)
                tickers.append((ib.reqMktData(contract), identity))
            with (output / "option_snapshots.jsonl").open("x", encoding="utf-8") as stream:
                for _ in range(config["quote_seconds"] if tickers else 0):
                    ib.sleep(min(1, remaining()))
                    for ticker, identity in tickers:
                        row = normalize_quote(ticker, identity, utc_now())
                        stream.write(json.dumps(clean(row), allow_nan=False) + "\n")
                        manifest["quote_snapshots"] += 1
                        if not row["quote_valid"]:
                            manifest["quality_issues"].append({"contract": identity, "issue": "invalid_snapshot_quote"})
                    stream.flush()
    except Exception as exc:
        manifest["errors"].append({"type": type(exc).__name__, "error": str(exc)})
    finally:
        if ib is not None:
            for contract in subscriptions:
                try:
                    ib.cancelMktData(contract)
                except Exception as exc:
                    manifest["errors"].append({"phase": "cancel", "error": str(exc)})
            try:
                ib.disconnect()
            except Exception as exc:
                manifest["errors"].append({"phase": "disconnect", "error": str(exc)})
        has_data = manifest["historical_rows"] + manifest["quote_snapshots"] > 0
        manifest["status"] = ("PARTIAL" if manifest["errors"] or manifest["quality_issues"] else "CAPTURED") if has_data else "FAILED"
        manifest["finished_at_utc"] = utc_now()
        manifest["code_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        manifest["files_sha256"] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in output.iterdir() if path.is_file()}
        (output / "manifest.json").write_text(json.dumps(clean(manifest), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inspect", "capture"), nargs="?", default="inspect")
    parser.add_argument("--symbols", nargs="+", default=["QQQ"])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4002)
    parser.add_argument("--client-id", type=int, default=19863)
    parser.add_argument("--warmup", action="store_true")
    parser.add_argument("--contracts", type=Path)
    parser.add_argument("--quote-seconds", type=int, default=60)
    parser.add_argument("--max-seconds", type=int, default=600)
    parser.add_argument("--market-data-type", type=int, choices=(1, 2, 3, 4), default=1)
    parser.add_argument("--output", type=Path)
    args = vars(parser.parse_args())
    action, contract_path = args.pop("action"), args.pop("contracts")
    args["contracts"] = json.loads(contract_path.read_text(encoding="utf-8-sig"))["contracts"] if contract_path else []
    args["output"] = args["output"] or Path("ibkr_capture_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    validate_config(args)
    if action == "inspect":
        print(json.dumps({"status": "OFFLINE_INSPECTION_ONLY", "network_calls": 0,
            "note": "Exact option expirations are not rolled forward automatically; review before capture.",
            "config": {k: str(v) if isinstance(v, Path) else v for k, v in args.items()}}, indent=2))
        return 0
    result = capture(args)
    print(json.dumps({"status": result["status"], "historical_rows": result["historical_rows"],
                      "quote_snapshots": result["quote_snapshots"], "output": str(args["output"])}))
    return 0 if result["status"] == "CAPTURED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
