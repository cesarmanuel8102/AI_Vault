"""AUTONOMY_EPOCH_1 charter tests.

These tests pin the new autonomy charter: methodological freedom, no
strategic prescription, NO_TRADE as a valid local decision, broad legal
research access, optional QuantConnect, self-tooling visibility, persistent
workspace, and research continuity — while the immutable execution
boundaries stay identical.

None of these tests invoke Codex. The prompt payload is built directly
from the provider's static prompt builder with fake request/bundle.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ibkr_paper_30d.autonomous_research import (
    AutonomousTradeProposal,
    CodexAutonomousCLIProvider,
)
from ibkr_paper_30d.trader_invocation import InvocationRequest, TraderInputBundle


REPO = Path(__file__).resolve().parents[2]


def bundle(**updates) -> TraderInputBundle:
    values = dict(
        decision_cycle_id="cycle-epoch1-charter-1",
        utc_timestamp="2026-09-25T22:00:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": "500.00"},
        broker_account_snapshot={"buying_power": "500.00"},
        positions_snapshot=[],
        open_orders_snapshot=[],
        risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
        kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"},
        candidate_screen_results=[],
        relevant_previous_immutable_decisions=[],
        process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1",
        benchmark_state={},
    )
    values.update(updates)
    return TraderInputBundle(**values)


def request(value: TraderInputBundle) -> InvocationRequest:
    return InvocationRequest(
        decision_cycle_id=value.decision_cycle_id,
        invocation_id="inv-epoch1-charter-1",
        utc_timestamp="2026-09-25T22:00:01Z",
        requested_model="gpt-5.6-sol",
        actual_model="gpt-5.6-sol",
        model_configuration={"mode": "autonomous_research"},
        reasoning_effort="max",
        input_bundle_sha256=value.sha256,
        risk_policy_version="AGGRESSIVE_CAPITAL_BOUNDARY_V1",
        experiment_id="paper-30d",
        invocation_trigger="SCHEDULED_SCAN",
        timeout_seconds=60,
    )


def charter(manifest=None, workspace=None):
    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(bundle()),
        bundle(),
        [],
        manifest or [],
        workspace_context=workspace,
    )
    return payload


def instruction_text(payload):
    return payload["mandate"]["instruction"]


# ---------------------------------------------------------------------------
# 1-2. No predefined strategy, no predefined universe
# ---------------------------------------------------------------------------


def test_charter_has_no_predefined_strategy_or_universe():
    m = charter()["mandate"]
    assert m["predefined_symbol_universe"] is False
    assert m["predefined_strategy_family"] is False
    assert m["predefined_timeframe"] is False
    text = json.dumps(charter()).lower()
    for forbidden in (
        "momentum bias",
        "mean-reversion strategy",
        "preferred asset class",
        "catalyst is required",
        "scan movers",
        "top gainers",
    ):
        assert forbidden not in text, forbidden
    # The only mentions of setup/research sequence are negations of prescription.
    assert "required setup type, required research sequence" in text
    assert "there is no prescribed trading strategy" in text


def test_charter_objective_is_terminal_equity_and_horizon_neutral():
    m = charter()["mandate"]
    assert m["objective"].startswith("Maximize terminal experimental")
    assert "equity" in m["objective"]
    # Horizon must not hardcode the old 30-day wording.
    assert "30-day" not in m["objective"]


def test_crypto_methods_evidence_is_an_advisory_prior_not_a_strategy_mandate():
    payload = charter()
    prior = payload["research_priors"]["crypto_methods_evidence_2026_11_17"]

    assert prior["authority"] == "ADVISORY_NON_BINDING"
    assert (
        prior["evidence_scope"]
        == "HISTORICAL_RESEARCH_NOT_CURRENT_MARKET_OR_BROKER_EVIDENCE"
    )
    assert prior["model_autonomy_preserved"] is True
    for requirement in (
        "requires_strategy",
        "requires_instrument",
        "requires_universe",
        "requires_timeframe",
        "requires_signal",
        "requires_trade",
    ):
        assert prior[requirement] is False

    assert prior["decision_use"] == (
        "MODEL_MAY_WEIGH_CHALLENGE_IGNORE_COMBINE_OR_SUPERSEDE_WITH_CURRENT_EVIDENCE"
    )
    families = {finding["method_family"] for finding in prior["findings"]}
    assert "LONG_ONLY_TIME_SERIES_MOMENTUM_OR_TREND" in families
    assert "CROSS_SECTIONAL_OR_SHORT_HORIZON_PRICE_ONLY_SIGNALS" in families
    assert "CONDITIONAL_CARRY_OR_BASIS" in families


def test_crypto_research_prior_cannot_grant_authority_or_force_action():
    payload = charter()
    text = instruction_text(payload).lower()
    contract = payload["mandate"]["economic_accountability_contract"]

    assert "research_priors" not in contract
    assert "weigh, challenge, ignore, combine, or supersede" in text
    assert "not current executable evidence" in text
    assert "does not prescribe" in text
    assert "no_trade is a valid local decision whenever it is preferable" in text
    for forbidden in (
        "must use time-series momentum",
        "must trade trend",
        "must trade crypto",
        "required crypto strategy",
        "required crypto trade",
    ):
        assert forbidden not in text, forbidden


def test_trading_skill_kits_are_an_advisory_prior_with_source_limitations():
    payload = charter()
    prior = payload["research_priors"]["trading_skill_kits_2026_11_23"]

    assert prior["prior_id"] == "TRADING_SKILL_KITS_ADVISORY_V1"
    assert prior["authority"] == "ADVISORY_NON_BINDING"
    assert prior["model_autonomy_preserved"] is True
    assert prior["broker_connectors_enabled"] is False
    assert prior["live_trading_authority"] is False
    assert prior["current_market_evidence"] is False
    for requirement in (
        "requires_strategy",
        "requires_instrument",
        "requires_universe",
        "requires_timeframe",
        "requires_signal",
        "requires_trade",
    ):
        assert prior[requirement] is False

    lessons = " ".join(item["lesson"] for item in prior["lessons"]).lower()
    assert "executable" in lessons
    assert "delayed" in lessons
    assert "backtest" in lessons
    assert "hypothesis" in lessons


def test_trading_skill_prior_does_not_change_host_authority_or_force_activity():
    payload = charter()
    text = instruction_text(payload).lower()
    prior = payload["research_priors"]["trading_skill_kits_2026_11_23"]

    assert prior["decision_use"] == (
        "MODEL_MAY_WEIGH_CHALLENGE_IGNORE_COMBINE_OR_SUPERSEDE_WITH_CURRENT_EVIDENCE"
    )
    assert "trading_skill_kits_advisory_v1" in text
    assert "does not grant broker authority" in text
    assert "no_trade remains valid" in text
    assert payload["mandate"]["economic_accountability_contract"][
        "host_strategy_prescription"
    ] is False


# ---------------------------------------------------------------------------
# 3. QuantConnect optional
# ---------------------------------------------------------------------------


def test_quantconnect_is_presented_as_optional_lab():
    payload = charter()
    text = json.dumps(payload).lower()
    assert "quantconnect" in text
    assert "you are not required to use quantconnect" in text
    # Must NOT prescribe its use.
    assert "you must use quantconnect" not in text
    assert "use quantconnect to" not in text


# ---------------------------------------------------------------------------
# 4. Self-tooling capability visible
# ---------------------------------------------------------------------------


def test_self_tooling_capability_is_visible_in_prompt():
    from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox

    class _Base:
        def manifest(self):
            return []

    workspace_root = REPO / "state" / "ibkr_paper_30d" / "autonomy_workspace"
    toolbox = AutonomyToolbox(_Base(), None)
    manifest = toolbox.manifest()
    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(bundle()),
        bundle(),
        [],
        manifest,
    )
    names = [item["tool"] for item in payload["toolbox"]]
    assert "WORKSPACE" in names
    assert "RUN_RESEARCH_SCRIPT" in names
    assert "QUANTCONNECT" in names
    text = json.dumps(payload).lower()
    assert "persistent research workspace" in text


# ---------------------------------------------------------------------------
# 7. Persistent workspace context block
# ---------------------------------------------------------------------------


def test_workspace_context_is_passed_when_present():
    workspace = {
        "summary": "hypothesis H1 pending validation; NVDA vol study incomplete",
        "artifact_count": 4,
    }
    payload = charter(workspace=workspace)
    assert payload["workspace_context"] == workspace


def test_workspace_context_absent_when_none():
    payload = charter(workspace=None)
    assert "workspace_context" not in payload


# ---------------------------------------------------------------------------
# 8. Persistence toward the objective without forced action
# ---------------------------------------------------------------------------


def test_persistence_language_without_forced_trading():
    text = instruction_text(charter()).lower()
    assert "no_trade is a valid local decision whenever it is preferable" in text
    assert "do not trade merely to demonstrate activity" in text
    assert "reconsider assumptions" in text
    assert "replace an ineffective methodology" in text
    for forbidden in (
        "must trade",
        "must take risk",
        "must be aggressive",
        "never accept loss",
        "you are required to trade",
    ):
        assert forbidden not in text, forbidden


def test_repeated_uncertainty_requires_autonomous_closure_without_prescribing_method():
    payload = charter()
    policy = payload["mandate"]["autonomous_uncertainty_closure"]
    text = instruction_text(payload).lower()

    assert policy["resolution_method"] == "MODEL_AUTONOMOUS"
    assert policy["allowed_responses"] == [
        "RESOLVE_EVIDENCE_GAP",
        "CHANGE_METHODOLOGY",
        "REDIRECT_ATTENTION",
    ]
    assert policy["does_not_require_trade"] is True
    assert "repeats across cycles without material new information" in text
    assert "method or tool you select" in text
    assert "replace the methodology" in text
    assert "redirect attention to a different opportunity" in text
    assert "material new information or positive expected information value" in text
    assert "does not prescribe" in text
    for forbidden in (
        "host-selected method",
        "must trade",
        "required to trade",
        "mandatory trade",
    ):
        assert forbidden not in text, forbidden


def test_instrument_coverage_diagnostics_preserve_model_choice():
    text = instruction_text(charter()).lower()
    assert (
        "persistent non-examination of an available instrument family is diagnostic evidence"
        in text
    )
    assert "you remain free to continue excluding that family" in text
    assert "does not require uniform coverage or a trade" in text
    assert "you must research options" not in text
    assert "you must trade options" not in text


def test_objective_salience_broadens_attention_without_prescribing_instruments():
    text = instruction_text(charter()).lower()

    assert "effective sleeve capital reported in the current bundle" in text
    assert "liquid large-cap stocks" in text
    assert "liquid options" in text
    assert "you decide whether and how broadly to compare" in text
    assert "you must research large-cap stocks" not in text
    assert "you must research options" not in text


def test_counterfactual_ritual_is_no_longer_prescribed():
    text = instruction_text(charter()).lower()
    assert "counterfactual challenge" not in text
    assert "before concluding no_trade" not in text


def test_no_trade_validity_is_unconditional_as_local_decision():
    m = charter()["mandate"]
    assert m["no_trade_is_allowed"] is True
    assert m["no_trade_remains_valid"] is True
    text = instruction_text(charter()).lower()
    assert "no_trade is a valid local decision whenever it is preferable" in text
    # The old conditional-validity wording must be gone.
    assert "no_trade is valid only when" not in text


def test_economic_accountability_applies_to_both_sleeves_without_forcing_trades():
    payload = charter()
    contract = payload["mandate"]["economic_accountability_contract"]

    assert contract["applies_to_sleeves"] == [
        "REGULAR_SLEEVE",
        "CONTINUOUS_SLEEVE",
    ]
    assert contract["separate_capital_and_economics"] is True
    assert contract["minimum_trade_count"] is None
    assert contract["host_strategy_prescription"] is False
    assert contract["candidate_fabrication_prohibited"] is True
    assert contract["incomplete_evidence_must_be_labeled"] is True

    text = instruction_text(payload).lower()
    assert "assess each sleeve separately" in text
    assert "strongest alternatives actually examined" in text
    assert "spread, commissions, fees" in text
    assert "evidence expiry" in text
    assert "next recheck trigger" in text
    assert "change methodology" in text
    assert "do not fabricate candidates" in text
    assert "minimum trade count" in text
    assert "must trade" not in text


def test_accountability_uses_existing_process_feedback_without_prescribing_method():
    payload = charter()
    contract = payload["mandate"]["economic_accountability_contract"]

    assert contract["feedback_sources"] == [
        "autonomous_process_observation",
        "instrument_family_coverage",
        "regret_observations_and_outcomes_when_present",
        "sleeve_equity_fees_and_realized_pnl",
    ]
    assert contract["methodology_selection"] == "MODEL_AUTONOMOUS"
    assert contract["research_cadence"] == "MODEL_SELECTED_BY_EXPECTED_INFORMATION_VALUE"
    assert contract["decision_quality_not_activity"] is True


# ---------------------------------------------------------------------------
# 5. Broad legal research access
# ---------------------------------------------------------------------------


def test_broad_research_access_with_explicit_prohibitions():
    payload = charter()
    text = json.dumps(payload).lower()
    assert "legally permissible" in text
    assert "paid subscriptions" in text
    assert "financial costs" in text
    assert "expose credentials" in text


def test_immutable_boundaries_are_listed_as_environmental_constraints():
    m = charter()["mandate"]
    constraints = m["immutable_environmental_constraints"]
    for boundary in (
        "PAPER account only",
        "LIVE execution prohibited",
        "experimental capital boundary",
        "kill switch",
        "execution authorization",
        "audit integrity",
    ):
        assert any(boundary in item for item in constraints), boundary
    assert m["may_not_modify_boundaries_to_improve_objective"] is True


# ---------------------------------------------------------------------------
# 9. Research continuity
# ---------------------------------------------------------------------------


def test_research_continuity_capability_is_visible():
    text = json.dumps(charter()).lower()
    assert "persist the research objective" in text
    assert "resume" in text
    # It must be a capability, not a duty.
    assert "you must persist" not in text


# ---------------------------------------------------------------------------
# 22. Schema: strategy-prescriptive fields become optional
# ---------------------------------------------------------------------------


def test_proposal_catalyst_and_why_now_are_optional():
    base = dict(
        thesis="t",
        symbol="AAPL",
        sec_type="STK",
        direction="LONG",
        action="BUY",
        quantity="1",
        order_type="MKT",
        capital_required="100",
        maximum_loss="100",
        loss_is_bounded=True,
        probability_profit="0.5",
        probability_loss="0.5",
        expected_gain="10",
        expected_loss="9",
        expected_value="0.5",
        expected_holding_period="1 day",
        entry_condition="e",
        invalidation_condition="i",
        exit_plan="x",
        alternatives_considered=[],
        evidence_used=[],
        disconfirming_evidence=[],
        confidence="0.6",
    )
    proposal = AutonomousTradeProposal(**base)
    assert proposal.catalyst is None
    assert proposal.why_now is None
    # And they remain valid when supplied.
    supplied = AutonomousTradeProposal(**{**base, "catalyst": "c", "why_now": "w"})
    assert supplied.catalyst == "c"


# ---------------------------------------------------------------------------
# 11/12 residual mandate fields
# ---------------------------------------------------------------------------


def test_mandate_keeps_hard_boundary_fields():
    m = charter()["mandate"]
    assert m["capital_can_be_fully_lost"] is True
    assert m["fixed_percent_risk_limits"] is False
    assert m["broker_and_account_permissions_are_authoritative"] is True
    assert "maximum experiment liability" in m["only_external_capital_boundary"]


def test_prompt_is_hashable_canonical_json():
    payload = charter()
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    assert json.loads(encoded) is not None
