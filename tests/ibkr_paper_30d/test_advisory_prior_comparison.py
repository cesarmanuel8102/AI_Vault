from __future__ import annotations

from ibkr_paper_30d.canonical import canonical_bytes, sha256_json
from ibkr_paper_30d.decision_diagnostics import build_advisory_prior_comparison
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.reporting import build_advisory_prior_report


def _insert_cycle(
    db: Database,
    *,
    cycle: str,
    created: str,
    decision: str,
    regular_equity: str,
    continuous_equity: str,
    requests: int,
    scanners: int,
    symbols: list[str],
    attributed: bool,
    include_telemetry: bool = True,
) -> None:
    bundle = {
        "decision_cycle_id": cycle,
        "multi_sleeve_portfolio": {
            "sleeves": {
                "regular": {"equity_usd": regular_equity},
                "continuous": {"equity_usd": continuous_equity},
            }
        },
    }
    invocation = {"invocation_id": f"inv-{cycle}"}
    result = {
        "decision_cycle_id": cycle,
        "accepted": True,
        "decision": decision,
        "proposal": {"symbol": "SPY"} if decision == "PROPOSE_TRADE" else None,
    }
    db.execute(
        "INSERT INTO trader_input_bundles(bundle_id,decision_cycle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?)",
        (f"bundle-{cycle}", cycle, canonical_bytes(bundle).decode(), sha256_json(bundle), created),
    )
    db.execute(
        "INSERT INTO trader_invocations(invocation_id,decision_cycle_id,bundle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?)",
        (f"inv-{cycle}", cycle, f"bundle-{cycle}", canonical_bytes(invocation).decode(), sha256_json(invocation), created),
    )
    db.execute(
        "INSERT INTO trader_results(result_id,invocation_id,decision_cycle_id,accepted,accepted_cycle_key,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (f"result-{cycle}", f"inv-{cycle}", cycle, 1, cycle, canonical_bytes(result).decode(), sha256_json(result), created),
    )
    telemetry = {
        "decision_cycle_id": cycle,
        "invocation_id": f"inv-{cycle}",
        "round": 1,
        "event_type": "research_telemetry_summary",
        "event": {
            "schema": "CODEX_RESEARCH_TELEMETRY_V1",
            "telemetry_source": "SYSTEM_GENERATED",
            "research_requests_executed": requests,
            "scanner_queries": scanners,
            "symbols_examined": symbols,
        },
    }
    if include_telemetry:
        db.execute(
            "INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            (f"telemetry-{cycle}", cycle, f"inv-{cycle}", 1, "research_telemetry_summary", canonical_bytes(telemetry).decode(), sha256_json(telemetry), created),
        )
    if attributed:
        attribution = {
            "decision_cycle_id": cycle,
            "invocation_id": f"inv-{cycle}",
            "round": 1,
            "event_type": "research_prior_attribution",
            "event": {
                "schema": "CODEX_ADVISORY_PRIOR_ATTRIBUTION_V1",
                "prior_id": "TRADING_SKILL_KITS_ADVISORY_V1",
                "status": "CONSIDERED",
            },
        }
        db.execute(
            "INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            (f"attribution-{cycle}", cycle, f"inv-{cycle}", 1, "research_prior_attribution", canonical_bytes(attribution).decode(), sha256_json(attribution), created),
        )


def test_advisory_prior_comparison_uses_equal_nonoverlapping_accepted_cycles(tmp_path):
    with Database.open(tmp_path / "comparison.sqlite3") as db:
        _insert_cycle(db, cycle="b1", created="2026-11-22T10:00:00Z", decision="NO_TRADE", regular_equity="100.00", continuous_equity="200.00", requests=1, scanners=0, symbols=["A"], attributed=False)
        _insert_cycle(db, cycle="b2", created="2026-11-22T10:05:00Z", decision="NO_TRADE", regular_equity="101.00", continuous_equity="199.00", requests=2, scanners=1, symbols=["B"], attributed=False)
        _insert_cycle(db, cycle="p1", created="2026-11-23T10:00:00Z", decision="PROPOSE_TRADE", regular_equity="102.00", continuous_equity="201.00", requests=4, scanners=2, symbols=["SPY", "QQQ"], attributed=True)
        _insert_cycle(db, cycle="p2", created="2026-11-23T10:05:00Z", decision="NO_TRADE", regular_equity="103.50", continuous_equity="203.00", requests=6, scanners=2, symbols=["IWM", "XLE"], attributed=True)

        comparison = build_advisory_prior_comparison(db)

    assert comparison["schema"] == "CODEX_ADVISORY_PRIOR_COMPARISON_V1"
    assert comparison["policy_effect"] == "NONE_ADVISORY_ONLY"
    assert comparison["baseline"]["accepted_cycle_count"] == 2
    assert comparison["post_prior"]["accepted_cycle_count"] == 2
    assert set(comparison["baseline"]["decision_cycle_ids"]).isdisjoint(
        comparison["post_prior"]["decision_cycle_ids"]
    )
    assert comparison["baseline"]["decision_counts"] == {"NO_TRADE": 2}
    assert comparison["post_prior"]["decision_counts"] == {
        "NO_TRADE": 1,
        "PROPOSE_TRADE": 1,
    }
    assert comparison["post_prior"]["research"]["average_requests_per_cycle"] == "5.00"
    assert comparison["post_prior"]["research"]["distinct_symbols_examined"] == 4
    assert comparison["post_prior"]["sleeves"]["REGULAR_SLEEVE"][
        "mark_to_market_equity_change_usd"
    ] == "1.50"
    assert comparison["post_prior"]["sleeves"]["CONTINUOUS_SLEEVE"][
        "mark_to_market_equity_change_usd"
    ] == "2.00"


def test_advisory_prior_report_labels_observation_and_not_causation(tmp_path):
    with Database.open(tmp_path / "comparison.sqlite3") as db:
        comparison = build_advisory_prior_comparison(db)

    report = build_advisory_prior_report(comparison)

    assert report["policy_effect"] == "NONE_ADVISORY_ONLY"
    assert report["causal_claim"] == "NOT_ESTABLISHED"
    assert report["economic_metric"] == "MARK_TO_MARKET_EQUITY_CHANGE_NOT_REALIZED_PNL"


def test_rejected_retry_events_cannot_classify_or_contaminate_accepted_invocation(tmp_path):
    with Database.open(tmp_path / "comparison.sqlite3") as db:
        _insert_cycle(db, cycle="base", created="2026-11-22T10:00:00Z", decision="NO_TRADE", regular_equity="100", continuous_equity="100", requests=1, scanners=0, symbols=["A"], attributed=False)
        _insert_cycle(db, cycle="post", created="2026-11-23T10:00:00Z", decision="NO_TRADE", regular_equity="101", continuous_equity="101", requests=2, scanners=0, symbols=["SPY"], attributed=True)
        rejected_invocation = {"invocation_id": "rejected-post"}
        rejected_result = {"decision_cycle_id": "post", "accepted": False, "decision": "NO_TRADE"}
        db.execute(
            "INSERT INTO trader_invocations(invocation_id,decision_cycle_id,bundle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?)",
            ("rejected-post", "post", "bundle-post", canonical_bytes(rejected_invocation).decode(), sha256_json(rejected_invocation), "2026-11-23T09:59:00Z"),
        )
        db.execute(
            "INSERT INTO trader_results(result_id,invocation_id,decision_cycle_id,accepted,accepted_cycle_key,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            ("rejected-result-post", "rejected-post", "post", 0, None, canonical_bytes(rejected_result).decode(), sha256_json(rejected_result), "2026-11-23T09:59:01Z"),
        )
        fake_telemetry = {
            "decision_cycle_id": "post", "invocation_id": "rejected-post", "round": 1,
            "event_type": "research_telemetry_summary",
            "event": {"telemetry_source": "SYSTEM_GENERATED", "research_requests_executed": 999, "scanner_queries": 999, "symbols_examined": ["FAKE"]},
        }
        db.execute(
            "INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            ("fake-telemetry", "post", "rejected-post", 1, "research_telemetry_summary", canonical_bytes(fake_telemetry).decode(), sha256_json(fake_telemetry), "2026-11-23T09:59:02Z"),
        )

        comparison = build_advisory_prior_comparison(db)

    assert comparison["status"] == "COMPARABLE"
    assert comparison["post_prior"]["research"]["average_requests_per_cycle"] == "2.00"
    assert comparison["post_prior"]["research"]["distinct_symbols_examined"] == 1


def test_missing_telemetry_is_unavailable_not_zero(tmp_path):
    with Database.open(tmp_path / "comparison.sqlite3") as db:
        _insert_cycle(db, cycle="base", created="2026-11-22T10:00:00Z", decision="NO_TRADE", regular_equity="100", continuous_equity="100", requests=1, scanners=0, symbols=["A"], attributed=False)
        _insert_cycle(db, cycle="post", created="2026-11-23T10:00:00Z", decision="NO_TRADE", regular_equity="101", continuous_equity="101", requests=0, scanners=0, symbols=[], attributed=True, include_telemetry=False)

        comparison = build_advisory_prior_comparison(db)

    research = comparison["post_prior"]["research"]
    assert comparison["status"] == "EVIDENCE_INCOMPLETE"
    assert research["status"] == "UNAVAILABLE_INCOMPLETE_TELEMETRY"
    assert research["missing_cycle_count"] == 1
    assert research["average_requests_per_cycle"] is None
    assert research["average_scanner_queries_per_cycle"] is None


def test_rejected_invocation_attribution_does_not_start_post_prior_window(tmp_path):
    with Database.open(tmp_path / "comparison.sqlite3") as db:
        _insert_cycle(db, cycle="accepted", created="2026-11-23T10:00:00Z", decision="NO_TRADE", regular_equity="100", continuous_equity="100", requests=1, scanners=0, symbols=["SPY"], attributed=False)
        rejected_invocation = {"invocation_id": "rejected-accepted"}
        rejected_result = {"decision_cycle_id": "accepted", "accepted": False, "decision": "NO_TRADE"}
        rejected_attribution = {
            "decision_cycle_id": "accepted", "invocation_id": "rejected-accepted", "round": 1,
            "event_type": "research_prior_attribution",
            "event": {"schema": "CODEX_ADVISORY_PRIOR_ATTRIBUTION_V1", "prior_id": "TRADING_SKILL_KITS_ADVISORY_V1", "status": "CONSIDERED"},
        }
        db.execute(
            "INSERT INTO trader_invocations(invocation_id,decision_cycle_id,bundle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?)",
            ("rejected-accepted", "accepted", "bundle-accepted", canonical_bytes(rejected_invocation).decode(), sha256_json(rejected_invocation), "2026-11-23T09:59:00Z"),
        )
        db.execute(
            "INSERT INTO trader_results(result_id,invocation_id,decision_cycle_id,accepted,accepted_cycle_key,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            ("rejected-result", "rejected-accepted", "accepted", 0, None, canonical_bytes(rejected_result).decode(), sha256_json(rejected_result), "2026-11-23T09:59:01Z"),
        )
        db.execute(
            "INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            ("rejected-attribution", "accepted", "rejected-accepted", 1, "research_prior_attribution", canonical_bytes(rejected_attribution).decode(), sha256_json(rejected_attribution), "2026-11-23T09:59:02Z"),
        )

        comparison = build_advisory_prior_comparison(db)

    assert comparison["status"] == "AWAITING_POST_PRIOR_ACCEPTED_CYCLE"
    assert comparison["post_prior"]["accepted_cycle_count"] == 0
