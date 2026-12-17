from __future__ import annotations

import math
import statistics
from datetime import date, datetime, timedelta, timezone

import pytest

from ibkr_paper_30d.combo_85_15_tsmom import (
    ETF_UNIVERSE,
    CloseSeries,
    ComboSignalError,
    compute_combo_signal,
)


def business_dates(n: int, start: date = date(2024, 1, 2)) -> tuple[date, ...]:
    dates: list[date] = []
    current = start
    while len(dates) < n:
        if current.weekday() < 5:
            dates.append(current)
        current += timedelta(days=1)
    return tuple(dates)


def calendar_dates(n: int, start: date = date(2024, 1, 1)) -> tuple[date, ...]:
    return tuple(start + timedelta(days=i) for i in range(n))


def series(closes, dates=None) -> CloseSeries:
    closes = tuple(closes)
    return CloseSeries(dates=dates or business_dates(len(closes)), closes=closes)


def trending(n: int = 400, drift: float = 0.001, noise: float = 0.001, start=100.0):
    closes = [start]
    for i in range(1, n):
        step = drift + (noise if i % 2 else -noise)
        closes.append(closes[-1] * (1 + step))
    return closes


def etf_map(closes_by_symbol=None, n: int = 400, drift: float = 0.001, noise=0.001):
    dates = business_dates(n)
    result = {}
    for symbol in ETF_UNIVERSE:
        closes = (closes_by_symbol or {}).get(symbol) or trending(n, drift, noise)
        result[symbol] = CloseSeries(dates=dates, closes=tuple(closes))
    return result


def btc_series(drift: float = 0.002, n: int = 400) -> CloseSeries:
    return CloseSeries(
        dates=calendar_dates(n), closes=tuple(trending(n, drift, 0.001))
    )


def test_all_rising_full_weights_btc_long_and_cash_residual() -> None:
    signal = compute_combo_signal(etf_map(), btc_series())
    assert signal.family_id == "COMBO_85_15_TSMOM"
    assert all(fraction == 1.0 for fraction in signal.etf_fractions.values())
    assert all(
        weight == pytest.approx(1 / 9) for weight in signal.regular_raw_weights.values()
    )
    assert signal.volatility_scale == 1.0  # vol baja: cap 1
    assert signal.regular_cash_weight == pytest.approx(0.0)
    assert signal.continuous_btc_weight == 1.0
    assert signal.continuous_cash_weight == 0.0
    assert signal.combined_weights["BTC"] == pytest.approx(0.15)
    assert signal.combined_weights["SPY"] == pytest.approx(0.85 / 9)
    total = sum(signal.combined_weights.values()) + signal.combined_cash_weight
    assert total == pytest.approx(1.0)


def test_all_falling_genuine_zero_everywhere() -> None:
    signal = compute_combo_signal(
        etf_map(drift=-0.001), btc_series(drift=-0.002)
    )
    assert all(fraction == 0.0 for fraction in signal.etf_fractions.values())
    # Cero genuino exacto (el caso de la corrección v2): nunca peso pegajoso.
    assert all(weight == 0.0 for weight in signal.regular_weights.values())
    assert all(
        signal.combined_weights[symbol] == 0.0 for symbol in ETF_UNIVERSE
    )
    assert signal.regular_cash_weight == 1.0
    assert signal.continuous_btc_weight == 0.0
    assert signal.combined_cash_weight == 1.0


def test_one_falling_etf_gets_exact_zero_others_keep_weight() -> None:
    closes = {"GLD": trending(400, drift=-0.002)}
    signal = compute_combo_signal(etf_map(closes), btc_series())
    assert signal.etf_fractions["GLD"] == 0.0
    assert signal.regular_weights["GLD"] == 0.0
    assert signal.combined_weights["GLD"] == 0.0
    assert signal.regular_weights["SPY"] > 0.0
    assert signal.regular_cash_weight == pytest.approx(1 / 9)


def test_fraction_counts_positive_windows_strictly() -> None:
    # Último cierre 110; hace 252: 90 (+), hace 126: 120 (-), hace 63: 120 (-).
    closes = [100.0] * 300
    closes[-253] = 90.0
    closes[-127] = 120.0
    closes[-64] = 120.0
    closes[-1] = 110.0
    signal = compute_combo_signal(
        etf_map({"SPY": closes}, n=300), btc_series(n=300)
    )
    assert signal.etf_fractions["SPY"] == pytest.approx(1 / 3)
    assert signal.regular_raw_weights["SPY"] == pytest.approx(1 / 27)
    assert signal.etf_trailing_returns["SPY"][252] == pytest.approx(110 / 90 - 1)
    assert signal.etf_trailing_returns["SPY"][63] == pytest.approx(110 / 120 - 1)


def test_zero_trailing_return_is_not_positive() -> None:
    closes = [100.0] * 300  # retornos exactamente 0 en las tres ventanas
    signal = compute_combo_signal(etf_map({"SPY": closes}, n=300), btc_series(n=300))
    assert signal.etf_fractions["SPY"] == 0.0
    assert signal.regular_weights["SPY"] == 0.0


def test_volatility_targeting_scales_down_and_caps_at_one() -> None:
    wild = etf_map(drift=0.002, noise=0.05)  # vol bruta >> 10 %
    signal = compute_combo_signal(wild, btc_series())
    assert signal.realized_volatility > 0.10
    assert signal.volatility_scale == pytest.approx(
        0.10 / signal.realized_volatility
    )
    assert signal.volatility_scale < 1.0
    assert sum(signal.regular_weights.values()) == pytest.approx(
        signal.volatility_scale
    )
    assert signal.regular_cash_weight == pytest.approx(1 - signal.volatility_scale)


def test_volatility_matches_backtest_formula_for_identical_series() -> None:
    # Series idénticas alcistas: pesos previos suman 1 en la ventana de 60d,
    # así que gross = retorno diario y vol = stdev muestral * sqrt(252).
    closes = trending(400, drift=0.001, noise=0.01)
    signal = compute_combo_signal(
        etf_map({symbol: closes for symbol in ETF_UNIVERSE}), btc_series()
    )
    daily = [closes[i] / closes[i - 1] - 1 for i in range(len(closes) - 60, len(closes))]
    expected = statistics.stdev(daily) * math.sqrt(252)
    assert signal.realized_volatility == pytest.approx(expected, rel=1e-9)


def test_constant_prices_zero_volatility_scale_one() -> None:
    flat = {symbol: [100.0] * 300 for symbol in ETF_UNIVERSE}
    signal = compute_combo_signal(etf_map(flat, n=300), btc_series(n=300))
    assert signal.realized_volatility == 0.0
    assert signal.volatility_scale == 1.0
    assert signal.combined_cash_weight == pytest.approx(0.85)  # BTC largo: 0.15


def test_btc_flip_and_exact_zero_is_flat() -> None:
    up = compute_combo_signal(etf_map(), btc_series(drift=0.002))
    down = compute_combo_signal(etf_map(), btc_series(drift=-0.002))
    assert up.continuous_btc_weight == 1.0 and up.btc_trailing_return > 0
    assert down.continuous_btc_weight == 0.0 and down.btc_trailing_return < 0
    assert down.combined_weights["BTC"] == 0.0
    assert down.combined_cash_weight == pytest.approx(0.15)

    closes = [100.0] * 300
    closes[-253] = 110.0
    closes[-1] = 110.0  # retorno 252 exactamente 0 -> flat
    flat_btc = CloseSeries(dates=calendar_dates(300), closes=tuple(closes))
    signal = compute_combo_signal(etf_map(n=300), flat_btc)
    assert signal.btc_trailing_return == 0.0
    assert signal.continuous_btc_weight == 0.0


def test_mapping_input_and_to_dict() -> None:
    etfs = {
        symbol: {"dates": s.dates, "closes": list(s.closes)}
        for symbol, s in etf_map().items()
    }
    btc = btc_series()
    signal = compute_combo_signal(
        etfs, {"dates": btc.dates, "closes": btc.closes}
    )
    payload = signal.to_dict()
    assert payload["family_id"] == "COMBO_85_15_TSMOM"
    assert payload["combined_weights"]["BTC"] == pytest.approx(0.15)
    assert payload["etf_trailing_returns"]["SPY"]["252"] > 0


def test_signal_is_immutable() -> None:
    signal = compute_combo_signal(etf_map(), btc_series())
    with pytest.raises(TypeError):
        signal.combined_weights["SPY"] = 0.5  # type: ignore[index]
    with pytest.raises(Exception):
        signal.volatility_scale = 0.5  # type: ignore[misc]


@pytest.mark.parametrize(
    "mutate",
    [
        lambda e, b: (e, btc_series(n=252)),  # BTC corto: faltan 253
        lambda e, b: (etf_map(n=252), b),  # ETF corto
        lambda e, b: ({k: v for k, v in e.items() if k != "DBC"}, b),
        lambda e, b: ({**e, "AGG": e["SPY"]}, b),  # símbolo extra
    ],
)
def test_insufficient_or_wrong_universe_fails_closed(mutate) -> None:
    etfs, btc = mutate(etf_map(), btc_series())
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), 0.0, -5.0, True, "100"])
def test_corrupt_close_fails_closed(bad) -> None:
    etfs = etf_map()
    closes = list(etfs["SPY"].closes)
    closes[-1] = bad
    etfs["SPY"] = CloseSeries(dates=etfs["SPY"].dates, closes=tuple(closes))
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc_series())


def test_corrupt_btc_close_fails_closed() -> None:
    btc = btc_series()
    closes = list(btc.closes)
    closes[10] = float("nan")
    with pytest.raises(ComboSignalError):
        compute_combo_signal(
            etf_map(), CloseSeries(dates=btc.dates, closes=tuple(closes))
        )


def test_unordered_duplicate_and_misaligned_dates_fail_closed() -> None:
    etfs = etf_map()
    dates = list(etfs["SPY"].dates)
    dates[-1], dates[-2] = dates[-2], dates[-1]  # desordenadas
    etfs["SPY"] = CloseSeries(dates=tuple(dates), closes=etfs["SPY"].closes)
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc_series())

    etfs = etf_map()
    shifted = tuple(d + timedelta(days=1) for d in etfs["QQQ"].dates)
    etfs["QQQ"] = CloseSeries(dates=shifted, closes=etfs["QQQ"].closes)
    with pytest.raises(ComboSignalError, match="alineadas"):
        compute_combo_signal(etfs, btc_series())

    etfs = etf_map()
    dup = list(etfs["SPY"].dates)
    dup[-1] = dup[-2]
    etfs["SPY"] = CloseSeries(dates=tuple(dup), closes=etfs["SPY"].closes)
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc_series())


def test_datetime_and_length_mismatch_and_bad_types_fail_closed() -> None:
    etfs = etf_map()
    moment = datetime(2025, 1, 1, tzinfo=timezone.utc)
    etfs["SPY"] = CloseSeries(
        dates=etfs["SPY"].dates[:-1] + (moment,), closes=etfs["SPY"].closes
    )
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc_series())

    etfs = etf_map()
    etfs["SPY"] = CloseSeries(dates=etfs["SPY"].dates, closes=etfs["SPY"].closes[:-1])
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc_series())

    with pytest.raises(ComboSignalError):
        compute_combo_signal(["SPY"], btc_series())  # type: ignore[arg-type]
    etfs = etf_map()
    etfs["SPY"] = {"dates": etfs["SPY"].dates}  # sin closes
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc_series())
    etfs = etf_map()
    etfs["SPY"] = 42
    with pytest.raises(ComboSignalError):
        compute_combo_signal(etfs, btc_series())


def test_minimum_history_exactly_253_works() -> None:
    signal = compute_combo_signal(etf_map(n=253), btc_series(n=253))
    assert signal.continuous_btc_weight == 1.0
    assert sum(signal.combined_weights.values()) + signal.combined_cash_weight == pytest.approx(1.0)
