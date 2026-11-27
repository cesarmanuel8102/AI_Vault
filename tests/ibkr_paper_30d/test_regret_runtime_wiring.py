from __future__ import annotations

import json
from decimal import Decimal

import pytest

import ibkr_paper_30d.autonomous_runtime as runtime
from ibkr_paper_30d.autonomous_research import (
    AutonomousResearchLoop,
    AutonomousTurn,
    AutonomousTurnMode,
    ProposalValidation,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
)
from ibkr_paper_30d.autonomous_runtime import run_autonomous_cycle
from ibkr_paper_30d.decision_diagnostics import (
    load_pending_regret_records,
    match_post_outcome_observations,
)
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.trader_invocation import (
    InvocationRequest,
    TraderDecision,
    TraderInputBundle,
)


class SequenceProvider:
    def __init__(self, turns):
        self.turns = list(turns)

    def next_turn(self, request, bundle, history, toolbox_manifest):
        return self.turns.pop(0)


class EconomicContextProvider:
    def __init__(self):
        self.received_context = None

    def next_turn(self, request, bundle, history, toolbox_manifest):
        self.received_context = self.workspace_context
        return no_trade_turn()


class RejectingToolbox:
    """Toolbox whose validate_proposal always blocks, like a broker
    feasibility rejection."""

    def __init__(self, *, validation_reason="BROKER_FEASIBILITY_FAILED"):
        self.requests = []
        self.validation_reason = validation_reason

    def manifest(self):
        return [{"tool": item.value} for item in ResearchTool]

    def execute(self, request, bundle):
        self.requests.append(request)
        return ResearchResult(
            request_id=request.request_id,
            tool=request.tool,
            success=True,
            data={"contract": {"symbol": str(request.arguments.get("symbol", ""))},
                  "last": "6.10"},
        )

    def validate_proposal(self, proposal, bundle):
        return ProposalValidation(
            passed=False,
            reason_codes=(self.validation_reason,),
            broker_evidence={"what_if": "BLOCK", "initMarginChange": "950.00"},
        )


class QuoteToolbox:
    """Toolbox returning a legitimate observed quote for a symbol."""

    def __init__(self, *, quote_price="6.10"):
        self.quote_price = quote_price

    def manifest(self):
        return [{"tool": item.value} for item in ResearchTool]

    def execute(self, request, bundle):
        return ResearchResult(
            request_id=request.request_id,
            tool=request.tool,
            success=True,
            data={
                "contract": {"symbol": str(request.arguments.get("symbol", "")).upper()},
                "bid": "6.05",
                "ask": "6.15",
                "last": self.quote_price,
            },
        )

    def validate_proposal(self, proposal, bundle):
        return ProposalValidation(passed=True, reason_codes=(), broker_evidence={})


def bundle(cycle="cycle-wiring-1", equity="500.00", benchmark_state=None):
    return TraderInputBundle(
        decision_cycle_id=cycle,
        utc_timestamp="2026-09-24T20:00:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": equity},
        broker_account_snapshot={"buying_power": equity},
        positions_snapshot=[],
        open_orders_snapshot=[],
        risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
        kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"},
        candidate_screen_results=[],
        relevant_previous_immutable_decisions=[],
        process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1",
        benchmark_state=benchmark_state or {},
    )


def request(value):
    return InvocationRequest(
        decision_cycle_id=value.decision_cycle_id,
        invocation_id=f"inv-{value.decision_cycle_id}",
        utc_timestamp="2026-09-24T20:00:01Z",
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


def propose_trade_turn(symbol="NVDA"):
    return AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=proposal(symbol),
        confidence="0.7",
        reasoning_summary="Opportunity identified",
        reason_codes=[],
    )


def proposal(symbol="NVDA", maximum_loss="400.00"):
    from ibkr_paper_30d.autonomous_research import AutonomousTradeProposal

    return AutonomousTradeProposal(
        thesis="Autonomously identified asymmetric opportunity",
        catalyst="Model-selected catalyst",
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
        expected_loss="400.00",
        expected_value="132.50",
        expected_reward_risk="1.30",
        expected_holding_period="1-5 days",
        entry_condition="Liquidity and price remain acceptable",
        invalidation_condition="Catalyst or price thesis invalidates",
        exit_plan="Dynamic exit based on thesis and payoff",
        why_now="Current opportunity set is favorable",
        alternatives_considered=["cash"],
        evidence_used=["scanner", "quote"],
        disconfirming_evidence=["event risk"],
        confidence="0.72",
    )


def no_trade_turn():
    return AutonomousTurn(
        mode=AutonomousTurnMode.FINAL,
        research_requests=[],
        decision=TraderDecision.NO_TRADE,
        proposal=None,
        confidence="0.8",
        reasoning_summary="No attractive opportunity",
        reason_codes=["NO_EDGE_FOUND"],
    )


def research_quote_turn(symbol="NVDA", request_id="rq1"):
    return AutonomousTurn(
        mode=AutonomousTurnMode.RESEARCH,
        research_requests=[
            ResearchRequest(
                request_id=request_id,
                tool=ResearchTool.QUOTE,
                arguments={"symbol": symbol},
                purpose="observe current price",
            )
        ],
        decision=None,
        proposal=None,
        confidence="0.5",
        reasoning_summary="Observe the market",
        reason_codes=[],
    )


def event_types(db):
    return [
        row[0]
        for row in db.execute(
            "SELECT DISTINCT event_type FROM autonomous_research_events "
            "ORDER BY event_type"
        ).fetchall()
    ]


def regret_rows(db):
    return db.execute(
        "SELECT payload_json FROM autonomous_research_events "
        "WHERE event_type='regret_observation'"
    ).fetchall()


def regret_outcome_rows(db):
    return db.execute(
        "SELECT payload_json FROM autonomous_research_events "
        "WHERE event_type='regret_outcome'"
    ).fetchall()


def economic_hypothesis_rows(db):
    return db.execute(
        "SELECT payload_json FROM autonomous_research_events "
        "WHERE event_type='economic_hypothesis'"
    ).fetchall()


def observation_payload(row):
    payload = json.loads(row[0])
    return payload.get("observation") or payload


def test_runtime_persists_regret_for_rejected_identifiable_proposal(tmp_path):
    value = bundle("cycle-regret-a")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        result = run_autonomous_cycle(
            value,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )

        assert result["outcome"]["decision"] == "NO_TRADE"
        assert result["outcome"]["accepted"] is False

        types = event_types(db)
        for expected in (
            "model_turn",
            "proposal_validation",
            "research_telemetry_summary",
            "final_outcome",
            "interference_observation",
            "regret_observation",
        ):
            assert expected in types, f"missing event_type {expected}"

        records = [observation_payload(row) for row in regret_rows(db)]
        assert len(records) == 1
        record = records[0]
        assert record["candidate"]["symbol"] == "NVDA"
        assert record["decision_cycle_id"] == "cycle-regret-a"
        assert record["ex_ante_evidence_sha256"]
        assert record["rejection_reason_codes"] == ["BROKER_FEASIBILITY_FAILED"]
        assert record["rejection_mechanism"] == "BROKER_OR_EXECUTION_FEASIBILITY"
        assert record["ex_post_outcome"] is None
        assert record["policy_status"] == "OBSERVATION"


def test_runtime_persists_accepted_trade_hypothesis_without_changing_execution(tmp_path):
    value = bundle("cycle-learning-runtime")
    selected = proposal("NVDA").model_copy(
        update={"method_family": "LIQUID_MOMENTUM_CONTINUATION"}
    )
    turn = propose_trade_turn("NVDA").model_copy(update={"proposal": selected})
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        result = run_autonomous_cycle(
            value,
            database=db,
            provider=SequenceProvider([turn]),
            toolbox=QuoteToolbox(),
        )
        rows = economic_hypothesis_rows(db)

    assert result["outcome"]["accepted"] is True
    assert result["execution"] is None
    assert len(rows) == 1
    observation = observation_payload(rows[0])
    assert observation["method_family"] == "LIQUID_MOMENTUM_CONTINUATION"
    assert observation["symbol"] == "NVDA"


def test_runtime_injects_economic_learning_as_advisory_workspace_context(tmp_path):
    provider = EconomicContextProvider()
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        result = run_autonomous_cycle(
            bundle("cycle-learning-context"),
            database=db,
            provider=provider,
            toolbox=QuoteToolbox(),
        )

    assert result["outcome"]["accepted"] is True
    learning = provider.received_context["economic_learning"]
    assert learning["status"] == "ADVISORY_OBSERVATION_ONLY"
    assert learning["actual"]["source_event_type"] == "MODEL_FILL_IMPORTED"
    feedback = provider.received_context["economic_feedback_policy"]
    assert feedback["schema"] == "CODEX_ECONOMIC_FEEDBACK_POLICY_V1"
    assert feedback["status"] == "ACTIVE"
    assert feedback["authority"] == "HOST_ENFORCED_PROCESS_ONLY"
    assert feedback["adaptation_required"] is False
    assert feedback["quarantined_method_families"] == []
    report = provider.received_context["economic_learning_report"]
    assert report["policy_effect"] == "NONE_ADVISORY_ONLY"
    assert report["shadow"]["included_in_actual_pnl"] is False
    comparison = provider.received_context["advisory_prior_comparison"]
    assert comparison["policy_effect"] == "NONE_ADVISORY_ONLY"
    assert comparison["status"] == "AWAITING_POST_PRIOR_ACCEPTED_CYCLE"
    advisory_report = provider.received_context["advisory_prior_report"]
    assert advisory_report["causal_claim"] == "NOT_ESTABLISHED"
    assert advisory_report["economic_metric"] == (
        "MARK_TO_MARKET_EQUITY_CHANGE_NOT_REALIZED_PNL"
    )


def test_runtime_injects_durable_information_obligation_into_host_policy(tmp_path):
    provider = EconomicContextProvider()
    observation = {
        "schema": "AUTONOMOUS_PROCESS_OBSERVATION_V1",
        "telemetry_source": "SYSTEM_GENERATED_DURABLE_EVENTS",
        "consecutive_cycles_with_no_candidates": 1,
        "information_quality_obligations": {
            "schema": "INFORMATION_QUALITY_OBLIGATIONS_V1",
            "source": "HASH_VERIFIED_ACCEPTED_FINAL_OUTCOMES",
            "sleeves": {
                "CONTINUOUS_SLEEVE": {
                    "decision_scope": "INCOMPLETE_SEARCH",
                    "unresolved_gaps": [
                        {
                            "gap_id": "crypto-depth",
                            "classification": "TEMPORARILY_UNAVAILABLE",
                            "required_information": "Executable depth and costs.",
                            "expected_source": "IBKR PAPER",
                            "retry_trigger": "Next continuous cycle.",
                            "impact": "No global cash comparison.",
                            "repeated_count": 2,
                            "first_cycle_id": "cycle-a",
                            "latest_cycle_id": "cycle-b",
                        }
                    ],
                    "prior_method_identities": ["BREAKOUT"],
                    "prior_sources": ["IBKR PAPER"],
                }
            },
        },
    }
    value = bundle(
        "cycle-information-obligation",
        benchmark_state={"autonomous_process_observation": observation},
    )

    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        result = run_autonomous_cycle(
            value,
            database=db,
            provider=provider,
            toolbox=QuoteToolbox(),
        )

    assert result["outcome"]["accepted"] is True
    prior = provider.received_context["economic_feedback_policy"][
        "prior_information_obligations"
    ]
    assert prior["sleeves"]["CONTINUOUS_SLEEVE"]["unresolved_gaps"][0][
        "gap_id"
    ] == "crypto-depth"


def test_analytical_projection_failure_is_advisory_and_does_not_change_decision(tmp_path, monkeypatch):
    import ibkr_paper_30d.autonomous_runtime as runtime

    provider = EconomicContextProvider()
    monkeypatch.setattr(
        runtime,
        "build_economic_learning_projection",
        lambda database: (_ for _ in ()).throw(ValueError("analytical calculation failed")),
    )
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        result = run_autonomous_cycle(
            bundle("cycle-learning-failure"),
            database=db,
            provider=provider,
            toolbox=QuoteToolbox(),
        )

    assert result["outcome"]["accepted"] is True
    assert result["outcome"]["decision"] == "NO_TRADE"
    assert provider.received_context["economic_learning"]["status"] == "UNAVAILABLE"
    assert provider.received_context["economic_feedback_policy"]["status"] == (
        "INACTIVE_EVIDENCE_UNAVAILABLE"
    )


def test_integrity_projection_failure_stops_before_provider_invocation(tmp_path, monkeypatch):
    import ibkr_paper_30d.autonomous_runtime as runtime
    from ibkr_paper_30d.decision_diagnostics import EconomicLearningIntegrityError

    provider = EconomicContextProvider()
    monkeypatch.setattr(
        runtime,
        "build_economic_learning_projection",
        lambda database: (_ for _ in ()).throw(EconomicLearningIntegrityError("HASH_MISMATCH")),
    )
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        with pytest.raises(EconomicLearningIntegrityError, match="HASH_MISMATCH"):
            run_autonomous_cycle(
                bundle("cycle-integrity-failure"),
                database=db,
                provider=provider,
                toolbox=QuoteToolbox(),
            )

    assert provider.received_context is None


def test_no_regret_for_no_trade_without_identifiable_candidate(tmp_path):
    value = bundle("cycle-notrade-a")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            value,
            database=db,
            provider=SequenceProvider([no_trade_turn()]),
            toolbox=QuoteToolbox(),
        )

        assert regret_rows(db) == []
        assert regret_outcome_rows(db) == []


def test_ex_post_observer_persists_outcome_from_later_legitimate_observation(
    tmp_path,
):
    cycle1 = bundle("cycle-regret-1")
    cycle2 = bundle("cycle-regret-2")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycle1,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )
        original = observation_payload(regret_rows(db)[0])
        record_id = original["record_id"]

        run_autonomous_cycle(
            cycle2,
            database=db,
            provider=SequenceProvider(
                [research_quote_turn("NVDA"), no_trade_turn()]
            ),
            toolbox=QuoteToolbox(quote_price="6.10"),
        )

        outcomes = [observation_payload(row) for row in regret_outcome_rows(db)]
        assert len(outcomes) == 1
        outcome = outcomes[0]
        assert outcome["regret_record_id"] == record_id
        assert outcome["decision_cycle_id"] == "cycle-regret-1"
        assert outcome["observed_at_utc"]
        assert outcome["observed_value"] == "6.10"
        assert outcome["price_source"] == "last"
        assert outcome["source_event_sha256"]
        assert "sample_size" in outcome
        assert outcome["policy_status"] == "OBSERVATION"


def test_no_regret_outcome_without_real_observation(tmp_path):
    cycle1 = bundle("cycle-regret-x1")
    cycle2 = bundle("cycle-regret-x2")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycle1,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )
        assert len(regret_rows(db)) == 1

        # Later cycle observes nothing about NVDA.
        run_autonomous_cycle(
            cycle2,
            database=db,
            provider=SequenceProvider([no_trade_turn()]),
            toolbox=QuoteToolbox(),
        )

        assert regret_outcome_rows(db) == []


def test_regret_outcome_idempotent_across_cycle_reprocessing(tmp_path):
    cycle1 = bundle("cycle-regret-i1")
    cycle2 = bundle("cycle-regret-i2")
    cycle2b = bundle("cycle-regret-i2b")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycle1,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )

        # Two later cycles legitimately observe the same market state
        # (same quote evidence). The pending regret must be resolved once,
        # not once per observing cycle.
        run_autonomous_cycle(
            cycle2,
            database=db,
            provider=SequenceProvider(
                [research_quote_turn("NVDA"), no_trade_turn()]
            ),
            toolbox=QuoteToolbox(),
        )
        run_autonomous_cycle(
            cycle2b,
            database=db,
            provider=SequenceProvider(
                [research_quote_turn("NVDA"), no_trade_turn()]
            ),
            toolbox=QuoteToolbox(),
        )

        outcomes = [observation_payload(row) for row in regret_outcome_rows(db)]
        assert len(outcomes) == 1
        assert outcomes[0]["decision_cycle_id"] == "cycle-regret-i1"


def test_regret_extraction_failure_is_analytical_not_authoritative(
    tmp_path, monkeypatch
):
    value = bundle("cycle-regret-fail")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        def broken_extract(outcome, *, rejection_mechanism, decision_cycle_id=""):
            raise RuntimeError("analysis exploded")

        monkeypatch.setattr(runtime, "extract_regret_observations", broken_extract)

        result = run_autonomous_cycle(
            value,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )

        # The trading decision is unchanged by the analytical failure.
        assert result["outcome"]["decision"] == "NO_TRADE"
        assert result["outcome"]["accepted"] is False
        # No fabricated regret record.
        assert regret_rows(db) == []
        # A sanitized analytical failure note exists (no raw message).
        failure_rows = db.execute(
            "SELECT payload_json FROM autonomous_research_events "
            "WHERE event_type='analytical_observer_failure'"
        ).fetchall()
        assert failure_rows
        note = observation_payload(failure_rows[0])
        assert note["stage"] == "regret_extraction"
        assert note["error_class"] == "RuntimeError"
        assert "analysis exploded" not in json.dumps(note)


def test_same_cycle_observation_never_becomes_ex_post_outcome(tmp_path):
    value = bundle("cycle-regret-self")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        # The cycle observes NVDA and then rejects an NVDA proposal in the
        # same cycle: the self-observation must not resolve itself.
        run_autonomous_cycle(
            value,
            database=db,
            provider=SequenceProvider(
                [research_quote_turn("NVDA"), propose_trade_turn("NVDA")]
            ),
            toolbox=RejectingToolbox(),
        )

        assert len(regret_rows(db)) == 1
        assert regret_outcome_rows(db) == []


def test_first_outcome_removes_regret_from_pending(tmp_path):
    cycle1 = bundle("cycle-pending-1")
    cycle2 = bundle("cycle-pending-2")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycle1,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )
        record_id = load_pending_regret_records(db)[0]["record_id"]

        run_autonomous_cycle(
            cycle2,
            database=db,
            provider=SequenceProvider(
                [research_quote_turn("NVDA"), no_trade_turn()]
            ),
            toolbox=QuoteToolbox(quote_price="6.10"),
        )

        pending_ids = {
            item["record_id"] for item in load_pending_regret_records(db)
        }
        assert record_id not in pending_ids


def test_first_regret_outcome_has_sample_size_one(tmp_path):
    cycle1 = bundle("cycle-sample-1")
    cycle2 = bundle("cycle-sample-2")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycle1,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )
        run_autonomous_cycle(
            cycle2,
            database=db,
            provider=SequenceProvider(
                [research_quote_turn("NVDA"), no_trade_turn()]
            ),
            toolbox=QuoteToolbox(quote_price="6.10"),
        )

        outcome = observation_payload(regret_outcome_rows(db)[0])
        assert outcome["sample_size"] == 1


def test_same_value_from_new_cycle_has_distinct_source_identity():
    rejected_cycle = bundle("cycle-source-rejected")
    rejected = AutonomousResearchLoop(
        SequenceProvider([propose_trade_turn("NVDA")]),
        RejectingToolbox(),
    ).run(request(rejected_cycle), rejected_cycle)
    record = runtime.extract_regret_observations(
        rejected,
        rejection_mechanism="BROKER_OR_EXECUTION_FEASIBILITY",
        decision_cycle_id=rejected_cycle.decision_cycle_id,
    )[0]

    def source_hash(cycle_id):
        value = bundle(cycle_id)
        observed = AutonomousResearchLoop(
            SequenceProvider([research_quote_turn("NVDA"), no_trade_turn()]),
            QuoteToolbox(quote_price="6.10"),
        ).run(request(value), value)
        return match_post_outcome_observations(
            [record],
            observed.transcript,
            current_cycle_id=value.decision_cycle_id,
        )[0]["source_event_sha256"]

    assert source_hash("cycle-source-a") != source_hash("cycle-source-b")


def test_same_cycle_same_observation_is_idempotent():
    rejected_cycle = bundle("cycle-idempotent-rejected")
    rejected = AutonomousResearchLoop(
        SequenceProvider([propose_trade_turn("NVDA")]),
        RejectingToolbox(),
    ).run(request(rejected_cycle), rejected_cycle)
    record = runtime.extract_regret_observations(
        rejected,
        rejection_mechanism="BROKER_OR_EXECUTION_FEASIBILITY",
        decision_cycle_id=rejected_cycle.decision_cycle_id,
    )[0]
    observed_cycle = bundle("cycle-idempotent-observed")
    observed = AutonomousResearchLoop(
        SequenceProvider([research_quote_turn("NVDA"), no_trade_turn()]),
        QuoteToolbox(quote_price="6.10"),
    ).run(request(observed_cycle), observed_cycle)

    first = match_post_outcome_observations(
        [record],
        observed.transcript,
        current_cycle_id=observed_cycle.decision_cycle_id,
    )[0]
    replay = match_post_outcome_observations(
        [record],
        observed.transcript,
        current_cycle_id=observed_cycle.decision_cycle_id,
    )[0]

    assert first["source_event_sha256"] == replay["source_event_sha256"]


def test_resolved_regret_does_not_accept_second_outcome(tmp_path):
    cycles = [
        bundle("cycle-resolved-1"),
        bundle("cycle-resolved-2"),
        bundle("cycle-resolved-3"),
    ]
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycles[0],
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )
        for value, price in zip(cycles[1:], ("6.10", "7.20"), strict=True):
            run_autonomous_cycle(
                value,
                database=db,
                provider=SequenceProvider(
                    [research_quote_turn("NVDA"), no_trade_turn()]
                ),
                toolbox=QuoteToolbox(quote_price=price),
            )

        outcomes = [
            observation_payload(row) for row in regret_outcome_rows(db)
        ]
        assert len(outcomes) == 1
        assert outcomes[0]["observed_value"] == "6.10"


class MultiQuoteToolbox:
    """Toolbox returning distinct successive quotes per request id."""

    def __init__(self, prices):
        self.prices = list(prices)
        self.calls = 0

    def manifest(self):
        return [{"tool": item.value} for item in ResearchTool]

    def execute(self, request, bundle):
        price = self.prices[min(self.calls, len(self.prices) - 1)]
        self.calls += 1
        return ResearchResult(
            request_id=request.request_id,
            tool=request.tool,
            success=True,
            data={
                "contract": {
                    "symbol": str(request.arguments.get("symbol", "")).upper()
                },
                "last": price,
            },
        )

    def validate_proposal(self, proposal, bundle):
        return ProposalValidation(passed=True, reason_codes=(), broker_evidence={})


def test_two_distinct_quotes_in_same_later_cycle_produce_one_regret_outcome(
    tmp_path,
):
    cycle1 = bundle("cycle-multi-1")
    cycle2 = bundle("cycle-multi-2")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycle1,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )
        original = observation_payload(regret_rows(db)[0])
        record_id = original["record_id"]
        assert len(regret_outcome_rows(db)) == 0

        run_autonomous_cycle(
            cycle2,
            database=db,
            provider=SequenceProvider(
                [
                    research_quote_turn("NVDA", request_id="rq1"),
                    research_quote_turn("NVDA", request_id="rq2"),
                    no_trade_turn(),
                ]
            ),
            toolbox=MultiQuoteToolbox(["6.10", "7.20"]),
        )

        outcomes = [observation_payload(row) for row in regret_outcome_rows(db)]
        assert len(outcomes) == 1, "PENDING -> FIRST LEGITIMATE OBSERVATION -> RESOLVED"
        outcome = outcomes[0]
        assert outcome["regret_record_id"] == record_id
        # The FIRST legitimate quote in transcript order wins.
        assert outcome["observed_value"] == "6.10"
        assert outcome["sample_size"] == 1
        # The record is resolved: a further cycle cannot re-resolve it.
        run_autonomous_cycle(
            bundle("cycle-multi-3"),
            database=db,
            provider=SequenceProvider(
                [
                    research_quote_turn("NVDA", request_id="rq1"),
                    no_trade_turn(),
                ]
            ),
            toolbox=MultiQuoteToolbox(["9.99"]),
        )
        assert len(regret_outcome_rows(db)) == 1


def test_three_quotes_same_cycle_still_produce_one_outcome(tmp_path):
    cycle1 = bundle("cycle-three-1")
    cycle2 = bundle("cycle-three-2")
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        run_autonomous_cycle(
            cycle1,
            database=db,
            provider=SequenceProvider([propose_trade_turn("NVDA")]),
            toolbox=RejectingToolbox(),
        )

        run_autonomous_cycle(
            cycle2,
            database=db,
            provider=SequenceProvider(
                [
                    research_quote_turn("NVDA", request_id="rq1"),
                    research_quote_turn("NVDA", request_id="rq2"),
                    research_quote_turn("NVDA", request_id="rq3"),
                    no_trade_turn(),
                ]
            ),
            toolbox=MultiQuoteToolbox(["6.10", "7.20", "8.30"]),
        )

        outcomes = [observation_payload(row) for row in regret_outcome_rows(db)]
        assert len(outcomes) == 1
        assert outcomes[0]["observed_value"] == "6.10"
