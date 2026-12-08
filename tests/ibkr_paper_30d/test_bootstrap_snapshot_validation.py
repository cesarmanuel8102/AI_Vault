"""Fixture for the exact local snapshot diagnostic; no provider or broker."""
from pathlib import Path
import hashlib
import json

import pytest

from ibkr_paper_30d.canonical import canonical_bytes
from ibkr_paper_30d.persistence import Database
from test_bootstrap_lossless_references import oversized_bundle
from test_autonomy_bootstrap import _append_final
from tools.validate_day1_bootstrap_snapshot import validate_snapshot


def _snapshot(tmp_path):
    root=tmp_path/"independent"
    root.mkdir()
    source=root/"context.sqlite3"
    bundle=oversized_bundle()
    with Database.open(source) as db:
        db.execute("INSERT INTO trader_input_bundles VALUES(?,?,?,?,?)",
                   ("b",bundle.decision_cycle_id,canonical_bytes(bundle.model_dump(mode="json")).decode(),
                    bundle.sha256,bundle.utc_timestamp))
        for i in range(5):
            _append_final(db,i)
    return root,source,bundle,hashlib.sha256(source.read_bytes()).hexdigest()


def test_existing_snapshot_proof_is_lossless_and_readonly(tmp_path):
    root,source,bundle,digest=_snapshot(tmp_path)
    result=validate_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
    assert result["status"]=="PASS"
    assert result["raw_fixed_bytes"]>result["limit_bytes"]>=result["compact_bootstrap_bytes"]
    assert result["bootstrap_bytes_saved"]>30000
    assert result["retained_history_counts"]["recent_accepted_decisions"]==5
    assert all(r["exact_expansion"] and r["bundle_preserved"] and r["bootstrap_references"]>=3
               for r in result["prompt_results"])
    assert "ooooooo" not in json.dumps(result)
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    assert result["actual_model_calls"]==result["actual_broker_calls"]==0


def test_snapshot_proof_rejects_wrong_hash_or_pending_wal(tmp_path):
    root,source,bundle,digest=_snapshot(tmp_path)
    with pytest.raises(ValueError,match="SNAPSHOT_FILE_HASH_MISMATCH"):
        validate_snapshot(root,expected_db_sha256="0"*64,expected_bundle_sha256=bundle.sha256)
    Path(str(source)+"-wal").write_bytes(b"fixture")
    with pytest.raises(ValueError,match="SNAPSHOT_HAS_SIDECAR"):
        validate_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
