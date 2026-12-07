"""No paid call: verify the actual Day1 prompt serializer with frozen contexts."""
import copy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider
from ibkr_paper_30d.autonomous_runtime import build_request
from ibkr_paper_30d.canonical import canonical_bytes
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from ibkr_paper_30d.screener_trial.snapshot import FrozenContext, apply_frozen_context
from ibkr_paper_30d.screener_trial.probe_quotes import run_probe
from ibkr_paper_30d.screener_trial.budget import BudgetLedger, BudgetExceeded
from test_trial_runner import _bundle_dict
from ib_insync import IB


@pytest.mark.parametrize("deduplicate",[False,True])
def test_same_day1_serializer_preserves_mandate_and_advisory(deduplicate):
    bundle=TraderInputBundle.model_validate(_bundle_dict())
    req=build_request(bundle,model="gpt-5.6-sol",reasoning_effort="max",
                      experiment_id="offline-test",timeout_seconds=180,trigger="TRIAL_SHADOW_PAIR")
    frozen=FrozenContext(bundle.sha256,"workspace",{"economic_learning":{"status":"EMPTY_FIXTURE"}},
                         None,{},"context",{})
    ranking=[{"symbol":"SPY","score":0.5}]
    a,b=SimpleNamespace(),SimpleNamespace()
    apply_frozen_context(a,frozen)
    apply_frozen_context(b,frozen,advisory=ranking)
    def render(p):
        return CodexAutonomousCLIProvider._prompt_payload(
            req,bundle,[],[],workspace_context=p.workspace_context,
            first_process_bootstrap=p.first_process_bootstrap,deduplicate_context=deduplicate)
    pa,pb=render(a),render(b)
    assert pa["mandate"] == pb["mandate"]
    assert pa["mandate"]["objective"] == "Maximize terminal experimental PAPER equity over the remaining experiment horizon."
    assert "advisory_candidate_screen" not in pa["workspace_context"]
    assert pb["workspace_context"]["advisory_candidate_screen"] == ranking
    # Verify the actual byte receipt before normalizing the one derived field.
    # An omission/compaction difference is NOT waived. This fixture is small
    # enough that both arms must retain all their evidence.
    for payload in (pa,pb):
        receipt=payload["prompt_context_compaction"]
        assert receipt["final_bytes"] == len(canonical_bytes(payload))
        assert receipt["applied"] is False
        assert receipt["omitted_payloads"] == 0
    assert pb["prompt_context_compaction"]["final_bytes"] > pa["prompt_context_compaction"]["final_bytes"]
    control, treatment = copy.deepcopy(pa), copy.deepcopy(pb)
    del treatment["workspace_context"]["advisory_candidate_screen"]
    for payload in (control,treatment):
        del payload["prompt_context_compaction"]["final_bytes"]
    assert control == treatment


def test_real_probe_and_real_budget_cannot_be_enabled(tmp_path,monkeypatch):
    def unexpected(*args,**kwargs):
        pytest.fail("real IB connection reached")
    monkeypatch.setattr(IB,"connect",unexpected)
    with pytest.raises(RuntimeError,match="LIVE_TRIAL_DISABLED"):
        run_probe(IB(),[],seconds=1)
    with pytest.raises(BudgetExceeded,match="LIVE_ACTIVITY_DISABLED"):
        BudgetLedger(tmp_path/"forbidden.sqlite3",{"model_invocations":14},simulation_only=False)
    assert not (tmp_path/"forbidden.sqlite3").exists()
