"""Durable, pre-call reservations for offline trial instrumentation.

The simulated counters do not represent paid Codex usage or IBKR wire calls.
A reservation remains charged if its process crashes before completion.
"""
from __future__ import annotations
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4


class BudgetExceeded(RuntimeError):
    pass


def _utc():
    return datetime.now(timezone.utc).isoformat()


class BudgetLedger:
    LIMIT_KEYS = {"simulated_model_turn": "model_invocations",
                  "simulated_tool_call": "ibkr_requests",
                  "provider_attempt": "model_invocations",
                  "broker_request": "ibkr_requests"}

    def __init__(self, path: Path, ceilings: dict, *, simulation_only: bool = True):
        self.path = Path(path)
        self.ceilings = {k: int(v) for k, v in ceilings.items()}
        if not simulation_only:
            raise BudgetExceeded("LIVE_ACTIVITY_DISABLED")
        self.simulation_only = simulation_only
        if any(v < 0 for v in self.ceilings.values()):
            raise ValueError("invalid budget ceiling")
        # Budget DB is exclusively in the trial sandbox.
        for q in (self.path.absolute(), *self.path.absolute().parents):
            if q.is_symlink() or (q.exists() and getattr(q.stat(follow_symlinks=False), "st_file_attributes", 0) & 1024):
                raise ValueError("BUDGET_PATH_LINK")
        if self.path.exists() and self.path.stat().st_nlink != 1:
            raise ValueError("BUDGET_PATH_HARDLINK")
        with closing(sqlite3.connect(self.path, timeout=10)) as c, c:
            c.execute("CREATE TABLE IF NOT EXISTS trial_budget_attempts "
                      "(attempt_id TEXT PRIMARY KEY, kind TEXT NOT NULL, run_id TEXT NOT NULL, "
                      "arm TEXT NOT NULL, tool TEXT, started_utc TEXT NOT NULL, "
                      "status TEXT NOT NULL, receipt TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS trial_budget_contract (id INTEGER PRIMARY KEY CHECK(id=1), settings TEXT NOT NULL)")
            settings = json.dumps({"ceilings": self.ceilings, "simulation_only": simulation_only}, sort_keys=True)
            c.execute("INSERT OR IGNORE INTO trial_budget_contract VALUES (1,?)", (settings,))
            if c.execute("SELECT settings FROM trial_budget_contract WHERE id=1").fetchone()[0] != settings:
                raise ValueError("BUDGET_CONTRACT_MISMATCH")

    def reserve(self, kind: str, run_id: str, arm: str, *, tool: str | None = None,
                attempt_id: str | None = None) -> str:
        if kind not in self.LIMIT_KEYS:
            raise ValueError("unknown budget category")
        if self.simulation_only and kind in {"provider_attempt", "broker_request"}:
            raise BudgetExceeded("LIVE_ACTIVITY_DISABLED")
        attempt_id = attempt_id or str(uuid4())
        with closing(sqlite3.connect(self.path, timeout=10)) as c, c:
            c.execute("BEGIN IMMEDIATE")
            # Count reserved (including interrupted) attempts, not completed arms.
            n = c.execute("SELECT count(*) FROM trial_budget_attempts WHERE kind=?", (kind,)).fetchone()[0]
            if n >= self.ceilings[self.LIMIT_KEYS[kind]]:
                raise BudgetExceeded("CEILING_REACHED:" + self.LIMIT_KEYS[kind])
            if kind in {"simulated_tool_call", "broker_request"}:
                if arm == "SCREENER":
                    count = c.execute("SELECT count(*) FROM trial_budget_attempts WHERE kind=? AND run_id=? AND arm=?",
                                      (kind, run_id, arm)).fetchone()[0]
                    if count >= self.ceilings["screener_requests_per_pair"]:
                        raise BudgetExceeded("CEILING_REACHED:screener_requests_per_pair")
                if tool == "HISTORICAL_BARS":
                    cutoff = (datetime.now(timezone.utc)-timedelta(minutes=10)).isoformat()
                    count = c.execute("SELECT count(*) FROM trial_budget_attempts WHERE kind=? AND tool=? AND started_utc>=?",
                                      (kind, tool, cutoff)).fetchone()[0]
                    if count >= self.ceilings["historical_bars_per_10min"]:
                        raise BudgetExceeded("CEILING_REACHED:historical_bars_per_10min")
            c.execute("INSERT INTO trial_budget_attempts VALUES (?,?,?,?,?,?,?,NULL)",
                      (attempt_id, kind, run_id, arm, tool, _utc(), "STARTED"))
        return attempt_id

    def complete(self, attempt_id: str, *, status: str, receipt: dict | None = None):
        if status not in {"COMPLETED", "FAILED", "REJECTED"}:
            raise ValueError("invalid completion status")
        with closing(sqlite3.connect(self.path, timeout=10)) as c, c:
            row = c.execute("UPDATE trial_budget_attempts SET status=?,receipt=? WHERE attempt_id=? AND status='STARTED'",
                            (status, json.dumps(receipt or {}, sort_keys=True, default=str), attempt_id))
            if row.rowcount != 1:
                raise ValueError("BUDGET_COMPLETION_WITHOUT_START")

    def counts(self, run_id: str | None = None) -> dict[str, int]:
        with closing(sqlite3.connect(self.path, timeout=10)) as c:
            sql = "SELECT kind,count(*) FROM trial_budget_attempts"
            args = ()
            if run_id is not None:
                sql += " WHERE run_id=?"
                args = (run_id,)
            return dict(c.execute(sql+" GROUP BY kind", args))

    def provider_observers(self, run_id: str, arm: str):
        """Future live adapter hook: compatible with Day1 attempt receipts.
        It remains blocked when simulation_only is True.
        """
        def started(receipt):
            self.reserve("provider_attempt", run_id, arm, attempt_id=receipt["attempt_id"])
        def completed(receipt):
            self.complete(receipt["attempt_id"], status="COMPLETED" if receipt.get("outcome") == "VALIDATED" else "REJECTED",
                          receipt={"usage": receipt.get("usage"), "outcome": receipt.get("outcome"),
                                   "failure_code": receipt.get("failure_code")})
        return started, completed
