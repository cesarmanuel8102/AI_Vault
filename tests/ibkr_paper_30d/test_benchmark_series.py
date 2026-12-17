from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from ibkr_paper_30d.benchmark_series import (
    MISSING_BENCHMARK_PRICE,
    PARTIAL_MISSING_PRICES,
    BenchmarkConflictError,
    BenchmarkError,
    BenchmarkStore,
    compute_benchmark_gap,
    gaps_for_sleeve,
    rebuild_store,
)

D = date
NOW = datetime(2026, 12, 17, 21, 0, tzinfo=timezone.utc)


def store_with(rows) -> BenchmarkStore:
    store = BenchmarkStore()
    for symbol, day, price in rows:
        store.append(symbol, day, price, "test-source", NOW)
    return store


def test_append_hash_chain_and_idempotent_duplicate() -> None:
    store = BenchmarkStore()
    first = store.append("SPY", D(2026, 12, 15), "600.10", "yahoo", NOW)
    second = store.append("BTC", D(2026, 12, 15), Decimal("90000"), "paxos", NOW)
    assert first.price == Decimal("600.10")
    assert second.previous_hash == first.record_hash
    assert len(first.record_hash) == 64
    again = store.append("SPY", D(2026, 12, 15), Decimal("600.10"), "yahoo", NOW)
    assert again is first
    assert len(store.records()) == 2
    assert store.verify_chain()
    assert store.price_on("SPY", D(2026, 12, 15)) == Decimal("600.10")
    assert store.price_on("SPY", D(2026, 12, 16)) is None  # ausente, no interpolado
    assert store.dates("SPY") == (D(2026, 12, 15),)
    assert first.to_dict()["price"] == "600.10"


@pytest.mark.parametrize(
    "symbol,price,source",
    [
        ("SPY", "601", "yahoo"),  # precio conflictivo
        ("SPY", "600.10", "otra-fuente"),  # fuente conflictiva
    ],
)
def test_conflicting_duplicate_rejected(symbol, price, source) -> None:
    store = store_with([("SPY", D(2026, 12, 15), "600.10")])
    # La fuente registrada por store_with es test-source; ajustar el caso 1.
    with pytest.raises(BenchmarkConflictError):
        store.append(symbol, D(2026, 12, 15), price, source, NOW)


@pytest.mark.parametrize(
    "symbol,day,price,source",
    [
        ("QQQ", D(2026, 12, 15), "100", "x"),  # símbolo no congelado
        ("SPY", D(2026, 12, 15), "0", "x"),
        ("SPY", D(2026, 12, 15), "-1", "x"),
        ("SPY", D(2026, 12, 15), "NaN", "x"),
        ("SPY", D(2026, 12, 15), "Infinity", "x"),
        ("SPY", D(2026, 12, 15), True, "x"),
        ("SPY", D(2026, 12, 15), "abc", "x"),
        ("SPY", D(2026, 12, 15), "100", ""),
        ("SPY", D(2026, 12, 15), "100", "   "),
        ("SPY", datetime(2026, 12, 15, tzinfo=timezone.utc), "100", "x"),
        ("SPY", "2026-12-15", "100", "x"),
    ],
)
def test_invalid_append_rejected(symbol, day, price, source) -> None:
    with pytest.raises(BenchmarkError):
        BenchmarkStore().append(symbol, day, price, source, NOW)


def test_naive_recorded_at_rejected_and_aware_converted() -> None:
    store = BenchmarkStore()
    with pytest.raises(BenchmarkError):
        store.append("SPY", D(2026, 12, 15), "100", "x", datetime(2026, 12, 15))
    record = store.append(
        "SPY",
        D(2026, 12, 15),
        "100",
        "x",
        datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc),
    )
    assert record.recorded_at_utc.tzinfo == timezone.utc


def test_simple_return_and_missing() -> None:
    store = store_with(
        [("SPY", D(2026, 1, 30), "100"), ("SPY", D(2026, 2, 27), "110")]
    )
    assert store.simple_return("SPY", D(2026, 1, 30), D(2026, 2, 27)) == Decimal("0.1")
    assert store.simple_return("SPY", D(2026, 1, 30), D(2026, 3, 31)) is None
    assert store.record_on("BTC", D(2026, 1, 30)) is None


def test_gap_regular_spy_and_cash() -> None:
    store = store_with(
        [
            ("SPY", D(2026, 1, 30), "100"),
            ("SPY", D(2026, 2, 27), "110"),  # +10 %
            ("SPY", D(2026, 3, 31), "99"),  # -10 %
        ]
    )
    returns = {D(2026, 2, 27): Decimal("0.05"), D(2026, 3, 31): Decimal("0.02")}
    gap = compute_benchmark_gap(store, "REGULAR", "SPY", D(2026, 1, 30), returns)
    assert gap.status == "OK"
    assert gap.periods[0].benchmark_return == Decimal("0.1")
    assert gap.periods[0].gap == Decimal("-0.05")
    assert gap.periods[0].regret == Decimal("0.05")
    assert gap.cumulative_portfolio_return == Decimal("1.05") * Decimal("1.02") - 1
    assert gap.cumulative_benchmark_return == Decimal("1.1") * Decimal("0.9") - 1
    assert gap.cumulative_gap == (
        gap.cumulative_portfolio_return - gap.cumulative_benchmark_return
    )
    assert gap.cumulative_regret == -gap.cumulative_gap

    cash = compute_benchmark_gap(store, "REGULAR", "CASH", D(2026, 1, 30), returns)
    assert all(period.benchmark_return == 0 for period in cash.periods)
    assert cash.cumulative_benchmark_return == 0
    assert cash.cumulative_gap == cash.cumulative_portfolio_return


def test_gap_continuous_btc() -> None:
    store = store_with(
        [("BTC", D(2026, 1, 31), "100"), ("BTC", D(2026, 2, 28), "80")]
    )
    gap = compute_benchmark_gap(
        store, "CONTINUOUS", "BTC", D(2026, 1, 31), {D(2026, 2, 28): "0"}
    )
    assert gap.periods[0].benchmark_return == Decimal("-0.2")
    assert gap.periods[0].gap == Decimal("0.2")


def test_missing_price_period_absent_never_zero_and_partial_cumulative() -> None:
    store = store_with(
        [
            ("SPY", D(2026, 1, 30), "100"),
            ("SPY", D(2026, 2, 27), "110"),
            # falta 2026-03-31
            ("SPY", D(2026, 4, 30), "121"),
        ]
    )
    returns = {
        D(2026, 2, 27): Decimal("0.05"),
        D(2026, 3, 31): Decimal("0.01"),
        D(2026, 4, 30): Decimal("0.01"),
    }
    gap = compute_benchmark_gap(store, "REGULAR", "SPY", D(2026, 1, 30), returns)
    missing_period = gap.periods[1]
    assert missing_period.status == MISSING_BENCHMARK_PRICE
    assert missing_period.benchmark_return is None
    assert missing_period.gap is None and missing_period.regret is None
    assert ("SPY", D(2026, 3, 31)) in missing_period.missing
    # El periodo siguiente también carece de precio inicial (31-mar).
    assert gap.periods[2].status == MISSING_BENCHMARK_PRICE
    assert gap.status == PARTIAL_MISSING_PRICES
    # Acumulado solo sobre el periodo completo, declarado parcial.
    assert gap.cumulative_portfolio_return == Decimal("0.05")
    assert gap.cumulative_benchmark_return == Decimal("0.1")


def test_all_missing_and_empty_returns() -> None:
    store = BenchmarkStore()
    gap = compute_benchmark_gap(
        store, "REGULAR", "SPY", D(2026, 1, 30), {D(2026, 2, 27): "0.01"}
    )
    assert gap.cumulative_gap is None
    assert gap.status == PARTIAL_MISSING_PRICES
    assert set(gap.periods[0].missing) == {
        ("SPY", D(2026, 1, 30)),
        ("SPY", D(2026, 2, 27)),
    }
    empty = compute_benchmark_gap(store, "REGULAR", "SPY", D(2026, 1, 30), {})
    assert empty.periods == () and empty.cumulative_gap is None
    assert empty.status == "OK"


def test_combined_85_15_monthly_accounting_rebalance() -> None:
    store = store_with(
        [
            ("SPY", D(2026, 1, 31), "100"),
            ("BTC", D(2026, 1, 31), "100"),
            ("SPY", D(2026, 2, 15), "110"),  # +10 %
            ("BTC", D(2026, 2, 15), "90"),  # -10 %
            ("SPY", D(2026, 2, 28), "121"),  # +10 %
            ("BTC", D(2026, 2, 28), "99"),  # +10 %
            ("SPY", D(2026, 3, 15), "121"),  # 0 %
            ("BTC", D(2026, 3, 15), "118.8"),  # +20 %
        ]
    )
    returns = {
        D(2026, 2, 15): Decimal(0),
        D(2026, 2, 28): Decimal(0),
        D(2026, 3, 15): Decimal(0),
    }
    gap = compute_benchmark_gap(
        store, "COMBINED", "SPY_BTC_85_15", D(2026, 1, 31), returns
    )
    # Feb-15: 0.85*10% + 0.15*(-10%) = 7%. Feb-28: ambas +10% -> 10%
    # (pesos derivados dentro del mes). Mar-15: rebalanceo a 85/15 al
    # cambiar de mes -> 0.85*0% + 0.15*20% = 3% (sin rebalanceo sería
    # distinto porque BTC pesaba menos tras caer en febrero).
    assert [p.benchmark_return for p in gap.periods] == [
        Decimal("0.07"),
        Decimal("0.1"),
        Decimal("0.03"),
    ]
    assert gap.status == "OK"


def test_combined_missing_one_leg_marks_period_absent() -> None:
    store = store_with(
        [
            ("SPY", D(2026, 1, 31), "100"),
            ("BTC", D(2026, 1, 31), "100"),
            ("SPY", D(2026, 2, 28), "110"),
            # falta BTC 28-feb
        ]
    )
    gap = compute_benchmark_gap(
        store,
        "COMBINED",
        "SPY_BTC_85_15",
        D(2026, 1, 31),
        {D(2026, 2, 28): Decimal("0.01")},
    )
    assert gap.periods[0].status == MISSING_BENCHMARK_PRICE
    assert gap.periods[0].missing == (("BTC", D(2026, 2, 28)),)
    assert gap.cumulative_gap is None


@pytest.mark.parametrize(
    "sleeve,benchmark,baseline,returns",
    [
        ("REGULAR", "BTC", D(2026, 1, 30), {}),  # benchmark no congelado p/ sleeve
        ("CONTINUOUS", "SPY", D(2026, 1, 30), {}),
        ("OTRO", "CASH", D(2026, 1, 30), {}),
        ("REGULAR", "SPY", "2026-01-30", {}),
        ("REGULAR", "SPY", D(2026, 1, 30), {D(2026, 1, 30): "0"}),  # no posterior
        ("REGULAR", "SPY", D(2026, 1, 30), {D(2026, 1, 29): "0"}),
        ("REGULAR", "SPY", D(2026, 1, 30), {D(2026, 2, 27): "-1.5"}),
        ("REGULAR", "SPY", D(2026, 1, 30), {D(2026, 2, 27): "NaN"}),
        ("REGULAR", "SPY", D(2026, 1, 30), {D(2026, 2, 27): True}),
        ("REGULAR", "SPY", D(2026, 1, 30), [("2026-02-27", "0")]),
    ],
)
def test_invalid_gap_requests_rejected(sleeve, benchmark, baseline, returns) -> None:
    with pytest.raises(BenchmarkError):
        compute_benchmark_gap(BenchmarkStore(), sleeve, benchmark, baseline, returns)


def test_gaps_for_sleeve_covers_frozen_benchmarks() -> None:
    store = store_with(
        [("SPY", D(2026, 1, 30), "100"), ("SPY", D(2026, 2, 27), "105")]
    )
    gaps = gaps_for_sleeve(
        store, "REGULAR", D(2026, 1, 30), {D(2026, 2, 27): Decimal("0.02")}
    )
    assert [gap.benchmark for gap in gaps] == ["CASH", "SPY"]
    with pytest.raises(BenchmarkError):
        gaps_for_sleeve(store, "OTRO", D(2026, 1, 30), {})


def test_rebuild_store_roundtrip_and_corrupt() -> None:
    store = store_with(
        [("SPY", D(2026, 1, 30), "100"), ("BTC", D(2026, 1, 30), "90000")]
    )
    rebuilt = rebuild_store([record.to_dict() for record in store.records()])
    assert rebuilt.verify_chain()
    assert rebuilt.price_on("BTC", D(2026, 1, 30)) == Decimal("90000")
    assert [r.record_hash for r in rebuilt.records()] == [
        r.record_hash for r in store.records()
    ]
    with pytest.raises(BenchmarkError):
        rebuild_store([{"symbol": "SPY"}])
    with pytest.raises(BenchmarkError):
        rebuild_store(
            [
                {
                    "symbol": 7,
                    "price_date": "2026-01-30",
                    "price": "100",
                    "source": "x",
                    "recorded_at_utc": NOW.isoformat(),
                }
            ]
        )


def test_verify_chain_detects_tampering() -> None:
    store = store_with(
        [("SPY", D(2026, 1, 30), "100"), ("SPY", D(2026, 2, 27), "110")]
    )
    assert store.verify_chain()
    tampered = store._records[1]
    object.__setattr__(tampered, "price", Decimal("999"))
    assert not store.verify_chain()
