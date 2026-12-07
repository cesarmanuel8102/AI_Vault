"""Bounded deterministic advisory ranking over captured research results."""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from ibkr_paper_30d.autonomous_research import ResearchRequest, ResearchTool


@dataclass(frozen=True)
class Ranking:
    entries: list[dict[str, Any]]
    inputs: list[dict[str, Any]]
    coverage: str
    cutoff_utc: datetime
    sha256: str


def json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_safe(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def material_sha256(value: Any) -> str:
    return hashlib.sha256(json.dumps(json_safe(value), sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False, default=str).encode("utf-8")).hexdigest()


def _decimal(value: Any) -> Decimal | None:
    try:
        d = Decimal(str(value))
        return d if d.is_finite() else None
    except (ValueError, TypeError, InvalidOperation):
        return None


def _timestamp(value: Any) -> datetime | None:
    try:
        stamp = datetime.fromisoformat(str(value))
        return stamp.astimezone(timezone.utc) if stamp.tzinfo is not None else None
    except (ValueError, TypeError):
        return None


def _score(return_pct: Decimal, spread_bps: Decimal) -> Decimal:
    # Both terms are percentage points: 1 bp = 0.01 percentage point.
    return return_pct - spread_bps / Decimal("100")


def _spread_bps(bid: Any, ask: Any) -> Decimal | None:
    b, a = _decimal(bid), _decimal(ask)
    if b is None or a is None or b <= 0 or a < b:
        return None
    return (a - b) / ((b + a) / 2) * 10000


def _return_pct(price: Any, close: Any) -> Decimal | None:
    p, c = _decimal(price), _decimal(close)
    if p is None or c is None or p <= 0 or c <= 0:
        return None
    return (p - c) / c * 100


def _conid(contract: dict[str, Any]) -> int | None:
    try:
        cid = int(contract.get("conId") or 0)
        return cid if cid > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _matches(expected: dict[str, Any], observed: dict[str, Any]) -> bool:
    if not isinstance(observed, dict) or not _conid(observed):
        return False
    if _conid(expected) and _conid(expected) != _conid(observed):
        return False
    return all(expected.get(k) and str(expected[k]).upper() == str(observed.get(k) or "").upper()
               for k in ("symbol", "secType", "exchange", "currency"))


def _contract_args(contract: dict[str, Any]) -> dict[str, Any]:
    return {"contract": {k: contract[k] for k in ("symbol", "secType", "exchange", "currency", "conId")
                         if k in contract}}


def build_ranking(toolbox: Any, protocol: dict[str, Any], sleeve_eligible: dict[str, bool],
                  *, cutoff_utc: datetime, bundle: Any = None) -> Ranking:
    if cutoff_utc.tzinfo is None:
        raise ValueError("timezone-aware cutoff required")
    inputs, entries = [], []
    ceiling = int(protocol["ceilings"]["screener_requests_per_pair"])
    max_age = float(protocol["screener"].get("ranking_receipt_max_age_s", 120))

    def call(tool: ResearchTool, args: dict[str, Any]) -> dict[str, Any]:
        if len(inputs) >= ceiling:
            raise RuntimeError("SCREENER_REQUEST_CEILING")
        req = ResearchRequest(request_id=f"screen-{len(inputs)+1}", tool=tool,
                              arguments=args, purpose="screener_v2")
        result = toolbox.execute_with_history(req, bundle, [])
        payload = json_safe(result.model_dump(mode="json"))
        inputs.append({"request": req.model_dump(mode="json"), "result": payload,
                       "result_sha256": material_sha256(payload)})
        return payload.get("data", {}) if payload.get("success") is True else {}

    def candidate(contract: dict[str, Any], sleeve: str, etf: bool, cfg: dict[str, Any]) -> None:
        quote = call(ResearchTool.QUOTE, _contract_args(contract))
        observed = quote.get("contract") or {}
        if not _matches(contract, observed) or quote.get("market_data_type") != 1:
            return
        captured = _timestamp(quote.get("captured_at_utc"))
        if captured is None or not 0 <= (cutoff_utc - captured).total_seconds() <= max_age:
            return
        spread = _spread_bps(quote.get("bid"), quote.get("ask"))
        if spread is None or spread > Decimal(cfg["max_spread_bps"]):
            return
        bid, ask = _decimal(quote["bid"]), _decimal(quote["ask"])
        mid = (bid + ask) / 2
        price = mid
        if sleeve == "regular":
            if mid < Decimal(cfg["min_price"]):
                return
            last = _decimal(quote.get("last"))
            if last is not None and last > 0:
                price = last
            close = quote.get("close")
        else:
            bars = call(ResearchTool.HISTORICAL_BARS, {
                **_contract_args(observed), "duration": "2 D", "bar_size": "1 hour",
                "what_to_show": "AGGTRADES", "use_rth": False,
            })
            if not _matches(observed, bars.get("contract") or {}) or bars.get("whatToShow") != "AGGTRADES":
                return
            target = cutoff_utc - timedelta(hours=24)
            eligible = []
            for bar in bars.get("bars") or []:
                if not isinstance(bar, dict):
                    continue
                start = _timestamp(bar.get("date"))
                value = _decimal(bar.get("close"))
                if start is not None and value is not None and value > 0:
                    end = start + timedelta(hours=1)
                    if target - timedelta(hours=1) < end <= target:
                        eligible.append((end, value))
            if not eligible:
                return
            latest = max(t for t, _ in eligible)
            values = {v for t, v in eligible if t == latest}
            if len(values) != 1:
                return
            close = values.pop()
        ret = _return_pct(price, close)
        if ret is None:
            return
        entries.append({"symbol": observed["symbol"], "sec_type": observed["secType"],
                        "exchange": observed["exchange"], "contract": observed,
                        "sleeve": sleeve, "direction": "LONG", "score": float(_score(ret, spread)),
                        "return_bps": float(ret * 100), "spread_bps": float(spread),
                        "price": float(price), "is_etf": etf, "is_direct": True,
                        "captured_at_utc": captured.isoformat(),
                        "source_price_time_status": quote.get("source_price_time_status", "UNKNOWN")})

    if sleeve_eligible.get("regular"):
        cfg = protocol["screener"]["regular"]
        for etf, scan, limit in ((False, cfg["scanner"], cfg["quoted_stk"]),
                                 (True, cfg["etf_scanner"], cfg["quoted_etf"])):
            data = call(ResearchTool.MARKET_SCANNER, dict(scan))
            # The production scanner returns results[].contract; the query
            # stockTypeFilter identifies its group. Prices come from QUOTE.
            rows = data.get("results") or []
            seen = set()
            selected = 0
            for row in sorted((r for r in rows if isinstance(r, dict)), key=lambda r: int(r.get("rank", 0))):
                if selected >= int(limit):
                    break
                contract = row.get("contract") or {}
                cid = _conid(contract)
                if (not cid or cid in seen or contract.get("secType") != "STK"
                        or contract.get("currency") != "USD" or not contract.get("symbol")):
                    continue
                seen.add(cid)
                selected += 1
                candidate(contract, "regular", etf, cfg)

    if sleeve_eligible.get("continuous"):
        cfg = protocol["screener"]["continuous"]
        data = bundle.model_dump(mode="json") if hasattr(bundle, "model_dump") else (bundle or {})
        cap = data.get("product_capability_snapshot") or {}
        for symbol in sorted(_continuous_eligible_symbols(cap, set(cfg["excluded"])))[:int(cfg["max_contracts"])]:
            candidate({"symbol": symbol, "secType": "CRYPTO", "exchange": "PAXOS",
                       "currency": "USD"}, "continuous", False, cfg)
    entries.sort(key=lambda e: (-e["score"], e["spread_bps"], e["symbol"], e["contract"]["conId"]))
    unique = {}
    for entry in entries:
        unique.setdefault((entry["sleeve"], entry["contract"]["conId"]), entry)
    entries = list(unique.values())
    coverage = protocol["screener"]["coverage_note"]
    material = {"cutoff_utc": cutoff_utc.isoformat(), "coverage": coverage, "inputs": inputs, "entries": entries}
    return Ranking(entries, inputs, coverage, cutoff_utc, material_sha256(material))


def _continuous_eligible_symbols(cap: dict[str, Any], excluded: set[str]) -> set[str]:
    executable = set(cap.get("executable_family_sha256") or ())
    sessions = cap.get("authenticated_sessions") or {}
    symbols = set()
    for item in cap.get("families") or ():
        family = item.get("family") or {}
        fsha = item.get("family_sha256")
        session = sessions.get(fsha) or {}
        if (fsha not in executable or item.get("status") != "FULL_LIFECYCLE_VERIFIED"
                or item.get("executable") is not True or family.get("security_type") != "CRYPTO"
                or family.get("venue_or_routing") != "PAXOS" or session.get("authenticated") is not True
                or session.get("tradable_now") is not True
                or "CONTINUOUS_SLEEVE" not in (session.get("eligible_sleeves") or [])):
            continue
        # A certified family is not an explicit instrument inventory.
        symbols.update(str(sym).upper() for sym in item.get("symbols") or []
                       if str(sym).upper() not in excluded)
    return symbols
