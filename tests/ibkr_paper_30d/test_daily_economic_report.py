from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal

import pytest

from ibkr_paper_30d.benchmark_series import BenchmarkStore, compute_benchmark_gap
from ibkr_paper_30d.combo_85_15_tsmom import ETF_UNIVERSE, CloseSeries, compute_combo_signal
from ibkr_paper_30d.daily_economic_report import (
    build_daily_economic_report,
    classify_event,
)

DAY = date(2026, 12, 17)


def event(sleeve="REGULAR", event_type="MODEL_FILL", payload=None, when="2026-12-17T15:00:00Z", **extra):
    base = {
        "sleeve": sleeve,
        "event_type": event_type,
        "payload": payload if payload is not None else {},
        "created_at_utc": when,
    }
    base.update(extra)
    return base


def test_four_categories_separated_never_summed() -> None:
    events = [
        event(payload={"family": "COMBO_85_15_TSMOM", "net_pnl": "100.00", "commission": "1.00"}),
        event(payload={"family": "COMBO_85_15_TSMOM", "net_pnl": "-40.00", "commission": "1.00"}),
        # Canario del 17-dic: costo de cualificación, no PnL de estrategia.
        event(event_type="CANARY_FILL", payload={"net_pnl": "-21.75", "commission": "2.00"}),
        event(
            sleeve="CONTINUOUS",
            event_type="SHADOW_EVALUATION",
            payload={"family": "SHADOW_LLM", "net_pnl": "500.00"},
        ),
        event(event_type="PROPOSAL_REJECTED", payload={"reason": "VALIDATION"}),
        event(event_type="NO_TRADE", payload={"reason": "NO_TRADE"}),
        event(sleeve="CONTINUOUS", event_type="PROPOSAL_EXPIRED", payload={}),
    ]
    report = build_daily_economic_report(events, DAY)
    combined = report.combined.categories
    assert combined[1].event_count == 2
    assert combined[1].net_pnl_known == Decimal("60.00")
    assert combined[1].commissions_known == Decimal("2.00")
    assert combined[1].families == {"COMBO_85_15_TSMOM": 2}
    assert combined[2].net_pnl_known == Decimal("-21.75")
    assert combined[3].net_pnl_known == Decimal("500.00")
    assert combined[3].is_real is False
    assert combined[1].is_real and combined[2].is_real and combined[4].is_real
    assert combined[4].event_count == 3
    assert combined[4].reasons == {"NO_TRADE": 1, "UNSPECIFIED": 1, "VALIDATION": 1}
    # Total económico = solo categoría 1: canario y shadow no contaminan.
    assert report.economic_net_pnl_known == Decimal("60.00")
    assert report.sleeves["REGULAR"].economic_net_pnl_known == Decimal("60.00")
    assert report.sleeves["CONTINUOUS"].categories[3].event_count == 1
    assert report.sleeves["CONTINUOUS"].categories[1].event_count == 0
    assert report.incidents == ()
    assert report.events_seen == report.events_in_day == 7
    payload = report.to_dict()
    assert payload["economic_net_pnl_known"] == "60.00"
    assert payload["combined"]["categories"]["3"]["is_real"] is False


def test_classification_priority_explicit_fields_first() -> None:
    assert classify_event("MODEL_FILL", {"category": 2}) == 2
    assert classify_event("MODEL_FILL", {"category": "SHADOW"}) == 3
    assert classify_event("MODEL_FILL", {"category": "4"}) == 4
    assert classify_event("MODEL_FILL", {"is_canary": True}) == 2
    assert classify_event("MODEL_FILL", {"canary": "true"}) == 2
    assert classify_event("MODEL_FILL", {"shadow": True}) == 3
    assert classify_event("MODEL_FILL", {"is_shadow": 1}) == 3
    assert classify_event("MODEL_FILL", {"method_family": "SHADOW_LLM"}) == 3
    assert classify_event("CANARY_EXECUTION", {}) == 2
    assert classify_event("SHADOW_FILL_SIMULATED", {}) == 3
    assert classify_event("PROPOSAL_REJECTED", {}) == 4
    assert classify_event("MODEL_FILL_IMPORTED", {}) == 1
    # Fallback conservador: desconocido -> None, nunca económico por defecto.
    assert classify_event("HEARTBEAT", {}) is None
    assert classify_event("MODEL_FILL", {"category": "WHATEVER"}) is None
    assert classify_event("MODEL_FILL", {"category": 9}) is None
    assert classify_event("MODEL_FILL", {"category": True}) is None
    assert classify_event("MODEL_FILL", {"category": 1.5}) is None


def test_unclassified_and_corrupt_events_are_incidents_without_figures() -> None:
    events = [
        event(event_type="HEARTBEAT", payload={"net_pnl": "999"}),
        event(payload={"net_pnl": "not-a-number"}),
        event(payload={"net_pnl": "NaN"}),
        event(payload={"commission": True, "net_pnl": "10"}),
        {"sleeve": "REGULAR", "event_type": "MODEL_FILL",
         "payload_json": "{broken", "created_at_utc": "2026-12-17T10:00:00Z"},
        {"sleeve": "", "event_type": "MODEL_FILL", "payload": {},
         "created_at_utc": "2026-12-17T10:00:00Z"},
        {"sleeve": "REGULAR", "event_type": "", "payload": {},
         "created_at_utc": "2026-12-17T10:00:00Z"},
        {"sleeve": "REGULAR", "event_type": "MODEL_FILL", "payload": {},
         "created_at_utc": "ayer"},
        "not-a-mapping",
        event(payload={"net_pnl": "10.00", "commission": "0.50"}),
    ]
    report = build_daily_economic_report(events, DAY)
    codes = [incident.code for incident in report.incidents]
    assert codes.count("UNCLASSIFIED_EVENT") == 1
    assert codes.count("CORRUPT_EVENT") == 8
    assert report.economic_net_pnl_known == Decimal("10.00")
    assert report.combined.categories[1].event_count == 1
    assert report.events_seen == 10
    # El heartbeat corrupto de fecha cuenta fuera del conteo del día.
    assert report.events_in_day == 8


def test_payload_json_forms() -> None:
    events = [
        {"sleeve": "regular", "event_type": "MODEL_FILL",
         "payload_json": json.dumps({"net_pnl": "3.25", "commission": "0.25"}),
         "created_at_utc": "2026-12-17"},
        {"sleeve": "REGULAR", "event_type": "MODEL_FILL",
         "payload_json": b'{"net_pnl": "1.00"}',
         "created_at_utc": "2026-12-17T23:59:59+00:00"},
        {"sleeve": "REGULAR", "event_type": "MODEL_FILL",
         "payload_json": "", "created_at_utc": "2026-12-17T01:00:00Z"},
        {"sleeve": "REGULAR", "event_type": "MODEL_FILL",
         "payload": ["no", "mapping"], "created_at_utc": "2026-12-17T01:00:00Z"},
        {"sleeve": "REGULAR", "event_type": "MODEL_FILL",
         "payload_json": "[1,2]", "created_at_utc": "2026-12-17T01:00:00Z"},
        {"sleeve": "REGULAR", "event_type": "MODEL_FILL",
         "payload_json": b"\xff\xfe", "created_at_utc": "2026-12-17T01:00:00Z"},
    ]
    report = build_daily_economic_report(events, DAY)
    assert report.economic_net_pnl_known == Decimal("4.25")
    assert report.combined.categories[1].event_count == 3
    assert report.combined.categories[1].pnl_unknown_count == 1
    assert len(report.incidents) == 3
    assert "REGULAR" in report.sleeves  # sleeve normalizado a mayúsculas


def test_day_filtering_and_timezone_conversion() -> None:
    events = [
        event(when="2026-12-16T23:00:00Z", payload={"net_pnl": "1"}),
        event(when="2026-12-18T00:30:00Z", payload={"net_pnl": "2"}),
        # 01:00 en +02:00 = 23:00 UTC del día anterior: fuera del día.
        event(when="2026-12-17T01:00:00+02:00", payload={"net_pnl": "4"}),
        event(when="2026-12-17T23:30:00-02:00", payload={"net_pnl": "8"}),  # 18-dic UTC
        event(when="2026-12-17T12:00:00", payload={"net_pnl": "16"}),  # naive = UTC
    ]
    report = build_daily_economic_report(events, DAY)
    assert report.events_out_of_day == 4
    assert report.events_in_day == 1
    assert report.economic_net_pnl_known == Decimal("16")


def test_gross_minus_commission_and_unknown_amounts_not_invented() -> None:
    events = [
        event(payload={"gross_pnl": "50.00", "commission": "-1.50"}),  # abs
        event(payload={"realized_pnl": "20.00"}),  # bruto sin comisión: neto desconocido
        event(payload={"commission": "0.75"}),  # apertura: sin PnL
        event(payload={"net_pnl": "0.10", "commission": "0.01"}),
        event(payload={"net_pnl": "0.20", "commission": "0.02"}),
    ]
    report = build_daily_economic_report(events, DAY)
    totals = report.combined.categories[1]
    assert totals.net_pnl_known == Decimal("48.50") + Decimal("0.30")  # Decimal exacto
    assert totals.pnl_unknown_count == 2
    assert totals.commissions_known == Decimal("1.50") + Decimal("0.75") + Decimal("0.03")
    assert totals.commission_unknown_count == 1


def test_empty_day_and_invalid_report_date() -> None:
    report = build_daily_economic_report([], DAY)
    assert report.economic_net_pnl_known == Decimal(0)
    assert report.sleeves == {}
    assert report.combined.categories[1].event_count == 0
    with pytest.raises(ValueError):
        build_daily_economic_report([], "2026-12-17")  # type: ignore[arg-type]


def test_integration_combo_benchmark_and_report() -> None:
    # Señal combo sobre series sintéticas alcistas.
    n = 400
    dates: list[date] = []
    current = date(2024, 1, 2)
    while len(dates) < n:
        if current.weekday() < 5:
            dates.append(current)
        current += timedelta(days=1)
    closes = [100.0]
    for i in range(1, n):
        closes.append(closes[-1] * (1 + 0.001 + (0.001 if i % 2 else -0.001)))
    etfs = {
        symbol: CloseSeries(dates=tuple(dates), closes=tuple(closes))
        for symbol in ETF_UNIVERSE
    }
    btc_dates = tuple(date(2024, 1, 1) + timedelta(days=i) for i in range(n))
    signal = compute_combo_signal(
        etfs, CloseSeries(dates=btc_dates, closes=tuple(closes))
    )
    assert signal.continuous_btc_weight == 1.0

    # Benchmark combinado 85/15 contra un retorno de cartera dado.
    store = BenchmarkStore()
    for symbol, day, price in [
        ("SPY", date(2026, 11, 30), "100"),
        ("BTC", date(2026, 11, 30), "100"),
        ("SPY", date(2026, 12, 17), "102"),
        ("BTC", date(2026, 12, 17), "110"),
    ]:
        store.append(symbol, day, price, "integration", )
    gap = compute_benchmark_gap(
        store,
        "COMBINED",
        "SPY_BTC_85_15",
        date(2026, 11, 30),
        {date(2026, 12, 17): Decimal("0.04")},
    )
    # Benchmark: 0.85*2% + 0.15*10% = 3.2%; gap = 4% - 3.2% (regret, no PnL).
    assert gap.periods[0].benchmark_return == Decimal("0.032")
    assert gap.cumulative_gap == Decimal("0.008")

    # Reporte del día con un fill de la familia y un canario.
    report = build_daily_economic_report(
        [
            event(
                payload={
                    "family": signal.family_id,
                    "net_pnl": "12.34",
                    "commission": "1.00",
                }
            ),
            event(event_type="CANARY_FILL", payload={"net_pnl": "-21.75"}),
        ],
        DAY,
    )
    assert report.combined.categories[1].families == {"COMBO_85_15_TSMOM": 1}
    assert report.economic_net_pnl_known == Decimal("12.34")
    assert report.combined.categories[2].net_pnl_known == Decimal("-21.75")
