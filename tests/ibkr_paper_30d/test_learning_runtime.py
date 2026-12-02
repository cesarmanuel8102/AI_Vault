from __future__ import annotations

import json
import subprocess

import pytest

from ibkr_paper_30d.persistence import Database
import ibkr_paper_30d.autonomous_runtime as runtime
from test_autonomous_runtime import NoTradeProvider, PassiveToolbox, bundle


def test_failed_projection_clears_previous_report_and_learning_decision_context(tmp_path, monkeypatch):
    provider = NoTradeProvider()
    provider._autonomy_bootstrap_initialized = True
    provider.workspace_context = {
        "economic_learning_report": {"status": "OLD", "actual_net_pnl_usd": "999"},
        "learning_evaluation": {"status": "OLD", "trials": [{"verdict": "CANDIDATE_SUPPORTED"}]},
    }
    def failure(db):
        raise ValueError("synthetic analytical failure")
    monkeypatch.setattr(runtime, "build_economic_learning_projection", failure)
    with Database.open(tmp_path / "state.db") as db:
        result = runtime.run_autonomous_cycle(bundle(), database=db, provider=provider, toolbox=PassiveToolbox())
    assert result["outcome"]["accepted"] is True
    assert provider.workspace_context["economic_learning"]["status"] == "UNAVAILABLE"
    assert provider.workspace_context["economic_learning_report"]["status"] == "UNAVAILABLE"
    assert provider.workspace_context["learning_evaluation"]["status"] == "UNAVAILABLE"
    assert not provider.workspace_context["learning_evaluation"].get("trials")


def test_runtime_attaches_learning_protocol_without_extra_model_invocations(tmp_path):
    provider = NoTradeProvider()
    provider._autonomy_bootstrap_initialized = True
    with Database.open(tmp_path / "state.db") as db:
        result = runtime.run_autonomous_cycle(bundle(), database=db, provider=provider, toolbox=PassiveToolbox())
        assert db.execute("SELECT COUNT(*) FROM trader_invocations").fetchone()[0] == 1
    assert result["outcome"]["accepted"] is True
    assert provider.workspace_context["learning_evaluation"]["status"] == "AVAILABLE"
    assert provider.workspace_context["learning_evaluation"]["protocol"]["automatic_promotion"] is False


def test_provider_attempt_receipt_binds_trial_context_even_when_process_fails(tmp_path):
    import subprocess
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider
    provider = CodexAutonomousCLIProvider(runner=lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 1, "", "unavailable"))
    provider.workspace_context = {"learning_evaluation": {"active_trial_ids": ["trial-1"]}}
    request = runtime.build_request(bundle(), model="gpt-5.6-sol", reasoning_effort="max",
        experiment_id="paper", timeout_seconds=10, trigger="SCHEDULED_SCAN")
    provider._run_recorded_attempt(["codex", "--output-last-message", str(tmp_path / "out.json")], request=request,
        payload={}, phase="DISCOVERY", reasoning_effort="max", semantic_attempt=1, process_attempt=1)
    provider._flush_attempt_receipt()
    assert provider.last_attempt_receipts[0]["learning_trial_ids"] == ["trial-1"]
    assert provider.last_attempt_receipts[0]["usage"]["status"] == "UNAVAILABLE"


def test_model_evidence_details_are_bounded_without_changing_aggregate_facts():
    from ibkr_paper_30d import learning_cache
    projection = {"actual": {"closed_trade_count": 30,
        "families": [{"method_family": "M", "net_pnl_usd": "-100", "closed_trade_count": 30}],
        "closed_trades": [{"trade_id": str(index)} for index in range(30)],
        "open_positions": [{"contract": "SPY", "quantity": "1"}]}, "coverage": {"model_fill_count": 60}}
    compact = learning_cache.model_evidence_projection(projection)
    assert len(compact["actual"]["closed_trades"]) == 20
    assert compact["actual"]["closed_trade_count"] == 30
    assert compact["actual"]["families"][0]["net_pnl_usd"] == "-100"
    assert compact["actual"]["open_positions"] == projection["actual"]["open_positions"]
    assert compact["detail_coverage"]["omitted_closed_trades"] == 10
    assert len(projection["actual"]["closed_trades"]) == 30


def test_host_validation_retains_older_registered_definitions_outside_prompt():
    from types import SimpleNamespace
    from ibkr_paper_30d import autonomous_research
    provider = SimpleNamespace(workspace_context={"economic_feedback_policy": {
        "status": "ACTIVE", "method_definitions": {"recent": {"version": 2}}}},
        learning_method_definitions={"older": {"version": 1}, "recent": {"version": 2}})
    policy = autonomous_research._economic_feedback_context(provider)
    assert "older" in policy["method_definitions"]
    assert "older" not in provider.workspace_context["economic_feedback_policy"]["method_definitions"]


def test_attempt_is_durable_before_launch_and_survives_missing_completion(tmp_path, monkeypatch):
    from ibkr_paper_30d import autonomous_research, provider_consumption, learning_evaluation
    from test_learning_evaluation import registered
    now = "2026-12-02T15:05:00Z"
    monkeypatch.setattr(autonomous_research, "utc_now", lambda: now)
    monkeypatch.setattr(provider_consumption, "utc_now", lambda: now)
    path = tmp_path / "state.db"
    with Database.open(path) as db:
        record, _, _ = registered(db, maximum_provider_attempts=1)
        def interrupted(command, **kwargs):
            rows = db.execute("SELECT payload_json FROM autonomous_research_events WHERE event_type='provider_attempt_started'").fetchall()
            assert len(rows) == 1
            assert json.loads(rows[0][0])["learning_trial_ids"] == [record["plan"]["trial_id"]]
            assert db.execute("SELECT COUNT(*) FROM autonomous_research_events WHERE event_type='provider_attempt'").fetchone()[0] == 0
            raise RuntimeError("process lost before completion observer")
        provider = autonomous_research.CodexAutonomousCLIProvider(runner=interrupted)
        provider.workspace_context = {"learning_evaluation": learning_evaluation.build_learning_context(
            db, workspace=None, bundle=bundle().model_copy(update={"utc_timestamp": now}), projection={})}
        provider_consumption.install_provider_attempt_recorder(provider, db)
        request = runtime.build_request(bundle(), model="gpt-5.6-sol", reasoning_effort="max",
            experiment_id="paper", timeout_seconds=10, trigger="SCHEDULED_SCAN")
        with pytest.raises(RuntimeError, match="process lost"):
            provider._run_recorded_attempt(["codex", "--output-last-message", str(tmp_path / "out.json")],
                request=request, payload={}, phase="DISCOVERY", reasoning_effort="max", semantic_attempt=1, process_attempt=1)
        # Deliberately no flush: a killed host cannot run its finally handlers.
    with Database.open(path) as db:
        usage = learning_evaluation.trial_consumption(db, record, as_of_utc=now)
        assert usage["attempt_count"] == usage["unreported_attempts"] == 1
        assert usage["coverage"] == "INCOMPLETE"


def test_optional_trial_budget_refreshes_between_process_retries_without_stopping_operations(tmp_path, monkeypatch):
    from ibkr_paper_30d import autonomous_research, provider_consumption, learning_evaluation
    from test_learning_evaluation import registered
    from test_autonomous_codex_provider import _consumption_response, request as provider_request, bundle as provider_bundle
    now = "2026-12-02T15:05:00Z"
    monkeypatch.setattr(autonomous_research, "utc_now", lambda: now)
    monkeypatch.setattr(provider_consumption, "utc_now", lambda: now)
    prompts = []
    with Database.open(tmp_path / "state.db") as db:
        record, _, _ = registered(db, maximum_provider_attempts=1)
        def runner(command, **kwargs):
            prompts.append(json.loads(kwargs["input"]))
            if len(prompts) == 1:
                return subprocess.CompletedProcess(command, 1, "", "temporary unavailable")
            return _consumption_response(command)
        provider = autonomous_research.CodexAutonomousCLIProvider(runner=runner, retry_sleep=lambda _: None)
        provider.workspace_context = {"learning_evaluation": learning_evaluation.build_learning_context(
            db, workspace=None, bundle=bundle().model_copy(update={"utc_timestamp": now}), projection={})}
        provider_consumption.install_provider_attempt_recorder(provider, db)
        current = provider_bundle()
        turn = provider.next_turn(provider_request(current), current, [], [])
        assert turn.decision == "NO_TRADE"
        assert len(prompts) == 2
        assert prompts[0]["workspace_context"]["learning_evaluation"]["active_trial_ids"] == [record["plan"]["trial_id"]]
        second = prompts[1]["workspace_context"]["learning_evaluation"]
        assert second["active_trial_ids"] == []
        assert second["trials"][0]["next_action"] == "STOP_OPTIONAL_TRIAL_WORK_BUDGET"
        assert learning_evaluation.trial_consumption(db, record, as_of_utc=now)["attempt_count"] == 1
        assert db.execute("SELECT COUNT(*) FROM autonomous_research_events WHERE event_type='provider_attempt'").fetchone()[0] == 2
