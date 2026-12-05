"""Tests for the read-only Day1 health monitor (stop criteria)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

import pytest

from ibkr_paper_30d.screener_trial.health import day1_health, open_live_ro, stop_reasons


def _db(path):
    con = sqlite3.connect(path)
    con.executescript(
        "create table state_events(sequence integer primary key, event_type text, payload_json text, created_at_utc text);"
        "create table kill_switch_events(sequence integer primary key, state text, created_at_utc text);"
        "create table trader_results(decision_cycle_id text, accepted int, payload_json text, created_at_utc text);"
    )
    return con


def _ev(con, et, t, error_type=None):
    con.execute("insert into state_events(event_type,payload_json,created_at_utc) values(?,?,?)",
                (et, json.dumps({"error_type": error_type} if error_type else {}), t))


def test_open_live_ro_cannot_write(tmp_path):
    p = tmp_path / "live.sqlite3"
    _db(p).close()
    con = open_live_ro(p)
    with pytest.raises(sqlite3.OperationalError):
        con.execute("insert into kill_switch_events(state,created_at_utc) values('X','Y')")


def test_failure_rate_above_baseline_triggers_stop(tmp_path):
    p = tmp_path / "live.sqlite3"
    con = _db(p)
    for i in range(10):  # baseline: 10 cycles, 1 provider failure
        _ev(con, "AUTONOMOUS_CYCLE_STARTED", f"2026-12-05T0{i % 9}:00:00")
    _ev(con, "AUTONOMOUS_CYCLE_FAILED", "2026-12-05T05:00:00", "RecoverableProviderInvocationError")
    for t in ("2026-12-05T10:10:00", "2026-12-05T10:20:00"):  # window: 2 cycles, 2 failures
        _ev(con, "AUTONOMOUS_CYCLE_STARTED", t)
        _ev(con, "AUTONOMOUS_CYCLE_FAILED", t, "RecoverableProviderInvocationError")
    con.execute("insert into kill_switch_events(state,created_at_utc) values('KILL_SWITCH_CLEAR','2026-12-04T00:00:00')")
    con.execute("insert into trader_results values('cycle-x',1,'{\"decision\":\"NO_TRADE\"}','2026-12-05T09:00:00')")
    con.commit(); con.close()
    h = day1_health(p, since=datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc), drive=str(tmp_path.anchor))
    assert h["window"]["failures"]["RecoverableProviderInvocationError"] == 2
    assert h["last_accepted"]["decision_cycle_id"] == "cycle-x"
    assert "DAY1_FAILURE_RATE_ABOVE_BASELINE:RecoverableProviderInvocationError" in stop_reasons(h)


def test_kill_switch_and_disk_stop():
    h = {"c_free_gb": 1.5, "window_start_utc": "2026-12-05T10:00:00+00:00",
         "kill_switch": {"state": "KILL_SWITCH_TRIGGERED", "since_utc": "2026-12-05T10:30:00.1Z"},
         "window": {"rate": {}, "failures": {}}, "baseline": {"rate": {}}}
    assert set(stop_reasons(h)) == {"C_FREE_BELOW_2GB", "DAY1_KILL_SWITCH_TRIGGERED"}
