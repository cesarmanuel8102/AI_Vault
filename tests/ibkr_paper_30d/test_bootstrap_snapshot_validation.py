"""Fixture for the exact local snapshot diagnostic; no provider or broker."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import sqlite3
from contextlib import closing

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


@pytest.fixture
def checkpointed_residual_snapshot(tmp_path):
    """Use real SQLite WAL/SHM bytes from a checkpointed test DB, not fake SHM."""
    _,source,bundle,_=_snapshot(tmp_path)
    target_root=tmp_path/"residual"
    target_root.mkdir()
    target=target_root/"context.sqlite3"
    with closing(sqlite3.connect(source)) as con:
        assert con.execute("PRAGMA journal_mode=WAL").fetchone()[0]=="wal"
        con.execute("CREATE TABLE IF NOT EXISTS fixture_checkpoint(x)")
        con.commit()
        assert con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()==(0,0,0)
        wal,shm=(Path(str(source)+suffix) for suffix in ("-wal","-shm"))
        assert wal.stat().st_size==0 and shm.stat().st_size>=32768
        for suffix in ("","-wal","-shm"):
            shutil.copyfile(Path(str(source)+suffix),Path(str(target)+suffix))
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    return target_root,target,bundle,digest


@pytest.mark.skipif(os.name!="nt",reason="Windows mandatory share-mode protection")
def test_checkpointed_empty_wal_and_residual_shm_are_preserved(checkpointed_residual_snapshot):
    root,source,bundle,digest=checkpointed_residual_snapshot
    paths=[Path(str(source)+suffix) for suffix in ("","-wal","-shm")]
    before={p.name:p.read_bytes() for p in paths}
    result=validate_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
    assert result["status"]=="PASS"
    assert result["snapshot_access"]["mode"]=="WINDOWS_WRITE_DELETE_DENIED_IMMUTABLE_READ"
    assert result["snapshot_access"]["wal_bytes"]==0
    assert result["snapshot_access"]["files_unchanged"] is True
    assert {p.name:p.read_bytes() for p in paths}==before
    assert result["actual_model_calls"]==result["actual_broker_calls"]==0


@pytest.mark.skipif(os.name!="nt",reason="Windows mandatory share-mode protection")
@pytest.mark.parametrize("suffix",["","-wal","-shm"])
def test_snapshot_rejects_open_writer_handle(checkpointed_residual_snapshot,suffix):
    root,source,bundle,digest=checkpointed_residual_snapshot
    with Path(str(source)+suffix).open("r+b"):
        with pytest.raises(ValueError,match="SNAPSHOT_WRITE_EXCLUSION_UNAVAILABLE"):
            validate_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)


@pytest.mark.skipif(os.name!="nt",reason="Windows mandatory share-mode protection")
def test_snapshot_never_ignores_nonempty_wal_or_rollback_journal(checkpointed_residual_snapshot):
    root,source,bundle,digest=checkpointed_residual_snapshot
    wal=Path(str(source)+"-wal")
    wal.write_bytes(b"nonempty")
    with pytest.raises(ValueError,match="SNAPSHOT_HAS_SIDECAR"):
        validate_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
    assert wal.read_bytes()==b"nonempty"
    wal.write_bytes(b"")
    journal=Path(str(source)+"-journal")
    journal.write_bytes(b"")
    with pytest.raises(ValueError,match="SNAPSHOT_HAS_SIDECAR"):
        validate_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
    assert journal.exists()


@pytest.mark.skipif(os.name!="nt",reason="Windows mandatory share-mode protection")
def test_snapshot_rejects_hardlinked_sidecar(checkpointed_residual_snapshot,tmp_path):
    root,source,bundle,digest=checkpointed_residual_snapshot
    shm=Path(str(source)+"-shm")
    os.link(shm,tmp_path/"alias-shm")
    with pytest.raises(ValueError,match="SNAPSHOT_SIDECAR_NOT_INDEPENDENT"):
        validate_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)


def test_blocked_cli_emits_sanitized_json(tmp_path,capsys):
    from tools.validate_day1_bootstrap_snapshot import main
    root,source,bundle,digest=_snapshot(tmp_path)
    Path(str(source)+"-wal").write_bytes(b"nonempty")
    rc=main(["--snapshot-root",str(root),"--expected-db-sha256",digest,
             "--expected-bundle-sha256",bundle.sha256])
    body=json.loads(capsys.readouterr().out)
    assert rc==2 and body["status"]=="BLOCK"
    assert body["reason_code"]=="SNAPSHOT_HAS_SIDECAR"
    assert body["actual_model_calls"]==body["actual_broker_calls"]==0
