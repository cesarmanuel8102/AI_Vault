"""Tests for the frozen deterministic screener and mechanical reference (Task 6)."""
from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pytest

from ibkr_paper_30d.autonomous_research import ResearchRequest, ResearchResult, ResearchTool
from ibkr_paper_30d.screener_trial.mechanical import mechanical_entries
from ibkr_paper_30d.screener_trial.protocol import build_protocol
from ibkr_paper_30d.screener_trial.screener import Ranking, build_ranking


def _screener_path(tmp_path, body="def build_ranking():\n    return 1\n"):
    p = tmp_path / "screener.py"
    p.write_text(body, encoding="utf-8")
    return p


class FakeToolbox:
    def __init__(self, scan_rows, quotes):
        self.calls = []
        self.scan_rows = scan_rows
        self.quotes = quotes
        self.stamp = datetime.now(timezone.utc)

    def execute_with_history(self, request, bundle, history):
        self.calls.append(request)
        if request.tool == ResearchTool.MARKET_SCANNER:
            group = request.arguments["stock_type_filter"]
            rows = [{"rank": i, "contract": {"conId": i+1, "symbol": row["symbol"], "secType": "STK",
                      "currency": "USD", "exchange": "SMART"}} for i,row in enumerate(self.scan_rows)
                      if row.get("stockType") == group]
            return ResearchResult(request_id=request.request_id, tool=request.tool, success=True,
                                  data={"scan": dict(request.arguments), "results": rows})
        contract = dict(request.arguments.get("contract") or {})
        contract.setdefault("conId", 12345)
        if request.tool == ResearchTool.QUOTE:
            q = self.quotes.get(contract["symbol"], {})
            return ResearchResult(request_id=request.request_id, tool=request.tool, success=bool(q),
                data={**q, "contract": contract, "market_data_type": 1,
                      "captured_at_utc": self.stamp.isoformat()})
        if request.tool == ResearchTool.HISTORICAL_BARS:
            return ResearchResult(request_id=request.request_id, tool=request.tool, success=True,
                data={"contract": contract, "whatToShow": "AGGTRADES",
                      "bars": [{"date": (self.stamp-timedelta(hours=25)).isoformat(),
                                "close": self.quotes[contract["symbol"]]["close"]}]})
        return ResearchResult(request_id=request.request_id, tool=request.tool, success=False,
                              error="unsupported")


def _regular_protocol(tmp_path):
    return build_protocol(screener_path=_screener_path(tmp_path))


def test_regular_screener_filters_score_and_takes_top_25_stk(tmp_path):
    # 30 corporate stocks; all pass price, spread varies
    rows = [{"symbol": f"S{i:02d}", "secType": "STK", "stockType": "CORP", "price": 10.0 + i,
             "close": 10.0 + i - 0.5, "spread": 0.01 + (i % 5) * 0.002} for i in range(30)]
    quotes = {r["symbol"]: {"bid": r["price"] - r["spread"] / 2, "ask": r["price"] + r["spread"] / 2,
                            "close": r["close"]} for r in rows}
    toolbox = FakeToolbox(rows, quotes)
    protocol = _regular_protocol(tmp_path)
    ranking = build_ranking(toolbox, protocol, {"regular": True}, cutoff_utc=datetime.now(timezone.utc))
    assert isinstance(ranking, Ranking)
    assert len(ranking.entries) == 25
    assert ranking.entries[0]["symbol"] == "S00"  # highest score: low spread
    # score = return - spread; S00 return ~5 %, spread ~0.1 % => score ~0.049
    assert ranking.entries[0]["score"] > 0
    assert ranking.coverage == "PARTIAL_25_STK_15_ETF_OF_MANDATE_50_PLUS_ETFS"
    assert len(toolbox.calls) <= 60
    replay = FakeToolbox(rows, quotes)
    replay.stamp = toolbox.stamp
    assert ranking.sha256 == build_ranking(replay, protocol, {"regular": True}, cutoff_utc=ranking.cutoff_utc).sha256
    assert len([r for r in toolbox.calls if r.tool == ResearchTool.QUOTE]) == 25


def test_price_and_spread_filters_remove_candidates(tmp_path):
    rows = [
        {"symbol": "LOW", "secType": "STK", "stockType": "CORP", "price": 4.0, "close": 4.0, "spread": 0.01},
        {"symbol": "WIDE", "secType": "STK", "stockType": "CORP", "price": 10.0, "close": 10.0, "spread": 0.5},
        {"symbol": "OK", "secType": "STK", "stockType": "CORP", "price": 10.0, "close": 10.0, "spread": 0.01},
    ]
    quotes = {r["symbol"]: {"bid": r["price"] - r["spread"] / 2, "ask": r["price"] + r["spread"] / 2, "close": r["close"]} for r in rows}
    ranking = build_ranking(FakeToolbox(rows, quotes), _regular_protocol(tmp_path), {"regular": True},
                            cutoff_utc=datetime.now(timezone.utc))
    syms = [e["symbol"] for e in ranking.entries]
    assert "LOW" not in syms
    assert "WIDE" not in syms
    assert "OK" in syms


def test_etf_rows_are_handled(tmp_path):
    rows = [{"symbol": "SPY", "secType": "STK", "stockType": "ETF", "price": 400.0, "close": 399.0, "spread": 0.02}]
    quotes = {"SPY": {"bid": 399.99, "ask": 400.01, "close": 399.0}}
    ranking = build_ranking(FakeToolbox(rows, quotes), _regular_protocol(tmp_path), {"regular": True},
                            cutoff_utc=datetime.now(timezone.utc))
    assert any(e["symbol"] == "SPY" and e["is_etf"] for e in ranking.entries)


def test_continuous_crypto_excludes_doge(tmp_path):
    rows = [
        {"symbol": "BTC", "secType": "CRYPTO", "exchange": "PAXOS", "price": 43000.0, "close": 42500.0, "spread": 0.001},
        {"symbol": "DOGE", "secType": "CRYPTO", "exchange": "PAXOS", "price": 0.1, "close": 0.1, "spread": 0.001},
    ]
    quotes = {r["symbol"]: {"bid": r["price"] * 0.9995, "ask": r["price"] * 1.0005, "close": r["close"]} for r in rows}
    bundle = {"product_capability_snapshot": {
        "families": [{"family_sha256": "x", "status": "FULL_LIFECYCLE_VERIFIED", "executable": True,
                      "symbols": ["BTC", "DOGE"], "family": {"security_type": "CRYPTO", "venue_or_routing": "PAXOS"}}],
        "executable_family_sha256": ["x"],
        "authenticated_sessions": {"x": {"authenticated": True, "tradable_now": True,
                                          "eligible_sleeves": ["CONTINUOUS_SLEEVE"]}}
    }}
    ranking = build_ranking(FakeToolbox(rows, quotes), _regular_protocol(tmp_path), {"continuous": True},
                            cutoff_utc=datetime.now(timezone.utc), bundle=bundle)
    syms = [e["symbol"] for e in ranking.entries]
    assert "BTC" in syms
    assert "DOGE" not in syms


def test_mechanical_picks_top_3_direct_with_nonnegative_score(tmp_path):
    entries = [
        {"symbol": "A", "sec_type": "STK", "direction": "LONG", "score": 0.05, "is_direct": True},
        {"symbol": "B", "sec_type": "STK", "direction": "LONG", "score": 0.04, "is_direct": True},
        {"symbol": "C", "sec_type": "STK", "direction": "LONG", "score": 0.03, "is_direct": True},
        {"symbol": "D", "sec_type": "STK", "direction": "LONG", "score": -0.01, "is_direct": True},
        {"symbol": "OPT", "sec_type": "OPT", "direction": "LONG", "score": 0.06, "is_direct": False},
    ]
    protocol = _regular_protocol(tmp_path)
    mech = mechanical_entries(entries, protocol)
    assert [e["symbol"] for e in mech] == ["A", "B", "C"]
