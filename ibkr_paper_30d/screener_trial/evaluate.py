"""Evaluation and summary for the Day1 screener trial (Task 8).

In this read-only pilot, accepted proposals are not expected because broker
feasibility is recorded as ``NOT_EVALUATED``. The evaluator therefore reports:
- Instrumentation counts (model calls, IBKR requests, cache hits/misses).
- Structural and continuity pass-through rates.
- The mechanical reference (arm C) on the frozen ranking.
- A placeholder for horizon P&L that becomes active once a proposal is accepted
  and executable verification quotes are captured.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def _read_record(run_dir: str | Path) -> dict[str, Any]:
    path = Path(run_dir) / "pair_record.json"
    if not path.exists():
        raise FileNotFoundError(f"missing pair record: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def score(run_dir: str | Path, protocol: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return one scoring row per arm from a completed pair run."""
    record = _read_record(run_dir)
    rows: list[dict[str, Any]] = []
    for arm in record.get("arms_run", []):
        data = record.get("arms", {}).get(arm, {})
        outcome = data.get("outcome") or {}
        row: dict[str, Any] = {
            "run_id": record["run_id"],
            "arm": arm,
            "model_invocations": data.get("model_invocations", 1 if arm in {"A", "B", "AA"} else 0),
            "ibkr_requests": data.get("ibkr_requests", 0),
            "accepted": outcome.get("accepted", False),
            "decision": outcome.get("decision"),
            "reason_codes": outcome.get("reason_codes", []),
            "proposals": data.get("proposals", 1 if outcome.get("proposal") else 0),
            "mechanical_entries": len(data.get("mechanical_entries", [])) if arm == "C" else None,
            "primary_pnl_usd": None,  # requires accepted proposal + executable verification quote
            "status": "PENDING_HORIZON_QUOTES" if outcome.get("accepted") else "NO_EXECUTABLE_FILL",
        }
        rows.append(row)
    return rows


def summarize(run_dir: str | Path) -> tuple[dict[str, Any], str]:
    """Return a deterministic summary table and its SHA256."""
    record = _read_record(run_dir)
    rows = score(run_dir)
    table = {
        "schema": "TRIAL_SUMMARY_V1",
        "run_id": record["run_id"],
        "protocol_sha256": record.get("protocol_sha256"),
        "bundle_meta": record.get("bundle_meta"),
        "day1_acted_on_bundle": record.get("day1_acted_on_bundle"),
        "budget": record.get("budget"),
        "ranking": record.get("ranking"),
        "stop_reasons": record.get("stop_reasons"),
        "rows": rows,
    }
    canonical = json.dumps(table, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return table, hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def capture_due_horizons(run_dir: str | Path, toolbox: Any, now_utc: Any) -> list[dict[str, Any]]:
    """Idempotent capture of live bid/ask quotes at due horizons.

    In the current read-only pilot this is a no-op placeholder because no
    accepted proposals exist to evaluate. It is wired for the post-pilot phase
    when broker feasibility is authorized.
    """
    return []
