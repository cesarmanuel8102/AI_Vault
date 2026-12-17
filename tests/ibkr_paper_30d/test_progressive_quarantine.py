from __future__ import annotations

from decimal import Decimal

import pytest

from ibkr_paper_30d.progressive_quarantine import (
    ProgressiveQuarantineConfig,
    QuarantineStatus,
    audit_trail,
    evaluate_family,
    evaluate_prefixes,
    scaled_notional,
)

FAST = ProgressiveQuarantineConfig(bootstrap_iterations=400)
D = Decimal


def test_no_evidence_below_minimum_never_penalizes():
    # The old binary rule quarantined at n=5 with net < 0; here n<10 is
    # explicitly "no evidence" and the factor stays at 1.
    for series in ([], [D(-500)], [D(-100)] * 5, [D(-100)] * 9):
        decision = evaluate_family("FAM", series, config=FAST)
        assert decision.size_factor == D(1)
        assert decision.status is QuarantineStatus.INSUFFICIENT_EVIDENCE
        assert decision.probability_expectancy_positive is None
        assert decision.interval_low_usd is None
        assert not decision.evidence_sufficient
        assert not decision.stopped


def test_positive_expectancy_high_variance_never_blocked():
    # Mean +7/lot but one -200 loss per ten lots: exactly the family the
    # n=5 binary cut could quarantine by noise.  It must never reach 0,
    # and in fact never even reach the floor, at any close, in either
    # ordering of the same lots.
    for block in ([D(30)] * 9 + [D(-200)], [D(-200)] + [D(30)] * 9):
        decisions = evaluate_prefixes("FAM", block * 6, config=FAST)
        assert all(d.size_factor > D("0.25") for d in decisions)
        assert all(not d.stopped for d in decisions)
        assert decisions[-1].cumulative_net_pnl_usd == D(420)


def test_sustained_negative_expectancy_falls_to_floor_not_zero():
    decisions = evaluate_prefixes("FAM", [D(-10), D(2)] * 20, config=FAST)
    assert decisions[9].size_factor == D("0.25")
    assert decisions[-1].size_factor == D("0.25")
    assert decisions[-1].probability_expectancy_positive < 0.05
    assert all(d.size_factor >= D("0.25") for d in decisions)


def test_factor_is_clamped_probability_with_interval():
    decision = evaluate_family("FAM", [D(20), D(-25)] * 10, config=FAST)
    assert decision.evidence_sufficient
    assert D("0.25") <= decision.size_factor <= D(1)
    assert decision.interval_low_usd < decision.mean_net_pnl_usd
    assert decision.interval_high_usd > decision.mean_net_pnl_usd
    assert decision.closed_lots == 20
    assert decision.cumulative_net_pnl_usd == D(-50)


def test_constant_series_probability_is_exact():
    positive = evaluate_family("FAM", [D(5)] * 12, config=FAST)
    assert positive.probability_expectancy_positive == 1.0
    assert positive.size_factor == D(1)
    assert positive.interval_low_usd == positive.interval_high_usd == D(5)
    negative = evaluate_family("FAM", [D(-5)] * 12, config=FAST)
    assert negative.probability_expectancy_positive == 0.0
    assert negative.size_factor == D("0.25")


def test_reevaluation_recovers_without_manual_unquarantine():
    series = [D(-20)] * 15 + [D(30)] * 30
    decisions = evaluate_prefixes("FAM", series, config=FAST)
    assert decisions[14].size_factor == D("0.25")
    assert decisions[-1].size_factor == D(1)
    # Recovery is automatic (no manual un-quarantine); small bootstrap
    # wiggles between adjacent closes are acceptable, the trend is not.
    assert decisions[24].size_factor > decisions[14].size_factor
    assert decisions[-1].size_factor > decisions[24].size_factor


def test_hard_stop_on_cumulative_loss_even_without_evidence():
    config = ProgressiveQuarantineConfig(
        bootstrap_iterations=400, hard_loss_threshold_usd=D(300)
    )
    decision = evaluate_family("FAM", [D(-100)] * 3, config=config)
    assert decision.size_factor == D(0)
    assert decision.status is QuarantineStatus.HARD_STOP_LOSS
    assert decision.stopped
    # Just above the threshold there is no stop.
    above = evaluate_family("FAM", [D(-100), D(-100), D("-99.99")], config=config)
    assert above.size_factor == D(1)
    # Without a configured threshold, statistics alone never stop a family.
    no_threshold = evaluate_family("FAM", [D(-10000)] * 20, config=FAST)
    assert no_threshold.size_factor == D("0.25")


def test_hard_stop_on_explicit_invalidation():
    decision = evaluate_family(
        "FAM",
        [D(50)] * 20,
        config=FAST,
        invalidated=True,
        invalidation_reason="fiche withdrawn",
    )
    assert decision.size_factor == D(0)
    assert decision.status is QuarantineStatus.HARD_STOP_INVALIDATED
    assert "fiche withdrawn" in decision.reason
    decisions = evaluate_prefixes(
        "FAM", [D(10)] * 15, config=FAST, invalidated_from_close=12
    )
    assert decisions[10].size_factor == D(1)
    assert decisions[11].size_factor == D(0)
    with pytest.raises(ValueError):
        evaluate_prefixes("FAM", [D(1)], config=FAST, invalidated_from_close=0)


def test_audit_trail_records_each_change_with_n_interval_and_factor():
    series = [D(-20)] * 15 + [D(30)] * 30
    trail = audit_trail("FAM", series, config=FAST)
    assert trail[0].closed_lots == 1
    assert trail[0].previous_size_factor is None
    assert trail[0].size_factor == "1"
    # Every record after the first is a genuine change, chained to the last.
    for previous, record in zip(trail, trail[1:]):
        assert record.previous_size_factor == previous.size_factor
        assert record.size_factor != previous.size_factor or (
            record.status != previous.status
        )
    evidence_records = [r for r in trail if r.interval_low_usd is not None]
    assert evidence_records
    for record in evidence_records:
        assert record.probability_expectancy_positive is not None
        assert D(record.interval_low_usd) <= D(record.interval_high_usd)
    assert trail[-1].size_factor == "1"
    assert trail[-1].as_dict()["family_id"] == "FAM"


def test_audit_trail_includes_hard_stop_transition():
    config = ProgressiveQuarantineConfig(
        bootstrap_iterations=400, hard_loss_threshold_usd=D(250)
    )
    trail = audit_trail("FAM", [D(-100)] * 5, config=config)
    assert trail[-1].status == QuarantineStatus.HARD_STOP_LOSS.value
    assert trail[-1].size_factor == "0"
    assert trail[-1].closed_lots == 3


def test_deterministic_replay_after_restart():
    series = [D(30)] * 9 + [D(-200)] + [D(10), D(-40)] * 5
    first = evaluate_family("FAM", series, config=FAST)
    second = evaluate_family("FAM", list(series), config=FAST)
    assert first == second
    assert audit_trail("FAM", series, config=FAST) == audit_trail(
        "FAM", series, config=FAST
    )


def test_scaled_notional_uses_exact_decimal_factor():
    decision = evaluate_family("FAM", [D(-5)] * 12, config=FAST)
    assert scaled_notional(D(10000), decision) == D("2500.00")
    stopped = evaluate_family("FAM", [D(1)], config=FAST, invalidated=True)
    assert scaled_notional(D(10000), stopped) == D(0)
    with pytest.raises(ValueError):
        scaled_notional(D(-1), decision)
    with pytest.raises(ValueError):
        scaled_notional(1.5, decision)  # floats are not exact money


@pytest.mark.parametrize(
    "series",
    [
        [D("NaN")],
        [D("Infinity")] * 12,
        [1.5] * 12,
        [True] * 12,
        ["not-a-number"],
        "not-a-series",
    ],
)
def test_corrupt_series_rejected(series):
    with pytest.raises(ValueError):
        evaluate_family("FAM", series, config=FAST)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"minimum_evidence": 0},
        {"minimum_evidence": True},
        {"floor": D(0)},  # statistics must never fully block
        {"floor": D("1.5")},
        {"hard_loss_threshold_usd": D(0)},
        {"hard_loss_threshold_usd": D(-100)},
        {"bootstrap_iterations": 10},
        {"interval_level": D(1)},
        {"interval_level": D(0)},
    ],
)
def test_invalid_config_rejected(kwargs):
    with pytest.raises(ValueError):
        ProgressiveQuarantineConfig(**kwargs)


def test_empty_family_id_rejected_and_int_str_inputs_accepted():
    with pytest.raises(ValueError):
        evaluate_family("  ", [D(1)], config=FAST)
    decision = evaluate_family("FAM", [10, "-2.50"] * 6, config=FAST)
    assert decision.cumulative_net_pnl_usd == D("45.00")
    assert decision.mean_net_pnl_usd == D("3.75")


def test_custom_floor_and_minimum_evidence():
    config = ProgressiveQuarantineConfig(
        minimum_evidence=5, floor=D("0.5"), bootstrap_iterations=400
    )
    assert evaluate_family("FAM", [D(-9)] * 4, config=config).size_factor == D(1)
    assert evaluate_family("FAM", [D(-9)] * 5, config=config).size_factor == D("0.5")
