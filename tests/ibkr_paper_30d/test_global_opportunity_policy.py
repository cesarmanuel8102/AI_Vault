from __future__ import annotations

import hashlib
from pathlib import Path

from ibkr_paper_30d.global_opportunity_policy import global_opportunity_policy
from ibkr_paper_30d.hive_research_prior import hive_research_prior
from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider
from ibkr_paper_30d.trader_invocation import InvocationRequest, TraderInputBundle


def _prompt() -> dict:
    bundle = TraderInputBundle(
        decision_cycle_id="cycle-global-policy",
        utc_timestamp="2026-11-27T14:35:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": "20000.00"},
        broker_account_snapshot={"buying_power": "20000.00"},
        positions_snapshot=[],
        open_orders_snapshot=[],
        risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
        kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"},
        candidate_screen_results=[],
        relevant_previous_immutable_decisions=[],
        process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1",
        benchmark_state={},
    )
    request = InvocationRequest(
        decision_cycle_id=bundle.decision_cycle_id,
        invocation_id="inv-global-policy",
        utc_timestamp="2026-11-27T14:35:01Z",
        requested_model="gpt-5.6-sol",
        actual_model="gpt-5.6-sol",
        model_configuration={"mode": "autonomous_research"},
        reasoning_effort="max",
        input_bundle_sha256=bundle.sha256,
        risk_policy_version="AGGRESSIVE_CAPITAL_BOUNDARY_V1",
        experiment_id="paper-successor",
        invocation_trigger="SCHEDULED_SCAN",
        timeout_seconds=600,
    )
    return CodexAutonomousCLIProvider._prompt_payload(request, bundle, [], [])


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
    assert all(item.get("evidence_period") for item in prior["entries"])
    assert all(item.get("regime_scope") for item in prior["entries"])
    assert all(item.get("cost_assumptions") for item in prior["entries"])
    assert any(item["method_family"] == "BPE_EARNINGS_BULL_PUT" for item in prior["entries"])
    assert any(item["method_family"] == "P62_FUTURES_ORB" and item["status"] == "REJECTED" for item in prior["entries"])
    live = next(item for item in prior["entries"] if item["status"] == "LIVE_PAPER_NEGATIVE")
    assert live["net_pnl_usd"] < 0


def test_hive_prior_hashes_match_available_canonical_sources() -> None:
    external_source_root = Path("C:/AI_VAULT")
    repository_root = Path(__file__).resolve().parents[2]
    for item in hive_research_prior()["entries"]:
        source_scope = item.get("source_scope", "EXTERNAL_AI_VAULT")
        if source_scope == "EXTERNAL_AI_VAULT":
            if not external_source_root.is_dir():
                continue
            source = external_source_root / item["source_path"]
        else:
            assert source_scope == "REPOSITORY_SNAPSHOT"
            source = repository_root / item["source_path"]
        assert source.is_file(), source
        assert hashlib.sha256(source.read_bytes()).hexdigest() == item["source_sha256"]


def test_prompt_exposes_policy_and_hive_without_granting_authority() -> None:
    payload = _prompt()

    assert payload["global_opportunity_policy"] == global_opportunity_policy()
    assert payload["research_priors"]["quantconnect_hive"] == hive_research_prior()
    assert payload["global_opportunity_policy"]["creates_broker_authority"] is False
    assert payload["research_priors"]["quantconnect_hive"]["grants_broker_authority"] is False


def test_prompt_makes_priority_search_and_option_fallback_explicit() -> None:
    payload = _prompt()
    instruction = payload["mandate"]["instruction"].lower()

    assert "at least 50 distinct instruments" in instruction
    assert "largest public companies" in instruction
    assert "major liquid etfs" in instruction
    assert "evaluate options first" in instruction
    assert "option infeasibility alone" in instruction
    assert "does not require an option trade" in instruction
    assert "not merely one convenient fallback" in instruction
    assert payload["mandate"]["predefined_symbol_universe"] is False
    assert payload["mandate"]["predefined_strategy_family"] is False


def test_prompt_requires_global_comparison_method_without_host_selected_weights() -> None:
    payload = _prompt()
    instruction = payload["mandate"]["instruction"].lower()
    method = payload["global_opportunity_policy"]["selection_method"]

    assert "global_opportunity_selection_v1" in instruction
    assert "reuse it when applicable" in instruction
    assert "explain why it is not applicable" in instruction
    assert method["weights"] == "MODEL_AUTHORED"
    assert method["host_selects_candidate"] is False

