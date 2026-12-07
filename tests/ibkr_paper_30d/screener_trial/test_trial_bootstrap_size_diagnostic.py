import json
import os
from types import SimpleNamespace

import pytest

from ibkr_paper_30d.autonomy_bootstrap import AutonomyBootstrapBuilder, MAX_BOOTSTRAP_BYTES
from ibkr_paper_30d.canonical import canonical_bytes
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from test_trial_runner import _bundle_dict
from trial.diagnose_bootstrap_size import diagnose_bootstrap, inspect_snapshot


def test_real_builder_fixed_overflow_and_exact_reference_measurement(tmp_path):
    data=_bundle_dict()
    data["multi_sleeve_portfolio"]={"schema":"MULTI_SLEEVE_PORTFOLIO_V4",
                                  "synthetic_value":"FIXTURE_ONLY_NOT_EXPORTABLE"*2000}
    bundle=TraderInputBundle.model_validate(data)
    with Database.open(tmp_path/"fixture.sqlite3") as db:
        # Reproduce the production exception, without a provider or workspace.
        toolbox=SimpleNamespace(workspace=None,manifest=lambda:[])
        with pytest.raises(ValueError,match="bootstrap fixed fields exceed byte limit"):
            AutonomyBootstrapBuilder(db).build(bundle=bundle,toolbox=toolbox,execute_paper=False)
        result=diagnose_bootstrap(db,bundle,[])
    assert result["status"]=="BLOCKED_FIXED_FIELDS"
    assert result["fixed_only_bytes"]==result["after_production_fit_bytes"]>MAX_BOOTSTRAP_BYTES
    assert result["excess_fixed_bytes"]==result["fixed_only_bytes"]-MAX_BOOTSTRAP_BYTES
    exact=result["reference_estimate"]["exact_duplicates"]
    duplicate=next(row for row in exact if row["bundle_field"]=="multi_sleeve_portfolio")
    assert duplicate["value_bytes"]==len(canonical_bytes(data["multi_sleeve_portfolio"]))
    assert result["reference_estimate"]["fixed_bytes_if_referenced"]<MAX_BOOTSTRAP_BYTES
    assert result["reference_estimate"]["status"]=="ESTIMATE_ONLY_NOT_SERIALIZER_SUPPORTED"
    assert "FIXTURE_ONLY_NOT_EXPORTABLE" not in json.dumps(result)
    assert result["model_calls"]==result["broker_calls"]==0


def _create_snapshot(tmp_path, *, tampered=False):
    root=tmp_path/"copy"
    root.mkdir()
    source=root/"context.sqlite3"
    bundle=TraderInputBundle.model_validate(_bundle_dict())
    with Database.open(source) as db:
        db.execute("INSERT INTO trader_input_bundles VALUES(?,?,?,?,?)",
                   ("b",bundle.decision_cycle_id,canonical_bytes(bundle.model_dump(mode="json")).decode(),
                    "invalid" if tampered else bundle.sha256,bundle.utc_timestamp))
    return root,source,bundle


def test_existing_copy_can_be_diagnosed_without_writing_db(tmp_path):
    root,source,bundle=_create_snapshot(tmp_path)
    before=source.read_bytes()
    result=inspect_snapshot(root)
    assert result["status"]=="FIT_WITHOUT_WORKSPACE_HISTORY"
    assert result["bundle_sha256"]==bundle.sha256
    assert result["fixed_only_bytes"]<=result["after_production_fit_bytes"]<=MAX_BOOTSTRAP_BYTES
    assert source.read_bytes()==before
    assert not (root/"workspace").exists()


def test_rejects_tampered_snapshot_identity(tmp_path):
    root,source,_=_create_snapshot(tmp_path,tampered=True)
    before=source.read_bytes()
    with pytest.raises(ValueError,match="DAY1_BUNDLE_IDENTITY_MISMATCH"):
        inspect_snapshot(root)
    assert source.read_bytes()==before


def test_rejects_hardlinked_snapshot(tmp_path):
    root,source,_=_create_snapshot(tmp_path)
    try:
        os.link(source,tmp_path/"other.sqlite3")
    except OSError:
        pytest.skip("filesystem does not support hardlinks")
    with pytest.raises(ValueError,match="SNAPSHOT_FILE_NOT_INDEPENDENT"):
        inspect_snapshot(root)
