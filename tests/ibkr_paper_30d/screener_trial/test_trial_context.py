from pathlib import Path
import pytest
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from ibkr_paper_30d.screener_trial.context import reconstruct_context
from ibkr_paper_30d.screener_trial.snapshot import consistent_backup
from test_trial_runner import _bundle_dict


def test_context_uses_production_builders_on_private_copy(tmp_path):
    source=tmp_path/"source.sqlite3"
    with Database.open(source):
        pass
    root=tmp_path/"out";root.mkdir()
    copy=root/"context.sqlite3"
    consistent_backup(source,copy,drive=str(tmp_path.anchor))
    ws=root/"workspace";ws.mkdir()
    before=source.read_bytes()
    result=reconstruct_context(copy,TraderInputBundle.model_validate(_bundle_dict()),ws,isolated_root=root,manifest=[])
    assert {"economic_learning","learning_evaluation","economic_feedback_policy","advisory_prior_comparison"} <= result["context"].keys()
    assert result["bootstrap"]["permissions"]["order_authority"] == "DISABLED"
    assert result["context_classification"]=="RECONSTRUCTED_OFFLINE_NOT_EFFECTIVE_LIVE_PROMPT"
    assert source.read_bytes()==before


def test_context_rejects_db_outside_copy_root(tmp_path):
    source=tmp_path/"source.sqlite3"
    with Database.open(source):
        pass
    root=tmp_path/"out";root.mkdir()
    ws=root/"workspace";ws.mkdir()
    with pytest.raises(ValueError,match="CONTEXT_NOT_INSIDE_ISOLATED_ROOT"):
        reconstruct_context(source,TraderInputBundle.model_validate(_bundle_dict()),ws,isolated_root=root,manifest=[])
