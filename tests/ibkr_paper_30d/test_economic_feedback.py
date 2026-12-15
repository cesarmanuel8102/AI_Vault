from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json

import pytest
from pydantic import ValidationError

from ibkr_paper_30d import economic_feedback
from ibkr_paper_30d.autonomous_research import (
    AutonomousPositionAction,
    AutonomousTradeProposal,
    AutonomousTurn,
    AutonomousTurnMode,
    EconomicCandidateAssessment,
    EconomicDecisionAccountability,
    InformationGapAcquisition,
    InformationGapResolution,
    MethodFamilyResearchAssessment,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
    SleeveEconomicAccountability,
)
from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox
from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace
from ibkr_paper_30d.research_telemetry import attach_research_sleeve_context
from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.economic_feedback import (
    build_economic_feedback_policy,
    downgrade_unsupported_no_trade_after_cost_claims,
    validate_economic_feedback_turn,
)
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
from ibkr_paper_30d.source_provenance import research_source_provenance
from ibkr_paper_30d.trader_invocation import (
    TraderDecision,
    TraderInputBundle,
)


def _projection(*families: dict[str, object]) -> dict[str, object]:
    return {
        "schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1",
        "status": "ADVISORY_OBSERVATION_ONLY",
        "actual": {
            "source_event_type": "MODEL_FILL_IMPORTED",
            "families": list(families),
            "closed_trade_count": sum(
                int(item.get("closed_trade_count") or 0) for item in families
            ),
        },
        "shadow": {
            "candidate_count": 20,
            "scored_count": 20,
            "families": [
                {
                    "capital_sleeve": "REGULAR_SLEEVE",
                    "method_family": "SHADOW_LOSER",
                    "scored_count": 20,
                    "average_raw_return_pct": "-20",
                }
            ],
        },
        "exclusions": {},
    }


def _process_observation(consecutive: int) -> dict[str, object]:
    return {
        "schema": "AUTONOMOUS_PROCESS_OBSERVATION_V1",
        "telemetry_source": "SYSTEM_GENERATED_DURABLE_EVENTS",
        "consecutive_cycles_with_no_candidates": consecutive,
    }


def _accountability(
    *, regular_assessment: str = "PRODUCTIVE", continuous_assessment: str = "PRODUCTIVE"
) -> EconomicDecisionAccountability:
    now = datetime(2026, 11, 27, 20, 0, tzinfo=timezone.utc)

    def sleeve(
        capital_sleeve: CapitalSleeve,
        assessment: str,
        availability: str = "AVAILABLE",
    ) -> SleeveEconomicAccountability:
        return SleeveEconomicAccountability(
            capital_sleeve=capital_sleeve,
            availability=availability,
            strongest_alternatives_examined=[],
            no_identifiable_candidate=True,
            incomplete_evidence=["No current executable candidate."],
            evidence_as_of_utc=now,
            staleness_condition="New executable evidence arrives.",
            next_recheck_trigger="Next autonomous cycle.",
            methodology_assessment=assessment,
            methodology_change=(
                "Replace the repeated screen with a materially different search method."
                if assessment == "ADAPT"
                else None
            ),
            decision_scope="INCOMPLETE_SEARCH",
            quality_verdict="INSUFFICIENT",
            cash_baseline_assessment="UNRESOLVED",
            sample_size_summary="No global inference.",
            quality_limitations=["No current executable candidate."],
            information_gaps=[
                _gap(
                    "NOT_ECONOMIC_TO_ACQUIRE",
                    gap_id=f"legacy-{capital_sleeve.value.lower()}",
                    rationale=(
                        "This fixture represents a bounded legacy observation; "
                        "additional acquisition has no test decision value."
                    ),
                )
            ],
        )

    return EconomicDecisionAccountability(
        sleeves=[
            sleeve(CapitalSleeve.REGULAR_SLEEVE, regular_assessment),
            sleeve(CapitalSleeve.CONTINUOUS_SLEEVE, continuous_assessment),
        ],
        aggregate_assessment="Independent sleeve assessment.",
    )


def _proposal(family: str, sleeve: CapitalSleeve) -> AutonomousTradeProposal:
    return AutonomousTradeProposal(
        thesis="Testable entry hypothesis.",
        method_family=family,
        symbol="SPY",
        sec_type="STK",
        direction="LONG",
        action="BUY",
        quantity="1",
        order_type="LMT",
        limit_price="500",
        capital_required="500",
        maximum_loss="500",
        loss_is_bounded=True,
        probability_profit="0.55",
        probability_loss="0.45",
        expected_gain="10",
        expected_loss="8",
        expected_value="1.90",
        expected_holding_period="one session",
        entry_condition="Fresh quote remains valid.",
        invalidation_condition="Thesis invalidates.",
        exit_plan="Exit on invalidation or target.",
        alternatives_considered=["Cash"],
        evidence_used=["Fresh quote"],
        disconfirming_evidence=["Costs"],
        confidence="0.55",
        capital_sleeve=sleeve,
    )


def _gap(
    classification: str,
    *,
    gap_id: str = "fresh-option-chain",
    rationale: str | None = None,
) -> InformationGapAcquisition:
    return InformationGapAcquisition(
        gap_id=gap_id,
        classification=classification,
        required_information="Current option chain with executable bid and ask.",
        instrument_scope="SPY listed equity options",
        timeframe="Current regular session",
        history_depth="Current chain plus 60 trading days",
        resolution="Per contract quote and daily history",
        freshness_requirement="No older than 30 seconds",
        decision_impact="Determines whether an option structure beats stock and cash after costs.",
        expected_source="Authenticated IBKR PAPER research tool",
        acquisition_attempt_refs=[],
        observed_failure_codes=[],
        alternative_sources_attempted=[],
        retry_trigger="At the next authenticated regular session cycle.",
        unresolved_consequence="Cannot establish global cash dominance for the regular sleeve.",
        value_of_information_rationale=rationale,
        value_of_information_cost_usd=("5" if classification == "NOT_ECONOMIC_TO_ACQUIRE" else None),
        maximum_decision_value_usd=("1" if classification == "NOT_ECONOMIC_TO_ACQUIRE" else None),
    )


@pytest.mark.parametrize(
    "classification",
    [
        "OBTAINABLE_NOW",
        "TEMPORARILY_UNAVAILABLE",
        "OWNER_OR_PROVIDER_REQUIRED",
        "NOT_ECONOMIC_TO_ACQUIRE",
    ],
)
def test_information_gap_contract_accepts_each_exact_classification(classification):
    rationale = (
        "The expected signal decay and data cost exceed the maximum decision value."
        if classification == "NOT_ECONOMIC_TO_ACQUIRE"
        else None
    )

    gap = _gap(classification, rationale=rationale)

    assert gap.classification == classification
    assert gap.required_information.startswith("Current option chain")


def test_not_economic_gap_requires_value_of_information_rationale():
    with pytest.raises(ValidationError, match="value_of_information_rationale"):
        _gap("NOT_ECONOMIC_TO_ACQUIRE")


def test_not_economic_gap_requires_quantified_cost_above_decision_value():
    payload = _gap(
        "NOT_ECONOMIC_TO_ACQUIRE",
        rationale="The acquisition cost exceeds its maximum decision value.",
    ).model_dump(mode="python")
    payload["value_of_information_cost_usd"] = None
    with pytest.raises(ValidationError, match="value_of_information_cost_usd"):
        InformationGapAcquisition.model_validate(payload)

    payload["value_of_information_cost_usd"] = "0.50"
    payload["maximum_decision_value_usd"] = "1.00"
    with pytest.raises(ValidationError, match="exceed"):
        InformationGapAcquisition.model_validate(payload)


def test_information_gap_resolution_requires_evidence():
    with pytest.raises(ValidationError, match="resolution_evidence_refs"):
        InformationGapResolution(
            gap_id="fresh-chain",
            resolution_summary="Fresh chain acquired.",
            resolution_evidence_refs=[],
        )


def test_paper_final_provider_schema_enforces_closed_session_gap():
    from jsonschema import Draft202012Validator
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    schema = CodexAutonomousCLIProvider.strict_output_schema(paper_final=True)
    validator = Draft202012Validator({
        "$ref": "#/$defs/SleeveEconomicAccountability", "$defs": schema["$defs"],
    })
    regular = _quality_accountability().sleeves[0].model_dump(mode="json")
    regular.update(availability="CLOSED", decision_scope="SESSION_UNAVAILABLE", information_gaps=[])
    assert not validator.is_valid(regular)
    regular["information_gaps"] = [_gap("TEMPORARILY_UNAVAILABLE").model_dump(mode="json")]
    validator.validate(regular)
    regular["availability"] = "AVAILABLE"
    assert not validator.is_valid(regular)
    regular.update(decision_scope="METHOD_FAMILY_ONLY", information_gaps=[])
    validator.validate(regular)


def test_session_unavailable_requires_exact_deferred_information_gap():
    now = datetime(2026, 11, 27, 22, 0, tzinfo=timezone.utc)
    payload = {
        "capital_sleeve": CapitalSleeve.REGULAR_SLEEVE,
        "availability": "CLOSED",
        "strongest_alternatives_examined": [],
        "no_identifiable_candidate": True,
        "incomplete_evidence": ["Regular session is closed."],
        "evidence_as_of_utc": now,
        "staleness_condition": "Regular session opens.",
        "next_recheck_trigger": "Next authenticated regular session.",
        "methodology_assessment": "INSUFFICIENT_EVIDENCE",
        "decision_scope": "SESSION_UNAVAILABLE",
        "quality_verdict": "INSUFFICIENT",
        "cash_baseline_assessment": "UNRESOLVED",
    }

    with pytest.raises(ValidationError, match="SESSION_UNAVAILABLE"):
        SleeveEconomicAccountability.model_validate(payload)

    valid = SleeveEconomicAccountability.model_validate(
        {**payload, "information_gaps": [_gap("TEMPORARILY_UNAVAILABLE")]}
    )
    assert valid.information_gaps[0].retry_trigger.startswith("At the next")


def test_information_quality_schema_is_identical_for_both_sleeves():
    now = datetime(2026, 11, 27, 22, 0, tzinfo=timezone.utc)

    def sleeve(capital_sleeve: CapitalSleeve) -> SleeveEconomicAccountability:
        return SleeveEconomicAccountability(
            capital_sleeve=capital_sleeve,
            availability="AVAILABLE",
            strongest_alternatives_examined=[],
            no_identifiable_candidate=True,
            incomplete_evidence=["A second method family remains untested."],
            evidence_as_of_utc=now,
            staleness_condition="New evidence is acquired.",
            next_recheck_trigger="Next autonomous cycle.",
            methodology_assessment="ADAPT",
            methodology_change="Test a materially different method family.",
            decision_scope="INCOMPLETE_SEARCH",
            quality_verdict="INSUFFICIENT",
            cash_baseline_assessment="UNRESOLVED",
            instrument_families_examined=["ETF"],
            symbols_examined=["SPY"],
            method_family_assessments=[
                MethodFamilyResearchAssessment(
                    method_family="MEAN_REVERSION",
                    conclusion="No current candidate survived the initial screen.",
                    evidence_refs=["screen-1"],
                    after_cost_evidence="MODELED",
                )
            ],
            primary_sources_used=["IBKR PAPER"],
            executable_sources_used=[],
            after_cost_evidence="MODELED",
            sample_size_summary="One current screen; no global inference.",
            quality_limitations=["No executable candidate quote."],
            information_gaps=[_gap("OBTAINABLE_NOW")],
        )

    accountability = EconomicDecisionAccountability(
        sleeves=[
            sleeve(CapitalSleeve.REGULAR_SLEEVE),
            sleeve(CapitalSleeve.CONTINUOUS_SLEEVE),
        ],
        aggregate_assessment="Both sleeves use one information-quality schema.",
    )

    assert {
        tuple(item.model_dump(mode="json").keys()) for item in accountability.sleeves
    } == {tuple(accountability.sleeves[0].model_dump(mode="json").keys())}


def test_information_quality_preserves_timezone_requirement():
    regular = _accountability().sleeves[0].model_dump(mode="python")
    regular["evidence_as_of_utc"] = datetime(2026, 11, 27, 22, 0)

    with pytest.raises(ValidationError, match="timezone-aware"):
        SleeveEconomicAccountability.model_validate(regular)


def _trade_turn(family: str, sleeve: CapitalSleeve) -> AutonomousTurn:
    return AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=_proposal(family, sleeve),
        confidence="0.55",
        reasoning_summary="Host feedback considered.",
        economic_accountability=_accountability(),
    )


def _bundle() -> TraderInputBundle:
    return TraderInputBundle(
        decision_cycle_id="cycle-information-quality",
        utc_timestamp="2026-11-27T20:00:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": "20000"},
        broker_account_snapshot={"buying_power": "20000"},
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


def _research_result(
    request_id: str,
    *,
    success: bool = True,
    error: str | None = None,
    symbols: list[str] | None = None,
    tool: str = "MARKET_SCANNER",
) -> dict[str, object]:
    data = {
        "results": [
            {"contract": {"symbol": symbol, "secType": "STK"}}
            for symbol in (symbols or [])
        ]
    }
    if tool != "MARKET_SCANNER":
        data = {
            "contract": {
                "symbol": (symbols or ["SPY"])[0],
                "secType": "STK",
            },
            "bars": [{"close": 100}],
        }
    if tool == "OPTION_CHAIN":
        data = {
            "underlying": {"conId": 1, "symbol": (symbols or ["SPY"])[0], "secType": "STK"},
            "chains": [{"exchange": "SMART", "strikes": [100], "expirations": ["20261218"]}],
            "captured_at_utc": "2026-11-27T20:00:00Z",
        }
    return {
        "round": 1,
        "type": "research_result",
        "payload": {
            "request_id": request_id,
            "tool": tool,
            "success": success,
            "data": data,
            "error": error,
        },
    }


def _host_scope_result(
    request_id: str,
    *,
    symbol: str,
    sleeve: CapitalSleeve,
) -> dict[str, object]:
    result = _research_result(
        request_id, symbols=[symbol], tool="HISTORICAL_BARS"
    )
    contract = result["payload"]["data"]["contract"]
    result["payload"]["data"]["host_sleeve_context"] = {
        "schema": "HOST_RESEARCH_SLEEVE_CONTEXT_V1",
        "status": "RESOLVED",
        "capital_sleeve": sleeve.value,
        "eligible_sleeves": [sleeve.value],
        "family_sha256": ["f" * 64],
        "contract_sha256": sha256_json(contract),
    }
    return result


def _bind_modeled_refs_by_sleeve(
    accountability: EconomicDecisionAccountability,
) -> EconomicDecisionAccountability:
    sleeves = []
    for sleeve in accountability.sleeves:
        prefix = "regular" if sleeve.capital_sleeve == CapitalSleeve.REGULAR_SLEEVE else "continuous"
        methods = [
            method.model_copy(update={"evidence_refs": [f"{prefix}-model-{index + 1}"]})
            for index, method in enumerate(sleeve.method_family_assessments)
        ]
        sleeves.append(sleeve.model_copy(update={"method_family_assessments": methods}))
    return accountability.model_copy(update={"sleeves": sleeves})


def _modeled_scope_history() -> list[dict[str, object]]:
    return [
        _host_scope_result(
            "regular-model-1", symbol="S00", sleeve=CapitalSleeve.REGULAR_SLEEVE
        ),
        _host_scope_result(
            "regular-model-2", symbol="S01", sleeve=CapitalSleeve.REGULAR_SLEEVE
        ),
        _host_scope_result(
            "continuous-model-1", symbol="S00", sleeve=CapitalSleeve.CONTINUOUS_SLEEVE
        ),
        _host_scope_result(
            "continuous-model-2", symbol="S01", sleeve=CapitalSleeve.CONTINUOUS_SLEEVE
        ),
    ]


def _quality_accountability(
    *,
    decision_scope: str = "METHOD_FAMILY_ONLY",
    cash_assessment: str = "UNRESOLVED",
    evidence_refs: tuple[str, ...] = ("screen-ok",),
    method_count: int = 1,
    gap: InformationGapAcquisition | None = None,
    symbols: list[str] | None = None,
    method_names: tuple[str, ...] | None = None,
    primary_sources: tuple[str, ...] = ("IBKR PAPER",),
    method_evidence_refs: tuple[tuple[str, ...], ...] | None = None,
    method_after_cost_evidence: str = "NONE",
) -> EconomicDecisionAccountability:
    base = _accountability()
    sleeves = []
    for sleeve in base.sleeves:
        payload = sleeve.model_dump(mode="python")
        payload.update(
            {
                "decision_scope": decision_scope,
                "quality_verdict": (
                    "SUFFICIENT"
                    if decision_scope == "GLOBAL_OPPORTUNITY_SET"
                    else "LIMITED"
                ),
                "cash_baseline_assessment": cash_assessment,
                "instrument_families_examined": ["ETF", "STK"],
                "symbols_examined": list(symbols or ["SPY"]),
                "method_family_assessments": [
                    {
                        "method_family": method_name,
                        "conclusion": "Evaluated chronologically after modeled costs.",
                        "evidence_refs": list(
                            method_evidence_refs[index]
                            if method_evidence_refs is not None
                            else evidence_refs
                        ),
                        "after_cost_evidence": method_after_cost_evidence,
                    }
                    for index, method_name in enumerate(
                        method_names
                        or tuple(f"METHOD_{index + 1}" for index in range(method_count))
                    )
                ],
                "primary_sources_used": list(primary_sources),
                "executable_sources_used": [],
                "after_cost_evidence": method_after_cost_evidence,
                "sample_size_summary": "Chronological sample with explicit limitations.",
                "quality_limitations": [],
                "information_gaps": [] if gap is None else [gap],
            }
        )
        sleeves.append(SleeveEconomicAccountability.model_validate(payload))
    return EconomicDecisionAccountability(
        sleeves=sleeves,
        aggregate_assessment="Structured information-quality assessment.",
    )


def _no_trade(accountability: EconomicDecisionAccountability) -> AutonomousTurn:
    return AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.5",
        reasoning_summary="Evidence scope and limitations are explicit.",
        economic_accountability=accountability,
    )


def _process_observation_with_prior_gap() -> dict[str, object]:
    observation = _process_observation(0)
    observation["information_quality_obligations"] = {
        "schema": "INFORMATION_QUALITY_OBLIGATIONS_V1",
        "source": "HASH_VERIFIED_ACCEPTED_FINAL_OUTCOMES",
        "sleeves": {
            "REGULAR_SLEEVE": {
                "decision_scope": "INCOMPLETE_SEARCH",
                "unresolved_gaps": [
                    {
                        "gap_id": "fresh-chain",
                        "classification": "TEMPORARILY_UNAVAILABLE",
                        "required_information": "Fresh executable option chain.",
                        "expected_source": "IBKR PAPER",
                        "retry_trigger": "Next authenticated regular session.",
                        "impact": "Global cash comparison remains unsupported.",
                        "repeated_count": 2,
                        "first_cycle_id": "cycle-1",
                        "latest_cycle_id": "cycle-2",
                    }
                ],
                "prior_method_identities": ["BREAKOUT"],
                "prior_sources": ["IBKR PAPER"],
            }
        },
    }
    return observation


def test_relabeling_same_method_does_not_satisfy_prior_information_gap():
    policy = build_economic_feedback_policy(
        _projection(), _process_observation_with_prior_gap()
    )
    gap = _gap("TEMPORARILY_UNAVAILABLE", gap_id="fresh-chain")
    turn = _no_trade(
        _quality_accountability(
            gap=gap,
            evidence_refs=("bundle:market_data_snapshot",),
            method_names=("BREAKOUT_V2",),
        )
    )

    assert validate_economic_feedback_turn(
        turn, policy, bundle=_bundle()
    ) == "INFORMATION_GAP_ACQUISITION_REQUIRED:REGULAR_SLEEVE:fresh-chain"


@pytest.mark.parametrize(
    ("gap", "method_names", "primary_sources", "history"),
    [
        (
            _gap("TEMPORARILY_UNAVAILABLE", gap_id="fresh-chain").model_copy(
                update={"acquisition_attempt_refs": ["chain-retry"]}
            ),
            ("BREAKOUT_V2",),
            ("IBKR PAPER",),
            [_research_result("chain-retry", symbols=["SPY"], tool="OPTION_CHAIN")],
        ),
        (
            _gap("OWNER_OR_PROVIDER_REQUIRED", gap_id="fresh-chain").model_copy(
                update={
                    "acquisition_attempt_refs": ["provider-retry"],
                    "observed_failure_codes": ["PROVIDER_AUTH_REQUIRED"],
                }
            ),
            ("BREAKOUT_V2",),
            ("IBKR PAPER",),
            [
                _research_result(
                    "provider-retry",
                    success=False,
                    error="PROVIDER_AUTH_REQUIRED",
                    tool="OPTION_CHAIN",
                )
            ],
        ),
        (
            _gap(
                "NOT_ECONOMIC_TO_ACQUIRE",
                gap_id="fresh-chain",
                rationale="Signal decay exceeds the maximum value of the delayed chain.",
            ),
            ("BREAKOUT_V2",),
            ("IBKR PAPER",),
            [],
        ),
    ],
)
def test_prior_gap_accepts_attempt_provider_transition_or_quantified_deprioritization(
    gap, method_names, primary_sources, history
):
    policy = build_economic_feedback_policy(
        _projection(), _process_observation_with_prior_gap()
    )
    turn = _no_trade(
        _quality_accountability(
            gap=gap,
            evidence_refs=("bundle:market_data_snapshot",),
            method_names=method_names,
            primary_sources=primary_sources,
        )
    )

    assert validate_economic_feedback_turn(
        turn, policy, history=history, bundle=_bundle()
    ) is None


def test_host_carries_closed_regular_gap_and_reopening_requires_followup():
    from ibkr_paper_30d.autonomous_research import _closed_regular_accountability

    policy = build_economic_feedback_policy(_projection(), _process_observation_with_prior_gap())
    closed = _v4_bundle(regular_status="BLOCK").model_copy(update={"market_session_state": "AFTER_HOURS"})
    regular = _closed_regular_accountability(closed, policy)
    assert [item.gap_id for item in regular.deferred_information_gaps] == ["fresh-chain"]
    assert not regular.information_gaps and not regular.resolved_information_gaps
    account = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    continuous = account.sleeves[1]
    turn = _no_trade(account.model_copy(update={"sleeves": [regular, continuous]}))
    assert validate_economic_feedback_turn(turn, policy, bundle=closed) is None
    invalid = continuous.model_copy(update={"decision_scope": "INCOMPLETE_SEARCH", "information_gaps": []})
    invalid_turn = _no_trade(account.model_copy(update={"sleeves": [regular, invalid]}))
    assert validate_economic_feedback_turn(invalid_turn, policy, bundle=closed) is not None
    assert _closed_regular_accountability(_v4_bundle(), policy) is None
    assert _closed_regular_accountability(closed.model_copy(update={"open_orders_snapshot": [{}]}), policy) is None
    wrong = regular.deferred_information_gaps[0].model_copy(update={"gap_id": "unrelated"})
    forged = regular.model_copy(update={"deferred_information_gaps": [wrong]})
    forged_turn = _no_trade(account.model_copy(update={"sleeves": [forged, continuous]}))
    assert validate_economic_feedback_turn(forged_turn, policy, bundle=closed) == (
        "INFORMATION_GAP_DEFERRAL_UNSUPPORTED:REGULAR_SLEEVE:session"
    )
    mixed = closed.model_copy(deep=True)
    mixed.multi_sleeve_portfolio["entry_eligibility"]["REGULAR_SLEEVE"]["reason_codes"].append("UNKNOWN")
    assert _closed_regular_accountability(mixed, policy) is None
    assert validate_economic_feedback_turn(_no_trade(account), policy, bundle=_v4_bundle()) == (
        "INFORMATION_GAP_FOLLOWUP_REQUIRED:REGULAR_SLEEVE:fresh-chain"
    )


def test_closed_regular_prior_gap_does_not_block_continuous_assessment():
    policy = build_economic_feedback_policy(
        _projection(), _process_observation_with_prior_gap()
    )
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot",),
        method_names=("MEAN_REVERSION",),
    )
    regular_payload = accountability.sleeves[0].model_dump(mode="python")
    regular_payload.update(
        {
            "availability": "CLOSED",
            "decision_scope": "SESSION_UNAVAILABLE",
            "quality_verdict": "INSUFFICIENT",
            "cash_baseline_assessment": "UNRESOLVED",
            "information_gaps": [
                _gap("TEMPORARILY_UNAVAILABLE", gap_id="regular-session")
            ],
        }
    )
    regular = SleeveEconomicAccountability.model_validate(regular_payload)
    turn = _no_trade(
        accountability.model_copy(
            update={"sleeves": [regular, accountability.sleeves[1]]}
        )
    )

    assert validate_economic_feedback_turn(
        turn, policy, bundle=_bundle()
    ) is None


def test_quality_evidence_refs_require_successful_current_result_or_allowed_bundle_ref():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    valid = _no_trade(
        _quality_accountability(
            evidence_refs=("screen-ok", "bundle:market_data_snapshot")
        )
    )

    assert validate_economic_feedback_turn(
        valid,
        policy,
        history=[_research_result("screen-ok", symbols=["SPY"])],
        bundle=_bundle(),
    ) is None

    invalid = _no_trade(
        _quality_accountability(evidence_refs=("bundle:untrusted_secret",))
    )
    assert validate_economic_feedback_turn(
        invalid, policy, history=[], bundle=_bundle()
    ) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "bundle:untrusted_secret"
    )


def test_research_history_evidence_ref_resolves_only_to_current_successful_result():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    prefixed = "research_history:screen-ok"
    valid = _no_trade(_quality_accountability(evidence_refs=(prefixed,)))

    assert validate_economic_feedback_turn(
        valid,
        policy,
        history=[_research_result("screen-ok", symbols=["SPY"])],
        bundle=_bundle(),
    ) is None

    assert validate_economic_feedback_turn(
        valid,
        policy,
        history=[_research_result("different-result", symbols=["SPY"])],
        bundle=_bundle(),
    ) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "research_history:screen-ok"
    )


def test_entry_eligibility_is_valid_host_evidence_for_each_sleeve():
    accountability = _quality_accountability()
    sleeves = []
    for sleeve in accountability.sleeves:
        sleeve_name = sleeve.capital_sleeve.value
        method = sleeve.method_family_assessments[0].model_copy(
            update={
                "evidence_refs": [
                    "bundle:multi_sleeve_portfolio.entry_eligibility."
                    f"{sleeve_name}"
                ]
            }
        )
        sleeves.append(
            sleeve.model_copy(update={"method_family_assessments": [method]})
        )

    assert validate_economic_feedback_turn(
        _no_trade(accountability.model_copy(update={"sleeves": sleeves})),
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        bundle=_v4_bundle(),
    ) is None


def test_failed_acquisition_requires_exact_tool_failure_code():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _gap("TEMPORARILY_UNAVAILABLE").model_copy(
        update={"acquisition_attempt_refs": ["chain-failed"]}
    )
    turn = _no_trade(
        _quality_accountability(
            gap=gap,
            evidence_refs=("bundle:market_data_snapshot",),
        )
    )
    history = [
        _research_result(
            "chain-failed", success=False, error="BROKER_MARKET_DATA_NOT_SUBSCRIBED", tool="OPTION_CHAIN"
        )
    ]

    assert validate_economic_feedback_turn(
        turn, policy, history=history, bundle=_bundle()
    ) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:chain-failed"
    )

    exact = gap.model_copy(
        update={"observed_failure_codes": ["BROKER_MARKET_DATA_NOT_SUBSCRIBED"]}
    )
    assert validate_economic_feedback_turn(
        _no_trade(
            _quality_accountability(
                gap=exact,
                evidence_refs=("bundle:market_data_snapshot",),
            )
        ),
        policy,
        history=history,
        bundle=_bundle(),
    ) is None


def _workspace_script_gap(gap_id, codes):
    return _gap("OBTAINABLE_NOW", gap_id=gap_id).model_copy(update={
        "required_information": "Run the research script tools/model.py for the registered methodology.",
        "instrument_scope": "local methodology", "history_depth": "latest run", "resolution": "per run",
        "expected_source": "Registered workspace script and sandbox result",
        "acquisition_attempt_refs": ["script-read", "script-run"], "observed_failure_codes": codes,
    })


def _script_read():
    item = _research_result("script-read", tool="WORKSPACE")
    item["payload"]["data"] = {"path": "tools/model.py", "content": "print('ok')"}
    return item


def test_failed_script_acquisition_uses_specific_host_failure_codes():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _workspace_script_gap("bounded-script-run", ["SANDBOX_TIMEOUT", "returncode:124"])
    script_read = _script_read()
    script_run = _research_result(
        "script-run",
        tool="RUN_RESEARCH_SCRIPT",
        success=False,
        error="run_failed",
    )
    script_run["payload"]["data"] = {
        "schema": "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1",
        "script_path": "tools/model.py",
        "status": "TIMEOUT",
        "error": "run_failed",
        "error_type": "SANDBOX_TIMEOUT",
        "failure_reason": "SANDBOX_TIMEOUT",
        "returncode": 124,
        "stderr": "research worker timed out\n",
    }

    assert validate_economic_feedback_turn(
        _no_trade(
            _quality_accountability(
                gap=gap,
                evidence_refs=("bundle:market_data_snapshot",),
            )
        ),
        policy,
        history=[script_read, script_run],
        bundle=_bundle(),
    ) is None


def test_failed_script_timeout_treats_returncode_124_as_redundant_detail():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _workspace_script_gap("bounded-script-run", ["SANDBOX_TIMEOUT"])
    script_read = _script_read()
    script_run = _research_result(
        "script-run",
        tool="RUN_RESEARCH_SCRIPT",
        success=False,
        error="run_failed",
    )
    script_run["payload"]["data"] = {
        "schema": "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1",
        "script_path": "tools/model.py",
        "status": "TIMEOUT",
        "error_type": "SANDBOX_TIMEOUT",
        "failure_reason": "SANDBOX_TIMEOUT",
        "returncode": 124,
    }

    assert validate_economic_feedback_turn(
        _no_trade(
            _quality_accountability(
                gap=gap,
                evidence_refs=("bundle:market_data_snapshot",),
            )
        ),
        policy,
        history=[script_read, script_run],
        bundle=_bundle(),
    ) is None


@pytest.mark.parametrize(("codes", "accepted"), [
    (["FileNotFoundError"], True),
    (["FileNotFoundError", "run_failed"], True),
    (["FileNotFoundError", "returncode:1"], True),
    (["FileNotFoundError", "returncode:2"], False),
    (["FileNotFoundError", "connection_failed"], False),
    (["run_failed"], False),
])
def test_failed_script_specific_error_does_not_require_redundant_exit_details(codes, accepted):
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _workspace_script_gap("script-input-not-found", codes)
    script_run = _research_result("script-run", tool="RUN_RESEARCH_SCRIPT", success=False, error="run_failed")
    script_run["payload"]["data"] = {
        "schema": "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1", "script_path": "tools/model.py",
        "status": "FAIL", "error": "run_failed", "error_type": "FileNotFoundError",
        "failure_reason": "FileNotFoundError", "returncode": 1,
    }
    outcome = validate_economic_feedback_turn(
        _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",))),
        policy, history=[_script_read(), script_run], bundle=_bundle(),
    )
    assert (outcome is None) is accepted


def test_completed_script_no_data_is_a_host_observed_gap_outcome():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _workspace_script_gap("script-ingestion", ["RUN_RESEARCH_SCRIPT_STATUS_NO_DATA"])
    script_read = _script_read()
    script_run = _research_result(
        "script-run", tool="RUN_RESEARCH_SCRIPT", success=True
    )
    script_run["payload"]["data"] = {
        "schema": "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1",
        "script_path": "tools/model.py",
        "status": "COMPLETED",
        "returncode": 0,
        "stdout": '{"status": "NO_DATA"}\n',
        "stderr": "",
    }

    assert validate_economic_feedback_turn(
        _no_trade(
            _quality_accountability(
                gap=gap,
                evidence_refs=("bundle:market_data_snapshot",),
            )
        ),
        policy,
        history=[script_read, script_run],
        bundle=_bundle(),
    ) is None


def test_obtainable_now_gap_requires_current_cycle_attempt():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _gap("OBTAINABLE_NOW", gap_id="fresh-chain")

    assert validate_economic_feedback_turn(
        _no_trade(_quality_accountability(gap=gap)),
        policy,
        history=[_research_result("screen-ok", symbols=["SPY"])],
        bundle=_bundle(),
    ) == "INFORMATION_GAP_ACQUISITION_REQUIRED:REGULAR_SLEEVE:fresh-chain"


def test_cash_dominance_requires_global_scope():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    turn = _no_trade(
        _quality_accountability(
            decision_scope="METHOD_FAMILY_ONLY",
            cash_assessment="DOMINATES",
        )
    )

    assert validate_economic_feedback_turn(
        turn,
        policy,
        history=[_research_result("screen-ok", symbols=["SPY"])],
        bundle=_bundle(),
    ) == "INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:REGULAR_SLEEVE"


def test_regular_global_scope_requires_host_observed_fifty_symbols_and_two_methods():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    symbols = [f"S{index:02d}" for index in range(49)]
    turn = _no_trade(
        _bind_modeled_refs_by_sleeve(_quality_accountability(
            decision_scope="GLOBAL_OPPORTUNITY_SET",
            cash_assessment="DOMINATES",
            method_count=2,
            symbols=symbols,
            method_evidence_refs=(("model-one",), ("model-two",)),
            method_after_cost_evidence="MODELED",
        ))
    )

    assert validate_economic_feedback_turn(
        turn,
        policy,
        history=[
            _research_result("screen", symbols=symbols),
            *_modeled_scope_history(),
        ],
        bundle=_bundle(),
    ) == "INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:REGULAR_SLEEVE"

    symbols.append("S49")
    complete = _no_trade(
        _bind_modeled_refs_by_sleeve(_quality_accountability(
            decision_scope="GLOBAL_OPPORTUNITY_SET",
            cash_assessment="DOMINATES",
            method_count=2,
            symbols=symbols,
            method_evidence_refs=(("model-one",), ("model-two",)),
            method_after_cost_evidence="MODELED",
        ))
    )
    assert validate_economic_feedback_turn(
        complete,
        policy,
        history=[
            _research_result("screen", symbols=symbols),
            *_modeled_scope_history(),
        ],
        bundle=_bundle(),
    ) is None


def test_continuous_global_scope_requires_two_cost_aware_method_families():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    accountability = _bind_modeled_refs_by_sleeve(_quality_accountability(
        decision_scope="GLOBAL_OPPORTUNITY_SET",
        method_count=2,
        symbols=[f"S{index:02d}" for index in range(50)],
        method_evidence_refs=(("model-one",), ("model-two",)),
        method_after_cost_evidence="MODELED",
    ))
    continuous = accountability.sleeves[1]
    payload = continuous.model_dump(mode="python")
    payload["method_family_assessments"] = payload["method_family_assessments"][:1]
    incomplete_continuous = SleeveEconomicAccountability.model_validate(payload)
    turn = _no_trade(
        accountability.model_copy(
            update={"sleeves": [accountability.sleeves[0], incomplete_continuous]}
        )
    )
    symbols = [f"S{index:02d}" for index in range(50)]

    assert validate_economic_feedback_turn(
        turn,
        policy,
        history=[
            _research_result("screen", symbols=symbols),
            *_modeled_scope_history(),
        ],
        bundle=_bundle(),
    ) == "INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:CONTINUOUS_SLEEVE"


def test_six_no_candidate_cycles_require_adaptation_only_for_available_sleeves():
    policy = build_economic_feedback_policy(
        _projection(), _process_observation(6)
    )
    unchanged = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.4",
        reasoning_summary="No candidate.",
        economic_accountability=_accountability(),
    )

    assert policy["adaptation_required"] is True
    assert validate_economic_feedback_turn(unchanged, policy) == (
        "ECONOMIC_FEEDBACK_ADAPTATION_REQUIRED:REGULAR_SLEEVE,CONTINUOUS_SLEEVE"
    )

    adapted = unchanged.model_copy(
        update={
            "economic_accountability": _accountability(
                regular_assessment="ADAPT", continuous_assessment="ADAPT"
            )
        }
    )
    history = []
    definitions = {}
    sleeves = []
    for sleeve in adapted.economic_accountability.sleeves:
        revision, events, known = _adaptation_revision(sleeve=sleeve.capital_sleeve.value)
        sleeves.append(sleeve.model_copy(update={"methodology_revision": revision}))
        history.extend(events)
        definitions.update(known)
    adapted = adapted.model_copy(update={"economic_accountability": adapted.economic_accountability.model_copy(update={"sleeves": sleeves})})
    policy["method_definitions"] = definitions
    assert validate_economic_feedback_turn(adapted, policy, history=history) is None


def test_closed_sleeve_is_exempt_from_adaptation_obligation():
    policy = build_economic_feedback_policy(
        _projection(), _process_observation(6)
    )
    accountability = _accountability(continuous_assessment="ADAPT")
    regular = accountability.sleeves[0].model_copy(
        update={"availability": "CLOSED"}
    )
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.4",
        reasoning_summary="Regular market closed; continuous method changed.",
        economic_accountability=accountability.model_copy(
            update={"sleeves": [regular, accountability.sleeves[1]]}
        ),
    )

    revision, history, definitions = _adaptation_revision(sleeve="CONTINUOUS_SLEEVE")
    continuous = accountability.sleeves[1].model_copy(update={"methodology_revision": revision})
    turn = turn.model_copy(update={"economic_accountability": accountability.model_copy(update={"sleeves": [regular, continuous]})})
    policy["method_definitions"] = definitions
    assert validate_economic_feedback_turn(turn, policy, history=history) is None


def test_negative_expectancy_quarantine_requires_five_authoritative_closed_trades():
    losing = {
        "capital_sleeve": "REGULAR_SLEEVE",
        "method_family": "REPEATED_BREAKOUT",
        "closed_trade_count": 5,
        "net_pnl_usd": "-25.00",
        "expectancy_usd": "-5.00",
    }
    policy = build_economic_feedback_policy(
        _projection(losing), _process_observation(0)
    )

    assert policy["quarantined_method_families"] == [
        {
            "capital_sleeve": "REGULAR_SLEEVE",
            "method_family": "REPEATED_BREAKOUT",
            "method_identity": "REPEATED_BREAKOUT",
            "closed_trade_count": 5,
            "expectancy_usd": "-5.00",
            "evidence_source": "MODEL_FILL_IMPORTED",
        }
    ]
    assert validate_economic_feedback_turn(
        _trade_turn("REPEATED_BREAKOUT", CapitalSleeve.REGULAR_SLEEVE), policy
    ) == "ECONOMIC_FEEDBACK_METHOD_QUARANTINED:REGULAR_SLEEVE:REPEATED_BREAKOUT"
    assert validate_economic_feedback_turn(
        _trade_turn("REPEATED_BREAKOUT", CapitalSleeve.CONTINUOUS_SLEEVE), policy
    ) is None


def test_small_sample_nonnegative_and_shadow_results_never_quarantine():
    families = (
        {
            "capital_sleeve": "REGULAR_SLEEVE",
            "method_family": "FOUR_LOSSES",
            "closed_trade_count": 4,
            "net_pnl_usd": "-40",
            "expectancy_usd": "-10",
        },
        {
            "capital_sleeve": "CONTINUOUS_SLEEVE",
            "method_family": "ZERO_EXPECTANCY",
            "closed_trade_count": 8,
            "net_pnl_usd": "0",
            "expectancy_usd": "0",
        },
    )
    policy = build_economic_feedback_policy(
        _projection(*families), _process_observation(5)
    )

    assert policy["adaptation_required"] is False
    assert policy["quarantined_method_families"] == []


def test_management_action_is_not_blocked_by_entry_family_quarantine():
    policy = build_economic_feedback_policy(
        _projection(
            {
                "capital_sleeve": "REGULAR_SLEEVE",
                "method_family": "LOSING_ENTRY",
                "closed_trade_count": 8,
                "net_pnl_usd": "-80",
                "expectancy_usd": "-10",
            }
        ),
        _process_observation(6),
    )
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.CLOSE_POSITION,
        position_action=AutonomousPositionAction(
            symbol="SPY",
            sec_type="STK",
            contract_id=1,
            action="SELL",
            quantity="1",
            order_type="MKT",
            reason="Reduce existing risk.",
            capital_sleeve=CapitalSleeve.REGULAR_SLEEVE,
        ),
        confidence="0.8",
        reasoning_summary="Close existing risk.",
        economic_accountability=_accountability(),
    )

    assert validate_economic_feedback_turn(turn, policy) is None


def test_malformed_or_non_authoritative_projection_cannot_activate_quarantine():
    malformed = _projection(
        {
            "capital_sleeve": "REGULAR_SLEEVE",
            "method_family": "SHADOW_ALIAS",
            "closed_trade_count": 99,
            "net_pnl_usd": "-999",
            "expectancy_usd": "-10",
        }
    )
    malformed["status"] = "UNKNOWN"
    malformed["actual"]["source_event_type"] = "shadow_candidate_outcome"

    policy = build_economic_feedback_policy(malformed, _process_observation(0))

    assert policy["status"] == "INACTIVE_EVIDENCE_UNAVAILABLE"
    assert policy["quarantined_method_families"] == []


def test_active_adaptation_policy_rejects_missing_accountability():
    policy = build_economic_feedback_policy(_projection(), _process_observation(6))
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.4",
        reasoning_summary="No accountability supplied.",
    )

    assert validate_economic_feedback_turn(turn, policy) == (
        "ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED"
    )


def test_trivial_version_alias_cannot_evade_quarantined_method_identity():
    policy = build_economic_feedback_policy(
        _projection(
            {
                "capital_sleeve": "REGULAR_SLEEVE",
                "method_family": "REPEATED_BREAKOUT",
                "closed_trade_count": 5,
                "net_pnl_usd": "-25",
                "expectancy_usd": "-5",
            }
        ),
        _process_observation(0),
    )

    assert validate_economic_feedback_turn(
        _trade_turn("repeated-breakout-v2", CapitalSleeve.REGULAR_SLEEVE),
        policy,
    ) == "ECONOMIC_FEEDBACK_METHOD_QUARANTINED:REGULAR_SLEEVE:REPEATED_BREAKOUT"


def test_unavailable_or_malformed_learning_evidence_yields_inactive_policy():
    policy = build_economic_feedback_policy(
        {"schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1", "status": "UNAVAILABLE"},
        {"schema": "UNKNOWN", "consecutive_cycles_with_no_candidates": 999},
    )

    assert policy["status"] == "INACTIVE_EVIDENCE_UNAVAILABLE"
    assert policy["adaptation_required"] is False
    assert policy["quarantined_method_families"] == []
    assert validate_economic_feedback_turn(
        _trade_turn("ANY_METHOD", CapitalSleeve.REGULAR_SLEEVE), policy
    ) is None


def _v4_bundle(
    *, regular_status: str = "PASS", continuous_status: str = "PASS"
) -> TraderInputBundle:
    from ibkr_paper_30d.multi_universe_models import REGULAR_DAY1_PRODUCT_FAMILY, ProductFamilyKey

    families = {
        "REGULAR_SLEEVE": REGULAR_DAY1_PRODUCT_FAMILY,
        "CONTINUOUS_SLEEVE": ProductFamilyKey(
            security_type="CRYPTO", venue_or_routing="PAXOS", quantity_semantics="BASE_UNITS",
            order_representation="DIRECT", lifecycle_behavior="BROKER_MANAGED",
        ),
    }
    return _bundle().model_copy(
        update={
            "multi_sleeve_portfolio": {
                "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
                "entry_eligibility": {
                    "REGULAR_SLEEVE": {
                        "status": regular_status,
                        "eligible_family_sha256": [families["REGULAR_SLEEVE"].sha256],
                        "reason_codes": (
                            [] if regular_status == "PASS" else ["FAMILY_SESSION_CLOSED"]
                        ),
                    },
                    "CONTINUOUS_SLEEVE": {
                        "status": continuous_status,
                        "eligible_family_sha256": [families["CONTINUOUS_SLEEVE"].sha256],
                        "reason_codes": (
                            [] if continuous_status == "PASS" else ["FAMILY_SESSION_CLOSED"]
                        ),
                    },
                },
                "execution_economics": {},
            },
            "product_capability_snapshot": {
                "families": [{"family": family.model_dump(mode="json"), "family_sha256": family.sha256, "executable": True} for family in families.values()],
                "authenticated_sessions": {family.sha256: {"authenticated": True, "tradable_now": True, "eligible_sleeves": [name]} for name, family in families.items()},
            },
        }
    )


def test_active_v4_enforces_quality_when_learning_projection_is_unavailable():
    policy = build_economic_feedback_policy(None, _process_observation(0))
    turn = AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        decision=TraderDecision.NO_TRADE,
        confidence="0.4",
        reasoning_summary="No accountability supplied.",
    )

    assert validate_economic_feedback_turn(
        turn, policy, bundle=_v4_bundle()
    ) == "ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED"


@pytest.mark.parametrize("has_matching_attempt", [True, False])
@pytest.mark.parametrize("session_code", ["MARKET_SESSION_AFTER_HOURS", "MARKET_SESSION_PREMARKET"])
def test_no_trade_uses_host_closed_gate_and_keeps_context_out_of_acquisition(has_matching_attempt, session_code):
    bundle = _v4_bundle(regular_status="BLOCK")
    if session_code == "MARKET_SESSION_PREMARKET":
        bundle = bundle.model_copy(update={"market_session_state": "PREMARKET"})
    base = _accountability()
    market = "bundle:market_data_snapshot"
    entry = "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE"
    gap = _gap("TEMPORARILY_UNAVAILABLE")
    regular = base.sleeves[0].model_copy(update={
        "availability": "CLOSED",
        "decision_scope": "SESSION_UNAVAILABLE",
        "primary_sources_used": [market],
        "information_gaps": [gap.model_copy(update={
            "acquisition_attempt_refs": [market],
            "observed_failure_codes": ["MARKET_SESSION_NOT_REGULAR", session_code],
        })],
    })
    continuous = base.sleeves[1].model_copy(update={
        "primary_sources_used": ["current-news"],
        "information_gaps": [gap.model_copy(update={
            "gap_id": "btc-history",
            "required_information": "Independent BTC observations.",
            "expected_source": "IBKR.",
            "instrument_scope": "BTC",
            "history_depth": "Several independent episodes.",
            "resolution": "Chronological study.",
            "acquisition_attempt_refs": ["btc-bars", "current-news"] if has_matching_attempt else ["current-news"],
        })],
    })
    news = _host_scope_result("current-news", symbol="BTC", sleeve=CapitalSleeve.CONTINUOUS_SLEEVE)
    news["payload"]["tool"] = "NEWS_SEARCH"
    history = [news, _host_scope_result("btc-bars", symbol="BTC", sleeve=CapitalSleeve.CONTINUOUS_SLEEVE)]
    turn = _no_trade(base.model_copy(update={"sleeves": [regular, continuous]}))
    policy = {"prior_information_obligations": {"sleeves": {"CONTINUOUS_SLEEVE": {"unresolved_gaps": [{
        "gap_id": "btc-history", "classification": "TEMPORARILY_UNAVAILABLE",
        "required_information": "Recent BTC historical bars.", "instrument_scope": "BTC",
        "expected_source": "IBKR historical bars.", "resolution": "Hourly bars",
    }]}}}}
    normalized = economic_feedback.normalize_no_trade_gap_evidence(
        turn, history=history, bundle=bundle, policy=policy
    )

    closed, active = normalized.economic_accountability.sleeves
    assert closed.information_gaps[0].acquisition_attempt_refs == [entry]
    assert closed.information_gaps[0].observed_failure_codes == ["FAMILY_SESSION_CLOSED"]
    assert active.primary_sources_used == ["current-news"]
    assert active.information_gaps[0].required_information == "Recent BTC historical bars."
    if has_matching_attempt:
        assert active.information_gaps[0].acquisition_attempt_refs == ["btc-bars"]
        assert validate_economic_feedback_turn(normalized, policy, history=history, bundle=bundle) is None
    else:
        assert active.information_gaps[0].acquisition_attempt_refs == ["current-news"]
        assert validate_economic_feedback_turn(normalized, policy, history=history, bundle=bundle) == (
            "INFORMATION_GAP_EVIDENCE_UNRELATED:CONTINUOUS_SLEEVE:current-news"
        )
    assert normalized.decision is turn.decision


def test_method_assessment_requires_nonempty_host_evidence_refs():
    turn = _no_trade(_quality_accountability(evidence_refs=()))

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        bundle=_bundle(),
    ) == "INFORMATION_QUALITY_METHOD_EVIDENCE_REQUIRED:REGULAR_SLEEVE:METHOD_1"


def test_executable_method_evidence_requires_quote_or_feasibility_result():
    accountability = _quality_accountability(evidence_refs=("scan",))
    sleeves = []
    for sleeve in accountability.sleeves:
        method = sleeve.method_family_assessments[0].model_copy(
            update={"after_cost_evidence": "EXECUTABLE"}
        )
        sleeves.append(sleeve.model_copy(update={"method_family_assessments": [method]}))
    turn = _no_trade(accountability.model_copy(update={"sleeves": sleeves}))

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[_research_result("scan", symbols=["SPY"])],
        bundle=_bundle(),
    ) == "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:scan"


def test_executable_method_allows_supplementary_bundle_context_with_quote():
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot", "quote-ok"),
        method_after_cost_evidence="EXECUTABLE",
    )
    continuous = accountability.sleeves[1].model_copy(
        update={
            "method_family_assessments": [
                method.model_copy(
                    update={
                        "after_cost_evidence": "NONE",
                        "evidence_refs": ["bundle:market_data_snapshot"],
                    }
                )
                for method in accountability.sleeves[1].method_family_assessments
            ]
        }
    )
    accountability = accountability.model_copy(
        update={"sleeves": [accountability.sleeves[0], continuous]}
    )
    quote = _research_result("quote-ok", symbols=["SPY"], tool="QUOTE")
    quote["payload"]["data"] = {
        "contract": {
            "symbol": "SPY",
            "secType": "STK",
            "conId": 1,
            "exchange": "SMART",
        },
        "bid": "100",
        "ask": "101",
        "market_data_type": 1,
        "captured_at_utc": "2026-11-27T20:00:00Z",
        "price_time_evidence": [
            {
                "price_source": "bid_ask",
                "source": "BROKER_PRICE_EVENT",
                "source_time_utc": "2026-11-27T19:59:59Z",
                "bid": "100",
                "ask": "101",
            }
        ],
    }

    assert validate_economic_feedback_turn(
        _no_trade(accountability),
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[quote],
        bundle=_v4_bundle(),
    ) is None


def test_supplementary_executable_quote_must_match_the_method_sleeve():
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot", "quote-wrong-sleeve"),
        method_after_cost_evidence="EXECUTABLE",
    )
    continuous = accountability.sleeves[1].model_copy(
        update={
            "method_family_assessments": [
                method.model_copy(
                    update={
                        "after_cost_evidence": "NONE",
                        "evidence_refs": ["bundle:market_data_snapshot"],
                    }
                )
                for method in accountability.sleeves[1].method_family_assessments
            ]
        }
    )
    turn = _no_trade(
        accountability.model_copy(
            update={"sleeves": [accountability.sleeves[0], continuous]}
        )
    )
    quote = _research_result("quote-wrong-sleeve", tool="QUOTE")
    quote["payload"]["data"] = {
        "contract": {
            "symbol": "ETH",
            "secType": "CRYPTO",
            "conId": 2,
            "exchange": "PAXOS",
        },
        "bid": "3000",
        "ask": "3001",
        "market_data_type": 1,
        "captured_at_utc": "2026-11-27T20:00:00Z",
        "price_time_evidence": [
            {
                "price_source": "bid_ask",
                "source": "BROKER_PRICE_EVENT",
                "source_time_utc": "2026-11-27T19:59:59Z",
                "bid": "3000",
                "ask": "3001",
            }
        ],
    }

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[quote],
        bundle=_v4_bundle(),
    ) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "quote-wrong-sleeve"
    )


def test_no_trade_downgrades_unsupported_after_cost_claim_without_inventing_evidence():
    turn = _no_trade(
        _quality_accountability(
            evidence_refs=("bundle:market_data_snapshot",),
            method_after_cost_evidence="EXECUTABLE",
        )
    )
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))

    assert validate_economic_feedback_turn(turn, policy, bundle=_bundle()) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "bundle:market_data_snapshot"
    )

    normalized = downgrade_unsupported_no_trade_after_cost_claims(
        turn, history=[], bundle=_bundle()
    )

    assert normalized.reason_codes[-1] == (
        "HOST_DOWNGRADED_UNSUPPORTED_AFTER_COST_EVIDENCE"
    )
    assert all(
        method.after_cost_evidence == "NONE"
        for sleeve in normalized.economic_accountability.sleeves
        for method in sleeve.method_family_assessments
    )
    assert validate_economic_feedback_turn(
        normalized, policy, bundle=_bundle()
    ) is None


def test_candidate_economic_estimates_require_current_relevant_evidence():
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot",)
    )
    candidate = EconomicCandidateAssessment(
        symbol="SPY",
        sec_type="STK",
        method_family="METHOD_1",
        disposition="REJECT_AFTER_COSTS",
        gross_expected_value="5",
        estimated_total_costs="1",
        net_expected_value="4",
        estimate_basis="Unsupported narrative estimate.",
        reason="Rejected after modeled costs.",
        evidence_refs=[],
        after_cost_rationale="Claimed positive value after costs.",
    )
    sleeves = [
        sleeve.model_copy(
            update={
                "strongest_alternatives_examined": [candidate],
                "no_identifiable_candidate": False,
            }
        )
        if sleeve.capital_sleeve == CapitalSleeve.REGULAR_SLEEVE
        else sleeve
        for sleeve in accountability.sleeves
    ]
    turn = _no_trade(accountability.model_copy(update={"sleeves": sleeves}))
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))

    assert validate_economic_feedback_turn(turn, policy, bundle=_bundle()) == (
        "INFORMATION_QUALITY_CANDIDATE_EVIDENCE_REQUIRED:REGULAR_SLEEVE:SPY"
    )

    normalized = downgrade_unsupported_no_trade_after_cost_claims(
        turn, history=[], bundle=_bundle()
    )
    normalized_candidate = normalized.economic_accountability.sleeves[
        0
    ].strongest_alternatives_examined[0]
    assert normalized_candidate.gross_expected_value is None
    assert normalized_candidate.estimated_total_costs is None
    assert normalized_candidate.net_expected_value is None
    assert normalized_candidate.after_cost_rationale is None
    assert validate_economic_feedback_turn(normalized, policy, bundle=_bundle()) is None


def test_modeled_method_evidence_must_match_declared_sleeve_and_symbol():
    contract = {"conId": 1, "symbol": "QQQ", "secType": "STK"}
    modeled = _research_result(
        "modeled-wrong-symbol",
        symbols=["QQQ"],
        tool="HISTORICAL_BARS",
    )
    modeled["payload"]["data"]["host_sleeve_context"] = {
        "schema": "HOST_RESEARCH_SLEEVE_CONTEXT_V1",
        "status": "RESOLVED",
        "capital_sleeve": "REGULAR_SLEEVE",
        "eligible_sleeves": ["REGULAR_SLEEVE"],
        "family_sha256": ["f" * 64],
        "contract_sha256": sha256_json(contract),
    }
    accountability = _quality_accountability(
        evidence_refs=("modeled-wrong-symbol",),
        method_after_cost_evidence="MODELED",
        symbols=["SPY"],
    )

    assert validate_economic_feedback_turn(
        _no_trade(accountability),
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[modeled],
        bundle=_bundle(),
    ) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "modeled-wrong-symbol"
    )


def test_gap_resolution_accepts_prefixed_current_research_reference():
    policy = build_economic_feedback_policy(
        _projection(), _process_observation_with_prior_gap()
    )
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot",),
        method_names=("BREAKOUT",),
    )
    regular = accountability.sleeves[0].model_copy(
        update={
            "resolved_information_gaps": [
                InformationGapResolution(
                    gap_id="fresh-chain",
                    resolution_summary="Fresh chain was acquired and evaluated.",
                    resolution_evidence_refs=["research_history:chain-ok"],
                )
            ]
        }
    )

    assert validate_economic_feedback_turn(
        _no_trade(
            accountability.model_copy(
                update={"sleeves": [regular, accountability.sleeves[1]]}
            )
        ),
        policy,
        history=[_research_result("chain-ok", symbols=["SPY"], tool="OPTION_CHAIN")],
        bundle=_bundle(),
    ) is None


def test_empty_execution_economics_bundle_cannot_support_executable_claim():
    accountability = _quality_accountability(
        evidence_refs=("bundle:multi_sleeve_portfolio.execution_economics",)
    )
    sleeves = [
        sleeve.model_copy(
            update={
                "method_family_assessments": [
                    sleeve.method_family_assessments[0].model_copy(
                        update={"after_cost_evidence": "EXECUTABLE"}
                    )
                ]
            }
        )
        for sleeve in accountability.sleeves
    ]

    assert validate_economic_feedback_turn(
        _no_trade(accountability.model_copy(update={"sleeves": sleeves})),
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        bundle=_v4_bundle(),
    ) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "bundle:multi_sleeve_portfolio.execution_economics"
    )


def test_nonempty_execution_economics_is_context_not_executable_market_evidence():
    accountability = _quality_accountability(
        evidence_refs=("bundle:multi_sleeve_portfolio.execution_economics",),
        method_after_cost_evidence="EXECUTABLE",
    )
    bundle = _v4_bundle().model_copy(
        update={
            "multi_sleeve_portfolio": {
                **(_v4_bundle().multi_sleeve_portfolio or {}),
                "execution_economics": {
                    "REGULAR_SLEEVE": {"estimated_round_trip_cost_usd": "2"},
                    "CONTINUOUS_SLEEVE": {"estimated_round_trip_cost_usd": "2"},
                },
            }
        }
    )

    assert validate_economic_feedback_turn(
        _no_trade(accountability),
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        bundle=bundle,
    ) == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "bundle:multi_sleeve_portfolio.execution_economics"
    )


def test_duplicate_research_result_ids_are_rejected_as_ambiguous():
    turn = _no_trade(_quality_accountability(evidence_refs=("duplicate",)))
    history = [
        _research_result("duplicate", symbols=["SPY"]),
        _research_result("duplicate", symbols=["QQQ"]),
    ]

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=history,
        bundle=_bundle(),
    ) == "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:duplicate"


def test_failed_attempt_codes_must_match_exactly_without_model_extras():
    gap = _gap("OBTAINABLE_NOW").model_copy(
        update={
            "acquisition_attempt_refs": ["failed-chain"],
            "observed_failure_codes": ["CHAIN_TIMEOUT", "FABRICATED_EXTRA"],
        }
    )
    turn = _no_trade(
        _quality_accountability(
            gap=gap, evidence_refs=("bundle:market_data_snapshot",)
        )
    )

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[
            _research_result(
                "failed-chain", success=False, error="CHAIN_TIMEOUT"
            )
        ],
        bundle=_bundle(),
    ) == "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:failed-chain"


def test_bundle_gate_refs_support_information_gap_failure_codes():
    gap = _gap("TEMPORARILY_UNAVAILABLE").model_copy(
        update={
            "acquisition_attempt_refs": [
                "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE",
                "bundle:market_data_snapshot",
            ],
            "observed_failure_codes": [
                "FAMILY_SESSION_CLOSED",
                "RUNTIME_MARKET_DATA_EVALUATION_FAILED",
            ],
        }
    )
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot",)
    )
    regular = accountability.sleeves[0].model_copy(
        update={
            "availability": "CLOSED",
            "decision_scope": "SESSION_UNAVAILABLE",
            "quality_verdict": "INSUFFICIENT",
            "information_gaps": [gap],
        }
    )
    turn = _no_trade(
        accountability.model_copy(
            update={"sleeves": [regular, accountability.sleeves[1]]}
        )
    )
    bundle = _v4_bundle(regular_status="BLOCK").model_copy(
        update={
            "market_data_snapshot": {
                "gate_status": "PASS",
                "regular_market_gate": {
                    "gate_status": "BLOCK",
                    "reason_codes": ["RUNTIME_MARKET_DATA_EVALUATION_FAILED"],
                },
                "sleeve_gate_status": {
                    "REGULAR_SLEEVE": {
                        "status": "BLOCK",
                        "reason_codes": ["FAMILY_SESSION_CLOSED"],
                    }
                },
            }
        }
    )

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        bundle=bundle,
    ) is None


def test_owner_or_provider_required_needs_authoritative_failed_attempt():
    gap = _gap("OWNER_OR_PROVIDER_REQUIRED")
    turn = _no_trade(
        _quality_accountability(
            gap=gap, evidence_refs=("bundle:market_data_snapshot",)
        )
    )

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        bundle=_bundle(),
    ) == "INFORMATION_GAP_ACQUISITION_REQUIRED:REGULAR_SLEEVE:fresh-option-chain"


def test_model_cannot_call_open_host_sleeve_closed():
    accountability = _quality_accountability(
        gap=_gap("TEMPORARILY_UNAVAILABLE"),
        evidence_refs=("bundle:market_data_snapshot",),
    )
    regular = accountability.sleeves[0].model_copy(
        update={
            "availability": "CLOSED",
            "decision_scope": "SESSION_UNAVAILABLE",
            "quality_verdict": "INSUFFICIENT",
        }
    )
    turn = _no_trade(
        accountability.model_copy(
            update={"sleeves": [regular, accountability.sleeves[1]]}
        )
    )

    assert validate_economic_feedback_turn(
        turn,
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        bundle=_v4_bundle(),
    ) == "INFORMATION_SLEEVE_AVAILABILITY_UNSUPPORTED:REGULAR_SLEEVE"


def test_prior_gap_cannot_disappear_without_explicit_resolution():
    policy = build_economic_feedback_policy(
        _projection(), _process_observation_with_prior_gap()
    )
    turn = _no_trade(
        _quality_accountability(
            evidence_refs=("bundle:market_data_snapshot",),
            method_names=("MEAN_REVERSION",),
        )
    )

    assert validate_economic_feedback_turn(
        turn, policy, bundle=_bundle()
    ) == "INFORMATION_GAP_FOLLOWUP_REQUIRED:REGULAR_SLEEVE:fresh-chain"


@pytest.mark.parametrize(
    ("recorded_classification", "gap_id", "expected"),
    [
        ("TEMPORARILY_UNAVAILABLE", "fresh-chain", None),
        (
            "OBTAINABLE_NOW", "fresh-chain",
            "INFORMATION_GAP_DEFERRAL_UNSUPPORTED:REGULAR_SLEEVE:fresh-chain",
        ),
        (
            "TEMPORARILY_UNAVAILABLE", "different-gap",
            "INFORMATION_GAP_DEFERRAL_UNSUPPORTED:REGULAR_SLEEVE:different-gap",
        ),
    ],
)
def test_prior_unavailable_gap_can_be_explicitly_deferred_without_evidence(
    recorded_classification, gap_id, expected
):
    observation = _process_observation_with_prior_gap()
    observation["information_quality_obligations"]["sleeves"]["REGULAR_SLEEVE"][
        "unresolved_gaps"
    ][0]["classification"] = recorded_classification
    policy = build_economic_feedback_policy(_projection(), observation)
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot",),
        method_names=("MEAN_REVERSION",),
    ).model_dump(mode="python")
    accountability["sleeves"][0]["deferred_information_gaps"] = [
        {
            "gap_id": gap_id,
            "reason": "The recorded retry trigger has not occurred and the current method does not use this evidence.",
        }
    ]
    turn = _no_trade(EconomicDecisionAccountability.model_validate(accountability))

    assert validate_economic_feedback_turn(turn, policy, bundle=_bundle()) == expected


def test_prior_gap_accepts_explicit_evidence_backed_resolution():
    policy = build_economic_feedback_policy(
        _projection(), _process_observation_with_prior_gap()
    )
    accountability = _quality_accountability(
        evidence_refs=("bundle:market_data_snapshot",),
        method_names=("BREAKOUT",),
    )
    regular = accountability.sleeves[0].model_copy(
        update={
            "resolved_information_gaps": [
                InformationGapResolution(
                    gap_id="fresh-chain",
                    resolution_summary="Fresh chain was acquired and evaluated.",
                    resolution_evidence_refs=["chain-ok"],
                )
            ]
        }
    )
    turn = _no_trade(
        accountability.model_copy(
            update={"sleeves": [regular, accountability.sleeves[1]]}
        )
    )

    assert validate_economic_feedback_turn(
        turn,
        policy,
        history=[_research_result("chain-ok", symbols=["SPY"], tool="OPTION_CHAIN")],
        bundle=_bundle(),
    ) is None


def test_reliability_alias_losses_are_aggregated_before_quarantine():
    policy = build_economic_feedback_policy(
        _projection(*[
            {"capital_sleeve": "REGULAR_SLEEVE", "method_family": name,
             "closed_trade_count": 3, "net_pnl_usd": "-6", "expectancy_usd": "-2"}
            for name in ("TREND_V1", "TREND_V2")
        ]), _process_observation(0),
    )
    assert len(policy["quarantined_method_families"]) == 1
    item = policy["quarantined_method_families"][0]
    assert item["method_identity"] == "TREND"
    assert item["closed_trade_count"] == 6
    assert float(item["expectancy_usd"]) == -2


def test_reliability_alias_expectancy_is_weighted_and_sleeves_are_independent():
    policy = build_economic_feedback_policy(
        _projection(
            {"capital_sleeve": "REGULAR_SLEEVE", "method_family": "TREND_V1",
             "closed_trade_count": 5, "net_pnl_usd": "-5", "expectancy_usd": "-1"},
            {"capital_sleeve": "REGULAR_SLEEVE", "method_family": "TREND_V2",
             "closed_trade_count": 1, "net_pnl_usd": "6", "expectancy_usd": "6"},
            {"capital_sleeve": "CONTINUOUS_SLEEVE", "method_family": "TREND",
             "closed_trade_count": 4, "net_pnl_usd": "-8", "expectancy_usd": "-2"},
        ), _process_observation(0),
    )
    assert policy["quarantined_method_families"] == []


def test_reliability_stagnation_is_scoped_to_the_sleeve():
    observation = _process_observation(0)
    observation["consecutive_cycles_with_no_candidates_by_sleeve"] = {
        "REGULAR_SLEEVE": 6, "CONTINUOUS_SLEEVE": 0,
    }
    policy = build_economic_feedback_policy(_projection(), observation)
    assert policy["adaptation_required"] is True
    assert policy["adaptation_required_sleeves"] == ["REGULAR_SLEEVE"]


def test_reliability_owner_requirement_needs_a_failed_relevant_acquisition():
    gap = _gap("OWNER_OR_PROVIDER_REQUIRED").model_copy(update={
        "acquisition_attempt_refs": ["chain-ok"],
    })
    result = _research_result("chain-ok", tool="OPTION_CHAIN")
    turn = _no_trade(_quality_accountability(
        gap=gap, evidence_refs=("bundle:market_data_snapshot",),
    ))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[result], bundle=_v4_bundle(),
    ) == "INFORMATION_GAP_OWNER_FAILURE_REQUIRED:REGULAR_SLEEVE:fresh-option-chain"


def test_reliability_unrelated_snapshot_cannot_resolve_option_chain_gap():
    policy = build_economic_feedback_policy(_projection(), _process_observation_with_prior_gap())
    accountability = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    regular = accountability.sleeves[0].model_copy(update={
        "resolved_information_gaps": [InformationGapResolution(
            gap_id="fresh-chain", resolution_summary="Chain acquired.",
            resolution_evidence_refs=["bundle:positions_snapshot"],
        )],
    })
    turn = _no_trade(accountability.model_copy(update={
        "sleeves": [regular, accountability.sleeves[1]],
    }))
    assert validate_economic_feedback_turn(turn, policy, bundle=_v4_bundle()) == (
        "INFORMATION_GAP_RESOLUTION_UNSUPPORTED:REGULAR_SLEEVE:fresh-chain"
    )


@pytest.mark.parametrize("quote_update", [
    {"bid": None}, {"bid": "NaN"}, {"bid": "Infinity"}, {"bid": "101", "ask": "100"},
    {"market_data_type": 3}, {"price_time_evidence": []},
    {"price_time_evidence": [{"price_source": "bid_ask", "source": "BROKER_PRICE_EVENT", "source_time_utc": "2026-11-27T19:55:00Z", "bid": "100", "ask": "101"}]},
    {"contract": {"symbol": "QQQ", "secType": "STK", "conId": 2, "exchange": "SMART"}},
])
def test_reliability_executable_quote_needs_matching_live_prices(quote_update):
    result = _research_result("quote", tool="QUOTE")
    result["payload"]["data"] = {
        "contract": {"symbol": "SPY", "secType": "STK", "conId": 1, "exchange": "SMART"},
        "bid": "100", "ask": "101", "market_data_type": 1,
        "captured_at_utc": "2026-11-27T20:00:00Z",
        "price_time_evidence": [{"price_source": "bid_ask", "source": "BROKER_PRICE_EVENT", "source_time_utc": "2026-11-27T19:59:59Z", "bid": "100", "ask": "101"}], **quote_update,
    }
    turn = _no_trade(_quality_accountability(
        evidence_refs=("quote",), method_after_cost_evidence="EXECUTABLE",
    ))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[result], bundle=_v4_bundle(),
    ) == "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:quote"


def test_reliability_valid_live_quote_supports_executable_evidence():
    result = _research_result("quote", tool="QUOTE")
    result["payload"]["data"] = {
        "contract": {"symbol": "SPY", "secType": "STK", "conId": 1, "exchange": "SMART"},
        "bid": "100", "ask": "101", "market_data_type": 1,
        "captured_at_utc": "2026-11-27T20:00:00Z",
        "price_time_evidence": [{"price_source": "bid_ask", "source": "BROKER_PRICE_EVENT", "source_time_utc": "2026-11-27T19:59:59Z", "bid": "100", "ask": "101"}],
    }
    accountability = _quality_accountability(
        evidence_refs=("quote",), method_after_cost_evidence="EXECUTABLE",
    )
    continuous = accountability.sleeves[1].model_copy(update={"method_family_assessments": [
        method.model_copy(update={"after_cost_evidence": "NONE", "evidence_refs": ["bundle:market_data_snapshot"]})
        for method in accountability.sleeves[1].method_family_assessments
    ]})
    turn = _no_trade(accountability.model_copy(update={"sleeves": [accountability.sleeves[0], continuous]}))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[result], bundle=_v4_bundle(),
    ) is None


def _adaptation_revision(*, sleeve="REGULAR_SLEEVE", changed=True):
    from test_learning_contracts import definition, artifact_history
    from ibkr_paper_30d.canonical import sha256_json
    from ibkr_paper_30d.learning_contracts import MethodologyRevision
    parent = definition(capital_sleeve=sleeve)
    parent_hash = sha256_json(parent)
    child = definition(capital_sleeve=sleeve, version=2, parent_version_sha256=parent_hash,
                       entry_rule="Price breaks high and volume exceeds twice its median." if changed else parent["entry_rule"])
    artifact_path = f"experiments/learning/{sleeve.lower()}.json"
    history, artifact_hash = artifact_history(child, path=artifact_path, rid=f"write-{sleeve}")
    revision = MethodologyRevision(
        method_id="breakout", version=2, definition_sha256=sha256_json(child),
        parent_version_sha256=parent_hash, artifact_path=artifact_path,
        artifact_sha256=artifact_hash, change_summary="Add volume confirmation.",
        validation_plan="Prospective comparison after costs.",
    )
    return revision, history, {parent_hash: parent}


@pytest.mark.parametrize("revision_kind,expected_error", [
    ("missing", "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED"),
    ("unchanged", "ECONOMIC_FEEDBACK_ADAPTATION_DEFINITION_UNCHANGED"),
    ("other-sleeve", "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_SCOPE_MISMATCH"),
    ("changed", None),
])
def test_reliability_adapt_requires_a_verified_changed_definition_for_this_sleeve(revision_kind, expected_error):
    revision, history, definitions = _adaptation_revision(
        sleeve="CONTINUOUS_SLEEVE" if revision_kind == "other-sleeve" else "REGULAR_SLEEVE",
        changed=revision_kind != "unchanged",
    )
    observation = _process_observation(0)
    observation["consecutive_cycles_with_no_candidates_by_sleeve"] = {"REGULAR_SLEEVE": 6, "CONTINUOUS_SLEEVE": 0}
    policy = build_economic_feedback_policy(_projection(), observation)
    policy["method_definitions"] = definitions
    accountability = _accountability(regular_assessment="ADAPT")
    regular = accountability.sleeves[0].model_copy(update={
        "methodology_revision": None if revision_kind == "missing" else revision,
    })
    turn = _no_trade(accountability.model_copy(update={"sleeves": [regular, accountability.sleeves[1]]}))
    assert validate_economic_feedback_turn(turn, policy, history=history, bundle=_v4_bundle()) == expected_error


@pytest.mark.parametrize("family,registered,expected_error", [
    ("BREAKOUT", False, "ECONOMIC_FEEDBACK_METHOD_VERSION_UNVERIFIED"),
    ("OTHER_METHOD", True, "ECONOMIC_FEEDBACK_METHOD_VERSION_SCOPE_MISMATCH"),
    ("BREAKOUT_V2", True, None),
])
def test_reliability_proposal_version_requires_registered_matching_definition(family, registered, expected_error):
    from test_learning_contracts import definition
    from ibkr_paper_30d.canonical import sha256_json
    document = definition()
    version = sha256_json(document)
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    policy["method_definitions"] = {version: document} if registered else {}
    turn = _trade_turn(family, CapitalSleeve.REGULAR_SLEEVE)
    turn = turn.model_copy(update={"proposal": turn.proposal.model_copy(update={"method_version_sha256": version})})
    assert validate_economic_feedback_turn(turn, policy, bundle=_v4_bundle()) == expected_error


def test_reliability_unavailable_pnl_does_not_erase_durable_information_obligation():
    policy = build_economic_feedback_policy(None, _process_observation_with_prior_gap())
    turn = _no_trade(_quality_accountability(evidence_refs=("bundle:market_data_snapshot",)))
    assert validate_economic_feedback_turn(turn, policy, bundle=_v4_bundle()) == (
        "INFORMATION_GAP_FOLLOWUP_REQUIRED:REGULAR_SLEEVE:fresh-chain"
    )


@pytest.mark.parametrize("tool,symbol", [("POSITIONS", "SPY"), ("OPTION_CHAIN", "QQQ")])
def test_reliability_owner_failure_must_match_need_and_instrument(tool, symbol):
    gap = _gap("OWNER_OR_PROVIDER_REQUIRED").model_copy(update={
        "acquisition_attempt_refs": ["failed"], "observed_failure_codes": ["PROVIDER_AUTH_REQUIRED"],
    })
    turn = _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",)))
    result = _research_result("failed", tool=tool, symbols=[symbol], success=False, error="PROVIDER_AUTH_REQUIRED")
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[result], bundle=_v4_bundle(),
    ) == "INFORMATION_GAP_EVIDENCE_UNRELATED:REGULAR_SLEEVE:failed"


def test_reliability_empty_failed_result_can_use_host_recorded_request_scope():
    gap = _gap("OWNER_OR_PROVIDER_REQUIRED").model_copy(update={
        "acquisition_attempt_refs": ["failed"], "observed_failure_codes": ["PROVIDER_AUTH_REQUIRED"],
    })
    result = _research_result("failed", tool="OPTION_CHAIN", success=False, error="PROVIDER_AUTH_REQUIRED")
    result["payload"]["data"] = {}
    provenance = {"type": "source_provenance", "payload": {
        "request_id": "failed", "tool": "OPTION_CHAIN", "query": {"symbol": "SPY"},
        "received_at_utc": "2026-11-27T20:00:00Z",
    }}
    turn = _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",)))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[result, provenance], bundle=_v4_bundle(),
    ) is None


@pytest.mark.parametrize("data_update", [
    {"underlying": {"conId": 2, "symbol": "QQQ", "secType": "STK"}},
    {"chains": []}, {"captured_at_utc": "2026-11-27T19:00:00Z"},
])
def test_reliability_gap_resolution_requires_scope_freshness_and_content(data_update):
    observation = _process_observation_with_prior_gap()
    observation["information_quality_obligations"]["sleeves"]["REGULAR_SLEEVE"]["unresolved_gaps"][0].update({
        "instrument_scope": "SPY listed options", "freshness_requirement": "No older than 30 seconds",
    })
    policy = build_economic_feedback_policy(_projection(), observation)
    accountability = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    regular = accountability.sleeves[0].model_copy(update={"resolved_information_gaps": [InformationGapResolution(
        gap_id="fresh-chain", resolution_summary="Chain acquired.", resolution_evidence_refs=["chain"],
    )]})
    turn = _no_trade(accountability.model_copy(update={"sleeves": [regular, accountability.sleeves[1]]}))
    result = _research_result("chain", tool="OPTION_CHAIN")
    result["payload"]["data"].update(data_update)
    assert validate_economic_feedback_turn(turn, policy, history=[result], bundle=_v4_bundle()) == (
        "INFORMATION_GAP_RESOLUTION_UNSUPPORTED:REGULAR_SLEEVE:fresh-chain"
    )


def test_reliability_gap_id_cannot_be_reused_to_replace_the_recorded_need():
    observation = _process_observation_with_prior_gap()
    gap = _gap("OBTAINABLE_NOW", gap_id="fresh-chain").model_copy(update={
        "required_information": "Current positions", "acquisition_attempt_refs": ["positions"],
        "history_depth": "Current positions only", "resolution": "Per position",
    })
    turn = _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",)))
    result = _research_result("positions", tool="POSITIONS")
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), observation),
        history=[result], bundle=_v4_bundle(),
    ) == "INFORMATION_GAP_DEFINITION_CHANGED:REGULAR_SLEEVE:fresh-chain"


@pytest.mark.parametrize("required_information,instrument_scope,history_depth", [
    ("Current option chain", "SPY and QQQ listed options", "Current chain"),
    ("Current historical bars", "SPY", "60 trading days"),
])
def test_reliability_resolution_covers_explicit_scope_and_history_depth(required_information, instrument_scope, history_depth):
    observation = _process_observation_with_prior_gap()
    observation["information_quality_obligations"]["sleeves"]["REGULAR_SLEEVE"]["unresolved_gaps"][0].update({
        "required_information": required_information, "instrument_scope": instrument_scope,
        "history_depth": history_depth, "freshness_requirement": "Current session",
    })
    accountability = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    regular = accountability.sleeves[0].model_copy(update={"resolved_information_gaps": [InformationGapResolution(
        gap_id="fresh-chain", resolution_summary="Data acquired.", resolution_evidence_refs=["data"],
    )]})
    result = _research_result("data", tool="OPTION_CHAIN" if "chain" in required_information else "HISTORICAL_BARS")
    if result["payload"]["tool"] == "HISTORICAL_BARS":
        result["payload"]["data"].update({"captured_at_utc": "2026-11-27T20:00:00Z", "bars": [{"date": "2026-11-27", "close": 100}]})
    turn = _no_trade(accountability.model_copy(update={"sleeves": [regular, accountability.sleeves[1]]}))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), observation), history=[result], bundle=_v4_bundle(),
    ) == "INFORMATION_GAP_RESOLUTION_UNSUPPORTED:REGULAR_SLEEVE:fresh-chain"


@pytest.mark.parametrize(("case", "scope", "supports_modeled"), [
    ("current", "RESOLVED", True),
    ("wrong_symbol_in_stdout", "RESOLVED", False),
    ("missing", "UNKNOWN", False),
    ("failed", "UNKNOWN", False),
    ("duplicate_result", "UNKNOWN", False),
    ("unscoped", "UNKNOWN", False),
    ("mixed_sleeves", "UNKNOWN", False),
    ("mixed_symbols", "UNKNOWN", False),
    ("previous_cycle", "UNKNOWN", False),
    ("stdout_only", "UNKNOWN", False),
    ("no_data", "RESOLVED", False),
])
def test_script_modeled_scope_from_current_inputs(tmp_path, case, scope, supports_modeled):
    bundle = _v4_bundle()
    spy = {"conId": 1, "symbol": "SPY", "secType": "STK", "exchange": "SMART"}
    qqq = {**spy, "conId": 2, "symbol": "QQQ"}
    btc = {"conId": 3, "symbol": "BTC", "secType": "CRYPTO", "exchange": "PAXOS"}

    def bars(request_id, contract, source_bundle):
        request = ResearchRequest(request_id=request_id, tool=ResearchTool.HISTORICAL_BARS,
                                  purpose="Get daily bars", arguments={"contract": contract})
        result = ResearchResult(request_id=request_id, tool=request.tool, success=case != "failed",
                                data={"contract": contract, "bars": [{"date": "20261127", "close": 100}]})
        attached = attach_research_sleeve_context(request, result, source_bundle)
        return {"type": "research_result", "payload": attached.model_dump(mode="json")}

    source_bundle = bundle.model_copy(update={"decision_cycle_id": "prior"}) if case == "previous_cycle" else bundle
    history = [bars("bars", qqq if case == "wrong_symbol_in_stdout" else spy, source_bundle)]
    input_ids = ["bars"]
    if case == "missing":
        input_ids.append("missing")
    elif case == "stdout_only":
        input_ids = []
    elif case == "unscoped":
        del history[0]["payload"]["data"]["host_sleeve_context"]
    elif case == "duplicate_result":
        history.append(bars("bars", spy, bundle))
    elif case in {"mixed_sleeves", "mixed_symbols"}:
        input_ids.append("other")
        history.append(bars("other", btc if case == "mixed_sleeves" else qqq, bundle))

    class Sandbox:
        def run(self, **kwargs):
            return {"status": "COMPLETED", "returncode": 0, "stderr": "", "generated_artifacts": [],
                    "stdout": json.dumps({"status": "NO_DATA" if case == "no_data" else "OK",
                                          "contract": spy, "symbols": ["SPY"], "net_expected_value": 5,
                                          "capital_sleeve": "REGULAR_SLEEVE", "input_request_ids": ["bars"]})}

    workspace = AutonomyWorkspace(tmp_path / "workspace", sandbox=Sandbox())
    workspace.write_artifact("tools/model.py", "# tested with an offline sandbox receipt")
    request = ResearchRequest(request_id="model", tool=ResearchTool.RUN_RESEARCH_SCRIPT,
                              purpose="Calculate expected value", arguments={"path": "tools/model.py",
                              "arguments": ["SPY"], "input_request_ids": input_ids})
    toolbox = AutonomyToolbox(object(), workspace)
    run = attach_research_sleeve_context(request, toolbox.execute_with_history(request, bundle, history), bundle)
    history.append({"type": "research_result", "payload": run.model_dump(mode="json")})
    assert run.data["host_sleeve_context"]["status"] == scope
    if scope == "RESOLVED":
        assert run.data["input_request_ids"] == ["bars"]
        assert run.data["host_sleeve_context"]["decision_cycle_id"] == bundle.decision_cycle_id
        assert run.data["host_sleeve_context"]["capital_sleeve"] == "REGULAR_SLEEVE"
    regular = _quality_accountability(evidence_refs=("model",), method_after_cost_evidence="MODELED").sleeves[0]
    base = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    turn = _no_trade(base.model_copy(update={"sleeves": [regular, base.sleeves[1]]}))
    error = validate_economic_feedback_turn(turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
                                            history=history, bundle=bundle)
    assert error == (None if supports_modeled else "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:model")
    if run.success:
        normalized = downgrade_unsupported_no_trade_after_cost_claims(turn, history=history, bundle=bundle)
        assert normalized.economic_accountability.sleeves[0].after_cost_evidence == ("MODELED" if supports_modeled else "NONE")


@pytest.mark.parametrize(("symbol", "accepted"), [("NVDA", True), ("MU", False)])
def test_failed_nested_option_chain_matches_only_its_requested_underlying(symbol, accepted):
    ref = "failed-chain"
    result = _research_result(ref, tool="OPTION_CHAIN", success=False, error="LookupError:tool_failed")
    result["payload"]["data"] = {}
    history = [result, {"type": "source_provenance", "payload": {
        "request_id": ref, "tool": "OPTION_CHAIN", "query": {"underlying": {"symbol": symbol}},
    }}]
    gap = _gap("TEMPORARILY_UNAVAILABLE").model_copy(update={
        "required_information": "Current option chain", "instrument_scope": "NVDA",
        "history_depth": "Current session", "resolution": "Option chain",
        "acquisition_attempt_refs": [ref], "observed_failure_codes": ["LookupError:tool_failed"],
    })
    turn = _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",)))
    outcome = validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=history, bundle=_bundle(),
    )
    assert outcome == (None if accepted else "INFORMATION_GAP_EVIDENCE_UNRELATED:REGULAR_SLEEVE:failed-chain")


@pytest.mark.parametrize("case", ["workspace_list", "other_sleeve", "passing_gate", "script_timeout"])
def test_market_acquisition_requires_a_relevant_attempt(case):
    bundle = _v4_bundle(continuous_status="BLOCK")
    ref, history, failure_codes = "attempt", [], []
    if case == "workspace_list":
        item = _research_result(ref, tool="WORKSPACE")
        item["payload"]["data"] = {"artifacts": [], "summary": {"artifact_count": 0}}
        history = [item, {"type": "source_provenance", "payload": {
            "request_id": ref, "tool": "WORKSPACE", "query": {"operation": "list", "path": "research"},
        }}]
    elif case == "other_sleeve":
        ref = "bundle:multi_sleeve_portfolio.entry_eligibility.CONTINUOUS_SLEEVE"
        failure_codes = ["FAMILY_SESSION_CLOSED"]
    elif case == "passing_gate":
        ref = "bundle:market_data_snapshot"
    else:
        history = [_research_result(ref, tool="RUN_RESEARCH_SCRIPT", success=False, error="SANDBOX_TIMEOUT")]
        failure_codes = ["SANDBOX_TIMEOUT"]
    gap = _gap("OWNER_OR_PROVIDER_REQUIRED" if failure_codes else "OBTAINABLE_NOW").model_copy(update={
        "acquisition_attempt_refs": [ref], "observed_failure_codes": failure_codes,
    })
    base = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    regular = base.sleeves[0].model_copy(update={"information_gaps": [gap]})
    turn = _no_trade(base.model_copy(update={"sleeves": [regular, base.sleeves[1]]}))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)), history=history, bundle=bundle,
    ) == f"INFORMATION_GAP_EVIDENCE_UNRELATED:REGULAR_SLEEVE:{ref}"

@pytest.mark.parametrize(("path", "matches"), [
    ("datasets/SPY.csv", True),
    ("datasets/QQQ.csv", False),
])
@pytest.mark.parametrize("source", ["Workspace dataset", "Workspace dataset datasets/SPY.csv"])
def test_workspace_dataset_attempt_matches_requested_artifact(tmp_path, path, matches, source):
    workspace = AutonomyWorkspace(tmp_path / "workspace")
    workspace.write_artifact(path, "date,close")
    toolbox = AutonomyToolbox(object(), workspace)
    request = ResearchRequest(request_id="read", tool=ResearchTool.WORKSPACE,
                              purpose="Retrieve saved dataset", arguments={"operation": "read", "path": path})
    bundle = _v4_bundle()
    result = toolbox.execute(request, bundle)
    gap = _gap("OBTAINABLE_NOW").model_copy(update={
        "required_information": "Retrieve the registered historical dataset.",
        "expected_source": source, "acquisition_attempt_refs": ["read"],
    })
    turn = _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",)))
    error = validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[{"type": "research_result", "payload": result.model_dump(mode="json")}], bundle=bundle,
    )
    assert error == (None if matches else "INFORMATION_GAP_EVIDENCE_UNRELATED:REGULAR_SLEEVE:read")


@pytest.mark.parametrize("gate", ["entry", "snapshot"])
def test_passing_gate_reason_is_not_an_observed_market_acquisition_failure(gate):
    bundle = _v4_bundle()
    if gate == "entry":
        ref = "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE"
        bundle.multi_sleeve_portfolio["entry_eligibility"]["REGULAR_SLEEVE"]["reason_codes"] = ["VERIFIED"]
    else:
        ref = "bundle:market_data_snapshot"
        bundle.market_data_snapshot["reason_codes"] = ["VERIFIED"]
    gap = _gap("OWNER_OR_PROVIDER_REQUIRED").model_copy(update={
        "acquisition_attempt_refs": [ref], "observed_failure_codes": ["VERIFIED"],
    })
    base = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    regular = base.sleeves[0].model_copy(update={"information_gaps": [gap]})
    turn = _no_trade(base.model_copy(update={"sleeves": [regular, base.sleeves[1]]}))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)), bundle=bundle,
    ) == f"INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:{ref}"


@pytest.mark.parametrize(("first_output", "artifact", "first_supports", "second_supports"), [
    ('{"status":"NO_DATA"}', False, False, False),
    ('{"status":"INCONCLUSIVE"}', False, False, False),
    ("", False, False, False),
    ("", True, True, True),
    ('{"net_expected_value":5}', False, True, True),
])
def test_script_chain_needs_computed_output(tmp_path, first_output, artifact, first_supports, second_supports):
    class Sandbox:
        def run(self, *, workspace_root, script_relative, **kwargs):
            first = script_relative == "tools/first.py"
            changes = []
            if first and artifact:
                path = "research/value.json"
                content = b'{"net_expected_value":5}'
                (workspace_root / path).write_bytes(content)
                changes.append({"path": path, "kind": "file", "operation": "CREATED",
                                "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)})
            return {"status": "COMPLETED", "returncode": 0, "generated_artifacts": changes,
                    "stdout": first_output if first else '{"net_expected_value":5}', "stderr": ""}

    workspace = AutonomyWorkspace(tmp_path / "workspace", sandbox=Sandbox())
    toolbox = AutonomyToolbox(object(), workspace)
    bundle = _v4_bundle()
    contract = {"conId": 1, "symbol": "SPY", "secType": "STK", "exchange": "SMART"}
    request = ResearchRequest(request_id="bars", tool=ResearchTool.HISTORICAL_BARS,
                              arguments={"contract": contract}, purpose="Acquire bars")
    bars = ResearchResult(request_id="bars", tool=request.tool, success=True,
                          data={"contract": contract, "bars": [{"date": "20261127", "close": 100}]})
    history = [{"type": "research_result", "payload": attach_research_sleeve_context(
        request, bars, bundle).model_dump(mode="json")}]
    observed_support = []
    for name, source in (("first", "bars"), ("second", "first")):
        path = f"tools/{name}.py"
        workspace.write_artifact(path, "# test simulation")
        request = ResearchRequest(request_id=name, tool=ResearchTool.RUN_RESEARCH_SCRIPT,
                                  arguments={"path": path, "input_request_ids": [source]}, purpose="Compute result")
        run = attach_research_sleeve_context(request, toolbox.execute_with_history(request, bundle, history), bundle)
        assert run.success, run.error
        history.append({"type": "research_result", "payload": run.model_dump(mode="json")})
        base = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
        regular = _quality_accountability(evidence_refs=(name,), method_after_cost_evidence="MODELED").sleeves[0]
        turn = _no_trade(base.model_copy(update={"sleeves": [regular, base.sleeves[1]]}))
        error = validate_economic_feedback_turn(turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
                                                history=history, bundle=bundle)
        observed_support.append(error is None)
    assert observed_support == [first_supports, second_supports]
    assert run.data["host_sleeve_context"]["status"] == ("RESOLVED" if second_supports else "UNKNOWN")


@pytest.mark.parametrize(("operation", "path", "matches"), [
    ("RUN", "tools/unrelated.py", False), ("RUN", "tools/model.py", True),
    ("read", "tools/model.py", True), ("read", "tools/unrelated.py", False),
    ("delete", "tools/model.py", False), ("read", ["tools/model.py"], False),
])
def test_failed_acquisition_matches_requested_workspace_script(tmp_path, operation, path, matches):
    class TimeoutSandbox:
        def run(self, **kwargs):
            return {"status": "TIMEOUT", "returncode": 124, "failure_reason": "SANDBOX_TIMEOUT"}

    workspace = AutonomyWorkspace(tmp_path / "workspace", sandbox=TimeoutSandbox())
    toolbox = AutonomyToolbox(object(), workspace)
    bundle = _v4_bundle()
    if operation == "RUN":
        workspace.write_artifact(path, "# test script")
        request = ResearchRequest(request_id="attempt", tool=ResearchTool.RUN_RESEARCH_SCRIPT,
                                  arguments={"path": path}, purpose="Estimate method")
        code = "SANDBOX_TIMEOUT"
    else:
        request = ResearchRequest(request_id="attempt", tool=ResearchTool.WORKSPACE,
                                  arguments={"path": path, "operation": operation}, purpose="Read method")
        code = "WorkspaceViolation"
    run = toolbox.execute(request, bundle)
    assert run.success is False
    provenance = research_source_provenance(request, run, requested_at_utc=bundle.utc_timestamp,
                                            received_at_utc=bundle.utc_timestamp)
    history = [{"type": "research_result", "payload": run.model_dump(mode="json")},
               {"type": "source_provenance", "payload": provenance}]
    gap = _workspace_script_gap("artifact-acquire", [code]).model_copy(update={"acquisition_attempt_refs": ["attempt"]})
    turn = _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",)))
    error = validate_economic_feedback_turn(turn, build_economic_feedback_policy(_projection(), _process_observation(0)),
                                            history=history, bundle=bundle)
    assert error == (None if matches else "INFORMATION_GAP_EVIDENCE_UNRELATED:REGULAR_SLEEVE:attempt")



@pytest.mark.parametrize("parent_available", [False, True])
def test_paper_catalog_exposes_only_verified_methodology_bindings(parent_available):
    from ibkr_paper_30d.economic_feedback import paper_evidence_catalog

    revision, history, definitions = _adaptation_revision()
    policy = {"method_definitions": definitions if parent_available else {}}
    rows = paper_evidence_catalog(history, _v4_bundle(), policy)["verified_methodology_revisions"]
    if not parent_available:
        assert rows == []
        return
    assert rows == [{
        "capital_sleeve": "REGULAR_SLEEVE",
        "binding": revision.model_dump(exclude={"change_summary", "validation_plan"}, mode="json"),
    }]


@pytest.mark.parametrize("name,symbol,sec_type,venue", [
    ("REGULAR_SLEEVE", "F", "STK", "SMART"),
    ("CONTINUOUS_SLEEVE", "BTC", "CRYPTO", "PAXOS"),
])
def test_canary_assessment_refs_distinguish_candidate_context_and_method_support(name, symbol, sec_type, venue):
    bundle = _v4_bundle()
    contract = {"symbol": symbol, "secType": sec_type, "exchange": venue, "conId": 91, "currency": "USD"}
    quote = _research_result("indicative", tool="QUOTE")
    quote["payload"]["data"] = {"contract": contract, "bid": 11.35, "ask": 11.36, "source_price_time_status": "UNKNOWN"}
    check = _research_result("exact", tool="BROKER_FEASIBILITY")
    check["payload"]["data"] = {"contract": contract, "whatIf": True, "minCommission": "1"}
    failed = _research_result("failed", tool="BROKER_FEASIBILITY", success=False, error="NO_PERMISSION")
    duplicate = _research_result("duplicate", tool="BROKER_FEASIBILITY")
    history = [quote, check, failed, duplicate, duplicate]
    catalog = economic_feedback.canary_assessment_contract(history, bundle)
    target = catalog["sleeves"][name]
    other = next(value for key, value in catalog["sleeves"].items() if key != name)
    assert target["method_refs"]["exact"]["after_cost_levels"] == ["NONE", "MODELED", "EXECUTABLE"]
    assert target["method_refs"]["exact"]["symbol_if_examined"] == symbol
    assert not {"exact", "indicative"}.intersection(other["method_refs"])
    assert not {"indicative", "failed", "duplicate"}.intersection(target["method_refs"])
    assert not {"duplicate", "failed"}.intersection(catalog["candidate_context_refs"])
    assert target["candidate_support_refs_by_symbol"][symbol] == ["exact", "indicative"]
    assert symbol not in other["candidate_support_refs_by_symbol"]
    assert "GLOBAL_OPPORTUNITY_SET" not in target["conditional_decision_scopes"]
    assert "SESSION_UNAVAILABLE" not in target["conditional_decision_scopes"]


@pytest.mark.parametrize("name,n", [("REGULAR_SLEEVE", 50), ("CONTINUOUS_SLEEVE", 2)])
def test_canary_global_scope_is_only_conditionally_possible_at_host_breadth_threshold(name, n):
    symbols = [f"S{i:02d}" for i in range(n)]
    bundle = _v4_bundle()
    sec_type, venue = ("STK", "SMART") if name == "REGULAR_SLEEVE" else ("CRYPTO", "PAXOS")
    def scanner(values):
        screen = _research_result("screen", symbols=values)
        for con_id, row in enumerate(screen["payload"]["data"]["results"], start=1):
            row["contract"].update(conId=con_id, secType=sec_type, exchange=venue, currency="USD")
        return screen

    def model(ref, symbol):
        return _host_scope_result(ref, symbol=symbol, sleeve=CapitalSleeve(name))

    def scopes(screen, rows):
        catalog = economic_feedback.canary_assessment_contract([screen, *rows], bundle)
        return catalog["sleeves"][name]["conditional_decision_scopes"]

    history = [model("model-one", "S00"), model("model-two", "S01")]
    repeated = [history[0], model("same-symbol", "S00")]
    assert "GLOBAL_OPPORTUNITY_SET" in scopes(scanner(symbols), history)
    assert "GLOBAL_OPPORTUNITY_SET" not in scopes(scanner(symbols), history[:1])
    assert "GLOBAL_OPPORTUNITY_SET" not in scopes(scanner(symbols), repeated)
    if n > 2:
        assert "GLOBAL_OPPORTUNITY_SET" not in scopes(scanner(symbols[:-1]), history)
        mixed = scanner(symbols)
        mixed["payload"]["data"]["results"][-1]["contract"].update(secType="CRYPTO", exchange="PAXOS")
        assert "GLOBAL_OPPORTUNITY_SET" not in scopes(mixed, history)


def test_canary_ford_two_scanners_plus_executable_quote_and_what_if_on_one_contract_are_bounded():
    bundle = _v4_bundle()
    history = []
    for scan in range(2):
        screen = _research_result(f"scan-{scan}", symbols=[f"S{scan}-{i}" for i in range(50)])
        for i, row in enumerate(screen["payload"]["data"]["results"]):
            row["contract"].update(conId=1000 + scan * 50 + i, exchange="SMART", currency="USD")
        history.append(screen)
    ford = {"symbol": "F", "conId": 9599491, "secType": "STK", "exchange": "SMART", "currency": "USD"}
    quote = _research_result("ford-quote", tool="QUOTE")
    quote["payload"]["data"] = {
        "contract": ford, "bid": 11.35, "ask": 11.36, "market_data_type": 1,
        "captured_at_utc": bundle.utc_timestamp, "price_time_evidence": [{
            "price_source": "bid_ask", "source": "BROKER_PRICE_EVENT", "bid": 11.35, "ask": 11.36,
            "source_time_utc": bundle.utc_timestamp,
        }],
    }
    probe = _research_result("ford-check", tool="BROKER_FEASIBILITY")
    probe["payload"]["data"] = {"contract": ford, "whatIf": True, "minCommission": "1"}
    catalog = economic_feedback.canary_assessment_contract([*history, quote, probe], bundle)
    regular = catalog["sleeves"]["REGULAR_SLEEVE"]
    assert len(regular["sleeve_symbols_examined"]) == 101
    assert regular["global_cost_support_refs"] == ["ford-check", "ford-quote"]
    assert all("GLOBAL_OPPORTUNITY_SET" not in sleeve["conditional_decision_scopes"]
               for sleeve in catalog["sleeves"].values())


def test_canary_gap_contract_separates_failed_attempts_from_resolution_and_other_tools():
    bundle = _v4_bundle()
    gap = _gap("OWNER_OR_PROVIDER_REQUIRED").model_dump(mode="json")
    policy = {"prior_information_obligations": {"sleeves": {"REGULAR_SLEEVE": {"unresolved_gaps": [gap]}}}}
    failed = _research_result("failed", tool="OPTION_CHAIN", success=False, error="NO_PERMISSION")
    history = [failed, _research_result("scanner"), _research_result("missing-code", tool="OPTION_CHAIN", success=False)]
    contract = economic_feedback.canary_assessment_contract(history, bundle, policy)
    gaps = contract["sleeves"]["REGULAR_SLEEVE"]["prior_gaps"]
    assert gaps[gap["gap_id"]]["acquisition_attempt_refs"] == ["failed"]
    assert gaps[gap["gap_id"]]["resolution_component_refs"] == []
    assert not gaps[gap["gap_id"]]["complete_resolution_possible"]
    assert contract["sleeves"]["REGULAR_SLEEVE"]["attempt_codes"]["failed"]["required"] == ["NO_PERMISSION"]
    assert not contract["sleeves"]["CONTINUOUS_SLEEVE"]["prior_gaps"]


@pytest.mark.parametrize("projection", [None, _projection()])
def test_canary_scope_requires_observed_sleeve_support_beyond_shared_cost_assumptions(projection):
    bundle = _v4_bundle()
    bundle.multi_sleeve_portfolio["execution_economics"] = {"estimated_cost_bps": 2}
    policy = build_economic_feedback_policy(projection, _process_observation(0))
    symbols = [f"S{i:02d}" for i in range(50)]
    history = [_research_result("first", symbols=symbols), _research_result("second", symbols=symbols)]
    cost = "bundle:multi_sleeve_portfolio.execution_economics"
    contract = economic_feedback.canary_assessment_contract(history, bundle, policy)
    for sleeve in contract["sleeves"].values():
        assert "GLOBAL_OPPORTUNITY_SET" not in sleeve["conditional_decision_scopes"]
        assert sleeve["method_refs"][cost]["after_cost_levels"] == ["NONE", "MODELED"]
    for second_ref, expected in (
        ("second", None),
        ("first", "INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:REGULAR_SLEEVE"),
        ("absent", "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:absent"),
    ):
        turn = _no_trade(_quality_accountability(
            decision_scope="GLOBAL_OPPORTUNITY_SET", symbols=symbols, method_count=2,
            method_evidence_refs=(("first", cost), (second_ref, cost)), method_after_cost_evidence="MODELED",
        ))
        assert validate_economic_feedback_turn(turn, policy, history=history, bundle=bundle) == expected


def _ford_regular_priority_gap():
    return {
        "gap_id": "regular-session-priority-and-executable-evidence",
        "classification": "TEMPORARILY_UNAVAILABLE",
        "required_information": "Current regular-session priority pass, candidate evidence, executable spreads, option-versus-direct economics, and broker feasibility.",
        "instrument_scope": "At least 50 high-cap/liquidity-proxy U.S. stocks and major liquid ETFs, then options/direct instruments for no more than three leaders.",
        "timeframe": "Current regular session",
        "history_depth": "Current priority composition plus candidate-appropriate chronological history.",
        "resolution": "Retry when authenticated STK/OPT/BAG entry eligibility reopens.",
        "freshness_requirement": "Current authenticated regular-session state and same-cycle executable market data.",
        "expected_source": "Authenticated IBKR regular-session entry eligibility followed by MARKET_SCANNER, OPTION_CHAIN, QUOTE, and BROKER_FEASIBILITY as warranted.",
        "retry_trigger": "REGULAR_SLEEVE changes to PASS or authoritative session or account state materially changes.",
        "impact": "REGULAR_SLEEVE remains uncommitted, and no global regular-market cash-dominance conclusion is supported.",
    }


def test_canary_ford_carries_exact_prior_gap_with_scoped_partial_acquisition():
    bundle = _v4_bundle()
    gap = _ford_regular_priority_gap()
    policy = {"prior_information_obligations": {"sleeves": {"REGULAR_SLEEVE": {"unresolved_gaps": [gap]}}}}
    history = []
    for ref, symbol, sec_type, venue, currency in (
        ("ford", "F", "STK", "SMART", "USD"), ("crypto", "BTC", "CRYPTO", "PAXOS", "USD"),
        ("foreign", "SHOP", "STK", "TSE", "CAD"),
    ):
        result = _research_result(ref, tool="BROKER_FEASIBILITY")
        result["payload"]["data"] = {"contract": {"symbol": symbol, "secType": sec_type, "exchange": venue,
                                                 "currency": currency, "conId": 91},
                                     "whatIf": True, "minCommission": "1"}
        history.append(result)
    details = economic_feedback.canary_assessment_contract(history, bundle, policy)["sleeves"]["REGULAR_SLEEVE"]
    entry = "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE"
    projected = details["prior_gaps"][gap["gap_id"]]
    assert projected["acquisition_attempt_refs"] == ["ford"]
    assert projected["resolution_component_refs"] == ["ford"]
    assert not projected["complete_resolution_possible"]
    assert projected["entry_evidence"] == {"ref": entry, "status": "PASS", "acquisition_attempt_eligible": False}
    assert projected["retry_trigger_fired"]
    assert not projected["deferral_eligible"]
    fields = projected["carry_forward_fields"]
    assert fields["expected_source"] == gap["expected_source"]
    assert fields["decision_impact"] == gap["impact"]
    assert fields["instrument_scope"] == gap["instrument_scope"]
    assert ["HISTORICAL_BARS"] in projected["required_tool_groups"]
    carry = InformationGapAcquisition(**fields, acquisition_attempt_refs=["ford"],
                                      unresolved_consequence="The comparison remains open.")
    base = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    def check(current):
        regular = base.sleeves[0].model_copy(update={"information_gaps": [current]})
        turn = _no_trade(base.model_copy(update={"sleeves": [regular, base.sleeves[1]]}))
        return validate_economic_feedback_turn(turn, policy, history=history, bundle=bundle)
    assert check(carry) is None
    assert check(carry.model_copy(update={"acquisition_attempt_refs": [entry]})) == (
        f"INFORMATION_GAP_EVIDENCE_UNRELATED:REGULAR_SLEEVE:{entry}"
    )
    assert check(carry.model_copy(update={"history_depth": "Training and validation."})).startswith(
        "INFORMATION_GAP_DEFINITION_CHANGED:"
    )


@pytest.mark.parametrize("scope,expected", [
    ("U.S. stocks, including BRK.B, F and SPY.", {"BRK.B", "F", "SPY"}),
    ("BTC, ETH, LTC, and BCH on PAXOS.", {"BTC", "ETH", "LTC", "BCH"}),
])
def test_canary_gap_scope_separates_geography_and_venue_from_tickers(scope, expected):
    assert economic_feedback._gap_scope_symbols({"instrument_scope": scope}) == expected


def test_canary_prior_gap_on_paxos_requires_the_named_symbol_and_venue():
    bundle = _v4_bundle()
    gap = _ford_regular_priority_gap() | {"instrument_scope": "BCH on PAXOS.",
                                         "expected_source": "Authenticated IBKR PAPER history.",
                                         "retry_trigger": "Materially independent observations."}
    policy = {"prior_information_obligations": {"sleeves": {"CONTINUOUS_SLEEVE": {"unresolved_gaps": [gap]}}}}
    history = []
    for ref, ticker, venue, sec_type in (
        ("matching", "BCH", "PAXOS", "CRYPTO"), ("venue", "BCH", "OTHER", "CRYPTO"),
        ("ticker", "BTC", "PAXOS", "CRYPTO"), ("family", "BCH", "PAXOS", "STK"),
    ):
        row = _research_result(ref, tool="HISTORICAL_BARS", symbols=[ticker])
        row["payload"]["data"]["contract"].update(secType=sec_type, conId=10, currency="USD", exchange=venue)
        history.append(row)
    c = economic_feedback.canary_assessment_contract(history, bundle, policy)
    projected = c["sleeves"]["CONTINUOUS_SLEEVE"]["prior_gaps"][gap["gap_id"]]
    assert projected["acquisition_attempt_refs"] == ["matching"]
    assert projected["entry_evidence"] is None
    assert not projected["retry_trigger_fired"]
    assert projected["deferral_eligible"]
