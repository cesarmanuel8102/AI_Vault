from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import json

import pytest

from ibkr_paper_30d.screener_trial.protocol import load_protocol, protocol_sha256
from ibkr_paper_30d.screener_trial.runner import _arm_order, _include_aa
from trial.eligible_cycle_protocol import (
    build_protocol_v3, check_day1_capture, evaluate_batch, load_protocol_v3,
)
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from test_trial_snapshot import _bundle_dict, _setup


ROOT = Path(__file__).resolve().parents[3]
AT = datetime(2026, 12, 10, 15, tzinfo=timezone.utc)
CONTRACT = {"conId": 101, "symbol": "SPY", "secType": "STK", "exchange": "SMART", "currency": "USD"}


@pytest.fixture
def protocols():
    v2 = load_protocol(ROOT / "trial" / "PROTOCOL_v2.json",
                       screener_path=ROOT / "ibkr_paper_30d" / "screener_trial" / "screener.py")
    return v2, build_protocol_v3(v2)


def quote(at, bid, ask):
    return {
        "contract": CONTRACT, "source_time_utc": at.isoformat(), "captured_at_utc": at.isoformat(),
        "market_data_type": 1, "bid": str(bid), "ask": str(ask),
        "evidence_kind": "SYNTHETIC_SOURCE_TIME",
    }


def record(cycle_id, v2, *, b="PROPOSED", exposure="NONE", with_quote=True):
    eligibility = {
        "cycle_id": cycle_id, "input_utc": AT.isoformat(),
        "frozen_utc": (AT + timedelta(seconds=1)).isoformat(),
        "bundle_sha256": "1" * 64, "ranking_sha256": "2" * 64,
        "sleeves": {"regular": True, "continuous": False},
        "regular_priority_pass_symbols": ["SPY", "spy", "NVDA"],
    }
    binding = protocol_sha256(eligibility)
    arms = {}
    arm_order = _arm_order(cycle_id, v2)
    if _include_aa(cycle_id, v2):
        arm_order.insert(arm_order.index("A") + 1, "AA")
    arm_order.append("C")
    for i, arm in enumerate(arm_order):
        start = AT + timedelta(seconds=2 + i * 20)
        terminal = start + timedelta(seconds=10)
        decision = b if arm == "B" else ("NO_ENTRY" if arm == "C" else "TIMEOUT")
        regular = {
            "decision": decision, "new_exposure": exposure if arm == "B" else "CONFIRMED_NONE",
            "existing_exposure": "NONE",
        }
        if decision == "PROPOSED":
            regular["case"] = {
                "contract": CONTRACT, "action": "BUY", "direction": "LONG", "order_type": "LMT",
                "limit_price": "100", "structural_status": "PASS", "continuity_status": "PASS",
                "decision_utc": terminal.isoformat(), "entry_quote": quote(terminal, 99, 100),
            }
            regular["exit_quotes"] = {"1h": quote(terminal + timedelta(hours=1), 102, 103)} if with_quote else {}
        arms[arm] = {
            "eligibility_sha256": binding, "started_utc": start.isoformat(),
            "terminal_utc": terminal.isoformat(), "sleeves": {"regular": regular},
        }
    return {"eligibility": eligibility, "eligibility_sha256": binding, "arms": arms}


def package(cycles, protocol):
    return {
        "schema": "DAY1_SCREENER_ELIGIBLE_CYCLE_INPUT_V3", "mode": "SYNTHETIC_FIXTURE",
        "protocol_sha256": protocol["protocol_sha256"], "cycles": cycles,
    }


def test_timeout_stays_in_eligible_denominator_and_proposal_costs_are_deducted(protocols):
    v2, v3 = protocols
    result = evaluate_batch(package([record("c1", v2), record("c2", v2)], v3), v3, v2)
    regular = result["sleeves"]["regular"]["horizons"]["1h"]
    assert regular["arms"]["A"]["eligible_cycles"] == 2
    assert regular["arms"]["A"]["timeouts"] == 2
    assert Decimal(regular["arms"]["A"]["mean_net_usd_per_eligible_cycle"]) == 0
    assert Decimal(regular["arms"]["B"]["mean_net_usd_per_eligible_cycle"]) == 18
    assert regular["arms"]["B"]["price_compatible_opportunities"] == 2
    assert Decimal(regular["B_minus_A"]["mean_net_usd_per_eligible_cycle"]) == 18
    assert result["sleeves"]["continuous"]["eligible_cycles"] == 0
    assert result["regular_priority_pass"] == {"eligible_cycles": 2, "met_minimum": 0, "minimum_distinct": 50}
    assert result["actual_economic_result"] is None


def test_missing_arm_quote_and_unknown_exposure_are_never_zero(protocols):
    v2, v3 = protocols
    missing_arm = record("missing", v2)
    del missing_arm["arms"]["B"]
    no_quote = record("quote", v2, with_quote=False)
    unknown = record("unknown", v2, b="TIMEOUT", exposure="UNKNOWN")
    result = evaluate_batch(package([missing_arm, no_quote, unknown], v3), v3, v2)
    regular = result["sleeves"]["regular"]["horizons"]["1h"]
    b = regular["arms"]["B"]
    assert b["eligible_cycles"] == 3
    assert b["indeterminate"] == 3
    assert b["timeouts"] == 1
    assert b["price_compatible_opportunities"] == 1
    assert b["known_net_usd"] is None
    assert b["mean_net_usd_per_eligible_cycle"] is None
    assert regular["B_minus_A"]["mean_net_usd_per_eligible_cycle"] is None


@pytest.mark.parametrize("unvalued", [False, True])
def test_no_trade_zero_requires_exposure_reconciliation(protocols, unvalued):
    v2, v3 = protocols
    cycle = record("cash", v2, b="NO_TRADE", exposure="CONFIRMED_NONE")
    cycle["arms"]["B"]["sleeves"]["regular"]["existing_exposure"] = "UNVALUED" if unvalued else "NONE"
    result = evaluate_batch(package([cycle], v3), v3, v2)
    b = result["sleeves"]["regular"]["horizons"]["1h"]["arms"]["B"]
    assert b["valid_no_trade"] == 1
    assert b["mean_net_usd_per_eligible_cycle"] == (None if unvalued else "0")


def test_posthoc_eligibility_duplicate_cycle_wrong_mode_and_late_freeze_fail(protocols):
    v2, v3 = protocols
    cycle = record("pair", v2)
    with pytest.raises(ValueError, match="DUPLICATE_CYCLE"):
        evaluate_batch(package([cycle, cycle], v3), v3, v2)
    actual = package([cycle], v3)
    actual["mode"] = "INSTRUMENTATION_ONLY"
    with pytest.raises(ValueError, match="SYNTHETIC_FIXTURE_REQUIRED"):
        evaluate_batch(actual, v3, v2)
    cycle["eligibility"]["sleeves"]["continuous"] = True
    with pytest.raises(ValueError, match="ELIGIBILITY_HASH_MISMATCH"):
        evaluate_batch(package([cycle], v3), v3, v2)
    cycle["eligibility"]["frozen_utc"] = (AT + timedelta(seconds=5)).isoformat()
    cycle["eligibility_sha256"] = protocol_sha256(cycle["eligibility"])
    for arm in cycle["arms"].values():
        arm["eligibility_sha256"] = cycle["eligibility_sha256"]
    with pytest.raises(ValueError, match="ARM_TIME_INVALID"):
        evaluate_batch(package([cycle], v3), v3, v2)


def test_frozen_v3_loads_with_unmodified_v2_and_rejects_rehashed_policy_changes(protocols, tmp_path):
    v2, v3 = protocols
    assert load_protocol_v3(ROOT / "trial" / "PROTOCOL_v3.json", v2) == v3
    v3["scoring"]["minimum_regular_priority_instruments"] = 40
    v3["protocol_sha256"] = protocol_sha256(v3)
    path = tmp_path / "modified.json"
    path.write_text(json.dumps(v3), encoding="utf-8")
    with pytest.raises(ValueError, match="V3_PROTOCOL_MISMATCH"):
        load_protocol_v3(path, v2)


def test_readonly_capture_check_requires_exact_recent_accepted_bundle(protocols, tmp_path):
    v2, _ = protocols
    db = tmp_path / "day1.sqlite3"
    first = AT
    with _setup(db) as conn:
        for i, at in enumerate((first, first + timedelta(minutes=2))):
            bundle = _bundle_dict(cycle_id=f"c{i}", utc_timestamp=at.isoformat())
            conn.execute("insert into trader_input_bundles values(?,?,?,?,?)",
                         (f"b{i}", f"c{i}", json.dumps(bundle), TraderInputBundle.model_validate(bundle).sha256, at.isoformat()))
            conn.execute("insert into trader_invocations values(?,?,?,?,?,?)",
                         (f"i{i}", f"c{i}", f"b{i}", "{}", "test", at.isoformat()))
        conn.execute("insert into trader_results values(?,?,?,?,?,?,?,?)",
                     ("r0", "i0", "c0", 1, "c0", '{"decision":"NO_TRADE"}', "test",
                      (first + timedelta(seconds=30)).isoformat()))

    original = db.read_bytes()
    ok = check_day1_capture(db, now=first + timedelta(minutes=3), v2=v2)
    assert ok["status"] == "CAPTURE_ELIGIBLE"
    assert ok["decision_cycle_id"] == "c0"
    assert ok["eligible_sleeves"] == {"regular": True, "continuous": False}
    assert ok["live_enabled"] is False
    stale = check_day1_capture(db, now=first + timedelta(hours=1), v2=v2)
    assert stale["status"] == "BLOCK"
    assert "BUNDLE_TOO_OLD" in stale["reason_codes"]
    assert db.read_bytes() == original
