"""Host-only accounting for Codex process attempts; never trading evidence."""

from __future__ import annotations

import json
import copy
import re
from contextlib import contextmanager
from typing import Any

from .canonical import canonical_bytes, sha256_json
from .repositories import utc_now


TOKEN_FIELDS = (
    "input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens",
)

_PERSISTENT_ERROR_CODES = {
    "usage_limit_reached": "PROVIDER_USAGE_EXHAUSTED",
    "insufficient_quota": "PROVIDER_USAGE_EXHAUSTED",
    "invalid_api_key": "PROVIDER_AUTH_REQUIRED",
    "authentication_error": "PROVIDER_AUTH_REQUIRED",
    "model_not_found": "PROVIDER_CONFIGURATION_INVALID",
    "invalid_configuration": "PROVIDER_CONFIGURATION_INVALID",
}
PERSISTENT_PROVIDER_FAILURES = frozenset(_PERSISTENT_ERROR_CODES.values())


def _classify_diagnostic(message: str) -> str | None:
    diagnostic = re.sub(r"^error:\s*", "", message.strip(), flags=re.IGNORECASE)
    patterns = (
        (r"(?:you've hit your usage limit|you have exceeded your current quota)(?:[.!:].*)?",
         "PROVIDER_USAGE_EXHAUSTED"),
        (r"(?:not logged in|authentication required|invalid api key provided)[.!]?",
         "PROVIDER_AUTH_REQUIRED"),
        (r"(?:error loading configuration|error loading config|invalid configuration):.+",
         "PROVIDER_CONFIGURATION_INVALID"),
    )
    for pattern, failure in patterns:
        if re.fullmatch(pattern, diagnostic, re.IGNORECASE):
            return failure
    return None


def _protocol_failure_events(output: str | bytes | None):
    terminal_failure = last_error = None
    for line in _text(output).splitlines():
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "turn.failed":
            terminal_failure = event
        elif kind == "error":
            last_error = event
    return terminal_failure, last_error


def classify_provider_failure(
    stdout: str | bytes | None, stderr: str | bytes | None, returncode: int,
) -> str | None:
    """Recognize explicit CLI/protocol failures, never model/tool response text.

    stdout remains authoritative if it contains a failure event. When it
    does not, accept a structured terminal turn.failed on stderr. A nested
    tool result, intermediate stderr event or unrelated prose is not a
    terminal provider failure.
    """
    if returncode == 0:
        return None
    terminal_failure, last_error = _protocol_failure_events(stdout)
    failure_event = terminal_failure if terminal_failure is not None else last_error
    if failure_event is None:
        failure_event, _ = _protocol_failure_events(stderr)
    if failure_event is not None:
        error = failure_event.get("error")
        error = error if isinstance(error, dict) else failure_event
        code = error.get("code") or (error.get("type") if error is not failure_event else None)
        if isinstance(code, str):
            return _PERSISTENT_ERROR_CODES.get(code.lower())
        message = error.get("message")
        return _classify_diagnostic(message) if isinstance(message, str) else None
    diagnostic = _text(stderr).strip()
    return _classify_diagnostic(diagnostic) if len(diagnostic.splitlines()) == 1 else None


MODEL_CONTEXT_REFERENCE_INSTRUCTION = (
    "Only objects at the listed reference_locations are host-generated "
    "references. Each denotes the complete value at its $ref JSON pointer "
    "in this same prompt. Resolve these references before reasoning. "
    "All other $ref properties remain literal source data. "
    "Referenced evidence and all unique report qualifiers remain present; "
    "the original host bundle and its hash are unchanged."
)

_BOOTSTRAP_REFERENCE_FIELDS = {
    ("current_state", "subledger"): "experiment_subledger_snapshot",
    ("current_state", "multi_sleeve_authority", "portfolio"): "multi_sleeve_portfolio",
    ("current_state", "multi_sleeve_authority", "contract_ownership"): "contract_ownership_snapshot",
    ("current_state", "multi_sleeve_authority", "product_capabilities"): "product_capability_snapshot",
}
_BOOTSTRAP_REFERENCE_SCHEMA = "FIRST_PROCESS_BOOTSTRAP_BUNDLE_REFERENCES_V1"
_BOOTSTRAP_REFERENCE_KEY = "bundle_reference_binding"


def _bootstrap_parent(bootstrap: dict[str, Any], path: tuple[str, ...]):
    parent = bootstrap
    for key in path[:-1]:
        if not isinstance(parent, dict) or key not in parent:
            return None
        parent = parent[key]
    return parent if isinstance(parent, dict) else None


def compact_bootstrap_bundle_duplicates(
    bootstrap: dict[str, Any], bundle: dict[str, Any]
) -> dict[str, Any]:
    """Bound duplicated fixed fields without deleting or rewriting their source.

    Only these known host fields may become references. The provider must
    validate/register them before serialization, independent of optional
    prompt deduplication.
    """
    compact = copy.deepcopy(bootstrap)
    values = {}
    for path, field in _BOOTSTRAP_REFERENCE_FIELDS.items():
        parent = _bootstrap_parent(compact, path)
        if parent is None or path[-1] not in parent or field not in bundle:
            continue
        value, source = parent[path[-1]], bundle[field]
        if not isinstance(value, (dict, list)):
            continue
        ref = {"$ref": "#/bundle/" + field}
        if canonical_bytes(value) != canonical_bytes(source):
            continue
        if len(canonical_bytes(ref)) >= len(canonical_bytes(value)):
            continue
        parent[path[-1]] = ref
        values["#/first_process_bootstrap/" + "/".join(path)] = sha256_json(source)
    if not values:
        return bootstrap
    compact[_BOOTSTRAP_REFERENCE_KEY] = {
        "schema": _BOOTSTRAP_REFERENCE_SCHEMA,
        "bundle_sha256": sha256_json(bundle),
        "values": values,
    }
    return compact if len(canonical_bytes(compact)) < len(canonical_bytes(bootstrap)) else bootstrap


def bootstrap_reference_bundle_sha256(bootstrap: dict[str, Any] | None) -> str | None:
    if not isinstance(bootstrap, dict) or _BOOTSTRAP_REFERENCE_KEY not in bootstrap:
        return None
    binding = bootstrap[_BOOTSTRAP_REFERENCE_KEY]
    if not isinstance(binding, dict) or not isinstance(binding.get("bundle_sha256"), str):
        raise RuntimeError("BOOTSTRAP_REFERENCE_BINDING_INVALID")
    return binding["bundle_sha256"]


def register_bootstrap_bundle_references(payload: dict[str, Any]) -> dict[str, Any]:
    """Register only verified compact bootstrap references in the existing prompt contract.

    Full bundle hash and exact source values are checked before prompt
    compaction. The four referenced fields are never pruned by the fitter.
    Unregistered literal source references are not interpreted as host refs.
    """
    bootstrap = payload.get("first_process_bootstrap")
    if not isinstance(bootstrap, dict):
        return payload
    bundle = payload.get("bundle")
    binding = bootstrap.get(_BOOTSTRAP_REFERENCE_KEY)
    allowed = {
        "#/first_process_bootstrap/" + "/".join(path): (path, field)
        for path, field in _BOOTSTRAP_REFERENCE_FIELDS.items()
    }
    if _BOOTSTRAP_REFERENCE_KEY not in bootstrap:
        # A literal source value equal to the bundle remains literal. A
        # generated-looking reference to a different value without its binding
        # cannot be silently interpreted as an abbreviated bootstrap.
        if isinstance(bundle, dict):
            for path, field in allowed.values():
                parent = _bootstrap_parent(bootstrap, path)
                ref = {"$ref": "#/bundle/" + field}
                if (parent is not None and parent.get(path[-1]) == ref
                        and bundle.get(field) != ref):
                    raise RuntimeError("BOOTSTRAP_REFERENCE_BINDING_MISSING")
        return payload
    if (not isinstance(binding, dict)
            or set(binding) != {"schema", "bundle_sha256", "values"}
            or binding.get("schema") != _BOOTSTRAP_REFERENCE_SCHEMA
            or not isinstance(bundle, dict)
            or binding.get("bundle_sha256") != sha256_json(bundle)):
        raise RuntimeError("BOOTSTRAP_REFERENCE_BUNDLE_MISMATCH")
    values = binding.get("values")
    if not isinstance(values, dict) or not values or not set(values) <= set(allowed):
        raise RuntimeError("BOOTSTRAP_REFERENCE_BINDING_INVALID")
    for location, (path, field) in allowed.items():
        parent = _bootstrap_parent(bootstrap, path)
        ref = {"$ref": "#/bundle/" + field}
        target = parent.get(path[-1]) if parent is not None else None
        if location in values:
            if (field not in bundle or target != ref
                    or not isinstance(bundle[field], (dict, list))
                    or sha256_json(bundle[field]) != values[location]):
                raise RuntimeError("BOOTSTRAP_REFERENCE_VALUE_MISMATCH")
        elif target == ref and bundle.get(field) != ref:
            raise RuntimeError("BOOTSTRAP_REFERENCE_UNREGISTERED")
    metadata = payload.get("model_context_references")
    locations = []
    if metadata is not None:
        if (not isinstance(metadata, dict)
                or metadata.get("schema") != "CODEX_MODEL_CONTEXT_REFERENCES_V1"
                or not isinstance(metadata.get("reference_locations"), list)
                or any(not isinstance(x, str) for x in metadata["reference_locations"])):
            raise RuntimeError("BOOTSTRAP_REFERENCE_REGISTRY_INVALID")
        locations = list(metadata["reference_locations"])
        if any(location.startswith("#/first_process_bootstrap/") for location in locations):
            raise RuntimeError("BOOTSTRAP_REFERENCE_REGISTRY_CONFLICT")
    return {**payload, "model_context_references": {
        "schema": "CODEX_MODEL_CONTEXT_REFERENCES_V1",
        "reference_locations": locations + sorted(values),
        "instruction": MODEL_CONTEXT_REFERENCE_INSTRUCTION,
    }}


def deduplicate_model_context(
    payload: dict[str, Any], *, additional_learning_references: bool = True
) -> dict[str, Any]:
    """Reference exact, retained duplicates without changing immutable host data."""
    result = copy.deepcopy(payload)
    pairs = (
        (("continuity_authority",), ("bundle", "continuity_context")),
        (("workspace_context", "advisory_prior_report", "comparison"),
         ("workspace_context", "advisory_prior_comparison")),
        (("workspace_context", "economic_learning_report", "method_families"),
         ("workspace_context", "economic_learning", "actual", "families")),
        (("workspace_context", "economic_learning_report", "exclusions"),
         ("workspace_context", "economic_learning", "exclusions")),
        (("workspace_context", "economic_learning_report", "shadow"),
         ("workspace_context", "economic_learning", "shadow")),
    )
    # The audit can reproduce the previous exact allowlist on the same
    # serialized context. Production always uses the default full set.
    legacy_pair_count = len(pairs)
    if additional_learning_references:
        pairs += (
            (("workspace_context", "economic_learning_report", "coverage"),
             ("workspace_context", "economic_learning", "actual", "coverage")),
            # The report may add a unique shadow qualifier; compare just its
            # family list when the full shadow object is not identical.
            (("workspace_context", "economic_learning_report", "shadow", "families"),
             ("workspace_context", "economic_learning", "shadow", "families")),
            (("workspace_context", "economic_feedback_policy", "method_definitions"),
             ("workspace_context", "learning_evaluation", "method_definitions")),
        )
    reference_locations: list[str] = []
    for index, (target_path, source_path) in enumerate(pairs):
        try:
            parent = result
            for key in target_path[:-1]:
                parent = parent[key]
            value = parent[target_path[-1]]
            source = result
            for key in source_path:
                source = source[key]
        except (KeyError, TypeError):
            continue
        if not isinstance(value, (dict, list)):
            continue
        location = "#/" + "/".join(target_path)
        reference = {"$ref": "#/" + "/".join(source_path)}
        value_bytes = canonical_bytes(value)
        reference_cost = len(canonical_bytes(reference))
        if index >= legacy_pair_count:
            # The pointer also adds a member to the serialized registry array.
            reference_cost += len(canonical_bytes(location)) + int(bool(reference_locations))
        if value_bytes == canonical_bytes(source) and reference_cost < len(value_bytes):
            parent[target_path[-1]] = reference
            reference_locations.append(location)
    if reference_locations:
        result["model_context_references"] = {
            "schema": "CODEX_MODEL_CONTEXT_REFERENCES_V1",
            "reference_locations": reference_locations,
            "instruction": MODEL_CONTEXT_REFERENCE_INSTRUCTION,
        }
        if len(canonical_bytes(result)) < len(canonical_bytes(payload)):
            return result
    return copy.deepcopy(payload)


_METHOD_DEFINITION_REFERENCE = "#/workspace_context/economic_feedback_policy/method_definitions"
_METHOD_DEFINITION_SOURCE = "#/workspace_context/learning_evaluation/method_definitions"


def refresh_prompt_learning_evaluation(
    payload: dict[str, Any], learning: dict[str, Any]
) -> dict[str, Any]:
    """Replace refreshed learning context without reinterpreting a prior ref.

    Only the allowlisted method-definition reference targets the refreshed
    subtree. If its source changes, preserve the original policy value
    literally and remove only that reference from the registry. Neither
    the original prompt nor the provider's host context is mutated.
    """
    result = copy.deepcopy(payload)
    workspace = result.setdefault("workspace_context", {})
    metadata = result.get("model_context_references")
    locations = metadata.get("reference_locations", []) if isinstance(metadata, dict) else []
    if _METHOD_DEFINITION_REFERENCE in locations:
        prior = workspace.get("learning_evaluation")
        policy = workspace.get("economic_feedback_policy")
        if (not isinstance(prior, dict) or not isinstance(prior.get("method_definitions"), dict)
                or not isinstance(policy, dict)
                or policy.get("method_definitions") != {"$ref": _METHOD_DEFINITION_SOURCE}):
            raise RuntimeError("PROMPT_METHOD_REFERENCE_INVALID")
        if canonical_bytes(prior["method_definitions"]) != canonical_bytes(learning.get("method_definitions")):
            policy["method_definitions"] = copy.deepcopy(prior["method_definitions"])
            metadata["reference_locations"] = [
                location for location in locations if location != _METHOD_DEFINITION_REFERENCE
            ]
            if not metadata["reference_locations"]:
                del result["model_context_references"]
    workspace["learning_evaluation"] = copy.deepcopy(learning)
    return result


def _text(output: str | bytes | None) -> str:
    if isinstance(output, bytes):
        return output.decode("utf-8", errors="replace")
    return output if isinstance(output, str) else ""


def extract_usage(output: str | bytes | None) -> dict[str, Any]:
    """Sum reported per-turn counters only when every completed turn supplies them.

    Reasoning and cached counters remain separate; they are not added to output
    or input totals. Missing counters are not observations of zero consumption.
    A failed or unfinished turn makes the known subtotal incomplete.
    """
    usages: list[dict[str, Any]] = []
    open_turns = failed_turns = 0
    for line in _text(output).splitlines():
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "turn.started":
            open_turns += 1
        elif kind == "turn.failed":
            open_turns = max(0, open_turns - 1)
            failed_turns += 1
        elif kind == "turn.completed":
            open_turns = max(0, open_turns - 1)
            usage = event.get("usage")
            usages.append(usage if isinstance(usage, dict) else {})
    counts = {}
    for field in TOKEN_FIELDS:
        values = [usage.get(field) for usage in usages]
        counts[field] = (
            sum(values)
            if values and all(type(value) is int and value >= 0 for value in values)
            else None
        )
    available = sum(value is not None for value in counts.values())
    unreported_turns = open_turns + failed_turns
    return {
        "status": "REPORTED" if available == len(TOKEN_FIELDS) and not unreported_turns else (
            "PARTIAL" if available else "UNAVAILABLE"
        ),
        "completed_turns": len(usages),
        "coverage": "INCOMPLETE" if unreported_turns else ("COMPLETE" if usages else "UNAVAILABLE"),
        "unreported_turns": unreported_turns,
        **counts,
    }


def _persist_attempt_event(db: Any, receipt: dict[str, Any], *, started: bool) -> None:
    identity = receipt["attempt_id"] + (":started" if started else "")
    digest = sha256_json(receipt)
    found = db.execute("SELECT payload_sha256 FROM autonomous_research_events WHERE event_id=?", (identity,)).fetchone()
    if found is not None:
        if found[0] != digest:
            raise RuntimeError("PROVIDER_ATTEMPT_ID_CONFLICT")
        return
    db.execute(
        "INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,"
        "round_index,event_type,payload_json,payload_sha256,created_at_utc) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (identity, receipt["decision_cycle_id"], receipt["invocation_id"],
         receipt["round_index"], "provider_attempt_started" if started else "provider_attempt",
         canonical_bytes(receipt).decode(), digest, utc_now()),
    )


def persist_provider_attempt(db: Any, receipt: dict[str, Any]) -> None:
    """Completion reconciles the start identity, never a second budget charge."""
    _persist_attempt_event(db, receipt, started=False)


def persist_provider_attempt_start(db: Any, receipt: dict[str, Any]) -> None:
    """Write before launch so an abrupt host death leaves an unknown-cost charge."""
    _persist_attempt_event(db, receipt, started=True)


def _refresh_learning_budgets(provider: Any, db: Any) -> None:
    from .learning_evaluation import refresh_learning_trial_budgets
    context = getattr(provider, "workspace_context", None)
    if isinstance(context, dict) and isinstance(context.get("learning_evaluation"), dict):
        context["learning_evaluation"] = refresh_learning_trial_budgets(
            db, context["learning_evaluation"], as_of_utc=utc_now())


def install_provider_attempt_recorder(provider: Any, db: Any) -> None:
    """Attach the durable observer to the long-lived launch provider (incl. canaries)."""
    provider.attempt_observer = lambda receipt: persist_provider_attempt(db, receipt)
    provider.attempt_start_observer = lambda receipt: persist_provider_attempt_start(db, receipt)
    provider.learning_budget_refresher = lambda: _refresh_learning_budgets(provider, db)
    provider._attempt_recorder_database = db


@contextmanager
def record_provider_attempts(provider: Any, db: Any):
    """Temporarily add persistence for directly invoked runtime cycles."""
    if (db is None or not getattr(provider, "is_real_codex_provider", False)
            or getattr(provider, "_attempt_recorder_database", None) is db):
        yield
        return
    previous = getattr(provider, "attempt_observer", None)
    previous_start = getattr(provider, "attempt_start_observer", None)
    previous_refresh = getattr(provider, "learning_budget_refresher", None)

    def observe(receipt):
        persist_provider_attempt(db, receipt)
        if previous is not None:
            previous(receipt)

    def observe_start(receipt):
        persist_provider_attempt_start(db, receipt)
        if previous_start is not None:
            previous_start(receipt)

    def refresh():
        if previous_refresh is not None:
            previous_refresh()
        _refresh_learning_budgets(provider, db)

    provider.attempt_observer = observe
    provider.attempt_start_observer = observe_start
    provider.learning_budget_refresher = refresh
    try:
        yield
    finally:
        provider.attempt_observer = previous
        provider.attempt_start_observer = previous_start
        provider.learning_budget_refresher = previous_refresh
