"""Offline regression for fixed bootstrap overflow and exact bundle references."""
import copy
import json
from types import SimpleNamespace

import pytest

from ibkr_paper_30d.autonomy_bootstrap import AutonomyBootstrapBuilder, MAX_BOOTSTRAP_BYTES
from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider
from ibkr_paper_30d.autonomous_runtime import build_request
from ibkr_paper_30d.canonical import canonical_bytes, sha256_json
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.provider_consumption import classify_provider_failure
from test_autonomy_bootstrap import _bundle, Toolbox, _append_final


def oversized_bundle():
    # Intentionally well above 32 KiB even without optional history. The
    # previous 19,200-byte fixture did not guarantee this condition.
    return _bundle().model_copy(update={
        "multi_sleeve_portfolio":{"schema":"MULTI_SLEEVE_PORTFOLIO_V4",
                                 "sleeves":{"regular":{"equity":"500"},"continuous":{"equity":"500"}},
                                 "fixture":"p"*9000},
        "contract_ownership_snapshot":{"fixture":"o"*26000},
        "product_capability_snapshot":{"fixture":"c"*2400},
    })


def render(bundle, bootstrap, *, deduplicate):
    req=build_request(bundle,model="gpt-5.6-sol",reasoning_effort="max",
                      experiment_id="offline-bootstrap-test",timeout_seconds=180,trigger="OFFLINE_TEST")
    return CodexAutonomousCLIProvider._prompt_payload(req,bundle,[],[],
        first_process_bootstrap=bootstrap,deduplicate_context=deduplicate)


def resolve(root, pointer):
    assert pointer.startswith("#/")
    for part in pointer[2:].split("/"):
        root=root[part]
    return root


@pytest.mark.parametrize("deduplicate",[False,True])
def test_oversized_fixed_bootstrap_fits_without_losing_exact_authority(tmp_path,deduplicate):
    bundle=oversized_bundle()
    before=copy.deepcopy(bundle.model_dump(mode="json"))
    digest=bundle.sha256
    with Database.open(tmp_path/"fixture.sqlite3") as db:
        for i in range(5):
            _append_final(db,i)
        bootstrap=AutonomyBootstrapBuilder(db).build(bundle=bundle,toolbox=Toolbox(),execute_paper=False)
    assert "bundle_reference_binding" in bootstrap
    assert len(canonical_bytes(bootstrap))<=MAX_BOOTSTRAP_BYTES
    assert len(bootstrap["continuity"]["recent_accepted_decisions"])==5
    payload=render(bundle,bootstrap,deduplicate=deduplicate)
    assert payload["bundle"]==before
    assert bundle.sha256==digest
    assert payload["mandate"]["objective"]=="Maximize terminal experimental PAPER equity over the remaining experiment horizon."
    assert bootstrap["permissions"]["order_authority"]=="DISABLED"
    pairs={
        "current_state/subledger":"experiment_subledger_snapshot",
        "current_state/multi_sleeve_authority/portfolio":"multi_sleeve_portfolio",
        "current_state/multi_sleeve_authority/contract_ownership":"contract_ownership_snapshot",
        "current_state/multi_sleeve_authority/product_capabilities":"product_capability_snapshot",
    }
    locations=payload["model_context_references"]["reference_locations"]
    for path,field in pairs.items():
        target="#/first_process_bootstrap/"+path
        value=resolve(payload,target)
        if target in locations:
            assert value=={"$ref":"#/bundle/"+field}
            assert resolve(payload,value["$ref"])==before[field]
        else:
            assert value==before[field]
    assert sum(location.startswith("#/first_process_bootstrap/") for location in locations)>=3
    expanded=copy.deepcopy(bootstrap)
    del expanded["bundle_reference_binding"]
    for path,field in pairs.items():
        parent=expanded
        segments=path.split("/")
        for part in segments[:-1]:
            parent=parent[part]
        parent[segments[-1]]=copy.deepcopy(before[field])
    fixed=copy.deepcopy(expanded)
    for field,value in fixed["continuity"].items():
        if isinstance(value,list):
            fixed["continuity"][field]=[]
    assert len(canonical_bytes(fixed))>MAX_BOOTSTRAP_BYTES
    assert len(canonical_bytes(expanded))-len(canonical_bytes(bootstrap))>30000
    assert len(canonical_bytes(payload["first_process_bootstrap"]))<=MAX_BOOTSTRAP_BYTES


def test_reported_quota_jsonl_is_already_recognized_by_base_classifier():
    # The owner's stored alert, not a new provider invocation.
    message="You've hit your usage limit. Visit https://chatgpt.com/settings/usage to purchase more credits or try again at Dec 10th, 2026 7:25 AM."
    output="\n".join(map(json.dumps,[{"type":"thread.started"},{"type":"turn.started"},
         {"type":"error","message":message},{"type":"turn.failed","error":{"message":message}}]))
    assert classify_provider_failure(output,"",1)=="PROVIDER_USAGE_EXHAUSTED"


@pytest.mark.parametrize("deduplicate",[False,True])
def test_serializer_rejects_stale_and_tampered_compact_bootstrap(tmp_path,deduplicate):
    bundle=oversized_bundle()
    with Database.open(tmp_path/"fixture.sqlite3") as db:
        compact=AutonomyBootstrapBuilder(db).build(bundle=bundle,toolbox=Toolbox(),execute_paper=False)
    assert "bundle_reference_binding" in compact
    changed=bundle.model_copy(update={"decision_cycle_id":"next-cycle"})
    with pytest.raises(RuntimeError,match="BOOTSTRAP_REFERENCE_BUNDLE_MISMATCH"):
        render(changed,compact,deduplicate=deduplicate)
    tampered=copy.deepcopy(compact)
    tampered["current_state"]["multi_sleeve_authority"]["portfolio"]={"$ref":"#/bundle/contract_ownership_snapshot"}
    with pytest.raises(RuntimeError,match="BOOTSTRAP_REFERENCE_VALUE_MISMATCH"):
        render(bundle,tampered,deduplicate=deduplicate)
    missing=copy.deepcopy(compact)
    del missing["bundle_reference_binding"]
    with pytest.raises(RuntimeError,match="BOOTSTRAP_REFERENCE_BINDING_MISSING"):
        render(bundle,missing,deduplicate=deduplicate)


def test_pending_bootstrap_is_refreshed_before_another_cycle(tmp_path):
    from ibkr_paper_30d.autonomous_runtime import run_autonomous_cycle
    bundle=oversized_bundle()
    new=bundle.model_copy(update={"decision_cycle_id":"next-cycle",
         "contract_ownership_snapshot":{"fixture":"new"*7000}})
    def forbidden(*args,**kwargs):
        pytest.fail("No model process is permitted")
    provider=CodexAutonomousCLIProvider(runner=forbidden)
    class StopBeforeProvider:
        def begin(self,*args,**kwargs):
            raise RuntimeError("FIXTURE_STOP_BEFORE_PROVIDER")
    with Database.open(tmp_path/"fixture.sqlite3") as db:
        old=AutonomyBootstrapBuilder(db).build(bundle=bundle,toolbox=Toolbox(),execute_paper=False)
        provider.install_first_process_bootstrap(old)
        provider._autonomy_bootstrap_initialized=True
        assert provider.first_process_bootstrap_needs_refresh(new)
        with pytest.raises(RuntimeError,match="FIXTURE_STOP_BEFORE_PROVIDER"):
            run_autonomous_cycle(new,database=db,provider=provider,toolbox=Toolbox(),
                provider_lifecycle=StopBeforeProvider(),broker_time_reader=lambda:"2026-12-07T00:00:00Z")
    value=provider._take_first_process_bootstrap()
    assert value["bundle_reference_binding"]["bundle_sha256"]==new.sha256
    assert render(new,value,deduplicate=False)["bundle"]==new.model_dump(mode="json")
