from __future__ import annotations

from typing import Any


def global_opportunity_policy() -> dict[str, Any]:
    """Return the model-facing, non-executing opportunity-selection policy."""

    return {
        "policy_id": "GLOBAL_OPPORTUNITY_POLICY_V1",
        "authority": "RESEARCH_AND_DECISION_PROCESS_ONLY",
        "creates_broker_authority": False,
        "preserves_model_hypothesis_choice": True,
        "priority_universe": {
            "first_complete_pass_required": True,
            "minimum_distinct_instruments": 50,
            "hard_coded_tickers": False,
            "composition": "LARGEST_PUBLIC_COMPANIES_PLUS_MAJOR_LIQUID_ETFS",
            "equity_ranking_basis": "CURRENT_MARKET_CAPITALIZATION",
            "etf_ranking_basis": [
                "AUM",
                "AVERAGE_DAILY_VOLUME",
                "EXECUTABLE_SPREAD",
            ],
            "source_and_as_of_required": True,
            "persist_and_reuse_while_fresh": True,
            "expansion_beyond_priority_universe": "MODEL_AUTONOMOUS",
            "interpretation": (
                "Complete the broad priority pass before claiming that the regular "
                "opportunity set lacks a superior candidate. The pass is a search "
                "priority, not a required ticker list, strategy, trade, or exposure."
            ),
        },
        "instrument_preference": {
            "preferred_family": "OPTIONS",
            "mandatory": False,
            "defined_risk_multileg_allowed": True,
            "feasibility_requirements": [
                "EXACT_CONTRACT_IDENTITY",
                "CURRENT_EXPIRY_STRIKE_RIGHT_AND_MULTIPLIER",
                "CURRENT_BID_ASK_AND_LIQUIDITY",
                "BOUNDED_MAXIMUM_LOSS",
                "DEFINED_EXIT_PATH",
                "BUYING_POWER_AND_BROKER_WHAT_IF",
                "COSTS_AND_SLIPPAGE_INCLUDED",
                "POSITIVE_UNCERTAINTY_ADJUSTED_AFTER_COST_EXPECTANCY",
                "SUPERIOR_OR_COMPLEMENTARY_TO_DIRECT_INSTRUMENT",
            ],
            "fallback_comparison_required_if_options_infeasible": True,
            "fallback_families": ["STK", "ETF", "FUT", "CRYPTO", "OTHER_AUTHORIZED"],
            "option_infeasibility_alone_justifies_no_trade": False,
            "interpretation": (
                "Evaluate an option or defined-risk option structure first when current "
                "chain data makes comparison possible. Prefer it only when its executable "
                "economics and bounded payoff dominate the relevant fallback. Otherwise "
                "compare authorized direct instruments immediately."
            ),
        },
        "selection_method": {
            "method_id": "GLOBAL_OPPORTUNITY_SELECTION_V1",
            "weights": "MODEL_AUTHORED",
            "comparison_dimensions": [
                "EXECUTABLE_DATA_QUALITY",
                "EDGE_EVIDENCE_QUALITY_AND_REGIME_RELEVANCE",
                "AFTER_COST_EXPECTED_VALUE",
                "DOWNSIDE_AND_TAIL_LOSS",
                "CAPITAL_EFFICIENCY",
                "TIMING_AND_FRESHNESS",
                "OPPORTUNITY_COST_VERSUS_CASH_AND_OTHER_CANDIDATES",
            ],
            "persist_validation_when_useful": True,
            "validation_preference": (
                "CHRONOLOGICAL_OUT_OF_SAMPLE_COST_AWARE_AND_REGIME_AWARE"
            ),
            "reuse_when_applicable": True,
            "departure_requires_explanation": True,
            "model_may_refine_method": True,
            "host_selects_candidate": False,
        },
        "two_speed_path": {
            "discovery": "BROAD_SEARCH_PRIORS_RANKING_AND_CANDIDATE_PREPARATION",
            "fast_activation_trigger": "EXACT_BROKER_FEASIBILITY_REQUEST",
            "fast_activation_scope": (
                "EXACT_CANDIDATE_REFRESH_WHAT_IF_FINALIZE_OR_REJECT_ONLY"
            ),
            "broad_research_after_activation": "DEFER_TO_LATER_CYCLE",
            "latency_targets_seconds": {
                "STK_ETF_CRYPTO": 30,
                "SINGLE_OPTION": 45,
                "OPTION_BAG": 60,
            },
            "latency_target_is_authority": False,
            "stale_evidence_still_fails_closed": True,
        },
    }

