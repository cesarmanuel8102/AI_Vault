from __future__ import annotations

import pytest

from ibkr_paper_30d.autonomous_research import (
    AutonomousResearchLoop,
    AutonomousTurn,
    AutonomousTurnMode,
    ResearchPhase,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
    decision_phase_from_history,
    reasoning_effort_for_phase,
)
from ibkr_paper_30d.trader_invocation import InvocationRequest, TraderInputBundle


def _bundle() -> TraderInputBundle:
    return TraderInputBundle(
        decision_cycle_id="cycle-fast-activation",
        utc_timestamp="2026-11-27T14:35:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": "10000.00"},
        broker_account_snapshot={"buying_power": "10000.00"},
        positions_snapshot=[],
        open_orders_snapshot=[],
        risk_snapshot={},
        kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"},
        candidate_screen_results=[],
        relevant_previous_immutable_decisions=[],
        process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1",
        benchmark_state={},
    )


def _request(bundle: TraderInputBundle) -> InvocationRequest:
    return InvocationRequest(
        decision_cycle_id=bundle.decision_cycle_id,
        invocation_id="inv-fast-activation",
        utc_timestamp="2026-11-27T14:35:01Z",
        requested_model="gpt-5.6-sol",
        actual_model="gpt-5.6-sol",
        model_configuration={"mode": "autonomous_research"},
        reasoning_effort="max",
        input_bundle_sha256=bundle.sha256,
        risk_policy_version="AGGRESSIVE_CAPITAL_BOUNDARY_V1",
        experiment_id="paper-successor",
        invocation_trigger="SCHEDULED_SCAN",
        timeout_seconds=600,
    )


def _feasibility_request() -> ResearchRequest:
    return ResearchRequest(
        request_id="activate-exact-aapl-option",
        tool=ResearchTool.BROKER_FEASIBILITY,
        phase=ResearchPhase.FAST_ACTIVATION,
        arguments={
            "proposal": {
                "symbol": "AAPL",
                "sec_type": "OPT",
                "legs": [],
            }
        },
        purpose="Validate the exact option candidate now.",
    )


def test_research_phase_defaults_to_discovery() -> None:
    request = ResearchRequest(
        request_id="scan",
        tool=ResearchTool.MARKET_SCANNER,
        arguments={"rows": 50},
        purpose="Build the priority universe.",
    )

    assert request.phase is ResearchPhase.DISCOVERY


def test_fast_activation_can_only_begin_with_exact_broker_feasibility() -> None:
    with pytest.raises(ValueError, match="FAST_ACTIVATION_REQUIRES_BROKER_FEASIBILITY"):
        ResearchRequest(
            request_id="bad-fast-scan",
            tool=ResearchTool.MARKET_SCANNER,
            phase=ResearchPhase.FAST_ACTIVATION,
            arguments={"rows": 50},
            purpose="Do more broad work.",
        )


def test_phase_and_latency_target_are_derived_from_exact_option_request() -> None:
    history = [
        {
            "round": 2,
            "type": "model_turn",
            "payload": {
                "mode": "RESEARCH",
                "research_requests": [_feasibility_request().model_dump(mode="json")],
            },
        }
    ]

    phase = decision_phase_from_history(history)
    assert phase.phase is ResearchPhase.FAST_ACTIVATION
    assert phase.latency_target_seconds == 45
    assert phase.trigger_request_id == "activate-exact-aapl-option"


def test_option_bag_gets_sixty_second_target_and_discovery_keeps_max_reasoning() -> None:
    request = _feasibility_request().model_copy(
        update={
            "arguments": {
                "proposal": {
                    "symbol": "SPY",
                    "sec_type": "BAG",
                    "legs": [{"sec_type": "OPT"}, {"sec_type": "OPT"}],
                }
            }
        }
    )
    history = [{"type": "model_turn", "payload": {"research_requests": [request.model_dump(mode="json")]}}]

    assert decision_phase_from_history(history).latency_target_seconds == 60
    assert reasoning_effort_for_phase(ResearchPhase.DISCOVERY, "max") == "max"
    assert reasoning_effort_for_phase(ResearchPhase.FAST_ACTIVATION, "max") == "medium"


class _Provider:
    def __init__(self) -> None:
        self.turns = [
            AutonomousTurn(
                mode=AutonomousTurnMode.RESEARCH,
                research_requests=[_feasibility_request()],
                confidence="0.7",
                reasoning_summary="Exact candidate ready for what-if.",
            ),
            AutonomousTurn(
                mode=AutonomousTurnMode.RESEARCH,
                research_requests=[
                    ResearchRequest(
                        request_id="broad-scan-after-activation",
                        tool=ResearchTool.MARKET_SCANNER,
                        arguments={"rows": 50},
                        purpose="Reopen discovery.",
                    )
                ],
                confidence="0.5",
                reasoning_summary="Trying to restart broad research.",
            ),
        ]

    def next_turn(self, request, bundle, history, toolbox_manifest):
        return self.turns.pop(0)


class _Toolbox:
    def manifest(self):
        return []

    def execute(self, request, bundle):
        return ResearchResult(
            request_id=request.request_id,
            tool=request.tool,
            success=True,
            data={"what_if": {"commission": "1.00"}},
        )


def test_loop_fails_closed_if_broad_research_resumes_after_activation() -> None:
    bundle = _bundle()
    outcome = AutonomousResearchLoop(_Provider(), _Toolbox()).run(
        _request(bundle), bundle
    )

    assert outcome.accepted is False
    assert outcome.validation == "BLOCK"
    assert outcome.reason_codes == ("FAST_ACTIVATION_RESEARCH_FORBIDDEN",)
    timing = [item for item in outcome.transcript if item["type"] == "fast_activation_timing"]
    assert timing
    assert timing[0]["payload"]["latency_target_seconds"] == 45

