from __future__ import annotations

import hashlib
import importlib
import json

import pytest

from ibkr_paper_30d.canonical import sha256_json


def contracts():
    return importlib.import_module("ibkr_paper_30d.learning_contracts")


def definition(**changes):
    return {
        "schema": "DAY1_METHOD_DEFINITION_V1",
        "method_id": "breakout",
        "version": 1,
        "parent_version_sha256": None,
        "capital_sleeve": "REGULAR_SLEEVE",
        "method_family": "BREAKOUT",
        "thesis": "Continuation after a confirmed breakout.",
        "instrument_scope": ["STK:SPY"],
        "holding_horizon_seconds": 3600,
        "entry_rule": "Price exceeds prior high by 10 bps.",
        "exit_rule": "Exit after one hour or invalidation.",
        "invalidation_rule": "Price returns below breakout level.",
        "cost_assumptions": {"fees_usd": "2.00", "slippage_bps": "1.0"},
        "evidence_refs": ["history-1"],
        **changes,
    }


def trial(incumbent="a" * 64, candidate="b" * 64, **changes):
    return {
        "schema": "DAY1_LEARNING_TRIAL_V1", "trial_id": "breakout-2",
        "capital_sleeve": "REGULAR_SLEEVE",
        "incumbent_version_sha256": incumbent, "candidate_version_sha256": candidate,
        "hypothesis": "An additional volume condition improves net expectancy.",
        "start_at_utc": "2026-12-02T15:00:00Z", "end_at_utc": "2026-12-03T15:00:00Z",
        "minimum_observations_per_arm": 2,
        "required_expectancy_improvement_usd": "1.00",
        "maximum_provider_attempts": 12, "maximum_known_tokens": 100000,
        **changes,
    }


def artifact_history(document, path="experiments/learning/method.json", rid="write-method"):
    content = json.dumps(document)
    digest = hashlib.sha256(content.encode()).hexdigest()
    return [
        {"type": "model_turn", "payload": {"research_requests": [
            {"request_id": rid, "tool": "WORKSPACE", "arguments": {
                "operation": "write", "path": path, "content": content}}
        ]}},
        {"type": "research_result", "payload": {"request_id": rid, "tool": "WORKSPACE",
         "success": True, "data": {"artifact": {"path": path, "sha256": digest}}}},
    ], digest


def test_method_definition_is_strict_and_preserves_canonical_identity():
    value = definition()
    assert contracts().parse_method_definition(value) == value
    with pytest.raises(ValueError):
        contracts().parse_method_definition({**value, "future_outcome": "+10"})


@pytest.mark.parametrize("changes", [
    {"version": True}, {"version": 0}, {"holding_horizon_seconds": -1},
    {"cost_assumptions": {"fees_usd": "NaN"}}, {"instrument_scope": []},
    {"version": 2, "parent_version_sha256": None},
    {"capital_sleeve": []}, {"capital_sleeve": {}},
])
def test_method_definition_rejects_unusable_rules(changes):
    with pytest.raises(ValueError):
        contracts().parse_method_definition(definition(**changes))


@pytest.mark.parametrize("changes", [
    {"end_at_utc": "2026-12-01T00:00:00Z"},
    {"start_at_utc": "2026-12-02T15:00:00"},
    {"minimum_observations_per_arm": True}, {"maximum_provider_attempts": 0},
    {"required_expectancy_improvement_usd": "Infinity"},
    {"candidate_version_sha256": "a" * 64},
    {"capital_sleeve": []}, {"capital_sleeve": {}},
])
def test_trial_rejects_invalid_chronology_budgets_or_comparison(changes):
    with pytest.raises(ValueError):
        contracts().parse_learning_trial(trial(**changes))


def test_adapt_requires_verified_changed_artifact_and_known_parent():
    parent = definition()
    parent_sha = sha256_json(parent)
    changed = definition(version=2, parent_version_sha256=parent_sha,
                         entry_rule="Price exceeds prior high by 10 bps and relative volume exceeds 2.")
    history, artifact_sha = artifact_history(changed)
    revision = dict(method_id="breakout", version=2, definition_sha256=sha256_json(changed),
                    parent_version_sha256=parent_sha, artifact_path="experiments/learning/method.json",
                    artifact_sha256=artifact_sha, change_summary="Add a volume condition.",
                    validation_plan="Compare two prospective arms after costs.")
    check = contracts().validate_methodology_revision
    assert check(revision, history=history, definitions={parent_sha: parent}) is None
    assert check(revision, history=[], definitions={parent_sha: parent}) is not None
    assert check(revision, history=history, definitions={}) is not None
    history[-1]["payload"]["data"]["artifact"]["sha256"] = "f" * 64
    assert check(revision, history=history, definitions={parent_sha: parent}) is not None


def test_adapt_cannot_be_credited_by_renaming_or_changing_only_evidence_refs():
    parent = definition()
    parent_sha = sha256_json(parent)
    renamed = definition(version=2, parent_version_sha256=parent_sha,
                         method_family="BREAKOUT_V2", evidence_refs=["new-id"])
    history, artifact_sha = artifact_history(renamed)
    revision = dict(method_id="breakout", version=2, definition_sha256=sha256_json(renamed),
                    parent_version_sha256=parent_sha, artifact_path="experiments/learning/method.json",
                    artifact_sha256=artifact_sha, change_summary="Renamed.", validation_plan="Compare.")
    assert "UNCHANGED" in contracts().validate_methodology_revision(
        revision, history=history, definitions={parent_sha: parent})


def test_missing_method_version_preserves_historical_proposal_hash():
    from test_regret_observation import _proposal
    proposal = _proposal()
    assert "method_version_sha256" not in proposal.model_dump(mode="json")
    assert "forecast_basis" not in proposal.model_dump(mode="json")
    changed = proposal.model_copy(update={"method_version_sha256": "a" * 64})
    assert changed.model_dump(mode="json")["method_version_sha256"] == "a" * 64
    forecast = proposal.model_copy(update={"forecast_basis": "REALIZED_NET_PNL_AT_POSITION_CLOSE"})
    assert forecast.model_dump(mode="json")["forecast_basis"] == "REALIZED_NET_PNL_AT_POSITION_CLOSE"


def test_learning_contract_advertises_schemas_and_no_execution_authority():
    protocol = contracts().learning_protocol()
    assert protocol["method_definition"]["schema"] == "DAY1_METHOD_DEFINITION_V1"
    assert protocol["trial"]["schema"] == "DAY1_LEARNING_TRIAL_V1"
    assert protocol["automatic_promotion"] is False
    assert protocol["model_calls_required_for_evaluation"] == 0


def test_adapt_cannot_change_canonical_family_within_same_method_lineage():
    parent = definition()
    parent_sha = sha256_json(parent)
    changed = definition(version=2, parent_version_sha256=parent_sha, method_family="COMPLETELY_NEW",
                         entry_rule="A materially different condition.")
    history, artifact_sha = artifact_history(changed)
    revision = dict(method_id="breakout", version=2, definition_sha256=sha256_json(changed),
                    parent_version_sha256=parent_sha, artifact_path="experiments/learning/method.json",
                    artifact_sha256=artifact_sha, change_summary="Changed", validation_plan="Compare")
    assert contracts().validate_methodology_revision(revision, history=history, definitions={parent_sha: parent}) is not None
