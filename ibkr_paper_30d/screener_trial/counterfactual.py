"""Pure offline shadow-price evaluation. Never a broker fill or recommendation.

V2 currently supports the common direct-instrument universe only. The
caller supplies immutable recorded or synthetic quote envelopes; no network
or model is required. Synthetic envelopes cannot establish live source proof.
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Any

from .screener import _decimal, _timestamp, _matches, _conid, _spread_bps


def _indeterminate(reason: str) -> dict:
    return {"status":"INDETERMINATE","reason":reason,"gross_usd":None,"estimated_cost_usd":None,
            "net_usd":None,"actual_fill":False,"broker_feasibility":"NOT_EVALUATED"}


def quote_for(contract: dict, quote: dict, at: Any, protocol: dict, *, synthetic: bool) -> tuple[Decimal, Decimal] | None:
    if not isinstance(quote, dict) or not isinstance(contract, dict):
        return None
    if not _conid(contract) or not _matches(contract, quote.get("contract") or {}):
        return None
    if contract.get("secType") not in {"STK","ETF","CRYPTO"} or contract.get("currency") != "USD":
        return None
    if quote.get("market_data_type") != 1 or _spread_bps(quote.get("bid"), quote.get("ask")) is None:
        return None
    captured, source, due = (_timestamp(quote.get("captured_at_utc")),
                             _timestamp(quote.get("source_time_utc")), _timestamp(at))
    if captured is None or source is None or due is None:
        return None
    tolerance = protocol["executable_standard"]["max_verification_delay_s"]
    if not 0 <= (captured-due).total_seconds() <= tolerance:
        return None
    # One-second raw callback granularity is not exchange time.
    if not -1 <= (captured-source).total_seconds() <= tolerance:
        return None
    if synthetic:
        if quote.get("evidence_kind") != "SYNTHETIC_SOURCE_TIME":
            return None
    else:
        # No current live certification pipeline. Do not let a JSON label
        # impersonate authenticated source-time evidence.
        return None
    return _decimal(quote["bid"]), _decimal(quote["ask"])


def _commission(sec_type: str, qty: Decimal, price: Decimal, protocol: dict) -> Decimal:
    fees = protocol["scoring"]["commissions"]
    notional = qty * price
    if sec_type == "CRYPTO":
        cfg = fees["CRYPTO"]
        return max(Decimal(cfg["min"]), notional*Decimal(cfg["pct_of_notional"]))
    cfg = fees["STK"]
    return min(max(Decimal(cfg["min"]), qty*Decimal(cfg["per_share"])),
               notional*Decimal(cfg["max_pct_of_value"]))


def score_case(case: dict, horizon: str, exit_quote: dict | None, protocol: dict, *, synthetic: bool) -> dict:
    if not synthetic:
        return _indeterminate("LIVE_SOURCE_VALIDATION_PENDING")
    contract = case.get("contract") or {}
    kind = contract.get("secType")
    if kind not in {"STK","ETF","CRYPTO"}:
        return _indeterminate("UNSUPPORTED_CONTRACT_FAMILY")
    if case.get("structural_status") != "PASS" or case.get("continuity_status") != "PASS":
        return _indeterminate("HOST_STRUCTURAL_OR_CONTINUITY_UNVERIFIED")
    action = case.get("action")
    direction = case.get("direction")
    if (action,direction) not in {("BUY","LONG"),("SELL","SHORT")}:
        return _indeterminate("ENTRY_ACTION_DIRECTION_MISMATCH")
    entry = quote_for(contract, case.get("entry_quote") or {}, case.get("decision_utc"), protocol, synthetic=True)
    if entry is None:
        return _indeterminate("ENTRY_PRICE_EVIDENCE_UNAVAILABLE")
    price = entry[1] if action == "BUY" else entry[0]
    if case.get("order_type") == "LMT":
        limit = _decimal(case.get("limit_price"))
        if limit is None or limit <= 0:
            return _indeterminate("LIMIT_INVALID")
        if (action=="BUY" and price>limit) or (action=="SELL" and price<limit):
            return {"status":"HYPOTHETICAL_NO_FILL","reason":"LIMIT_INCOMPATIBLE","gross_usd":"0",
                    "estimated_cost_usd":"0","net_usd":"0","actual_fill":False,"broker_feasibility":"NOT_EVALUATED"}
    elif case.get("order_type") != "MKT":
        return _indeterminate("ORDER_TYPE_UNSUPPORTED")
    due = horizon_due(case, horizon)
    if due is None:
        return _indeterminate("HORIZON_UNDECLARED")
    if exit_quote is None:
        return _indeterminate("HORIZON_QUOTE_MISSING")
    exit_prices = quote_for(contract, exit_quote, due, protocol, synthetic=True)
    if exit_prices is None:
        return _indeterminate("EXIT_PRICE_EVIDENCE_UNAVAILABLE")
    exit_price = exit_prices[0] if action == "BUY" else exit_prices[1]
    # Fractional normalized quantity is a research comparator, not an assertion
    # that the account or exchange would accept that quantity.
    qty = Decimal(protocol["scoring"]["normalized_notional_usd"])/price
    gross = qty*(exit_price-price)*(1 if action=="BUY" else -1)
    fees = _commission(kind, qty, price, protocol)+_commission(kind, qty, exit_price, protocol)
    return {"status":"HYPOTHETICAL_PRICE_COMPATIBLE","reason":None,
            "entry_price":str(price),"exit_price":str(exit_price),"normalized_quantity":str(qty),
            "gross_usd":str(gross),"estimated_cost_usd":str(fees),"net_usd":str(gross-fees),
            "actual_fill":False,"broker_feasibility":"NOT_EVALUATED","evidence_kind":"SYNTHETIC"}


def horizon_due(case: dict, horizon: str):
    decision = _timestamp(case.get("decision_utc"))
    if decision is None:
        return None
    hours = {"1h":1,"4h":4,"24h":24}.get(horizon)
    if hours is not None:
        return decision+timedelta(hours=hours)
    if horizon in {"declared","session_close"}:
        due = _timestamp(case.get(horizon+"_utc"))
        return due if due is not None and due > decision else None
    return None
