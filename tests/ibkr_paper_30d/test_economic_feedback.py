from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from ibkr_paper_30d.autonomous_research import (
    AutonomousPositionAction,
    AutonomousTradeProposal,
    AutonomousTurn,
    AutonomousTurnMode,
    EconomicDecisionAccountability,
    InformationGapAcquisition,
    InformationGapResolution,
    MethodFamilyResearchAssessment,
    SleeveEconomicAccountability,
)
from ibkr_paper_30d.economic_feedback import (
    build_economic_feedback_policy,
    downgrade_unsupported_no_trade_after_cost_claims,
    validate_economic_feedback_turn,
)
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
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
            [_research_result("chain-retry", symbols=["SPY"])],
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
            "chain-failed", success=False, error="BROKER_MARKET_DATA_NOT_SUBSCRIBED"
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


def test_failed_script_acquisition_uses_specific_host_failure_codes():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _gap("OBTAINABLE_NOW", gap_id="bounded-script-run").model_copy(
        update={
            "acquisition_attempt_refs": ["script-read", "script-run"],
            "observed_failure_codes": ["SANDBOX_TIMEOUT", "returncode:124"],
        }
    )
    script_read = _research_result("script-read", tool="WORKSPACE")
    script_run = _research_result(
        "script-run",
        tool="RUN_RESEARCH_SCRIPT",
        success=False,
        error="run_failed",
    )
    script_run["payload"]["data"] = {
        "schema": "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1",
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
    gap = _gap("OBTAINABLE_NOW", gap_id="bounded-script-run").model_copy(
        update={
            "acquisition_attempt_refs": ["script-read", "script-run"],
            "observed_failure_codes": ["SANDBOX_TIMEOUT"],
        }
    )
    script_read = _research_result("script-read", tool="WORKSPACE")
    script_run = _research_result(
        "script-run",
        tool="RUN_RESEARCH_SCRIPT",
        success=False,
        error="run_failed",
    )
    script_run["payload"]["data"] = {
        "schema": "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1",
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


def test_completed_script_no_data_is_a_host_observed_gap_outcome():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    gap = _gap("OBTAINABLE_NOW", gap_id="script-ingestion").model_copy(
        update={
            "acquisition_attempt_refs": ["script-read", "script-run"],
            "observed_failure_codes": ["RUN_RESEARCH_SCRIPT_STATUS_NO_DATA"],
        }
    )
    script_read = _research_result("script-read", tool="WORKSPACE")
    script_run = _research_result(
        "script-run", tool="RUN_RESEARCH_SCRIPT", success=True
    )
    script_run["payload"]["data"] = {
        "schema": "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1",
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
        _quality_accountability(
            decision_scope="GLOBAL_OPPORTUNITY_SET",
            cash_assessment="DOMINATES",
            method_count=2,
            symbols=symbols,
            method_evidence_refs=(("model-one",), ("model-two",)),
            method_after_cost_evidence="MODELED",
        )
    )

    assert validate_economic_feedback_turn(
        turn,
        policy,
        history=[
            _research_result("screen", symbols=symbols),
            _research_result("model-one", symbols=["SPY"], tool="HISTORICAL_BARS"),
            _research_result("model-two", symbols=["QQQ"], tool="HISTORICAL_BARS"),
        ],
        bundle=_bundle(),
    ) == "INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:REGULAR_SLEEVE"

    symbols.append("S49")
    complete = _no_trade(
        _quality_accountability(
            decision_scope="GLOBAL_OPPORTUNITY_SET",
            cash_assessment="DOMINATES",
            method_count=2,
            symbols=symbols,
            method_evidence_refs=(("model-one",), ("model-two",)),
            method_after_cost_evidence="MODELED",
        )
    )
    assert validate_economic_feedback_turn(
        complete,
        policy,
        history=[
            _research_result("screen", symbols=symbols),
            _research_result("model-one", symbols=["SPY"], tool="HISTORICAL_BARS"),
            _research_result("model-two", symbols=["QQQ"], tool="HISTORICAL_BARS"),
        ],
        bundle=_bundle(),
    ) is None


def test_continuous_global_scope_requires_two_cost_aware_method_families():
    policy = build_economic_feedback_policy(_projection(), _process_observation(0))
    accountability = _quality_accountability(
        decision_scope="GLOBAL_OPPORTUNITY_SET",
        method_count=2,
        symbols=[f"S{index:02d}" for index in range(50)],
        method_evidence_refs=(("model-one",), ("model-two",)),
        method_after_cost_evidence="MODELED",
    )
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
            _research_result("model-one", symbols=["SPY"], tool="HISTORICAL_BARS"),
            _research_result("model-two", symbols=["QQQ"], tool="HISTORICAL_BARS"),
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
    assert validate_economic_feedback_turn(adapted, policy) is None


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

    assert validate_economic_feedback_turn(turn, policy) is None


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
    return _bundle().model_copy(
        update={
            "multi_sleeve_portfolio": {
                "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
                "entry_eligibility": {
                    "REGULAR_SLEEVE": {
                        "status": regular_status,
                        "reason_codes": (
                            [] if regular_status == "PASS" else ["FAMILY_SESSION_CLOSED"]
                        ),
                    },
                    "CONTINUOUS_SLEEVE": {
                        "status": continuous_status,
                        "reason_codes": (
                            [] if continuous_status == "PASS" else ["FAMILY_SESSION_CLOSED"]
                        ),
                    },
                },
                "execution_economics": {},
            }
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

    assert validate_economic_feedback_turn(
        _no_trade(accountability),
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[_research_result("quote-ok", symbols=["SPY"], tool="QUOTE")],
        bundle=_bundle(),
    ) is None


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
        history=[_research_result("chain-ok", symbols=["SPY"])],
        bundle=_bundle(),
    ) is None
