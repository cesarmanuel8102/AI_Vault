"""Actual offline snapshot and serializer audit fixtures."""
import hashlib
import json
from pathlib import Path

import pytest

from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace
from ibkr_paper_30d.canonical import canonical_bytes
from ibkr_paper_30d.persistence import Database
from test_bootstrap_snapshot_validation import _snapshot
from test_prompt_context_efficiency import _context
from test_bootstrap_lossless_references import oversized_bundle
from ibkr_paper_30d.autonomous_runtime import build_request
from tools.audit_day1_prompt_context import audit_snapshot, profile_prompt


def test_prompt_size_profile_uses_actual_serializer_and_exact_reference_expansion():
    bundle=oversized_bundle().model_copy(update={
        "continuity_context": {"position_notes": ["CONTINUITY_FIXTURE_PRIVATE"] * 8},
    })
    req=build_request(bundle,model="gpt-5.6-sol",reasoning_effort="max",
        experiment_id="offline",timeout_seconds=180,trigger="OFFLINE")
    context=_context()["workspace_context"]
    proof=profile_prompt(bundle,req,[],context,None)
    assert proof["status"]=="PASS"
    assert proof["lossless_before_fit"] is True
    assert proof["prefit_bytes_saved"]>10000
    assert proof["new_reference_savings_bytes"]>10000
    assert proof["new_reference_savings_bytes"]==proof["prior_dedup_prefit_bytes"]-proof["with_dedup_prefit_bytes"]
    assert proof["with_dedup"]["bundle_preserved"] is True
    assert proof["with_dedup"]["omitted_payloads"]==0
    assert any(row["field"]=="contract_ownership_snapshot" and row["json_value_bytes"]>20000
               for row in proof["bundle_fields"])
    assert "definitiondefinition" not in json.dumps(proof)
    assert "CONTINUITY_FIXTURE_PRIVATE" not in json.dumps(proof)


def test_full_offline_context_reads_real_builders_and_preserves_snapshot(tmp_path):
    root,source,bundle,digest=_snapshot(tmp_path)
    ws=AutonomyWorkspace(root/"workspace")
    ws.write_artifact("memory/method.md","PRIVATE_CONTEXT_FIXTURE",cycle_id="old")
    report=audit_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
    assert report["status"]=="PASS"
    assert report["scope"]=="OFFLINE_FIRST_TURN_WITH_PRIVATE_WORKSPACE_AND_DB_CONTEXT"
    assert report["context_status"]["economic_learning"]=="ADVISORY_OBSERVATION_ONLY"
    assert report["context_status"]["learning_evaluation"]=="AVAILABLE"
    assert report["workspace"]["files_unchanged"] is True
    assert report["snapshot_access"]["files_unchanged"] is True
    assert report["order_authority"]=="DISABLED"
    assert report["actual_model_calls"]==report["actual_broker_calls"]==0
    assert report["prompt"]["lossless_before_fit"] is True
    assert report["prompt"]["with_dedup"]["bundle_preserved"] is True
    assert "PRIVATE_CONTEXT_FIXTURE" not in json.dumps(report)
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest


def test_unregistered_learning_artifact_blocks_readonly_rehearsal(tmp_path):
    root,source,bundle,digest=_snapshot(tmp_path)
    ws=AutonomyWorkspace(root/"workspace")
    ws.write_artifact("experiments/learning/bad.json","{}",cycle_id="old")
    with pytest.raises(ValueError,match="CONTEXT_REQUIRES_MUTABLE_REHEARSAL"):
        audit_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest


def test_missing_private_workspace_blocks_instead_of_claiming_full_context(tmp_path):
    root,source,bundle,digest=_snapshot(tmp_path)
    with pytest.raises(ValueError,match="PRIVATE_WORKSPACE_REQUIRED"):
        audit_snapshot(root,expected_db_sha256=digest,expected_bundle_sha256=bundle.sha256)
