"""Prospective, deterministic learning on the existing append-only evidence.

These records describe research. No result promotes a strategy, changes the
mandate, submits an order, or grants execution authority.
"""
from __future__ import annotations

import json
from copy import deepcopy
from collections import Counter
from decimal import Decimal
from typing import Any, Mapping

from .canonical import canonical_bytes, sha256_json
from .decision_diagnostics import EconomicLearningIntegrityError, build_economic_learning_projection
from .learning_cache import accepted_decision_watermark, source_watermarks
from .learning_contracts import (
    METHOD_SCHEMA, TRIAL_SCHEMA, aware_time, decision_definition_sha256,
    finite_decimal, learning_protocol, learning_scope, parse_learning_trial, parse_method_definition,
)

_KINDS = ("learning_method_registered", "learning_trial_registered", "learning_trial_evaluated", "learning_artifact_rejected")
MAX_CONTEXT_TRIALS = 8
MAX_CONTEXT_DEFINITIONS = 8
MAX_ARTIFACTS_PER_SYNC = 128


def _iso(value):
    return aware_time(value).isoformat().replace("+00:00", "Z")


def _verified(raw, digest):
    try:
        value = json.loads(raw)
        if not isinstance(value, dict) or sha256_json(value) != digest:
            raise ValueError("hash mismatch")
    except (ValueError, TypeError) as exc:
        raise EconomicLearningIntegrityError("LEARNING_EVENT_INTEGRITY_FAILED") from exc
    return value


def _append(db, kind, identity, payload, at):
    db.execute("INSERT OR IGNORE INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
               (identity, "learning", "learning", 0, kind, canonical_bytes(payload).decode(), sha256_json(payload), _iso(at)))


def learning_state(db) -> dict[str, Any]:
    definitions, trials, evaluations, rejected = {}, [], {}, []
    rows = db.execute("SELECT event_type,payload_json,payload_sha256 FROM autonomous_research_events WHERE event_type IN (?,?,?,?) ORDER BY sequence", _KINDS).fetchall()
    for kind, raw, digest in rows:
        record = _verified(raw, digest)
        try:
            if kind == "learning_method_registered":
                parse_method_definition(record["definition"])
                if not isinstance(record.get("definition_sha256"), str):
                    raise ValueError("missing definition identity")
            elif kind == "learning_trial_registered":
                parse_learning_trial(record["plan"])
                if not all(key in record for key in ("plan_sha256", "registered_at_utc", "scope", "source_watermarks")):
                    raise ValueError("missing trial bindings")
            elif kind == "learning_trial_evaluated" and not isinstance(record.get("result"), dict):
                raise ValueError("missing result")
        except (ValueError, KeyError, TypeError) as exc:
            raise EconomicLearningIntegrityError("LEARNING_REGISTERED_CONTRACT_INVALID") from exc
        if kind == "learning_method_registered":
            definition = parse_method_definition(record["definition"])
            if sha256_json(definition) != record["definition_sha256"]:
                raise EconomicLearningIntegrityError("LEARNING_DEFINITION_HASH_MISMATCH")
            definitions[record["definition_sha256"]] = record
        elif kind == "learning_trial_registered":
            if sha256_json(parse_learning_trial(record["plan"])) != record["plan_sha256"]:
                raise EconomicLearningIntegrityError("LEARNING_TRIAL_HASH_MISMATCH")
            trials.append(record)
        elif kind == "learning_trial_evaluated":
            key = record["plan_sha256"]
            if key in evaluations and evaluations[key] != record:
                raise EconomicLearningIntegrityError("LEARNING_FINAL_EVALUATION_CONFLICT")
            evaluations[key] = record
        else:
            rejected.append(record)
    return {"definitions": definitions, "trials": trials, "evaluations": evaluations, "rejected_artifacts": rejected}


def register_method_definition(db, definition, *, as_of_utc, scope=None, artifact=None):
    from .economic_feedback import canonical_method_identity
    definition = parse_method_definition(definition)
    digest = sha256_json(definition)
    state = learning_state(db)
    if digest in state["definitions"]:
        return state["definitions"][digest]
    for record in state["definitions"].values():
        previous = record["definition"]
        if (previous["capital_sleeve"], previous["method_id"], previous["version"]) == (
            definition["capital_sleeve"], definition["method_id"], definition["version"]
        ):
            raise ValueError("LEARNING_METHOD_VERSION_IMMUTABLE")
        if previous["method_id"] != definition["method_id"] and decision_definition_sha256(previous) == decision_definition_sha256(definition):
            raise ValueError("LEARNING_METHOD_ALIAS_REUSES_DEFINITION")
    if definition["version"] > 1:
        parent_record = state["definitions"].get(definition["parent_version_sha256"])
        if parent_record is None:
            raise ValueError("LEARNING_PARENT_NOT_REGISTERED")
        parent = parent_record["definition"]
        if parent["method_id"] != definition["method_id"] or parent["capital_sleeve"] != definition["capital_sleeve"] or parent["version"] + 1 != definition["version"]:
            raise ValueError("LEARNING_PARENT_VERSION_MISMATCH")
        if canonical_method_identity(parent["method_family"]) != canonical_method_identity(definition["method_family"]):
            raise ValueError("LEARNING_METHOD_FAMILY_IDENTITY_IMMUTABLE")
        if decision_definition_sha256(parent) == decision_definition_sha256(definition):
            raise ValueError("LEARNING_DEFINITION_UNCHANGED")
    record = {"schema": "DAY1_METHOD_REGISTERED_V1", "definition_sha256": digest, "definition": definition,
              "registered_at_utc": _iso(as_of_utc), "scope": dict(scope or {}), "artifact": dict(artifact or {})}
    _append(db, "learning_method_registered", "learning-method-" + digest, record, as_of_utc)
    return record


def register_learning_trial(db, plan, *, as_of_utc, scope=None, artifact=None):
    plan = parse_learning_trial(plan)
    state = learning_state(db)
    scope = dict(scope or {})
    for record in state["trials"]:
        if record["plan"]["trial_id"] == plan["trial_id"]:
            if record["plan"] == plan and record["scope"] == scope:
                return record
            raise ValueError("LEARNING_TRIAL_ID_IMMUTABLE")
    if aware_time(plan["start_at_utc"]) < aware_time(as_of_utc):
        raise ValueError("LEARNING_TRIAL_MUST_BE_PROSPECTIVE")
    definitions = {}
    for key in ("incumbent_version_sha256", "candidate_version_sha256"):
        record = state["definitions"].get(plan[key])
        if record is None or record["definition"]["capital_sleeve"] != plan["capital_sleeve"]:
            raise ValueError("LEARNING_TRIAL_METHOD_NOT_REGISTERED_FOR_SLEEVE")
        if aware_time(record["registered_at_utc"]) > aware_time(as_of_utc):
            raise ValueError("LEARNING_TRIAL_DEFINITION_FROM_FUTURE")
        definitions[plan[key]] = record["definition"]
    for previous in state["trials"]:
        old = previous["plan"]
        if previous["scope"] == scope and old["capital_sleeve"] == plan["capital_sleeve"] and (
            aware_time(old["start_at_utc"]) < aware_time(plan["end_at_utc"])
            and aware_time(plan["start_at_utc"]) < aware_time(old["end_at_utc"])
        ):
            raise ValueError("LEARNING_TRIAL_OVERLAP")
    record = {"schema": "DAY1_TRIAL_REGISTERED_V1", "plan": plan, "plan_sha256": sha256_json(plan),
              "registered_at_utc": _iso(as_of_utc), "scope": scope, "definitions": definitions,
              "accepted_decision_watermark": accepted_decision_watermark(db),
              "source_watermarks": source_watermarks(db), "artifact": dict(artifact or {})}
    _append(db, "learning_trial_registered", "learning-trial-" + sha256_json(plan["trial_id"]), record, as_of_utc)
    return record


def synchronize_learning_artifacts(db, *, workspace, as_of_utc, scope=None):
    if workspace is None:
        return learning_state(db)
    state = learning_state(db)
    known = {str(record.get("artifact", {}).get("sha256") or "") for record in (
        *state["definitions"].values(), *state["trials"])}
    rejected = {record["artifact_sha256"]: record for record in state["rejected_artifacts"]}
    known.update(digest for digest, record in rejected.items() if not record.get("retryable", False))
    artifacts = [item for item in workspace.list_artifacts()
                 if str(item.get("path", "")).startswith("experiments/learning/") and item["path"].endswith(".json")]
    # Unseen files take precedence over dependency retries. Terminal malformed
    # artifacts are consumed once, so a bad batch cannot starve a later plan.
    artifacts.sort(key=lambda item: (item["sha256"] in rejected, item["path"]))
    pending, scanned = [], 0
    for item in artifacts:
        if item["sha256"] in known:
            continue
        if scanned >= MAX_ARTIFACTS_PER_SYNC:
            break
        scanned += 1
        read = workspace.read_artifact(item["path"])
        try:
            document = json.loads(read["content"])
            if (not isinstance(document, dict) or not isinstance(document.get("schema"), str)
                    or document["schema"] not in {METHOD_SCHEMA, TRIAL_SCHEMA}):
                raise ValueError("LEARNING_ARTIFACT_SCHEMA_INVALID")
            pending.append((item, document))
        except ValueError as exc:
            _reject_artifact(db, item, str(exc), as_of_utc)
    # Definition versions are registered before trials, independent of filenames.
    pending.sort(key=lambda pair: (pair[1].get("schema") != METHOD_SCHEMA,
                                  pair[1].get("version") if type(pair[1].get("version")) is int else 0,
                                  pair[0]["path"]))
    for artifact, document in pending:
        try:
            register = register_method_definition if document["schema"] == METHOD_SCHEMA else register_learning_trial
            register(db, document, as_of_utc=as_of_utc, scope=scope, artifact=artifact)
        except ValueError as exc:
            _reject_artifact(db, artifact, str(exc), as_of_utc)
    return learning_state(db)


def _reject_artifact(db, artifact, reason, at):
    record = {"schema": "DAY1_LEARNING_ARTIFACT_REJECTED_V1", "path": artifact["path"],
              "artifact_sha256": artifact["sha256"], "reason": reason[:300],
              "retryable": reason in {"LEARNING_PARENT_NOT_REGISTERED", "LEARNING_TRIAL_METHOD_NOT_REGISTERED_FOR_SLEEVE"}}
    _append(db, "learning_artifact_rejected", "learning-rejected-" + sha256_json(record), record, at)


def trial_consumption(db, record, *, as_of_utc):
    plan = record["plan"]
    observed = aware_time(as_of_utc)
    limit = min(observed, aware_time(plan["end_at_utc"]))
    start = max(aware_time(record["registered_at_utc"]), aware_time(plan["start_at_utc"]))
    count = tokens = unknown = 0
    attempts = {}
    rows = db.execute("SELECT event_id,event_type,payload_json,payload_sha256,created_at_utc FROM autonomous_research_events WHERE event_type IN ('provider_attempt_started','provider_attempt') ORDER BY sequence").fetchall()
    for event_id, kind, raw, digest, created in rows:
        value = _verified(raw, digest)
        if aware_time(created) > observed:
            continue
        identity = value.get("attempt_id") or event_id
        previous = attempts.get(identity)
        if previous is not None:
            if previous[0] == kind or any(previous[1].get(key) != value.get(key) for key in (
                "started_at_utc", "learning_trial_ids", "invocation_id", "decision_cycle_id", "requested_model"
            )):
                raise EconomicLearningIntegrityError("LEARNING_PROVIDER_ATTEMPT_BINDING_CONFLICT")
            if kind == "provider_attempt_started":
                continue
        attempts[identity] = (kind, value, created)
    for kind, value, created in attempts.values():
        started = aware_time(value.get("started_at_utc") or created)
        if (not start <= started <= limit
                or plan["trial_id"] not in (value.get("learning_trial_ids") or [])):
            continue
        count += 1
        usage = value.get("usage") if isinstance(value.get("usage"), dict) else {}
        numbers = [usage.get("input_tokens"), usage.get("output_tokens")]
        tokens += sum(item for item in numbers if type(item) is int and item >= 0)
        if not all(type(item) is int and item >= 0 for item in numbers) or usage.get("coverage") != "COMPLETE":
            unknown += 1
    return {"attempt_count": count, "known_tokens": tokens, "unreported_attempts": unknown,
            "coverage": "INCOMPLETE" if unknown else "COMPLETE",
            "attribution": "TAGGED_SHARED_CYCLE_ATTEMPTS_NON_ADDITIVE_ACROSS_TRIALS"}


def refresh_learning_trial_budgets(db, context, *, as_of_utc):
    """Cheap accounting refresh before each process; never run an economic replay."""
    refreshed = deepcopy(context)
    records = {record["plan"]["trial_id"]: record for record in learning_state(db)["trials"]}
    active = []
    now = aware_time(as_of_utc)
    for result in refreshed.get("trials", []):
        record = records.get(result.get("trial_id"))
        if record is None or result.get("plan_sha256") != record["plan_sha256"]:
            continue
        plan = record["plan"]
        usage = trial_consumption(db, record, as_of_utc=as_of_utc)
        result["usage"] = usage
        if usage["attempt_count"] >= plan["maximum_provider_attempts"] or usage["known_tokens"] >= plan["maximum_known_tokens"]:
            result["next_action"] = "STOP_OPTIONAL_TRIAL_WORK_BUDGET"
        elif aware_time(plan["start_at_utc"]) <= now < aware_time(plan["end_at_utc"]):
            result["next_action"] = "WAIT_FOR_MATURE_NEW_EVIDENCE"
            active.append(plan["trial_id"])
        elif now >= aware_time(plan["end_at_utc"]):
            result["next_action"] = "REVIEW_COMPLETED_TRIAL"
    refreshed["active_trial_ids"] = active
    return refreshed


def _arm_summary(trades):
    net = sum((finite_decimal(item["net_pnl_usd"]) for item in trades), Decimal(0))
    fees = sum((finite_decimal(item["fees_usd"]) for item in trades), Decimal(0))
    forecast_errors, brier, durations = [], [], []
    unscored = 0
    for item in trades:
        expected = item.get("expected_economics") or {}
        actual = finite_decimal(item["net_pnl_usd"])
        try:
            comparable = expected.get("forecast_basis") == "REALIZED_NET_PNL_AT_POSITION_CLOSE"
            if not comparable:
                unscored += 1
            if comparable and expected.get("expected_value") is not None:
                forecast_errors.append(actual - finite_decimal(expected["expected_value"]))
            if comparable and expected.get("probability_profit") is not None:
                probability = finite_decimal(expected["probability_profit"])
                if 0 <= probability <= 1:
                    brier.append((probability - int(actual > 0)) ** 2)
        except ValueError:
            pass
        durations.append(Decimal(str((aware_time(item["closed_at_utc"]) - aware_time(item["opened_at_utc"])).total_seconds())))
    mean = lambda values: str(sum(values, Decimal(0)) / len(values)) if values else None
    return {"closed_trade_count": len(trades), "net_pnl_usd": str(net), "fees_usd": str(fees),
            "expectancy_usd": str(net / len(trades)) if trades else None,
            "calibration": {"forecast_count": len(forecast_errors), "unscored_forecast_count": unscored, "mean_net_forecast_error_usd": mean(forecast_errors),
                "probability_count": len(brier), "brier_score": mean(brier), "mean_recorded_holding_seconds": mean(durations),
                "confidence_is_not_probability": True, "basis": "EXPLICIT_EX_ANTE_FORECAST_VS_ATTRIBUTABLE_CLOSED_NET_RESULT"}}


def evaluate_learning_trial(record, projection, *, as_of_utc, usage=None):
    plan = record["plan"]
    now, end = aware_time(as_of_utc), aware_time(plan["end_at_utc"])
    start = max(aware_time(plan["start_at_utc"]), aware_time(record["registered_at_utc"]))
    floor = ((record.get("source_watermarks") or {}).get("sleeve_ledger_events") or {}).get("last_sequence", 0)
    decision_floor = (record.get("accepted_decision_watermark") or {}).get("last_sequence")
    arms = {plan["incumbent_version_sha256"]: [], plan["candidate_version_sha256"]: []}
    seen, excluded = {}, Counter()
    for trade in (projection.get("actual") or {}).get("closed_trades", []):
        identity = trade.get("trade_id")
        if not identity:
            excluded["MISSING_TRADE_ID"] += 1
            continue
        if identity in seen:
            if seen[identity] != trade:
                raise EconomicLearningIntegrityError("LEARNING_TRADE_ID_CONFLICT")
            continue
        seen[identity] = trade
        version = trade.get("method_version_sha256")
        if version not in arms or trade.get("capital_sleeve") != plan["capital_sleeve"]:
            excluded["UNASSIGNED_OR_DIFFERENT_SCOPE"] += 1
            continue
        try:
            opened, closed = aware_time(trade["opened_at_utc"]), aware_time(trade["closed_at_utc"])
            sequence = trade["opening_fill_sequence"]
            if type(sequence) is not int or sequence <= floor or not start <= opened <= closed <= min(now, end):
                raise ValueError("outside prospective interval")
            accepted_sequence = trade.get("accepted_result_sequence")
            accepted_at = aware_time(trade.get("accepted_at_utc"))
            if (type(decision_floor) is not int or type(accepted_sequence) is not int
                    or accepted_sequence <= decision_floor or not start <= accepted_at <= opened
                    or trade.get("accepted_scope") != record["scope"]):
                raise ValueError("accepted decision is not prospectively bound to this scope")
            finite_decimal(trade["net_pnl_usd"])
            finite_decimal(trade["fees_usd"])
        except (KeyError, ValueError, TypeError):
            excluded["NOT_ELIGIBLE_PROSPECTIVE_CLOSED_TRADE"] += 1
            continue
        arms[version].append(trade)
    incumbent, candidate = (_arm_summary(arms[plan[key]]) for key in ("incumbent_version_sha256", "candidate_version_sha256"))
    minimum = plan["minimum_observations_per_arm"]
    enough = min(incumbent["closed_trade_count"], candidate["closed_trade_count"]) >= minimum
    improvement = None
    if incumbent["expectancy_usd"] is not None and candidate["expectancy_usd"] is not None:
        improvement = finite_decimal(candidate["expectancy_usd"]) - finite_decimal(incumbent["expectancy_usd"])
    status = "PENDING"
    if now >= end:
        status = "INSUFFICIENT_EVIDENCE" if not enough else (
            "CANDIDATE_SUPPORTED" if improvement >= finite_decimal(plan["required_expectancy_improvement_usd"]) else "CANDIDATE_NOT_SUPPORTED")
    usage = dict(usage or {"attempt_count": 0, "known_tokens": 0, "unreported_attempts": 0, "coverage": "UNAVAILABLE"})
    exhausted = usage["attempt_count"] >= plan["maximum_provider_attempts"] or usage["known_tokens"] >= plan["maximum_known_tokens"]
    return {"schema": "DAY1_LEARNING_TRIAL_RESULT_V1", "trial_id": plan["trial_id"], "plan_sha256": record["plan_sha256"],
            "capital_sleeve": plan["capital_sleeve"], "status": status, "as_of_utc": _iso(min(now, end)),
            "incumbent": incumbent, "candidate": candidate, "expectancy_improvement_usd": str(improvement) if improvement is not None else None,
            "excluded": dict(excluded), "source_coverage": (projection.get("actual") or {}).get("coverage", {}), "usage": usage,
            "next_action": "STOP_OPTIONAL_TRIAL_WORK_BUDGET" if exhausted else (
                "REVIEW_COMPLETED_TRIAL" if now >= end else "WAIT_FOR_MATURE_NEW_EVIDENCE"),
            "operational_management_continues": True, "automatic_promotion": False, "causal_claim": "NOT_ESTABLISHED",
            "limitations": ["PAPER_NOT_LIVE", "DESCRIPTIVE_NOT_STATISTICAL_PROOF", "OBSERVATIONAL_ARMS_NOT_RANDOMIZED",
                            "EXPOSURE_AND_OPPORTUNITY_SETS_MAY_DIFFER", "HOLDING_TIMES_USE_LEDGER_RECORDING_TIME"]}


def _scope(bundle):
    return learning_scope(bundle)


def build_learning_context(db, *, workspace, bundle, projection):
    now, scope = _iso(bundle.utc_timestamp), _scope(bundle)
    state = synchronize_learning_artifacts(db, workspace=workspace, as_of_utc=now, scope=scope)
    trials, active = [], []
    applicable = [item for item in state["trials"] if item["scope"] == scope]
    # Bound context, not evidence: earlier complete trials remain in the store.
    for record in applicable:
        plan = record["plan"]
        final = state["evaluations"].get(record["plan_sha256"])
        if final is not None:
            result = {**final["result"], "usage": trial_consumption(db, record, as_of_utc=now)}
        else:
            ended = aware_time(now) >= aware_time(plan["end_at_utc"])
            evidence = build_economic_learning_projection(db, as_of_utc=plan["end_at_utc"]) if ended else projection
            result = evaluate_learning_trial(record, evidence, as_of_utc=now, usage=trial_consumption(db, record, as_of_utc=now))
            if ended:
                final = {"schema": "DAY1_FROZEN_TRIAL_EVALUATION_V1", "plan_sha256": record["plan_sha256"],
                         "result": result, "source_watermarks": source_watermarks(db)}
                _append(db, "learning_trial_evaluated", "learning-evaluated-" + record["plan_sha256"], final, now)
        trials.append({**result, "contract": plan})
        if (aware_time(plan["start_at_utc"]) <= aware_time(now) < aware_time(plan["end_at_utc"])
                and result["next_action"] != "STOP_OPTIONAL_TRIAL_WORK_BUDGET"):
            active.append(plan["trial_id"])
    definitions = {key: record["definition"] for key, record in state["definitions"].items()
                   if aware_time(record["registered_at_utc"]) <= aware_time(now)}
    active_rows = [item for item in trials if item["trial_id"] in active]
    future = sorted((item for item in trials if aware_time(item["contract"]["start_at_utc"]) > aware_time(now)),
                    key=lambda item: aware_time(item["contract"]["start_at_utc"]))
    completed = [item for item in trials if aware_time(item["contract"]["end_at_utc"]) <= aware_time(now)]
    budget_waiting = [item for item in trials if item not in active_rows and item not in future and item not in completed]
    selected_trials = (active_rows + budget_waiting + future[:2] + list(reversed(completed)))[:MAX_CONTEXT_TRIALS]
    selected_definitions = dict(list(definitions.items())[-MAX_CONTEXT_DEFINITIONS:])
    for item in active_rows + budget_waiting:
        for key in ("incumbent_version_sha256", "candidate_version_sha256"):
            digest = item["contract"][key]
            selected_definitions[digest] = definitions[digest]
    memory = None
    if workspace is not None and callable(getattr(workspace, "relevant_summary", None)):
        terms = [value["method_id"] for value in selected_definitions.values()]
        terms.extend(str(position.get("symbol") or "") for position in bundle.positions_snapshot)
        memory = workspace.relevant_summary(terms=terms)
    return {"schema": "DAY1_LEARNING_CONTEXT_V1", "status": "AVAILABLE", "scope": scope,
            "protocol": learning_protocol(), "method_definitions": selected_definitions, "trials": selected_trials,
            "active_trial_ids": active, "all_registered_trial_count": len(state["trials"]),
            "registered_definition_count": len(definitions), "relevant_memory": memory,
            "rejected_artifacts": state["rejected_artifacts"][-8:], "automatic_promotion": False,
            "memory_basis": "HASH_VERIFIED_DURABLE_EVENTS_AND_WORKSPACE", "prompt_mandate_changed": False}
