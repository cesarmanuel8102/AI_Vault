"""Disposable economic projection cache keyed by canonical source watermarks."""
from __future__ import annotations

import json
from copy import deepcopy
from typing import Any, Callable

from .canonical import canonical_bytes, sha256_json
from .decision_diagnostics import EconomicLearningIntegrityError
from .repositories import utc_now

CALCULATION_VERSION = "DAY1_ECONOMIC_REPLAY_V3"
_SOURCES = {
    "trader_results": "accepted=1 AND json_type(payload_json,'$.proposal')='object'",
    "experiment_order_registry": "1=1",
    "sleeve_ledger_events": "json_extract(payload_json,'$.event_type') IN ('MODEL_FILL_IMPORTED','MODEL_FILL_COMMISSION_ADJUSTED')",
    "contract_ownership_events": "1=1",
    "autonomous_research_events": "event_type IN ('economic_hypothesis','shadow_candidate_observation','shadow_candidate_outcome')",
}


def _watermark(db: Any, table: str, condition: str) -> dict[str, Any]:
    count, last = db.execute(f"SELECT COUNT(*),MAX(rowid) FROM {table} WHERE {condition}").fetchone()
    row = db.execute(f"SELECT payload_json,payload_sha256 FROM {table} WHERE rowid=?", (last,)).fetchone() if last else None
    digest = None
    if row:
        try:
            payload = json.loads(row[0])
            digest = sha256_json(payload)
        except (ValueError, TypeError) as exc:
            raise EconomicLearningIntegrityError("LEARNING_SOURCE_HEAD_INVALID") from exc
        if digest != row[1]:
            raise EconomicLearningIntegrityError("LEARNING_SOURCE_HEAD_HASH_MISMATCH")
    return {"count": count, "last_sequence": last or 0, "last_payload_sha256": digest}


def accepted_decision_watermark(db: Any) -> dict[str, Any]:
    """Trial eligibility observes all decisions, independently of economic caching."""
    return _watermark(db, "trader_results", "accepted=1")


def source_watermarks(db: Any) -> dict[str, Any]:
    present = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    result = {}
    for table, condition in _SOURCES.items():
        if table not in present:
            result[table] = None
            continue
        result[table] = _watermark(db, table, condition)
    return result


def cached_economic_projection(db: Any, *, builder: Callable, calculation_version: str = CALCULATION_VERSION) -> dict[str, Any]:
    sources = source_watermarks(db)
    key = sha256_json({"calculation_version": calculation_version, "sources": sources})
    # This single mutable row is disposable derived data, never an evidence
    # ledger. Full historical projections must not accumulate on every fill.
    db.execute("CREATE TABLE IF NOT EXISTS learning_projection_cache (cache_id INTEGER PRIMARY KEY CHECK(cache_id=1), source_key TEXT NOT NULL, payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL, created_at_utc TEXT NOT NULL)")
    found = db.execute("SELECT payload_json,payload_sha256 FROM learning_projection_cache WHERE cache_id=1 AND source_key=?", (key,)).fetchone()
    if found:
        try:
            payload = json.loads(found[0])
            if sha256_json(payload) != found[1] or payload.get("source_key") != key:
                raise ValueError("cache hash mismatch")
            projection = payload["projection"]
            if not isinstance(projection, dict):
                raise ValueError("cache payload invalid")
        except (ValueError, TypeError, KeyError) as exc:
            raise EconomicLearningIntegrityError("LEARNING_CACHE_INTEGRITY_FAILED") from exc
        return deepcopy(projection)
    projection = builder(db)
    payload = {"schema": "DAY1_LEARNING_PROJECTION_CACHE_V1", "source_key": key,
               "calculation_version": calculation_version, "sources": sources, "projection": projection}
    # Never cache a snapshot if evidence changed during replay.
    if sources != source_watermarks(db):
        return projection
    db.execute("INSERT INTO learning_projection_cache(cache_id,source_key,payload_json,payload_sha256,created_at_utc) VALUES(1,?,?,?,?) ON CONFLICT(cache_id) DO UPDATE SET source_key=excluded.source_key,payload_json=excluded.payload_json,payload_sha256=excluded.payload_sha256,created_at_utc=excluded.created_at_utc",
               (key, canonical_bytes(payload).decode(), sha256_json(payload), utc_now()))
    return deepcopy(projection)


def model_evidence_projection(projection: dict[str, Any]) -> dict[str, Any]:
    """Bound closed-detail context; never change aggregate evidence or live inventory."""
    result = deepcopy(projection)
    actual = result.get("actual")
    if not isinstance(actual, dict):
        return result
    coverage = {}
    for name in ("closed_trades", "pending_closed_trades"):
        details = actual.get(name)
        if isinstance(details, list):
            actual[name] = details[-20:]
            coverage["omitted_" + name] = max(0, len(details) - 20)
    result["detail_coverage"] = {**coverage, "aggregate_calculations_use_all_evidence": True,
                                 "full_replay_source": "CANONICAL_LOCAL_LEDGERS"}
    return result
