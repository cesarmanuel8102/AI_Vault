from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import ibkr_paper_30d.autonomous_research as research
from ibkr_paper_30d.autonomous_research import (
    AutonomousResearchLoop,
    AutonomousTradeProposal,
    AutonomousTurn,
    AutonomousTurnMode,
    ResearchPhase,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
    ProposalValidation,
    decision_phase_from_history,
    native_search_enabled_for_phase,
    reasoning_effort_for_phase,
)
from ibkr_paper_30d.canonical import sha256_json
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


def _proposal(*, symbol: str = "AAPL", sec_type: str = "OPT") -> AutonomousTradeProposal:
    option = sec_type in {"OPT", "FOP"}
    return AutonomousTradeProposal(
        thesis="Current evidence supports a bounded positive-expectancy candidate.",
        method_family="TEST_EXACT_CANDIDATE",
        symbol=symbol,
        sec_type=sec_type,
        direction="LONG",
        action="BUY",
        quantity="1",
        order_type="LMT",
        limit_price="1.00",
        expiry="20261218" if option else None,
        strike="250" if option else None,
        right="C" if option else None,
        capital_required="100",
        maximum_loss="100",
        loss_is_bounded=True,
        probability_profit="0.55",
        probability_loss="0.45",
        expected_gain="35",
        expected_loss="20",
        expected_value="10.25",
        expected_holding_period="intraday",
        entry_condition="Executable quote remains valid.",
        invalidation_condition="Thesis or quote becomes stale.",
        exit_plan="Exit on invalidation or target.",
        alternatives_considered=["cash", "underlying"],
        evidence_used=["current quote", "broker what-if"],
        disconfirming_evidence=["spread expansion"],
        confidence="0.70",
    )


def _feasibility_request(*, proposal: AutonomousTradeProposal | None = None) -> ResearchRequest:
    candidate = proposal or _proposal()
    return ResearchRequest(
        request_id="activate-exact-aapl-option",
        tool=ResearchTool.BROKER_FEASIBILITY,
        phase=ResearchPhase.FAST_ACTIVATION,
        arguments={"proposal": candidate.model_dump(mode="json")},
        purpose="Validate the exact option candidate now.",
    )


def _ford_terminal_context():
    proposal = _proposal(symbol="F", sec_type="STK").model_copy(update={
        "capital_sleeve": research.CapitalSleeve.REGULAR_SLEEVE,
    })
    exact = _feasibility_request(proposal=proposal)
    digest = sha256_json(proposal)
    bundle = _bundle().model_copy(update={
        "physical_canary_directive": {
            "state": "REQUESTED", "management_only": False,
            "purpose": "TECHNICAL_E2E_VALIDATION", "capital_sleeve": "REGULAR_SLEEVE",
        },
        "relevant_previous_immutable_decisions": [
            {"decision": "NO_TRADE", "archive": "old" * 40000},
            {"decision": "NO_TRADE", "latest": True},
        ],
    })
    history = [
        {"type": "model_turn", "round": 2, "payload": {"research_requests": [exact.model_dump(mode="json")]}},
        {"type": "research_result", "round": 2, "payload": {
            "request_id": exact.request_id, "tool": "BROKER_FEASIBILITY", "success": True,
            "data": {"broker_whatif_reached": True, "paper_only": True,
                     "validated_proposal": proposal.model_dump(mode="json"),
                     "continuity_proposal_sha256": digest},
        }},
    ]
    return bundle, history, digest


def _write_ford_terminal_response(command, digest):
    response = {"mode": "FINAL", "decision": "PROPOSE_TRADE", "proposal": digest,
                "confidence": "0.7", "reasoning_summary": "Use the verified Ford technical canary."}
    Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps(response))
    events = [{"type": "thread.started", "actual_model": "gpt-5.6-sol"}, {"type": "turn.completed"}]
    return subprocess.CompletedProcess(command, 0, stdout="\n".join(map(json.dumps, events)), stderr="")


def test_scoped_ford_terminal_prompt_compacts_duplicates_and_keeps_proof():
    bundle, history, _ = _ford_terminal_context()
    bundle = bundle.model_copy(update={"continuity_context": {"receipt_note": "bound" * 500}})
    provider = research.CodexAutonomousCLIProvider
    discovery = provider._prompt_payload(_request(bundle), bundle, [], [{"tool": "QUOTE"}])
    assert "archive" in discovery["bundle"]["relevant_previous_immutable_decisions"][0]
    terminal = provider._prompt_payload(_request(bundle), bundle, history, [{"tool": "QUOTE"}])
    assert terminal["continuity_authority"] == {"$ref": "#/bundle/continuity_context"}
    assert terminal["bundle"]["continuity_context"] == bundle.continuity_context
    assert "archive" not in terminal["bundle"]["relevant_previous_immutable_decisions"][0]
    assert terminal["bundle"]["relevant_previous_immutable_decisions"][-1]["latest"]
    assert terminal["research_history"][-1] == history[-1]
    assert terminal["continuity_contract"]["host_provenance_bindings"]["input_bundle_sha256"] == bundle.sha256
    assert terminal["paper_evidence_catalog"]["results"]


def test_scoped_ford_schema_constrains_scope_and_references_by_sleeve(monkeypatch):
    bundle, history, digest = _ford_terminal_context()
    catalog = {"available_bundle_refs": ["bundle:market_data_snapshot"], "verified_methodology_revisions": [],
               "results": [
                   {"ref": "ford", "capital_sleeve": "REGULAR_SLEEVE", "symbols": ["F"],
                    "citation": "EXECUTABLE_IF_RELEVANT"},
                   {"ref": "btc", "capital_sleeve": "CONTINUOUS_SLEEVE", "symbols": ["BTC"],
                    "citation": "MODELED_IF_RELEVANT"},
                   {"ref": "failed", "capital_sleeve": "REGULAR_SLEEVE", "symbols": ["F"],
                    "citation": "ACQUISITION_ATTEMPT_ONLY"},
               ]}
    contract = {"candidate_context_refs": ["bundle:market_data_snapshot", "ford", "btc"],
                "sleeves": {
                    "REGULAR_SLEEVE": {"conditional_decision_scopes": [
                                            "METHOD_FAMILY_ONLY", "INCOMPLETE_SEARCH"],
                                       "method_refs": {"ford": {"after_cost_levels": ["NONE", "EXECUTABLE"]}},
                                       "candidate_support_refs_by_symbol": {"F": ["ford"]},
                                       "attempt_codes": {"failed": {}}, "prior_gaps": {}},
                    "CONTINUOUS_SLEEVE": {"conditional_decision_scopes": ["METHOD_FAMILY_ONLY", "INCOMPLETE_SEARCH"],
                                          "method_refs": {"btc": {"after_cost_levels": ["NONE", "MODELED"]}},
                                          "candidate_support_refs_by_symbol": {"BTC": ["btc"]},
                                          "attempt_codes": {}, "prior_gaps": {}},
                }}
    monkeypatch.setattr(research, "paper_evidence_catalog", lambda *args: catalog)
    monkeypatch.setattr(research, "canary_assessment_contract", lambda *args: contract)

    def runner(command, **kwargs):
        prompt = json.loads(kwargs["input"])
        assert "canary_assessment_contract" not in prompt
        projected = prompt["paper_evidence_catalog"]["assessment_contract"]
        assert projected["sleeves"]["REGULAR_SLEEVE"]["conditional_decision_scopes"] == [
            "METHOD_FAMILY_ONLY", "INCOMPLETE_SEARCH",
        ]
        assert projected == contract
        schema = json.loads(Path(command[command.index("--output-schema") + 1]).read_text())
        sleeves = schema["$defs"]["SleeveEconomicAccountability"]["anyOf"]
        fields = {row["properties"]["capital_sleeve"]["enum"][0]: row["properties"] for row in sleeves
                  if "METHOD_FAMILY_ONLY" in row["properties"]["decision_scope"]["enum"]}
        regular = fields["REGULAR_SLEEVE"]
        continuous = fields["CONTINUOUS_SLEEVE"]
        assert "GLOBAL_OPPORTUNITY_SET" not in regular["decision_scope"]["enum"]
        assert "DOMINATES" not in regular["cash_baseline_assessment"]["enum"]
        assert regular["executable_sources_used"]["items"]["enum"] == ["ford"]
        assert continuous["executable_sources_used"]["maxItems"] == 0
        candidate = regular["strongest_alternatives_examined"]["items"]["properties"]
        assert candidate["evidence_refs"]["items"]["enum"] == ["bundle:market_data_snapshot", "ford"]
        gaps = regular["information_gaps"]["items"]["properties"]
        assert "failed" in gaps["acquisition_attempt_refs"]["items"]["enum"]
        return _write_ford_terminal_response(command, digest)

    research.CodexAutonomousCLIProvider(runner=runner).next_turn(_request(bundle), bundle, history, [])


def test_scoped_terminal_reasserts_immutable_gap_with_compatible_attempts_only():
    bundle, _, _ = _ford_terminal_context()
    fields = {
        "required_information": "Regular priority evidence and broker feasibility.",
        "instrument_scope": "U.S. stocks and major ETFs.",
        "timeframe": "Current session",
        "history_depth": "Current priority composition",
        "resolution": "Candidate and exact order",
        "freshness_requirement": "Current cycle",
        "expected_source": "IBKR MARKET_SCANNER and BROKER_FEASIBILITY.",
        "retry_trigger": "REGULAR_SLEEVE changes to PASS.",
    }
    bundle = bundle.model_copy(update={"multi_sleeve_portfolio": {
        "entry_eligibility": {"REGULAR_SLEEVE": {"status": "PASS"}, "CONTINUOUS_SLEEVE": {"status": "PASS"}},
    }})
    eligibility = "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE"
    contract = {
        "candidate_context_refs": [],
        "sleeves": {
            name: {"conditional_decision_scopes": ["METHOD_FAMILY_ONLY", "INCOMPLETE_SEARCH"],
                   "candidate_support_refs_by_symbol": {}, "method_refs": {},
                   "attempt_codes": {"ford": {"required": [], "optional": []}, eligibility: {}},
                   "prior_gaps": {gap_id: {"acquisition_attempt_refs": refs,
                                          "resolution_component_refs": refs,
                                          "complete_resolution_possible": False}}}
            for name, gap_id, refs in (("REGULAR_SLEEVE", "regular-gap", ["ford"]),
                                       ("CONTINUOUS_SLEEVE", "continuous-gap", []))
        },
    }
    policy = {"prior_information_obligations": {"sleeves": {
        name: {"unresolved_gaps": [{**fields, "gap_id": gap_id, "classification": "TEMPORARILY_UNAVAILABLE",
                                  "retry_trigger": trigger}]}
        for name, gap_id, trigger in (("REGULAR_SLEEVE", "regular-gap", fields["retry_trigger"]),
                                      ("CONTINUOUS_SLEEVE", "continuous-gap", "New independent observations."))
    }}}
    contract["sleeves"]["REGULAR_SLEEVE"]["new_gap_id_prefix"] = "new-1234-"
    catalog = {"assessment_contract": contract, "verified_methodology_revisions": []}
    schema = research.CodexAutonomousCLIProvider.strict_output_schema(paper_final=True)
    research.CodexAutonomousCLIProvider._constrain_scoped_final_schema(schema, bundle, catalog, policy)
    variants = schema["$defs"]["SleeveEconomicAccountability"]["anyOf"]
    by_scope = {(row["properties"]["capital_sleeve"]["enum"][0], scope): row["properties"]
                for row in variants for scope in row["properties"]["decision_scope"]["enum"]}
    regular = by_scope["REGULAR_SLEEVE", "METHOD_FAMILY_ONLY"]
    incomplete = by_scope["CONTINUOUS_SLEEVE", "INCOMPLETE_SEARCH"]
    assert incomplete["information_gaps"]["minItems"] == 1
    continuous = by_scope["CONTINUOUS_SLEEVE", "METHOD_FAMILY_ONLY"]
    assert continuous["information_gaps"].get("minItems", 0) == 0
    assert continuous["deferred_information_gaps"]["items"]["properties"]["gap_id"]["enum"] == ["continuous-gap"]
    assert regular["deferred_information_gaps"]["maxItems"] == 0
    assert regular["resolved_information_gaps"]["maxItems"] == 0
    rows = regular["information_gaps"]["items"]["anyOf"]
    fresh = next(row["properties"] for row in rows if row["properties"]["gap_kind"]["enum"] == ["NEW"])
    import re
    pattern = fresh["gap_id"]["pattern"]
    assert re.match(pattern, "new-1234-current-margin")
    assert not re.match(pattern, "regular-gap")
    prior = next(row["properties"] for row in rows if row["properties"]["gap_kind"]["enum"] == ["PRIOR"])
    assert prior["gap_id"]["enum"] == ["regular-gap"]
    assert prior["acquisition_attempt_refs"]["items"]["enum"] == ["ford"]
    assert not fields.keys() & prior.keys()

    gap = {"gap_kind": "PRIOR", "gap_id": "regular-gap", "acquisition_attempt_refs": ["ford"],
           "classification": "TEMPORARILY_UNAVAILABLE", "decision_impact": "Limits comparison.",
           "unresolved_consequence": "Keep the gap open."}
    raw = {"economic_accountability": {"sleeves": [{
        "capital_sleeve": "REGULAR_SLEEVE", "decision_scope": "METHOD_FAMILY_ONLY",
        "information_gaps": [dict(gap)],
    }]}}
    research._expand_scoped_terminal_gaps(raw, bundle, catalog, policy)
    expanded = raw["economic_accountability"]["sleeves"][0]["information_gaps"][0]
    assert {key: expanded[key] for key in fields} == fields
    assert expanded["decision_impact"] == gap["decision_impact"]
    for changed, bad_scope, error in (
        ({**gap, "acquisition_attempt_refs": [eligibility]}, "METHOD_FAMILY_ONLY", "GAP_ATTEMPT_UNSUPPORTED"),
        ({**gap, "expected_source": "Invented"}, "METHOD_FAMILY_ONLY", "GAP_DEFINITION_IMMUTABLE"),
        ({**gap, "gap_kind": "NEW"}, "METHOD_FAMILY_ONLY", "GAP_DEFINITION_IMMUTABLE"),
        ({**gap, "gap_kind": "NEW", "gap_id": "wrong-namespace"}, "METHOD_FAMILY_ONLY", "NEW_GAP_ID_INVALID"),
        (None, "INCOMPLETE_SEARCH", "GAP_REQUIRED_FOR_SCOPE"),
    ):
        invalid = {"economic_accountability": {"sleeves": [{
            "capital_sleeve": "REGULAR_SLEEVE", "decision_scope": bad_scope,
            "information_gaps": [changed] if changed else [],
        }]}}
        with pytest.raises(ValueError, match=error):
            research._expand_scoped_terminal_gaps(invalid, bundle, catalog, policy)


@pytest.mark.parametrize("first_result", ["scope", "structural", "timeout"])
def test_scoped_ford_reserves_time_for_one_targeted_terminal_repair(monkeypatch, first_result):
    bundle, history, digest = _ford_terminal_context()
    history[-1]["payload"]["data"].update(
        continuity_host_bindings={}, continuity_v4_host_bindings={},
    )
    now = [0.0]
    monkeypatch.setattr(research.time, "monotonic", lambda: now[0])
    calls = []

    def validate(*args, **kwargs):
        return "INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:REGULAR_SLEEVE" if len(calls) == 1 else None

    monkeypatch.setattr(AutonomousResearchLoop, "_validate_economic_accountability_turn", staticmethod(validate))

    def runner(command, **kwargs):
        prompt = json.loads(kwargs["input"])
        calls.append(prompt)
        assert "--search" not in command
        if len(calls) == 1:
            assert kwargs["timeout"] <= 238
            if first_result == "timeout":
                now[0] += kwargs["timeout"]
                raise subprocess.TimeoutExpired(command, kwargs["timeout"])
            now[0] += 132
            if first_result == "structural":
                completed = _write_ford_terminal_response(command, digest)
                path = Path(command[command.index("--output-last-message") + 1])
                response = json.loads(path.read_text())
                response["continuity_plan"] = {
                    "schema": "CODEX_ORDER_CONTINUITY_PLAN_V4",
                    "order_binding": {"binding_type": "NEW_PROPOSAL", "order_ref": None},
                }
                path.write_text(json.dumps(response))
                return completed
        else:
            assert 115 <= kwargs["timeout"] <= 357 - now[0]
            assert prompt["output_contract"]["exact_proposal_reference"] == digest
            assert "paper_evidence_catalog" in prompt
            assert "scope" in prompt["semantic_repair"]["instruction"].lower()
            if first_result == "scope":
                assert prompt["semantic_repair"]["invalid_output"]["proposal"] == digest
            if first_result == "structural":
                invalid = prompt["semantic_repair"]["invalid_output"]
                assert invalid["proposal"] == digest
                assert invalid["continuity_plan"]["order_binding"]["order_ref"] is None
        return _write_ford_terminal_response(command, digest)

    provider = research.CodexAutonomousCLIProvider(runner=runner)
    provider.set_turn_timeout_budget(357)
    assert sha256_json(provider.next_turn(_request(bundle), bundle, history, []).proposal) == digest
    assert len(calls) == 2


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

    with pytest.raises(ValueError, match="FAST_ACTIVATION_EXACT_PROPOSAL_REQUIRED"):
        ResearchRequest(
            request_id="incomplete-fast-option",
            tool=ResearchTool.BROKER_FEASIBILITY,
            phase=ResearchPhase.FAST_ACTIVATION,
            arguments={"proposal": {"symbol": "AAPL", "sec_type": "OPT"}},
            purpose="Attempt incomplete activation.",
        )


def test_fast_activation_request_must_be_the_only_request_in_its_turn() -> None:
    with pytest.raises(ValueError, match="FAST_ACTIVATION_MUST_BE_SOLE_REQUEST"):
        AutonomousTurn(
            mode=AutonomousTurnMode.RESEARCH,
            research_requests=[
                _feasibility_request(),
                ResearchRequest(
                    request_id="same-batch-scan",
                    tool=ResearchTool.MARKET_SCANNER,
                    arguments={"rows": 50},
                    purpose="Illegally continue broad research.",
                ),
            ],
            confidence="0.7",
            reasoning_summary="This mixed batch must fail closed.",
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


def test_option_bag_gets_sixty_second_target_and_discovery_caps_reasoning_high() -> None:
    candidate = AutonomousTradeProposal.model_validate(
        {
            **_proposal(symbol="SPY").model_dump(mode="json"),
            "sec_type": "BAG",
            "legs": [
                {"symbol": "SPY", "sec_type": "OPT", "action": "SELL", "ratio": 1,
                 "expiry": "20261218", "strike": "600", "right": "P"},
                {"symbol": "SPY", "sec_type": "OPT", "action": "BUY", "ratio": 1,
                 "expiry": "20261218", "strike": "590", "right": "P"},
            ],
        }
    )
    request = _feasibility_request(proposal=candidate)
    history = [{"type": "model_turn", "payload": {"research_requests": [request.model_dump(mode="json")]}}]

    assert decision_phase_from_history(history).latency_target_seconds == 60
    assert reasoning_effort_for_phase(ResearchPhase.DISCOVERY, "max") == "high"
    assert reasoning_effort_for_phase(ResearchPhase.FAST_ACTIVATION, "max") == "medium"
    assert native_search_enabled_for_phase(ResearchPhase.DISCOVERY) is True
    assert native_search_enabled_for_phase(ResearchPhase.FAST_ACTIVATION) is False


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
    def __init__(self, *, feasible: bool = True) -> None:
        self.feasible = feasible
        self.requests = []

    def manifest(self):
        return []

    def execute(self, request, bundle):
        self.requests.append(request)
        success = self.feasible
        data = {"what_if": {"commission": "1.00"}}
        if request.phase is ResearchPhase.FALLBACK_COMPARISON:
            success = True
            if request.tool is ResearchTool.MARKET_SCANNER:
                data = {"scan": {"instrument": request.arguments.get("instrument")}}
            else:
                data = {"contract": {"secType": "STK", "symbol": "AAPL"}}
        return ResearchResult(
            request_id=request.request_id,
            tool=request.tool,
            success=success,
            data=data,
            error=None if success else "BROKER_FEASIBILITY_FAILED",
        )

    def validate_proposal(self, proposal, bundle):
        return ProposalValidation(
            passed=True,
            reason_codes=(),
            broker_evidence={"what_if": "PASS"},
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


class _ExactFinalProvider:
    def __init__(self, final_proposal: AutonomousTradeProposal) -> None:
        self.turns = [
            AutonomousTurn(
                mode=AutonomousTurnMode.RESEARCH,
                research_requests=[_feasibility_request()],
                confidence="0.7",
                reasoning_summary="Exact candidate ready for what-if.",
            ),
            AutonomousTurn(
                mode=AutonomousTurnMode.FINAL,
                decision="PROPOSE_TRADE",
                proposal=final_proposal,
                confidence="0.8",
                reasoning_summary="Activate the exact validated candidate.",
            ),
        ]

    def next_turn(self, request, bundle, history, toolbox_manifest):
        return self.turns.pop(0)


def test_scoped_canary_shares_cycle_deadline_without_a_new_discovery_cutoff(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(research.time, "monotonic", lambda: now[0])
    bundle, _, _ = _ford_terminal_context()
    provider = _ExactFinalProvider(_proposal())
    provider.turns.insert(0, AutonomousTurn(
        mode="RESEARCH", confidence="0.7", reasoning_summary="Acquire exact quote.",
        research_requests=[ResearchRequest(request_id="quote", tool="QUOTE", arguments={"symbol": "F"},
                                           purpose="Refresh Ford quote.")],
    ))
    budgets = []
    provider.set_turn_timeout_budget = budgets.append
    original = provider.next_turn

    def next_turn(*args):
        turn = original(*args)
        now[0] += [230, 30, 320][len(budgets) - 1]
        return turn

    provider.next_turn = next_turn
    outcome = AutonomousResearchLoop(provider, _Toolbox()).run(_request(bundle), bundle)
    assert outcome.accepted
    assert budgets == [240, 240, 340]


def test_final_trade_must_match_activation_candidate_and_records_latency() -> None:
    bundle = _bundle()
    changed = _proposal(symbol="MSFT")
    blocked = AutonomousResearchLoop(_ExactFinalProvider(changed), _Toolbox()).run(
        _request(bundle), bundle
    )
    assert blocked.accepted is False
    assert blocked.reason_codes == ("FAST_ACTIVATION_CANDIDATE_MISMATCH",)

    exact = _proposal()
    passed = AutonomousResearchLoop(_ExactFinalProvider(exact), _Toolbox()).run(
        _request(bundle), bundle
    )
    assert passed.accepted is True
    timings = [
        item for item in passed.transcript
        if item["type"] == "fast_activation_completion"
    ]
    assert timings
    assert timings[-1]["payload"]["proposal_sha256"] == sha256_json(exact)
    assert timings[-1]["payload"]["elapsed_seconds"] >= 0
    assert isinstance(timings[-1]["payload"]["target_met"], bool)


class _OptionFailureProvider:
    def __init__(self, *, compare_fallback: bool) -> None:
        self.turns = [
            AutonomousTurn(
                mode=AutonomousTurnMode.RESEARCH,
                research_requests=[_feasibility_request()],
                confidence="0.7",
                reasoning_summary="Check the preferred option.",
            )
        ]
        if compare_fallback:
            fallback_specs = (
                ("STK", ResearchTool.MARKET_SCANNER, {"instrument": "STK"}),
                ("ETF", ResearchTool.MARKET_SCANNER, {"instrument": "ETF"}),
                ("FUT", ResearchTool.MARKET_SCANNER, {"instrument": "FUT"}),
                ("CRYPTO", ResearchTool.MARKET_SCANNER, {"instrument": "CRYPTO"}),
                ("OTHER_AUTHORIZED", ResearchTool.MARKET_SCANNER, {"instrument": "CASH"}),
            )
            self.turns.append(
                AutonomousTurn(
                    mode=AutonomousTurnMode.RESEARCH,
                    research_requests=[
                        ResearchRequest(
                            request_id=f"compare-{family.lower()}-now",
                            tool=tool,
                            phase=ResearchPhase.FALLBACK_COMPARISON,
                            fallback_family=family,
                            arguments=arguments,
                            purpose=f"Compare {family} after option rejection.",
                        )
                        for family, tool, arguments in fallback_specs
                    ],
                    confidence="0.6",
                    reasoning_summary="Compare every authorized non-option family now.",
                )
            )
        self.turns.append(
            AutonomousTurn(
                mode=AutonomousTurnMode.FINAL,
                decision="NO_TRADE",
                confidence="0.6",
                reasoning_summary="No fallback exceeds cash after current costs.",
                reason_codes=["NO_POSITIVE_EXPECTANCY_AFTER_FALLBACK"],
            )
        )

    def next_turn(self, request, bundle, history, toolbox_manifest):
        return self.turns.pop(0)


def test_failed_option_requires_non_option_fallback_before_no_trade() -> None:
    bundle = _bundle()
    blocked = AutonomousResearchLoop(
        _OptionFailureProvider(compare_fallback=False), _Toolbox(feasible=False)
    ).run(_request(bundle), bundle)
    assert blocked.accepted is False
    assert blocked.reason_codes == ("OPTION_FALLBACK_COMPARISON_REQUIRED",)

    toolbox = _Toolbox(feasible=False)
    passed = AutonomousResearchLoop(
        _OptionFailureProvider(compare_fallback=True), toolbox
    ).run(_request(bundle), bundle)
    assert passed.accepted is True
    assert [item.tool for item in toolbox.requests] == [
        ResearchTool.BROKER_FEASIBILITY,
        ResearchTool.MARKET_SCANNER,
        ResearchTool.MARKET_SCANNER,
        ResearchTool.MARKET_SCANNER,
        ResearchTool.MARKET_SCANNER,
        ResearchTool.MARKET_SCANNER,
    ]


def test_fallback_rejects_account_state_and_partial_family_coverage() -> None:
    with pytest.raises(ValueError, match="OPTION_FALLBACK_RESEARCH_TOOL_REQUIRED"):
        ResearchRequest(
            request_id="fake-fallback",
            tool=ResearchTool.ACCOUNT_STATE,
            phase=ResearchPhase.FALLBACK_COMPARISON,
            fallback_family="STK",
            arguments={},
            purpose="Pretend to compare without market evidence.",
        )


def test_fallback_labels_cannot_disguise_identical_stock_evidence() -> None:
    families = ("STK", "ETF", "FUT", "CRYPTO", "OTHER_AUTHORIZED")
    provider = type(
        "Provider",
        (),
        {
            "turns": [
                AutonomousTurn(
                    mode=AutonomousTurnMode.RESEARCH,
                    research_requests=[_feasibility_request()],
                    confidence="0.7",
                    reasoning_summary="Check option.",
                ),
                AutonomousTurn(
                    mode=AutonomousTurnMode.RESEARCH,
                    research_requests=[
                        ResearchRequest(
                            request_id=f"fake-{family}",
                            tool=ResearchTool.QUOTE,
                            phase=ResearchPhase.FALLBACK_COMPARISON,
                            fallback_family=family,
                            arguments={"symbol": "AAPL", "sec_type": "STK"},
                            purpose="Mislabel the same stock quote.",
                        )
                        for family in families
                    ],
                    confidence="0.4",
                    reasoning_summary="Pretend all families were compared.",
                ),
                AutonomousTurn(
                    mode=AutonomousTurnMode.FINAL,
                    decision="NO_TRADE",
                    confidence="0.4",
                    reasoning_summary="Invalidly conclude no trade.",
                ),
            ],
            "next_turn": lambda self, request, bundle, history, toolbox_manifest: self.turns.pop(0),
        },
    )()
    bundle = _bundle()
    outcome = AutonomousResearchLoop(provider, _Toolbox(feasible=False)).run(
        _request(bundle), bundle
    )
    assert outcome.accepted is False
    assert outcome.reason_codes == ("OPTION_FALLBACK_COMPARISON_REQUIRED",)

    with pytest.raises(ValueError, match="OPTION_FALLBACK_FAMILY_COVERAGE_REQUIRED"):
        AutonomousTurn(
            mode=AutonomousTurnMode.RESEARCH,
            research_requests=[
                ResearchRequest(
                    request_id="only-stock",
                    tool=ResearchTool.QUOTE,
                    phase=ResearchPhase.FALLBACK_COMPARISON,
                    fallback_family="STK",
                    arguments={"symbol": "AAPL", "sec_type": "STK"},
                    purpose="Insufficient single-family fallback.",
                )
            ],
            confidence="0.5",
            reasoning_summary="This incomplete fallback must fail.",
        )


class _WrongTerminalProvider:
    def __init__(self) -> None:
        self.turns = [
            AutonomousTurn(
                mode=AutonomousTurnMode.RESEARCH,
                research_requests=[_feasibility_request()],
                confidence="0.7",
                reasoning_summary="Activate exact candidate.",
            ),
            AutonomousTurn(
                mode=AutonomousTurnMode.FINAL,
                decision="MONITOR_POSITION",
                confidence="0.5",
                reasoning_summary="Switch to an unrelated terminal action.",
            ),
        ]

    def next_turn(self, request, bundle, history, toolbox_manifest):
        return self.turns.pop(0)


def test_fast_activation_rejects_any_terminal_action_except_exact_trade_or_rejection() -> None:
    bundle = _bundle()
    outcome = AutonomousResearchLoop(_WrongTerminalProvider(), _Toolbox()).run(
        _request(bundle), bundle
    )
    assert outcome.accepted is False
    assert outcome.reason_codes == ("FAST_ACTIVATION_TERMINAL_DECISION_REQUIRED",)


class _LateFinalProvider(_ExactFinalProvider):
    def __init__(self, clock: list[float]) -> None:
        super().__init__(_proposal())
        self.clock = clock

    def next_turn(self, request, bundle, history, toolbox_manifest):
        turn = super().next_turn(request, bundle, history, toolbox_manifest)
        if turn.mode is AutonomousTurnMode.FINAL:
            self.clock[0] += 46.0
        return turn


def test_fast_activation_rejects_late_terminal_even_if_candidate_matches(monkeypatch) -> None:
    clock = [0.0]
    monkeypatch.setattr(
        "ibkr_paper_30d.autonomous_research.time.monotonic", lambda: clock[0]
    )
    bundle = _bundle()
    outcome = AutonomousResearchLoop(_LateFinalProvider(clock), _Toolbox()).run(
        _request(bundle), bundle
    )
    assert outcome.accepted is False
    assert outcome.reason_codes == ("FAST_ACTIVATION_DEADLINE_EXCEEDED",)



@pytest.mark.parametrize("elapsed,allowed", [(46, True), (601, False)])
def test_scoped_entry_uses_remaining_cycle_time(monkeypatch, elapsed, allowed):
    clock = [0.]
    monkeypatch.setattr("ibkr_paper_30d.autonomous_research.time.monotonic", lambda: clock[0])
    value = _bundle().model_copy(update={"physical_canary_directive": {
        "state": "REQUESTED", "management_only": False, "purpose": "TECHNICAL_E2E_VALIDATION",
        "capital_sleeve": "REGULAR_SLEEVE", "canary_id": "clock-test",
    }})

    class Timed(_ExactFinalProvider):
        def set_turn_timeout_budget(self, seconds):
            self.budget = seconds

        def next_turn(self, *args):
            turn = super().next_turn(*args)
            if turn.mode.value == "FINAL":
                assert self.budget > 45
                clock[0] += elapsed
            return turn

    outcome = AutonomousResearchLoop(Timed(_proposal()), _Toolbox()).run(_request(value), value)
    assert outcome.accepted == allowed
    if not allowed:
        assert outcome.reason_codes == ("FAST_ACTIVATION_DEADLINE_EXCEEDED",)
    completion = next(t["payload"] for t in outcome.transcript if t["type"] == "fast_activation_completion")
    assert completion["target_met"] is False


@pytest.mark.parametrize("sleeve", ["REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"])
def test_direct_canary_final_uses_the_broker_verified_identity_and_terminal_context(sleeve):
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    symbol, security, venue = ("PFE", "STK", "SMART") if sleeve == "REGULAR_SLEEVE" else ("BTC", "CRYPTO", "PAXOS")
    direct = _proposal(symbol=symbol, sec_type=security).model_dump(mode="json")
    direct["capital_sleeve"] = sleeve
    leg = {"symbol": symbol, "sec_type": security, "action": "BUY", "ratio": 1, "exchange": venue}
    submitted = AutonomousTradeProposal.model_validate({**direct, "legs": [leg]})
    probe = _feasibility_request(proposal=submitted)
    history = [
        {"type": "model_turn", "round": 1, "payload": {"research_requests": [probe.model_dump(mode="json")]}},
        {"type": "research_result", "round": 1, "payload": {
            "request_id": probe.request_id, "tool": "BROKER_FEASIBILITY", "success": True,
            "data": {"broker_whatif_reached": True, "paper_only": True, "contract": {"exchange": venue},
                     "validated_proposal": direct, "continuity_proposal_sha256": sha256_json(direct)},
        }},
    ]
    bundle = _bundle().model_copy(update={
        "physical_canary_directive": {"state": "REQUESTED", "management_only": False,
                                      "purpose": "TECHNICAL_E2E_VALIDATION", "capital_sleeve": sleeve},
        "relevant_previous_immutable_decisions": [{"decision": "NO_TRADE", "archive": "old" * 10000}, {"decision": "NO_TRADE", "recent": True}],
    })
    assert decision_phase_from_history(history).proposal_sha256 == sha256_json(direct)
    payload = CodexAutonomousCLIProvider._prompt_payload(_request(bundle), bundle, history, [{"tool": "MARKET_SCANNER"}])
    assert payload["output_contract"]["final_turn_required"] is True
    assert payload["toolbox"] == []
    assert payload["bundle"]["relevant_previous_immutable_decisions"][0]["compacted"] is True
    assert payload["research_history"][-1]["payload"]["data"]["validated_proposal"] == direct
    assert payload["bundle"]["relevant_previous_immutable_decisions"][-1]["recent"] is True
    assert "archive" in bundle.relevant_previous_immutable_decisions[0]

    import json
    import subprocess
    from pathlib import Path

    def runner(command, **kwargs):
        schema = json.loads(Path(command[command.index("--output-schema") + 1]).read_text())
        assert schema["properties"]["mode"]["enum"] == ["FINAL"]
        assert schema["properties"]["proposal"]["anyOf"][0]["enum"] == [sha256_json(direct)]
        response = {"mode": "FINAL", "decision": "PROPOSE_TRADE", "proposal": sha256_json(direct),
                    "confidence": "0.7", "reasoning_summary": "Use the verified technical canary."}
        Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps(response))
        events = [{"type": "thread.started", "actual_model": "gpt-5.6-sol"}, {"type": "turn.completed"}]
        return subprocess.CompletedProcess(command, 0, stdout="\n".join(map(json.dumps, events)), stderr="")

    provider = CodexAutonomousCLIProvider(runner=runner)
    turn = provider.next_turn(_request(bundle), bundle, history, [])
    assert turn.proposal.model_dump(mode="json") == direct

    assert payload["output_contract"]["exact_proposal_reference"] == sha256_json(direct)
    data = history[-1]["payload"]["data"]
    for override in ({"contract": {"exchange": "OTHER"}}, {"broker_whatif_reached": False},
                     {"validated_proposal": {**direct, "quantity": "2"}}):
        changed = [history[0], {**history[-1], "payload": {
            **history[-1]["payload"], "data": {**data, **override},
        }}]
        assert decision_phase_from_history(changed).proposal_sha256 == sha256_json(submitted)
        rejected = CodexAutonomousCLIProvider._prompt_payload(_request(bundle), bundle, changed, [])
        assert "exact_proposal_reference" not in rejected["output_contract"]

def test_pending_canary_can_compare_on_last_research_round_before_terminal_assessment():
    bundle = _bundle().model_copy(update={"physical_canary_directive": {
        "canary_id": "credit-replay", "state": "REQUESTED",
        "purpose": "TECHNICAL_E2E_VALIDATION", "management_only": False,
        "capital_sleeve": "REGULAR_SLEEVE", "capability_target": "BAG_CREDIT_VERTICAL",
    }})
    provider = _OptionFailureProvider(compare_fallback=True)
    terminal_flags = []
    provider.set_final_turn_required = terminal_flags.append
    toolbox = _Toolbox(feasible=False)
    outcome = AutonomousResearchLoop(provider, toolbox, max_rounds=2).run(_request(bundle), bundle)
    assert terminal_flags == [False, False, True]
    assert outcome.accepted and outcome.decision.value == "NO_TRADE"
    assert len(toolbox.requests) == 6

def test_canary_comparison_timeout_is_terminal_without_fake_economic_decision():
    bundle = _bundle().model_copy(update={"physical_canary_directive": {
        "state": "REQUESTED", "purpose": "TECHNICAL_E2E_VALIDATION",
        "management_only": False, "capital_sleeve": "REGULAR_SLEEVE",
    }})

    class TimedComparison(_OptionFailureProvider):
        def next_turn(self, request, bundle, history, toolbox_manifest):
            if history:
                raise TimeoutError("comparison provider timeout")
            return super().next_turn(request, bundle, history, toolbox_manifest)

    toolbox = _Toolbox(feasible=False)
    outcome = AutonomousResearchLoop(TimedComparison(compare_fallback=True), toolbox, max_rounds=2).run(
        _request(bundle), bundle,
    )
    assert not outcome.accepted and outcome.proposal is None
    assert outcome.reason_codes == ("CANARY_COMPARISON_DEADLINE_EXCEEDED",)
    assert len(toolbox.requests) == 1
    assert any(item["type"] == "research_result" for item in outcome.transcript)


def test_scoped_comparison_wire_schema_exposes_only_research_and_all_five_families():
    provider = research.CodexAutonomousCLIProvider
    schema = provider._comparison_request_schema(provider.strict_output_schema())
    fields = schema["properties"]
    assert set(fields) == {"mode", "research_requests", "confidence", "reasoning_summary"}
    assert fields["mode"]["enum"] == ["RESEARCH"]
    item = fields["research_requests"]["items"]["properties"]
    assert item["phase"]["enum"] == ["FALLBACK_COMPARISON"]
    assert set(item["fallback_family"]["enum"]) == research.REQUIRED_OPTION_FALLBACK_FAMILIES
    assert "ACCOUNT_STATE" not in item["tool"]["enum"]

def test_scoped_canary_late_terminal_assessment_is_rejected(monkeypatch):
    bundle = _bundle().model_copy(update={"physical_canary_directive": {
        "state": "REQUESTED", "purpose": "TECHNICAL_E2E_VALIDATION",
        "management_only": False, "capital_sleeve": "REGULAR_SLEEVE",
    }})
    clock = [0.0]
    monkeypatch.setattr(research.time, "monotonic", lambda: clock[0])

    class LateTerminal(_OptionFailureProvider):
        def next_turn(self, request, bundle, history, toolbox_manifest):
            turn = super().next_turn(request, bundle, history, toolbox_manifest)
            if turn.mode is AutonomousTurnMode.FINAL:
                clock[0] += request.timeout_seconds + 1
            return turn

    result = AutonomousResearchLoop(LateTerminal(compare_fallback=True), _Toolbox(feasible=False),
                                    max_rounds=2).run(_request(bundle), bundle)
    assert not result.accepted and result.proposal is None
    assert result.reason_codes == ("CANARY_COMPARISON_DEADLINE_EXCEEDED",)
