from __future__ import annotations

from decimal import Decimal, InvalidOperation
import json
import re
from typing import Any, Mapping, Sequence

from .research_telemetry import build_telemetry_summary_from_history


POLICY_SCHEMA = "CODEX_ECONOMIC_FEEDBACK_POLICY_V1"
MINIMUM_CLOSED_TRADES_FOR_QUARANTINE = 5
NO_CANDIDATE_CYCLES_FOR_ADAPTATION = 6
_BUNDLE_EVIDENCE_REFS = frozenset(
    {
        "bundle:positions_snapshot",
        "bundle:open_orders_snapshot",
        "bundle:market_data_snapshot",
        "bundle:experiment_subledger_snapshot",
        "bundle:broker_account_snapshot",
        "bundle:risk_snapshot",
        "bundle:multi_sleeve_portfolio.execution_economics",
        "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE",
        "bundle:multi_sleeve_portfolio.entry_eligibility.CONTINUOUS_SLEEVE",
    }
)


def build_economic_feedback_policy(
    projection: Mapping[str, Any] | None,
    process_observation: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Derive process-only obligations from existing authoritative evidence."""

    projection = projection if isinstance(projection, Mapping) else {}
    projection_available = (
        projection.get("schema") == "CODEX_ECONOMIC_LEARNING_PROJECTION_V1"
        and projection.get("status") == "ADVISORY_OBSERVATION_ONLY"
        and isinstance(projection.get("actual"), Mapping)
        and projection["actual"].get("source_event_type")
        == "MODEL_FILL_IMPORTED"
        and isinstance(projection["actual"].get("families"), list)
    )
    if not projection_available:
        return _policy(
            status="INACTIVE_EVIDENCE_UNAVAILABLE",
            adaptation_required=False,
            quarantined=(),
            prior_information_obligations={},
        )

    process_observation = (
        process_observation if isinstance(process_observation, Mapping) else {}
    )
    observation_valid = (
        process_observation.get("schema") == "AUTONOMOUS_PROCESS_OBSERVATION_V1"
        and process_observation.get("telemetry_source")
        == "SYSTEM_GENERATED_DURABLE_EVENTS"
    )
    consecutive = 0
    if observation_valid:
        try:
            consecutive = max(
                int(process_observation.get("consecutive_cycles_with_no_candidates") or 0),
                0,
            )
        except (TypeError, ValueError):
            consecutive = 0

    actual = projection.get("actual")
    families = actual.get("families") if isinstance(actual, Mapping) else []
    quarantined: list[dict[str, Any]] = []
    for raw in families if isinstance(families, list) else []:
        if not isinstance(raw, Mapping):
            continue
        sleeve = str(raw.get("capital_sleeve") or "").strip().upper()
        family = str(raw.get("method_family") or "").strip().upper()
        try:
            count = int(raw.get("closed_trade_count") or 0)
            expectancy = Decimal(str(raw.get("expectancy_usd")))
        except (InvalidOperation, TypeError, ValueError):
            continue
        if (
            sleeve not in {"REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"}
            or not family
            or count < MINIMUM_CLOSED_TRADES_FOR_QUARANTINE
            or not expectancy.is_finite()
            or expectancy >= 0
        ):
            continue
        quarantined.append(
            {
                "capital_sleeve": sleeve,
                "method_family": family,
                "method_identity": canonical_method_identity(family),
                "closed_trade_count": count,
                "expectancy_usd": str(raw.get("expectancy_usd")),
                "evidence_source": "MODEL_FILL_IMPORTED",
            }
        )

    quarantined.sort(
        key=lambda item: (item["capital_sleeve"], item["method_family"])
    )
    return _policy(
        status="ACTIVE",
        adaptation_required=(
            consecutive >= NO_CANDIDATE_CYCLES_FOR_ADAPTATION
        ),
        quarantined=tuple(quarantined),
        consecutive_no_candidate_cycles=consecutive,
        prior_information_obligations=_validated_information_obligations(
            process_observation
        ),
    )


def downgrade_unsupported_no_trade_after_cost_claims(
    turn: Any,
    *,
    history: Sequence[Mapping[str, Any]] = (),
    bundle: Any | None = None,
) -> Any:
    """Conservatively remove unsupported cost claims from a NO_TRADE turn."""

    decision = getattr(getattr(turn, "decision", None), "value", None)
    if decision != "NO_TRADE":
        return turn
    accountability = getattr(turn, "economic_accountability", None)
    if accountability is None:
        return turn
    results, ambiguous = _research_result_index(history)
    changed = False
    normalized_sleeves: list[Any] = []
    for sleeve in getattr(accountability, "sleeves", ()) or ():
        sleeve_changed = False
        normalized_methods: list[Any] = []
        for method in getattr(sleeve, "method_family_assessments", ()) or ():
            level = str(getattr(method, "after_cost_evidence", "NONE") or "NONE")
            refs = tuple(str(ref) for ref in getattr(method, "evidence_refs", ()) or ())
            all_refs_valid = bool(refs) and all(
                ref not in ambiguous
                and _successful_evidence_ref(ref, results, bundle)
                for ref in refs
            )
            supported = any(
                _method_evidence_ref_supports_level(method, ref, results)
                for ref in refs
            )
            if level != "NONE" and all_refs_valid and not supported:
                method = method.model_copy(update={"after_cost_evidence": "NONE"})
                sleeve_changed = True
            normalized_methods.append(method)
        if sleeve_changed:
            levels = {
                str(getattr(method, "after_cost_evidence", "NONE") or "NONE")
                for method in normalized_methods
            }
            aggregate_level = (
                "EXECUTABLE"
                if "EXECUTABLE" in levels
                else "MODELED" if "MODELED" in levels else "NONE"
            )
            limitations = list(getattr(sleeve, "quality_limitations", ()) or ())
            limitation = (
                "Host downgraded an unsupported after-cost evidence claim to NONE; "
                "no evidence was invented and the NO_TRADE action was unchanged."
            )
            if limitation not in limitations:
                limitations.append(limitation)
            sleeve = sleeve.model_copy(
                update={
                    "method_family_assessments": normalized_methods,
                    "after_cost_evidence": aggregate_level,
                    "quality_limitations": limitations,
                }
            )
            changed = True
        normalized_sleeves.append(sleeve)
    if not changed:
        return turn
    accountability = accountability.model_copy(update={"sleeves": normalized_sleeves})
    reason_codes = list(getattr(turn, "reason_codes", ()) or ())
    reason = "HOST_DOWNGRADED_UNSUPPORTED_AFTER_COST_EVIDENCE"
    if reason not in reason_codes:
        reason_codes.append(reason)
    return turn.model_copy(
        update={
            "economic_accountability": accountability,
            "reason_codes": reason_codes,
        }
    )


def validate_economic_feedback_turn(
    turn: Any,
    policy: Mapping[str, Any] | None,
    *,
    history: Sequence[Mapping[str, Any]] = (),
    bundle: Any | None = None,
) -> str | None:
    """Validate learning discipline without choosing or requiring a trade."""

    policy = policy if isinstance(policy, Mapping) else {}
    policy_active = policy.get("status") == "ACTIVE"
    v4_active = bool(getattr(bundle, "multi_sleeve_v4_active", False))
    if not policy_active and not v4_active:
        return None
    mode = _enum_value(getattr(turn, "mode", None))
    if mode == "RESEARCH":
        return None
    decision = _enum_value(getattr(turn, "decision", None))
    if decision not in {"NO_TRADE", "PROPOSE_TRADE"}:
        return None

    if policy_active and bool(policy.get("adaptation_required")):
        accountability = getattr(turn, "economic_accountability", None)
        if accountability is None:
            return "ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED"
        sleeves = getattr(accountability, "sleeves", ()) if accountability else ()
        missing: list[str] = []
        for sleeve in sleeves:
            if str(getattr(sleeve, "availability", "")) != "AVAILABLE":
                continue
            assessment = str(getattr(sleeve, "methodology_assessment", ""))
            change = str(getattr(sleeve, "methodology_change", "") or "").strip()
            if assessment != "ADAPT" or not change:
                missing.append(_enum_value(getattr(sleeve, "capital_sleeve", None)))
        if missing:
            return "ECONOMIC_FEEDBACK_ADAPTATION_REQUIRED:" + ",".join(missing)

    if v4_active or bool(policy.get("information_quality_required")):
        quality_error = _validate_information_quality(
            turn,
            history=history,
            bundle=bundle,
            prior_information_obligations=(
                policy.get("prior_information_obligations")
                if isinstance(policy.get("prior_information_obligations"), Mapping)
                else {}
            ),
        )
        if quality_error is not None:
            return quality_error

    if not policy_active:
        return None

    if decision != "PROPOSE_TRADE":
        return None
    proposal = getattr(turn, "proposal", None)
    if proposal is None:
        return None
    proposal_sleeve = _enum_value(getattr(proposal, "capital_sleeve", None))
    proposal_family = str(getattr(proposal, "method_family", "") or "").strip().upper()
    proposal_identity = canonical_method_identity(proposal_family)
    for item in policy.get("quarantined_method_families") or ():
        if not isinstance(item, Mapping):
            continue
        sleeve = str(item.get("capital_sleeve") or "").strip().upper()
        family = str(item.get("method_family") or "").strip().upper()
        identity = str(
            item.get("method_identity") or canonical_method_identity(family)
        )
        if sleeve == proposal_sleeve and identity == proposal_identity:
            return f"ECONOMIC_FEEDBACK_METHOD_QUARANTINED:{sleeve}:{family}"
    return None


def _policy(
    *,
    status: str,
    adaptation_required: bool,
    quarantined: tuple[dict[str, Any], ...],
    consecutive_no_candidate_cycles: int = 0,
    prior_information_obligations: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "schema": POLICY_SCHEMA,
        "status": status,
        "authority": "HOST_ENFORCED_PROCESS_ONLY",
        "does_not_require_trade": True,
        "does_not_select_strategy_or_instrument": True,
        "thresholds": {
            "no_candidate_cycles_for_adaptation": NO_CANDIDATE_CYCLES_FOR_ADAPTATION,
            "minimum_closed_trades_for_quarantine": MINIMUM_CLOSED_TRADES_FOR_QUARANTINE,
            "quarantine_requires_negative_after_cost_expectancy": True,
        },
        "consecutive_no_candidate_cycles": consecutive_no_candidate_cycles,
        "adaptation_required": adaptation_required,
        "adaptation_scope": "AVAILABLE_SLEEVES_ONLY",
        "information_quality_required": status == "ACTIVE",
        "prior_information_obligations": dict(
            prior_information_obligations or {}
        ),
        "quarantined_method_families": list(quarantined),
        "quarantine_scope": "NEW_PROPOSALS_ONLY",
        "management_and_risk_reduction_exempt": True,
        "evidence_basis": "AUTHORITATIVE_CLOSED_MODEL_FILLS_AND_SYSTEM_PROCESS_TELEMETRY",
    }


def _enum_value(value: Any) -> str:
    raw = getattr(value, "value", value)
    return str(raw or "").strip().upper()


def canonical_method_identity(value: str) -> str:
    normalized = re.sub(r"[^A-Z0-9]+", "_", str(value).strip().upper()).strip("_")
    alias_suffix = re.compile(
        r"_(?:V|VER|VERSION|REV|REVISION|VARIANT)_?\d+$"
    )
    while alias_suffix.search(normalized):
        normalized = alias_suffix.sub("", normalized).rstrip("_")
    return normalized


def _validate_information_quality(
    turn: Any,
    *,
    history: Sequence[Mapping[str, Any]],
    bundle: Any | None,
    prior_information_obligations: Mapping[str, Any],
) -> str | None:
    accountability = getattr(turn, "economic_accountability", None)
    if accountability is None:
        if not bool(getattr(bundle, "multi_sleeve_v4_active", False)):
            return None
        return "ECONOMIC_FEEDBACK_ACCOUNTABILITY_REQUIRED"
    results, ambiguous_result_ids = _research_result_index(history)
    telemetry = build_telemetry_summary_from_history(list(history))
    host_symbols = {
        str(symbol).strip().upper()
        for symbol in telemetry.get("symbols_examined", []) or []
        if str(symbol).strip()
    }
    for sleeve in getattr(accountability, "sleeves", ()):
        sleeve_name = _enum_value(getattr(sleeve, "capital_sleeve", None))
        availability_error = _validate_sleeve_availability(
            sleeve, sleeve_name=sleeve_name, bundle=bundle
        )
        if availability_error is not None:
            return availability_error
        scope = str(getattr(sleeve, "decision_scope", "") or "")
        cash = str(getattr(sleeve, "cash_baseline_assessment", "") or "")
        if cash == "DOMINATES" and scope != "GLOBAL_OPPORTUNITY_SET":
            return f"INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:{sleeve_name}"

        if scope == "INCOMPLETE_SEARCH" and not tuple(
            getattr(sleeve, "information_gaps", ()) or ()
        ):
            return f"INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:{sleeve_name}"

        methods = tuple(getattr(sleeve, "method_family_assessments", ()) or ())
        method_identities = {
            canonical_method_identity(
                str(getattr(method, "method_family", "") or "")
            )
            for method in methods
            if str(getattr(method, "method_family", "") or "").strip()
        }
        for method in methods:
            method_name = canonical_method_identity(
                str(getattr(method, "method_family", "") or "")
            )
            method_refs = tuple(getattr(method, "evidence_refs", ()) or ())
            if not method_refs:
                return (
                    "INFORMATION_QUALITY_METHOD_EVIDENCE_REQUIRED:"
                    f"{sleeve_name}:{method_name}"
                )
            for ref in method_refs:
                evidence_ref = _canonical_evidence_ref(str(ref))
                if (
                    evidence_ref in ambiguous_result_ids
                    or not _successful_evidence_ref(evidence_ref, results, bundle)
                ):
                    return (
                        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                        f"{sleeve_name}:{ref}"
                    )
            if not any(
                _method_evidence_ref_supports_level(
                    method, _canonical_evidence_ref(str(ref)), results
                )
                for ref in method_refs
            ):
                return (
                    "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                    f"{sleeve_name}:{method_refs[0]}"
                )
        for candidate in (
            getattr(sleeve, "strongest_alternatives_examined", ()) or ()
        ):
            for ref in getattr(candidate, "evidence_refs", ()) or ():
                if not _successful_evidence_ref(
                    _canonical_evidence_ref(str(ref)), results, bundle
                ):
                    return (
                        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                        f"{sleeve_name}:{ref}"
                    )

        if scope == "GLOBAL_OPPORTUNITY_SET":
            cost_aware_methods = {
                canonical_method_identity(
                    str(getattr(method, "method_family", "") or "")
                )
                for method in methods
                if str(getattr(method, "after_cost_evidence", "NONE")) != "NONE"
            }
            if len(method_identities) < 2 or len(cost_aware_methods) < 2:
                return f"INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:{sleeve_name}"
            declared_symbols = {
                str(symbol).strip().upper()
                for symbol in getattr(sleeve, "symbols_examined", ()) or ()
                if str(symbol).strip()
            }
            minimum_symbols = 50 if sleeve_name == "REGULAR_SLEEVE" else 2
            if (
                len(declared_symbols) < minimum_symbols
                or not declared_symbols.issubset(host_symbols)
            ):
                return f"INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:{sleeve_name}"
            method_ref_sets = [
                {
                    _canonical_evidence_ref(str(ref))
                    for ref in getattr(method, "evidence_refs", ()) or ()
                    if str(ref) not in _BUNDLE_EVIDENCE_REFS
                }
                for method in methods
            ]
            if any(not refs for refs in method_ref_sets) or len(
                set().union(*method_ref_sets)
            ) < len(method_ref_sets):
                return f"INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:{sleeve_name}"

        for gap in getattr(sleeve, "information_gaps", ()) or ():
            gap_id = str(getattr(gap, "gap_id", "") or "")
            attempts = tuple(getattr(gap, "acquisition_attempt_refs", ()) or ())
            classification = str(getattr(gap, "classification", ""))
            availability = str(getattr(sleeve, "availability", ""))
            if (
                classification in {"OBTAINABLE_NOW", "OWNER_OR_PROVIDER_REQUIRED"}
                and not attempts
            ) or (
                classification == "TEMPORARILY_UNAVAILABLE"
                and availability == "AVAILABLE"
                and not attempts
            ):
                return (
                    "INFORMATION_GAP_ACQUISITION_REQUIRED:"
                    f"{sleeve_name}:{gap_id}"
                )
            declared_failure_codes = {
                str(code) for code in getattr(gap, "observed_failure_codes", ()) or ()
            }
            observed_failure_codes: set[str] = set()
            for ref in attempts:
                evidence_ref = _canonical_evidence_ref(str(ref))
                if evidence_ref in _BUNDLE_EVIDENCE_REFS:
                    if not _bundle_evidence_ref_available(evidence_ref, bundle):
                        return (
                            "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                            f"{sleeve_name}:{ref}"
                        )
                    observed_failure_codes.update(
                        _bundle_evidence_failure_codes(
                            evidence_ref,
                            bundle,
                            sleeve_name=sleeve_name,
                        )
                    )
                    continue
                payload = results.get(evidence_ref)
                if payload is None or evidence_ref in ambiguous_result_ids:
                    return (
                        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                        f"{sleeve_name}:{ref}"
                    )
                outcome_codes = _research_result_gap_codes(payload)
                if payload.get("success") is not True:
                    failure_codes = outcome_codes
                    if not failure_codes:
                        return (
                            "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                            f"{sleeve_name}:{ref}"
                        )
                observed_failure_codes.update(outcome_codes)
            if _canonical_gap_codes(declared_failure_codes) != _canonical_gap_codes(
                observed_failure_codes
            ):
                ref = str(attempts[0]) if attempts else gap_id
                return (
                    "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                    f"{sleeve_name}:{ref}"
                )

        for resolution in getattr(sleeve, "resolved_information_gaps", ()) or ():
            gap_id = str(getattr(resolution, "gap_id", "") or "")
            for ref in getattr(resolution, "resolution_evidence_refs", ()) or ():
                evidence_ref = _canonical_evidence_ref(str(ref))
                if (
                    evidence_ref in ambiguous_result_ids
                    or not _successful_evidence_ref(evidence_ref, results, bundle)
                ):
                    return (
                        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                        f"{sleeve_name}:{ref or gap_id}"
                    )
        followup_error = _validate_prior_information_followup(
            sleeve,
            sleeve_name=sleeve_name,
            prior_information_obligations=prior_information_obligations,
        )
        if followup_error is not None:
            return followup_error
    return None


def _validated_information_obligations(
    process_observation: Mapping[str, Any],
) -> dict[str, Any]:
    raw = process_observation.get("information_quality_obligations")
    if not isinstance(raw, Mapping):
        return {}
    if (
        raw.get("schema") != "INFORMATION_QUALITY_OBLIGATIONS_V1"
        or raw.get("source") != "HASH_VERIFIED_ACCEPTED_FINAL_OUTCOMES"
        or not isinstance(raw.get("sleeves"), Mapping)
    ):
        return {}
    sleeves: dict[str, dict[str, Any]] = {}
    for sleeve_name, value in raw["sleeves"].items():
        name = str(sleeve_name).strip().upper()
        if name not in {"REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"}:
            continue
        if not isinstance(value, Mapping) or not isinstance(
            value.get("unresolved_gaps"), list
        ):
            continue
        gaps = []
        for gap in value["unresolved_gaps"]:
            if not isinstance(gap, Mapping):
                continue
            gap_id = str(gap.get("gap_id") or "").strip()
            if not gap_id:
                continue
            gaps.append(
                {
                    key: gap.get(key)
                    for key in (
                        "gap_id",
                        "classification",
                        "required_information",
                        "expected_source",
                        "retry_trigger",
                        "impact",
                        "repeated_count",
                        "first_cycle_id",
                        "latest_cycle_id",
                    )
                }
            )
        if not gaps:
            continue
        sleeves[name] = {
            "decision_scope": str(value.get("decision_scope") or ""),
            "unresolved_gaps": gaps,
            "prior_method_identities": [
                str(item)
                for item in value.get("prior_method_identities", [])
                if str(item).strip()
            ],
            "prior_sources": [
                str(item)
                for item in value.get("prior_sources", [])
                if str(item).strip()
            ],
        }
    if not sleeves:
        return {}
    return {
        "schema": "INFORMATION_QUALITY_OBLIGATIONS_V1",
        "source": "HASH_VERIFIED_ACCEPTED_FINAL_OUTCOMES",
        "sleeves": sleeves,
    }


def _validate_prior_information_followup(
    sleeve: Any,
    *,
    sleeve_name: str,
    prior_information_obligations: Mapping[str, Any],
) -> str | None:
    if str(getattr(sleeve, "availability", "")) != "AVAILABLE":
        return None
    prior_sleeves = prior_information_obligations.get("sleeves")
    if not isinstance(prior_sleeves, Mapping):
        return None
    prior = prior_sleeves.get(sleeve_name)
    if not isinstance(prior, Mapping):
        return None
    current_gaps = {
        str(getattr(gap, "gap_id", "") or ""): gap
        for gap in getattr(sleeve, "information_gaps", ()) or ()
        if str(getattr(gap, "gap_id", "") or "")
    }
    resolved_gap_ids = {
        str(getattr(item, "gap_id", "") or "")
        for item in getattr(sleeve, "resolved_information_gaps", ()) or ()
        if str(getattr(item, "gap_id", "") or "")
    }
    for raw_gap in prior.get("unresolved_gaps", []) or []:
        if not isinstance(raw_gap, Mapping):
            continue
        gap_id = str(raw_gap.get("gap_id") or "")
        if gap_id in resolved_gap_ids:
            continue
        current = current_gaps.get(gap_id)
        if current is None:
            return f"INFORMATION_GAP_FOLLOWUP_REQUIRED:{sleeve_name}:{gap_id}"
        if tuple(getattr(current, "acquisition_attempt_refs", ()) or ()):
            continue
        current_classification = str(getattr(current, "classification", ""))
        prior_classification = str(raw_gap.get("classification") or "")
        if current_classification == "NOT_ECONOMIC_TO_ACQUIRE":
            continue
        if (
            current_classification in {
                "TEMPORARILY_UNAVAILABLE",
                "OWNER_OR_PROVIDER_REQUIRED",
            }
            and prior_classification == "OBTAINABLE_NOW"
        ):
            continue
        return f"INFORMATION_GAP_FOLLOWUP_REQUIRED:{sleeve_name}:{gap_id}"
    return None


def _research_result_index(
    history: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Mapping[str, Any]], set[str]]:
    results: dict[str, Mapping[str, Any]] = {}
    ambiguous: set[str] = set()
    for event in history:
        if event.get("type") != "research_result":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        request_id = str(payload.get("request_id") or "").strip()
        if request_id:
            if request_id in results:
                ambiguous.add(request_id)
            results[request_id] = payload
    return results, ambiguous


def _research_result_failure_codes(payload: Mapping[str, Any]) -> set[str]:
    """Extract the most specific host-authored codes from a failed result."""

    data = payload.get("data")
    if isinstance(data, Mapping):
        specific = {
            str(data[key]).strip()
            for key in ("failure_reason", "error_type")
            if data.get(key) not in (None, "")
        }
        returncode = data.get("returncode")
        if returncode is not None:
            specific.add(f"returncode:{returncode}")
        if specific:
            return specific
        nested_error = str(data.get("error") or "").strip()
        if nested_error:
            return {nested_error}
    error = str(payload.get("error") or "").strip()
    return {error} if error else set()


def _research_result_gap_codes(payload: Mapping[str, Any]) -> set[str]:
    """Return host-observed failure or inconclusive acquisition outcomes."""

    if payload.get("success") is not True:
        return _research_result_failure_codes(payload)
    if str(payload.get("tool") or "") != "RUN_RESEARCH_SCRIPT":
        return set()
    data = payload.get("data")
    if not isinstance(data, Mapping):
        return set()
    stdout = str(data.get("stdout") or "").strip()
    if not stdout:
        return set()
    try:
        script_result = json.loads(stdout)
    except (TypeError, ValueError):
        return set()
    if not isinstance(script_result, Mapping):
        return set()
    status = str(script_result.get("status") or "").strip().upper()
    if status == "NO_DATA":
        return {"RUN_RESEARCH_SCRIPT_STATUS_NO_DATA"}
    return set()


def _canonical_gap_codes(codes: set[str]) -> set[str]:
    """Collapse redundant transport details without accepting invented outcomes."""

    normalized = {
        "returncode:124" if str(code).strip().upper() == "RETURN_CODE_124" else str(code).strip()
        for code in codes
        if str(code).strip()
    }
    if "SANDBOX_TIMEOUT" in normalized:
        normalized.discard("returncode:124")
        normalized.discard("run_failed")
    return normalized


def _canonical_evidence_ref(ref: str) -> str:
    """Map the model-visible research_history namespace to its current request id."""

    prefix = "research_history:"
    return ref.removeprefix(prefix) if ref.startswith(prefix) else ref


def _method_evidence_ref_supports_level(
    method: Any,
    ref: str,
    results: Mapping[str, Mapping[str, Any]],
) -> bool:
    evidence_level = str(getattr(method, "after_cost_evidence", "NONE") or "NONE")
    if evidence_level == "NONE":
        return True
    if ref == "bundle:multi_sleeve_portfolio.execution_economics":
        return True
    payload = results.get(ref)
    tool = str((payload or {}).get("tool") or "")
    if evidence_level == "EXECUTABLE":
        return tool in {"QUOTE", "BROKER_FEASIBILITY"}
    return tool in {
        "HISTORICAL_BARS",
        "RUN_RESEARCH_SCRIPT",
        "QUANTCONNECT",
        "BROKER_FEASIBILITY",
    }


def _validate_sleeve_availability(
    sleeve: Any,
    *,
    sleeve_name: str,
    bundle: Any | None,
) -> str | None:
    if not bool(getattr(bundle, "multi_sleeve_v4_active", False)):
        return None
    portfolio = getattr(bundle, "multi_sleeve_portfolio", None)
    entry = (
        ((portfolio or {}).get("entry_eligibility") or {}).get(sleeve_name) or {}
        if isinstance(portfolio, Mapping)
        else {}
    )
    host_status = str(entry.get("status") or "")
    reason_codes = {str(code) for code in entry.get("reason_codes") or ()}
    availability = str(getattr(sleeve, "availability", "") or "")
    if host_status == "PASS" and availability != "AVAILABLE":
        return f"INFORMATION_SLEEVE_AVAILABILITY_UNSUPPORTED:{sleeve_name}"
    if availability == "CLOSED" and "FAMILY_SESSION_CLOSED" not in reason_codes:
        return f"INFORMATION_SLEEVE_AVAILABILITY_UNSUPPORTED:{sleeve_name}"
    return None


def _successful_evidence_ref(
    ref: str,
    results: Mapping[str, Mapping[str, Any]],
    bundle: Any | None,
) -> bool:
    if ref in _BUNDLE_EVIDENCE_REFS:
        return _bundle_evidence_ref_available(ref, bundle)
    result = results.get(ref)
    return result is not None and result.get("success") is True


def _bundle_evidence_ref_available(ref: str, bundle: Any | None) -> bool:
    if bundle is None or ref not in _BUNDLE_EVIDENCE_REFS:
        return False
    if ref == "bundle:multi_sleeve_portfolio.execution_economics":
        portfolio = getattr(bundle, "multi_sleeve_portfolio", None)
        return (
            isinstance(portfolio, Mapping)
            and isinstance(portfolio.get("execution_economics"), Mapping)
            and bool(portfolio.get("execution_economics"))
        )
    entry_prefix = "bundle:multi_sleeve_portfolio.entry_eligibility."
    if ref.startswith(entry_prefix):
        portfolio = getattr(bundle, "multi_sleeve_portfolio", None)
        sleeve_name = ref.removeprefix(entry_prefix)
        entry = (
            portfolio.get("entry_eligibility")
            if isinstance(portfolio, Mapping)
            else None
        )
        return (
            isinstance(entry, Mapping)
            and isinstance(entry.get(sleeve_name), Mapping)
            and bool(entry.get(sleeve_name))
        )
    attribute = ref.removeprefix("bundle:")
    return hasattr(bundle, attribute)


def _bundle_evidence_failure_codes(
    ref: str,
    bundle: Any | None,
    *,
    sleeve_name: str,
) -> set[str]:
    """Return only host-authored reason codes carried by a valid bundle ref."""

    codes: set[str] = set()
    entry_prefix = "bundle:multi_sleeve_portfolio.entry_eligibility."
    if ref.startswith(entry_prefix):
        portfolio = getattr(bundle, "multi_sleeve_portfolio", None)
        entry = (
            (portfolio.get("entry_eligibility") or {}).get(
                ref.removeprefix(entry_prefix)
            )
            if isinstance(portfolio, Mapping)
            else None
        )
        if isinstance(entry, Mapping):
            codes.update(str(code) for code in entry.get("reason_codes") or ())
        return codes
    if ref != "bundle:market_data_snapshot":
        return codes
    snapshot = getattr(bundle, "market_data_snapshot", None)
    if not isinstance(snapshot, Mapping):
        return codes
    codes.update(str(code) for code in snapshot.get("reason_codes") or ())
    sleeve_gate = (snapshot.get("sleeve_gate_status") or {}).get(sleeve_name)
    if isinstance(sleeve_gate, Mapping):
        codes.update(str(code) for code in sleeve_gate.get("reason_codes") or ())
    if sleeve_name == "REGULAR_SLEEVE":
        regular_gate = snapshot.get("regular_market_gate")
        if isinstance(regular_gate, Mapping):
            codes.update(
                str(code) for code in regular_gate.get("reason_codes") or ()
            )
    return codes
