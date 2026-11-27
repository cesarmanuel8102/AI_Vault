from __future__ import annotations

from ibkr_paper_30d.global_opportunity_policy import global_opportunity_policy
from ibkr_paper_30d.hive_research_prior import hive_research_prior


def test_priority_universe_is_dynamic_broad_and_expansible() -> None:
    policy = global_opportunity_policy()
    universe = policy["priority_universe"]

    assert universe["first_complete_pass_required"] is True
    assert universe["minimum_distinct_instruments"] == 50
    assert universe["hard_coded_tickers"] is False
    assert universe["equity_ranking_basis"] == "CURRENT_MARKET_CAPITALIZATION"
    assert universe["etf_ranking_basis"] == ["AUM", "AVERAGE_DAILY_VOLUME", "EXECUTABLE_SPREAD"]
    assert universe["expansion_beyond_priority_universe"] == "MODEL_AUTONOMOUS"
    assert universe["source_and_as_of_required"] is True


def test_options_are_preferred_only_when_feasible_and_superior() -> None:
    preference = global_opportunity_policy()["instrument_preference"]

    assert preference["preferred_family"] == "OPTIONS"
    assert preference["mandatory"] is False
    assert preference["defined_risk_multileg_allowed"] is True
    assert set(preference["feasibility_requirements"]) >= {
        "EXACT_CONTRACT_IDENTITY",
        "CURRENT_BID_ASK_AND_LIQUIDITY",
        "BOUNDED_MAXIMUM_LOSS",
        "BUYING_POWER_AND_BROKER_WHAT_IF",
        "POSITIVE_UNCERTAINTY_ADJUSTED_AFTER_COST_EXPECTANCY",
    }
    assert preference["fallback_comparison_required_if_options_infeasible"] is True
    assert "STK" in preference["fallback_families"]
    assert "ETF" in preference["fallback_families"]
    assert "CRYPTO" in preference["fallback_families"]
    assert preference["option_infeasibility_alone_justifies_no_trade"] is False


def test_global_method_is_repeatable_but_model_owned() -> None:
    method = global_opportunity_policy()["selection_method"]

    assert method["method_id"] == "GLOBAL_OPPORTUNITY_SELECTION_V1"
    assert method["weights"] == "MODEL_AUTHORED"
    assert method["persist_validation_when_useful"] is True
    assert method["reuse_when_applicable"] is True
    assert method["departure_requires_explanation"] is True
    assert set(method["comparison_dimensions"]) >= {
        "EXECUTABLE_DATA_QUALITY",
        "AFTER_COST_EXPECTED_VALUE",
        "DOWNSIDE_AND_TAIL_LOSS",
        "CAPITAL_EFFICIENCY",
        "TIMING_AND_FRESHNESS",
        "OPPORTUNITY_COST_VERSUS_CASH_AND_OTHER_CANDIDATES",
    }


def test_hive_prior_is_self_contained_advisory_and_keeps_negative_evidence() -> None:
    prior = hive_research_prior()

    assert prior["prior_id"] == "QUANTCONNECT_HIVE_EVIDENCE_V1"
    assert prior["authority"] == "ADVISORY_NON_BINDING"
    assert prior["current_executable_evidence"] is False
    assert prior["grants_broker_authority"] is False
    assert prior["requires_trade"] is False
    statuses = {item["status"] for item in prior["entries"]}
    assert {"PROMISING", "REJECTED", "INCONCLUSIVE", "LIVE_PAPER_NEGATIVE"} <= statuses
    assert all(len(item["source_sha256"]) == 64 for item in prior["entries"])
    assert any(item["method_family"] == "BPE_EARNINGS_BULL_PUT" for item in prior["entries"])
    assert any(item["method_family"] == "P62_FUTURES_ORB" and item["status"] == "REJECTED" for item in prior["entries"])
    live = next(item for item in prior["entries"] if item["status"] == "LIVE_PAPER_NEGATIVE")
    assert live["net_pnl_usd"] < 0

