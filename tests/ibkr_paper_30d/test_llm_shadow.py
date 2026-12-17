"""Tests for the paired deterministic-vs-LLM shadow registry/scoring.

Covers the pre-registered protocol (Protocolo_Validacion_Paper.md s.9):
shadow never sums into real PnL, NO_TRADE scores 0, executable bid/ask
scoring with costs x1/x2, indeterminate instead of fabricated prices,
fail-closed corruption handling, idempotent duplicates, unbalanced arms
and the stage A/B gates.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import pytest

from ibkr_paper_30d.llm_shadow import (
    SHADOW_CATEGORY,
    Arm,
    CostModel,
    DuplicateDecisionError,
    ExecutableQuote,
    ScoreStatus,
    ScoredDecision,
    ShadowDataError,
    ShadowDecision,
    ShadowRegistry,
    Side,
    evaluate_stage_a,
    evaluate_stage_b,
    score_decision,
    summarize_arm,
    summarize_paired,
)

T0 = datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc)


def make_decision(**overrides) -> ShadowDecision:
    payload = {
        "decision_id": "d-1",
        "cycle_id": "cycle-1",
        "arm": Arm.LLM_SHADOW,
        "sleeve": "REGULAR",
        "side": Side.BUY,
        "size": 10.0,
        "timestamp": T0,
        "latency_seconds": 42.0,
        "instrument": "SPY",
        "reference_price": 100.0,
        "tokens_input": 120_000,
        "tokens_output": 2_000,
    }
    payload.update(overrides)
    return ShadowDecision(**payload)


def quote(bid=99.0, ask=101.0, *, instrument="SPY", at=None) -> ExecutableQuote:
    return ExecutableQuote(
        instrument=instrument, bid=bid, ask=ask, timestamp=at or T0 + timedelta(seconds=60)
    )


def exit_quote(bid=109.0, ask=111.0, **kwargs) -> ExecutableQuote:
    return quote(bid, ask, at=T0 + timedelta(days=1), **kwargs)


# ---------------------------------------------------------------------------
# Decision validation (fail-closed)
# ---------------------------------------------------------------------------

class TestDecisionValidation:
    def test_valid_trade_and_no_trade(self):
        assert make_decision().tokens_total == 122_000
        no_trade = make_decision(side=Side.NO_TRADE, size=0, instrument=None,
                                 reference_price=None)
        assert no_trade.side is Side.NO_TRADE

    def test_string_enums_coerced(self):
        decision = make_decision(arm="DETERMINISTIC", side="SELL")
        assert decision.arm is Arm.DETERMINISTIC
        assert decision.side is Side.SELL

    @pytest.mark.parametrize("overrides", [
        {"decision_id": ""},
        {"decision_id": "   "},
        {"cycle_id": None},
        {"sleeve": 7},
        {"arm": "ROBOT"},
        {"side": "HOLD"},
        {"size": -1.0},
        {"size": math.nan},
        {"size": math.inf},
        {"size": True},
        {"size": "10"},
        {"latency_seconds": -0.1},
        {"latency_seconds": math.inf},
        {"latency_seconds": math.nan},
        {"reference_price": 0.0},
        {"reference_price": -5.0},
        {"reference_price": math.nan},
        {"instrument": ""},
        {"tokens_input": -1},
        {"tokens_output": 1.5},
        {"tokens_input": True},
        {"repairs": -1},
        {"accepted": "yes"},
        {"method_family": ""},
    ])
    def test_corrupt_decisions_rejected(self, overrides):
        with pytest.raises(ShadowDataError):
            make_decision(**overrides)

    def test_naive_timestamp_rejected(self):
        with pytest.raises(ShadowDataError):
            make_decision(timestamp=datetime(2026, 12, 17, 15, 0))
        with pytest.raises(ShadowDataError):
            make_decision(timestamp="2026-12-17T15:00:00+00:00")

    def test_trade_requires_size_instrument_reference(self):
        with pytest.raises(ShadowDataError):
            make_decision(size=0)
        with pytest.raises(ShadowDataError):
            make_decision(instrument=None)
        with pytest.raises(ShadowDataError):
            make_decision(reference_price=None)

    def test_no_trade_must_have_zero_size(self):
        with pytest.raises(ShadowDataError):
            make_decision(side=Side.NO_TRADE, size=1.0)

    def test_timeout_cannot_be_accepted(self):
        with pytest.raises(ShadowDataError):
            make_decision(timed_out=True, accepted=True)
        timed_out = make_decision(timed_out=True, accepted=False,
                                  side=Side.NO_TRADE, size=0,
                                  instrument=None, reference_price=None)
        assert not timed_out.survived

    def test_survival_definition(self):
        assert make_decision(repairs=0).survived
        assert make_decision(repairs=1).survived
        assert not make_decision(repairs=2).survived
        assert not make_decision(accepted=False).survived

    def test_extreme_latency_recorded_not_rejected(self):
        decision = make_decision(latency_seconds=86_400.0)
        summary = summarize_arm([decision], [], Arm.LLM_SHADOW)
        assert summary.latency_max_seconds == 86_400.0
        assert summary.latency_p95_seconds == 86_400.0

    def test_dict_round_trip(self):
        decision = make_decision(method_family="COMBO_85_15_TSMOM")
        assert ShadowDecision.from_dict(decision.to_dict()) == decision
        no_trade = make_decision(side=Side.NO_TRADE, size=0, instrument=None,
                                 reference_price=None)
        assert ShadowDecision.from_dict(no_trade.to_dict()) == no_trade
        payload = decision.to_dict()
        payload["timestamp"] = decision.timestamp  # datetime object also accepted
        assert ShadowDecision.from_dict(payload) == decision

    @pytest.mark.parametrize("mutate", [
        lambda p: p.update(extra_field=1),
        lambda p: p.pop("cycle_id"),
        lambda p: p.update(timestamp="not-a-date"),
        lambda p: p.update(timestamp="2026-12-17T15:00:00"),  # naive
        lambda p: p.update(size=-3),
    ])
    def test_from_dict_fail_closed(self, mutate):
        payload = make_decision().to_dict()
        mutate(payload)
        with pytest.raises(ShadowDataError):
            ShadowDecision.from_dict(payload)

    def test_from_dict_rejects_non_mapping(self):
        with pytest.raises(ShadowDataError):
            ShadowDecision.from_dict(["not", "a", "mapping"])  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Quotes and cost model
# ---------------------------------------------------------------------------

class TestQuoteAndCosts:
    @pytest.mark.parametrize("bid,ask", [
        (0.0, 1.0), (-1.0, 1.0), (2.0, 1.0), (math.nan, 1.0), (1.0, math.inf),
    ])
    def test_corrupt_quotes_rejected(self, bid, ask):
        with pytest.raises(ShadowDataError):
            quote(bid, ask)

    def test_locked_market_allowed(self):
        assert quote(100.0, 100.0).bid == 100.0

    def test_quote_naive_timestamp_rejected(self):
        with pytest.raises(ShadowDataError):
            ExecutableQuote("SPY", 1.0, 2.0, datetime(2026, 1, 1))

    def test_commission_minimum_vs_proportional(self):
        model = CostModel(min_commission=1.0, proportional_rate=0.001)
        assert model.commission(100.0) == 1.0          # minimum binds
        assert model.commission(10_000.0) == 10.0      # proportional binds
        assert model.commission(10_000.0, 2.0) == 20.0  # x2 doubles all
        assert model.commission(100.0, 2.0) == 2.0

    @pytest.mark.parametrize("kwargs", [
        {"min_commission": -1.0},
        {"proportional_rate": -0.1},
        {"proportional_rate": 1.0},
        {"min_commission": math.nan},
    ])
    def test_corrupt_cost_model_rejected(self, kwargs):
        with pytest.raises(ShadowDataError):
            CostModel(**kwargs)

    @pytest.mark.parametrize("notional,multiplier", [(-1.0, 1.0), (100.0, 0.0),
                                                     (100.0, -2.0), (math.inf, 1.0)])
    def test_corrupt_commission_inputs_rejected(self, notional, multiplier):
        with pytest.raises(ShadowDataError):
            CostModel().commission(notional, multiplier)


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

class TestScoring:
    def test_buy_crosses_ask_then_bid_with_costs_x1_x2(self):
        # Entry ask 101, exit bid 109, size 10 -> gross 80.
        # Costs: min 1/leg -> 2 at x1, 4 at x2.
        score = score_decision(make_decision(), quote(), exit_quote(), CostModel())
        assert score.status is ScoreStatus.CLOSED
        assert score.entry_price == 101.0
        assert score.exit_price == 109.0
        assert score.gross_pnl == 80.0
        assert score.costs_x1 == 2.0
        assert score.costs_x2 == 4.0
        assert score.net_x1 == 78.0
        assert score.net_x2 == 76.0
        assert score.category == SHADOW_CATEGORY
        assert score.real_pnl_contribution == 0.0

    def test_sell_crosses_bid_then_ask(self):
        decision = make_decision(side=Side.SELL)
        score = score_decision(decision, quote(), exit_quote(89.0, 91.0), CostModel())
        # Entry bid 99, exit ask 91 -> gross 80.
        assert score.entry_price == 99.0
        assert score.exit_price == 91.0
        assert score.net_x1 == 78.0

    def test_proportional_costs_and_spread_can_make_gross_winner_net_loser(self):
        model = CostModel(min_commission=1.0, proportional_rate=0.01)
        score = score_decision(make_decision(), quote(), exit_quote(), model)
        # Notionals 1010 and 1090 -> commissions 10.10 + 10.90 = 21 at x1.
        assert score.costs_x1 == pytest.approx(21.0)
        assert score.costs_x2 == pytest.approx(42.0)
        assert score.net_x1 == pytest.approx(59.0)
        assert score.net_x2 == pytest.approx(38.0)

    def test_no_trade_scores_zero_with_optional_regret(self):
        decision = make_decision(side=Side.NO_TRADE, size=0, instrument=None,
                                 reference_price=None)
        plain = score_decision(decision)
        assert plain.status is ScoreStatus.NO_TRADE
        assert plain.net_x1 == 0.0 and plain.net_x2 == 0.0
        assert plain.costs_x1 == 0.0
        assert plain.regret is None

        missed = score_decision(decision, opportunity_net=50.0)
        assert missed.regret == 50.0
        avoided = score_decision(decision, opportunity_net=-30.0)
        assert avoided.regret == 0.0  # abstaining beat the alternative

    def test_trade_regret_against_reference(self):
        score = score_decision(make_decision(), quote(), exit_quote(),
                               CostModel(), opportunity_net=100.0)
        assert score.regret == pytest.approx(22.0)  # 100 - 78
        better = score_decision(make_decision(), quote(), exit_quote(),
                                CostModel(), opportunity_net=10.0)
        assert better.regret == 0.0

    def test_missing_quotes_are_indeterminate_not_fabricated(self):
        for entry, exit_ in [(None, exit_quote()), (quote(), None), (None, None)]:
            score = score_decision(make_decision(), entry, exit_)
            assert score.status is ScoreStatus.INDETERMINATE
            assert score.net_x1 is None and score.net_x2 is None
            assert score.indeterminate_reason

    def test_rejected_and_timed_out_are_indeterminate(self):
        rejected = score_decision(make_decision(accepted=False), quote(), exit_quote())
        assert rejected.status is ScoreStatus.INDETERMINATE
        timed_out = score_decision(
            make_decision(accepted=False, timed_out=True, side=Side.NO_TRADE,
                          size=0, instrument=None, reference_price=None)
        )
        assert timed_out.status is ScoreStatus.INDETERMINATE

    def test_wrong_instrument_quote_rejected(self):
        with pytest.raises(ShadowDataError):
            score_decision(make_decision(), quote(instrument="QQQ"), exit_quote())
        with pytest.raises(ShadowDataError):
            score_decision(make_decision(), quote(), exit_quote(instrument="BTC"))

    def test_time_travel_rejected(self):
        early = quote(at=T0 - timedelta(seconds=1))
        with pytest.raises(ShadowDataError):
            score_decision(make_decision(), early, exit_quote())
        backwards_exit = quote(at=T0 + timedelta(seconds=30))
        with pytest.raises(ShadowDataError):
            score_decision(make_decision(), quote(), backwards_exit)

    def test_corrupt_scoring_inputs_rejected(self):
        with pytest.raises(ShadowDataError):
            score_decision("not-a-decision")  # type: ignore[arg-type]
        with pytest.raises(ShadowDataError):
            score_decision(make_decision(), "quote", exit_quote())  # type: ignore[arg-type]
        with pytest.raises(ShadowDataError):
            score_decision(make_decision(), quote(), exit_quote(), cost_model="x")  # type: ignore[arg-type]
        with pytest.raises(ShadowDataError):
            score_decision(make_decision(), quote(), exit_quote(),
                           opportunity_net=math.nan)

    def test_scored_decision_invariants(self):
        with pytest.raises(ShadowDataError):
            ScoredDecision("d", "c", Arm.LLM_SHADOW, ScoreStatus.CLOSED,
                           category="REAL")
        with pytest.raises(ShadowDataError):
            ScoredDecision("d", "c", Arm.LLM_SHADOW, ScoreStatus.INDETERMINATE,
                           net_x1=1.0, net_x2=1.0, indeterminate_reason="x")
        with pytest.raises(ShadowDataError):
            ScoredDecision("d", "c", Arm.LLM_SHADOW, ScoreStatus.INDETERMINATE)
        with pytest.raises(ShadowDataError):
            ScoredDecision("d", "c", Arm.LLM_SHADOW, ScoreStatus.CLOSED)
        with pytest.raises(ShadowDataError):
            ScoredDecision("d", "c", Arm.LLM_SHADOW, ScoreStatus.NO_TRADE,
                           net_x1=0.0, net_x2=0.0, regret=-1.0)
        with pytest.raises(ShadowDataError):
            ScoredDecision("d", "c", Arm.LLM_SHADOW, ScoreStatus.CLOSED,
                           net_x1=0.0, net_x2=0.0,
                           indeterminate_reason="contradiction")


# ---------------------------------------------------------------------------
# Registry: duplicates idempotent or rejected, never rewritten
# ---------------------------------------------------------------------------

class TestRegistry:
    def test_register_and_identical_duplicate_idempotent(self):
        registry = ShadowRegistry()
        decision = make_decision()
        first = registry.register(decision)
        again = registry.register(make_decision())
        assert first.created and not again.created
        assert len(registry) == 1
        assert registry.decision("d-1") == decision
        assert registry.decisions == (decision,)

    def test_conflicting_duplicate_rejected(self):
        registry = ShadowRegistry()
        registry.register(make_decision())
        with pytest.raises(DuplicateDecisionError):
            registry.register(make_decision(size=11.0))
        with pytest.raises(DuplicateDecisionError):
            registry.register(make_decision(arm=Arm.DETERMINISTIC))
        assert len(registry) == 1

    def test_score_recording_rules(self):
        registry = ShadowRegistry()
        decision = make_decision()
        score = score_decision(decision, quote(), exit_quote())
        with pytest.raises(ShadowDataError):
            registry.record_score(score)  # decision not registered yet
        registry.register(decision)
        assert registry.record_score(score).created
        assert not registry.record_score(
            score_decision(decision, quote(), exit_quote())).created
        conflicting = score_decision(decision, quote(), exit_quote(119.0, 121.0))
        with pytest.raises(DuplicateDecisionError):
            registry.record_score(conflicting)
        assert registry.score("d-1") == score
        assert registry.scores == (score,)
        assert registry.score("unknown") is None

    def test_score_cycle_arm_mismatch_rejected(self):
        registry = ShadowRegistry()
        registry.register(make_decision())
        wrong = ScoredDecision("d-1", "other-cycle", Arm.LLM_SHADOW,
                               ScoreStatus.NO_TRADE, net_x1=0.0, net_x2=0.0)
        with pytest.raises(ShadowDataError):
            registry.record_score(wrong)

    def test_registry_rejects_foreign_types_and_unknown_ids(self):
        registry = ShadowRegistry()
        with pytest.raises(ShadowDataError):
            registry.register({"decision_id": "x"})  # type: ignore[arg-type]
        with pytest.raises(ShadowDataError):
            registry.record_score("score")  # type: ignore[arg-type]
        with pytest.raises(ShadowDataError):
            registry.decision("nope")

    def test_multiple_decisions_per_cycle_and_arm_allowed(self):
        registry = ShadowRegistry()
        registry.register(make_decision(decision_id="a", instrument="SPY"))
        registry.register(make_decision(decision_id="b", instrument="QQQ"))
        assert len(registry) == 2


# ---------------------------------------------------------------------------
# Aggregates
# ---------------------------------------------------------------------------

def scored_pair(decision, entry=None, exit_=None, **kwargs):
    return decision, score_decision(decision, entry or quote(),
                                    exit_ or exit_quote(), CostModel(), **kwargs)


class TestAggregates:
    def test_empty_arm_rates_are_none_not_fabricated(self):
        summary = summarize_arm([], [], Arm.LLM_SHADOW)
        assert summary.n_decisions == 0
        assert summary.survival_rate is None
        assert summary.timeout_rate is None
        assert summary.win_rate is None
        assert summary.expectancy_per_closed_x1 is None
        assert summary.tokens_per_accepted_decision is None
        assert summary.total_net_x1 == 0.0
        assert summary.real_pnl_contribution == 0.0
        assert summary.category == SHADOW_CATEGORY

    def test_arm_summary_counts_expectancy_win_rate_tokens(self):
        win_d, win_s = scored_pair(make_decision(decision_id="win"))
        lose_d = make_decision(decision_id="lose", cycle_id="cycle-2")
        lose_s = score_decision(lose_d, quote(), exit_quote(89.0, 91.0), CostModel())
        flat_d = make_decision(decision_id="flat", cycle_id="cycle-3",
                               side=Side.NO_TRADE, size=0, instrument=None,
                               reference_price=None, tokens_input=10,
                               tokens_output=0)
        flat_s = score_decision(flat_d, opportunity_net=25.0)
        dead_d = make_decision(decision_id="dead", cycle_id="cycle-4",
                               accepted=False, timed_out=True, side=Side.NO_TRADE,
                               size=0, instrument=None, reference_price=None,
                               tokens_input=999, tokens_output=1)
        dead_s = score_decision(dead_d)

        summary = summarize_arm(
            [win_d, lose_d, flat_d, dead_d],
            [win_s, lose_s, flat_s, dead_s],
            Arm.LLM_SHADOW,
        )
        assert summary.n_decisions == 4
        assert summary.n_cycles == 4
        assert summary.n_accepted == 3
        assert summary.n_survived == 3
        assert summary.n_timed_out == 1
        assert summary.survival_rate == pytest.approx(0.75)
        assert summary.timeout_rate == pytest.approx(0.25)
        assert summary.n_closed == 2
        assert summary.n_no_trade == 1
        assert summary.n_indeterminate == 1
        assert summary.n_unscored == 0
        assert summary.indeterminate_rate == pytest.approx(0.25)
        # win net 78, lose gross (89-101)*10=-120 -> net -122; NO_TRADE 0.
        assert summary.total_net_x1 == pytest.approx(-44.0)
        assert summary.expectancy_per_closed_x1 == pytest.approx(-22.0)
        assert summary.expectancy_per_scored_decision_x1 == pytest.approx(-44.0 / 3)
        assert summary.win_rate == pytest.approx(0.5)
        assert summary.total_tokens == 122_000 * 2 + 10 + 1_000
        assert summary.tokens_per_accepted_decision == pytest.approx(
            summary.total_tokens / 3)
        assert summary.total_regret == pytest.approx(25.0)

    def test_unscored_and_other_arm_excluded(self):
        llm = make_decision(decision_id="llm")
        det = make_decision(decision_id="det", arm=Arm.DETERMINISTIC,
                            tokens_input=0, tokens_output=0, latency_seconds=0.5)
        summary = summarize_arm([llm, det], [], Arm.LLM_SHADOW)
        assert summary.n_decisions == 1
        assert summary.n_unscored == 1
        assert summary.indeterminate_rate is None

    def test_latency_percentiles(self):
        decisions = [
            make_decision(decision_id=f"d-{i}", cycle_id=f"c-{i}",
                          latency_seconds=float(i))
            for i in range(101)
        ]
        summary = summarize_arm(decisions, [], Arm.LLM_SHADOW)
        assert summary.latency_p50_seconds == pytest.approx(50.0)
        assert summary.latency_p95_seconds == pytest.approx(95.0)
        assert summary.latency_mean_seconds == pytest.approx(50.0)

    def test_identical_duplicates_collapse_conflicting_raise(self):
        decision = make_decision()
        score = score_decision(decision, quote(), exit_quote())
        summary = summarize_arm([decision, decision], [score, score], Arm.LLM_SHADOW)
        assert summary.n_decisions == 1 and summary.n_closed == 1
        with pytest.raises(DuplicateDecisionError):
            summarize_arm([decision, make_decision(size=3.0)], [], Arm.LLM_SHADOW)
        other_score = score_decision(decision, quote(), exit_quote(119.0, 121.0))
        with pytest.raises(DuplicateDecisionError):
            summarize_arm([decision], [score, other_score], Arm.LLM_SHADOW)

    def test_orphan_or_mismatched_scores_raise(self):
        decision = make_decision()
        orphan = ScoredDecision("ghost", "cycle-1", Arm.LLM_SHADOW,
                                ScoreStatus.NO_TRADE, net_x1=0.0, net_x2=0.0)
        with pytest.raises(ShadowDataError):
            summarize_arm([decision], [orphan], Arm.LLM_SHADOW)
        mismatched = ScoredDecision("d-1", "cycle-1", Arm.DETERMINISTIC,
                                    ScoreStatus.NO_TRADE, net_x1=0.0, net_x2=0.0)
        with pytest.raises(ShadowDataError):
            summarize_arm([decision], [mismatched], Arm.LLM_SHADOW)
        with pytest.raises(ShadowDataError):
            summarize_arm(["junk"], [], Arm.LLM_SHADOW)  # type: ignore[list-item]
        with pytest.raises(ShadowDataError):
            summarize_arm([], ["junk"], Arm.LLM_SHADOW)  # type: ignore[list-item]

    def test_paired_value_added_and_unbalanced_arms(self):
        decisions, scores = [], []
        # Cycle 1: both arms closed. LLM net 78, deterministic NO_TRADE 0.
        d, s = scored_pair(make_decision(decision_id="llm-1", cycle_id="c1"))
        decisions.append(d); scores.append(s)
        det_flat = make_decision(decision_id="det-1", cycle_id="c1",
                                 arm=Arm.DETERMINISTIC, side=Side.NO_TRADE,
                                 size=0, instrument=None, reference_price=None,
                                 tokens_input=0, tokens_output=0)
        decisions.append(det_flat); scores.append(score_decision(det_flat))
        # Cycle 2: LLM only (unbalanced) -- must not enter value added.
        d, s = scored_pair(make_decision(decision_id="llm-2", cycle_id="c2"))
        decisions.append(d); scores.append(s)
        # Cycle 3: deterministic closed, LLM indeterminate -- unpaired.
        d, s = scored_pair(make_decision(decision_id="det-3", cycle_id="c3",
                                         arm=Arm.DETERMINISTIC,
                                         tokens_input=0, tokens_output=0))
        decisions.append(d); scores.append(s)
        llm_dead = make_decision(decision_id="llm-3", cycle_id="c3",
                                 accepted=False)
        decisions.append(llm_dead); scores.append(score_decision(llm_dead))

        paired = summarize_paired(decisions, scores)
        assert paired.n_paired_cycles == 1
        assert paired.n_unpaired_cycles == 2
        assert paired.value_added_per_paired_cycle_x1 == pytest.approx(78.0)
        assert paired.value_added_per_paired_cycle_x2 == pytest.approx(76.0)
        assert paired.llm_shadow.n_closed == 2
        assert paired.deterministic.n_closed == 1
        assert paired.real_pnl_contribution == 0.0

    def test_paired_with_no_overlap(self):
        d, s = scored_pair(make_decision())
        paired = summarize_paired([d], [s])
        assert paired.n_paired_cycles == 0
        assert paired.value_added_per_paired_cycle_x1 is None


# ---------------------------------------------------------------------------
# Stage gates
# ---------------------------------------------------------------------------

def llm_block(n_cycles, *, timeouts=0, rejected=0, repairs=0):
    decisions = []
    for i in range(n_cycles):
        overrides = {"decision_id": f"llm-{i}", "cycle_id": f"cycle-{i}",
                     "repairs": repairs}
        if i < timeouts:
            overrides.update(accepted=False, timed_out=True, side=Side.NO_TRADE,
                             size=0, instrument=None, reference_price=None)
        elif i < timeouts + rejected:
            overrides.update(accepted=False)
        decisions.append(make_decision(**overrides))
    return decisions


class TestStageA:
    def test_passes_at_pre_registered_thresholds(self):
        # 100 cycles, 5 timeouts (5%), 5 more rejected -> survival 90%.
        result = evaluate_stage_a(llm_block(100, timeouts=5, rejected=5))
        assert result.passed, result.reasons
        assert result.n_cycles == 100
        assert result.survival_rate == pytest.approx(0.90)
        assert result.timeout_rate == pytest.approx(0.05)

    def test_fails_short_block(self):
        result = evaluate_stage_a(llm_block(99))
        assert not result.passed
        assert any("cycles" in reason for reason in result.reasons)

    def test_fails_survival_and_timeouts(self):
        result = evaluate_stage_a(llm_block(100, timeouts=6, rejected=6))
        assert not result.passed
        assert any("survival" in reason for reason in result.reasons)
        assert any("timeout" in reason for reason in result.reasons)

    def test_repairs_over_one_count_against_survival(self):
        result = evaluate_stage_a(llm_block(100, repairs=2))
        assert not result.passed
        assert result.survival_rate == 0.0

    def test_empty_and_deterministic_only_fail_closed(self):
        assert not evaluate_stage_a([]).passed
        det_only = [make_decision(decision_id=f"det-{i}", cycle_id=f"c-{i}",
                                  arm=Arm.DETERMINISTIC) for i in range(150)]
        result = evaluate_stage_a(det_only)
        assert not result.passed
        assert result.n_cycles == 0
        assert result.survival_rate is None

    def test_duplicate_cycles_do_not_inflate_count(self):
        decisions = llm_block(50) + [
            make_decision(decision_id=f"extra-{i}", cycle_id=f"cycle-{i}")
            for i in range(50)
        ]
        result = evaluate_stage_a(decisions)
        assert result.n_cycles == 50
        assert not result.passed

    @pytest.mark.parametrize("kwargs", [
        {"min_cycles": 0}, {"min_cycles": 1.5}, {"min_survival_rate": 1.1},
        {"max_timeout_rate": -0.1}, {"min_survival_rate": math.nan},
    ])
    def test_corrupt_thresholds_rejected(self, kwargs):
        with pytest.raises(ShadowDataError):
            evaluate_stage_a([], **kwargs)


def closed_block(arm, n_closed, *, prefix, n_no_trade=0):
    decisions, scores = [], []
    for i in range(n_closed):
        decision = make_decision(
            decision_id=f"{prefix}-{i}", cycle_id=f"{prefix}-cycle-{i}", arm=arm,
            tokens_input=0 if arm is Arm.DETERMINISTIC else 1000,
            tokens_output=0,
        )
        decisions.append(decision)
        scores.append(score_decision(decision, quote(), exit_quote(), CostModel()))
    for i in range(n_no_trade):
        decision = make_decision(
            decision_id=f"{prefix}-flat-{i}", cycle_id=f"{prefix}-flat-{i}",
            arm=arm, side=Side.NO_TRADE, size=0, instrument=None,
            reference_price=None, tokens_input=0, tokens_output=0,
        )
        decisions.append(decision)
        scores.append(score_decision(decision))
    return decisions, scores


class TestStageB:
    def test_passes_with_sixty_closed_per_arm(self):
        det_d, det_s = closed_block(Arm.DETERMINISTIC, 60, prefix="det")
        llm_d, llm_s = closed_block(Arm.LLM_SHADOW, 60, prefix="llm")
        result = evaluate_stage_b(det_d + llm_d, det_s + llm_s)
        assert result.passed, result.reasons
        assert result.closed_deterministic == 60
        assert result.closed_llm_shadow == 60

    def test_no_trade_does_not_count_as_closed(self):
        det_d, det_s = closed_block(Arm.DETERMINISTIC, 60, prefix="det")
        llm_d, llm_s = closed_block(Arm.LLM_SHADOW, 59, prefix="llm",
                                    n_no_trade=50)
        result = evaluate_stage_b(det_d + llm_d, det_s + llm_s)
        assert not result.passed
        assert result.closed_llm_shadow == 59

    def test_unbalanced_arms_fail(self):
        det_d, det_s = closed_block(Arm.DETERMINISTIC, 200, prefix="det")
        result = evaluate_stage_b(det_d, det_s)
        assert not result.passed
        assert result.closed_llm_shadow == 0

    def test_corrupt_threshold_rejected(self):
        with pytest.raises(ShadowDataError):
            evaluate_stage_b([], [], min_closed_per_arm=0)


# ---------------------------------------------------------------------------
# Integration: registry -> scoring -> paired summary -> stage gates
# ---------------------------------------------------------------------------

class TestIntegration:
    def test_full_shadow_block(self):
        registry = ShadowRegistry()
        # 100 paired cycles; LLM trades (and wins) in 60, abstains in 40;
        # deterministic abstains throughout. 5 LLM timeouts replace trades.
        for i in range(100):
            det = make_decision(
                decision_id=f"det-{i}", cycle_id=f"cycle-{i}",
                arm=Arm.DETERMINISTIC, side=Side.NO_TRADE, size=0,
                instrument=None, reference_price=None,
                tokens_input=0, tokens_output=0, latency_seconds=0.4,
            )
            registry.register(det)
            registry.record_score(score_decision(det))
            if i < 5:
                llm = make_decision(
                    decision_id=f"llm-{i}", cycle_id=f"cycle-{i}",
                    accepted=False, timed_out=True, side=Side.NO_TRADE, size=0,
                    instrument=None, reference_price=None,
                    latency_seconds=1800.0,
                )
                registry.register(llm)
                registry.record_score(score_decision(llm))
            elif i < 65:
                llm = make_decision(decision_id=f"llm-{i}", cycle_id=f"cycle-{i}")
                registry.register(llm)
                registry.record_score(
                    score_decision(llm, quote(), exit_quote(), CostModel()))
            else:
                llm = make_decision(
                    decision_id=f"llm-{i}", cycle_id=f"cycle-{i}",
                    side=Side.NO_TRADE, size=0, instrument=None,
                    reference_price=None,
                )
                registry.register(llm)
                registry.record_score(score_decision(llm, opportunity_net=10.0))

        # Idempotent replay of the whole block changes nothing.
        for decision in registry.decisions:
            assert not registry.register(decision).created

        paired = summarize_paired(registry.decisions, registry.scores)
        assert paired.llm_shadow.n_closed == 60
        assert paired.llm_shadow.n_no_trade == 35
        assert paired.llm_shadow.n_indeterminate == 5
        assert paired.llm_shadow.expectancy_per_closed_x1 == pytest.approx(78.0)
        assert paired.llm_shadow.win_rate == 1.0
        assert paired.llm_shadow.tokens_per_accepted_decision == pytest.approx(
            paired.llm_shadow.total_tokens / 95)
        assert paired.deterministic.n_no_trade == 100
        assert paired.n_paired_cycles == 95  # timeout cycles unpaired
        assert paired.value_added_per_paired_cycle_x1 == pytest.approx(
            60 * 78.0 / 95)
        assert paired.real_pnl_contribution == 0.0

        stage_a = evaluate_stage_a(registry.decisions)
        assert stage_a.passed, stage_a.reasons  # 95% survival, 5% timeouts
        stage_b = evaluate_stage_b(registry.decisions, registry.scores)
        # Deterministic arm closed 0 trades: sample gate correctly fails
        # even though the LLM arm reached 60.
        assert not stage_b.passed
        assert stage_b.closed_llm_shadow == 60
        assert stage_b.closed_deterministic == 0
