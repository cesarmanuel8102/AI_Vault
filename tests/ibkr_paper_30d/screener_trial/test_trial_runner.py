"""Smoke test for the pair runner (Task 7)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from ibkr_paper_30d.autonomous_research import (
    AutonomousTradeProposal,
    AutonomousTurn,
    AutonomousTurnMode,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
    TraderDecision,
)
from ibkr_paper_30d.screener_trial.protocol import build_protocol
from ibkr_paper_30d.screener_trial.runner import PairConfig, run_pair
from ibkr_paper_30d.screener_trial.shadow_toolbox import NOT_EVALUATED_CODE
from ibkr_paper_30d.trader_invocation import TraderInputBundle


def _bundle_dict(cycle_id="cycle-0001"):
    return {
        "decision_cycle_id": cycle_id,
        "utc_timestamp": datetime.now(timezone.utc).isoformat(),
        "market_session_state": "REGULAR",
        "reconciliation_receipt": {"status": "PASS"},
        "experiment_subledger_snapshot": {"equity": "1000.00"},
        "broker_account_snapshot": {"buying_power": "1000.00", "paper_account": True},
        "positions_snapshot": [],
        "open_orders_snapshot": [],
        "risk_snapshot": {"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
        "kill_switch_state": "KILL_SWITCH_CLEAR",
        "market_data_snapshot": {"gate_status": "PASS"},
        "candidate_screen_results": [],
        "relevant_previous_immutable_decisions": [],
        "process_policy_version": "AUTONOMOUS_RESEARCH_V1",
        "execution_realism_version": "PAPER_V1",
        "benchmark_state": {},
    }


def _setup_db(tmp_path, cycle_id="cycle-0001"):
    db = tmp_path / "live.sqlite3"
    con = sqlite3.connect(str(db))
    con.executescript(
        "create table trader_input_bundles(bundle_id text primary key, decision_cycle_id text unique, "
        "payload_json text, payload_sha256 text, created_at_utc text not null);"
        "create table state_events(sequence integer primary key, event_type text, payload_json text, created_at_utc text);"
        "create table kill_switch_events(sequence integer primary key, state text, created_at_utc text);"
        "create table trader_results(result_id text primary key, invocation_id text, decision_cycle_id text, accepted int, accepted_cycle_key text, payload_json text, payload_sha256 text, created_at_utc text);"
    )
    d = _bundle_dict(cycle_id)
    con.execute("insert into trader_input_bundles values('b',?,?,?,'t')",
                (cycle_id, json.dumps(d), TraderInputBundle.model_validate(d).sha256))
    con.execute("insert into state_events values(1,'AUTONOMOUS_CYCLE_STARTED','{}',?)", (d["utc_timestamp"],))
    con.execute("insert into trader_results values('r','i','previous-cycle',1,'previous-cycle','{}','sha',?)", (d["utc_timestamp"],))
    con.execute("insert into kill_switch_events values(1,'KILL_SWITCH_CLEAR','t')")
    con.commit(); con.close()
    return db


def _proposal(symbol="NVDA"):
    return AutonomousTradeProposal(
        thesis="t", catalyst="c", symbol=symbol, sec_type="STK", direction="LONG", action="BUY", quantity="1",
        order_type="LMT", limit_price="190.00", expiry=None, strike=None, right=None, legs=[],
        capital_required="190.00", maximum_loss="190.00", loss_is_bounded=True, probability_profit="0.5",
        probability_loss="0.5", expected_gain="10", expected_loss="10", expected_value="0",
        expected_reward_risk="1", expected_holding_period="1 day", entry_condition="e",
        invalidation_condition="i", exit_plan="x", why_now="w", alternatives_considered=["cash"],
        evidence_used=["quote"], disconfirming_evidence=["d"], confidence="0.5")


class SequenceProvider:
    def __init__(self, *, proposal_symbol="NVDA", turns=1):
        self.proposal = _proposal(proposal_symbol)
        self.turns_left = turns
        self.histories = []

    def next_turn(self, request, bundle, history, toolbox_manifest):
        self.histories.append(list(history))
        self.turns_left -= 1
        return AutonomousTurn(
            mode=AutonomousTurnMode.FINAL,
            decision=TraderDecision.PROPOSE_TRADE,
            proposal=self.proposal,
            position_action=None,
            open_order_action=None,
            confidence=Decimal("0.6"),
            reasoning_summary="trial final turn",
        )


class FakeInnerToolbox:
    def __init__(self, scan_rows=None, quotes=None):
        self.calls = []
        self.scan_rows = scan_rows or []
        self.quotes = quotes or {}
        self.workspace = None

    def manifest(self):
        return [{"tool": t.value} for t in ResearchTool]

    def execute_with_history(self, request, bundle, history):
        self.calls.append(request)
        if request.tool is ResearchTool.MARKET_SCANNER:
            return ResearchResult(request_id=request.request_id, tool=request.tool, success=True,
                                  data={"results": [{"rank": i, "contract": {"conId": i+1, "symbol": row["symbol"], "secType": row["secType"], "exchange": "SMART", "currency": "USD"}} for i,row in enumerate(self.scan_rows) if row["stockType"] == request.arguments["stock_type_filter"]]})
        if request.tool is ResearchTool.QUOTE:
            contract = request.arguments.get("contract", {})
            sym = contract.get("symbol", "").upper()
            q = self.quotes.get(sym, {"bid": 189.0, "ask": 190.0, "close": 188.0})
            return ResearchResult(request_id=request.request_id, tool=request.tool, success=True, data={**q, "contract":contract, "market_data_type":1,
                                  "captured_at_utc":bundle.utc_timestamp})
        return ResearchResult(request_id=request.request_id, tool=request.tool, success=False, error="unsupported")

    def validate_proposal(self, proposal, bundle, *, ib=None):
        # Trigger the read-only guard so the runner records broker feasibility as NOT_EVALUATED.
        ib.whatIfOrder(None, None)
        return None  # unreachable


class FakeIB:
    def qualifyContracts(self, contract):
        contract.conId = 123
        return [contract]


def test_run_pair_smoke(tmp_path):
    db = _setup_db(tmp_path, "cycle-smoke-01")
    (tmp_path / "screener.py").write_text("def build_ranking(): pass\n", encoding="utf-8")
    protocol = build_protocol(screener_path=tmp_path / "screener.py")
    # Two STK candidates, one ETF
    scan_rows = [
        {"symbol": "A", "secType": "STK", "stockType": "CORP", "price": 50.0, "close": 49.0, "spread": 0.02},
        {"symbol": "B", "secType": "STK", "stockType": "CORP", "price": 60.0, "close": 59.0, "spread": 0.03},
        {"symbol": "SPY", "secType": "STK", "stockType": "ETF", "price": 400.0, "close": 399.0, "spread": 0.04},
    ]
    quotes = {
        "A": {"bid": 49.99, "ask": 50.01, "close": 49.0},
        "B": {"bid": 59.98, "ask": 60.02, "close": 59.0},
        "SPY": {"bid": 399.98, "ask": 400.02, "close": 399.0},
        "NVDA": {"bid": 189.0, "ask": 190.0, "close": 188.0},
    }
    workspace_src = tmp_path / "workspace_src"
    workspace_src.mkdir()
    (workspace_src / "note.txt").write_text("workspace artifact", encoding="utf-8")

    def provider_factory(arm):
        return SequenceProvider(proposal_symbol="NVDA")

    def ib_factory():
        return FakeIB()

    def toolbox_factory(arm, ws_path):
        return FakeInnerToolbox(scan_rows=scan_rows, quotes=quotes)

    cfg = PairConfig(protocol=protocol, run_id="smoke-01", workspace_source=workspace_src,
                     out_root=tmp_path / "out")
    record = run_pair(cfg, provider_factory=provider_factory, ib_factory=ib_factory,
                      toolbox_factory=toolbox_factory, live_db_path=db)

    assert record["bundle_meta"]["decision_cycle_id"] == "cycle-smoke-01"
    assert set(record["arms_run"]) == {"A", "B", "C"}
    assert record["day1_acted_on_bundle"] is False
    # A and B should have the same bundle hash but different outcomes
    a = record["arms"]["A"]
    b = record["arms"]["B"]
    assert a["bundle_sha256"] == b["bundle_sha256"]
    # Shadow validation records NOT_EVALUATED
    assert a["outcome"]["validation"] == "BLOCK"
    assert NOT_EVALUATED_CODE in a["outcome"]["reason_codes"]
    # B received the advisory ranking
    assert b["context"]["advisory_candidate_screen"]
    assert a["context"] == {k:v for k,v in b["context"].items() if k!="advisory_candidate_screen"}
    assert a["context_sha256"] == b["context_sha256"]
    assert a["invocation_id"] != b["invocation_id"]
    assert record["budget"]["real_model_invocations"] == 0
    assert record["budget"]["real_ibkr_requests"] == 0
    # C has mechanical entries
    assert len(record["arms"]["C"]["mechanical_entries"]) > 0

    out = cfg.out_root
    assert (out / "A" / "workspace" / "note.txt").exists()
    assert (out / "B" / "workspace" / "note.txt").exists()


def test_stop_on_ceilings(tmp_path):
    db = _setup_db(tmp_path, "cycle-ceil-01")
    (tmp_path / "screener.py").write_text("def build_ranking(): pass\n", encoding="utf-8")
    protocol = build_protocol(screener_path=tmp_path / "screener.py")
    protocol["ceilings"]["model_invocations"] = 1  # force stop after first arm

    cfg = PairConfig(protocol=protocol, run_id="ceil-01", workspace_source=tmp_path / "ws",
                     out_root=tmp_path / "out")
    (cfg.workspace_source).mkdir()
    record = run_pair(cfg, provider_factory=lambda a: SequenceProvider(),
                      ib_factory=lambda: FakeIB(),
                      toolbox_factory=lambda a, w: FakeInnerToolbox(scan_rows=[]),
                      live_db_path=db)
    assert any("CEILING_REACHED" in r for r in record["stop_reasons"])
