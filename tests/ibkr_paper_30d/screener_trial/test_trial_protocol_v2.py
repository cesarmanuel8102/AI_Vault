from pathlib import Path
import json
import pytest
from ibkr_paper_30d.screener_trial import runner
from ibkr_paper_30d.screener_trial.protocol import load_protocol, ProtocolMismatch, PROTOCOL_V2, protocol_sha256


ROOT=Path(__file__).resolve().parents[3]
PROTOCOL=ROOT/"trial"/"PROTOCOL_v2.json"
SCREENER=ROOT/"ibkr_paper_30d"/"screener_trial"/"screener.py"


def test_frozen_protocol_and_cli_offline(capsys):
    data=load_protocol(PROTOCOL,screener_path=SCREENER)
    assert data["schema"]==PROTOCOL_V2 and data["live_enabled"] is False
    assert runner.main(["--protocol",str(PROTOCOL),"--verify-only"])==0
    assert json.loads(capsys.readouterr().out)["live_enabled"] is False
    with pytest.raises(SystemExit,match="LIVE_TRIAL_DISABLED"):
        runner.main(["--protocol",str(PROTOCOL),"--live-db","unused","--out","unused","--workspace-source","unused","--run-id","unused"])


def test_manifest_cannot_omit_source(tmp_path):
    data=json.loads(PROTOCOL.read_text(encoding="utf-8"))
    del data["source_git_blob_sha1"]["ibkr_paper_30d/screener_trial/runner.py"]
    data["protocol_sha256"]=protocol_sha256(data)
    path=tmp_path/"modified.json"
    path.write_text(json.dumps(data),encoding="utf-8")
    with pytest.raises(ProtocolMismatch,match="source manifest"):
        load_protocol(path,screener_path=SCREENER)
