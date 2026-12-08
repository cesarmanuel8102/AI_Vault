from __future__ import annotations

import json
import copy

import pytest


def completed_usage(**usage):
    return json.dumps({"type": "turn.completed", "usage": usage})


def test_usage_keeps_reported_counts_without_adding_reasoning_twice():
    from ibkr_paper_30d.provider_consumption import extract_usage

    result = extract_usage(completed_usage(
        input_tokens=100, cached_input_tokens=60,
        output_tokens=10, reasoning_output_tokens=4,
    ))

    assert result == {
        "status": "REPORTED", "completed_turns": 1,
        "coverage": "COMPLETE", "unreported_turns": 0,
        "input_tokens": 100, "cached_input_tokens": 60,
        "output_tokens": 10, "reasoning_output_tokens": 4,
    }


@pytest.mark.parametrize("output", [None, "", '{"type":"turn.failed"}', '{"type":"turn.completed"}'])
def test_unreported_usage_remains_unknown(output):
    from ibkr_paper_30d.provider_consumption import extract_usage

    result = extract_usage(output)

    assert result["status"] == "UNAVAILABLE"
    for field in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"):
        assert result[field] is None


def test_multiple_turns_do_not_turn_partial_usage_into_a_complete_total():
    from ibkr_paper_30d.provider_consumption import extract_usage

    output = "\n".join([
        completed_usage(input_tokens=100, cached_input_tokens=60, output_tokens=10, reasoning_output_tokens=4),
        completed_usage(input_tokens=25, output_tokens=3),
    ]).encode()

    result = extract_usage(output)

    assert result == {
        "status": "PARTIAL", "completed_turns": 2,
        "coverage": "COMPLETE", "unreported_turns": 0,
        "input_tokens": 125, "cached_input_tokens": None,
        "output_tokens": 13, "reasoning_output_tokens": None,
    }


@pytest.mark.parametrize("bad", [-1, True, "100", 1.5, None])
def test_invalid_token_counters_are_not_treated_as_measured_usage(bad):
    from ibkr_paper_30d.provider_consumption import extract_usage

    result = extract_usage(completed_usage(input_tokens=bad, output_tokens=10))

    assert result["input_tokens"] is None
    assert result["output_tokens"] == 10
    assert result["status"] == "PARTIAL"


def test_model_or_tool_content_is_not_a_usage_event():
    from ibkr_paper_30d.provider_consumption import extract_usage

    output = json.dumps({"type": "item.completed", "item": {
        "type": "agent_message", "text": completed_usage(input_tokens=999999),
    }})
    assert extract_usage(output)["input_tokens"] is None


def test_partial_jsonl_keeps_available_usage_for_a_failed_process():
    from ibkr_paper_30d.provider_consumption import extract_usage

    output = completed_usage(input_tokens=100, output_tokens=10) + "\n{truncated"
    result = extract_usage(output)
    assert result["input_tokens"] == 100
    assert result["output_tokens"] == 10
    assert result["status"] == "PARTIAL"


def _duplicated_context():
    comparison = {"trades": [{"id": index, "net_pnl_usd": "-4.25"} for index in range(30)]}
    families = [{"method_family": f"METHOD_{index}", "net_pnl_usd": "7.20"} for index in range(25)]
    continuity = {"active_plans": [{"plan_id": f"p{index}", "binding": "a" * 64} for index in range(20)]}
    return {
        "bundle": {"continuity_context": continuity, "current_quote": {"ask": "12.34"}},
        "continuity_authority": copy.deepcopy(continuity),
        "workspace_context": {
            "advisory_prior_comparison": comparison,
            "advisory_prior_report": {"comparison": copy.deepcopy(comparison),
                "causal_claim": "NOT_ESTABLISHED", "policy_effect": "NONE_ADVISORY_ONLY"},
            "economic_learning": {"actual": {"families": families},
                "shadow": {"candidate_count": 4}, "exclusions": {"missing_commission": 2}},
            "economic_learning_report": {"method_families": copy.deepcopy(families),
                "actual_net_pnl_usd": "180.00", "actual_fees_usd": "20.00",
                "shadow": {"candidate_count": 4, "included_in_actual_pnl": False},
                "exclusions": {"missing_commission": 2}},
        },
    }


def _expand_references(value, root, path="#"):
    locations = root.get("model_context_references", {}).get("reference_locations", [])
    if isinstance(value, dict):
        if set(value) == {"$ref"} and path in locations:
            target = root
            for segment in value["$ref"][2:].split("/"):
                target = target[segment]
            return _expand_references(target, root, value["$ref"])
        return {key: _expand_references(item, root, path + "/" + key) for key, item in value.items()
                if key != "model_context_references"}
    if isinstance(value, list):
        return [_expand_references(item, root, path + "/" + str(index)) for index, item in enumerate(value)]
    return value


def test_context_deduplication_is_lossless_smaller_and_does_not_mutate_host_inputs():
    from ibkr_paper_30d.provider_consumption import deduplicate_model_context
    from ibkr_paper_30d.canonical import canonical_bytes, sha256_json

    original = _duplicated_context()
    before = copy.deepcopy(original)
    original_hash = sha256_json(original["bundle"])
    result = deduplicate_model_context(original)

    assert len(canonical_bytes(result)) < len(canonical_bytes(original))
    assert _expand_references(result, result) == before
    assert original == before
    assert sha256_json(original["bundle"]) == original_hash
    assert result["bundle"] == original["bundle"]
    assert result["workspace_context"]["economic_learning_report"]["shadow"]["included_in_actual_pnl"] is False
    assert result["workspace_context"]["advisory_prior_report"]["causal_claim"] == "NOT_ESTABLISHED"


def test_context_deduplication_does_not_replace_different_values_or_expand_small_inputs():
    from ibkr_paper_30d.provider_consumption import deduplicate_model_context

    original = _duplicated_context()
    original["continuity_authority"]["additional_obligation"] = "retain binding"
    result = deduplicate_model_context(original)
    assert result["continuity_authority"] == original["continuity_authority"]
    tiny = {"bundle": {"continuity_context": {}}, "continuity_authority": {}}
    assert deduplicate_model_context(tiny) == tiny


def test_context_references_are_scoped_so_literal_source_references_keep_their_meaning():
    from ibkr_paper_30d.provider_consumption import deduplicate_model_context

    original = _duplicated_context()
    original["research_history"] = [{"payload": {"$ref": "#/missing"}}]
    result = deduplicate_model_context(original)
    assert _expand_references(result, result) == original
    locations = result["model_context_references"]["reference_locations"]
    assert "#/continuity_authority" in locations
    assert "#/research_history/0/payload" not in locations
    assert result["research_history"] == original["research_history"]


@pytest.mark.parametrize("code,want", [
    ("usage_limit_reached", "PROVIDER_USAGE_EXHAUSTED"),
    ("insufficient_quota", "PROVIDER_USAGE_EXHAUSTED"),
    ("invalid_api_key", "PROVIDER_AUTH_REQUIRED"),
    ("authentication_error", "PROVIDER_AUTH_REQUIRED"),
    ("model_not_found", "PROVIDER_CONFIGURATION_INVALID"),
    ("invalid_configuration", "PROVIDER_CONFIGURATION_INVALID"),
    ("rate_limit_exceeded", None), ("server_error", None),
])
def test_provider_failure_classification_uses_explicit_protocol_errors(code, want):
    from ibkr_paper_30d.provider_consumption import classify_provider_failure

    output = json.dumps({"type": "turn.failed", "error": {"code": code, "message": "provider failed"}})
    assert classify_provider_failure(output, "", 1) == want


@pytest.mark.parametrize("diagnostic,want", [
    ("Error: You've hit your usage limit. Try again later.", "PROVIDER_USAGE_EXHAUSTED"),
    ("Not logged in", "PROVIDER_AUTH_REQUIRED"),
    ("Error loading configuration: invalid TOML", "PROVIDER_CONFIGURATION_INVALID"),
    ("temporary network failure", None),
    ("rate limit exceeded; retry later", None),
    ("Tool result says: you've hit your usage limit", None),
])
def test_provider_failure_classification_does_not_guess_from_arbitrary_text(diagnostic, want):
    from ibkr_paper_30d.provider_consumption import classify_provider_failure

    assert classify_provider_failure("", diagnostic, 1) == want


def test_model_or_tool_output_cannot_create_a_provider_pause():
    from ibkr_paper_30d.provider_consumption import classify_provider_failure

    for kind in ("agent_message", "command_execution", "mcp_tool_call"):
        output = json.dumps({"type": "item.completed", "item": {
            "type": kind, "text": "You've hit your usage limit.",
            "error": {"code": "insufficient_quota"},
        }})
        assert classify_provider_failure(output, "", 1) is None
    assert classify_provider_failure("", "Not logged in", 0) is None


@pytest.mark.parametrize("diagnostic", [
    "tool stderr follows:\nNot logged in to the news source\nretry failed",
    "Not logged in to the news source",
    "tool stderr follows:\nYou've hit your usage limit.\nretry failed",
])
def test_provider_failure_diagnostic_must_be_an_unambiguous_cli_message(diagnostic):
    from ibkr_paper_30d.provider_consumption import classify_provider_failure

    assert classify_provider_failure("", diagnostic, 1) is None


def test_terminal_protocol_error_takes_precedence_over_diagnostics_and_prior_errors():
    from ibkr_paper_30d.provider_consumption import classify_provider_failure

    output = "\n".join(map(json.dumps, [
        {"type": "error", "code": "insufficient_quota"},
        {"type": "turn.failed", "error": {"code": "rate_limit_exceeded"}},
    ]))
    assert classify_provider_failure(output, "Not logged in", 1) is None


@pytest.mark.parametrize("final_event", [None, {"type": "turn.failed", "error": {"code": "server_error"}}])
def test_usage_preserves_known_subtotals_and_marks_unreported_turns(final_event):
    from ibkr_paper_30d.provider_consumption import extract_usage

    events = [
        {"type": "turn.started"},
        {"type": "turn.completed", "usage": {
            "input_tokens": 100, "cached_input_tokens": 60,
            "output_tokens": 10, "reasoning_output_tokens": 4,
        }},
        {"type": "turn.started"},
    ]
    if final_event is not None:
        events.append(final_event)
    result = extract_usage("\n".join(map(json.dumps, events)))
    assert result["input_tokens"] == 100
    assert result["output_tokens"] == 10
    assert result["status"] == "PARTIAL"
    assert result["coverage"] == "INCOMPLETE"
    assert result["unreported_turns"] == 1


def test_usage_complete_turn_sequence_has_no_unreported_turns():
    from ibkr_paper_30d.provider_consumption import extract_usage

    result = extract_usage("\n".join(map(json.dumps, [
        {"type": "turn.started"},
        {"type": "turn.completed", "usage": {"input_tokens": 100, "output_tokens": 10}},
    ])))
    assert result["coverage"] == "COMPLETE"
    assert result["unreported_turns"] == 0


def test_documented_usage_query_counts_incomplete_attempt_as_unknown():
    import sqlite3
    from pathlib import Path

    runbook = Path(__file__).resolve().parents[2] / "docs/superpowers/runbooks/2026-12-01-day1-consumption-efficiency.md"
    sql = runbook.read_text(encoding="utf-8").split("```sql\n", 1)[1].split("```", 1)[0]
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE autonomous_research_events(event_type TEXT, payload_json TEXT)")
        for missing in (0, 1):
            receipt = {"phase": "DISCOVERY", "payload_bytes": 50,
                       "usage": {"input_tokens": 100, "output_tokens": 10, "unreported_turns": missing}}
            db.execute("INSERT INTO autonomous_research_events VALUES('provider_attempt', ?)", (json.dumps(receipt),))
        assert db.execute(sql).fetchone() == ("DISCOVERY", 2, 100, 200, 20, 1, 1)


_REPORTED_LIMIT = (
    "You've hit your usage limit. Visit https://chatgpt.com/settings/usage "
    "to purchase more credits or try again at Dec 10th, 2026 7:25 AM."
)


def _quota_jsonl():
    return "\n".join(map(json.dumps, [
        {"type":"thread.started"},
        {"type":"turn.started"},
        {"type":"error","message":_REPORTED_LIMIT},
        {"type":"turn.failed","error":{"message":_REPORTED_LIMIT}},
    ]))


@pytest.mark.parametrize("as_bytes",[False,True])
def test_terminal_provider_quota_jsonl_on_stderr(as_bytes):
    from ibkr_paper_30d.provider_consumption import classify_provider_failure
    raw=_quota_jsonl()
    if as_bytes:
        raw=raw.encode()
    assert classify_provider_failure("",raw,1)=="PROVIDER_USAGE_EXHAUSTED"


def test_unknown_stdout_protocol_failure_cannot_be_upgraded_by_stderr():
    from ibkr_paper_30d.provider_consumption import classify_provider_failure
    stdout=json.dumps({"type":"turn.failed","error":{"code":"server_error"}})
    assert classify_provider_failure(stdout,_quota_jsonl(),1) is None


def test_stderr_nested_tool_output_or_intermediate_error_cannot_trigger_quota():
    from ibkr_paper_30d.provider_consumption import classify_provider_failure
    for event in (
        {"type":"item.completed","item":{"type":"command_execution","text":_quota_jsonl()}},
        {"type":"error","message":_REPORTED_LIMIT},
        {"type":"turn.failed","error":{"code":"server_error","message":_REPORTED_LIMIT}},
    ):
        assert classify_provider_failure("",json.dumps(event),1) is None
    assert classify_provider_failure("",_quota_jsonl(),0) is None
