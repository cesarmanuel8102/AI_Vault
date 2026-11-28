from __future__ import annotations

from typing import Any


def hive_research_prior() -> dict[str, Any]:
    """Return a bounded snapshot of QC HIVE evidence, including failures.

    The runtime deliberately does not read the external HIVE tree.  Source
    paths and hashes make the snapshot auditable while keeping production
    deterministic and portable.
    """

    return {
        "prior_id": "QUANTCONNECT_HIVE_EVIDENCE_V1",
        "authority": "ADVISORY_NON_BINDING",
        "evidence_scope": "HISTORICAL_BACKTEST_AND_PAPER_OBSERVATION",
        "current_executable_evidence": False,
        "grants_broker_authority": False,
        "requires_strategy": False,
        "requires_instrument": False,
        "requires_trade": False,
        "decision_use": (
            "MODEL_MAY_WEIGH_CHALLENGE_IGNORE_COMBINE_OR_SUPERSEDE_WITH_CURRENT_EVIDENCE"
        ),
        "catalog_as_of": "2026-11-27",
        "entries": [
            {
                "method_family": "BPE_EARNINGS_BULL_PUT",
                "status": "PROMISING",
                "evidence": (
                    "The cost-aware HIVE validation recorded 14 earnings bull-put trades "
                    "and positive telemetry, but the sample is small and event/contract "
                    "availability produced many legitimate no-trades."
                ),
                "limitations": [
                    "SMALL_SAMPLE",
                    "EVENT_TIME_AND_OPTION_CHAIN_DEPENDENT",
                    "NOT_A_CURRENT_SIGNAL",
                ],
                "evidence_period": "QC historical validation through 2026-06-29",
                "regime_scope": "IS_OOS_STRESS_AND_CURRENT_VALIDATION",
                "cost_assumptions": "Cost-aware QuantConnect assumptions in source report",
                "source_path": (
                    "tmp_agent/strategies/mean_reversion_eq/"
                    "phase381c2_hive_on_aggregator_is_oos_stress_current_validation_2026-06-29.md"
                ),
                "source_sha256": "fbb120a33c2abbbf90e9ef3e1b1ea0c9ac8ca41a12f69c6b27dd81dd6b2f84b4",
            },
            {
                "method_family": "ETF_4H_15M_STRUCTURE",
                "status": "INCONCLUSIVE",
                "evidence": (
                    "The ETF sleeve contributed trades in aggregate HIVE tests, but isolated "
                    "live-paper activity and causal attribution were insufficient to establish "
                    "a standalone edge."
                ),
                "limitations": ["AGGREGATE_ATTRIBUTION", "LIMITED_LIVE_ACTIVITY"],
                "evidence_period": "Canonical registry through 2026-07-07",
                "regime_scope": "AGGREGATE_HISTORICAL_AND_LIMITED_PAPER",
                "cost_assumptions": "Per-component assumptions in canonical registry",
                "source_path": (
                    "tmp_agent/strategies/mean_reversion_eq/"
                    "trading_hive_canonical_registry_2026-07-07.json"
                ),
                "source_sha256": "8aca69f40a4e18e0afdd285158b7b6c8d3befe225afcd2e4c1b804de388004b7",
            },
            {
                "method_family": "P62_FUTURES_ORB",
                "status": "REJECTED",
                "evidence": (
                    "A live loss was reproduced in QC and no P62 quality gate was promoted; "
                    "the deployment was retained only for trace evidence."
                ),
                "limitations": ["REPRODUCED_LIVE_LOSS", "NO_QUALITY_GATE"],
                "evidence_period": "Canonical registry through 2026-07-07",
                "regime_scope": "HISTORICAL_PLUS_REPRODUCED_PAPER_LOSS",
                "cost_assumptions": "Per-component assumptions in canonical registry",
                "source_path": (
                    "tmp_agent/strategies/mean_reversion_eq/"
                    "trading_hive_canonical_registry_2026-07-07.json"
                ),
                "source_sha256": "8aca69f40a4e18e0afdd285158b7b6c8d3befe225afcd2e4c1b804de388004b7",
            },
            {
                "method_family": "LIQUID_LARGE_STRUCTURAL",
                "status": "REJECTED",
                "evidence": (
                    "The attractive aggregate result did not persist in the isolated OOS slice: "
                    "return 0.089% with Sharpe -1.899 and only five liquid-large trades."
                ),
                "limitations": ["OOS_DEGRADATION", "LOW_TRADE_COUNT"],
                "evidence_period": "Isolated OOS integration through 2026-07-08",
                "regime_scope": "ISOLATED_OUT_OF_SAMPLE",
                "cost_assumptions": "QuantConnect execution assumptions in source report",
                "source_path": (
                    "tmp_agent/strategies/mean_reversion_eq/"
                    "phase393_liquid_large_structural_hive_integration_qc_2026-07-08.md"
                ),
                "source_sha256": "9d8e80d7a47ee22ef2a634b1efce57ca766baa6b04463470459a77afb7497be4",
            },
            {
                "method_family": "PEAD_POSITIVE_GAP_LONG_H5",
                "status": "PROMISING",
                "evidence": (
                    "PEAD improved aggregate historical results and produced a small candidate "
                    "sample; it remains event-dependent and requires prospective confirmation."
                ),
                "limitations": ["SMALL_SAMPLE", "PROSPECTIVE_CONFIRMATION_REQUIRED"],
                "evidence_period": "PEAD ablation through 2026-07-09",
                "regime_scope": "HISTORICAL_ABLATION",
                "cost_assumptions": "QuantConnect execution assumptions in source report",
                "source_path": (
                    "tmp_agent/strategies/mean_reversion_eq/"
                    "phase397b_equity_pead_hive_ablation_qc_2026-07-09.md"
                ),
                "source_sha256": "c02354da0a77430c155c84520c8ff469a6623964233a402ff1c374ff5f419d1f",
            },
            {
                "method_family": "HIVE_AGGREGATE_LIVE_PAPER",
                "status": "LIVE_PAPER_NEGATIVE",
                "evidence": (
                    "The captured paper monitor was running with no current holdings or open "
                    "orders and showed negative net performance; historical component backtests "
                    "must not override this result."
                ),
                "net_pnl_usd": -736.621133,
                "account_net_profit_usd": -335.35,
                "limitations": [
                    "PAPER_NOT_LIVE_CAPITAL",
                    "COMPONENT_ATTRIBUTION_INCOMPLETE",
                    "NO_CURRENT_ACTIVITY",
                ],
                "evidence_period": "Paper snapshot at 2026-11-27T20:30:12Z",
                "regime_scope": "LIVE_PAPER_AGGREGATE",
                "cost_assumptions": "Reported paper net performance and recorded fees",
                "source_scope": "REPOSITORY_SNAPSHOT",
                "source_path": (
                    "docs/evidence/"
                    "qc_hive_live_paper_snapshot_2026-11-27T203012Z.json"
                ),
                "source_sha256": "e5e13e514bc26576f8cbde8cf337d39a146230cab81665cd49d0be1f173cb32c",
            },
        ],
        "execution_rule": (
            "Never treat this catalog as a live signal. Revalidate current regime, quote, "
            "liquidity, costs, exact contract, and IBKR feasibility before proposing an order."
        ),
    }

