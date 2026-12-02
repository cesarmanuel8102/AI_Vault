from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from ibkr_paper_30d import research_telemetry
from ibkr_paper_30d.autonomous_research import (
    InformationGapResolution,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
)
from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.economic_feedback import build_economic_feedback_policy, validate_economic_feedback_turn
from ibkr_paper_30d.multi_universe_models import ProductFamilyKey
from test_economic_feedback import (
    _gap, _no_trade, _process_observation, _process_observation_with_prior_gap,
    _projection, _quality_accountability, _research_result, _v4_bundle,
)
from test_autonomous_state import _persist_completed_cycle, builder, FakeToolbox
from ibkr_paper_30d.persistence import Database


def host_scope_bundle(security_type="FUT", sleeves=("CONTINUOUS_SLEEVE",)):
    family = ProductFamilyKey(
        security_type=security_type, venue_or_routing="CME" if security_type == "FUT" else "IDEALPRO",
        quantity_semantics="CONTRACTS", order_representation="DIRECT", lifecycle_behavior="BROKER_MANAGED",
    )
    sha = family.sha256
    bundle = _v4_bundle()
    portfolio = dict(bundle.multi_sleeve_portfolio)
    portfolio["entry_eligibility"] = {
        name: {"status": "PASS", "eligible_family_sha256": [sha] if name in sleeves else []}
        for name in research_telemetry.SLEEVES
    }
    return bundle.model_copy(update={
        "multi_sleeve_portfolio": portfolio,
        "product_capability_snapshot": {
            "families": [{"family": family.model_dump(mode="json"), "family_sha256": sha, "executable": True}],
            "authenticated_sessions": {
                sha: {"authenticated": True, "tradable_now": True, "eligible_sleeves": list(sleeves)},
            },
        },
    })


def price_quote(*, contract=None):
    return {
        "contract": contract or {"conId": 42, "symbol": "ES", "secType": "FUT", "exchange": "CME"},
        "bid": "100", "ask": "101", "market_data_type": 1,
        "captured_at_utc": "2026-11-27T20:00:00Z",
        "market_timestamp_utc": "2026-11-27T19:59:59Z",
        "price_time_evidence": [{
            "price_source": "bid_ask", "source": "BROKER_PRICE_EVENT",
            "source_time_utc": "2026-11-27T19:59:59Z", "bid": "100", "ask": "101",
        }],
    }


def _history_result(*, last_day=date(2026, 11, 27), bar_size="1 day"):
    event = _research_result("history", tool="HISTORICAL_BARS")
    event["payload"]["data"] = {
        "contract": {"conId": 1, "symbol": "SPY", "secType": "STK", "exchange": "SMART"},
        "captured_at_utc": "2026-11-27T20:00:00Z",
        "bars": [{"date": (last_day - timedelta(days=index)).isoformat(), "close": 100} for index in range(60)],
    }
    provenance = {"type": "source_provenance", "payload": {
        "request_id": "history", "query": {"symbol": "SPY", "bar_size": bar_size},
        "received_at_utc": "2026-11-27T20:00:00Z", "payload_sha256": sha256_json(event["payload"]["data"]),
    }}
    return [event, provenance]


def _gap_resolution_check(history, *, requirements=None, refs=None):
    observation = _process_observation_with_prior_gap()
    gap = observation["information_quality_obligations"]["sleeves"]["REGULAR_SLEEVE"]["unresolved_gaps"][0]
    gap.update({
        "required_information": "Latest 60 daily historical bars",
        "instrument_scope": "SPY", "timeframe": "Current session in November 2026",
        "history_depth": "60 bars", "resolution": "daily",
        "freshness_requirement": "Latest completed daily bar",
        **(requirements or {}),
    })
    accountability = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",))
    regular = accountability.sleeves[0].model_copy(update={"resolved_information_gaps": [InformationGapResolution(
        gap_id="fresh-chain", resolution_summary="Requested data acquired.",
        resolution_evidence_refs=refs or ["history"],
    )]})
    turn = _no_trade(accountability.model_copy(update={"sleeves": [regular, accountability.sleeves[1]]}))
    return validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), observation), history=history, bundle=_v4_bundle(),
    )


@pytest.mark.parametrize("last_day,bar_size,timeframe", [
    (date(2010, 11, 27), "1 day", "Current session in November 2026"),
    (date(2026, 11, 27), "5 mins", "Current session in November 2026"),
    (date(2026, 11, 27), "1 day", "2026-09-01 through 2026-11-27"),
])
def test_review_gap_requires_actual_interval_and_resolution(last_day, bar_size, timeframe):
    assert _gap_resolution_check(_history_result(last_day=last_day, bar_size=bar_size), requirements={"timeframe": timeframe}) == (
        "INFORMATION_GAP_RESOLUTION_UNSUPPORTED:REGULAR_SLEEVE:fresh-chain"
    )


def test_review_latest_daily_history_with_matching_dates_and_resolution_resolves():
    assert _gap_resolution_check(_history_result()) is None


def test_review_bar_count_in_the_recorded_need_cannot_be_ignored():
    assert _gap_resolution_check(_history_result(), requirements={
        "required_information": "Latest 120 daily historical bars", "history_depth": "Current chronological history",
    }) == "INFORMATION_GAP_RESOLUTION_UNSUPPORTED:REGULAR_SLEEVE:fresh-chain"


def test_review_compound_need_cannot_be_resolved_by_its_first_component_only():
    assert _gap_resolution_check([_research_result("chain", tool="OPTION_CHAIN")], requirements={
        "required_information": "Current option chain with executable bid and ask plus historical bars",
        "resolution": "Per contract quote and daily history",
    }, refs=["chain"]) == "INFORMATION_GAP_RESOLUTION_UNSUPPORTED:REGULAR_SLEEVE:fresh-chain"


def test_review_research_received_after_bundle_creation_is_not_future_data():
    chain = _research_result("chain", tool="OPTION_CHAIN")
    chain["payload"]["data"]["captured_at_utc"] = "2026-11-27T20:01:00Z"
    assert _gap_resolution_check([chain], requirements={
        "required_information": "Current option chain", "history_depth": "Current chain",
        "resolution": "Per strike and expiration", "freshness_requirement": "No older than 30 seconds",
    }, refs=["chain"]) is None


def test_review_compound_need_resolves_when_all_components_are_verified():
    quote = _research_result("quote", tool="QUOTE")
    quote["payload"]["data"] = price_quote(contract={"conId": 1, "symbol": "SPY", "secType": "STK", "exchange": "SMART"})
    assert _gap_resolution_check([_research_result("chain", tool="OPTION_CHAIN"), quote, *_history_result()], requirements={
        "required_information": "Current option chain with executable bid and ask plus historical bars",
        "resolution": "Per contract quote and daily history",
    }, refs=["chain", "quote", "history"]) is None


def test_review_unverifiable_gap_can_remain_not_economic_without_more_requests():
    gap = _gap("NOT_ECONOMIC_TO_ACQUIRE", rationale="The acquisition cost exceeds the bounded decision value.")
    turn = _no_trade(_quality_accountability(gap=gap, evidence_refs=("bundle:market_data_snapshot",)))
    assert validate_economic_feedback_turn(
        turn, build_economic_feedback_policy(_projection(), _process_observation(0)), bundle=_v4_bundle(),
    ) is None


@pytest.mark.parametrize("update", [
    {"price_time_evidence": []},
    {"price_time_evidence": [{"price_source": "last", "price": "100", "source": "BROKER_PRICE_EVENT", "source_time_utc": "2026-11-27T19:59:59Z"}]},
    {"price_time_evidence": [{"price_source": "bid_ask", "bid": "99", "ask": "101", "source": "BROKER_PRICE_EVENT", "source_time_utc": "2026-11-27T19:59:59Z"}]},
    {"price_time_evidence": [{"price_source": "bid_ask", "bid": "100", "ask": "101", "source": "TRANSPORT_RECEIPT", "source_time_utc": "2026-11-27T19:59:59Z"}]},
])
def test_review_transport_or_unlinked_time_cannot_make_a_quote_executable(update):
    assert research_telemetry.usable_quote_evidence({**price_quote(), **update}) is False


def test_review_matching_broker_price_time_supports_executable_quote():
    data = price_quote()
    data.pop("market_timestamp_utc")
    assert research_telemetry.usable_quote_evidence(data) is True


@pytest.mark.parametrize("security_type,symbol,venue", [("FUT", "ES", "CME"), ("CASH", "EUR", "IDEALPRO")])
def test_review_host_capability_assigns_futures_and_fx_to_continuous(security_type, symbol, venue):
    request = ResearchRequest(request_id="history", tool=ResearchTool.HISTORICAL_BARS, arguments={"symbol": symbol}, purpose="Research")
    result = ResearchResult(request_id="history", tool=ResearchTool.HISTORICAL_BARS, success=True, data={
        "contract": {"conId": 42, "symbol": symbol, "secType": security_type, "exchange": venue},
        "bars": [{"date": "2026-11-27", "close": 100}],
    })
    result = research_telemetry.attach_research_sleeve_context(request, result, host_scope_bundle(security_type))
    accumulator = research_telemetry.ResearchTelemetryAccumulator()
    accumulator.observe_result(result)
    assert accumulator.summary()["candidates_generated_by_sleeve"] == {"REGULAR_SLEEVE": 0, "CONTINUOUS_SLEEVE": 1}


def test_review_missing_or_ambiguous_host_attribution_is_unknown_progress():
    for bundle in (_v4_bundle(), host_scope_bundle(sleeves=research_telemetry.SLEEVES)):
        request = ResearchRequest(request_id="quote", tool=ResearchTool.QUOTE, arguments={}, purpose="Research")
        result = ResearchResult(request_id="quote", tool=ResearchTool.QUOTE, success=True, data=price_quote())
        result = research_telemetry.attach_research_sleeve_context(request, result, bundle)
        accumulator = research_telemetry.ResearchTelemetryAccumulator()
        accumulator.observe_result(result)
        summary = accumulator.summary()
        assert summary["candidates_generated_by_sleeve"] == {"REGULAR_SLEEVE": 0, "CONTINUOUS_SLEEVE": 0}
        assert summary["candidate_progress_status_by_sleeve"] == {"REGULAR_SLEEVE": "UNKNOWN", "CONTINUOUS_SLEEVE": "UNKNOWN"}


def test_review_security_type_or_model_label_does_not_establish_host_scope():
    assert research_telemetry.evidence_sleeve({**price_quote(), "validated_proposal": {"capital_sleeve": "REGULAR_SLEEVE"}}) is None


@pytest.mark.parametrize("scope,expected,corrupt_latest", [
    ("USABLE_EVIDENCE_BY_HOST_SLEEVE_V2", 3, False),
    ("USABLE_EVIDENCE_BY_SLEEVE_V1", 0, False),
    ("USABLE_EVIDENCE_BY_HOST_SLEEVE_V2", 0, True),
])
def test_review_unknown_or_legacy_scope_cannot_form_false_stagnation_streak(tmp_path, scope, expected, corrupt_latest):
    with Database.open(tmp_path / "scope-stagnation.sqlite3") as db:
        for index in range(1, 8):
            _persist_completed_cycle(
                db, index=index, trigger="SCHEDULED_SCAN", decision="NO_TRADE", accepted=True,
                symbols=[], tools=["HISTORICAL_BARS"],
                final_hash_override="0" * 64 if corrupt_latest and index == 7 else None,
                candidate_counts={name: 0 for name in research_telemetry.SLEEVES},
                eligible_sleeves=list(research_telemetry.SLEEVES), candidate_progress_scope=scope,
                candidate_progress_status={name: "UNKNOWN" if index == 4 else "KNOWN" for name in research_telemetry.SLEEVES},
            )
        observation = builder(db, FakeToolbox())._process_observation(positions_snapshot=[], equity=Decimal("1000"))
    assert observation.get("consecutive_cycles_with_no_candidates_by_sleeve") == {
        name: expected for name in research_telemetry.SLEEVES
    }
    assert build_economic_feedback_policy(_projection(), observation)["adaptation_required"] is False


@pytest.mark.parametrize("claim_sleeve,expected", [
    ("CONTINUOUS_SLEEVE", None),
    ("REGULAR_SLEEVE", "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:quote"),
])
def test_review_executable_claim_uses_host_scope(claim_sleeve, expected):
    accountability = _quality_accountability(evidence_refs=("bundle:market_data_snapshot",), symbols=["ES"])
    sleeves = []
    for sleeve in accountability.sleeves:
        if sleeve.capital_sleeve.value == claim_sleeve:
            method = sleeve.method_family_assessments[0].model_copy(update={"evidence_refs": ["quote"], "after_cost_evidence": "EXECUTABLE"})
            sleeve = sleeve.model_copy(update={"method_family_assessments": [method]})
        sleeves.append(sleeve)
    result = _research_result("quote", tool="QUOTE")
    result["payload"]["data"] = price_quote()
    assert validate_economic_feedback_turn(
        _no_trade(accountability.model_copy(update={"sleeves": sleeves})),
        build_economic_feedback_policy(_projection(), _process_observation(0)),
        history=[result], bundle=host_scope_bundle(),
    ) == expected
