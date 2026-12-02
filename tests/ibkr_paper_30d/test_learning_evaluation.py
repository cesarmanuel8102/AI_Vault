from __future__ import annotations

import importlib
import json
from copy import deepcopy

import pytest

from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace
from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.persistence import Database
from test_learning_contracts import definition, trial
from test_learning_cache import append

NOW = "2026-12-02T14:59:00Z"
END = "2026-12-03T15:00:00Z"


def module():
    return importlib.import_module("ibkr_paper_30d.learning_evaluation")


def registered(db, **changes):
    first = definition()
    second = definition(version=2, parent_version_sha256=sha256_json(first), entry_rule="Breakout with relative volume above 2.")
    m = module()
    m.register_method_definition(db, first, as_of_utc=NOW)
    m.register_method_definition(db, second, as_of_utc=NOW)
    plan = trial(sha256_json(first), sha256_json(second), **changes)
    return m.register_learning_trial(db, plan, as_of_utc=NOW), first, second


def closed(version, trade_id, net, **changes):
    return {"trade_id": trade_id, "method_version_sha256": version,
            "capital_sleeve": "REGULAR_SLEEVE", "proposal_sha256": trade_id,
            "opened_at_utc": "2026-12-02T15:10:00Z", "closed_at_utc": "2026-12-02T16:10:00Z",
            "opening_fill_sequence": 10, "final_fill_sequence": 11,
            "accepted_result_sequence": 5, "accepted_at_utc": "2026-12-02T15:01:00Z",
            "accepted_scope": {},
            "net_pnl_usd": str(net), "fees_usd": "2", "gross_pnl_usd": str(net + 2),
            "expected_economics": {"expected_value": "4", "probability_profit": "0.75", "forecast_basis": "REALIZED_NET_PNL_AT_POSITION_CLOSE"},
            **changes}


def projection(record):
    p = record["plan"]
    return {"actual": {"closed_trades": [
        closed(p["incumbent_version_sha256"], "i1", 2),
        closed(p["incumbent_version_sha256"], "i2", 0),
        closed(p["candidate_version_sha256"], "c1", 6),
        closed(p["candidate_version_sha256"], "c2", 4),
    ]}, "exclusions": {}}


def test_trial_registration_is_idempotent_and_survives_restart(tmp_path):
    path = tmp_path / "state.db"
    with Database.open(path) as db:
        record, _, _ = registered(db)
        again = module().register_learning_trial(db, record["plan"], as_of_utc=NOW)
        assert again == record
    with Database.open(path) as db:
        state = module().learning_state(db)
        assert len(state["definitions"]) == 2
        assert len(state["trials"]) == 1
        assert state["trials"][0]["plan_sha256"] == sha256_json(record["plan"])


def test_registered_ids_cannot_be_mutated_backdated_or_overlapped(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        record, first, _ = registered(db)
        with pytest.raises(ValueError, match="IMMUTABLE"):
            module().register_method_definition(db, {**first, "entry_rule": "Changed silently"}, as_of_utc=NOW)
        with pytest.raises(ValueError, match="IMMUTABLE"):
            module().register_learning_trial(db, {**record["plan"], "maximum_provider_attempts": 99}, as_of_utc=NOW)
        with pytest.raises(ValueError, match="PROSPECTIVE"):
            module().register_learning_trial(db, {**record["plan"], "trial_id": "backdated", "start_at_utc": "2026-12-01T12:00:00Z"}, as_of_utc=NOW)
        with pytest.raises(ValueError, match="OVERLAP"):
            module().register_learning_trial(db, {**record["plan"], "trial_id": "overlap"}, as_of_utc=NOW)


def test_unchanged_alias_definition_cannot_reset_method_history(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        _, first, _ = registered(db)
        with pytest.raises(ValueError, match="ALIAS"):
            module().register_method_definition(db, {**first, "method_id": "brand-new", "method_family": "BREAKOUT_NEW"}, as_of_utc=NOW)


def test_method_versions_cannot_rename_family_to_erase_quarantine(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        first = definition()
        module().register_method_definition(db, first, as_of_utc=NOW)
        with pytest.raises(ValueError, match="FAMILY"):
            module().register_method_definition(db, definition(version=2, parent_version_sha256=sha256_json(first),
                method_family="COMPLETELY_NEW", entry_rule="Changed conditions"), as_of_utc=NOW)


def test_paired_evaluation_waits_until_fixed_end_and_does_not_promote(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        facts = projection(record)
        preview = module().evaluate_learning_trial(record, facts, as_of_utc="2026-12-02T17:00:00Z")
        assert preview["status"] == "PENDING"
        result = module().evaluate_learning_trial(record, facts, as_of_utc=END)
        assert result["status"] == "CANDIDATE_SUPPORTED"
        assert result["expectancy_improvement_usd"] == "4"
        assert result["automatic_promotion"] is False
        assert result["causal_claim"] == "NOT_ESTABLISHED"
        assert result["candidate"]["calibration"]["brier_score"] == "0.0625"


def test_trial_excludes_legacy_early_future_and_other_sleeve_outcomes(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        facts = projection(record)
        c = record["plan"]["candidate_version_sha256"]
        facts["actual"]["closed_trades"] = [
            closed(None, "legacy", 100),
            closed(c, "early", 100, opened_at_utc="2026-12-02T14:00:00Z"),
            closed(c, "future", 100, closed_at_utc="2026-12-04T15:00:00Z"),
            closed(c, "other", 100, capital_sleeve="CONTINUOUS_SLEEVE"),
        ]
        result = module().evaluate_learning_trial(record, facts, as_of_utc=END)
        assert result["status"] == "INSUFFICIENT_EVIDENCE"
        assert result["candidate"]["closed_trade_count"] == 0
        assert result["candidate"]["expectancy_usd"] is None


def test_forecast_calibration_does_not_score_ambiguous_legacy_expectations(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        facts = projection(record)
        for trade in facts["actual"]["closed_trades"]:
            trade["expected_economics"].pop("forecast_basis")
        result = module().evaluate_learning_trial(record, facts, as_of_utc=END)
        assert result["candidate"]["calibration"]["forecast_count"] == 0
        assert result["candidate"]["calibration"]["brier_score"] is None
        assert result["candidate"]["calibration"]["unscored_forecast_count"] == 2


def test_same_trade_cannot_be_counted_twice_and_conflict_fails(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        facts = projection(record)
        facts["actual"]["closed_trades"].append(deepcopy(facts["actual"]["closed_trades"][0]))
        assert module().evaluate_learning_trial(record, facts, as_of_utc=END)["incumbent"]["closed_trade_count"] == 2
        facts["actual"]["closed_trades"][-1]["net_pnl_usd"] = "999"
        with pytest.raises(RuntimeError, match="CONFLICT"):
            module().evaluate_learning_trial(record, facts, as_of_utc=END)


def test_unknown_usage_is_visible_and_attempt_budget_still_stops_optional_trial(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db, maximum_provider_attempts=2)
        for index, usage in enumerate(({"input_tokens": 5, "output_tokens": 3, "coverage": "COMPLETE"}, {})):
            append(db, "provider_attempt", {"learning_trial_ids": [record["plan"]["trial_id"]], "usage": usage}, "attempt" + str(index))
        usage = module().trial_consumption(db, record, as_of_utc=END)
        assert usage["attempt_count"] == 2
        assert usage["known_tokens"] == 8
        assert usage["unreported_attempts"] == 1
        assert usage["coverage"] == "INCOMPLETE"
        result = module().evaluate_learning_trial(record, projection(record), as_of_utc="2026-12-02T17:00:00Z", usage=usage)
        assert result["next_action"] == "STOP_OPTIONAL_TRIAL_WORK_BUDGET"
        assert result["operational_management_continues"] is True


def test_usage_counts_attempt_started_in_window_even_if_receipt_arrives_after_end(tmp_path):
    from ibkr_paper_30d.canonical import canonical_bytes
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        receipt = {"learning_trial_ids": [record["plan"]["trial_id"]], "started_at_utc": "2026-12-03T14:59:00Z",
                   "usage": {"input_tokens": 20, "output_tokens": 3, "coverage": "COMPLETE"}}
        db.execute("INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            ("late-attempt", "cycle", "inv", 1, "provider_attempt", canonical_bytes(receipt).decode(), sha256_json(receipt), "2026-12-03T15:02:00Z"))
        usage = module().trial_consumption(db, record, as_of_utc="2026-12-03T15:03:00Z")
        assert usage["attempt_count"] == 1
        assert usage["known_tokens"] == 23
        assert module().trial_consumption(db, record, as_of_utc=END)["attempt_count"] == 0


def test_trial_result_keeps_pending_evidence_coverage(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        facts = projection(record)
        facts["actual"]["coverage"] = {"commission_pending_fill_count": 3}
        assert module().evaluate_learning_trial(record, facts, as_of_utc=END)["source_coverage"]["commission_pending_fill_count"] == 3


def test_workspace_synchronization_retains_invalid_trial_and_registers_valid_artifacts(tmp_path):
    workspace = AutonomyWorkspace(tmp_path / "ws")
    first = definition()
    second = definition(version=2, parent_version_sha256=sha256_json(first), entry_rule="New condition.")
    plan = trial(sha256_json(first), sha256_json(second))
    for name, document in (("a-method", first), ("b-method", second), ("c-trial", plan), ("d-invalid", {"schema": "DAY1_LEARNING_TRIAL_V1", "trial_id": "broken"})):
        workspace.write_artifact("experiments/learning/" + name + ".json", json.dumps(document))
    with Database.open(tmp_path / "state.db") as db:
        result = module().synchronize_learning_artifacts(db, workspace=workspace, as_of_utc=NOW)
        assert len(result["definitions"]) == 2
        assert len(result["trials"]) == 1
        assert result["rejected_artifacts"][0]["path"].endswith("d-invalid.json")
        module().synchronize_learning_artifacts(db, workspace=workspace, as_of_utc=NOW)
        assert db.execute("SELECT COUNT(*) FROM autonomous_research_events WHERE event_type='learning_artifact_rejected'").fetchone()[0] == 1


def test_closed_trial_context_uses_historical_cutoff_and_frozen_result(tmp_path, monkeypatch):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        from test_autonomous_runtime import bundle
        b = bundle().model_copy(update={"utc_timestamp": "2026-12-04T15:00:00Z"})
        history_projection = projection(record)
        observed_cutoffs = []
        def historical(db, *, as_of_utc):
            observed_cutoffs.append(str(as_of_utc))
            return history_projection
        monkeypatch.setattr(module(), "build_economic_learning_projection", historical)
        result = module().build_learning_context(db, workspace=None, bundle=b, projection={"actual": {"closed_trades": []}})
        assert result["trials"][0]["status"] == "CANDIDATE_SUPPORTED"
        assert observed_cutoffs == [END]
        history_projection["actual"]["closed_trades"] = []
        repeated = module().build_learning_context(db, workspace=None, bundle=b, projection={"actual": {"closed_trades": []}})
        assert repeated["trials"][0]["status"] == "CANDIDATE_SUPPORTED"
        assert observed_cutoffs == [END]


def test_model_context_bounds_definition_history_but_host_keeps_registry(tmp_path):
    with Database.open(tmp_path / "state.db") as db:
        for index in range(30):
            module().register_method_definition(db, definition(method_id=f"m-{index}", entry_rule=f"Rule {index}"), as_of_utc=NOW)
        from test_autonomous_runtime import bundle
        b = bundle().model_copy(update={"utc_timestamp": "2026-12-02T15:01:00Z"})
        context = module().build_learning_context(db, workspace=None, bundle=b, projection={"actual": {"closed_trades": []}})
        assert len(context["method_definitions"]) <= 12
        assert len(module().learning_state(db)["definitions"]) == 30


def test_invalid_registered_contract_is_integrity_failure_even_with_valid_event_hash(tmp_path):
    from ibkr_paper_30d.decision_diagnostics import EconomicLearningIntegrityError
    with Database.open(tmp_path / "state.db") as db:
        append(db, "learning_method_registered", {"definition": {"schema": "DAY1_METHOD_DEFINITION_V1"}}, "invalid-registration")
        with pytest.raises(EconomicLearningIntegrityError):
            module().learning_state(db)


def test_malformed_artifacts_are_rejected_locally_without_starving_later_valid_files(tmp_path):
    workspace = AutonomyWorkspace(tmp_path / "ws")
    workspace.write_artifact("experiments/learning/000-schema.json", json.dumps({"schema": []}))
    for index in range(module().MAX_ARTIFACTS_PER_SYNC + 1):
        workspace.write_artifact(f"experiments/learning/a-{index:03}.json",
            json.dumps(definition(capital_sleeve=[], method_id=f"broken-{index}")))
    workspace.write_artifact("experiments/learning/z-valid.json", json.dumps(definition()))
    with Database.open(tmp_path / "state.db") as db:
        for _ in range(3):
            state = module().synchronize_learning_artifacts(db, workspace=workspace, as_of_utc=NOW)
        assert sha256_json(definition()) in state["definitions"]
        assert len(state["rejected_artifacts"]) == module().MAX_ARTIFACTS_PER_SYNC + 2


@pytest.mark.parametrize("changes", [
    {"accepted_at_utc": "2026-12-02T14:30:00Z"},
    {"accepted_result_sequence": 0},
    {"accepted_scope": {"epoch_id": "another-epoch"}},
    {"accepted_at_utc": "2026-12-02T16:30:00Z"},
    {"accepted_at_utc": None},
])
def test_pretrial_or_unproven_decision_cannot_join_prospective_trial(tmp_path, changes):
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db)
        facts = projection(record)
        for trade in facts["actual"]["closed_trades"]:
            trade.update(changes)
        result = module().evaluate_learning_trial(record, facts, as_of_utc=END)
        assert result["candidate"]["closed_trade_count"] == 0
        assert result["incumbent"]["closed_trade_count"] == 0
        assert result["status"] == "INSUFFICIENT_EVIDENCE"


@pytest.mark.parametrize("accepted_before_registration", [True, False])
def test_actual_pending_order_fill_keeps_its_original_decision_time(tmp_path, monkeypatch, accepted_before_registration):
    from test_regret_observation import (_install_multi_universe, _proposal, _persist_review_acceptance,
        _bind_entry_order, _model_fill)
    from ibkr_paper_30d.decision_diagnostics import build_economic_learning_projection
    from ibkr_paper_30d.multi_universe_models import CapitalSleeve
    from ibkr_paper_30d import sleeve_ledger
    m = module()
    scope = {"experiment_id": "experiment-a", "epoch_id": "epoch-a", "clock_event_sha256": "c" * 64,
             "measurement_segment_id": "segment-a"}
    with Database.open(tmp_path / "state.db") as db:
        store = _install_multi_universe(db)
        first = definition(capital_sleeve="CONTINUOUS_SLEEVE")
        second = definition(capital_sleeve="CONTINUOUS_SLEEVE", version=2,
            parent_version_sha256=sha256_json(first), entry_rule="New condition")
        for value in (first, second):
            m.register_method_definition(db, value, as_of_utc="2026-11-15T11:50:00Z")
        proposal = _proposal().model_copy(update={"capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE,
            "method_family": "BREAKOUT", "method_version_sha256": sha256_json(second)}).model_dump(mode="json")
        plan = trial(sha256_json(first), sha256_json(second), capital_sleeve="CONTINUOUS_SLEEVE",
            start_at_utc="2026-11-15T12:07:00Z" if accepted_before_registration else "2026-11-15T12:00:00Z",
            end_at_utc="2026-11-15T16:00:00Z")
        if accepted_before_registration:
            _persist_review_acceptance(db, cycle="staged", proposal=proposal)
        record = m.register_learning_trial(db, plan, scope=scope,
            as_of_utc="2026-11-15T12:06:00Z" if accepted_before_registration else "2026-11-15T11:59:00Z")
        if not accepted_before_registration:
            _persist_review_acceptance(db, cycle="staged", proposal=proposal)
        _bind_entry_order(db, observation={"proposal_sha256": sha256_json(proposal)}, order_ref="entry", cycle="staged")
        monkeypatch.setattr(sleeve_ledger, "utc_now", lambda: "2026-11-15T15:10:00Z")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="1", order_ref="entry", contract="b", action="BUY", price="100"))
        monkeypatch.setattr(sleeve_ledger, "utc_now", lambda: "2026-11-15T15:20:00Z")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="2", order_ref="exit", contract="b", action="SELL", price="110"))
        facts = build_economic_learning_projection(db)
        assert facts["actual"]["closed_trade_count"] == 1
        result = m.evaluate_learning_trial(record, facts, as_of_utc=plan["end_at_utc"])
        assert result["candidate"]["closed_trade_count"] == (0 if accepted_before_registration else 1)
