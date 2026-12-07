"""Tests for the read-only shadow toolbox and shadow validation (Tasks 3-4)."""
from __future__ import annotations

import ast
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from ibkr_paper_30d.autonomous_research import (
    AutonomousTradeProposal,
    ProposalValidation,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
)
from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox
from ibkr_paper_30d.screener_trial.shadow_toolbox import (
    NOT_EVALUATED_CODE,
    PairMarketCache,
    ReadOnlyIBGuard,
    RequestLedger,
    ShadowToolbox,
    TransmissionBlocked,
)
from ibkr_paper_30d.trader_invocation import TraderInputBundle


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class InnerToolbox:
    """Stands in for AutonomyToolbox: records real calls."""

    def __init__(self, fail_first=False):
        self.calls = []
        self.fail_first = fail_first
        self.workspace = SimpleNamespace(name="ws")

    def manifest(self):
        return [{"tool": t.value} for t in ResearchTool]

    def workspace_summary(self):
        return {"workspace": "summary"}

    def execute_with_history(self, request, bundle, history):
        self.calls.append(request)
        if self.fail_first and len(self.calls) == 1:
            return ResearchResult(request_id=request.request_id, tool=request.tool, success=False,
                                  error="TimeoutError:tool_failed")
        return ResearchResult(request_id=request.request_id, tool=request.tool, success=True,
                              data={"bid": 1.0, "ask": 1.1, "n": len(self.calls)})


def _req(rid, tool=ResearchTool.QUOTE, **args):
    return ResearchRequest(request_id=rid, tool=tool, arguments=args or {"symbol": "btc", "sec_type": "CRYPTO"},
                           purpose="test")


def _shadow(inner, cache, ledger, arm="A", **kw):
    return ShadowToolbox(inner, cache=cache, ledger=ledger, arm=arm, **kw)


def test_identical_normalized_requests_hit_the_pair_cache_within_window():
    clock, inner, ledger = Clock(), InnerToolbox(), RequestLedger()
    cache = PairMarketCache(window_seconds=1500, clock=clock)
    a, b = _shadow(inner, cache, ledger, "A"), _shadow(inner, cache, ledger, "B")
    r1 = a.execute_with_history(_req("a1", symbol="btc", sec_type="CRYPTO"), None, None)
    clock.t += 60
    r2 = b.execute_with_history(_req("b1", symbol="BTC", sec_type="crypto"), None, None)
    assert len(inner.calls) == 1
    assert r2.request_id == "b1" and r2.data == r1.data
    events = [e for e in ledger.events if e["kind"] == "research"]
    assert [e["cache"] for e in events] == ["MISS_FIRST", "HIT"]
    assert events[1]["data_age_s"] == pytest.approx(60.0)
    assert events[1]["first_observed_arm"] == "A"


def test_cache_window_closed_forces_a_real_call():
    clock, inner, ledger = Clock(), InnerToolbox(), RequestLedger()
    cache = PairMarketCache(window_seconds=1500, clock=clock)
    s = _shadow(inner, cache, ledger)
    s.execute_with_history(_req("a1"), None, None)
    clock.t += 1501
    s.execute_with_history(_req("a2"), None, None)
    assert len(inner.calls) == 2
    assert ledger.events[-1]["cache"] == "MISS_WINDOW_CLOSED"


def test_errors_are_never_cached_and_each_real_call_is_counted():
    clock, inner, ledger = Clock(), InnerToolbox(fail_first=True), RequestLedger()
    cache = PairMarketCache(window_seconds=1500, clock=clock)
    _shadow(inner, cache, ledger, "A").execute_with_history(_req("a1"), None, None)
    r = _shadow(inner, cache, ledger, "B").execute_with_history(_req("b1"), None, None)
    assert r.success is True and len(inner.calls) == 2
    assert ledger.real_calls() == 2
    assert ledger.events[0]["cache"] == "MISS_ERROR_NOT_CACHED" and ledger.events[0]["success"] is False


@pytest.mark.parametrize("tool", [ResearchTool.WORKSPACE, ResearchTool.RUN_RESEARCH_SCRIPT, ResearchTool.QUANTCONNECT])
def test_local_effect_tools_are_never_cached(tool):
    clock, inner, ledger = Clock(), InnerToolbox(), RequestLedger()
    cache = PairMarketCache(window_seconds=1500, clock=clock)
    s = _shadow(inner, cache, ledger)
    s.execute_with_history(_req("a1", tool=tool, operation="list"), None, None)
    s.execute_with_history(_req("a2", tool=tool, operation="list"), None, None)
    assert len(inner.calls) == 2
    assert {e["cache"] for e in ledger.events} == {"NOT_CACHEABLE"}


def test_broker_feasibility_tool_is_not_evaluated_and_never_reaches_inner():
    inner, ledger = InnerToolbox(), RequestLedger()
    s = _shadow(inner, PairMarketCache(window_seconds=1500, clock=Clock()), ledger)
    r = s.execute_with_history(_req("f1", tool=ResearchTool.BROKER_FEASIBILITY, symbol="NVDA"), None, None)
    assert r.success is False and r.error == "BROKER_FEASIBILITY_NOT_EVALUATED_READ_ONLY_TRIAL"
    assert inner.calls == []
    assert ledger.real_calls() == 0


def test_read_only_guard_blocks_every_order_surface_and_delegates_reads():
    raw = SimpleNamespace(qualifyContracts=lambda c: ["q"], placeOrder=lambda *a: "sent",
                          whatIfOrder=lambda *a: "state", cancelOrder=lambda *a: "x",
                          client=SimpleNamespace(placeOrder=lambda *a: "sent"))
    guard = ReadOnlyIBGuard(raw)
    assert guard.qualifyContracts(object()) == ["q"]
    for name in ("placeOrder", "whatIfOrder", "cancelOrder", "whatIfOrderAsync", "placeOrderAsync"):
        with pytest.raises(TransmissionBlocked):
            getattr(guard, name)(object(), object())
    with pytest.raises(TransmissionBlocked):
        guard.client.placeOrder(1, object(), object())
    assert guard.what_if_attempted is True


def test_trial_package_imports_no_execution_or_writer_module():
    forbidden = {"autonomous_execution", "authoritative_broker_writer", "broker_writer_capability",
                 "open_order_management", "production_continuity_runtime", "canary_recovery_runtime"}
    pkg = Path(__file__).resolve().parents[3] / "ibkr_paper_30d" / "screener_trial"
    for path in pkg.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""] + [a.name for a in node.names]
            assert not any(part in forbidden for n in names for part in n.split(".")), (path.name, names)


# ---------------------------------------------------------------- validation (Task 4)

def _state(**updates):
    values = dict(commission="1.00", minCommission="1.00", maxCommission="1.00", initMarginBefore="1000.00",
                  initMarginChange="252.80", initMarginAfter="1252.80", maintMarginBefore="1000.00",
                  maintMarginChange="252.80", maintMarginAfter="1252.80", equityWithLoanBefore="500.00",
                  equityWithLoanChange="-1.00", equityWithLoanAfter="499.00", warningText="")
    values.update(updates)
    return SimpleNamespace(**values)


class FakeIB:
    """Read-capable fake broker that also answers what-if (only reachable in FULL test mode)."""

    def __init__(self, state=None):
        self.state = state or _state()
        self.what_if_calls = []

    def qualifyContracts(self, contract):
        contract.conId = contract.conId or 4815747
        contract.localSymbol = contract.localSymbol or contract.symbol
        return [contract]

    def whatIfOrder(self, contract, order):
        assert order.whatIf is True
        self.what_if_calls.append((contract, order))
        return self.state

    def placeOrder(self, *a, **k):  # pragma: no cover
        raise AssertionError("placeOrder must never be called")


def stk_bundle(equity="500.00"):
    return TraderInputBundle(
        decision_cycle_id="cycle-shadow-0001", utc_timestamp="2026-12-05T15:00:00Z", market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"}, experiment_subledger_snapshot={"equity": equity},
        broker_account_snapshot={"buying_power": equity}, positions_snapshot=[], open_orders_snapshot=[],
        risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"}, kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"}, candidate_screen_results=[],
        relevant_previous_immutable_decisions=[], process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1", benchmark_state={})


def nvda(maximum_loss="190.00", limit="190.00"):
    return AutonomousTradeProposal(
        thesis="t", catalyst="c", symbol="NVDA", sec_type="STK", direction="LONG", action="BUY", quantity="1",
        order_type="LMT", limit_price=limit, expiry=None, strike=None, right=None, legs=[],
        capital_required="190.00", maximum_loss=maximum_loss, loss_is_bounded=True, probability_profit="0.5",
        probability_loss="0.5", expected_gain="10", expected_loss="10", expected_value="0",
        expected_reward_risk="1", expected_holding_period="1 day", entry_condition="e",
        invalidation_condition="i", exit_plan="x", why_now="w", alternatives_considered=["cash"],
        evidence_used=["quote"], disconfirming_evidence=["d"], confidence="0.5")


class ValidatorInner:
    """AutonomyToolbox-like delegate wrapping the REAL IBKRResearchToolbox validators."""

    def __init__(self):
        self.base = IBKRResearchToolbox(expected_account_hash="a" * 64)
        self.workspace = None

    def validate_proposal(self, proposal, bundle, *, ib=None):
        return self.base.validate_proposal(proposal, bundle, ib=ib)


def test_read_only_mode_reports_structural_pass_and_feasibility_not_evaluated():
    fake = FakeIB()
    s = ShadowToolbox(ValidatorInner(), cache=PairMarketCache(1500, clock=Clock()), ledger=RequestLedger(),
                      arm="A", ib_provider=lambda: fake)
    v = s.validate_proposal(nvda(), stk_bundle())
    assert v.passed is False and v.reason_codes == (NOT_EVALUATED_CODE,)
    assert v.broker_evidence["broker_feasibility"] == "NOT_EVALUATED"
    assert v.broker_evidence["structural_and_risk"] == "PASS"
    assert fake.what_if_calls == []  # guard stopped the what-if before the broker


def test_read_only_mode_keeps_real_structural_failures():
    s = ShadowToolbox(ValidatorInner(), cache=PairMarketCache(1500, clock=Clock()), ledger=RequestLedger(),
                      arm="A", ib_provider=lambda: FakeIB())
    v = s.validate_proposal(nvda(maximum_loss="600.00"), stk_bundle())
    assert v.passed is False and NOT_EVALUATED_CODE not in v.reason_codes


def test_full_mode_with_fake_ib_runs_the_complete_real_validator():
    fake = FakeIB()
    s = ShadowToolbox(ValidatorInner(), cache=PairMarketCache(1500, clock=Clock()), ledger=RequestLedger(),
                      arm="A", ib_provider=lambda: fake, feasibility="FULL_TEST_ONLY")
    assert s.validate_proposal(nvda(), stk_bundle()).passed is True
    assert len(fake.what_if_calls) == 1
    blocked = ShadowToolbox(ValidatorInner(), cache=PairMarketCache(1500, clock=Clock()), ledger=RequestLedger(),
                            arm="A", ib_provider=lambda: FakeIB(_state(warningText="insufficient margin for order")),
                            feasibility="FULL_TEST_ONLY")
    v = blocked.validate_proposal(nvda(), stk_bundle())
    assert v.passed is False


def test_full_mode_refuses_a_real_ib_insync_connection():
    from ib_insync import IB

    s = ShadowToolbox(ValidatorInner(), cache=PairMarketCache(1500, clock=Clock()), ledger=RequestLedger(),
                      arm="A", ib_provider=lambda: IB(), feasibility="FULL_TEST_ONLY")
    with pytest.raises(TransmissionBlocked):
        s.validate_proposal(nvda(), stk_bundle())
