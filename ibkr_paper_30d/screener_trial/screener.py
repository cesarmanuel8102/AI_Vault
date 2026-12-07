"""Frozen deterministic screener for the Day1 shadow trial.

The ranking is a pure function of the protocol parameters and the market-data
inputs observed through the shadow toolbox. Its SHA256 captures the exact inputs
so the mechanical reference (arm C) can be reproduced from the same ranking.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any

from ibkr_paper_30d.autonomous_research import ResearchRequest, ResearchResult, ResearchTool


@dataclass(frozen=True)
class Ranking:
    entries: list[dict[str, Any]]
    inputs: list[dict[str, Any]]
    coverage: str
    cutoff_utc: datetime
    sha256: str


def _sha256_inputs(inputs: list[dict[str, Any]]) -> str:
    return hashlib.sha256(
        json.dumps(inputs, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _score(return_pct: Decimal, spread_bps: Decimal) -> Decimal:
    return return_pct - spread_bps / Decimal("10000")


def _req(tool: ResearchTool, request_id: str, args: dict[str, Any]) -> ResearchRequest:
    return ResearchRequest(request_id=request_id, tool=tool, arguments=args, purpose="screener_v1")


def _call(toolbox: Any, request: ResearchRequest, bundle: dict[str, Any] | None) -> ResearchResult:
    return toolbox.execute_with_history(request, bundle, [])


def _quote(toolbox: Any, symbol: str, sec_type: str, exchange: str, request_id: str, bundle: dict[str, Any] | None) -> dict[str, Any]:
    req = _req(ResearchTool.QUOTE, request_id, {"symbol": symbol, "sec_type": sec_type, "exchange": exchange})
    result = _call(toolbox, req, bundle)
    if not result.success:
        return {}
    data = result.data or {}
    return {
        "bid": data.get("bid"),
        "ask": data.get("ask"),
        "close": data.get("close") or data.get("previousClose"),
    }


def _spread_bps(bid, ask) -> Decimal | None:
    try:
        b, a = Decimal(str(bid)), Decimal(str(ask))
    except Exception:
        return None
    if b <= 0 or a <= 0:
        return None
    mid = (b + a) / Decimal("2")
    spread = a - b
    return (spread / mid) * Decimal("10000")


def _return_pct(price, close) -> Decimal | None:
    try:
        p, c = Decimal(str(price)), Decimal(str(close))
    except Exception:
        return None
    if c <= 0:
        return None
    return ((p - c) / c) * Decimal("100")


def build_ranking(toolbox: Any, protocol: dict[str, Any], sleeve_eligible: dict[str, bool],
                  *, cutoff_utc: datetime, bundle: dict[str, Any] | None = None) -> Ranking:
    inputs: list[dict[str, Any]] = []
    entries: list[dict[str, Any]] = []
    coverage = protocol["screener"]["coverage_note"]

    if sleeve_eligible.get("regular"):
        screener_cfg = protocol["screener"]["regular"]
        min_price = Decimal(screener_cfg["min_price"])
        max_spread_bps = Decimal(screener_cfg["max_spread_bps"])
        top_stk = int(screener_cfg.get("quoted_stk", 25))
        top_etf = int(screener_cfg.get("quoted_etf", 15))

        for name, cfg in (("STK", screener_cfg["scanner"]), ("ETF", screener_cfg.get("etf_scanner", screener_cfg["scanner"]))):
            req = _req(ResearchTool.MARKET_SCANNER, f"scan_{name.lower()}", dict(cfg))
            inputs.append({"request_id": req.request_id, "tool": req.tool.value, "arguments": req.arguments})
            result = _call(toolbox, req, bundle)
            scan_rows = (result.data or {}).get("scan") or []
            group_entries: list[dict[str, Any]] = []
            for row in scan_rows:
                symbol = row.get("symbol")
                sec_type = row.get("secType") or "STK"
                stock_type = (row.get("stockType") or "").upper()
                is_etf = stock_type == "ETF"
                is_corp = stock_type == "CORP"
                if name == "STK" and not is_corp:
                    continue
                if name == "ETF" and not is_etf:
                    continue
                price = row.get("price")
                close = row.get("close") or row.get("previousClose")
                try:
                    if price is None or Decimal(str(price)) < min_price:
                        continue
                except Exception:
                    continue
                quote = _quote(toolbox, symbol, sec_type, row.get("exchange") or "SMART", f"quote_{symbol}", bundle)
                spread = _spread_bps(quote.get("bid"), quote.get("ask"))
                # Fallback to the scanner-reported spread if a live quote is unavailable.
                if spread is None and row.get("spread") is not None:
                    try:
                        spread = Decimal(str(row["spread"])) / Decimal(str(price)) * Decimal("10000")
                    except Exception:
                        spread = None
                ret = _return_pct(price, close)
                if spread is None or spread > max_spread_bps or ret is None:
                    continue
                inputs.append({"request_id": f"quote_{symbol}", "symbol": symbol, "quote": quote})
                group_entries.append({
                    "symbol": symbol,
                    "sec_type": sec_type,
                    "exchange": row.get("exchange") or "SMART",
                    "direction": "LONG",
                    "score": float(_score(ret, spread)),
                    "return_bps": float(ret * 100),
                    "spread_bps": float(spread),
                    "price": float(Decimal(str(price))),
                    "is_etf": is_etf,
                    "is_direct": True,
                })
            group_entries.sort(key=lambda e: (-e["score"], e["spread_bps"], e["symbol"]))
            limit = top_etf if name == "ETF" else top_stk
            entries.extend(group_entries[:limit])

    if sleeve_eligible.get("continuous"):
        cfg = protocol["screener"]["continuous"]
        cap = (bundle or {}).get("product_capability_snapshot") or {}
        eligible = _continuous_eligible_symbols(cap, set(cfg.get("excluded", [])))
        max_spread_bps = Decimal(cfg["max_spread_bps"])
        max_contracts = int(cfg.get("max_contracts", 8))
        for symbol in sorted(eligible)[:max_contracts]:
            quote = _quote(toolbox, symbol, "CRYPTO", "PAXOS", f"quote_crypto_{symbol}", bundle)
            spread = _spread_bps(quote.get("bid"), quote.get("ask"))
            if spread is None or spread > max_spread_bps:
                continue
            # Return basis: mid vs close of completed 1h bar 24h earlier. For the
            # ranking we approximate with quote.ask vs quote.close.
            close = quote.get("close")
            ret = _return_pct(quote.get("ask"), close) if quote.get("ask") else None
            if ret is None:
                continue
            inputs.append({"request_id": f"quote_crypto_{symbol}", "symbol": symbol, "quote": quote})
            entries.append({
                "symbol": symbol,
                "sec_type": "CRYPTO",
                "exchange": "PAXOS",
                "direction": "LONG",
                "score": float(_score(ret, spread)),
                "return_bps": float(ret * 100),
                "spread_bps": float(spread),
                "price": float(quote.get("ask")),
                "is_etf": False,
                "is_direct": True,
            })

    entries.sort(key=lambda e: (-e["score"], e["spread_bps"], e["symbol"]))
    return Ranking(
        entries=entries,
        inputs=inputs,
        coverage=coverage,
        cutoff_utc=cutoff_utc,
        sha256=_sha256_inputs(inputs),
    )


def _continuous_eligible_symbols(cap: dict[str, Any], excluded: set[str]) -> set[str]:
    eligible_families: set[str] = set()
    executable = set(cap.get("executable_family_sha256") or ())
    for fam in cap.get("families") or ():
        fsha = fam.get("family_sha256")
        if (fsha in executable and fam.get("status") == "FULL_LIFECYCLE_VERIFIED"
                and fam.get("executable") is True):
            eligible_families.add(fsha)
    sessions = cap.get("authenticated_sessions") or {}
    symbols: set[str] = set()
    for fsha in eligible_families:
        ev = sessions.get(fsha) or {}
        if (ev.get("authenticated") is True and ev.get("tradable_now") is True
                and "CONTINUOUS_SLEEVE" in (ev.get("eligible_sleeves") or [])):
            for fam in cap.get("families") or ():
                if fam.get("family_sha256") == fsha:
                    for sym in fam.get("symbols") or ():
                        if sym.upper() not in excluded:
                            symbols.add(sym.upper())
    return symbols
