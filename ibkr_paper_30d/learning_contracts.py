"""Pure contracts for model-authored learning; no broker or model authority."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence

from pydantic import BaseModel, ConfigDict, Field

from .canonical import sha256_json

METHOD_SCHEMA = "DAY1_METHOD_DEFINITION_V1"
TRIAL_SCHEMA = "DAY1_LEARNING_TRIAL_V1"
HASH_PATTERN = r"^[0-9a-f]{64}$"
SLEEVES = frozenset({"REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"})
METHOD_FIELDS = frozenset({
    "schema", "method_id", "version", "parent_version_sha256", "capital_sleeve",
    "method_family", "thesis", "instrument_scope", "holding_horizon_seconds",
    "entry_rule", "exit_rule", "invalidation_rule", "cost_assumptions", "evidence_refs",
})
TRIAL_FIELDS = frozenset({
    "schema", "trial_id", "capital_sleeve", "incumbent_version_sha256",
    "candidate_version_sha256", "hypothesis", "start_at_utc", "end_at_utc",
    "minimum_observations_per_arm", "required_expectancy_improvement_usd",
    "maximum_provider_attempts", "maximum_known_tokens",
})


class MethodologyRevision(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")
    method_id: str = Field(min_length=1, max_length=96)
    version: int = Field(ge=1, strict=True)
    definition_sha256: str = Field(pattern=HASH_PATTERN)
    parent_version_sha256: str | None = Field(default=None, pattern=HASH_PATTERN)
    artifact_path: str = Field(min_length=1, max_length=256)
    artifact_sha256: str = Field(pattern=HASH_PATTERN)
    change_summary: str = Field(min_length=1, max_length=2000)
    validation_plan: str = Field(min_length=1, max_length=2000)


def aware_time(value: Any) -> datetime:
    try:
        result = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError) as exc:
        raise ValueError("LEARNING_TIMESTAMP_INVALID") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("LEARNING_TIMESTAMP_REQUIRES_TIMEZONE")
    return result.astimezone(timezone.utc)


def finite_decimal(value: Any) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("LEARNING_NUMBER_INVALID")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("LEARNING_NUMBER_INVALID") from exc
    if not number.is_finite():
        raise ValueError("LEARNING_NUMBER_NOT_FINITE")
    return number


def _document(value: Any, fields: frozenset[str], schema: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != fields or value.get("schema") != schema:
        raise ValueError("LEARNING_DOCUMENT_FIELDS_INVALID")
    if not isinstance(value.get("capital_sleeve"), str) or value["capital_sleeve"] not in SLEEVES:
        raise ValueError("LEARNING_SLEEVE_INVALID")
    return dict(value)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 4000


def learning_scope(bundle: Any) -> dict[str, Any]:
    """Stable experiment identity shared by registration and accepted evidence."""
    if not isinstance(bundle, Mapping):
        bundle = bundle.model_dump(mode="json")
    clock = bundle.get("experiment_clock") or {}
    segment = (bundle.get("multi_sleeve_portfolio") or {}).get("measurement_segment") or {}
    result = {key: clock.get(key) for key in ("experiment_id", "epoch_id", "clock_event_sha256")
              if clock.get(key) is not None}
    if segment.get("segment_id"):
        result["measurement_segment_id"] = segment["segment_id"]
    return result


def _hash(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(HASH_PATTERN, value) is not None


def parse_method_definition(value: Any) -> dict[str, Any]:
    result = _document(value, METHOD_FIELDS, METHOD_SCHEMA)
    if not isinstance(result["method_id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,95}", result["method_id"]):
        raise ValueError("LEARNING_METHOD_ID_INVALID")
    for key in ("method_family", "thesis", "entry_rule", "exit_rule", "invalidation_rule"):
        if not _text(result[key]):
            raise ValueError("LEARNING_METHOD_TEXT_REQUIRED:" + key)
    for key in ("version", "holding_horizon_seconds"):
        if type(result[key]) is not int or result[key] < 1:
            raise ValueError("LEARNING_METHOD_POSITIVE_INTEGER_REQUIRED:" + key)
    parent = result["parent_version_sha256"]
    if (result["version"] == 1 and parent is not None) or (result["version"] > 1 and not _hash(parent)):
        raise ValueError("LEARNING_METHOD_PARENT_INVALID")
    for key in ("instrument_scope", "evidence_refs"):
        if not isinstance(result[key], list) or not result[key] or len(result[key]) > 100 or not all(_text(item) for item in result[key]):
            raise ValueError("LEARNING_METHOD_LIST_REQUIRED:" + key)
    costs = result["cost_assumptions"]
    if not isinstance(costs, dict) or set(costs) != {"fees_usd", "slippage_bps"}:
        raise ValueError("LEARNING_COST_ASSUMPTIONS_REQUIRED")
    if any(finite_decimal(value) < 0 for value in costs.values()):
        raise ValueError("LEARNING_COST_NEGATIVE")
    return result


def parse_learning_trial(value: Any) -> dict[str, Any]:
    result = _document(value, TRIAL_FIELDS, TRIAL_SCHEMA)
    if not isinstance(result["trial_id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,95}", result["trial_id"]):
        raise ValueError("LEARNING_TRIAL_ID_INVALID")
    if not _text(result["hypothesis"]):
        raise ValueError("LEARNING_TRIAL_HYPOTHESIS_REQUIRED")
    for key in ("incumbent_version_sha256", "candidate_version_sha256"):
        if not _hash(result[key]):
            raise ValueError("LEARNING_TRIAL_VERSION_INVALID")
    if result["incumbent_version_sha256"] == result["candidate_version_sha256"]:
        raise ValueError("LEARNING_TRIAL_ARMS_MUST_DIFFER")
    if aware_time(result["start_at_utc"]) >= aware_time(result["end_at_utc"]):
        raise ValueError("LEARNING_TRIAL_CHRONOLOGY_INVALID")
    for key in ("minimum_observations_per_arm", "maximum_provider_attempts", "maximum_known_tokens"):
        if type(result[key]) is not int or result[key] < 1:
            raise ValueError("LEARNING_TRIAL_POSITIVE_INTEGER_REQUIRED:" + key)
    if finite_decimal(result["required_expectancy_improvement_usd"]) < 0:
        raise ValueError("LEARNING_TRIAL_IMPROVEMENT_NEGATIVE")
    return result


def decision_definition_sha256(definition: Mapping[str, Any]) -> str:
    """A version/alias/prose-only change does not prove a changed decision rule."""
    return sha256_json({key: definition[key] for key in (
        "capital_sleeve", "instrument_scope", "holding_horizon_seconds", "entry_rule",
        "exit_rule", "invalidation_rule", "cost_assumptions",
    )})


def latest_registered_method_versions(definitions: Any, sleeves: Sequence[str]) -> list[dict[str, Any]]:
    """Compact parent references for discovery, one latest version per method and sleeve."""
    if not isinstance(definitions, Mapping):
        return []
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for digest, raw in definitions.items():
        try:
            definition = parse_method_definition(raw)
        except (TypeError, ValueError):
            continue
        sleeve, method = definition["capital_sleeve"], definition["method_id"]
        if sleeve not in sleeves or sha256_json(definition) != digest:
            continue
        key = sleeve, method
        version = definition["version"]
        if key not in latest or version > latest[key]["version"]:
            latest[key] = {"capital_sleeve": sleeve, "method_id": method,
                           "version": version, "definition_sha256": digest}
    return [latest[key] for key in sorted(latest)]


def observed_method_artifacts(history: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    requests: dict[str, dict[str, Any]] = {}
    duplicate_requests: set[str] = set()
    results: dict[str, dict[str, Any]] = {}
    duplicate_results: set[str] = set()
    for event in history:
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        proposed = payload.get("research_requests", []) if event.get("type") == "model_turn" else (
            [payload] if event.get("type") == "research_request" else [])
        for request in proposed if isinstance(proposed, list) else []:
            if not isinstance(request, dict) or request.get("tool") != "WORKSPACE":
                continue
            key = str(request.get("request_id") or "")
            if key in requests:
                duplicate_requests.add(key)
            requests[key] = request
        if event.get("type") == "research_result" and payload.get("tool") == "WORKSPACE":
            key = str(payload.get("request_id") or "")
            if key in results:
                duplicate_results.add(key)
            results[key] = payload
    observed = []
    for key, result in results.items():
        if not key or key in duplicate_results or key in duplicate_requests or result.get("success") is not True:
            continue
        data = result.get("data")
        if not isinstance(data, dict):
            continue
        artifact = data.get("artifact", data)
        if not isinstance(artifact, dict):
            continue
        content = data.get("content")
        if content is None:
            arguments = requests.get(key, {}).get("arguments")
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except ValueError:
                    arguments = None
            if not isinstance(arguments, dict) or arguments.get("path") != artifact.get("path"):
                continue
            if (arguments.get("operation") or arguments.get("op") or arguments.get("action")) != "write":
                continue
            content = arguments.get("content")
        if not isinstance(content, str) or hashlib.sha256(content.encode()).hexdigest() != artifact.get("sha256"):
            continue
        try:
            definition = parse_method_definition(json.loads(content))
        except (ValueError, TypeError):
            continue
        observed.append({"path": artifact.get("path"), "artifact_sha256": artifact["sha256"],
                         "definition": definition, "definition_sha256": sha256_json(definition)})
    return observed


def validate_methodology_revision(revision: Any, *, history=(), definitions=None) -> str | None:
    try:
        revision = revision.model_dump(mode="json") if hasattr(revision, "model_dump") else revision
        parsed = MethodologyRevision.model_validate(revision).model_dump(mode="json")
    except (ValueError, TypeError):
        return "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED"
    return methodology_revision_binding_error(parsed, history=history, definitions=definitions)


def methodology_revision_binding_error(
    parsed: Mapping[str, Any], *, history=(), definitions=None,
) -> str | None:
    """Verify structured artifact identity separately from model-authored prose."""
    from .economic_feedback import canonical_method_identity

    observed = observed_method_artifacts(history)
    known = {key: value for key, value in (definitions or {}).items()
             if isinstance(value, dict) and sha256_json(value) == key}
    known.update({item["definition_sha256"]: item["definition"] for item in observed})
    artifact = next((item for item in observed if item["path"] == parsed["artifact_path"]
                     and item["artifact_sha256"] == parsed["artifact_sha256"]
                     and item["definition_sha256"] == parsed["definition_sha256"]), None)
    if artifact is None:
        return "ECONOMIC_FEEDBACK_ADAPTATION_ARTIFACT_NOT_VERIFIED"
    current = artifact["definition"]
    parent = known.get(parsed["parent_version_sha256"])
    if parent is None:
        return "ECONOMIC_FEEDBACK_ADAPTATION_PARENT_NOT_VERIFIED"
    try:
        parent = parse_method_definition(parent)
    except ValueError:
        return "ECONOMIC_FEEDBACK_ADAPTATION_PARENT_NOT_VERIFIED"
    if any(current[key] != parsed[key] for key in ("method_id", "version", "parent_version_sha256")) or (
        current["method_id"] != parent["method_id"] or current["capital_sleeve"] != parent["capital_sleeve"]
        or current["version"] != parent["version"] + 1
    ):
        return "ECONOMIC_FEEDBACK_ADAPTATION_VERSION_MISMATCH"
    if canonical_method_identity(current["method_family"]) != canonical_method_identity(parent["method_family"]):
        return "ECONOMIC_FEEDBACK_ADAPTATION_FAMILY_CHANGED"
    if decision_definition_sha256(current) == decision_definition_sha256(parent):
        return "ECONOMIC_FEEDBACK_ADAPTATION_DEFINITION_UNCHANGED"
    return None


def learning_protocol() -> dict[str, Any]:
    return {
        "schema": "DAY1_LEARNING_PROTOCOL_V1", "authority": "LEARNING_ONLY_NO_ORDER_AUTHORITY",
        "artifact_directory": "experiments/learning/", "tool": "WORKSPACE",
        "method_definition": {"schema": METHOD_SCHEMA, "required_fields": sorted(METHOD_FIELDS),
            "field_types": {"method_id": "lowercase slug", "version": "positive integer", "parent_version_sha256": "null for version 1; SHA256 otherwise",
                "capital_sleeve": sorted(SLEEVES), "instrument_scope": "nonempty array of explicit instrument identifiers",
                "holding_horizon_seconds": "positive integer", "evidence_refs": "nonempty array of observed evidence references",
                "thesis_entry_exit_invalidation": "nonempty strings"},
            "version_identity": "sha256 of the full canonical JSON document",
            "cost_assumptions": {"fees_usd": "nonnegative decimal", "slippage_bps": "nonnegative decimal"},
            "version_rule": "version 1 has null parent; later versions increment one and reference the registered parent hash"},
        "trial": {"schema": TRIAL_SCHEMA, "required_fields": sorted(TRIAL_FIELDS),
            "field_types": {"start_at_utc_and_end_at_utc": "timezone-aware ISO timestamps, end after start",
                "minimum_observations_per_arm_maximum_provider_attempts_maximum_known_tokens": "positive integers",
                "required_expectancy_improvement_usd": "nonnegative finite decimal", "version_hashes": "registered SHA256 strings"},
            "registration": "write definitions and plan before start_at_utc; host registers on next ordinary cycle",
            "scope": "one incumbent and one candidate per sleeve; all attempts retained",
            "budget_scope": "all provider attempts while the trial is active, conservatively attributed; no additive credit or cash estimate"},
        "binding": "Set proposal.method_version_sha256 to a registered definition hash before entry; legacy outcomes cannot be backfilled into a new trial.",
        "forecast_basis": "Declare proposal.forecast_basis=REALIZED_NET_PNL_AT_POSITION_CLOSE only when probability_profit and expected_value predict that net closing outcome; otherwise calibration remains unscored.",
        "adaptation": "For required ADAPT, provide methodology_revision and successfully read/write its changed definition and parent through WORKSPACE.",
        "automatic_promotion": False, "model_calls_required_for_evaluation": 0,
        "evaluation": "prospective descriptive comparison after actual costs; pending evidence is not a loss or a zero; no causal or live-profit claim",
        "stop_rule": "Wait for new mature evidence or missing inputs; reuse an unchanged hypothesis/data evaluation. Stop optional trial development at its budget; continue operational management.",
    }
