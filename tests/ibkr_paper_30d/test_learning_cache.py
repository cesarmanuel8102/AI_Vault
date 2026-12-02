from __future__ import annotations

import importlib
import pytest

from ibkr_paper_30d.canonical import canonical_bytes, sha256_json
from ibkr_paper_30d.persistence import Database


def append(db, kind, document, event_id):
    db.execute(
        "INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,"
        "event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (event_id, "cycle", "invocation", 1, kind, canonical_bytes(document).decode(),
         sha256_json(document), "2026-12-02T15:00:00Z"),
    )


def accepted(db, document, identity="accepted"):
    # Real foreign-key bindings: NO_TRADE is an accepted decision, not economic input.
    raw, digest = canonical_bytes(document).decode(), sha256_json(document)
    at = "2026-12-02T14:00:00Z"
    db.execute("INSERT INTO trader_input_bundles VALUES(?,?,?,?,?)", (identity, identity, raw, digest, at))
    db.execute("INSERT INTO trader_invocations VALUES(?,?,?,?,?,?)", (identity, identity, identity, raw, digest, at))
    db.execute("INSERT INTO trader_results VALUES(?,?,?,?,?,?,?,?)", (identity, identity, identity, 1, identity, raw, digest, at))


def test_no_trade_does_not_replay_economics_but_advances_decision_watermark(tmp_path):
    module = importlib.import_module("ibkr_paper_30d.learning_cache")
    with Database.open(tmp_path / "state.db") as db:
        calls = []
        def build(db):
            calls.append(1)
            return {"actual": {"closed_trade_count": 0}}
        module.cached_economic_projection(db, builder=build)
        before = module.accepted_decision_watermark(db)
        accepted(db, {"status": "NO_TRADE", "proposal": None})
        module.cached_economic_projection(db, builder=build)
        assert len(calls) == 1
        assert module.accepted_decision_watermark(db)["last_sequence"] > before["last_sequence"]


def test_disposable_cache_storage_is_bounded_over_many_replays(tmp_path):
    module = importlib.import_module("ibkr_paper_30d.learning_cache")
    with Database.open(tmp_path / "state.db") as db:
        for index in range(12):
            append(db, "economic_hypothesis", {"proposal_sha256": str(index)}, f"hypothesis-{index}")
            module.cached_economic_projection(db, builder=lambda db: {"actual": {"closed_trade_count": index}})
        assert db.execute("SELECT COUNT(*) FROM learning_projection_cache").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM autonomous_research_events WHERE event_type='learning_projection_cache'").fetchone()[0] == 0


def test_non_economic_sleeve_event_does_not_replay_projection(tmp_path):
    module = importlib.import_module("ibkr_paper_30d.learning_cache")
    with Database.open(tmp_path / "state.db") as db:
        db.execute("CREATE TABLE sleeve_ledger_events(sequence INTEGER PRIMARY KEY, payload_json TEXT, payload_sha256 TEXT)")
        calls = []
        def build(db):
            calls.append(1)
            return {"actual": {"fees": "0"}}
        module.cached_economic_projection(db, builder=build)
        payload = {"event_type": "ACCOUNT_MARK_UPDATED", "account_equity": "1000"}
        db.execute("INSERT INTO sleeve_ledger_events VALUES(?,?,?)", (1, canonical_bytes(payload).decode(), sha256_json(payload)))
        module.cached_economic_projection(db, builder=build)
        assert len(calls) == 1


def test_cache_reuses_evidence_across_restart_but_not_relevant_new_events(tmp_path):
    module = importlib.import_module("ibkr_paper_30d.learning_cache")
    path = tmp_path / "state.db"
    calls = []
    def build(db):
        calls.append(1)
        return {"actual": {"closed_trade_count": len(calls)}}
    with Database.open(path) as db:
        assert module.cached_economic_projection(db, builder=build)["actual"]["closed_trade_count"] == 1
        append(db, "provider_attempt", {"usage": {}}, "unrelated")
        assert module.cached_economic_projection(db, builder=build)["actual"]["closed_trade_count"] == 1
    with Database.open(path) as db:
        assert module.cached_economic_projection(db, builder=build)["actual"]["closed_trade_count"] == 1
        append(db, "economic_hypothesis", {"proposal_sha256": "a" * 64}, "relevant")
        assert module.cached_economic_projection(db, builder=build)["actual"]["closed_trade_count"] == 2
    assert len(calls) == 2


def test_cache_invalidates_on_commission_adjustment_and_copies_returned_projection(tmp_path):
    module = importlib.import_module("ibkr_paper_30d.learning_cache")
    with Database.open(tmp_path / "state.db") as db:
        db.execute("CREATE TABLE sleeve_ledger_events(sequence INTEGER PRIMARY KEY, payload_json TEXT, payload_sha256 TEXT)")
        calls = []
        def build(db):
            calls.append(1)
            return {"actual": {"fees": len(calls)}}
        first = module.cached_economic_projection(db, builder=build)
        first["actual"]["fees"] = 900
        assert module.cached_economic_projection(db, builder=build)["actual"]["fees"] == 1
        payload = {"event_type": "MODEL_FILL_COMMISSION_ADJUSTED", "effective_commission_usd": "2"}
        db.execute("INSERT INTO sleeve_ledger_events VALUES(?,?,?)",
                   (1, canonical_bytes(payload).decode(), sha256_json(payload)))
        assert module.cached_economic_projection(db, builder=build)["actual"]["fees"] == 2


def test_cache_version_change_forces_full_replay_and_missing_cache_is_harmless(tmp_path):
    module = importlib.import_module("ibkr_paper_30d.learning_cache")
    with Database.open(tmp_path / "state.db") as db:
        calls = []
        def build(db):
            calls.append(1)
            return {"actual": {"closed_trade_count": 2, "fees": "3.00"}}
        a = module.cached_economic_projection(db, builder=build, calculation_version="v1")
        b = module.cached_economic_projection(db, builder=build, calculation_version="v2")
        db.execute("DELETE FROM learning_projection_cache")
        assert a == b == module.cached_economic_projection(db, builder=build, calculation_version="v2")
        assert len(calls) == 3


def test_corrupt_derived_cache_is_rejected_without_accepting_unverified_data(tmp_path):
    module = importlib.import_module("ibkr_paper_30d.learning_cache")
    with Database.open(tmp_path / "state.db") as db:
        module.cached_economic_projection(db, builder=lambda db: {"actual": {"fees": "2"}})
        db.execute("UPDATE learning_projection_cache SET payload_json='{}'")
        with pytest.raises(RuntimeError, match="CACHE_INTEGRITY_FAILED"):
            module.cached_economic_projection(db, builder=lambda db: {"actual": {"fees": "2"}})
