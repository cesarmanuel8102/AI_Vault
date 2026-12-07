"""Tests for the Day1 snapshot source and frozen production context (Task 5)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from ibkr_paper_30d.screener_trial.snapshot import (
    FrozenContext,
    apply_frozen_context,
    consistent_backup,
    day1_acted_on,
    freeze_context,
    latest_day1_bundle,
    open_live_ro,
    pair_eligibility,
)
from ibkr_paper_30d.trader_invocation import TraderInputBundle


def _bundle_dict(cycle_id="cycle-0001", **updates):
    base = {
        "decision_cycle_id": cycle_id,
        "utc_timestamp": "2026-12-05T15:00:00Z",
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
    base.update(updates)
    return base


def _setup(db: Path):
    con = sqlite3.connect(str(db))
    con.executescript(
        "create table trader_input_bundles(bundle_id text primary key, decision_cycle_id text unique, "
        "payload_json text not null, payload_sha256 text not null, created_at_utc text not null);"
        "create table trader_invocations(invocation_id text primary key, decision_cycle_id text, bundle_id text, "
        "payload_json text, payload_sha256 text, created_at_utc text);"
        "create table trader_results(result_id text primary key, invocation_id text, decision_cycle_id text, "
        "accepted int, accepted_cycle_key text, payload_json text, payload_sha256 text, created_at_utc text);"
    )
    return con


def test_open_live_ro_cannot_write(tmp_path):
    db = tmp_path / "live.sqlite3"
    _setup(db).close()
    con = open_live_ro(db)
    with pytest.raises(sqlite3.OperationalError):
        con.execute("insert into trader_input_bundles values('x','y','{}','sha','t')")


def test_latest_bundle_and_day1_acted_on(tmp_path):
    db = tmp_path / "live.sqlite3"
    con = _setup(db)
    for i, ts in enumerate(["2026-12-05T14:00:00Z", "2026-12-05T15:00:00Z", "2026-12-05T14:30:00Z"]):
        d = _bundle_dict(cycle_id=f"cycle-{i}", utc_timestamp=ts)
        con.execute("insert into trader_input_bundles values(?,?,?,?,?)",
                    (f"b{i}", d["decision_cycle_id"], json.dumps(d), TraderInputBundle.model_validate(d).sha256, ts))
    con.execute("insert into trader_invocations values(?,?,?,?,?,?)",
                ("inv1", "cycle-1", "b1", "{}", "sha", "2026-12-05T15:01:00Z"))
    con.execute("insert into trader_results values(?,?,?,?,?,?,?,?)",
                ("r1", "inv1", "cycle-1", 1, "cycle-1", '{"decision":"OPEN_LONG"}', "sha", "2026-12-05T15:02:00Z"))
    con.commit(); con.close()

    bundle, meta = latest_day1_bundle(db)
    assert isinstance(bundle, TraderInputBundle)
    assert meta["decision_cycle_id"] == "cycle-1"
    assert day1_acted_on(db, "cycle-1") is True
    assert day1_acted_on(db, "cycle-0") is False


def test_pair_eligibility(tmp_path):
    db = tmp_path / "live.sqlite3"
    con = _setup(db)
    d = _bundle_dict()
    con.execute("insert into trader_input_bundles values('b','cycle-0001',?,?,?)",
                (json.dumps(d), TraderInputBundle.model_validate(d).sha256, "2026-12-05T15:00:00Z"))
    con.commit(); con.close()
    bundle, _ = latest_day1_bundle(db)
    now = datetime(2026, 12, 5, 15, 10, tzinfo=timezone.utc)
    ok, reasons = pair_eligibility(bundle, now, max_age_s=900)
    assert ok is True and reasons == []

    old_now = datetime(2026, 12, 5, 16, 0, tzinfo=timezone.utc)
    ok, reasons = pair_eligibility(bundle, old_now, max_age_s=900)
    assert ok is False and "BUNDLE_TOO_OLD" in reasons

    bad = bundle.model_copy(update={"reconciliation_receipt": {"status": "FAIL"}})
    ok, reasons = pair_eligibility(bad, now, max_age_s=900)
    assert ok is False and "RECONCILIATION_NOT_PASS" in reasons


def test_consistent_backup(tmp_path):
    src = tmp_path / "src.sqlite3"
    dst = tmp_path / "dst.sqlite3"
    con = _setup(src)
    con.execute("insert into trader_input_bundles values('b','c','{}','sha','t')")
    con.commit(); con.close()
    info = consistent_backup(src, dst, drive=str(tmp_path.anchor))
    assert dst.exists() and info["bytes"] > 0 and info["c_free_gb_before"] >= info["c_free_gb_after"]
    # backup is a valid sqlite db
    c2 = sqlite3.connect(str(dst))
    assert c2.execute("select count(*) from trader_input_bundles").fetchone()[0] == 1
    c2.close()


def test_freeze_and_apply_context(tmp_path):
    bundle = TraderInputBundle.model_validate(_bundle_dict())
    ws = tmp_path / "ws"
    ws.mkdir()

    def fake_builder(db_path, bundle_arg, toolbox_arg):
        assert db_path == str(tmp_path / "backup.sqlite3")
        assert bundle_arg.decision_cycle_id == bundle.decision_cycle_id
        return {"economic_feedback_policy": {"foo": "bar"}, "bootstrap": {"b": 1}, "learning_method_definitions": {"m": "d"}}

    frozen = freeze_context(str(tmp_path / "backup.sqlite3"), bundle, ws, SimpleNamespace(workspace=ws),
                            builder=fake_builder)
    assert isinstance(frozen, FrozenContext)
    assert frozen.bundle_sha256 == bundle.sha256
    h1 = frozen.sha256
    frozen2 = freeze_context(str(tmp_path / "backup.sqlite3"), bundle, ws, SimpleNamespace(workspace=ws),
                             builder=fake_builder)
    assert frozen2.sha256 == h1

    provider = SimpleNamespace(workspace_context=None, learning_method_definitions=None)
    apply_frozen_context(provider, frozen2, advisory=[{"symbol": "SPY"}])
    assert provider.workspace_context["advisory_candidate_screen"] == [{"symbol": "SPY"}]
    assert provider.workspace_context["economic_feedback_policy"] == {"foo": "bar"}
    assert provider.learning_method_definitions == {"m": "d"}
    assert provider.learning_budget_refresher is None

    # A vs B differ only by advisory key
    prov_a = SimpleNamespace(workspace_context=None, learning_method_definitions=None)
    prov_b = SimpleNamespace(workspace_context=None, learning_method_definitions=None)
    apply_frozen_context(prov_a, frozen2)
    apply_frozen_context(prov_b, frozen2, advisory=[{"symbol": "SPY"}])
    a_keys = set(prov_a.workspace_context.keys())
    b_keys = set(prov_b.workspace_context.keys())
    assert b_keys - a_keys == {"advisory_candidate_screen"}
