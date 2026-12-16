from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.continuity_models import TimeInForce
from ibkr_paper_30d.autonomous_research import (
    AdvisoryPriorAttribution,
    AutonomousOpenOrderAction,
    CodexAutonomousCLIProvider,
    AutonomousPositionAction,
    AutonomousResearchLoop,
    AutonomousTradeProposal,
    AutonomousTurn,
    AutonomousTurnMode,
    EconomicCandidateAssessment,
    EconomicDecisionAccountability,
    MethodFamilyResearchAssessment,
    ProposalValidation,
    ResearchPhase,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
    SleeveEconomicAccountability,
    validate_multi_sleeve_payload,
)
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
from ibkr_paper_30d.trader_invocation import InvocationRequest, TraderDecision, TraderInputBundle
from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox


class SequenceProvider:
    def __init__(self, turns):
        self.turns = list(turns)
        self.histories = []

    def next_turn(self, request, bundle, history, toolbox_manifest):
        self.histories.append(list(history))
        return self.turns.pop(0)


class FakeToolbox:
    def __init__(self, *, validation=True):
        self.requests = []
        self.validation = validation
        self.open_order_validations = []

    def manifest(self):
        return [{"tool": item.value} for item in ResearchTool]

    def execute(self, request, bundle):
        self.requests.append(request)
        return ResearchResult(
            request_id=request.request_id,
            tool=request.tool,
            success=True,
            data={"discovered_symbol": "NVDA", "source": "fake-broker"},
        )

    def validate_proposal(self, proposal, bundle):
        return ProposalValidation(
            passed=self.validation,
            reason_codes=() if self.validation else ("BROKER_FEASIBILITY_FAILED",),
            broker_evidence={"what_if": "PASS" if self.validation else "BLOCK"},
        )

    def validate_position_action(self, action, bundle, decision):
        return ProposalValidation(
            passed=self.validation,
            reason_codes=() if self.validation else ("POSITION_ACTION_BLOCKED",),
            broker_evidence={"position_action": decision.value},
        )

    def validate_open_order_action(self, action, bundle, decision):
        self.open_order_validations.append((action, decision))
        return ProposalValidation(
            passed=self.validation,
            reason_codes=() if self.validation else ("OPEN_ORDER_ACTION_BLOCKED",),
            broker_evidence={"decision": decision.value},
        )


def _economic_accountability() -> EconomicDecisionAccountability:
    now = datetime(2026, 10, 28, 13, 10, tzinfo=timezone.utc)
    return EconomicDecisionAccountability(
        sleeves=[
            SleeveEconomicAccountability(
                capital_sleeve=CapitalSleeve.REGULAR_SLEEVE,
                availability="AVAILABLE",
                strongest_alternatives_examined=[
                    EconomicCandidateAssessment(
                        symbol="SLB",
                        sec_type="STK",
                        disposition="MONITOR_EXISTING",
                        gross_expected_value=None,
                        estimated_total_costs=None,
                        net_expected_value=None,
                        estimate_basis="Current position evidence does not support a precise EV.",
                        reason="Existing position remains above invalidation.",
                        evidence_refs=["bundle:market_data_snapshot"],
                    )
                ],
                no_identifiable_candidate=False,
                incomplete_evidence=["Expected value remains interval-valued."],
                evidence_as_of_utc=now,
                evidence_expires_at_utc=None,
                staleness_condition="SLB crosses the model-selected invalidation level.",
                next_recheck_trigger="Next material price or news change.",
                methodology_assessment="PRODUCTIVE",
                methodology_change=None,
                decision_scope="METHOD_FAMILY_ONLY",
                quality_verdict="LIMITED",
                method_family_assessments=[
                    MethodFamilyResearchAssessment(
                        method_family="POSITION_MONITORING",
                        conclusion="Current bundle evidence supports the bounded conclusion.",
                        evidence_refs=["bundle:market_data_snapshot"],
                        after_cost_evidence="NONE",
                    )
                ],
                after_cost_evidence="NONE",
            ),
            SleeveEconomicAccountability(
                capital_sleeve=CapitalSleeve.CONTINUOUS_SLEEVE,
                availability="AVAILABLE",
                strongest_alternatives_examined=[],
                no_identifiable_candidate=True,
                incomplete_evidence=["No candidate survived the current screen."],
                evidence_as_of_utc=now,
                evidence_expires_at_utc=datetime(
                    2026, 10, 28, 13, 25, tzinfo=timezone.utc
                ),
                staleness_condition="Price or volume regime changes materially.",
                next_recheck_trigger="At evidence expiry or an earlier regime change.",
                methodology_assessment="ADAPT",
                methodology_change="Broaden the next screen beyond the prior three symbols.",
                decision_scope="METHOD_FAMILY_ONLY",
                quality_verdict="LIMITED",
                method_family_assessments=[
                    MethodFamilyResearchAssessment(
                        method_family="CONTINUOUS_DISCOVERY",
                        conclusion="Current bundle evidence supports only a bounded conclusion.",
                        evidence_refs=["bundle:market_data_snapshot"],
                        after_cost_evidence="NONE",
                    )
                ],
                after_cost_evidence="NONE",
            ),
        ],
        aggregate_assessment="Preserve the regular position while adapting continuous discovery.",
    )


def test_economic_accountability_requires_distinct_records_for_both_sleeves():
    accountability = _economic_accountability()

    assert [item.capital_sleeve for item in accountability.sleeves] == [
        CapitalSleeve.REGULAR_SLEEVE,
        CapitalSleeve.CONTINUOUS_SLEEVE,
    ]
    with pytest.raises(ValidationError, match="both sleeves exactly once"):
        EconomicDecisionAccountability(
            sleeves=[accountability.sleeves[0], accountability.sleeves[0]],
            aggregate_assessment="Duplicate sleeve is invalid.",
        )


def test_economic_accountability_never_requires_fabricated_candidate():
    continuous = _economic_accountability().sleeves[1]

    assert continuous.no_identifiable_candidate is True
    assert continuous.strongest_alternatives_examined == []
    with pytest.raises(ValidationError, match="no_identifiable_candidate"):
        continuous.model_copy(
            update={"strongest_alternatives_examined": [
                _economic_accountability().sleeves[0].strongest_alternatives_examined[0]
            ]}
        ).model_validate(
            {
                **continuous.model_dump(mode="python"),
                "strongest_alternatives_examined": [
                    _economic_accountability().sleeves[0].strongest_alternatives_examined[0]
                ],
            }
        )


def test_legacy_economic_records_receive_non_fabricated_classification_defaults():
    legacy_proposal = proposal().model_dump(mode="python")
    legacy_candidate = _economic_accountability().sleeves[0].strongest_alternatives_examined[0].model_dump(
        mode="python"
    )

    parsed_proposal = AutonomousTradeProposal.model_validate(legacy_proposal)
    parsed_candidate = EconomicCandidateAssessment.model_validate(legacy_candidate)

    assert parsed_proposal.method_family == "UNCLASSIFIED"
    assert parsed_candidate.method_family == "UNCLASSIFIED"
    assert parsed_candidate.direction == "UNKNOWN"


def test_prompt_requests_stable_model_authored_method_family_without_prescribing_one():
    value = bundle()

    payload = CodexAutonomousCLIProvider._prompt_payload(request(value), value, [], [])
    contract = payload["output_contract"]["economic_accountability"]

    assert "stable method_family" in contract
    assert "do not rename" in contract
    assert payload["mandate"]["predefined_strategy_family"] is False


def test_prompt_requires_acquisition_or_exact_actionable_information_gap():
    value = bundle()

    payload = CodexAutonomousCLIProvider._prompt_payload(request(value), value, [], [])
    contract = payload["output_contract"]["economic_accountability"]

    assert "OBTAINABLE_NOW" in contract
    assert "OWNER_OR_PROVIDER_REQUIRED" in contract
    assert "exact field or dataset" in contract
    assert "METHOD_FAMILY_ONLY" in contract
    assert "GLOBAL_OPPORTUNITY_SET" in contract
    assert "SESSION_UNAVAILABLE" in contract
    assert "does not require a trade" in contract
    assert payload["mandate"]["predefined_strategy_family"] is False


def test_prompt_publishes_exact_host_evidence_reference_syntax():
    value = bundle()

    payload = CodexAutonomousCLIProvider._prompt_payload(request(value), value, [], [])
    contract = payload["output_contract"]["economic_accountability"]

    assert "Use only these exact bundle evidence_refs" in contract
    assert (
        "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE"
        in contract
    )
    assert (
        "bundle:multi_sleeve_portfolio.entry_eligibility.CONTINUOUS_SLEEVE"
        in contract
    )
    assert "MODELED requires a successful HISTORICAL_BARS" in contract
    assert "bundle:market_data_snapshot is context only" in contract
    assert "limited to the current decision cycle" in contract
    assert "a request_id from a prior cycle is not a valid evidence_ref" in contract


def test_prompt_explains_host_feedback_as_process_enforcement_not_trade_selection():
    value = bundle()
    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value),
        value,
        [],
        [],
        workspace_context={
            "economic_feedback_policy": {
                "schema": "CODEX_ECONOMIC_FEEDBACK_POLICY_V1",
                "status": "ACTIVE",
                "authority": "HOST_ENFORCED_PROCESS_ONLY",
                "adaptation_required": True,
                "quarantined_method_families": [],
                "does_not_require_trade": True,
            }
        },
    )

    instruction = payload["output_contract"]["economic_feedback_policy"]
    assert "host-enforced process discipline" in instruction
    assert "does not require a trade" in instruction
    assert "new proposals only" in instruction
    assert payload["mandate"]["predefined_strategy_family"] is False


def test_multi_sleeve_final_turn_requires_economic_accountability():
    value = _v4_bundle(
        legacy_equity="500", regular_equity="500", extended_equity="500"
    )
    missing = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.8",
        reasoning_summary="No positive net expectancy.",
        reason_codes=["NO_EDGE"],
    )
    complete = missing.model_copy(
        update={"economic_accountability": _economic_accountability()}
    )

    assert (
        AutonomousResearchLoop._validate_economic_accountability_turn(
            missing, bundle=value
        )
        == "ECONOMIC_ACCOUNTABILITY_REQUIRED"
    )
    assert (
        AutonomousResearchLoop._validate_economic_accountability_turn(
            complete, bundle=value
        )
        is None
    )


def test_v4_information_gate_blocks_in_loop_without_invoking_broker_tools():
    value = _v4_bundle(
        legacy_equity="500", regular_equity="500", extended_equity="500"
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.4",
        reasoning_summary="Unsupported no-trade conclusion.",
    )
    toolbox = FakeToolbox()

    outcome = AutonomousResearchLoop(SequenceProvider([final]), toolbox).run(
        request(value), value
    )

    assert outcome.accepted is False
    assert outcome.reason_codes == ("ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED",)
    assert toolbox.requests == []


def test_generic_research_loop_blocks_unadapted_final_turn_when_host_feedback_requires_change():
    value = bundle()
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.5",
        reasoning_summary="Repeated the prior method without changing it.",
        economic_accountability=_economic_accountability().model_copy(
            update={
                "sleeves": [
                    sleeve.model_copy(
                        update={
                            "methodology_assessment": "PRODUCTIVE",
                            "methodology_change": None,
                        }
                    )
                    for sleeve in _economic_accountability().sleeves
                ]
            }
        ),
    )
    provider = SequenceProvider([turn])
    provider.workspace_context = {
        "economic_feedback_policy": {
            "schema": "CODEX_ECONOMIC_FEEDBACK_POLICY_V1",
            "status": "ACTIVE",
            "adaptation_required": True,
            "quarantined_method_families": [],
        }
    }

    outcome = AutonomousResearchLoop(provider, FakeToolbox()).run(
        request(value), value
    )

    assert outcome.accepted is False
    assert outcome.reason_codes == (
        "ECONOMIC_FEEDBACK_ADAPTATION_REQUIRED:REGULAR_SLEEVE,CONTINUOUS_SLEEVE",
    )


def test_generic_research_loop_cannot_bypass_required_adaptation_by_omitting_accountability():
    value = bundle()
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.5",
        reasoning_summary="No accountability supplied.",
    )
    provider = SequenceProvider([turn])
    provider.workspace_context = {
        "economic_feedback_policy": {
            "schema": "CODEX_ECONOMIC_FEEDBACK_POLICY_V1",
            "status": "ACTIVE",
            "adaptation_required": True,
            "quarantined_method_families": [],
        }
    }

    outcome = AutonomousResearchLoop(provider, FakeToolbox()).run(
        request(value), value
    )

    assert outcome.accepted is False
    assert outcome.reason_codes == ("ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED",)

@pytest.mark.parametrize("embedded_success", [False, True])
@pytest.mark.parametrize("broker_success", [False, True])
def test_v4_feasibility_delivers_host_bindings_to_next_model_turn(embedded_success, broker_success):
    from ibkr_paper_30d.contract_ownership import canonical_contract_identity

    value = _v4_bundle(legacy_equity="500", regular_equity="500", extended_equity="500")
    value.multi_sleeve_portfolio["sleeve_authority_sha256"] = {"CONTINUOUS_SLEEVE": "a" * 64}
    value.contract_ownership_snapshot["projection_sha256"] = "b" * 64
    candidate = _extended_proposal("100")
    contract = {"conId": 756733, "secType": "STK", "currency": "USD", "exchange": "SMART"}
    evidence = {"contract": contract, "continuity_host_bindings": {
        "account_identity_sha256": "d" * 64,
        "canonical_contract_identity_v4": canonical_contract_identity(contract).model_dump(mode="json"),
    }}
    if embedded_success:
        evidence["success"] = True

    class BindingToolbox(FakeToolbox):
        def execute(self, request, bundle):
            return ResearchResult(request_id=request.request_id, tool=request.tool, success=broker_success, data=evidence)

    provider = SequenceProvider([
        AutonomousTurn(mode="RESEARCH", confidence="0.5", reasoning_summary="evaluate", research_requests=[
            ResearchRequest(request_id="what-if", tool="BROKER_FEASIBILITY", arguments={"proposal": candidate.model_dump(mode="json")}, purpose="validate")
        ]),
            AutonomousTurn(mode="FINAL", decision="NO_TRADE", confidence="0.5", reasoning_summary="retain cash", economic_accountability=_economic_accountability()),
    ])
    outcome = AutonomousResearchLoop(provider, BindingToolbox()).run(request(value), value)
    assert outcome.accepted is True
    delivered = next(event["payload"]["data"] for event in reversed(provider.histories[1])
                     if event["type"] == "research_result")
    assert any(event["type"] == "source_provenance" for event in provider.histories[1])
    if not broker_success:
        assert "continuity_v4_host_bindings" not in delivered
        return
    assert delivered["continuity_v4_host_bindings"]["sleeve_authority_sha256"] == "a" * 64
    assert delivered["continuity_v4_host_bindings"]["ownership_projection_sha256"] == "b" * 64
    assert delivered["continuity_proposal_sha256"] == sha256_json(candidate)
    assert "next_decision_deadline_utc" not in delivered["continuity_v4_host_bindings"]


def bundle(equity="500.00"):
    return TraderInputBundle(
        decision_cycle_id="cycle-autonomous-1",
        utc_timestamp="2026-09-20T20:00:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": equity},
        broker_account_snapshot={"buying_power": equity},
        positions_snapshot=[],
        open_orders_snapshot=[],
        risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
        kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"},
        candidate_screen_results=[{"symbol": "SPY"}],
        relevant_previous_immutable_decisions=[],
        process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1",
        benchmark_state={},
    )


def request(value):
    return InvocationRequest(
        decision_cycle_id=value.decision_cycle_id,
        invocation_id="inv-autonomous-1",
        utc_timestamp="2026-09-20T20:00:01Z",
        requested_model="gpt-5.5",
        actual_model="gpt-5.5",
        model_configuration={"mode": "autonomous_research"},
        reasoning_effort="high",
        input_bundle_sha256=value.sha256,
        risk_policy_version="AGGRESSIVE_CAPITAL_BOUNDARY_V1",
        experiment_id="paper-30d",
        invocation_trigger="SCHEDULED_SCAN",
        timeout_seconds=60,
    )


def proposal(maximum_loss="500.00", symbol="NVDA"):
    return AutonomousTradeProposal(
        thesis="Autonomously discovered asymmetric opportunity",
        catalyst="Market-specific catalyst discovered during research",
        symbol=symbol,
        sec_type="OPT",
        direction="LONG",
        action="BUY",
        quantity="1",
        order_type="LMT",
        limit_price="4.50",
        expiry="20261016",
        strike="200",
        right="C",
        legs=[],
        capital_required="450.00",
        maximum_loss=maximum_loss,
        loss_is_bounded=True,
        probability_profit="0.55",
        probability_loss="0.45",
        expected_gain="650.00",
        expected_loss="500.00",
        expected_value="132.50",
        expected_reward_risk="1.30",
        expected_holding_period="1-5 days",
        entry_condition="Liquidity and price remain acceptable",
        invalidation_condition="Catalyst or price thesis invalidates",
        exit_plan="Dynamic exit based on thesis and payoff",
        why_now="Current opportunity set is favorable",
        alternatives_considered=["cash", "shares", "vertical spread"],
        evidence_used=["scanner", "quote", "option chain"],
        disconfirming_evidence=["event risk"],
        confidence="0.72",
    )


def test_v4_payload_requires_explicit_sleeve_and_family_bindings():
    value = bundle().model_copy(
        update={
            "multi_sleeve_portfolio": {"schema": "MULTI_SLEEVE_PORTFOLIO_V4"},
            "contract_ownership_snapshot": {"contract_sleeves": {}},
            "product_capability_snapshot": {"families": []},
        }
    )
    assert validate_multi_sleeve_payload(value, proposal()) == "V4_SLEEVE_BINDING_REQUIRED"
    bound = proposal().model_copy(
        update={
            "capital_sleeve": CapitalSleeve.EXTENDED_SLEEVE,
            "product_family_sha256": "f" * 64,
        }
    )
    assert (
        validate_multi_sleeve_payload(value, bound)
        == "V4_ENTRY_ELIGIBILITY_REQUIRED"
    )
    value = value.model_copy(
        update={
            "multi_sleeve_portfolio": {
                "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
                "entry_eligibility": {
                    "CONTINUOUS_SLEEVE": {
                        "status": "PASS",
                        "eligible_family_sha256": ["f" * 64],
                    }
                },
            }
        }
    )
    assert validate_multi_sleeve_payload(value, bound) is None


def test_unknown_sleeve_and_durable_ownership_mismatch_block():
    with pytest.raises(ValidationError):
        AutonomousTradeProposal.model_validate(
            {**proposal().model_dump(), "capital_sleeve": "UNKNOWN"}
        )
    value = bundle().model_copy(
        update={
            "multi_sleeve_portfolio": {"schema": "MULTI_SLEEVE_PORTFOLIO_V4"},
            "contract_ownership_snapshot": {
                "contract_sleeves": {"756733": "REGULAR_SLEEVE"}
            },
            "product_capability_snapshot": {"families": []},
        }
    )
    action = open_order_action().model_copy(
        update={
            "capital_sleeve": CapitalSleeve.EXTENDED_SLEEVE,
            "product_family_sha256": "f" * 64,
        }
    )
    assert validate_multi_sleeve_payload(value, action) == "DURABLE_OWNERSHIP_SLEEVE_MISMATCH"


def open_order_action(**updates):
    values = {
        "order_ref": "codex-ibkr-paper-30d-a-cycle",
        "order_id": 41,
        "perm_id": 9001,
        "client_id": 19761,
        "contract_id": 756733,
        "observed_state_sha256": "a" * 64,
        "new_total_quantity": None,
        "new_limit_price": None,
        "reason": "The resting order no longer has acceptable expected value.",
    }
    values.update(updates)
    return AutonomousOpenOrderAction(**values)


def test_v3_context_requires_plan_for_proposal_and_modification():
    value = bundle().model_copy(
        update={"continuity_context": {"authority_contract_required": True}}
    )
    propose = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=proposal(),
        confidence="0.8",
        reasoning_summary="Candidate selected.",
        reason_codes=["EDGE_FOUND"],
    )
    proposed = AutonomousResearchLoop(
        SequenceProvider([propose]), FakeToolbox()
    ).run(request(value), value)
    assert proposed.accepted is False
    assert proposed.reason_codes == ("CONTINUITY_PLAN_REQUIRED",)

    modified = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.MODIFY_ORDER,
        open_order_action=open_order_action(new_limit_price="4.25"),
        confidence="0.8",
        reasoning_summary="Modify exact resting order.",
        reason_codes=["ORDER_REVIEWED"],
    )
    outcome = AutonomousResearchLoop(
        SequenceProvider([modified]), FakeToolbox()
    ).run(request(value), value)
    assert outcome.accepted is False
    assert outcome.reason_codes == ("CONTINUITY_PLAN_REQUIRED",)


class HostBindingToolbox(FakeToolbox):
    def __init__(self, bindings):
        super().__init__()
        self.bindings = bindings

    def validate_proposal(self, proposal, bundle):
        return ProposalValidation(
            passed=True,
            reason_codes=(),
            broker_evidence={
                "what_if": {
                    "success": True,
                    "continuity_host_bindings": self.bindings,
                }
            },
        )


def _new_proposal_continuity_turn(value, continuity_plan_factory, **binding_updates):
    invocation = request(value)
    selected = proposal()
    proposal_sha256 = sha256_json(selected)
    binding = {
        "binding_type": "NEW_PROPOSAL",
        "account_identity_sha256": "a" * 64,
        "order_ref": "codex-ibkr-paper-30d-a-autonomous-1",
        "client_order_id": "client-cycle-autonomous-1",
        "ibkr_order_id": None,
        "perm_id": None,
        "execution_client_id": 19761,
        "contract_identity_sha256": "c" * 64,
        "action": "BUY",
        "order_type": "LMT",
        "original_total_quantity": "1",
        "original_limit_price": "4.50",
        "original_tif": "DAY",
        "original_good_till_date_utc": None,
        "original_order_state_sha256": None,
        "original_intent_sha256": proposal_sha256,
        "proposal_sha256": proposal_sha256,
    }
    binding.update(binding_updates)
    plan = continuity_plan_factory(
        decision_cycle_id=invocation.decision_cycle_id,
        invocation_id=invocation.invocation_id,
        input_bundle_sha256=value.sha256,
        created_by_model=invocation.actual_model,
        model_attestation_sha256=sha256_json(
            {"actual_model": invocation.actual_model}
        ),
        order_binding=binding,
    )
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=selected,
        continuity_plan=plan,
        confidence="0.8",
        reasoning_summary="Submit the selected proposal with exact host bindings.",
        reason_codes=["EDGE_FOUND"],
    )
    return invocation, turn


@pytest.mark.parametrize(
    ("binding_updates", "broker_updates"),
    [
        ({"order_ref": "cycle-model-invented"}, {}),
        ({"execution_client_id": 0}, {}),
        ({"account_identity_sha256": "b" * 64}, {}),
        ({"contract_identity_sha256": "d" * 64}, {}),
        ({}, {"contract_identity_sha256": "d" * 64}),
    ],
)
def test_new_proposal_requires_exact_host_infrastructure_bindings(
    continuity_plan_factory, binding_updates, broker_updates
):
    value = bundle().model_copy(
        update={"continuity_context": {"authority_contract_required": True}}
    )
    invocation, turn = _new_proposal_continuity_turn(
        value, continuity_plan_factory, **binding_updates
    )
    expected = {
        "account_identity_sha256": "a" * 64,
        "contract_identity_sha256": "c" * 64,
        "execution_client_id": 19761,
    }
    expected.update(broker_updates)

    outcome = AutonomousResearchLoop(
        SequenceProvider([turn]), HostBindingToolbox(expected)
    ).run(invocation, value)

    assert outcome.accepted is False
    assert outcome.reason_codes == ("CONTINUITY_PLAN_HOST_BINDING_MISMATCH",)


def test_new_proposal_with_exact_host_infrastructure_bindings_is_accepted(
    continuity_plan_factory,
):
    value = bundle().model_copy(
        update={"continuity_context": {"authority_contract_required": True}}
    )
    invocation, turn = _new_proposal_continuity_turn(value, continuity_plan_factory)
    expected = {
        "account_identity_sha256": "a" * 64,
        "contract_identity_sha256": "c" * 64,
        "execution_client_id": 19761,
    }

    outcome = AutonomousResearchLoop(
        SequenceProvider([turn]), HostBindingToolbox(expected)
    ).run(invocation, value)

    assert outcome.accepted is True
    assert outcome.continuity_plan == turn.continuity_plan


def test_cancel_turn_forbids_continuity_plan_even_before_execution(
    continuity_plan_factory,
):
    plan = continuity_plan_factory()
    with pytest.raises(ValidationError, match="cannot create continuity"):
        AutonomousTurn(
            mode=AutonomousTurnMode.FINAL,
            decision=TraderDecision.CANCEL_ORDER,
            open_order_action=open_order_action(),
            continuity_plan=plan,
            confidence="0.8",
            reasoning_summary="Cancel exact order.",
            reason_codes=["ORDER_REVIEWED"],
        )


@pytest.mark.parametrize('mandatory', [False, True])
def test_no_trade_plan_requires_exact_owned_order_and_provenance(
    continuity_plan_factory, mandatory,
):
    open_order = {
        "orderRef": "order-78",
        "orderId": 78,
        "permId": 225256222,
        "clientId": 17,
        "contract": {"conId": 756733},
    }
    value = (_mandatory_selection_bundle() if mandatory else bundle()).model_copy(
        update={
            "open_orders_snapshot": [open_order],
            "continuity_context": {"authority_contract_required": True},
        }
    )
    invocation = request(value)
    plan = continuity_plan_factory(
        decision_cycle_id=invocation.decision_cycle_id,
        invocation_id=invocation.invocation_id,
        input_bundle_sha256=value.sha256,
        created_by_model=invocation.actual_model,
        model_attestation_sha256=sha256_json(
            {"actual_model": invocation.actual_model}
        ),
    )
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        continuity_plan=plan,
        confidence="0.8",
        reasoning_summary="Create exact continuity authority for the owned order.",
        reason_codes=["ORDER_CONTINUITY_AUTHORED"],
        economic_accountability=_economic_accountability() if mandatory else None,
    )
    outcome = AutonomousResearchLoop(
        SequenceProvider([turn]), FakeToolbox()
    ).run(invocation, value)
    assert outcome.accepted is True, outcome.reason_codes
    assert outcome.continuity_plan == plan

    mismatched = plan.model_copy(
        update={
            "order_binding": plan.order_binding.model_copy(
                update={"perm_id": 999999}
            )
        }
    )
    bad_turn = turn.model_copy(update={"continuity_plan": mismatched})
    blocked = AutonomousResearchLoop(
        SequenceProvider([bad_turn]), FakeToolbox()
    ).run(invocation, value)
    assert blocked.accepted is False
    assert blocked.reason_codes == ("CONTINUITY_PLAN_ORDER_BINDING_MISMATCH",)


def test_cancel_order_requires_target_and_forbids_modification_fields():
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.CANCEL_ORDER,
        proposal=None,
        position_action=None,
        open_order_action=open_order_action(),
        confidence="0.8",
        reasoning_summary="Cancel the stale resting order.",
        reason_codes=["EDGE_DECAYED"],
    )

    assert turn.open_order_action.order_id == 41
    invalid = turn.model_dump(mode="json")
    invalid["open_order_action"]["new_limit_price"] = "9.50"
    with pytest.raises(ValidationError):
        AutonomousTurn.model_validate(invalid)


def test_modify_order_requires_an_effective_change():
    with pytest.raises(ValidationError):
        AutonomousTurn(
            mode=AutonomousTurnMode.FINAL,
            research_requests=[],
            decision=TraderDecision.MODIFY_ORDER,
            proposal=None,
            position_action=None,
            open_order_action=open_order_action(),
            confidence="0.8",
            reasoning_summary="No actual change.",
            reason_codes=[],
        )


@pytest.mark.parametrize("field", ["new_total_quantity", "new_limit_price"])
def test_open_order_action_rejects_positive_infinity(field):
    with pytest.raises(ValidationError):
        open_order_action(**{field: "Infinity"})


@pytest.mark.parametrize(
    ("decision", "action"),
    [
        (TraderDecision.CANCEL_ORDER, open_order_action()),
        (
            TraderDecision.MODIFY_ORDER,
            open_order_action(new_total_quantity="1", new_limit_price="9.50"),
        ),
    ],
)
def test_research_loop_validates_open_order_actions(decision, action):
    value = bundle().model_copy(
        update={
            "open_orders_snapshot": [
                {
                    "orderRef": action.order_ref,
                    "orderId": action.order_id,
                    "state_sha256": action.observed_state_sha256,
                }
            ]
        }
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=decision,
        proposal=None,
        position_action=None,
        open_order_action=action,
        confidence="0.8",
        reasoning_summary="Manage the resting experiment order.",
        reason_codes=["RESTING_ORDER_MANAGEMENT"],
    )
    base = FakeToolbox()
    toolbox = AutonomyToolbox(base, None)

    outcome = AutonomousResearchLoop(SequenceProvider([final]), toolbox).run(
        request(value), value
    )

    assert outcome.accepted is True
    assert outcome.open_order_action == action
    assert base.open_order_validations == [(action, decision)]


def test_blocked_open_order_action_falls_back_to_no_trade():
    value = bundle()
    action = open_order_action(new_limit_price="9.50")
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.MODIFY_ORDER,
        proposal=None,
        position_action=None,
        open_order_action=action,
        confidence="0.8",
        reasoning_summary="Reprice the resting order.",
        reason_codes=["RESTING_ORDER_MANAGEMENT"],
    )

    outcome = AutonomousResearchLoop(
        SequenceProvider([final]), FakeToolbox(validation=False)
    ).run(request(value), value)

    assert outcome.accepted is False
    assert outcome.decision == TraderDecision.NO_TRADE
    assert outcome.open_order_action is None
    assert outcome.reason_codes == ("OPEN_ORDER_ACTION_BLOCKED",)


def test_codex_can_research_then_trade_symbol_outside_frozen_candidates():
    value = bundle().model_copy(update={"candidate_screen_results": []})
    research = AutonomousTurn(
        mode=AutonomousTurnMode.RESEARCH,
        research_requests=[ResearchRequest(
            request_id="r1",
            tool=ResearchTool.MARKET_SCANNER,
            arguments={"scan_code": "TOP_PERC_GAIN"},
            purpose="Discover opportunities without a predefined symbol universe",
        )],
        decision=None,
        proposal=None,
        confidence="0.5",
        reasoning_summary="Need market-wide discovery first",
        reason_codes=["NEED_DISCOVERY"],
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=proposal(symbol="NVDA"),
        confidence="0.72",
        reasoning_summary="NVDA was discovered by research and passes the opportunity test",
        reason_codes=["AUTONOMOUS_DISCOVERY"],
    )
    provider = SequenceProvider([research, final])
    toolbox = FakeToolbox()

    outcome = AutonomousResearchLoop(provider, toolbox).run(request(value), value)

    assert outcome.accepted is True
    assert outcome.decision == TraderDecision.PROPOSE_TRADE
    assert outcome.proposal.symbol == "NVDA"
    assert value.candidate_screen_results == []
    assert toolbox.requests[0].tool == ResearchTool.MARKET_SCANNER
    assert provider.histories[1][1]["payload"]["data"]["discovered_symbol"] == "NVDA"


def test_native_prompt_mandate_preserves_unconstrained_discovery():
    value = bundle().model_copy(update={"candidate_screen_results": []})

    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, [], FakeToolbox().manifest()
    )

    assert payload["mandate"]["predefined_symbol_universe"] is False
    assert payload["mandate"]["predefined_strategy_family"] is False
    assert payload["mandate"]["broker_and_account_permissions_are_authoritative"] is True
    assert payload["bundle"]["candidate_screen_results"] == []
    assert "preferred_market" not in payload["mandate"]
    assert "preferred_symbol" not in payload["mandate"]
    assert payload["mandate"]["no_trade_remains_valid"] is True


def test_physical_canary_prompt_requests_one_honest_agent_selected_entry():
    directive = {
        "schema": "PHYSICAL_CANARY_DIRECTIVE_V1",
        "canary_id": "regular-e2e-1",
        "capital_sleeve": "REGULAR_SLEEVE",
        "state": "REQUESTED",
        "purpose": "TECHNICAL_E2E_VALIDATION",
    }
    value = bundle().model_copy(
        update={"physical_canary_directive": directive}
    )

    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, [], FakeToolbox().manifest()
    )

    canary = payload["technical_e2e_canary"]
    assert canary["directive"] == directive
    assert canary["target_sleeve"] == "REGULAR_SLEEVE"
    assert canary["maximum_new_entries"] == 1
    instruction = canary["instruction"].lower()
    assert "smallest practical" in instruction
    assert "liquid" in instruction
    assert "fresh quote" in instruction
    assert "ibkr what-if" in instruction
    assert "honest" in instruction
    assert "no_trade" in instruction
    assert "safety or feasibility" in instruction
    assert "autonomous management" in instruction
    for prescribed in ("spy", "qqq", "btc", "profit target", "stop loss"):
        assert prescribed not in instruction


def test_physical_canary_prompt_requires_exact_capability_without_prescribing_contract():
    directive = {
        "schema": "PHYSICAL_CANARY_DIRECTIVE_V1",
        "canary_id": "regular-opt-long-1",
        "capital_sleeve": "REGULAR_SLEEVE",
        "capability_target": "OPT_LONG",
        "state": "REQUESTED",
        "purpose": "TECHNICAL_E2E_VALIDATION",
    }
    value = bundle().model_copy(update={"physical_canary_directive": directive})

    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, [], FakeToolbox().manifest()
    )

    canary = payload["technical_e2e_canary"]
    assert canary["capability_target"] == "OPT_LONG"
    instruction = canary["instruction"]
    assert "single long option" in instruction.lower()
    assert "do not substitute" in instruction.lower()
    assert "PHYSICAL_CANARY_WAITING_FOR_SESSION_OPEN" in instruction
    for prescribed in ("spy", "qqq", "strike 500", "2026-11-20"):
        assert prescribed not in instruction.lower()


def test_physical_canary_prompt_describes_calendar_topology_without_prescribing_contract():
    directive = {
        "schema": "PHYSICAL_CANARY_DIRECTIVE_V1",
        "canary_id": "regular-calendar-1",
        "capital_sleeve": "REGULAR_SLEEVE",
        "capability_target": "BAG_CALENDAR",
        "state": "REQUESTED",
        "purpose": "TECHNICAL_E2E_VALIDATION",
    }
    value = bundle().model_copy(update={"physical_canary_directive": directive})

    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, [], FakeToolbox().manifest()
    )

    instruction = payload["technical_e2e_canary"]["instruction"].lower()
    assert "calendar" in instruction
    assert "same strike" in instruction
    assert "different expir" in instruction
    for prescribed in ("spy", "qqq", "strike 500", "2026-12-18"):
        assert prescribed not in instruction


def test_combo_canary_prioritizes_quote_and_what_if_before_the_final_turn():
    ordinary = bundle()
    manifest = FakeToolbox().manifest()
    ordinary_payload = CodexAutonomousCLIProvider._prompt_payload(
        request(ordinary), ordinary, [], manifest
    )
    canary_bundle = ordinary.model_copy(update={"physical_canary_directive": {
        "canary_id": "regular-credit-test",
        "capital_sleeve": "REGULAR_SLEEVE",
        "capability_target": "BAG_CREDIT_VERTICAL",
    }})
    canary_payload = CodexAutonomousCLIProvider._prompt_payload(
        request(canary_bundle), canary_bundle, [], manifest
    )
    assert "technical_e2e_canary" not in ordinary_payload
    assert ordinary_payload["output_contract"] == canary_payload["output_contract"]
    plan = canary_payload["technical_e2e_canary"]["bounded_research_plan"]
    terms = canary_payload["technical_e2e_canary"]["credit_order_convention"]
    assert "time_in_force DAY" in terms and "exact validated" in terms
    assert "OPTION_CHAIN" in plan[0]
    assert "QUOTE" in plan[1] and "qualifies" in plan[1]
    assert "BROKER_FEASIBILITY" in plan[2] and "before the final turn" in plan[2]
    assert "FINAL" in plan[3]
    assert "acquisition_attempt_refs" in plan[4]
    assert "do not invent a provider failure" in plan[4]


def test_continuity_prompt_explains_interim_actions_and_nonempty_contingencies():
    value = bundle()
    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, [], FakeToolbox().manifest()
    )
    instruction = payload["output_contract"]["continuity_instruction"]
    assert "REQUIRES_AGENT" in instruction and "interim_action" in instruction
    assert "contingencies must contain at least one" in instruction
    assert "expectations" in instruction and "maximum_execution_count" in instruction
    assert payload["continuity_contract"]["required_state_actions"] == [
        "UNFILLED", "PARTIALLY_FILLED", "FILLED", "PENDING_CANCEL",
        "CANCELLED", "REJECTED", "ABSENT",
    ]


def test_physical_canary_rejects_a_proposal_for_the_other_sleeve():
    value = _v4_bundle(
        legacy_equity="500.00",
        regular_equity="500.00",
        extended_equity="500.00",
    ).model_copy(
        update={
            "physical_canary_directive": {
                "schema": "PHYSICAL_CANARY_DIRECTIVE_V1",
                "canary_id": "regular-e2e-1",
                "capital_sleeve": "REGULAR_SLEEVE",
                "state": "REQUESTED",
                "purpose": "TECHNICAL_E2E_VALIDATION",
            }
        }
    )

    assert (
        validate_multi_sleeve_payload(value, _extended_proposal("100.00"))
        == "PHYSICAL_CANARY_SLEEVE_MISMATCH"
    )


def test_scoped_canary_management_requires_the_bound_contract_and_disallows_entries():
    action = open_order_action().model_copy(update={
        "capital_sleeve": CapitalSleeve.REGULAR_SLEEVE, "product_family_sha256": "f" * 64,
    })
    value = bundle().model_copy(update={
        "multi_sleeve_portfolio": {"schema": "MULTI_SLEEVE_PORTFOLIO_V4"},
        "contract_ownership_snapshot": {"contract_sleeves": {str(action.contract_id): "REGULAR_SLEEVE"}},
        "physical_canary_directive": {
            "management_only": True, "capital_sleeve": "REGULAR_SLEEVE",
            "managed_contract_id": action.contract_id,
        },
    })
    entry = proposal().model_copy(update={"capital_sleeve": CapitalSleeve.REGULAR_SLEEVE})
    assert validate_multi_sleeve_payload(value, entry) == "PHYSICAL_CANARY_MANAGEMENT_ONLY"
    assert validate_multi_sleeve_payload(value, action) is None
    wrong = action.model_copy(update={"contract_id": action.contract_id + 1})
    assert validate_multi_sleeve_payload(value, wrong) == "PHYSICAL_CANARY_CONTRACT_MISMATCH"
    entering = value.model_copy(update={
        "physical_canary_directive": {"management_only": False, "capital_sleeve": "REGULAR_SLEEVE"},
    })
    assert validate_multi_sleeve_payload(entering, action) == "PHYSICAL_CANARY_ENTRY_ONLY"


def test_full_experimental_equity_may_be_risked():
    value = bundle("500.00")
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=proposal(maximum_loss="500.00"),
        confidence="0.7",
        reasoning_summary="Full-equity risk is justified by the model",
        reason_codes=["AGGRESSIVE_SIZING"],
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(request(value), value)

    assert outcome.accepted is True
    assert outcome.proposal.maximum_loss == Decimal("500.00")


def test_production_shaped_proposal_reaches_wrapped_base_validator():
    value = bundle("500.00")
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=proposal(maximum_loss="500.00"),
        confidence="0.7",
        reasoning_summary="Production-shaped wrapped validation",
        reason_codes=["WRAPPER_REGRESSION"],
    )
    base = FakeToolbox()
    toolbox = AutonomyToolbox(base, None)

    outcome = AutonomousResearchLoop(SequenceProvider([final]), toolbox).run(
        request(value), value
    )

    assert outcome.accepted is True
    assert outcome.decision == TraderDecision.PROPOSE_TRADE
    assert outcome.broker_validation == {"what_if": "PASS"}


def test_loss_above_experimental_equity_is_blocked():
    value = bundle("500.00")
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=proposal(maximum_loss="500.01"),
        confidence="0.7",
        reasoning_summary="Too much liability",
        reason_codes=[],
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(request(value), value)

    assert outcome.accepted is False
    assert outcome.reason_codes == ("EXPERIMENT_CAPITAL_BOUNDARY",)


def _v4_bundle(*, legacy_equity: str, regular_equity: str, extended_equity: str):
    return bundle(legacy_equity).model_copy(
        update={
            "multi_sleeve_portfolio": {
                "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
                "sleeves": {
                    "regular": {"equity_usd": regular_equity},
                    "continuous": {"equity_usd": extended_equity},
                },
                "entry_eligibility": {
                    "REGULAR_SLEEVE": {
                        "status": "PASS",
                        "eligible_family_sha256": ["f" * 64],
                    },
                    "CONTINUOUS_SLEEVE": {
                        "status": "PASS",
                        "eligible_family_sha256": ["f" * 64],
                    },
                },
                "management_eligibility": {},
            },
            "contract_ownership_snapshot": {"contract_sleeves": {}},
            "product_capability_snapshot": {"families": []},
        }
    )


def _extended_proposal(maximum_loss: str):
    return proposal(maximum_loss=maximum_loss).model_copy(
        update={
            "capital_sleeve": CapitalSleeve.EXTENDED_SLEEVE,
            "product_family_sha256": "f" * 64,
        }
    )


@pytest.mark.parametrize(
    "sleeve",
    (CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE),
)
def test_v4_provider_may_select_either_eligible_sleeve(sleeve) -> None:
    value = _v4_bundle(
        legacy_equity="100.00",
        regular_equity="500.00",
        extended_equity="500.00",
    )
    selected = proposal(maximum_loss="100.00").model_copy(
        update={
            "capital_sleeve": sleeve,
            "product_family_sha256": "f" * 64,
        }
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=selected,
        confidence="0.7",
        reasoning_summary="The model selected the best currently eligible sleeve.",
        economic_accountability=_economic_accountability(),
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(
        request(value), value
    )

    assert outcome.accepted is True


def test_v4_new_entry_requires_exact_sleeve_and_family_eligibility() -> None:
    value = _v4_bundle(
        legacy_equity="500.00",
        regular_equity="500.00",
        extended_equity="500.00",
    )
    portfolio = dict(value.multi_sleeve_portfolio or {})
    portfolio["entry_eligibility"] = {
        **portfolio["entry_eligibility"],
        "CONTINUOUS_SLEEVE": {
            "status": "BLOCK",
            "reason_codes": ["FAMILY_SESSION_CLOSED"],
            "eligible_family_sha256": [],
        },
    }
    value = value.model_copy(update={"multi_sleeve_portfolio": portfolio})

    assert (
        validate_multi_sleeve_payload(value, _extended_proposal("100.00"))
        == "SLEEVE_ENTRY_NOT_ELIGIBLE"
    )


def test_v4_proposal_uses_selected_sleeve_equity_not_smaller_legacy_equity():
    value = _v4_bundle(
        legacy_equity="100.00",
        regular_equity="100.00",
        extended_equity="500.00",
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=_extended_proposal("400.00"),
        confidence="0.7",
        reasoning_summary="Use the selected extended sleeve only.",
        economic_accountability=_economic_accountability(),
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(
        request(value), value
    )

    assert outcome.accepted is True


def test_v4_proposal_blocks_against_selected_sleeve_not_larger_legacy_equity():
    value = _v4_bundle(
        legacy_equity="1000.00",
        regular_equity="700.00",
        extended_equity="300.00",
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=_extended_proposal("400.00"),
        confidence="0.7",
        reasoning_summary="Do not borrow authority from the legacy ledger.",
        economic_accountability=_economic_accountability(),
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(
        request(value), value
    )

    assert outcome.accepted is False
    assert outcome.reason_codes == ("EXPERIMENT_CAPITAL_BOUNDARY",)


def test_no_trade_remains_valid_after_autonomous_research():
    value = bundle()
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.NO_TRADE,
        proposal=None,
        confidence="0.8",
        reasoning_summary="No opportunity has positive enough terminal-equity expectation",
        reason_codes=["NO_EDGE_FOUND"],
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(request(value), value)

    assert outcome.accepted is True
    assert outcome.decision == TraderDecision.NO_TRADE


def test_unbounded_liability_is_blocked_by_loop_even_if_toolbox_would_accept():
    value = bundle("500.00")
    raw = proposal(maximum_loss="100.00").model_dump()
    raw["loss_is_bounded"] = False
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=AutonomousTradeProposal(**raw),
        confidence="0.7",
        reasoning_summary="Model considered an unbounded structure",
        reason_codes=[],
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(request(value), value)

    assert outcome.accepted is False
    assert outcome.reason_codes == ("UNBOUNDED_LIABILITY",)


def test_model_capital_estimate_does_not_override_broker_feasibility():
    value = bundle("500.00")
    raw = proposal(maximum_loss="400.00").model_dump()
    raw["capital_required"] = "900.00"
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=AutonomousTradeProposal(**raw),
        confidence="0.7",
        reasoning_summary="Model estimate is advisory; broker what-if is authoritative",
        reason_codes=[],
    )

    outcome = AutonomousResearchLoop(SequenceProvider([final]), FakeToolbox()).run(request(value), value)

    assert outcome.accepted is True
    assert outcome.decision == TraderDecision.PROPOSE_TRADE


def test_stale_market_gate_blocks_before_autonomous_provider_call():
    value = bundle("500.00").model_copy(update={"market_data_snapshot": {"gate_status": "BLOCK"}})
    provider = SequenceProvider([])

    outcome = AutonomousResearchLoop(provider, FakeToolbox()).run(request(value), value)

    assert outcome.accepted is False
    assert outcome.reason_codes == ("MARKET_DATA_GATE_BLOCK",)
    assert provider.histories == []


def test_open_certified_continuous_family_reaches_research_loop_after_regular_close():
    family = "a" * 64
    value = bundle("500.00").model_copy(update={
        "market_data_snapshot": {"gate_status": "BLOCK"},
        "multi_sleeve_portfolio": {"schema": "MULTI_SLEEVE_PORTFOLIO_V4", "entry_eligibility": {
            "CONTINUOUS_SLEEVE": {"status": "PASS", "eligible_family_sha256": [family]}}},
        "product_capability_snapshot": {"executable_family_sha256": [family], "families": [
            {"family_sha256": family, "status": "FULL_LIFECYCLE_VERIFIED", "executable": True}],
            "authenticated_sessions": {family: {"authenticated": True, "tradable_now": True,
                "eligible_sleeves": ["CONTINUOUS_SLEEVE"]}}}})
    final = AutonomousTurn(mode=AutonomousTurnMode.FINAL, decision=TraderDecision.NO_TRADE,
        confidence="0.8", reasoning_summary="No attractive opportunity.", reason_codes=["NO_EDGE"],
        economic_accountability=_economic_accountability())
    provider = SequenceProvider([final])
    outcome = AutonomousResearchLoop(provider, FakeToolbox()).run(request(value), value)
    assert outcome.accepted is True
    assert len(provider.histories) == 1


def test_stale_input_hash_blocks_before_autonomous_provider_call():
    value = bundle("500.00")
    bad_request = request(value).model_copy(update={"input_bundle_sha256": "0" * 64})
    provider = SequenceProvider([])

    outcome = AutonomousResearchLoop(provider, FakeToolbox()).run(bad_request, value)

    assert outcome.accepted is False
    assert outcome.reason_codes == ("INPUT_HASH_MISMATCH",)
    assert provider.histories == []


def test_research_loop_does_not_start_another_model_turn_after_invocation_deadline(
    monkeypatch,
):
    value = bundle("500.00")
    clock = [100.0]
    monkeypatch.setattr(
        "ibkr_paper_30d.autonomous_research.time.monotonic",
        lambda: clock[0],
    )
    research = AutonomousTurn(
        mode=AutonomousTurnMode.RESEARCH,
        research_requests=[
            ResearchRequest(
                request_id="deadline-research",
                tool=ResearchTool.MARKET_SCANNER,
                arguments={"scan_code": "TOP_PERC_GAIN"},
                purpose="Use the first turn's remaining invocation budget.",
            )
        ],
        confidence="0.5",
        reasoning_summary="Research is required before a final decision.",
        reason_codes=["NEED_RESEARCH"],
    )
    provider = SequenceProvider([research])

    class DeadlineExpiringToolbox(FakeToolbox):
        def execute(self, research_request, input_bundle):
            result = super().execute(research_request, input_bundle)
            clock[0] = 161.0
            return result

    invocation = request(value).model_copy(update={"timeout_seconds": 60})

    with pytest.raises(TimeoutError, match="autonomous research invocation timed out"):
        AutonomousResearchLoop(provider, DeadlineExpiringToolbox()).run(
            invocation, value
        )

    assert len(provider.histories) == 1


def test_research_loop_passes_only_remaining_invocation_budget_to_later_turns(
    monkeypatch,
):
    value = bundle("500.00")
    clock = [100.0]
    monkeypatch.setattr(
        "ibkr_paper_30d.autonomous_research.time.monotonic",
        lambda: clock[0],
    )
    research = AutonomousTurn(
        mode=AutonomousTurnMode.RESEARCH,
        research_requests=[
            ResearchRequest(
                request_id="remaining-budget-research",
                tool=ResearchTool.MARKET_SCANNER,
                arguments={"scan_code": "TOP_PERC_GAIN"},
                purpose="Consume part of the invocation budget.",
            )
        ],
        confidence="0.5",
        reasoning_summary="Research before final decision.",
        reason_codes=["NEED_RESEARCH"],
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.7",
        reasoning_summary="No opportunity clears costs.",
        reason_codes=["NO_EDGE"],
    )

    class RecordingProvider(SequenceProvider):
        def __init__(self, turns):
            super().__init__(turns)
            self.requests = []
            self.timeout_budgets = []

        def set_turn_timeout_budget(self, timeout_seconds):
            self.timeout_budgets.append(timeout_seconds)

        def next_turn(self, invocation, *args):
            self.requests.append(invocation)
            return super().next_turn(invocation, *args)

    class BudgetConsumingToolbox(FakeToolbox):
        def execute(self, research_request, input_bundle):
            result = super().execute(research_request, input_bundle)
            clock[0] = 130.0
            return result

    provider = RecordingProvider([research, final])
    invocation = request(value).model_copy(update={"timeout_seconds": 60})

    outcome = AutonomousResearchLoop(provider, BudgetConsumingToolbox()).run(
        invocation, value
    )

    assert outcome.accepted is True
    assert [item.timeout_seconds for item in provider.requests] == [60, 60]
    assert provider.timeout_budgets == [60, 30]


def test_research_loop_requires_a_final_decision_on_last_model_turn():
    value = bundle("500.00")
    research_turns = [
        AutonomousTurn(
            mode=AutonomousTurnMode.RESEARCH,
            research_requests=[
                ResearchRequest(
                    request_id=f"bounded-research-{index}",
                    tool=ResearchTool.MARKET_SCANNER,
                    arguments={"scan_code": "TOP_PERC_GAIN"},
                    purpose="Gather bounded decision evidence.",
                )
            ],
            confidence="0.5",
            reasoning_summary="Continue bounded research.",
            reason_codes=["NEED_RESEARCH"],
        )
        for index in range(3)
    ]
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.7",
        reasoning_summary="Available evidence does not justify a trade.",
        reason_codes=["NO_EDGE"],
    )

    class FinalTurnAwareProvider(SequenceProvider):
        def __init__(self, turns):
            super().__init__(turns)
            self.final_turn_requirements = []

        def set_final_turn_required(self, required):
            self.final_turn_requirements.append(required)

    provider = FinalTurnAwareProvider([*research_turns, final])

    outcome = AutonomousResearchLoop(provider, FakeToolbox(), max_rounds=4).run(
        request(value), value
    )

    assert outcome.accepted is True
    assert outcome.decision is TraderDecision.NO_TRADE
    assert provider.final_turn_requirements == [False, False, False, True]


def test_final_turn_records_declared_advisory_prior_attribution():
    value = bundle("500.00")
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.72",
        reasoning_summary="Cash dominates after current costs.",
        reason_codes=["NO_EDGE"],
        advisory_prior_attribution=AdvisoryPriorAttribution(
            status="CONSIDERED",
            considered_prior_ids=["TRADING_SKILL_KITS_ADVISORY_V1"],
            applied_prior_ids=[],
            rejected_prior_ids=[],
            impact_summary="Used its source hierarchy; no strategy rule was adopted.",
        ).model_dump_json(),
    )

    outcome = AutonomousResearchLoop(
        SequenceProvider([final]), FakeToolbox()
    ).run(request(value), value)

    events = [
        item for item in outcome.transcript
        if item["type"] == "research_prior_attribution"
    ]
    assert outcome.accepted is True
    assert len(events) == 1
    assert events[0]["payload"]["status"] == "CONSIDERED"
    assert events[0]["payload"]["prior_id"] == "TRADING_SKILL_KITS_ADVISORY_V1"


def test_final_turn_without_prior_attribution_remains_valid_and_observable():
    value = bundle("500.00")
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.72",
        reasoning_summary="Cash dominates after current costs.",
        reason_codes=["NO_EDGE"],
    )

    outcome = AutonomousResearchLoop(
        SequenceProvider([final]), FakeToolbox()
    ).run(request(value), value)

    events = [
        item for item in outcome.transcript
        if item["type"] == "research_prior_attribution"
    ]
    assert outcome.accepted is True
    assert len(events) == 1
    assert events[0]["payload"]["status"] == "UNDECLARED"


def test_malformed_advisory_attribution_never_invalidates_an_otherwise_valid_turn():
    value = bundle("500.00")
    final = AutonomousTurn.model_validate(
        {
            "mode": "FINAL",
            "decision": "NO_TRADE",
            "confidence": "0.72",
            "reasoning_summary": "Cash dominates after current costs.",
            "reason_codes": ["NO_EDGE"],
            "advisory_prior_attribution": "{not-valid-json",
        }
    )

    outcome = AutonomousResearchLoop(
        SequenceProvider([final]), FakeToolbox()
    ).run(request(value), value)

    events = [
        item for item in outcome.transcript
        if item["type"] == "research_prior_attribution"
    ]
    assert outcome.accepted is True
    assert events[0]["payload"]["status"] == "UNDECLARED"
    assert events[0]["payload"]["reason_code"] == "MALFORMED_ATTRIBUTION_IGNORED"


def test_advisory_attribution_has_a_supported_strict_output_schema():
    schema = CodexAutonomousCLIProvider.strict_output_schema()
    field = schema["properties"]["advisory_prior_attribution"]

    assert "anyOf" in field
    assert {item.get("type") for item in field["anyOf"]} == {"string", "null"}


def test_strict_output_schemas_have_no_defaults_or_ref_siblings():
    def violations(node, path=""):
        found = []
        if isinstance(node, dict):
            if "default" in node:
                found.append(f"{path}:default")
            if "$ref" in node and len(node) != 1:
                found.append(f"{path}:ref-sibling")
            for key, value in node.items():
                found.extend(violations(value, f"{path}/{key}"))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                found.extend(violations(value, f"{path}/{index}"))
        return found

    assert violations(CodexAutonomousCLIProvider.strict_output_schema()) == []
    assert violations(CodexAutonomousCLIProvider.canary_strict_output_schema()) == []


def test_codex_can_reduce_existing_position_autonomously():
    value = bundle("650.00").model_copy(update={
        "positions_snapshot": [
            {"symbol": "NVDA", "security_type": "STK", "quantity": "2"}
        ]
    })
    action = AutonomousPositionAction(
        symbol="NVDA",
        sec_type="STK",
        action="SELL",
        quantity="1",
        order_type="MKT",
        limit_price=None,
        contract_id=None,
        expiry=None,
        strike=None,
        right=None,
        reason="Reduce exposure because the original catalyst weakened",
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.REDUCE_POSITION,
        proposal=None,
        position_action=action,
        confidence="0.82",
        reasoning_summary="The position remains viable but no longer warrants full size.",
        reason_codes=["THESIS_WEAKENED"],
    )

    outcome = AutonomousResearchLoop(
        SequenceProvider([final]), AutonomyToolbox(FakeToolbox(), None)
    ).run(request(value), value)

    assert outcome.accepted is True
    assert outcome.decision == TraderDecision.REDUCE_POSITION
    assert outcome.position_action is not None
    assert outcome.position_action.quantity == Decimal("1")


def test_blocked_position_management_falls_back_to_monitor():
    value = bundle("650.00").model_copy(update={
        "positions_snapshot": [
            {"symbol": "NVDA", "security_type": "STK", "quantity": "2"}
        ]
    })
    action = AutonomousPositionAction(
        symbol="NVDA",
        sec_type="STK",
        action="SELL",
        quantity="2",
        order_type="MKT",
        limit_price=None,
        contract_id=None,
        expiry=None,
        strike=None,
        right=None,
        reason="Attempt close",
    )
    final = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.CLOSE_POSITION,
        proposal=None,
        position_action=action,
        confidence="0.9",
        reasoning_summary="Close the position.",
        reason_codes=["EXIT_NOW"],
    )

    outcome = AutonomousResearchLoop(
        SequenceProvider([final]), FakeToolbox(validation=False)
    ).run(request(value), value)

    assert outcome.accepted is False
    assert outcome.decision == TraderDecision.MONITOR_POSITION
    assert outcome.reason_codes == ("POSITION_ACTION_BLOCKED",)


def test_open_order_gtd_requires_aware_timestamp():
    base = {
        "order_ref": "codex-ibkr-paper-30d-a-order",
        "order_id": 41,
        "perm_id": 9001,
        "client_id": 19761,
        "contract_id": 756733,
        "observed_state_sha256": "1" * 64,
        "new_tif": "GTD",
        "reason": "Use the exact model-selected expiry.",
    }
    with pytest.raises(ValidationError, match="requires new_good_till_date_utc"):
        AutonomousOpenOrderAction.model_validate(base)
    with pytest.raises(ValidationError, match="timezone-aware"):
        AutonomousOpenOrderAction.model_validate(
            {**base, "new_good_till_date_utc": datetime(2026, 10, 1, 19, 30)}
        )
    value = AutonomousOpenOrderAction.model_validate(
        {
            **base,
            "new_good_till_date_utc": datetime(
                2026, 10, 1, 19, 30, tzinfo=timezone.utc
            ),
        }
    )
    assert value.new_tif.value == "GTD"


def _mandatory_selection_bundle():
    value = _v4_bundle(legacy_equity="500", regular_equity="500", extended_equity="500")
    return value.model_copy(update={
        "execution_realism_version": "IBKR_PAPER_WHATIF_AND_PAPER_EXECUTION_V1",
        "multi_sleeve_portfolio": {
            **value.multi_sleeve_portfolio,
            "paper_selection_policy": "REQUIRE_BEST_EXECUTABLE_PAPER_V1",
        },
    })


def _selection_turn(*, decision=TraderDecision.PROPOSE_TRADE, symbol="NVDA", **updates):
    accountability = _economic_accountability()
    original = accountability.sleeves[0]
    selected_proposal = proposal(maximum_loss="25").model_copy(update={
        "capital_sleeve": CapitalSleeve.REGULAR_SLEEVE,
        "product_family_sha256": "f" * 64,
        "expected_value": Decimal("-1"),
        "alternatives_considered": ["Direct stock"],
    })
    selected = original.strongest_alternatives_examined[0].model_copy(update={
        "symbol": symbol,
        "sec_type": "OPT",
        "direction": selected_proposal.direction,
        "disposition": "SELECTED_FOR_PAPER",
        "proposal_sha256": sha256_json(selected_proposal),
        "evidence_refs": [],
        "reason": "Options outrank the direct stock because downside is contractually bounded.",
    })
    return AutonomousTurn(
        mode="FINAL", decision=decision,
        proposal=selected_proposal if decision == TraderDecision.PROPOSE_TRADE else None,
        reasoning_summary="Compare both sleeves and prefer the option over the direct stock.",
        confidence="0.6",
        economic_accountability=accountability.model_copy(update={"sleeves": [
            original.model_copy(update={"strongest_alternatives_examined": [selected]}),
            accountability.sleeves[1],
        ]}),
    ).model_copy(update=updates)


@pytest.mark.parametrize("decision", [TraderDecision.NO_TRADE, TraderDecision.MONITOR_POSITION])
def test_paper_selection_rejects_passive_choice_in_eligible_cycle(decision):
    value = _mandatory_selection_bundle()
    turn = _selection_turn(decision=decision)
    outcome = AutonomousResearchLoop(SequenceProvider([turn]), FakeToolbox()).run(request(value), value)
    assert not outcome.accepted
    assert outcome.reason_codes == ("PAPER_CYCLE_ACTION_REQUIRED",)


def test_paper_selection_rejects_different_proposal_than_ranked_winner():
    value = _mandatory_selection_bundle()
    turn = _selection_turn(symbol="SPY")
    assert AutonomousResearchLoop._validate_economic_accountability_turn(
        turn, bundle=value,
    ) == "PAPER_SELECTION_PROPOSAL_MISMATCH"


def test_paper_selection_accepts_ranked_negative_estimate_and_keeps_broker_gate():
    value = _mandatory_selection_bundle()
    turn = _selection_turn()
    assert AutonomousResearchLoop._validate_economic_accountability_turn(turn, bundle=value) is None
    outcome = AutonomousResearchLoop(
        SequenceProvider([turn]), FakeToolbox(validation=False),
    ).run(request(value), value)
    assert not outcome.accepted
    assert outcome.reason_codes == ("BROKER_FEASIBILITY_FAILED",)
    executable = AutonomousResearchLoop(
        SequenceProvider([turn]), FakeToolbox(),
    ).run(request(value), value)
    assert executable.accepted
    assert executable.proposal == turn.proposal


@pytest.mark.parametrize("patch", [
    {"kill_switch_state": "KILL_SWITCH_TRIGGERED"},
    {"reconciliation_receipt": {"status": "BLOCK"}},
    {"physical_canary_directive": {"capital_sleeve": "REGULAR_SLEEVE"}},
    {"execution_realism_version": "PAPER_V1"},
])
def test_paper_selection_does_not_override_host_or_technical_canary(patch):
    value = _mandatory_selection_bundle().model_copy(update=patch)
    payload = CodexAutonomousCLIProvider._prompt_payload(request(value), value, [], [])
    assert "paper_trade_selection" not in payload["mandate"]


def test_paper_selection_no_demand_when_no_sleeve_is_eligible():
    value = _mandatory_selection_bundle()
    value = value.model_copy(update={"multi_sleeve_portfolio": {
        **value.multi_sleeve_portfolio, "entry_eligibility": {
            "REGULAR_SLEEVE": {"status": "BLOCK", "reason_codes": ["FAMILY_SESSION_CLOSED"]},
            "CONTINUOUS_SLEEVE": {"status": "BLOCK", "reason_codes": ["MARKET_DATA_GATE_BLOCK"]},
        },
    }})
    payload = CodexAutonomousCLIProvider._prompt_payload(request(value), value, [], [])
    assert "paper_trade_selection" not in payload["mandate"]


def test_paper_selection_prompt_names_both_eligible_sleeves_without_cash_opt_out():
    value = _mandatory_selection_bundle()
    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, [], [], final_turn_required=True,
    )
    mandate = payload["mandate"]
    assert mandate["no_trade_is_allowed"] is False
    assert mandate["paper_trade_selection"]["eligible_sleeves"] == [
        "REGULAR_SLEEVE", "CONTINUOUS_SLEEVE",
    ]
    assert "SELECTED_FOR_PAPER" in mandate["paper_trade_selection"]["instruction"]
    assert "FINAL NO_TRADE is valid" not in payload["output_contract"]["final_turn_instruction"]

def test_paper_selection_rejects_same_symbol_with_different_exact_variant():
    value = _mandatory_selection_bundle()
    turn = _selection_turn()
    turn = turn.model_copy(update={"proposal": turn.proposal.model_copy(update={"strike": Decimal("250")})})
    assert AutonomousResearchLoop._validate_economic_accountability_turn(
        turn, bundle=value,
    ) == "PAPER_SELECTION_PROPOSAL_MISMATCH"


def test_paper_selection_requires_comparison_or_only_variant_explanation():
    value = _mandatory_selection_bundle()
    turn = _selection_turn()
    revised = turn.proposal.model_copy(update={"alternatives_considered": ["  "]})
    account = turn.economic_accountability
    regular, continuous = account.sleeves
    winner = regular.strongest_alternatives_examined[0].model_copy(update={
        "proposal_sha256": sha256_json(revised),
    })
    def replace_winner(row):
        return turn.model_copy(update={
            "proposal": revised, "economic_accountability": account.model_copy(update={
                "sleeves": [regular.model_copy(update={"strongest_alternatives_examined": [row]}), continuous],
            }),
        })
    check = AutonomousResearchLoop._validate_economic_accountability_turn
    assert check(replace_winner(winner), bundle=value) == "PAPER_SELECTION_COMPARATIVE_RATIONALE_REQUIRED"
    assert check(replace_winner(winner.model_copy(update={
        "only_one_variant_reason": "The direct instrument lacks an authorized session.",
    })), bundle=value) is None


def test_paper_selection_requires_explicit_emergency_reason_for_pause():
    value = _mandatory_selection_bundle()
    elective_pause = _selection_turn(decision=TraderDecision.PAUSE_FOR_REVIEW, reasoning_summary="Prefer cash.")
    outcome = AutonomousResearchLoop(SequenceProvider([elective_pause]), FakeToolbox()).run(request(value), value)
    assert not outcome.accepted
    assert outcome.reason_codes == ("PAPER_SELECTION_SAFETY_PAUSE_REASON_REQUIRED",)
    genuine = elective_pause.model_copy(update={
        "reason_codes": ["PAPER_EMERGENCY_SAFETY_PAUSE"],
        "reasoning_summary": "Two broker observations disagree on the sign of the active position.",
    })
    outcome = AutonomousResearchLoop(SequenceProvider([genuine]), FakeToolbox()).run(request(value), value)
    assert outcome.accepted and outcome.decision is TraderDecision.PAUSE_FOR_REVIEW


def test_paper_selection_distinguishes_host_verified_block_from_elective_abstention():
    value = _mandatory_selection_bundle()
    blocked_turn = _selection_turn(
        decision=TraderDecision.NO_TRADE, paper_blocked_request_id="best-exact",
        reasoning_summary="The exact candidate quote was stale and no other approved family had fresh prices.",
    )
    withheld = AutonomousResearchLoop(SequenceProvider([blocked_turn]), FakeToolbox()).run(request(value), value)
    assert not withheld.accepted
    assert withheld.reason_codes == ("PAPER_SELECTION_HARD_BLOCK_EVIDENCE_REQUIRED",)

    class RejectedExactProbe(FakeToolbox):
        def execute(self, req, _bundle):
            return ResearchResult(request_id=req.request_id, tool=req.tool, success=False, error="STALE_QUOTE")

    leader = _selection_turn().proposal
    research_turn = AutonomousTurn(
        mode="RESEARCH", confidence="0.6", reasoning_summary="Verify exact candidate.",
        research_requests=[ResearchRequest(
            request_id="best-exact", tool=ResearchTool.BROKER_FEASIBILITY,
            phase=ResearchPhase.FAST_ACTIVATION, purpose="Test exact contract",
            arguments={"proposal": leader.model_dump(mode="json")},
        )],
    )
    outcome = AutonomousResearchLoop(
        SequenceProvider([research_turn, blocked_turn]), RejectedExactProbe(),
    ).run(request(value), value)
    assert not outcome.accepted and outcome.validation == "BLOCK"
    assert outcome.reason_codes == ("PAPER_SELECTION_VERIFIED_EXECUTION_BLOCK",)
    assert outcome.broker_validation["proposal_sha256"] == sha256_json(leader)
    assert outcome.broker_validation["broker_failure"]["error"] == "STALE_QUOTE"



@pytest.mark.parametrize("elapsed,validation,reason", [
    (32, True, None),
    (32, False, "BROKER_FEASIBILITY_FAILED"),
    (121, True, "FAST_ACTIVATION_DEADLINE_EXCEEDED"),
])
def test_paper_selection_activation_uses_cycle_budget_and_keeps_broker_gate(
    monkeypatch, elapsed, validation, reason,
):
    clock = [0.0]
    monkeypatch.setattr(
        "ibkr_paper_30d.autonomous_research.time.monotonic", lambda: clock[0],
    )
    value = _mandatory_selection_bundle()
    final = _selection_turn()
    stock = final.proposal.model_copy(update={
        "sec_type": "STK", "expiry": None, "strike": None, "right": None,
    })
    account = final.economic_accountability
    regular, continuous = account.sleeves
    winner = regular.strongest_alternatives_examined[0].model_copy(update={
        "sec_type": "STK", "proposal_sha256": sha256_json(stock),
    })
    final = final.model_copy(update={
        "proposal": stock, "economic_accountability": account.model_copy(update={
            "sleeves": [regular.model_copy(update={"strongest_alternatives_examined": [winner]}), continuous],
        }),
    })
    research = AutonomousTurn(
        mode="RESEARCH", confidence="0.6", reasoning_summary="Verify exact stock candidate.",
        research_requests=[ResearchRequest(
            request_id="best-exact-stock", tool=ResearchTool.BROKER_FEASIBILITY,
            phase=ResearchPhase.FAST_ACTIVATION, purpose="Verify exact order",
            arguments={"proposal": stock.model_dump(mode="json")},
        )],
    )

    class TimedProvider(SequenceProvider):
        def __init__(self):
            super().__init__([research, final])
            self.turn_budgets = []

        def set_turn_timeout_budget(self, seconds):
            self.turn_budgets.append(seconds)

        def next_turn(self, *args):
            turn = super().next_turn(*args)
            if turn.mode is AutonomousTurnMode.FINAL:
                clock[0] += elapsed
            return turn

    provider = TimedProvider()
    invocation = request(value).model_copy(update={"timeout_seconds": 120})
    outcome = AutonomousResearchLoop(provider, FakeToolbox(validation=validation)).run(invocation, value)
    assert outcome.accepted == (reason is None), outcome.reason_codes
    assert outcome.reason_codes == (() if reason is None else (reason,))
    assert provider.turn_budgets[-1] == 120
    measurement = next(r["payload"] for r in outcome.transcript if r["type"] == "fast_activation_completion")
    assert measurement["latency_target_seconds"] == 30
    assert measurement["target_met"] is False
    assert measurement["elapsed_seconds"] == elapsed



def test_paper_selection_exhausted_research_is_not_emergency_pause():
    value = _mandatory_selection_bundle()
    turn = _selection_turn(
        decision=TraderDecision.PAUSE_FOR_REVIEW,
        reasoning_summary="I reached the final turn before running the exact broker check.",
        reason_codes=[
            "PAPER_EMERGENCY_SAFETY_PAUSE",
            "EXECUTION_INTEGRITY_CONTRACT_DEADLOCK",
            "FINAL_TURN_RESEARCH_PROHIBITED",
            "EXACT_BROKER_FEASIBILITY_NOT_COMPLETED",
        ],
    )
    outcome = AutonomousResearchLoop(SequenceProvider([turn]), FakeToolbox()).run(request(value), value)
    assert not outcome.accepted
    assert outcome.reason_codes == ("PAPER_SELECTION_ACTIVATION_NOT_COMPLETED",)


@pytest.mark.parametrize("probe_tool", [ResearchTool.BROKER_FEASIBILITY, ResearchTool.QUOTE])
def test_paper_selection_reserves_bounded_exact_probe_before_final(probe_tool):
    value = _mandatory_selection_bundle()
    final = _selection_turn()
    initial = AutonomousTurn(
        mode="RESEARCH", confidence="0.6", reasoning_summary="Compare currently executable prices.",
        research_requests=[ResearchRequest(
            request_id="quote", tool=ResearchTool.QUOTE, purpose="Check exact candidate", arguments={},
        )],
    )
    probe = AutonomousTurn(
        mode="RESEARCH", confidence="0.6", reasoning_summary="Use the remaining route for the exact candidate.",
        research_requests=[ResearchRequest(
            request_id="best-exact", tool=probe_tool,
            phase=ResearchPhase.FAST_ACTIVATION if probe_tool is ResearchTool.BROKER_FEASIBILITY else ResearchPhase.DISCOVERY,
            purpose="Check the chosen candidate", arguments={"proposal": final.proposal.model_dump(mode="json")},
        )],
    )

    class BoundedProvider(SequenceProvider):
        def __init__(self):
            super().__init__([initial, probe, final])
            self.activation_only = []
            self.final_required = []

        def set_paper_activation_only(self, required):
            self.activation_only.append(required)

        def set_final_turn_required(self, required):
            self.final_required.append(required)

    provider = BoundedProvider()
    toolbox = FakeToolbox()
    outcome = AutonomousResearchLoop(provider, toolbox, max_rounds=2).run(request(value), value)
    if probe_tool is ResearchTool.BROKER_FEASIBILITY:
        assert outcome.accepted, outcome.reason_codes
        assert provider.activation_only == [False, True, False]
        assert provider.final_required == [False, False, True]
    else:
        assert not outcome.accepted
        assert outcome.reason_codes == ("PAPER_SELECTION_EXACT_PROBE_REQUIRED",)
        assert [req.tool for req in toolbox.requests] == [ResearchTool.QUOTE]



def test_paper_evidence_catalog_distinguishes_failed_probe_and_indicative_quote():
    value = _mandatory_selection_bundle()
    history = [
        {"round": 1, "type": "research_result", "payload": {
            "request_id": "btc-indicative", "tool": "QUOTE", "success": True, "data": {
                "contract": {"symbol": "BTC", "secType": "CRYPTO", "conId": 123},
                "bid": "100", "ask": "101", "market_data_type": 1,
                "source_price_time_status": "UNKNOWN", "price_time_evidence": [],
            },
        }},
        {"round": 2, "type": "research_result", "payload": {
            "request_id": "btc-failed", "tool": "BROKER_FEASIBILITY",
            "success": False, "error": "BROKER_CRYPTO_BUY_IOC_REQUIRED", "data": {},
        }},
        {"round": 3, "type": "research_result", "payload": {
            "request_id": "btc-margins", "tool": "BROKER_FEASIBILITY",
            "success": True, "data": {
                "contract": {"symbol": "BTC", "secType": "CRYPTO", "conId": 123},
                "whatIf": True, "commission": "1.75",
            },
        }},
    ]
    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, history, [], paper_activation_only=True,
    )
    catalog = payload["paper_evidence_catalog"]["results"]
    by_ref = {item["ref"]: item for item in catalog}
    assert by_ref["btc-indicative"]["citation"] == "INDICATIVE_ONLY"
    assert by_ref["btc-failed"]["citation"] == "ACQUISITION_ATTEMPT_ONLY"
    assert by_ref["btc-failed"]["failure_codes"] == ["BROKER_CRYPTO_BUY_IOC_REQUIRED"]
    assert by_ref["btc-margins"]["citation"] == "EXECUTABLE_IF_RELEVANT"
    decision_text = payload["output_contract"]["final_turn_instruction"]
    assert "research_request" in decision_text
    assert "IOC" in payload["mandate"]["paper_trade_selection"]["instruction"]


def test_flat_paper_activation_schema_has_exactly_one_feasibility_request():
    schema = CodexAutonomousCLIProvider.paper_exact_probe_schema()
    fields = schema["properties"]
    assert set(fields) == {"research_request", "confidence", "reasoning_summary"}
    tool = fields["research_request"]["properties"]
    assert tool["tool"]["enum"] == ["BROKER_FEASIBILITY"]
    assert tool["phase"]["enum"] == ["FAST_ACTIVATION"]



def test_exact_paper_probe_checks_registered_version_before_candidate_is_frozen():
    from test_learning_contracts import definition

    value = _mandatory_selection_bundle()
    document = definition(capital_sleeve="CONTINUOUS_SLEEVE")
    digest = sha256_json(document)
    policy = {"method_definitions": {digest: document}}
    for version, family, error in (
        ("0" * 64, "BREAKOUT", "ECONOMIC_FEEDBACK_METHOD_VERSION_UNVERIFIED"),
        (digest, "OTHER", "ECONOMIC_FEEDBACK_METHOD_VERSION_SCOPE_MISMATCH"),
        (digest, "BREAKOUT", None),
        (None, "OTHER", None),
    ):
        candidate = _selection_turn().proposal.model_copy(update={
            "method_family": family, "method_version_sha256": version,
            "capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE,
        })
        probe = ResearchRequest(
            request_id="exact", tool="BROKER_FEASIBILITY", phase="FAST_ACTIVATION",
            arguments={"proposal": candidate.model_dump(mode="json")}, purpose="Check exact order",
        )
        turn = AutonomousTurn(mode="RESEARCH", research_requests=[probe],
                              confidence="0.7", reasoning_summary="Check feasibility.")
        assert AutonomousResearchLoop._validate_economic_accountability_turn(
            turn, bundle=value, feedback_policy=policy,
        ) == error
        if error:
            toolbox = FakeToolbox()
            provider = SequenceProvider([turn])
            provider.learning_method_definitions = policy["method_definitions"]
            outcome = AutonomousResearchLoop(provider, toolbox).run(request(value), value)
            assert outcome.reason_codes == (error,)
            assert not toolbox.requests


def test_flat_paper_exact_probe_round_uses_narrow_provider_and_research_turn():
    import json
    from pathlib import Path
    from test_autonomous_codex_provider import _consumption_response

    value = _mandatory_selection_bundle()
    captured = []

    def runner(command, **kwargs):
        captured.append((command, json.loads(kwargs["input"])))
        response = _consumption_response(command)
        Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps({
            "research_request": {
                "request_id": "btc-exact", "tool": "BROKER_FEASIBILITY",
                "phase": "FAST_ACTIVATION",
                "arguments": json.dumps({"proposal": _selection_turn().proposal.model_dump(mode="json")}),
                "purpose": "Exact order feasibility",
            },
            "confidence": 0.7, "reasoning_summary": "Check the selected alternative.",
        }), encoding="utf-8")
        return response

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.set_paper_activation_only(True)
    invocation = request(value).model_copy(update={
        "requested_model": "gpt-5.6-sol", "actual_model": "gpt-5.6-sol",
    })
    turn = provider.next_turn(invocation, value, [], [])
    assert turn.mode is AutonomousTurnMode.RESEARCH
    assert turn.research_requests[0].phase is ResearchPhase.FAST_ACTIVATION
    assert turn.economic_accountability is None
    assert len(captured) == 1
    assert "--search" not in captured[0][0]
    assert 'model_reasoning_effort="medium"' in captured[0][0]


@pytest.mark.parametrize("sleeve", [CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE])
@pytest.mark.parametrize("validation", [True, False])
def test_flat_paper_discovery_timeout_protects_exact_check_and_terminal_turn(
    monkeypatch, sleeve, validation,
):
    clock = [0.0]
    monkeypatch.setattr("ibkr_paper_30d.autonomous_research.time.monotonic", lambda: clock[0])
    value = _mandatory_selection_bundle()
    final = _selection_turn()
    original = final.proposal
    if sleeve is CapitalSleeve.CONTINUOUS_SLEEVE:
        candidate = original.model_copy(update={
            "capital_sleeve": sleeve, "symbol": "BTC", "sec_type": "CRYPTO",
            "expiry": None, "strike": None, "right": None, "time_in_force": TimeInForce.IOC,
        })
    else:
        candidate = original
    account = final.economic_accountability
    winner = account.sleeves[0].strongest_alternatives_examined[0].model_copy(update={
        "symbol": candidate.symbol, "sec_type": candidate.sec_type,
        "proposal_sha256": sha256_json(candidate),
    })
    final = final.model_copy(update={
        "proposal": candidate,
        "economic_accountability": account.model_copy(update={"sleeves": [
            row.model_copy(update={
                "strongest_alternatives_examined": [winner] if row.capital_sleeve is sleeve else [],
                "no_identifiable_candidate": row.capital_sleeve is not sleeve,
            })
            for row in account.sleeves
        ]}),
    })
    discover = AutonomousTurn(
        mode="RESEARCH", confidence="0.6", reasoning_summary="Compare prices.",
        research_requests=[
            ResearchRequest(
                request_id="optional-script", tool=ResearchTool.RUN_RESEARCH_SCRIPT,
                purpose="Optional deeper comparison", arguments={"path": "slow.py", "timeout_seconds": 90},
            ),
            ResearchRequest(
                request_id="optional-backtest", tool=ResearchTool.QUANTCONNECT,
                purpose="Optional historical comparison", arguments={"operation": "RUN_LOCAL_BACKTEST"},
            ),
            ResearchRequest(
                request_id="quote", tool=ResearchTool.QUOTE, purpose="Compare prices", arguments={},
            ),
        ],
    )
    probe = AutonomousTurn(
        mode="RESEARCH", confidence="0.7", reasoning_summary="Check the selected variant.",
        research_requests=[ResearchRequest(
            request_id="exact", tool=ResearchTool.BROKER_FEASIBILITY,
            phase=ResearchPhase.FAST_ACTIVATION, purpose="Check feasibility",
            arguments={"proposal": candidate.model_dump(mode="json")},
        )],
    )

    class TimedProvider(SequenceProvider):
        def __init__(self):
            super().__init__([discover, probe, final])
            self.budgets = []
            self.exact = []

        def set_turn_timeout_budget(self, seconds):
            self.budgets.append(seconds)

        def set_paper_activation_only(self, required):
            self.exact.append(required)

        def next_turn(self, *args):
            if len(self.budgets) == 2:
                clock[0] += self.budgets[-1]
                raise TimeoutError("scripted shared-budget exhaustion")
            turn = super().next_turn(*args)
            clock[0] += (12, 14, 25)[len(self.histories) - 1]
            return turn

    provider = TimedProvider()
    toolbox = FakeToolbox(validation=validation)
    invocation = request(value).model_copy(update={"timeout_seconds": 120})
    outcome = AutonomousResearchLoop(provider, toolbox, max_rounds=5).run(invocation, value)
    assert provider.exact == [False, False, True, False]
    assert provider.budgets[0:3] == [72, 60, 18]
    assert provider.budgets[-1] >= 25
    assert [item.tool for item in toolbox.requests] == [ResearchTool.QUOTE, ResearchTool.BROKER_FEASIBILITY]
    deferred = [item["payload"]["request_id"] for item in outcome.transcript
                if item["type"] == "paper_discovery_request_deferred"]
    assert deferred == ["optional-script", "optional-backtest"]
    assert outcome.accepted is validation, outcome.reason_codes
    expected = () if validation else ("BROKER_FEASIBILITY_FAILED",)
    assert outcome.reason_codes == expected


def test_paper_exact_probe_schema_describes_the_complete_typed_proposal():
    schema = CodexAutonomousCLIProvider.paper_exact_probe_schema()
    arguments = schema["properties"]["research_request"]["properties"]["arguments"]
    assert arguments["type"] == "object"
    assert arguments["properties"]["proposal"]["$ref"] == "#/$defs/AutonomousTradeProposal"
    assert schema["$defs"]["AutonomousTradeProposal"]["additionalProperties"] is False



@pytest.mark.parametrize("sleeve", [CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE])
@pytest.mark.parametrize("matching_result", [True, False])
def test_paper_final_binds_only_missing_facts_from_the_successful_exact_probe(sleeve, matching_result):
    from ibkr_paper_30d.autonomous_research import _bind_exact_paper_facts, decision_phase_from_history

    value = _mandatory_selection_bundle()
    candidate = _selection_turn().proposal.model_copy(update={"capital_sleeve": sleeve})
    payload = candidate.model_dump(mode="json")
    exact_hash = sha256_json(candidate)
    probe = ResearchRequest(
        request_id="chosen", tool=ResearchTool.BROKER_FEASIBILITY,
        phase=ResearchPhase.FAST_ACTIVATION, purpose="Check the exact candidate",
        arguments={"proposal": payload},
    )
    history = [
        {"type": "model_turn", "payload": {"research_requests": [probe.model_dump(mode="json")]}},
        {"type": "research_result", "payload": ResearchResult(
            request_id="chosen", tool=probe.tool, success=True,
            data={
                "validated_proposal": payload,
                "continuity_proposal_sha256": exact_hash if matching_result else "7" * 64,
                "continuity_v4_host_bindings": {"ownership_group_sha256": "5" * 64},
                "continuity_host_bindings": {
                    "account_identity_sha256": "4" * 64,
                    "contract_identity_sha256": "6" * 64,
                    "execution_client_id": 19761,
                },
            },
        ).model_dump(mode="json")},
    ]
    row = {
        "disposition": "SELECTED_FOR_PAPER", "symbol": candidate.symbol,
        "sec_type": candidate.sec_type, "direction": candidate.direction,
        "method_family": candidate.method_family, "proposal_sha256": None,
    }
    fresh = {
        "mode": "FINAL", "decision": "PROPOSE_TRADE", "proposal": payload,
        "economic_accountability": {"sleeves": [
            {"capital_sleeve": sleeve.value, "strongest_alternatives_examined": [row]},
        ]},
        "continuity_plan": {
            "schema": "CODEX_ORDER_CONTINUITY_PLAN_V4",
            "order_binding": {
                "binding_type": "NEW_PROPOSAL", "contract_identity_sha256": "9" * 64,
                "original_intent_sha256": None,
            },
        },
    }
    _bind_exact_paper_facts(fresh, request(value), history, decision_phase_from_history(history))
    plan = fresh["continuity_plan"]
    binding = plan["order_binding"]
    assert binding["contract_identity_sha256"] == "9" * 64
    if matching_result:
        assert binding["account_identity_sha256"] == "4" * 64
        assert binding["original_intent_sha256"] == exact_hash
        assert plan["ownership_group_sha256"] == "5" * 64
        assert row["proposal_sha256"] == exact_hash
    else:
        assert row["proposal_sha256"] is None
        assert "account_identity_sha256" not in binding
        assert "ownership_group_sha256" not in plan


@pytest.mark.parametrize("versioned", [False, True])
def test_provider_binds_closed_regular_record_and_continuous_proposal_reaches_broker_gate(versioned):
    import json
    from pathlib import Path
    from jsonschema import Draft202012Validator
    from test_autonomous_codex_provider import _consumption_response
    from test_economic_feedback import _process_observation_with_prior_gap
    from test_learning_contracts import definition

    value = _mandatory_selection_bundle().model_copy(update={"market_session_state": "AFTER_HOURS"})
    value.multi_sleeve_portfolio["entry_eligibility"]["REGULAR_SLEEVE"].update(
        status="BLOCK", reason_codes=["FAMILY_SESSION_CLOSED"],
    )
    policy = {"prior_information_obligations": _process_observation_with_prior_gap()["information_quality_obligations"]}
    base = _selection_turn()
    document = definition(capital_sleeve="CONTINUOUS_SLEEVE", method_family=base.proposal.method_family)
    digest = sha256_json(document)
    policy["method_definitions"] = {digest: document}
    version = digest if versioned else None
    selected = base.proposal.model_copy(update={
        "capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE, "symbol": "BTC", "sec_type": "CRYPTO",
        "method_version_sha256": version,
    })
    account = base.economic_accountability.sleeves[0]
    ranked = account.strongest_alternatives_examined[0].model_copy(update={
        "symbol": "BTC", "sec_type": "CRYPTO", "proposal_sha256": sha256_json(selected),
    })
    active = account.model_copy(update={"capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE,
                                         "strongest_alternatives_examined": [ranked]})
    proposal_data = selected.model_dump(mode="json")
    probe = ResearchRequest(request_id="exact", tool=ResearchTool.BROKER_FEASIBILITY,
                            phase=ResearchPhase.FAST_ACTIVATION, purpose="Check exact crypto order",
                            arguments={"proposal": proposal_data})
    history = [
        {"type": "model_turn", "payload": {"research_requests": [probe.model_dump(mode="json")]}},
        {"type": "research_result", "payload": ResearchResult(request_id="exact", tool=probe.tool,
         success=True, data={"validated_proposal": proposal_data,
                            "continuity_proposal_sha256": sha256_json(selected)}).model_dump(mode="json")},
    ]

    def runner(command, **kwargs):
        response = _consumption_response(command)
        schema = json.loads(Path(command[command.index("--output-schema") + 1]).read_text())
        version_field = schema["$defs"]["AutonomousTradeProposal"]["properties"]["method_version_sha256"]
        allowed_version = Draft202012Validator(version_field)
        assert allowed_version.is_valid(version)
        assert not allowed_version.is_valid("0" * 64)
        assert not allowed_version.is_valid(None if versioned else digest)
        validation = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/EconomicDecisionAccountability"})
        raw = base.model_dump(mode="json")
        raw["proposal"] = proposal_data
        raw["economic_accountability"]["sleeves"] = [active.model_dump(mode="json")]
        validation.validate(raw["economic_accountability"])
        assert not validation.is_valid(base.economic_accountability.model_dump(mode="json"))
        Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps(raw), encoding="utf-8")
        return response

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.workspace_context = {"economic_feedback_policy": policy}
    provider.set_final_turn_required(True)
    inv = request(value).model_copy(update={"requested_model": "gpt-5.6-sol", "actual_model": "gpt-5.6-sol"})
    turn = provider.next_turn(inv, value, history, [])
    regular, continuous = turn.economic_accountability.sleeves
    assert regular.carries_closed_regular_obligations
    assert continuous == active and turn.proposal == selected
    for passed in (False, True):
        sequence = SequenceProvider([turn])
        sequence.workspace_context = provider.workspace_context
        outcome = AutonomousResearchLoop(sequence, FakeToolbox(validation=passed)).run(inv, value)
        assert outcome.accepted is passed
        if passed:
            assert outcome.proposal == selected
        else:
            assert outcome.reason_codes == ("BROKER_FEASIBILITY_FAILED",)


def test_flat_paper_exact_probe_limits_invalid_responses_to_one_repair():
    import json
    from pathlib import Path
    from test_autonomous_codex_provider import _consumption_response

    value = _mandatory_selection_bundle()
    calls = []

    def runner(command, **kwargs):
        calls.append(json.loads(kwargs["input"]))
        Path(command[command.index("--output-last-message") + 1]).write_text(
            '{"research_request": null, "confidence": 0.7, "reasoning_summary": "invalid probe"}',
            encoding="utf-8",
        )
        return _consumption_response(command)

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.set_paper_activation_only(True)
    invocation = request(value).model_copy(update={
        "requested_model": "gpt-5.6-sol", "actual_model": "gpt-5.6-sol",
    })
    with pytest.raises(RuntimeError, match="AUTONOMOUS_CODEX_OUTPUT_INVALID"):
        provider.next_turn(invocation, value, [], [])
    assert len(calls) == 2
    assert "semantic_repair" in calls[-1]



def test_flat_paper_cannot_reuse_a_rejected_reserved_probe_for_a_proposal():
    value = _mandatory_selection_bundle()
    final = _selection_turn()
    probe = AutonomousTurn(
        mode="RESEARCH", confidence="0.7", reasoning_summary="Check exact economics.",
        research_requests=[ResearchRequest(
            request_id="changed-price", tool=ResearchTool.BROKER_FEASIBILITY,
            phase=ResearchPhase.FAST_ACTIVATION, purpose="Check feasibility",
            arguments={"proposal": final.proposal.model_dump(mode="json")},
        )],
    )

    class RejectedProbe(FakeToolbox):
        def execute(self, request, bundle):
            return ResearchResult(
                request_id=request.request_id, tool=request.tool,
                success=False, error="STALE_QUOTE",
            )

        def validate_proposal(self, proposal, bundle):
            pytest.fail("The terminal turn tried to advance a failed reserved broker probe.")

    outcome = AutonomousResearchLoop(
        SequenceProvider([probe, final]), RejectedProbe(), max_rounds=1,
    ).run(request(value), value)
    assert not outcome.accepted
    assert outcome.reason_codes == ("PAPER_SELECTION_EXACT_PROBE_REJECTED",)


def _entry_canary_revision_case(sleeve):
    value = _mandatory_selection_bundle().model_copy(update={"physical_canary_directive": {
        "state": "REQUESTED", "purpose": "TECHNICAL_E2E_VALIDATION", "management_only": False,
        "capital_sleeve": sleeve,
    }})
    policy = {"status": "ACTIVE", "adaptation_required": True, "adaptation_required_sleeves": [sleeve]}
    candidate = _selection_turn().proposal.model_copy(update={"capital_sleeve": CapitalSleeve(sleeve)})
    probe = ResearchRequest(request_id="exact", tool="BROKER_FEASIBILITY", phase="FAST_ACTIVATION",
                            purpose="Test the selected order", arguments={"proposal": candidate.model_dump(mode="json")})
    turn = AutonomousTurn(mode="RESEARCH", research_requests=[probe], confidence="0.7",
                          reasoning_summary="Probe this order.")
    return value, policy, turn


@pytest.mark.parametrize("sleeve", ["REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"])
@pytest.mark.parametrize("case", ["missing", "wrong_sleeve", "wrong_hash", "unchanged", "unknown_parent"])
def test_canary_activation_requires_verified_revision_for_each_due_sleeve(sleeve, case):
    from test_economic_feedback import _adaptation_revision

    value, policy, probe = _entry_canary_revision_case(sleeve)
    other = "REGULAR_SLEEVE" if sleeve == "CONTINUOUS_SLEEVE" else "CONTINUOUS_SLEEVE"
    _, history, definitions = _adaptation_revision(sleeve=other if case == "wrong_sleeve" else sleeve,
                                                  changed=case != "unchanged")
    policy["method_definitions"] = {} if case == "unknown_parent" else definitions
    if case == "missing":
        history = []
    if case == "wrong_hash":
        history[-1]["payload"]["data"]["artifact"]["sha256"] = "a" * 64
    expected = "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED"
    assert AutonomousResearchLoop._validate_economic_accountability_turn(
        probe, bundle=value, history=history, feedback_policy=policy,
    ) == expected
    if case == "missing":
        provider = SequenceProvider([probe])
        provider.workspace_context = {"economic_feedback_policy": policy}
        toolbox = FakeToolbox()
        outcome = AutonomousResearchLoop(provider, toolbox).run(request(value), value)
        assert outcome.reason_codes == (expected,)
        assert not toolbox.requests


def test_canary_activation_obeys_policy_scope_and_host_availability():
    from test_economic_feedback import _adaptation_revision

    value, policy, probe = _entry_canary_revision_case("REGULAR_SLEEVE")
    _, history, definitions = _adaptation_revision()
    policy.update(method_definitions=definitions)
    del policy["adaptation_required_sleeves"]  # Legacy policy applies to every available sleeve.

    def error():
        return AutonomousResearchLoop._validate_economic_accountability_turn(
            probe, bundle=value, history=history, feedback_policy=policy,
        )

    assert error() == "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED"
    policy["adaptation_required"] = False
    assert error() is None
    policy["adaptation_required"] = True
    value.physical_canary_directive["management_only"] = True
    assert error() is None
    value.physical_canary_directive["management_only"] = False
    value.multi_sleeve_portfolio["entry_eligibility"]["CONTINUOUS_SLEEVE"].update(
        status="BLOCK", reason_codes=["FAMILY_SESSION_CLOSED"],
    )
    assert error() is None


@pytest.mark.parametrize("sleeve", ["REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"])
def test_requested_canary_can_repair_premature_activation_with_workspace_research(sleeve):
    import json
    from pathlib import Path
    from test_autonomous_codex_provider import _consumption_response

    value, policy, probe = _entry_canary_revision_case(sleeve)
    del value.physical_canary_directive["management_only"]  # Unscoped REQUESTED directive.
    payloads = []

    def runner(command, **kwargs):
        body = json.loads(kwargs["input"])
        payloads.append(body)
        raw = probe.model_dump(mode="json")
        if len(payloads) == 2:
            raw["research_requests"] = [{"request_id": "read-parent", "tool": "WORKSPACE", "phase": "DISCOVERY",
                                         "arguments": {"operation": "list"},
                                         "purpose": "Find the parent for this sleeve."}]
        result = _consumption_response(command)
        Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps(raw), encoding="utf8")
        return result

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.workspace_context = {"economic_feedback_policy": policy}
    invocation = request(value).model_copy(update={"actual_model": "gpt-5.6-sol", "requested_model": "gpt-5.6-sol"})
    corrected = provider.next_turn(invocation, value, [], FakeToolbox().manifest())
    assert corrected.research_requests[0].tool is ResearchTool.WORKSPACE
    assert payloads[1]["semantic_repair"]["validation_errors"][0]["message"] == "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED"
    assert payloads[1]["technical_e2e_canary"]["methodology_preparation"]["pending_sleeves"] == [sleeve]


@pytest.mark.parametrize("target", ["REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"])
def test_canary_early_final_repairs_both_sleeves_within_four_rounds(tmp_path, target):
    import json
    from pathlib import Path
    from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace
    from test_autonomous_codex_provider import _consumption_response
    from test_economic_feedback import _accountability, _no_trade
    from test_learning_contracts import definition

    value, policy, probe = _entry_canary_revision_case(target)
    regular, continuous = "REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"
    policy["adaptation_required_sleeves"] = [regular, continuous]
    parents = {
        regular: definition(method_id="regular-start", capital_sleeve=regular,
                            thesis="First prospective comparison starting in this cycle."),
        continuous: definition(method_id="continuous-incumbent", capital_sleeve=continuous),
    }
    workspace = AutonomyWorkspace(tmp_path / "workspace")
    parent_paths = {s: f"experiments/learning/{s}-v1.json" for s in parents}
    workspace.write_artifact(parent_paths[continuous], json.dumps(parents[continuous]), cycle_id="prior")
    assessment = _accountability(regular_assessment="ADAPT", continuous_assessment="ADAPT")
    final = _no_trade(assessment).model_dump(mode="json")
    attempts = []

    def workspace_request(sleeve, operation, path, document=None):
        arguments = {"operation": operation, "path": path}
        if document is not None:
            arguments.update(content=json.dumps(document), cycle_id=value.decision_cycle_id)
        return ResearchRequest(request_id=f"{operation}-{Path(path).stem}", tool="WORKSPACE",
                               purpose=f"Prepare the prospective method for {sleeve}", arguments=arguments)

    def runner(command, **kwargs):
        payload = json.loads(kwargs["input"])
        prep = payload["technical_e2e_canary"]["methodology_preparation"]
        attempts.append(prep["pending_sleeves"])
        response = _consumption_response(command)
        raw = final
        if len(attempts) == 2:
            repair = payload["semantic_repair"]
            assert "WORKSPACE" in repair["instruction"]
            assert "prospective" in prep["instruction"].lower()
            assert any(tool["tool"] == "WORKSPACE" for tool in payload["toolbox"])
            assert prep["registered_parents"] == [{
                "capital_sleeve": continuous, "method_id": "continuous-incumbent", "version": 1,
                "definition_sha256": sha256_json(parents[continuous]),
            }]
            ops = [workspace_request(regular, "write", parent_paths[regular], parents[regular]),
                   workspace_request(continuous, "read", parent_paths[continuous])]
            raw = probe.model_copy(update={"research_requests": ops}).model_dump(mode="json")
        elif len(attempts) == 3:
            observed = {row["capital_sleeve"]: row["definition_sha256"] for row in prep["observed_definitions"]}
            ops = []
            for sleeve, parent in parents.items():
                assert observed[sleeve] == sha256_json(parent)
                child = {**parent, "version": 2, "parent_version_sha256": observed[sleeve],
                         "entry_rule": "Add prospective volume confirmation before entry."}
                ops.append(workspace_request(sleeve, "write", f"experiments/learning/{sleeve}-v2.json", child))
            raw = probe.model_copy(update={"research_requests": ops}).model_dump(mode="json")
        elif len(attempts) == 4:
            raw = probe.model_dump(mode="json")
        elif len(attempts) == 5:
            assert payload["output_contract"]["final_turn_required"]
            assert not payload["toolbox"]
            bindings = {row["capital_sleeve"]: row["binding"] for row in prep["verified_methodology_revisions"]}
            for sleeve in raw["economic_accountability"]["sleeves"]:
                for gap in sleeve["information_gaps"]:
                    gap["gap_kind"] = "NEW"
                sleeve["methodology_revision"] = {
                    **bindings[sleeve["capital_sleeve"]], "change_summary": "Require volume confirmation.",
                    "validation_plan": "Evaluate future observations only.",
                }
        Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps(raw), encoding="utf8")
        return response

    class SimulatedProbe(FakeToolbox):
        def execute(self, req, bundle):
            self.requests.append(req)
            return ResearchResult(request_id=req.request_id, tool=req.tool, success=True,
                                  data={"paper_only": True, "broker_whatif_reached": True,
                                        "validated_proposal": req.arguments["proposal"]})

    broker = SimulatedProbe()
    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.workspace_context = {"economic_feedback_policy": policy}
    provider.learning_method_definitions = {sha256_json(parents[continuous]): parents[continuous]}
    inv = request(value).model_copy(update={"requested_model": "gpt-5.6-sol", "actual_model": "gpt-5.6-sol"})
    outcome = AutonomousResearchLoop(provider, AutonomyToolbox(broker, workspace)).run(inv, value)
    assert outcome.accepted and outcome.rounds == 4, outcome.reason_codes
    assert attempts == [[regular, continuous]] * 3 + [[], []]
    assert [req.tool for req in broker.requests] == [ResearchTool.BROKER_FEASIBILITY]
