"""Regression cases from the independent audit; all inputs are offline."""
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import json
import sqlite3

import pytest

from ibkr_paper_30d.screener_trial import runner, shadow_toolbox
from ibkr_paper_30d.screener_trial.health import stop_reasons
from ibkr_paper_30d.screener_trial.screener import _score, _spread_bps
from ibkr_paper_30d.screener_trial.snapshot import consistent_backup
from ibkr_paper_30d.screener_trial.protocol import ProtocolMismatch
from test_trial_snapshot import _bundle_dict
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from ibkr_paper_30d.screener_trial.snapshot import pair_eligibility


def test_audit_score_units_reverse_bad_order():
    assert _score(Decimal("0.10"), Decimal("15")) == Decimal("-0.05")
    assert _score(Decimal("0.05"), Decimal("2")) == Decimal("0.03")


@pytest.mark.parametrize("bid,ask", [("2","1"),("NaN","1"),("1","Infinity")])
def test_audit_invalid_book(bid, ask):
    assert _spread_bps(bid, ask) is None


def test_audit_default_cache_uses_elapsed_time(monkeypatch):
    clock = iter([10.0, 12.0])
    monkeypatch.setattr("time.monotonic", lambda: next(clock))
    cache = shadow_toolbox.PairMarketCache(1)
    assert cache.clock() == 10.0
    assert cache.clock() == 12.0


def test_audit_health_error_is_explicit_block():
    assert stop_reasons({"error":"database locked","c_free_gb":8,"kill_switch":{},"baseline":{},"window":{}})


def test_audit_future_bundle_is_ineligible():
    bundle = TraderInputBundle.model_validate(_bundle_dict())
    assert pair_eligibility(bundle, datetime(2026,12,5,14,tzinfo=timezone.utc))[0] is False


def test_audit_backup_rejects_self(tmp_path):
    source = tmp_path / "db.sqlite3"
    with sqlite3.connect(source) as c:
        c.execute("create table t(x)")
    with pytest.raises((ValueError, FileExistsError)):
        consistent_backup(source, source, drive=str(tmp_path.anchor))


def test_audit_cli_rejects_tampered_protocol_before_runner(tmp_path, monkeypatch):
    p = tmp_path / "protocol.json"
    p.write_text(json.dumps({"protocol_sha256":"wrong","screener":{"screener_sha256":"wrong"}}))
    def forbidden(*a, **kw):
        pytest.fail("CLI must verify protocol before attempting a pair")
    monkeypatch.setattr(runner, "run_pair", forbidden)
    with pytest.raises(ProtocolMismatch):
        runner.main(["--live-db","unused","--out",str(tmp_path/"out"),"--workspace-source","unused","--protocol",str(p),"--run-id","test"])
