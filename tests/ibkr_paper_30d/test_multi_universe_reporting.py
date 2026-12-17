from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal

from ibkr_paper_30d.reporting import (
    build_economic_learning_report,
    build_multi_universe_performance_report,
    build_supervision_first_pilot_report,
)


NOW = datetime(2026, 10, 10, 18, 0, tzinfo=timezone.utc)
H1 = "1" * 64
H2 = "2" * 64
H3 = "3" * 64
H4 = "4" * 64


def _pilot_evidence() -> dict[str, object]:
    return {
        "exact_head": "a" * 40,
        "transition": {
            "phase": "ACTIVE",
            "target_sha256": H1,
            "phase_event_sha256": H2,
        },
        "account": {
            "account_identity_sha256": H3,
            "paper_only": True,
            "fresh": True,
        },
        "writer": {
            "writer_binding_sha256": H4,
            "client_id": 19761,
            "pid": 1200,
            "fresh": True,
        },
        "execution_lock": {
            "generation": 7,
            "pid": 1200,
            "state": "ACTIVE",
            "fresh": True,
        },
        "inherited_bindings": [
            {
                "contract_identity_sha256": "5" * 64,
                "binding_sha256": "6" * 64,
                "sleeve": "REGULAR_SLEEVE",
            }
        ],
        "sleeve_economics": {
            "REGULAR_SLEEVE": {
                "principal_usd": "500.00",
                "equity_usd": "510.00",
                "maximum_liability_usd": "100.00",
                "state_sha256": "7" * 64,
            },
            "CONTINUOUS_SLEEVE": {
                "principal_usd": "500.00",
                "equity_usd": "500.00",
                "maximum_liability_usd": "0.00",
                "state_sha256": "8" * 64,
            },
        },
        "family_lifecycle": [
            {
                "product_family_sha256": "9" * 64,
                "status": "CERTIFIED",
                "receipt_sha256": "a" * 64,
            }
        ],
        "canary": {
            "status": "CANARY_PASS",
            "candidate_sha256": "b" * 64,
            "lifecycle_receipt_sha256": "c" * 64,
            "flat_state_sha256": "d" * 64,
        },
        "orders": [],
        "fills": [],
        "positions": [],
        "accepted_model_cycles": [
            {"invocation_id": "cycle-1", "result_sha256": "e" * 64}
        ],
        "alert_delivery": {
            "windows_event_log": "CONFIRMED",
            "external_owner_channel": "CONFIRMED",
            "state_sha256": "f" * 64,
        },
        "broker_write_counts": {
            "canary_submit": 1,
            "canary_exit": 1,
            "ordinary": 0,
        },
        "db_receipts": {
            "fresh": True,
            "phase": "ACTIVE",
            "phase_event_sha256": H2,
            "orders_state_sha256": "1" * 64,
            "executions_state_sha256": "2" * 64,
            "positions_state_sha256": "0" * 64,
            "canary_lifecycle_receipt_sha256": "c" * 64,
            "canary_flat_state_sha256": "d" * 64,
        },
        "broker_receipts": {
            "fresh": True,
            "account_identity_sha256": H3,
            "writer_binding_sha256": H4,
            "orders_state_sha256": "1" * 64,
            "executions_state_sha256": "2" * 64,
            "positions_state_sha256": "0" * 64,
            "canary_lifecycle_receipt_sha256": "c" * 64,
            "canary_flat_state_sha256": "d" * 64,
        },
    }


def test_multi_universe_report_preserves_history_and_sleeve_separation() -> None:
    report = build_multi_universe_performance_report(
        regular_principal_usd=Decimal("500"),
        regular_opening_equity_usd=Decimal("470"),
        regular_current_equity_usd=Decimal("485"),
        extended_principal_usd=Decimal("500"),
        extended_opening_equity_usd=Decimal("500"),
        extended_current_equity_usd=Decimal("510"),
        regular_currency_balances={"USD": Decimal("210"), "EUR": Decimal("12")},
        extended_currency_balances={"USD": Decimal("300"), "EUR": Decimal("5")},
        canary_adjustment_usd=Decimal("-1.25"),
        ownership={
            "REGULAR_SLEEVE": ("regular-contract",),
            "EXTENDED_SLEEVE": ("extended-contract",),
        },
        certified_families=("family-a",),
        paper_limitations=("PAPER_FILL_SIMULATION",),
    )

    assert report["regular_historical_pnl_usd"] == "-30.00"
    assert report["regular_successor_pnl_usd"] == "15.00"
    assert report["extended_successor_pnl_usd"] == "10.00"
    assert report["combined_successor_pnl_usd"] == "25.00"
    assert report["combined_lifetime_pnl_usd"] == "-5.00"
    assert report["canary_adjustment_usd"] == "-1.25"
    assert report["currency_balances"]["REGULAR_SLEEVE"]["EUR"] == "12.00"
    assert report["currency_balances"]["EXTENDED_SLEEVE"]["EUR"] == "5.00"
    assert report["aggregate_currency_balances"]["EUR"] == "17.00"
    assert report["capital_rebased"] is False
    assert report["cross_sleeve_netting"] is False


def test_economic_learning_report_keeps_actual_and_shadow_results_separate() -> None:
    projection = {
        "schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1",
        "status": "ADVISORY_OBSERVATION_ONLY",
        "actual": {
            "source_event_type": "MODEL_FILL_IMPORTED",
            "closed_trade_count": 2,
            "families": [
                {
                    "capital_sleeve": "REGULAR_SLEEVE",
                    "method_family": "BREAKOUT",
                    "closed_trade_count": 2,
                    "net_pnl_usd": "12.50",
                    "expectancy_usd": "6.25",
                    "fees_usd": "3.00",
                    "win_rate": "0.5000",
                    "average_win_usd": "20.00",
                    "average_loss_usd": "-7.50",
                    "uncertainty": "DESCRIPTIVE_SMALL_SAMPLE_NO_POLICY_CONCLUSION",
                }
            ],
        },
        "shadow": {
            "candidate_count": 4,
            "scored_count": 0,
            "status": "PENDING_EXACT_OUTCOME_MATCHING",
            "included_in_actual_pnl": False,
        },
        "exclusions": {"OPEN_POSITION_NOT_CLOSED": 1},
    }

    report = build_economic_learning_report(projection)

    assert report["schema"] == "CODEX_ECONOMIC_LEARNING_REPORT_V1"
    assert report["actual_net_pnl_usd"] == "12.50"
    assert report["actual_fees_usd"] == "3.00"
    assert report["shadow"]["included_in_actual_pnl"] is False
    assert report["benchmark_gap"] == "UNAVAILABLE_NOT_FABRICATED"
    assert report["capital_utilization"] == "UNAVAILABLE_FROM_CLOSED_FILL_PROJECTION"
    assert report["policy_effect"] == "NONE_ADVISORY_ONLY"


def test_economic_learning_report_renders_computed_benchmark_gap() -> None:
    projection = {
        "schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1",
        "status": "ADVISORY_OBSERVATION_ONLY",
        "actual": {"source_event_type": "MODEL_FILL_IMPORTED", "families": []},
        "shadow": {},
    }
    gap = {
        "schema": "FROZEN_BENCHMARK_GAP_V1",
        "status": "AVAILABLE",
        "regular_sleeve": {"benchmark": "SPY", "gap_return": "-0.0123"},
        "continuous_sleeve": {"benchmark": "BTC", "gap_return": "0.0045"},
        "combined_overlay": {"benchmark": "SPY_BTC_85_15", "gap_return": "-0.0098"},
        "interpretation": "BENCHMARK_GAP_REGRET_NOT_LOST_PNL",
    }

    report = build_economic_learning_report(projection, benchmark_gap=gap)

    assert report["benchmark_gap"] == gap
    # Copied, not aliased: mutating the caller's dict must not rewrite history.
    gap["status"] = "MUTATED"
    assert report["benchmark_gap"]["status"] == "AVAILABLE"


def test_economic_learning_report_never_fabricates_benchmark_gap() -> None:
    projection = {
        "schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1",
        "actual": {"families": []},
        "shadow": {},
    }
    for malformed in (
        None,
        {},
        {"schema": "OTHER", "status": "AVAILABLE"},
        {"schema": "FROZEN_BENCHMARK_GAP_V1"},
        {"schema": "FROZEN_BENCHMARK_GAP_V1", "status": "  "},
        "AVAILABLE",
        0,
    ):
        report = build_economic_learning_report(
            projection, benchmark_gap=malformed  # type: ignore[arg-type]
        )
        assert report["benchmark_gap"] == "UNAVAILABLE_NOT_FABRICATED"


def test_learning_reliability_report_discloses_unscored_known_costs():
    report = build_economic_learning_report({
        "schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1",
        "actual": {"closed_trade_count": 0, "families": [], "open_position_count": 1,
                   "pending_closed_trade_count": 1,
                   "coverage": {"known_fees_usd": "4.00", "scored_fees_usd": "0.00", "commission_pending_fill_count": 2}},
    })
    assert report["actual_fees_usd"] == "0.00"
    assert report["actual_known_fees_usd"] == "4.00"
    assert report["actual_unscored_known_fees_usd"] == "4.00"
    assert report["actual_pending_fill_count"] == 2


def test_supervision_first_pilot_report_passes_only_complete_hash_bound_evidence() -> None:
    report = build_supervision_first_pilot_report(
        _pilot_evidence(), generated_at_utc=NOW
    )

    assert report["schema"] == "SUPERVISION_FIRST_PILOT_REPORT_V1"
    assert report["gate"] == "PASS"
    assert report["reason_codes"] == []
    assert report["exact_head"] == "a" * 40
    assert report["transition"]["phase"] == "ACTIVE"
    assert report["broker_write_counts"] == {
        "canary_submit": 1,
        "canary_exit": 1,
        "ordinary": 0,
        "total": 2,
    }
    assert len(report["report_sha256"]) == 64


def test_supervision_first_pilot_report_blocks_missing_stale_and_unhashed_evidence() -> None:
    evidence = _pilot_evidence()
    del evidence["writer"]["writer_binding_sha256"]
    evidence["broker_receipts"]["fresh"] = False
    evidence["family_lifecycle"][0]["receipt_sha256"] = "not-a-hash"

    report = build_supervision_first_pilot_report(evidence, generated_at_utc=NOW)

    assert report["gate"] == "BLOCK"
    assert "WRITER_BINDING_HASH_REQUIRED" in report["reason_codes"]
    assert "BROKER_EVIDENCE_STALE" in report["reason_codes"]
    assert "UNHASHED_EVIDENCE" in report["reason_codes"]


def test_active_claim_requires_matching_database_phase_event_receipt() -> None:
    evidence = _pilot_evidence()
    evidence["db_receipts"]["phase_event_sha256"] = "f" * 64

    report = build_supervision_first_pilot_report(evidence, generated_at_utc=NOW)

    assert report["gate"] == "BLOCK"
    assert "ACTIVE_PHASE_RECEIPT_MISMATCH" in report["reason_codes"]


def test_canary_pass_requires_matching_lifecycle_and_flat_receipts() -> None:
    evidence = _pilot_evidence()
    evidence["broker_receipts"]["canary_flat_state_sha256"] = "e" * 64

    report = build_supervision_first_pilot_report(evidence, generated_at_utc=NOW)

    assert report["gate"] == "BLOCK"
    assert "CANARY_PASS_RECEIPT_MISMATCH" in report["reason_codes"]


def test_zero_exposure_claim_requires_matching_db_and_broker_position_receipts() -> None:
    evidence = _pilot_evidence()
    evidence["broker_receipts"]["positions_state_sha256"] = "f" * 64

    report = build_supervision_first_pilot_report(evidence, generated_at_utc=NOW)

    assert report["gate"] == "BLOCK"
    assert "ZERO_EXPOSURE_NOT_PROVEN" in report["reason_codes"]


def test_active_report_requires_accepted_cycle_and_both_alert_channels() -> None:
    evidence = _pilot_evidence()
    evidence["accepted_model_cycles"] = []
    evidence["alert_delivery"]["external_owner_channel"] = "FAILED"

    report = build_supervision_first_pilot_report(evidence, generated_at_utc=NOW)

    assert report["gate"] == "BLOCK"
    assert "ACTIVE_ACCEPTED_CYCLE_REQUIRED" in report["reason_codes"]
    assert "ALERT_DELIVERY_NOT_CONFIRMED" in report["reason_codes"]


def test_order_and_execution_states_require_matching_db_and_broker_receipts() -> None:
    evidence = _pilot_evidence()
    evidence["broker_receipts"]["orders_state_sha256"] = "3" * 64
    evidence["broker_receipts"]["executions_state_sha256"] = "4" * 64

    report = build_supervision_first_pilot_report(evidence, generated_at_utc=NOW)

    assert report["gate"] == "BLOCK"
    assert "ORDER_STATE_RECEIPT_MISMATCH" in report["reason_codes"]
    assert "EXECUTION_STATE_RECEIPT_MISMATCH" in report["reason_codes"]


def test_report_does_not_mutate_caller_evidence() -> None:
    evidence = _pilot_evidence()
    original = deepcopy(evidence)

    build_supervision_first_pilot_report(evidence, generated_at_utc=NOW)

    assert evidence == original
