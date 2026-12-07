"""Read-only Day1 health monitor used for the trial's stop criteria."""
from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

FAILURE_TYPES = ("RecoverableProviderInvocationError", "TransientBrokerStateBuildError")


def open_live_ro(path: str | Path) -> sqlite3.Connection:
    """Open Day1's live SQLite strictly read-only (URI mode=ro, query_only)."""
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=5)
    con.execute("pragma query_only=ON")
    return con


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def day1_health(live_db: str | Path, *, since: datetime, baseline_hours: float = 2.0,
                drive: str = "C:\\", now_utc: datetime | None = None) -> dict[str, Any]:
    now = now_utc if now_utc is not None else datetime.now(timezone.utc)
    base_start = since - timedelta(hours=baseline_hours)
    try:
        con = open_live_ro(live_db)
    except (sqlite3.Error, OSError) as exc:
        return {"error": type(exc).__name__, "observed_utc": now.isoformat()}
    try:
        def failures(a: datetime, b: datetime) -> dict[str, int]:
            return {et: con.execute(
                "select count(*) from state_events where event_type='AUTONOMOUS_CYCLE_FAILED' "
                "and created_at_utc>=? and created_at_utc<? and json_extract(payload_json,'$.error_type')=?",
                (_iso(a), _iso(b), et)).fetchone()[0] for et in FAILURE_TYPES}

        def started(a: datetime, b: datetime) -> int:
            return con.execute(
                "select count(*) from state_events where event_type='AUTONOMOUS_CYCLE_STARTED' "
                "and created_at_utc>=? and created_at_utc<?", (_iso(a), _iso(b))).fetchone()[0]

        def _safe(query: str, params: tuple = ()) -> Any:
            try:
                return con.execute(query, params).fetchone()
            except sqlite3.OperationalError:
                return None

        ks = _safe("select state, created_at_utc from kill_switch_events order by sequence desc limit 1")
        last_acc = _safe(
            "select decision_cycle_id, created_at_utc, json_extract(payload_json,'$.decision') from trader_results "
            "where accepted=1 order by created_at_utc desc limit 1")
        base_f, win_f = failures(base_start, since), failures(since, now)
        base_s, win_s = started(base_start, since), started(since, now)
    except sqlite3.OperationalError as exc:
        return {"observed_utc": now.isoformat(), "window_start_utc": since.isoformat(),
                "error": str(exc), "baseline": {}, "window": {}, "kill_switch": {}, "last_accepted": None,
                "c_free_gb": round(shutil.disk_usage(drive).free / 1e9, 2)}
    finally:
        con.close()

    def rate(f: dict[str, int], s: int) -> dict[str, float | None]:
        return {k: (v / s if s else None) for k, v in f.items()}

    return {
        "observed_utc": now.isoformat(), "window_start_utc": since.isoformat(),
        "baseline": {"cycles_started": base_s, "failures": base_f, "rate": rate(base_f, base_s)},
        "window": {"cycles_started": win_s, "failures": win_f, "rate": rate(win_f, win_s)},
        "kill_switch": {"state": ks[0] if ks else None, "since_utc": ks[1] if ks else None},
        "last_accepted": ({"decision_cycle_id": last_acc[0], "utc": last_acc[1], "decision": last_acc[2]}
                          if last_acc else None),
        "c_free_gb": round(shutil.disk_usage(drive).free / 1e9, 2),
    }


def stop_reasons(health: dict[str, Any], *, min_free_gb: float = 2.0) -> list[str]:
    reasons: list[str] = []
    if health.get("error"):
        return ["DAY1_HEALTH_UNAVAILABLE"]
    if health.get("c_free_gb") is None or health["c_free_gb"] < min_free_gb:
        reasons.append("C_FREE_BELOW_2GB")
    ks = health.get("kill_switch") or {}
    if ks.get("state") != "KILL_SWITCH_CLEAR":
        reasons.append("DAY1_KILL_SWITCH_TRIGGERED" if ks.get("state") == "KILL_SWITCH_TRIGGERED" else "DAY1_KILL_SWITCH_UNKNOWN")
    for et, w in (health.get("window", {}).get("rate") or {}).items():
        b = (health.get("baseline", {}).get("rate") or {}).get(et)
        if w is not None and health["window"]["failures"].get(et, 0) > 0 and (b is None or w > b):
            reasons.append(f"DAY1_FAILURE_RATE_ABOVE_BASELINE:{et}")
    return reasons


def fresh_accepted_cycle(health: dict[str, Any], now: datetime, *, max_age_s: float = 900) -> bool:
    try:
        stamp = datetime.fromisoformat(health["last_accepted"]["utc"])
        if stamp.tzinfo is None or now.tzinfo is None:
            return False
        return 0 <= (now - stamp).total_seconds() <= max_age_s
    except (KeyError, TypeError, ValueError):
        return False


if __name__ == "__main__":
    import sys
    since = (datetime.fromisoformat(sys.argv[2]) if len(sys.argv) > 2
             else datetime.now(timezone.utc) - timedelta(hours=1))
    h = day1_health(sys.argv[1], since=since)
    h["stop_reasons"] = stop_reasons(h)
    print(json.dumps(h, indent=1))
