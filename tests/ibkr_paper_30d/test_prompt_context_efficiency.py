"""Regression tests for exact host duplicates and refresh-safe references."""
import copy
import json
import subprocess

import pytest

from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider
from ibkr_paper_30d.canonical import canonical_bytes
from ibkr_paper_30d.provider_consumption import deduplicate_model_context
from test_autonomous_codex_provider import bundle, request
from test_provider_consumption import _duplicated_context, _expand_references


DEFINITION_REF="#/workspace_context/economic_feedback_policy/method_definitions"
DEFINITION_SOURCE="#/workspace_context/learning_evaluation/method_definitions"
COVERAGE_REF="#/workspace_context/economic_learning_report/coverage"
SHADOW_FAMILIES_REF="#/workspace_context/economic_learning_report/shadow/families"


def _context():
    payload=_duplicated_context()
    workspace=payload["workspace_context"]
    definitions={"v1":{"method_id":"m","rules":{"fixture":"definition"*1000}}}
    workspace["learning_evaluation"]={"method_definitions":definitions,"active_trial_ids":["t"]}
    workspace["economic_feedback_policy"]={"status":"ACTIVE","method_definitions":copy.deepcopy(definitions)}
    coverage={"provenance":[{"fixture":i,"status":"KNOWN"} for i in range(40)]}
    workspace["economic_learning"]["actual"]["coverage"]=coverage
    workspace["economic_learning_report"]["coverage"]=copy.deepcopy(coverage)
    families=[{"method_family":"m"+str(i),"scored_count":i} for i in range(40)]
    workspace["economic_learning"]["shadow"]["families"]=families
    workspace["economic_learning_report"]["shadow"]["families"]=copy.deepcopy(families)
    return payload


def test_new_host_duplicate_pairs_expand_exactly_without_touching_bundle():
    original=_context()
    before=copy.deepcopy(original)
    compact=deduplicate_model_context(original)
    locations=compact["model_context_references"]["reference_locations"]
    assert {DEFINITION_REF,COVERAGE_REF,SHADOW_FAMILIES_REF} <= set(locations)
    assert compact["workspace_context"]["economic_feedback_policy"]["method_definitions"]=={"$ref":DEFINITION_SOURCE}
    assert _expand_references(compact,compact)==before
    assert len(canonical_bytes(before))-len(canonical_bytes(compact))>10000
    assert original==before and compact["bundle"]==before["bundle"]


def test_distinct_method_definitions_never_become_reference():
    value=_context()
    value["workspace_context"]["economic_feedback_policy"]["method_definitions"]["unique"]={"version":2}
    result=deduplicate_model_context(value)
    assert DEFINITION_REF not in result["model_context_references"]["reference_locations"]
    assert _expand_references(result,result)==value


def test_small_new_duplicate_stays_literal_when_reference_metadata_costs_more():
    original = _context()
    workspace = original["workspace_context"]
    coverage = {"fixture": "x" * 94}
    workspace["economic_learning"]["actual"]["coverage"] = coverage
    workspace["economic_learning_report"]["coverage"] = copy.deepcopy(coverage)

    compact = deduplicate_model_context(original)

    locations = compact["model_context_references"]["reference_locations"]
    assert COVERAGE_REF not in locations
    assert {DEFINITION_REF, SHADOW_FAMILIES_REF} <= set(locations)
    assert _expand_references(compact, compact) == original


@pytest.mark.parametrize("changed",[False,True])
def test_actual_process_refresh_preserves_reference_meaning(tmp_path,changed):
    original=_context()
    compact=deduplicate_model_context(original)
    assert DEFINITION_REF in compact["model_context_references"]["reference_locations"]
    learning=copy.deepcopy(original["workspace_context"]["learning_evaluation"])
    learning["active_trial_ids"]=[]
    if changed:
        learning["method_definitions"]["v1"]["rules"]["fixture"]="new version"
    expected=copy.deepcopy(original)
    expected["workspace_context"]["learning_evaluation"]=learning
    sent=[]
    def runner(command,**kwargs):
        sent.append(json.loads(kwargs["input"]))
        return subprocess.CompletedProcess(command,1,"","synthetic offline failure")
    provider=CodexAutonomousCLIProvider(runner=runner)
    provider.workspace_context={"learning_evaluation":learning}
    provider.learning_budget_refresher=lambda:None
    provider._run_recorded_attempt(["codex","--output-last-message",str(tmp_path/"out.json")],
        request=request(bundle()),payload=compact,phase="DISCOVERY",reasoning_effort="max",
        semantic_attempt=1,process_attempt=1)
    assert len(sent)==1
    rendered=sent[0]
    expanded=_expand_references(rendered,rendered)
    assert expanded["workspace_context"]==expected["workspace_context"]
    assert (DEFINITION_REF in rendered["model_context_references"]["reference_locations"]) is not changed
    assert COVERAGE_REF in rendered["model_context_references"]["reference_locations"]
    assert compact["workspace_context"]["learning_evaluation"]["active_trial_ids"]==["t"]


def test_legacy_allowlist_is_preserved_for_auditable_byte_comparison():
    original=_context()
    baseline=deduplicate_model_context(original,additional_learning_references=False)
    candidate=deduplicate_model_context(original)
    old_locations=set(baseline["model_context_references"]["reference_locations"])
    new_locations=set(candidate["model_context_references"]["reference_locations"])
    assert new_locations-old_locations=={DEFINITION_REF,COVERAGE_REF,SHADOW_FAMILIES_REF}
    assert _expand_references(baseline,baseline)==_expand_references(candidate,candidate)==original
    assert len(canonical_bytes(baseline))-len(canonical_bytes(candidate))>10000
