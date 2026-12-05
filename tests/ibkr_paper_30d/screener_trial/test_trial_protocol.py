"""Tests for the frozen trial protocol (Task 2)."""
from __future__ import annotations

import json

import pytest

from ibkr_paper_30d.screener_trial.protocol import (
    ProtocolMismatch,
    build_protocol,
    load_protocol,
    protocol_sha256,
    write_protocol,
)


def _screener(tmp_path, body="def build_ranking():\n    return 1\n"):
    p = tmp_path / "screener.py"
    p.write_text(body, encoding="utf-8")
    return p


def test_protocol_pins_spec_values(tmp_path):
    p = build_protocol(screener_path=_screener(tmp_path))
    assert p["model"] == {"requested_model": "gpt-5.6-sol", "reasoning_effort": "max", "max_rounds": 4,
                          "max_requests_per_round": 8, "timeout_seconds": 600}
    assert p["ibkr"]["client_ids"] == [19950, 19959] and p["ibkr"]["port"] == 4002 and p["ibkr"]["readonly"] is True
    assert p["ceilings"] == {"model_invocations": 14, "ibkr_requests": 800, "historical_bars_per_10min": 20,
                             "screener_requests_per_pair": 60}
    assert p["screener"]["regular"]["quoted_stk"] == 25 and p["screener"]["regular"]["quoted_etf"] == 15
    assert p["screener"]["coverage_note"] == "PARTIAL_25_STK_15_ETF_OF_MANDATE_50_PLUS_ETFS"
    assert p["screener"]["top_n_advisory"] == 10 and p["mechanical"]["top_n"] == 3
    assert p["scoring"]["normalized_notional_usd"] == "1000"
    assert p["scoring"]["horizons"] == ["1h", "4h", "24h", "declared"]
    assert p["executable_standard"]["max_verification_delay_s"] == 5
    assert p["executable_standard"]["family_source_time_status"]["CRYPTO"] == "UPSTREAM_TBT_1S"
    assert p["executable_standard"]["family_source_time_status"]["STK"] == "PENDING_PROBE"
    assert p["pairing"]["aa_modulus"] == 3 and p["pairing"]["cache_window_s"] == 1500
    assert p["broker_feasibility"] == "NOT_EVALUATED_READ_ONLY"


def test_hash_is_stable_and_sensitive(tmp_path):
    s = _screener(tmp_path)
    a, b = build_protocol(screener_path=s), build_protocol(screener_path=s)
    assert protocol_sha256(a) == protocol_sha256(b)
    b["scoring"]["normalized_notional_usd"] = "999"
    assert protocol_sha256(a) != protocol_sha256(b)


def test_load_rejects_screener_drift(tmp_path):
    s = _screener(tmp_path)
    out = tmp_path / "PROTOCOL_v1.json"
    write_protocol(build_protocol(screener_path=s), out)
    loaded = load_protocol(out, screener_path=s)
    assert loaded["protocol_sha256"] == protocol_sha256({k: v for k, v in loaded.items() if k != "protocol_sha256"})
    s.write_text("def build_ranking():\n    return 2\n", encoding="utf-8")
    with pytest.raises(ProtocolMismatch):
        load_protocol(out, screener_path=s)


def test_load_rejects_tampered_file(tmp_path):
    s = _screener(tmp_path)
    out = tmp_path / "PROTOCOL_v1.json"
    write_protocol(build_protocol(screener_path=s), out)
    data = json.loads(out.read_text(encoding="utf-8"))
    data["mechanical"]["top_n"] = 5
    out.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ProtocolMismatch):
        load_protocol(out, screener_path=s)
