from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from ibkr_paper_30d.canonical import canonical_bytes, sha256_json
from ibkr_paper_30d.autonomous_research import (
    AutonomousTradeProposal,
    CodexAutonomousCLIProvider,
    _resolve_codex_executable,
)
from ibkr_paper_30d.autonomous_runtime import build_request
from ibkr_paper_30d.economic_feedback import build_economic_feedback_policy
from ibkr_paper_30d.trader_invocation import InvocationRequest, TraderInputBundle
from ibkr_paper_30d import autonomous_research


def bundle() -> TraderInputBundle:
    return TraderInputBundle(
        decision_cycle_id="cycle-provider-1",
        utc_timestamp="2026-09-20T20:00:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": "500.00"},
        broker_account_snapshot={"declared_options_level": 4},
        positions_snapshot=[],
        open_orders_snapshot=[],
        risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
        kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"},
        candidate_screen_results=[],
        relevant_previous_immutable_decisions=[],
        process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1",
        benchmark_state={},
        experiment_clock={"remaining_days": 30},
    )


@pytest.mark.skipif(os.name != "nt", reason="Windows process-tree regression")
def test_default_codex_runner_times_out_when_descendant_inherits_output_pipe():
    runner = getattr(autonomous_research, "_run_codex_process", None)
    assert callable(runner), "tree-safe Codex runner is required"
    child = (
        "import subprocess,sys,time; "
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); "
        "time.sleep(30)"
    )

    started = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        runner(
            [sys.executable, "-c", child],
            input="",
            text=True,
            capture_output=True,
            timeout=0.25,
            check=False,
        )

    # The runner allows up to three 5-second Windows cleanup steps. Check
    # that inherited handles cannot keep it waiting for the 30-second child.
    assert time.monotonic() - started < 20.0


def test_default_codex_runner_never_uses_unbounded_timeout_cleanup(
    monkeypatch,
) -> None:
    communicate_timeouts: list[float | None] = []

    class HungProcess:
        pid = 4242
        returncode = None

        def communicate(self, *, input=None, timeout=None):
            communicate_timeouts.append(timeout)
            if len(communicate_timeouts) <= 2:
                raise subprocess.TimeoutExpired("codex", timeout)
            assert timeout is not None, "timeout cleanup used unbounded communicate()"
            self.returncode = -9
            return "partial-out", "partial-err"

        def kill(self) -> None:
            return None

        def wait(self, *, timeout=None):
            assert timeout is not None, "timeout cleanup used unbounded wait()"
            self.returncode = -9
            return self.returncode

    monkeypatch.setattr(autonomous_research.subprocess, "Popen", lambda *a, **k: HungProcess())
    monkeypatch.setattr(
        autonomous_research.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 0),
    )

    with pytest.raises(subprocess.TimeoutExpired):
        autonomous_research._run_codex_process(
            ["codex"],
            input="request",
            text=True,
            capture_output=True,
            timeout=0.01,
        )

    assert communicate_timeouts
    assert all(timeout is not None for timeout in communicate_timeouts)


def test_default_codex_runner_applies_finite_default_timeout(monkeypatch) -> None:
    observed: list[float | None] = []

    class FastProcess:
        pid = 4243
        returncode = 0

        def communicate(self, *, input=None, timeout=None):
            observed.append(timeout)
            return None, None

    monkeypatch.setattr(autonomous_research.subprocess, "Popen", lambda *a, **k: FastProcess())

    autonomous_research._run_codex_process(["codex"])

    assert observed and observed[0] is not None
    assert observed[0] > 0


def test_default_codex_runner_preserves_subprocess_text_semantics() -> None:
    completed = autonomous_research._run_codex_process(
        [
            sys.executable,
            "-c",
            "import sys; sys.stdout.buffer.write(b'a\\r\\nb\\r')",
        ],
        capture_output=True,
        text=True,
        timeout=5,
    )
    encoded = autonomous_research._run_codex_process(
        [sys.executable, "-c", "print('encoded')"],
        capture_output=True,
        encoding="utf-8",
        timeout=5,
    )
    errors_only = autonomous_research._run_codex_process(
        [sys.executable, "-c", "print('errors')"],
        capture_output=True,
        errors="replace",
        timeout=5,
    )
    echoed = autonomous_research._run_codex_process(
        [sys.executable, "-c", "import sys; print(sys.stdin.read())"],
        input="request",
        capture_output=True,
        text=True,
        timeout=5,
    )

    assert completed.stdout == "a\nb\n"
    assert encoded.stdout == "encoded\n"
    assert errors_only.stdout == "errors\n"
    assert echoed.stdout == "request\n"


def test_default_codex_runner_preserves_check_error_output() -> None:
    with pytest.raises(subprocess.CalledProcessError) as captured:
        autonomous_research._run_codex_process(
            [sys.executable, "-c", "import sys; print('bad', file=sys.stderr); sys.exit(7)"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )

    assert captured.value.returncode == 7
    assert captured.value.stderr == "bad\n"


def test_default_codex_runner_direct_kills_when_taskkill_times_out(
    monkeypatch,
) -> None:
    killed: list[bool] = []

    class HungProcess:
        pid = 4244
        returncode = None

        def communicate(self, *, input=None, timeout=None):
            raise subprocess.TimeoutExpired("codex", timeout)

        def kill(self) -> None:
            killed.append(True)

        def wait(self, *, timeout=None):
            assert timeout is not None
            self.returncode = -9
            return self.returncode

    monkeypatch.setattr(autonomous_research.subprocess, "Popen", lambda *a, **k: HungProcess())

    def taskkill_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("taskkill", 5)

    monkeypatch.setattr(autonomous_research.subprocess, "run", taskkill_timeout)

    with pytest.raises(subprocess.TimeoutExpired):
        autonomous_research._run_codex_process(
            ["codex"], capture_output=True, timeout=0.01
        )

    assert killed == [True]


def request(value: TraderInputBundle) -> InvocationRequest:
    return InvocationRequest(
        decision_cycle_id=value.decision_cycle_id,
        invocation_id="inv-provider-1",
        utc_timestamp="2026-09-20T20:00:01Z",
        requested_model="gpt-5.6-sol",
        actual_model="gpt-5.6-sol",
        model_configuration={"mode": "autonomous_research"},
        reasoning_effort="max",
        input_bundle_sha256=value.sha256,
        risk_policy_version="AGGRESSIVE_CAPITAL_BOUNDARY_V1",
        experiment_id="paper-30d",
        invocation_trigger="SCHEDULED_SCAN",
        timeout_seconds=60,
    )


def _consumption_response(command, *, decision="NO_TRADE", usage=True):
    output_path = Path(command[command.index("--output-last-message") + 1])
    output_path.write_text(json.dumps({
        "mode": "FINAL", "research_requests": [], "decision": decision,
        "proposal": None, "confidence": "0.75", "reasoning_summary": "No edge.",
        "reason_codes": ["NO_EDGE_FOUND"],
    }), encoding="utf-8")
    events = [{"type": "thread.started", "thread_id": "t", "actual_model": "gpt-5.6-sol"}]
    completed = {"type": "turn.completed"}
    if usage:
        completed["usage"] = {"input_tokens": 100, "cached_input_tokens": 60,
                              "output_tokens": 10, "reasoning_output_tokens": 4}
    events.append(completed)
    return subprocess.CompletedProcess(command, 0, stdout="\n".join(map(json.dumps, events)), stderr="")


def _verified_adaptation_fixture():
    from test_economic_feedback import _accountability, _adaptation_revision

    accountability = _accountability(regular_assessment="ADAPT", continuous_assessment="ADAPT")
    history, definitions, sleeves = [], {}, []
    for sleeve in accountability.sleeves:
        revision, events, known = _adaptation_revision(sleeve=sleeve.capital_sleeve.value)
        history.extend(events)
        definitions.update(known)
        sleeves.append(sleeve.model_copy(update={"methodology_revision": revision}))
    history.append({"type": "source_provenance", "payload": {"host_only": True}})
    return accountability.model_copy(update={"sleeves": sleeves}), history, definitions


def test_consumption_records_failed_attempts_and_success_without_raw_content():
    observed = []
    prompts = []

    def runner(command, **kwargs):
        prompts.append(kwargs["input"])
        if len(prompts) < 3:
            return subprocess.CompletedProcess(command, 1, stdout="", stderr="transient SECRET_VALUE")
        return _consumption_response(command)

    provider = CodexAutonomousCLIProvider(runner=runner, retry_sleep=lambda _: None)
    provider.attempt_observer = observed.append
    value = bundle()
    result = provider.next_turn(request(value), value, [], [])

    assert result.decision.value == "NO_TRADE"
    assert len(observed) == 3
    assert [row["process_attempt"] for row in observed] == [1, 2, 3]
    assert [row["outcome"] for row in observed] == ["PROCESS_FAILED", "PROCESS_FAILED", "VALIDATED"]
    assert observed[0]["usage"]["input_tokens"] is None
    assert observed[0]["actual_model"] is None
    assert observed[2]["usage"]["input_tokens"] == 100
    assert observed[2]["actual_model"] == "gpt-5.6-sol"
    assert observed[2]["payload_bytes"] == len(prompts[2].encode("utf-8"))
    assert observed[2]["phase"] == "DISCOVERY"
    assert observed[2]["reasoning_effort"] == "high"
    assert len({row["attempt_id"] for row in observed}) == 3
    assert "SECRET_VALUE" not in json.dumps(observed)
    assert "No edge." not in json.dumps(observed)
    assert provider.last_attempt_receipts == observed


def test_consumption_records_rejected_response_before_semantic_retry():
    observed = []
    calls = []

    def runner(command, **kwargs):
        calls.append(command)
        if len(calls) == 2:
            assert len(observed) == 1
            assert observed[0]["outcome"] == "REJECTED"
            assert observed[0]["failure_code"] == "OUTPUT_INVALID"
        return _consumption_response(command, decision=None if len(calls) == 1 else "NO_TRADE")

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.attempt_observer = observed.append
    value = bundle()
    provider.next_turn(request(value), value, [], [])

    assert [row["semantic_attempt"] for row in observed] == [1, 2]
    assert [row["usage"]["input_tokens"] for row in observed] == [100, 100]
    assert observed[1]["repair_bytes"] > 0
    assert observed[1]["outcome"] == "VALIDATED"
    assert observed[0]["rejection_rules"] == [{"field": "output", "code": "value_error"}]
    assert "rejection_rules" not in observed[1]


def test_attempt_response_bytes_do_not_inherit_a_previous_output_file():
    calls = []

    def runner(command, **kwargs):
        calls.append(command)
        if len(calls) == 2:
            return subprocess.CompletedProcess(command, 1, stdout="", stderr="temporary failure")
        return _consumption_response(command, decision=None if len(calls) == 1 else "NO_TRADE")

    provider = CodexAutonomousCLIProvider(runner=runner, retry_sleep=lambda _: None)
    value = bundle()
    provider.next_turn(request(value), value, [], [])
    receipts = provider.last_attempt_receipts
    assert len(receipts) == 3
    assert receipts[0]["response_bytes"] > 0
    assert receipts[1]["response_bytes"] == 0
    assert receipts[2]["response_bytes"] > 0


def test_consumption_flushes_timeout_with_partial_reported_usage():
    observed = []

    def runner(command, **kwargs):
        raise subprocess.TimeoutExpired(command, 1, output=(
            b'{"type":"turn.completed","usage":{"input_tokens":17,"output_tokens":2}}\n'
        ))

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.attempt_observer = observed.append
    value = bundle()
    with pytest.raises(TimeoutError):
        provider.next_turn(request(value), value, [], [])

    assert len(observed) == 1
    assert observed[0]["outcome"] == "TIMEOUT"
    assert observed[0]["usage"]["input_tokens"] == 17
    assert observed[0]["usage"]["cached_input_tokens"] is None


def test_consumption_records_canary_attempt_and_does_not_leak_previous_turn():
    observed = []

    def runner(command, **kwargs):
        response = _consumption_response(command)
        if "codex-canary-discovery" in str(kwargs["cwd"]):
            Path(command[command.index("--output-last-message") + 1]).write_text(
                json.dumps({"mode": "FINAL", "research_requests": [],
                            "decision": "NO_CANDIDATE", "proposal": None,
                            "reasoning_summary": "No candidate."}), encoding="utf-8")
        return response

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.attempt_observer = observed.append
    value = bundle()
    provider.next_turn(request(value), value, [], [])
    canary_request = request(value).model_copy(update={"model_configuration": {
        "canary_authority_context": {
            "account_identity_sha256": "a" * 64,
            "successor_definition_sha256": "b" * 64,
            "approved_head": "c" * 40,
        },
    }})
    provider.next_canary_candidate(canary_request, value, [], [])

    assert len(observed) == 2
    assert len(provider.last_attempt_receipts) == 1
    assert observed[1]["phase"] == "CANARY_DISCOVERY"
    assert observed[1]["reasoning_effort"] == "max"
    assert observed[1]["outcome"] == "VALIDATED"


def test_provider_can_deduplicate_actual_prompt_without_changing_frozen_bundle():
    from test_provider_consumption import _duplicated_context, _expand_references

    context = _duplicated_context()
    value = bundle().model_copy(update={"continuity_context": context["continuity_authority"]})
    original_hash = value.sha256
    payloads = []

    def runner(command, **kwargs):
        payloads.append(json.loads(kwargs["input"]))
        return _consumption_response(command)

    for enabled in (False, True):
        provider = CodexAutonomousCLIProvider(runner=runner, deduplicate_context=enabled)
        provider.workspace_context = context["workspace_context"]
        provider.next_turn(request(value), value, [], [])

    assert len(canonical_bytes(payloads[1])) < len(canonical_bytes(payloads[0]))
    assert _expand_references(payloads[1], payloads[1])["workspace_context"] == payloads[0]["workspace_context"]
    assert payloads[1]["bundle"] == payloads[0]["bundle"]
    assert value.sha256 == original_hash


@pytest.mark.parametrize("canary", [False, True])
def test_final_repair_payload_limit_is_checked_before_another_process(canary):
    calls = []
    value = bundle()
    invocation = request(value)
    if canary:
        invocation = invocation.model_copy(update={"model_configuration": {"canary_authority_context": {
            "account_identity_sha256": "a" * 64, "successor_definition_sha256": "b" * 64,
            "approved_head": "c" * 40,
        }}})

    def runner(command, **kwargs):
        calls.append(kwargs["input"])
        response = _consumption_response(command, decision=None)
        Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps({
            "mode": "FINAL", "research_requests": [], "decision": None,
            "reasoning_summary": "x" * 700_000,
        }), encoding="utf-8")
        return response

    provider = CodexAutonomousCLIProvider(runner=runner)
    invoke = provider.next_canary_candidate if canary else provider.next_turn
    with pytest.raises(RuntimeError, match="AUTONOMOUS_PROMPT_FIXED_CONTEXT_TOO_LARGE"):
        invoke(invocation, value, [], [])
    assert len(calls) == 1
    assert len(provider.last_attempt_receipts) == 1


def test_prompt_compacts_available_history_when_final_size_metadata_crosses_limit():
    payload = autonomous_research._fit_provider_prompt({
        "bundle": {"current_quote": {"ask": "12.34"}},
        "research_history": [{"type": "tool_result", "payload": "h" * 2000}],
        "semantic_repair": {"invalid_output": {"text": ""}},
    })
    payload["prompt_context_compaction"]["final_bytes"] = 0
    payload["semantic_repair"]["invalid_output"]["text"] = "x" * (
        autonomous_research.MAX_PROVIDER_PROMPT_BYTES - 1 - len(canonical_bytes(payload))
    )
    result = autonomous_research._fit_provider_prompt(payload)
    assert len(canonical_bytes(result)) <= autonomous_research.MAX_PROVIDER_PROMPT_BYTES
    assert result["prompt_context_compaction"]["final_bytes"] == len(canonical_bytes(result))
    assert result["research_history"][0]["type"] == "compacted_history_receipt"
    assert result["bundle"] == payload["bundle"]
    assert result["semantic_repair"] == payload["semantic_repair"]


def test_first_repair_contains_both_independent_contract_errors(continuity_plan_factory):
    accountability, learning_history, definitions = _verified_adaptation_fixture()

    value = bundle().model_copy(update={"open_orders_snapshot": [{
        "orderRef": "order-78", "orderId": 78, "permId": 225256222, "clientId": 17,
    }]})
    invocation = request(value)
    good_plan = continuity_plan_factory(
        decision_cycle_id=invocation.decision_cycle_id, invocation_id=invocation.invocation_id,
        input_bundle_sha256=value.sha256, created_by_model=invocation.actual_model,
        model_attestation_sha256=sha256_json({"actual_model": invocation.actual_model}),
    )
    wrong_plan = good_plan.model_copy(update={"model_attestation_sha256": "f" * 64})
    prompts = []

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        response = _consumption_response(command)
        output_path = Path(command[command.index("--output-last-message") + 1])
        raw = json.loads(output_path.read_text(encoding="utf-8"))
        raw["continuity_plan"] = (wrong_plan if len(prompts) == 1 else good_plan).model_dump(mode="json")
        if len(prompts) > 1:
            raw["economic_accountability"] = accountability.model_dump(mode="json")
        output_path.write_text(json.dumps(raw), encoding="utf-8")
        return response

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.workspace_context = {"economic_feedback_policy": {"status": "ACTIVE", "adaptation_required": True, "method_definitions": definitions}}
    turn = provider.next_turn(invocation, value, learning_history, [])

    assert turn.continuity_plan == good_plan
    assert len(prompts) == 2
    assert all(event["type"] != "source_provenance" for event in prompts[0]["research_history"])
    assert {error["message"] for error in prompts[1]["semantic_repair"]["validation_errors"]} == {
        "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH", "ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED",
    }


@pytest.mark.parametrize("final_error", ["continuity", "economic", "both"])
def test_final_contract_rejection_receipt_describes_the_current_attempt(
    final_error, continuity_plan_factory, tmp_path,
):
    from types import SimpleNamespace
    from test_economic_feedback import _accountability
    from ibkr_paper_30d.persistence import Database
    from ibkr_paper_30d.provider_consumption import install_provider_attempt_recorder

    value = bundle().model_copy(update={"open_orders_snapshot": [{
        "orderRef": "order-78", "orderId": 78, "permId": 225256222, "clientId": 17,
    }]})
    invocation = request(value)
    good_plan = continuity_plan_factory(
        decision_cycle_id=invocation.decision_cycle_id, invocation_id=invocation.invocation_id,
        input_bundle_sha256=value.sha256, created_by_model=invocation.actual_model,
        model_attestation_sha256=sha256_json({"actual_model": invocation.actual_model}),
    )
    wrong_plan = good_plan.model_copy(update={"model_attestation_sha256": "f" * 64})
    calls = []

    def runner(command, **kwargs):
        calls.append(command)
        response = _consumption_response(command, decision=None if len(calls) < 3 else "NO_TRADE")
        output_path = Path(command[command.index("--output-last-message") + 1])
        raw = json.loads(output_path.read_text(encoding="utf-8"))
        raw["continuity_plan"] = (
            wrong_plan if final_error in {"continuity", "both"} else good_plan
        ).model_dump(mode="json")
        if final_error == "continuity":
            raw["economic_accountability"] = _accountability(
                regular_assessment="ADAPT", continuous_assessment="ADAPT",
            ).model_dump(mode="json")
        output_path.write_text(json.dumps(raw), encoding="utf-8")
        return response

    provider = CodexAutonomousCLIProvider(runner=runner)
    # This branch isolates a remaining continuity error: no adaptation is due.
    # Economic/both branches still require accountability and test its current failure receipt.
    provider.workspace_context = {"economic_feedback_policy": {"status": "ACTIVE", "adaptation_required": final_error != "continuity"}}
    with Database.open(tmp_path / "contract-receipts.sqlite3") as db:
        install_provider_attempt_recorder(provider, db)
        loop = autonomous_research.AutonomousResearchLoop(provider, SimpleNamespace(manifest=lambda: []))
        if final_error == "continuity":
            outcome = loop.run(invocation, value)
            assert outcome.validation == "BLOCK"
            assert "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH" in outcome.reason_codes
        else:
            with pytest.raises(
                RuntimeError, match="ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED",
            ) as failure:
                loop.run(invocation, value)
            expected_detail = "ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED"
            if final_error == "both":
                expected_detail = "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH; " + expected_detail
            assert str(failure.value) == provider.last_failure_detail == expected_detail
        rows = [json.loads(row[0]) for row in db.execute(
            "SELECT payload_json FROM autonomous_research_events "
            "WHERE event_type='provider_attempt' ORDER BY sequence"
        )]
    assert len(calls) == len(rows) == 3
    assert [row["outcome"] for row in rows] == ["REJECTED"] * 3
    assert [row["failure_code"] for row in rows[:2]] == ["OUTPUT_INVALID"] * 2
    expected = "ECONOMIC_ACCOUNTABILITY_INVALID" if final_error == "economic" else "CONTINUITY_OUTPUT_INVALID"
    assert rows[-1]["failure_code"] == expected
    expected_rules = []
    if final_error in {"continuity", "both"}:
        expected_rules.append({"field": "continuity_plan", "code": "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH"})
    if final_error in {"economic", "both"}:
        expected_rules.append({"field": "economic_accountability", "code": "ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED"})
    assert rows[-1]["rejection_rules"] == expected_rules


@pytest.mark.parametrize("canary", [False, True])
def test_persistent_provider_error_skips_short_retries_and_records_attempt(canary):
    calls, sleeps = [], []

    def runner(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 1, stdout=json.dumps({
            "type": "turn.failed", "error": {"code": "insufficient_quota"},
        }), stderr="")

    value = bundle()
    invocation = request(value).model_copy(update={"model_configuration": {"canary_authority_context": {
        "account_identity_sha256": "a" * 64, "successor_definition_sha256": "b" * 64,
        "approved_head": "c" * 40,
    }}})
    provider = CodexAutonomousCLIProvider(runner=runner, retry_sleep=sleeps.append)
    invoke = provider.next_canary_candidate if canary else provider.next_turn
    with pytest.raises(RuntimeError, match="CODEX_PROVIDER_FAILED"):
        invoke(invocation, value, [], [])
    assert len(calls) == 1
    assert sleeps == []
    assert provider.last_failure_code == "PROVIDER_USAGE_EXHAUSTED"
    assert provider.last_attempt_receipts[0]["failure_code"] == "PROVIDER_USAGE_EXHAUSTED"


@pytest.mark.parametrize("canary", [False, True])
def test_provider_skips_retry_backoff_that_would_consume_remaining_turn_budget(monkeypatch, canary):
    calls, sleeps = [], []
    clock = [10.0]
    monkeypatch.setattr(autonomous_research.time, "monotonic", lambda: clock[0])

    def runner(command, **kwargs):
        calls.append(kwargs["timeout"])
        clock[0] += 0.75
        return subprocess.CompletedProcess(command, 1, stdout="", stderr="temporary failure")

    def sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds

    value = bundle()
    invocation = request(value).model_copy(update={"model_configuration": {"canary_authority_context": {
        "account_identity_sha256": "a" * 64, "successor_definition_sha256": "b" * 64,
        "approved_head": "c" * 40,
    }}})
    provider = CodexAutonomousCLIProvider(runner=runner, retry_sleep=sleep)
    provider.set_turn_timeout_budget(1)
    invoke = provider.next_canary_candidate if canary else provider.next_turn

    with pytest.raises(TimeoutError):
        invoke(invocation, value, [], [])

    assert calls == [1.0]
    assert sleeps == []
    assert clock[0] == 10.75
    assert provider.last_attempt_receipts[0]["failure_code"] == "RETURN_CODE_1"


@pytest.mark.parametrize("event", [
    {"type": []},
    {"type": "item.updated", "item": {"type": {}}},
    {"type": "item.updated", "item": {"type": "web_search", "urls": 3}},
])
def test_malformed_process_events_do_not_break_accounting_or_transient_retries(event):
    calls, sleeps = [], []

    def runner(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 1, stdout=json.dumps(event), stderr="temporary failure")

    provider = CodexAutonomousCLIProvider(runner=runner, retry_sleep=sleeps.append)
    value = bundle()
    with pytest.raises(RuntimeError, match="AUTONOMOUS_CODEX_PROVIDER_FAILED"):
        provider.next_turn(request(value), value, [], [])
    assert len(calls) == len(provider.last_attempt_receipts) == 3
    assert sleeps == [1.0, 3.0]
    assert provider.last_failure_code == "RETURN_CODE_1"
    assert all(row["outcome"] == "PROCESS_FAILED" for row in provider.last_attempt_receipts)


def test_build_request_preserves_exact_authority_visible_provider_timeout() -> None:
    value = bundle()

    built = build_request(
        value,
        model="gpt-5.6-sol",
        reasoning_effort="max",
        experiment_id="paper-30d",
        timeout_seconds=321,
        trigger="SCHEDULED_SCAN",
    )

    assert built.timeout_seconds == 321


def test_codex_executable_resolves_from_desktop_install_when_path_is_missing(
    tmp_path: Path, monkeypatch
) -> None:
    executable = tmp_path / "OpenAI" / "Codex" / "bin" / "build" / "codex.exe"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(b"")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert _resolve_codex_executable() == str(executable)


def test_codex_executable_prefers_desktop_install_over_older_path_cli(
    tmp_path: Path, monkeypatch
) -> None:
    path_cli = tmp_path / "npm" / "codex.cmd"
    path_cli.parent.mkdir(parents=True)
    path_cli.write_bytes(b"")
    desktop_cli = tmp_path / "OpenAI" / "Codex" / "bin" / "build" / "codex.exe"
    desktop_cli.parent.mkdir(parents=True)
    desktop_cli.write_bytes(b"")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(
        "ibkr_paper_30d.autonomous_research.shutil.which",
        lambda _name: str(path_cli),
    )

    assert _resolve_codex_executable() == str(desktop_cli)


def test_strict_schema_encodes_dynamic_research_arguments_as_json_string() -> None:
    schema = CodexAutonomousCLIProvider.strict_output_schema()

    arguments = schema["$defs"]["ResearchRequest"]["properties"]["arguments"]

    assert arguments["type"] == "string"
    assert "JSON object" in arguments["description"]


def test_strict_schema_limits_each_research_batch_to_eight_requests() -> None:
    schema = CodexAutonomousCLIProvider.strict_output_schema()

    research_requests = schema["properties"]["research_requests"]

    assert research_requests["maxItems"] == 8


def test_strict_schema_and_prompt_expose_neutral_continuity_authority() -> None:
    schema = CodexAutonomousCLIProvider.strict_output_schema()
    assert "continuity_plan" in schema["properties"]
    assert "continuity_reviews" in schema["properties"]

    value = bundle().model_copy(
        update={
            "continuity_context": {
                "authority_contract_required": True,
                "active_plans": [{"plan_id": "plan-1"}],
                "provider_states": [{"state": "TIMEOUT_CONFIRMED"}],
                "pending_factual_reports": [{"report_id": "report-1"}],
                "prior_reflections": [
                    {"reflection_id": "reflection-1", "trust": "UNTRUSTED_MODEL_REFLECTION"}
                ],
            }
        }
    )
    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, [], []
    )
    assert payload["continuity_authority"] == value.continuity_context
    instruction = payload["output_contract"]["continuity_instruction"].lower()
    assert all(
        token not in instruction
        for token in ("timeout", "cancel", "retain", "price", "symbol", "strategy", "adversarial")
    )


def test_prompt_exposes_both_sleeves_and_capabilities_without_host_recommendation():
    value = bundle().model_copy(
        update={
            "multi_sleeve_portfolio": {
                "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
                "regular": {"equity": "500"},
                "extended": {"equity": "500"},
            },
            "contract_ownership_snapshot": {"contract_sleeves": {}},
            "product_capability_snapshot": {"families": []},
        }
    )
    payload = CodexAutonomousCLIProvider._prompt_payload(request(value), value, [], [])
    assert payload["bundle"]["multi_sleeve_portfolio"] == value.multi_sleeve_portfolio
    assert payload["mandate"]["predefined_symbol_universe"] is False
    assert payload["mandate"]["predefined_strategy_family"] is False


def test_prompt_compacts_old_research_evidence_before_provider_limit() -> None:
    value = bundle().model_copy(
        update={
            "relevant_previous_immutable_decisions": [
                {
                    "decision_cycle_id": f"prior-{index}",
                    "decision": "NO_TRADE",
                    "reasoning": "p" * 40_000,
                }
                for index in range(8)
            ]
        }
    )
    history = [
        {
            "round": index,
            "type": "research_result",
            "payload": {"symbol": f"SYM{index}", "evidence": "x" * 100_000},
        }
        for index in range(12)
    ]
    original_history = json.loads(json.dumps(history))

    payload = CodexAutonomousCLIProvider._prompt_payload(
        request(value), value, history, []
    )

    assert len(canonical_bytes(payload)) <= 700_000
    assert history == original_history
    assert payload["research_history"][-1] == history[-1]
    assert any(
        item["type"] == "compacted_history_receipt"
        for item in payload["research_history"]
    )
    assert payload["prompt_context_compaction"]["applied"] is True
    assert payload["prompt_context_compaction"]["omitted_payloads"] > 0


def test_canary_prompt_uses_same_bounded_context_policy() -> None:
    value = bundle()
    invocation = request(value).model_copy(
        update={
            "model_configuration": {
                "mode": "host-mediated-autonomous-research",
                "canary_authority_context": {
                    "account_identity_sha256": "a" * 64,
                    "successor_definition_sha256": "b" * 64,
                    "approved_head": "c" * 40,
                },
            }
        }
    )
    history = [
        {
            "round": index,
            "type": "research_result",
            "payload": {"evidence": "x" * 120_000},
        }
        for index in range(10)
    ]

    payload = CodexAutonomousCLIProvider._canary_prompt_payload(
        invocation, value, history, []
    )

    assert len(canonical_bytes(payload)) <= 700_000
    assert payload["research_history"][-1] == history[-1]
    assert payload["prompt_context_compaction"]["applied"] is True


def test_prompt_exposes_host_derived_continuity_provenance_bindings() -> None:
    value = bundle().model_copy(
        update={
            "continuity_context": {
                "authority_contract_required": True,
                "epoch_id": "AUTONOMY_EPOCH_2",
                "definition_sha256": "a" * 64,
                "clock_event_sha256": "b" * 64,
                "owner_authorization_sha256": "c" * 64,
            }
        }
    )
    invocation = request(value)

    payload = CodexAutonomousCLIProvider._prompt_payload(
        invocation, value, [], []
    )

    bindings = payload["continuity_contract"]["host_provenance_bindings"]
    assert bindings == {
        "created_by_model": invocation.actual_model,
        "model_attestation_sha256": sha256_json(
            {"actual_model": invocation.actual_model}
        ),
        "decision_cycle_id": invocation.decision_cycle_id,
        "invocation_id": invocation.invocation_id,
        "input_bundle_sha256": value.sha256,
        "epoch_id": "AUTONOMY_EPOCH_2",
        "definition_sha256": "a" * 64,
        "clock_event_sha256": "b" * 64,
        "owner_authorization_sha256": "c" * 64,
    }
    assert payload["continuity_contract"]["plan_required_for"] == [
        "PROPOSE_TRADE",
        "MODIFY_ORDER",
    ]
    assert payload["continuity_contract"]["host_verifies_bindings"] is True
    assert payload["continuity_contract"]["host_new_proposal_bindings"] == {
        "order_ref": (
            "codex-ibkr-paper-30d-a-"
            f"{invocation.decision_cycle_id[-12:]}"
        ),
    }
    assert "copy" in payload["output_contract"]["continuity_instruction"].lower()
    assert "do not calculate" in payload["output_contract"]["continuity_instruction"].lower()
    assert "proposal_sha256" in payload["output_contract"]["continuity_instruction"]
    assert "original_intent_sha256" in payload["output_contract"]["continuity_instruction"]
    assert "continuity_host_bindings" in payload["output_contract"]["continuity_instruction"]
    assert "same canonical sha256" in payload["output_contract"]["continuity_instruction"].lower()


def test_provider_repairs_wrong_host_attestation_before_returning_turn(
    continuity_plan_factory,
) -> None:
    open_order = {
        "orderRef": "order-78",
        "orderId": 78,
        "permId": 225256222,
        "clientId": 17,
        "contract": {"conId": 756733},
    }
    value = bundle().model_copy(
        update={
            "open_orders_snapshot": [open_order],
            "continuity_context": {
                "authority_contract_required": True,
                "epoch_id": "AUTONOMY_EPOCH_2",
                "definition_sha256": "c" * 64,
                "clock_event_sha256": "d" * 64,
                "owner_authorization_sha256": "e" * 64,
            },
        }
    )
    invocation = request(value)
    correct_attestation = sha256_json({"actual_model": invocation.actual_model})
    wrong_plan = continuity_plan_factory(
        decision_cycle_id=invocation.decision_cycle_id,
        invocation_id=invocation.invocation_id,
        input_bundle_sha256=value.sha256,
        created_by_model=invocation.actual_model,
        model_attestation_sha256="f" * 64,
    )
    correct_plan = wrong_plan.model_copy(
        update={"model_attestation_sha256": correct_attestation}
    )
    prompts = []

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        selected_plan = wrong_plan if len(prompts) == 1 else correct_plan
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "Preserve the exact owned order authority.",
                    "reason_codes": ["ORDER_CONTINUITY_AUTHORED"],
                    "continuity_plan": selected_plan.model_dump(mode="json"),
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(invocation, value, [], [])

    assert turn.continuity_plan == correct_plan
    assert len(prompts) == 2
    repair = prompts[1]["semantic_repair"]
    assert any(
        error["message"] == "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH"
        for error in repair["validation_errors"]
    )
    assert (
        prompts[1]["continuity_contract"]["host_provenance_bindings"]
        ["model_attestation_sha256"]
        == correct_attestation
    )


def test_provider_repairs_missing_required_plan_without_changing_proposal(
    continuity_plan_factory,
) -> None:
    value = bundle().model_copy(
        update={
            "continuity_context": {
                "authority_contract_required": True,
                "epoch_id": "AUTONOMY_EPOCH_2",
                "definition_sha256": "c" * 64,
                "clock_event_sha256": "d" * 64,
                "owner_authorization_sha256": "e" * 64,
            }
        }
    )
    invocation = request(value)
    proposal = AutonomousTradeProposal(
        thesis="Autonomously discovered asymmetric opportunity",
        catalyst="Fresh catalyst",
        symbol="PCVX",
        sec_type="STK",
        direction="LONG",
        action="BUY",
        quantity="4",
        order_type="MKT",
        capital_required="295.60",
        maximum_loss="295.60",
        loss_is_bounded=True,
        probability_profit="0.55",
        probability_loss="0.45",
        expected_gain="60.00",
        expected_loss="40.00",
        expected_value="15.00",
        expected_reward_risk="1.50",
        expected_holding_period="1-5 days",
        entry_condition="Thesis remains intact",
        invalidation_condition="Catalyst invalidates",
        exit_plan="Exit when the thesis changes",
        why_now="Current evidence supports entry",
        alternatives_considered=["cash"],
        evidence_used=["quote", "news"],
        disconfirming_evidence=["event risk"],
        confidence="0.72",
    )
    proposal_sha = sha256_json(proposal)
    plan = continuity_plan_factory(
        decision_cycle_id=invocation.decision_cycle_id,
        invocation_id=invocation.invocation_id,
        input_bundle_sha256=value.sha256,
        created_by_model=invocation.actual_model,
        model_attestation_sha256=sha256_json(
            {"actual_model": invocation.actual_model}
        ),
        order_binding={
            "binding_type": "NEW_PROPOSAL",
            "ibkr_order_id": None,
            "perm_id": None,
            "original_order_state_sha256": None,
            "proposal_sha256": proposal_sha,
            "original_intent_sha256": proposal_sha,
        },
    )
    prompts = []

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "PROPOSE_TRADE",
                    "proposal": proposal.model_dump(mode="json"),
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.72",
                    "reasoning_summary": "The proposal remains preferred.",
                    "reason_codes": ["EDGE_FOUND"],
                    "continuity_plan": (
                        None if len(prompts) == 1 else plan.model_dump(mode="json")
                    ),
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(invocation, value, [], [])

    assert turn.proposal == proposal
    assert turn.continuity_plan == plan
    assert len(prompts) == 2
    assert any(
        error["message"] == "CONTINUITY_PLAN_REQUIRED"
        for error in prompts[1]["semantic_repair"]["validation_errors"]
    )


def test_provider_repairs_equal_but_wrong_new_proposal_hashes(
    continuity_plan_factory,
) -> None:
    value = bundle().model_copy(
        update={
            "continuity_context": {
                "authority_contract_required": True,
                "epoch_id": "AUTONOMY_EPOCH_2",
                "definition_sha256": "c" * 64,
                "clock_event_sha256": "d" * 64,
                "owner_authorization_sha256": "e" * 64,
            }
        }
    )
    invocation = request(value)
    proposal = AutonomousTradeProposal(
        thesis="Autonomously discovered asymmetric opportunity",
        catalyst="Fresh catalyst",
        symbol="PCVX",
        sec_type="STK",
        direction="LONG",
        action="BUY",
        quantity="4",
        order_type="MKT",
        capital_required="295.60",
        maximum_loss="295.60",
        loss_is_bounded=True,
        probability_profit="0.55",
        probability_loss="0.45",
        expected_gain="60.00",
        expected_loss="40.00",
        expected_value="15.00",
        expected_reward_risk="1.50",
        expected_holding_period="1-5 days",
        entry_condition="Thesis remains intact",
        invalidation_condition="Catalyst invalidates",
        exit_plan="Exit when the thesis changes",
        why_now="Current evidence supports entry",
        alternatives_considered=["cash"],
        evidence_used=["quote", "news"],
        disconfirming_evidence=["event risk"],
        confidence="0.72",
    )
    proposal_sha = sha256_json(proposal)
    correct_plan = continuity_plan_factory(
        decision_cycle_id=invocation.decision_cycle_id,
        invocation_id=invocation.invocation_id,
        input_bundle_sha256=value.sha256,
        created_by_model=invocation.actual_model,
        model_attestation_sha256=sha256_json(
            {"actual_model": invocation.actual_model}
        ),
        order_binding={
            "binding_type": "NEW_PROPOSAL",
            "ibkr_order_id": None,
            "perm_id": None,
            "original_order_state_sha256": None,
            "proposal_sha256": proposal_sha,
            "original_intent_sha256": proposal_sha,
        },
    )
    wrong_plan = correct_plan.model_copy(
        update={
            "order_binding": correct_plan.order_binding.model_copy(
                update={
                    "proposal_sha256": "f" * 64,
                    "original_intent_sha256": "f" * 64,
                }
            )
        }
    )
    prompts = []

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        selected_plan = wrong_plan if len(prompts) == 1 else correct_plan
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "PROPOSE_TRADE",
                    "proposal": proposal.model_dump(mode="json"),
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.72",
                    "reasoning_summary": "The proposal remains preferred.",
                    "reason_codes": ["EDGE_FOUND"],
                    "continuity_plan": selected_plan.model_dump(mode="json"),
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(invocation, value, [], [])

    assert turn.proposal == proposal
    assert turn.continuity_plan == correct_plan
    assert len(prompts) == 2
    messages = [
        error["message"]
        for error in prompts[1]["semantic_repair"]["validation_errors"]
    ]
    assert any(proposal_sha in message for message in messages)


def test_strict_schema_has_no_untyped_anyof_branches() -> None:
    schema = CodexAutonomousCLIProvider.strict_output_schema()
    invalid_paths = []

    def inspect(node, path=()):
        if isinstance(node, dict):
            for index, branch in enumerate(node.get("anyOf", [])):
                if isinstance(branch, dict) and not ({"type", "$ref"} & set(branch)):
                    invalid_paths.append(path + ("anyOf", index))
            for key, value in node.items():
                inspect(value, path + (key,))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                inspect(value, path + (index,))

    inspect(schema)

    assert invalid_paths == []


def test_strict_schema_expands_continuity_state_actions_to_fixed_properties() -> None:
    schema = CodexAutonomousCLIProvider.strict_output_schema()
    state_actions = schema["$defs"]["ContinuityContingency"]["properties"][
        "state_actions"
    ]

    assert "propertyNames" not in state_actions
    assert state_actions["additionalProperties"] is False
    assert set(state_actions["properties"]) == {
        "UNFILLED",
        "PARTIALLY_FILLED",
        "FILLED",
        "PENDING_CANCEL",
        "CANCELLED",
        "REJECTED",
        "ABSENT",
    }


def test_autonomous_codex_decodes_strict_research_arguments() -> None:
    value = bundle()

    def runner(command, **kwargs):
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "RESEARCH",
                    "research_requests": [
                        {
                            "request_id": "scan-1",
                            "tool": "MARKET_SCANNER",
                            "arguments": '{"scan_code":"TOP_PERC_GAIN"}',
                            "purpose": "Discover candidates",
                        }
                    ],
                    "decision": None,
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.5",
                    "reasoning_summary": "Need discovery",
                    "reason_codes": ["NEED_DISCOVERY"],
                },
                handle,
            )
        stdout = "\n".join(
            [
                json.dumps(
                    {
                        "type": "thread.started",
                        "thread_id": "t",
                        "actual_model": "gpt-5.6-sol",
                    }
                ),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    turn = CodexAutonomousCLIProvider(runner=runner).next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.research_requests[0].arguments == {
        "scan_code": "TOP_PERC_GAIN"
    }


def test_autonomous_codex_invocation_enables_live_search_and_high_reasoning():
    value = bundle()
    captured = {}

    def runner(command, **kwargs):
        captured["command"] = command
        captured["input"] = kwargs["input"]
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No sufficiently attractive opportunity.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                },
                handle,
            )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t", "actual_model": "gpt-5.6-sol"}),
                json.dumps({
                    "type": "item.completed",
                    "item": {"type": "web_search", "id": "w1", "status": "completed"},
                }),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(runner=runner)
    turn = provider.next_turn(request(value), value, [], [{"tool": "MARKET_SCANNER"}])

    command = captured["command"]
    assert "--search" in command
    assert command.index("--search") < command.index("exec")
    assert command[command.index("--model") + 1] == "gpt-5.6-sol"
    assert 'model_reasoning_effort="high"' in command
    assert turn.decision.value == "NO_TRADE"
    prompt_payload = json.loads(captured["input"])
    assert prompt_payload["mandate"]["objective"].startswith("Maximize terminal experimental PAPER equity")
    assert "trader_style" not in prompt_payload["mandate"]
    assert prompt_payload["mandate"]["predefined_symbol_universe"] is False
    assert prompt_payload["mandate"]["predefined_strategy_family"] is False
    assert (
        prompt_payload["output_contract"]["total_invocation_timeout_seconds"]
        == request(value).timeout_seconds
    )
    convergence = prompt_payload["output_contract"]["convergence_instruction"].lower()
    assert "total across all model and tool turns" in convergence
    assert "final by model turn 3" in convergence
    assert "no_trade" in convergence
    assert "do not fabricate" in convergence
    attribution = prompt_payload["output_contract"]["advisory_prior_attribution"]
    assert '"status":"CONSIDERED"' in attribution
    assert '"considered_prior_ids"' in attribution
    assert '"applied_prior_ids"' in attribution
    assert '"rejected_prior_ids"' in attribution
    assert '"impact_summary"' in attribution
    assert '"considered"' not in attribution
    assert '"applied"' not in attribution
    assert '"impact"' not in attribution
    assert provider.last_native_tool_events == [
        {"type": "web_search", "status": "completed", "id": "w1"}
    ]


def test_autonomous_codex_provider_uses_host_remaining_turn_budget():
    value = bundle()
    captured = {}

    def runner(command, **kwargs):
        captured["timeout"] = kwargs["timeout"]
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No sufficiently attractive opportunity.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                },
                handle,
            )
        stdout = "\n".join(
            [
                json.dumps(
                    {
                        "type": "thread.started",
                        "thread_id": "t",
                        "actual_model": "gpt-5.6-sol",
                    }
                ),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(runner=runner)
    provider.set_turn_timeout_budget(7)
    provider.next_turn(request(value), value, [], [])

    assert 0 < captured["timeout"] <= 7


def test_autonomous_codex_rejects_reported_model_substitution():
    value = bundle()

    def runner(command, **kwargs):
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No trade.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                },
                handle,
            )
        stdout = "\n".join(
            [
                json.dumps(
                    {
                        "type": "thread.started",
                        "thread_id": "t",
                        "model": "gpt-5.5",
                        "actual_model": "gpt-5.5",
                    }
                ),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(runner=runner)

    import pytest

    with pytest.raises(
        RuntimeError, match="AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED"
    ):
        provider.next_turn(request(value), value, [], [{"tool": "MARKET_SCANNER"}])


def test_owner_exception_accepts_only_completed_pinned_model_invocation():
    value = bundle()

    def runner(command, **kwargs):
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No trade.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.decision.value == "NO_TRADE"
    assert provider.last_model_attestation_mode == "OWNER_EXCEPTION_REQUEST_PIN"


def test_owner_exception_still_rejects_conflicting_model_evidence():
    output = "\n".join(
        [
            json.dumps(
                {
                    "type": "thread.started",
                    "thread_id": "t",
                    "model": "gpt-5.5",
                }
            ),
            json.dumps({"type": "turn.completed"}),
        ]
    )

    with pytest.raises(
        RuntimeError, match="AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED"
    ):
        CodexAutonomousCLIProvider._assert_effective_model_with_owner_exception(
            output, "gpt-5.6-sol"
        )


def test_owner_exception_rejects_incomplete_invocation():
    output = json.dumps({"type": "thread.started", "thread_id": "t"})

    with pytest.raises(
        RuntimeError, match="AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED"
    ):
        CodexAutonomousCLIProvider._assert_effective_model_with_owner_exception(
            output, "gpt-5.6-sol"
        )


@pytest.mark.parametrize(
    "output",
    [
        '{"actual_model":"gpt-5.6-sol"',
        '{"actual_model":"gpt-5.6-sol",}',
        "{not-json}",
        '{"actual_model":"gpt-5.6-sol","actual_model":"gpt-5.6-sol"}',
    ],
)
def test_truncated_or_malformed_jsonl_is_recoverable_protocol_error(output):
    with pytest.raises(RuntimeError, match="CODEX_PROVIDER_INVALID_JSONL"):
        CodexAutonomousCLIProvider._assert_effective_model(output, "gpt-5.6-sol")


@pytest.mark.parametrize(
    "output",
    [
        '{"type":"thread.started","thread_id":"t","model":"gpt-5.6-sol"}',
        json.dumps({"actual_model": 56}),
        json.dumps({"actual_model": ""}),
        json.dumps({"chosen_model": "gpt-5.6-sol"}),
        json.dumps({"model": {"actual": "gpt-5.6-sol"}}),
    ],
)
def test_structurally_valid_but_unauthoritative_model_evidence_fails_closed(output):
    with pytest.raises(RuntimeError, match="AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED"):
        CodexAutonomousCLIProvider._assert_effective_model(output, "gpt-5.6-sol")


def test_transient_codex_exit_one_is_retried_before_any_turn_is_accepted():
    value = bundle()
    attempts = []
    delays = []

    def runner(command, **kwargs):
        attempts.append(command)
        if len(attempts) < 3:
            return subprocess.CompletedProcess(
                command, 1, stdout="", stderr="transient failure"
            )
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No trade.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        retry_sleep=delays.append,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.decision.value == "NO_TRADE"
    assert len(attempts) == 3
    assert delays == [1.0, 3.0]
    assert provider.last_failure_code is None


def test_terminal_codex_failure_preserves_stderr_diagnostic():
    value = bundle()

    def runner(command, **kwargs):
        return subprocess.CompletedProcess(
            command,
            1,
            stdout="",
            stderr="remote service rejected the production payload",
        )

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        retry_sleep=lambda _seconds: None,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    with pytest.raises(RuntimeError, match="AUTONOMOUS_CODEX_PROVIDER_FAILED"):
        provider.next_turn(
            request(value), value, [], [{"tool": "MARKET_SCANNER"}]
        )

    assert provider.last_failure_code == "RETURN_CODE_1"
    assert provider.last_failure_detail == (
        "remote service rejected the production payload"
    )


def test_invalid_jsonl_is_reported_as_provider_protocol_error_not_substitution():
    value = bundle()

    def runner(command, **kwargs):
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No trade.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                }
            ),
            encoding="utf-8",
        )
        stdout = "not-json\n"
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(runner=runner)
    with pytest.raises(RuntimeError, match="CODEX_PROVIDER_INVALID_JSONL"):
        provider.next_turn(request(value), value, [], [{"tool": "MARKET_SCANNER"}])

    assert provider.last_failure_code == "CODEX_PROVIDER_INVALID_JSONL"


def test_owner_exception_retries_transient_invalid_jsonl_before_accepting_turn():
    value = bundle()
    attempts = []
    delays = []

    def runner(command, **kwargs):
        attempts.append(command)
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No trade.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                }
            ),
            encoding="utf-8",
        )
        stdout = (
            "not-json\n"
            if len(attempts) == 1
            else "\n".join(
                [
                    json.dumps({"type": "thread.started", "thread_id": "t"}),
                    json.dumps({"type": "turn.completed"}),
                ]
            )
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        retry_sleep=delays.append,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.decision.value == "NO_TRADE"
    assert len(attempts) == 2
    assert delays == [1.0]
    assert provider.last_failure_code is None


def test_owner_exception_retries_incomplete_success_before_accepting_turn():
    value = bundle()
    attempts = []
    delays = []

    def runner(command, **kwargs):
        attempts.append(command)
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No trade.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                }
            ),
            encoding="utf-8",
        )
        events = [{"type": "thread.started", "thread_id": "t"}]
        if len(attempts) > 1:
            events.append({"type": "turn.completed"})
        return subprocess.CompletedProcess(
            command,
            0,
            stdout="\n".join(json.dumps(event) for event in events),
            stderr="",
        )

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        retry_sleep=delays.append,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.decision.value == "NO_TRADE"
    assert len(attempts) == 2
    assert delays == [1.0]
    assert provider.last_failure_code is None


def test_semantically_invalid_turn_is_returned_to_codex_for_bounded_repair():
    value = bundle()
    prompts = []
    commands = []

    def runner(command, **kwargs):
        commands.append(command)
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        decision = None if len(prompts) == 1 else "NO_TRADE"
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": decision,
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No sufficiently attractive opportunity.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                    "continuity_plan": None,
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.decision.value == "NO_TRADE"
    assert len(prompts) == 2
    assert "--search" in commands[0]
    assert "--search" not in commands[1]
    assert 'model_reasoning_effort="medium"' in commands[1]
    assert provider.last_attempt_receipts[1]["native_search_enabled"] is False
    assert provider.last_attempt_receipts[1]["reasoning_effort"] == "medium"
    assert "semantic_repair" not in prompts[0]
    repair = prompts[1]["semantic_repair"]
    assert repair["attempt"] == 1
    assert repair["maximum_attempts"] == 2
    assert repair["invalid_output"]["decision"] is None
    assert any(
        "FINAL mode requires decision" in error["message"]
        for error in repair["validation_errors"]
    )
    assert provider.last_failure_code is None


def test_final_turn_requirement_repairs_additional_research_into_final_decision():
    value = bundle()
    prompts = []

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        if len(prompts) == 1:
            payload = {
                "mode": "RESEARCH",
                "research_requests": [
                    {
                        "request_id": "too-late-research",
                        "tool": "MARKET_SCANNER",
                        "arguments": json.dumps({"scan_code": "TOP_PERC_GAIN"}),
                        "purpose": "Request one more scan.",
                    }
                ],
                "decision": None,
                "proposal": None,
                "position_action": None,
                "open_order_action": None,
                "confidence": "0.6",
                "reasoning_summary": "More research might help.",
                "reason_codes": ["NEED_RESEARCH"],
                "continuity_plan": None,
                "continuity_reviews": [],
            }
        else:
            payload = {
                "mode": "FINAL",
                "research_requests": [],
                "decision": "NO_TRADE",
                "proposal": None,
                "position_action": None,
                "open_order_action": None,
                "confidence": "0.7",
                "reasoning_summary": "Current evidence does not support a trade.",
                "reason_codes": ["NO_EDGE_FOUND"],
                "continuity_plan": None,
                "continuity_reviews": [],
            }
        Path(output_path).write_text(json.dumps(payload), encoding="utf-8")
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )
    provider.set_final_turn_required(True)

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.mode.value == "FINAL"
    assert turn.decision.value == "NO_TRADE"
    assert prompts[0]["output_contract"]["final_turn_required"] is True
    repair = prompts[1]["semantic_repair"]
    assert repair["validation_errors"][0]["type"] == "final_turn_required"
    assert "must emit final" in repair["instruction"].lower()


def test_host_feedback_violation_is_returned_to_codex_for_bounded_repair():
    value = bundle()
    prompts = []
    verified_accountability, learning_history, definitions = _verified_adaptation_fixture()

    def accountability(assessment: str) -> dict[str, object]:
        if assessment == "ADAPT":
            return verified_accountability.model_dump(mode="json")
        def sleeve(name: str) -> dict[str, object]:
            return {
                "capital_sleeve": name,
                "availability": "AVAILABLE",
                "strongest_alternatives_examined": [],
                "no_identifiable_candidate": True,
                "incomplete_evidence": ["No executable candidate."],
                "evidence_as_of_utc": "2026-11-27T20:00:00Z",
                "evidence_expires_at_utc": None,
                "staleness_condition": "New evidence arrives.",
                "next_recheck_trigger": "Next autonomous cycle.",
                "methodology_assessment": assessment,
                "methodology_change": (
                    "Use a materially different search method."
                    if assessment == "ADAPT"
                    else None
                ),
                    "decision_scope": "INCOMPLETE_SEARCH",
                    "quality_verdict": "INSUFFICIENT",
                    "cash_baseline_assessment": "UNRESOLVED",
                    "instrument_families_examined": [],
                    "symbols_examined": [],
                    "method_family_assessments": [],
                    "primary_sources_used": [],
                    "executable_sources_used": [],
                    "after_cost_evidence": "NONE",
                    "sample_size_summary": "No global inference.",
                    "quality_limitations": ["No executable candidate."],
                    "information_gaps": [
                        {
                            "gap_id": f"fixture-{name.lower()}",
                            "classification": "NOT_ECONOMIC_TO_ACQUIRE",
                            "required_information": "Additional fixture evidence.",
                            "instrument_scope": "Test fixture",
                            "timeframe": "Current test turn",
                            "history_depth": "Not applicable",
                            "resolution": "Not applicable",
                            "freshness_requirement": "Current test turn",
                            "decision_impact": "No production decision impact.",
                            "expected_source": "Test fixture",
                            "acquisition_attempt_refs": [],
                            "observed_failure_codes": [],
                            "alternative_sources_attempted": [],
                            "retry_trigger": "No retry required in fixture.",
                            "unresolved_consequence": "No global inference.",
                            "value_of_information_rationale": (
                                "Additional fixture acquisition has no decision value."
                            ),
                            "value_of_information_cost_usd": "2",
                            "maximum_decision_value_usd": "1",
                        }
                    ],
                    "resolved_information_gaps": [],
            }

        return {
            "sleeves": [
                sleeve("REGULAR_SLEEVE"),
                sleeve("CONTINUOUS_SLEEVE"),
            ],
            "aggregate_assessment": "Host feedback evaluated.",
        }

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        assessment = "PRODUCTIVE" if len(prompts) == 1 else "ADAPT"
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.60",
                    "reasoning_summary": "No current positive-expectancy candidate.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                    "economic_accountability": accountability(assessment),
                    "continuity_plan": None,
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )
    provider.workspace_context = {
        "economic_feedback_policy": build_economic_feedback_policy(
            {
                "schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1",
                "status": "ADVISORY_OBSERVATION_ONLY",
                "actual": {
                    "source_event_type": "MODEL_FILL_IMPORTED",
                    "families": [],
                    "closed_trade_count": 0,
                },
                "shadow": {},
                "exclusions": {},
            },
            {
                "schema": "AUTONOMOUS_PROCESS_OBSERVATION_V1",
                "telemetry_source": "SYSTEM_GENERATED_DURABLE_EVENTS",
                "consecutive_cycles_with_no_candidates": 6,
            },
        )
    }
    provider.workspace_context["economic_feedback_policy"]["method_definitions"] = definitions

    turn = provider.next_turn(
        request(value), value, learning_history, [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.economic_accountability.sleeves[0].methodology_assessment == "ADAPT"
    assert len(prompts) == 2
    repair = prompts[1]["semantic_repair"]
    assert repair["validation_errors"][0]["message"].startswith(
        "ECONOMIC_FEEDBACK_ADAPTATION_REQUIRED:"
    )
    assert provider.last_failure_code is None


def test_oversized_research_batch_is_returned_to_codex_for_prioritized_repair():
    value = bundle()
    prompts = []

    def research_request(index: int) -> dict[str, str]:
        return {
            "request_id": f"request-{index}",
            "tool": "MARKET_SCANNER",
            "arguments": "{}",
            "purpose": f"Rank candidate set {index}",
        }

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        request_count = 9 if len(prompts) == 1 else 8
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "RESEARCH",
                    "research_requests": [
                        research_request(index) for index in range(request_count)
                    ],
                    "decision": None,
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "Prioritized market research.",
                    "reason_codes": ["RESEARCHING_MARKET"],
                    "economic_accountability": None,
                    "continuity_plan": None,
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert len(turn.research_requests) == 8
    assert len(prompts) == 2
    assert prompts[0]["output_contract"]["maximum_research_requests_per_turn"] == 8
    repair = prompts[1]["semantic_repair"]
    assert any(
        "at most 8 items" in error["message"]
        for error in repair["validation_errors"]
    )
    assert provider.last_failure_code is None


def test_semantic_repair_attempts_are_bounded_and_leave_diagnostic():
    value = bundle()
    prompts = []

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": None,
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "Incomplete final decision.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                    "continuity_plan": None,
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    with pytest.raises(RuntimeError, match="AUTONOMOUS_CODEX_OUTPUT_INVALID"):
        provider.next_turn(
            request(value), value, [], [{"tool": "MARKET_SCANNER"}]
        )

    assert len(prompts) == 3
    assert prompts[-1]["semantic_repair"]["attempt"] == 2
    assert provider.last_failure_code == "OUTPUT_INVALID"
    assert "FINAL mode requires decision" in provider.last_failure_detail


def test_exhausted_accountability_repairs_leave_latest_diagnostic(monkeypatch):
    value = bundle()
    prompts = []
    errors = iter(["ACCOUNTABILITY_FIRST", "ACCOUNTABILITY_SECOND", "ACCOUNTABILITY_FINAL"])

    monkeypatch.setattr(
        autonomous_research.AutonomousResearchLoop,
        "_validate_economic_accountability_turn",
        staticmethod(lambda *args, **kwargs: next(errors)),
    )

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No sufficiently supported opportunity.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                    "economic_accountability": None,
                    "continuity_plan": None,
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    with pytest.raises(RuntimeError, match="ACCOUNTABILITY_FINAL"):
        provider.next_turn(request(value), value, [], [{"tool": "MARKET_SCANNER"}])

    assert len(prompts) == 3
    assert provider.last_failure_code == "ECONOMIC_ACCOUNTABILITY_INVALID"
    assert provider.last_failure_detail == "ACCOUNTABILITY_FINAL"


def test_no_trade_unsupported_cost_claim_is_normalized_without_provider_retry(
    monkeypatch,
):
    value = bundle()
    prompts = []

    def validate(turn, **kwargs):
        if "HOST_DOWNGRADED_UNSUPPORTED_AFTER_COST_EVIDENCE" in turn.reason_codes:
            return None
        return "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:bundle:market_data_snapshot"

    monkeypatch.setattr(
        autonomous_research.AutonomousResearchLoop,
        "_validate_economic_accountability_turn",
        staticmethod(validate),
    )
    monkeypatch.setattr(
        autonomous_research,
        "downgrade_unsupported_no_trade_after_cost_claims",
        lambda turn, **kwargs: turn.model_copy(
            update={
                "reason_codes": [
                    *turn.reason_codes,
                    "HOST_DOWNGRADED_UNSUPPORTED_AFTER_COST_EVIDENCE",
                ]
            }
        ),
        raising=False,
    )

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No sufficiently supported opportunity.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                    "economic_accountability": None,
                    "continuity_plan": None,
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert len(prompts) == 1
    assert turn.reason_codes[-1] == (
        "HOST_DOWNGRADED_UNSUPPORTED_AFTER_COST_EVIDENCE"
    )
    assert provider.last_failure_code is None
    assert provider.last_failure_detail is None


def test_invalid_evidence_ref_gets_one_bounded_provider_repair_before_host_block(
    monkeypatch,
):
    value = bundle()
    prompts = []

    monkeypatch.setattr(
        autonomous_research.AutonomousResearchLoop,
        "_validate_economic_accountability_turn",
        staticmethod(
            lambda turn, **kwargs: (
                "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
                "bundle:market_data_snapshot"
            )
        ),
    )
    monkeypatch.setattr(
        autonomous_research,
        "downgrade_unsupported_no_trade_after_cost_claims",
        lambda turn, **kwargs: turn,
        raising=False,
    )

    def runner(command, **kwargs):
        prompts.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        Path(output_path).write_text(
            json.dumps(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_TRADE",
                    "proposal": None,
                    "position_action": None,
                    "open_order_action": None,
                    "confidence": "0.75",
                    "reasoning_summary": "No sufficiently supported opportunity.",
                    "reason_codes": ["NO_EDGE_FOUND"],
                    "economic_accountability": None,
                    "continuity_plan": None,
                    "continuity_reviews": [],
                }
            ),
            encoding="utf-8",
        )
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started", "thread_id": "t"}),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_turn(
        request(value), value, [], [{"tool": "MARKET_SCANNER"}]
    )

    assert turn.decision.value == "NO_TRADE"
    assert len(prompts) == 2
    assert prompts[1]["semantic_repair"]["validation_errors"] == [
        {
            "location": ["economic_accountability"],
            "message": (
                "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
                "bundle:market_data_snapshot"
            ),
            "type": "evidence_provenance_contract",
        }
    ]
    assert "current research_history" in prompts[1]["semantic_repair"]["instruction"]
    repair = prompts[1]["semantic_repair"]["instruction"]
    provider_failures = "matching recorded failed attempts"
    assert "acquisition_attempt_refs" in repair and provider_failures in repair
    assert "observed_failure_codes" in repair and "tool outcome" in repair
    assert "Do not invent or reuse a prior-cycle request_id" in prompts[1][
        "semantic_repair"
    ]["instruction"]
    assert provider.last_failure_code == "ECONOMIC_ACCOUNTABILITY_INVALID"
    assert provider.last_failure_detail == (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "bundle:market_data_snapshot"
    )
    assert [row["rejection_rules"] for row in provider.last_attempt_receipts] == [
        [{"field": "economic_accountability", "code": "INFORMATION_QUALITY_EVIDENCE_REF_INVALID"}],
        [{"field": "economic_accountability", "code": "INFORMATION_QUALITY_EVIDENCE_REF_INVALID"}],
    ]
    assert "bundle:market_data_snapshot" not in json.dumps(provider.last_attempt_receipts)
