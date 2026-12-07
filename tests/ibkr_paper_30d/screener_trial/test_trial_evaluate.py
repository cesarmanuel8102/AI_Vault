"""Tests for evaluation/summary (Task 8)."""
from __future__ import annotations

import json
from pathlib import Path

from ibkr_paper_30d.screener_trial.evaluate import score, summarize


def _record():
    return {
        "schema": "TRIAL_PAIR_RECORD_V1",
        "run_id": "r1",
        "arms_run": ["A", "B", "C"],
        "budget": {"model_invocations": 2, "ibkr_requests": 12},
        "ranking": {"sha256": "abc", "entry_count": 25, "coverage": "PARTIAL_25_STK"},
        "arms": {
            "A": {"arm": "A", "model_invocations": 1, "ibkr_requests": 4, "proposals": 0,
                  "outcome": {"accepted": False, "decision": "NO_TRADE", "reason_codes": ["NOT_EVALUATED"]}},
            "B": {"arm": "B", "model_invocations": 1, "ibkr_requests": 4, "proposals": 0,
                  "outcome": {"accepted": False, "decision": "NO_TRADE", "reason_codes": ["NOT_EVALUATED"]}},
            "C": {"arm": "C", "model_invocations": 0, "ibkr_requests": 4,
                  "mechanical_entries": [{"symbol": "A", "score": 0.05}, {"symbol": "B", "score": 0.04}]},
        },
    }


def test_score_rows_include_all_arms(tmp_path):
    (tmp_path / "pair_record.json").write_text(json.dumps(_record()), encoding="utf-8")
    rows = score(str(tmp_path))
    assert {r["arm"] for r in rows} == {"A", "B", "C"}
    c = next(r for r in rows if r["arm"] == "C")
    assert c["mechanical_entries"] == 2


def test_summarize_is_idempotent_and_hash_stable(tmp_path):
    (tmp_path / "pair_record.json").write_text(json.dumps(_record()), encoding="utf-8")
    table1, sha1 = summarize(str(tmp_path))
    table2, sha2 = summarize(str(tmp_path))
    assert sha1 == sha2
    assert table1 == table2
    arms = {r["arm"] for r in table1["rows"]}
    assert arms == {"A", "B", "C"}
