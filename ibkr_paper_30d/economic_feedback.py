from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import re
from types import SimpleNamespace
from typing import Any, Mapping, Sequence

from .canonical import sha256_json
from .learning_contracts import (
    methodology_revision_binding_error,
    observed_method_artifacts,
    parse_method_definition,
    validate_methodology_revision,
)
from .research_telemetry import (
    SLEEVES, build_telemetry_summary_from_history, evidence_contract, evidence_sleeve, evidence_time,
    finite_decimal, script_stdout_status, usable_feasibility_evidence, usable_quote_evidence, usable_script_output,
)


POLICY_SCHEMA = "CODEX_ECONOMIC_FEEDBACK_POLICY_V1"
MINIMUM_CLOSED_TRADES_FOR_QUARANTINE = 5
NO_CANDIDATE_CYCLES_FOR_ADAPTATION = 6
_GLOBAL_MINIMUM_SYMBOLS = {"REGULAR_SLEEVE": 50, "CONTINUOUS_SLEEVE": 2}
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
    process_observation = process_observation if isinstance(process_observation, Mapping) else {}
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
            prior_information_obligations=_validated_information_obligations(process_observation),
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
    totals: dict[tuple[str, str], dict[str, Any]] = {}
    for raw in families if isinstance(families, list) else []:
        if not isinstance(raw, Mapping):
            continue
        sleeve = str(raw.get("capital_sleeve") or "").strip().upper()
        family = str(raw.get("method_family") or "").strip().upper()
        try:
            count = int(raw.get("closed_trade_count") or 0)
            expectancy = Decimal(str(raw.get("expectancy_usd")))
            net = Decimal(str(raw["net_pnl_usd"])) if raw.get("net_pnl_usd") is not None else expectancy * count
        except (InvalidOperation, TypeError, ValueError):
            continue
        if (
            sleeve not in {"REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"}
            or not family
            or count <= 0
            or not expectancy.is_finite()
            or not net.is_finite()
        ):
            continue
        identity = canonical_method_identity(family)
        if not identity:
            continue
        total = totals.setdefault((sleeve, identity), {"count": 0, "net": Decimal(0), "families": set()})
        total["count"] += count
        total["net"] += net
        total["families"].add(family)

    quarantined: list[dict[str, Any]] = []
    for (sleeve, identity), total in sorted(totals.items()):
        count = total["count"]
        if count < MINIMUM_CLOSED_TRADES_FOR_QUARANTINE or total["net"] >= 0:
            continue
        family = sorted(total["families"])[0] if len(total["families"]) == 1 else identity
        quarantined.append(
            {
                "capital_sleeve": sleeve,
                "method_family": family,
                "method_identity": identity,
                "closed_trade_count": count,
                "expectancy_usd": str(total["net"] / count),
                "evidence_source": "MODEL_FILL_IMPORTED",
            }
        )

    quarantined.sort(
        key=lambda item: (item["capital_sleeve"], item["method_family"])
    )
    per_sleeve = process_observation.get("consecutive_cycles_with_no_candidates_by_sleeve") if observation_valid else None
    scoped_counts = None
    if isinstance(per_sleeve, Mapping):
        scoped_counts = {}
        for name in SLEEVES:
            try:
                scoped_counts[name] = max(int(per_sleeve.get(name) or 0), 0)
            except (TypeError, ValueError):
                scoped_counts[name] = 0
    required_sleeves = [name for name in SLEEVES if scoped_counts is not None and scoped_counts[name] >= NO_CANDIDATE_CYCLES_FOR_ADAPTATION]
    return _policy(
        status="ACTIVE",
        adaptation_required=(
            bool(required_sleeves) if scoped_counts is not None else consecutive >= NO_CANDIDATE_CYCLES_FOR_ADAPTATION
        ),
        quarantined=tuple(quarantined),
        consecutive_no_candidate_cycles=consecutive,
        adaptation_required_sleeves=required_sleeves if scoped_counts is not None else None,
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
        downgraded_method_families: set[str] = set()
        normalized_methods: list[Any] = []
        for method in getattr(sleeve, "method_family_assessments", ()) or ():
            level = str(getattr(method, "after_cost_evidence", "NONE") or "NONE")
            refs = tuple(
                _canonical_evidence_ref(str(ref))
                for ref in getattr(method, "evidence_refs", ()) or ()
            )
            all_refs_valid = bool(refs) and all(
                ref not in ambiguous
                and _method_evidence_ref_valid(
                    ref,
                    results,
                    bundle,
                    sleeve=sleeve,
                )
                for ref in refs
            )
            supported = any(
                _method_evidence_ref_supports_level(
                    method,
                    ref,
                    results,
                    bundle,
                    sleeve=sleeve,
                )
                for ref in refs
            )
            if level != "NONE" and all_refs_valid and not supported:
                method = method.model_copy(update={"after_cost_evidence": "NONE"})
                downgraded_method_families.add(
                    canonical_method_identity(
                        str(getattr(method, "method_family", "") or "")
                    )
                )
                sleeve_changed = True
            normalized_methods.append(method)
        normalized_candidates: list[Any] = []
        for candidate in (
            getattr(sleeve, "strongest_alternatives_examined", ()) or ()
        ):
            refs = tuple(
                _canonical_evidence_ref(str(ref))
                for ref in getattr(candidate, "evidence_refs", ()) or ()
            )
            family = canonical_method_identity(
                str(getattr(candidate, "method_family", "") or "")
            )
            relevant = any(
                ref not in ambiguous
                and _candidate_evidence_ref_relevant(
                    candidate,
                    ref,
                    results,
                    bundle,
                    sleeve=sleeve,
                )
                for ref in refs
            )
            if _candidate_has_economic_claim(candidate) and (
                not refs or (family in downgraded_method_families and not relevant)
            ):
                candidate = candidate.model_copy(
                    update={
                        "gross_expected_value": None,
                        "estimated_total_costs": None,
                        "net_expected_value": None,
                        "expected_move_pct": None,
                        "break_even_move_pct": None,
                        "expected_move_to_break_even_ratio": None,
                        "after_cost_rationale": None,
                        "estimate_basis": (
                            "Host removed unsupported economic estimates; no current "
                            "relevant evidence established them."
                        ),
                    }
                )
                sleeve_changed = True
            normalized_candidates.append(candidate)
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
                    "strongest_alternatives_examined": normalized_candidates,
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


def proposal_method_version_error(proposal: Any, definitions: Any) -> str | None:
    version = getattr(proposal, "method_version_sha256", None)
    if version is None:
        return None
    raw_definition = definitions.get(version) if isinstance(definitions, Mapping) else None
    try:
        definition = parse_method_definition(raw_definition)
    except (TypeError, ValueError):
        return "ECONOMIC_FEEDBACK_METHOD_VERSION_UNVERIFIED"
    if sha256_json(definition) != version:
        return "ECONOMIC_FEEDBACK_METHOD_VERSION_UNVERIFIED"
    if (
        definition["capital_sleeve"] != _enum_value(getattr(proposal, "capital_sleeve", None))
        or canonical_method_identity(definition["method_family"])
        != canonical_method_identity(getattr(proposal, "method_family", "") or "")
    ):
        return "ECONOMIC_FEEDBACK_METHOD_VERSION_SCOPE_MISMATCH"
    return None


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
            required_sleeves = policy.get("adaptation_required_sleeves")
            if isinstance(required_sleeves, list) and _enum_value(getattr(sleeve, "capital_sleeve", None)) not in required_sleeves:
                continue
            if str(getattr(sleeve, "availability", "")) != "AVAILABLE":
                continue
            assessment = str(getattr(sleeve, "methodology_assessment", ""))
            change = str(getattr(sleeve, "methodology_change", "") or "").strip()
            if assessment != "ADAPT" or not change:
                missing.append(_enum_value(getattr(sleeve, "capital_sleeve", None)))
        if missing:
            return "ECONOMIC_FEEDBACK_ADAPTATION_REQUIRED:" + ",".join(missing)
        for sleeve in sleeves:
            sleeve_name = _enum_value(getattr(sleeve, "capital_sleeve", None))
            if str(getattr(sleeve, "availability", "")) != "AVAILABLE":
                continue
            if isinstance(required_sleeves, list) and sleeve_name not in required_sleeves:
                continue
            revision = getattr(sleeve, "methodology_revision", None)
            revision_error = validate_methodology_revision(
                revision, history=history, definitions=policy.get("method_definitions"),
            )
            if revision_error is not None:
                return revision_error
            revision_data = revision.model_dump(mode="json") if hasattr(revision, "model_dump") else revision
            definition = next(item["definition"] for item in observed_method_artifacts(history)
                              if item["definition_sha256"] == revision_data["definition_sha256"])
            if definition["capital_sleeve"] != sleeve_name:
                return "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_SCOPE_MISMATCH"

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

    if decision != "PROPOSE_TRADE":
        return None
    proposal = getattr(turn, "proposal", None)
    if proposal is None:
        return None
    version_error = proposal_method_version_error(proposal, policy.get("method_definitions"))
    if version_error:
        return version_error
    if not policy_active:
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
    adaptation_required_sleeves: list[str] | None = None,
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
        **({"adaptation_required_sleeves": adaptation_required_sleeves} if adaptation_required_sleeves is not None else {}),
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


def normalize_no_trade_gap_evidence(
    turn: Any, *, history: Sequence[Mapping[str, Any]], bundle: Any,
    policy: Mapping[str, Any] | None = None,
) -> Any:
    """Bind closed-session facts and retain the meaning of open evidence gaps."""
    accountability = getattr(turn, "economic_accountability", None)
    if _enum_value(getattr(turn, "decision", None)) != "NO_TRADE" or accountability is None:
        return turn
    results, ambiguous = _research_result_index(history)
    prior_sleeves = ((policy or {}).get("prior_information_obligations") or {}).get("sleeves") or {}
    session_aliases = {
        "MARKET_SESSION_CLOSED", "MARKET_SESSION_NOT_REGULAR", "MARKET_SESSION_AFTER_HOURS",
    }
    if getattr(bundle, "market_session_state", None) == "PREMARKET":
        session_aliases.add("MARKET_SESSION_PREMARKET")
    sleeves = []
    for sleeve in accountability.sleeves:
        name = _enum_value(sleeve.capital_sleeve)
        prior_gaps = {
            item["gap_id"]: item
            for item in (prior_sleeves.get(name) or {}).get("unresolved_gaps", ())
            if isinstance(item, Mapping) and item.get("gap_id")
        }
        entry_ref = f"bundle:multi_sleeve_portfolio.entry_eligibility.{name}"
        closure = _bundle_evidence_failure_codes(entry_ref, bundle, sleeve_name=name)
        sources = list(sleeve.primary_sources_used)
        gaps = []
        for gap in sleeve.information_gaps:
            if gap.classification != "TEMPORARILY_UNAVAILABLE":
                gaps.append(gap)
                continue
            prior = prior_gaps.get(gap.gap_id)
            if (
                prior is not None
                and prior.get("classification") == gap.classification
                and not _gap_tools(prior).issubset(_gap_tools(gap))
            ):
                # Carry forward the original requirements, never mark the gap resolved.
                definition_fields = (
                    "required_information", "instrument_scope", "timeframe", "history_depth",
                    "resolution", "freshness_requirement", "expected_source",
                )
                gap = gap.model_copy(update={
                    key: prior[key] for key in definition_fields
                    if isinstance(prior.get(key), str) and prior[key].strip()
                })
            refs = gap.acquisition_attempt_refs
            if (
                sleeve.availability == "CLOSED"
                and sleeve.decision_scope == "SESSION_UNAVAILABLE"
                and "FAMILY_SESSION_CLOSED" in closure
                and refs == ["bundle:market_data_snapshot"]
                and set(gap.observed_failure_codes) <= closure | session_aliases
            ):
                gap = gap.model_copy(update={
                    "acquisition_attempt_refs": [entry_ref],
                    "observed_failure_codes": sorted(closure),
                })
                sources = list(dict.fromkeys([*sources, entry_ref]))
            elif sleeve.availability == "AVAILABLE" and len(refs) > 1:
                # A current matching acquisition must survive. Unknown and failed
                # evidence remains visible to the strict validator.
                matching = {
                    ref for ref in refs
                    if _canonical_evidence_ref(ref) not in ambiguous
                    and _gap_evidence_matches(
                        gap, ref, results, history, bundle, resolving=False, sleeve_name=name
                    )
                }
                if matching:
                    retained = [
                        ref for ref in refs if ref in matching or ref not in sources
                        or not _is_gap_context_ref(
                            _canonical_evidence_ref(ref), gap, results, ambiguous, bundle, name
                        )
                    ]
                    if retained != refs:
                        gap = gap.model_copy(update={"acquisition_attempt_refs": retained})
            gaps.append(gap)
        if gaps != sleeve.information_gaps or sources != sleeve.primary_sources_used:
            sleeve = sleeve.model_copy(update={
                "information_gaps": gaps, "primary_sources_used": sources,
            })
        sleeves.append(sleeve)
    if sleeves == accountability.sleeves:
        return turn
    return turn.model_copy(update={
        "economic_accountability": accountability.model_copy(update={"sleeves": sleeves}),
        "reason_codes": list(dict.fromkeys([
            *turn.reason_codes, "HOST_NORMALIZED_NO_TRADE_GAP_EVIDENCE",
        ])),
    })


def _is_gap_context_ref(
    ref: str, gap: Any, results: Mapping[str, Mapping[str, Any]], ambiguous: set[str],
    bundle: Any, sleeve_name: str,
) -> bool:
    if ref == "bundle:multi_sleeve_portfolio.execution_economics":
        return _bundle_evidence_ref_available(ref, bundle)
    result = results.get(ref, {})
    return (
        ref not in ambiguous
        and result.get("success") is True
        and result.get("tool") == "NEWS_SEARCH"
        and _evidence_matches_sleeve_and_symbols(
            result, expected_sleeve=sleeve_name, expected_symbols=_gap_scope_symbols(gap),
            bundle=bundle,
        )
    )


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
        prior_sleeve = (prior_information_obligations.get("sleeves") or {}).get(sleeve_name) or {}
        prior_gaps = {str(gap.get("gap_id") or ""): gap for gap in prior_sleeve.get("unresolved_gaps", ())
                      if isinstance(gap, Mapping)}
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
                    or not _method_evidence_ref_valid(
                        evidence_ref,
                        results,
                        bundle,
                        sleeve=sleeve,
                    )
                ):
                    return (
                        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                        f"{sleeve_name}:{ref}"
                    )
            if not any(
                _method_evidence_ref_supports_level(
                    method,
                    _canonical_evidence_ref(str(ref)),
                    results,
                    bundle,
                    sleeve=sleeve,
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
            candidate_refs = tuple(
                getattr(candidate, "evidence_refs", ()) or ()
            )
            if _candidate_has_economic_claim(candidate) and not candidate_refs:
                return (
                    "INFORMATION_QUALITY_CANDIDATE_EVIDENCE_REQUIRED:"
                    f"{sleeve_name}:{getattr(candidate, 'symbol', '')}"
                )
            relevant_candidate_ref = False
            for ref in candidate_refs:
                canonical_ref = _canonical_evidence_ref(str(ref))
                if not _successful_evidence_ref(
                    canonical_ref, results, bundle
                ):
                    return (
                        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                        f"{sleeve_name}:{ref}"
                    )
                relevant_candidate_ref = relevant_candidate_ref or (
                    _candidate_evidence_ref_relevant(
                        candidate,
                        canonical_ref,
                        results,
                        bundle,
                        sleeve=sleeve,
                    )
                )
            if (
                _candidate_has_economic_claim(candidate)
                and not relevant_candidate_ref
            ):
                return (
                    "INFORMATION_QUALITY_CANDIDATE_EVIDENCE_IRRELEVANT:"
                    f"{sleeve_name}:{getattr(candidate, 'symbol', '')}"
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
            minimum_symbols = _GLOBAL_MINIMUM_SYMBOLS.get(sleeve_name, 2)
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
            prior_gap = prior_gaps.get(gap_id)
            if prior_gap is not None and _gap_tools(prior_gap) and not _gap_tools(prior_gap).issubset(_gap_tools(gap)):
                return f"INFORMATION_GAP_DEFINITION_CHANGED:{sleeve_name}:{gap_id}"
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
            optional_failure_details: set[str] = set()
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
                redundant = _redundant_script_failure_details(payload)
                observed_failure_codes.update(outcome_codes - redundant)
                optional_failure_details.update(redundant)
            declared = _canonical_gap_codes(declared_failure_codes)
            required = _canonical_gap_codes(observed_failure_codes)
            supported = _canonical_gap_codes(observed_failure_codes | optional_failure_details)
            if not required <= declared <= supported:
                ref = str(attempts[0]) if attempts else gap_id
                return (
                    "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                    f"{sleeve_name}:{ref}"
                )
            if classification == "OWNER_OR_PROVIDER_REQUIRED" and not observed_failure_codes:
                return f"INFORMATION_GAP_OWNER_FAILURE_REQUIRED:{sleeve_name}:{gap_id}"
            for ref in attempts:
                if not _gap_evidence_matches(prior_gap or gap, str(ref), results, history, bundle, resolving=False, sleeve_name=sleeve_name):
                    return f"INFORMATION_GAP_EVIDENCE_UNRELATED:{sleeve_name}:{ref}"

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
            requirements = [prior_gaps[gap_id]] if gap_id in prior_gaps else []
            if not requirements:
                requirements = [gap for gap in getattr(sleeve, "information_gaps", ())
                                if getattr(gap, "gap_id", None) == gap_id]
            refs = tuple(getattr(resolution, "resolution_evidence_refs", ()) or ())
            complete = bool(requirements) and _gap_resolution_supported(requirements[0], refs, results, history, bundle)
            if not complete:
                return f"INFORMATION_GAP_RESOLUTION_UNSUPPORTED:{sleeve_name}:{gap_id}"
        if sleeve.carries_closed_regular_obligations:
            expected_ids = closed_regular_obligation_ids(bundle, prior_information_obligations)
            if tuple(item.gap_id for item in sleeve.deferred_information_gaps) != expected_ids:
                return f"INFORMATION_GAP_DEFERRAL_UNSUPPORTED:{sleeve_name}:session"
            continue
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
                        "instrument_scope",
                        "timeframe",
                        "history_depth",
                        "resolution",
                        "freshness_requirement",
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


def closed_regular_obligation_ids(bundle: Any, obligations: Mapping[str, Any]) -> tuple[str, ...]:
    """Only a reconciled, flat, closed regular session can carry verified open IDs."""
    if (
        not getattr(bundle, "multi_sleeve_v4_active", False)
        or bundle.market_session_state not in {"AFTER_HOURS", "CLOSED", "PREMARKET"}
        or bundle.positions_snapshot or bundle.open_orders_snapshot
        or bundle.physical_canary_directive is not None
        or bundle.kill_switch_state != "KILL_SWITCH_CLEAR"
        or bundle.reconciliation_receipt.get("status") != "PASS"
        or obligations.get("schema") != "INFORMATION_QUALITY_OBLIGATIONS_V1"
        or obligations.get("source") != "HASH_VERIFIED_ACCEPTED_FINAL_OUTCOMES"
    ):
        return ()
    gates = bundle.multi_sleeve_portfolio.get("entry_eligibility") or {}
    regular = gates.get("REGULAR_SLEEVE") or {}
    if (
        regular.get("status") != "BLOCK"
        or regular.get("reason_codes") != ["FAMILY_SESSION_CLOSED"]
        or (gates.get("CONTINUOUS_SLEEVE") or {}).get("status") != "PASS"
    ):
        return ()
    gaps = ((obligations.get("sleeves") or {}).get("REGULAR_SLEEVE") or {}).get("unresolved_gaps") or ()
    ids = []
    for gap in gaps:
        if not isinstance(gap, Mapping):
            return ()
        gap_id = gap.get("gap_id")
        if (not isinstance(gap_id, str) or not gap_id.strip() or len(gap_id) > 128
                or not all(gap.get(key) for key in ("required_information", "expected_source", "retry_trigger"))):
            return ()
        ids.append(gap_id)
    return tuple(ids) if len(set(ids)) == len(ids) else ()


def _validate_prior_information_followup(
    sleeve: Any,
    *,
    sleeve_name: str,
    prior_information_obligations: Mapping[str, Any],
) -> str | None:
    available = str(getattr(sleeve, "availability", "")) == "AVAILABLE"
    prior_sleeves = prior_information_obligations.get("sleeves") or {}
    prior = prior_sleeves.get(sleeve_name) if isinstance(prior_sleeves, Mapping) else None
    prior_gaps = {
        str(gap.get("gap_id") or ""): gap
        for gap in (prior.get("unresolved_gaps") or ()) if isinstance(gap, Mapping)
    } if isinstance(prior, Mapping) else {}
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
    deferred_ids: set[str] = set()
    for item in getattr(sleeve, "deferred_information_gaps", ()) or ():
        gap_id = item.gap_id
        prior_gap = prior_gaps.get(gap_id)
        if (
            not available
            or prior_gap is None
            or prior_gap.get("classification") != "TEMPORARILY_UNAVAILABLE"
            or not str(prior_gap.get("retry_trigger") or "").strip()
            or gap_id in current_gaps
            or gap_id in resolved_gap_ids
            or gap_id in deferred_ids
        ):
            return f"INFORMATION_GAP_DEFERRAL_UNSUPPORTED:{sleeve_name}:{gap_id}"
        deferred_ids.add(gap_id)
    if not available:
        return None
    for gap_id, raw_gap in prior_gaps.items():
        if gap_id in resolved_gap_ids or gap_id in deferred_ids:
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


def paper_evidence_catalog(
    history: Sequence[Mapping[str, Any]],
    bundle: Any,
    policy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Expose citation limits using the same facts checked by the host."""
    indexed, ambiguous = _research_result_index(history)
    results = []
    for ref, payload in indexed.items():
        data = payload.get("data")
        data = data if isinstance(data, Mapping) else {}
        tool = str(payload.get("tool") or "")
        if ref in ambiguous:
            citation = "AMBIGUOUS_DO_NOT_CITE"
        elif payload.get("success") is not True:
            citation = "ACQUISITION_ATTEMPT_ONLY"
        elif tool == "QUOTE":
            citation = ("EXECUTABLE_IF_RELEVANT" if usable_quote_evidence(
                data, reference_time=getattr(bundle, "utc_timestamp", None),
            ) else "INDICATIVE_ONLY")
        elif tool == "BROKER_FEASIBILITY":
            citation = ("EXECUTABLE_IF_RELEVANT" if usable_feasibility_evidence(data)
                        else "INDICATIVE_ONLY")
        elif tool in {"HISTORICAL_BARS", "RUN_RESEARCH_SCRIPT", "QUANTCONNECT"}:
            citation = "MODELED_IF_RELEVANT"
        else:
            citation = "REFERENCE_IF_RELEVANT"
        results.append({
            "ref": ref,
            "tool": tool,
            "citation": citation,
            "capital_sleeve": evidence_sleeve(data, bundle=bundle),
            "symbols": sorted(_research_evidence_symbols(data)),
            "failure_codes": sorted(_research_result_gap_codes(payload)),
        })

    policy = policy if isinstance(policy, Mapping) else {}
    verified_revisions = []
    for item in observed_method_artifacts(history):
        definition = item["definition"]
        if definition["parent_version_sha256"] is None:
            continue
        revision = {
            "method_id": definition["method_id"],
            "version": definition["version"],
            "definition_sha256": item["definition_sha256"],
            "parent_version_sha256": definition["parent_version_sha256"],
            "artifact_path": item["path"],
            "artifact_sha256": item["artifact_sha256"],
        }
        if methodology_revision_binding_error(
            revision, history=history, definitions=policy.get("method_definitions"),
        ) is None:
            verified_revisions.append({
                "capital_sleeve": definition["capital_sleeve"],
                "binding": revision,
            })

    return {
        "results": results,
        "available_bundle_refs": sorted(
            ref for ref in _BUNDLE_EVIDENCE_REFS if _bundle_evidence_ref_available(ref, bundle)
        ),
        "verified_methodology_revisions": verified_revisions,
    }


def canary_assessment_contract(
    history: Sequence[Mapping[str, Any]], bundle: Any, policy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Project legal citations and scope prerequisites before the model authors its assessments."""
    indexed, ambiguous = _research_result_index(history)
    bundle_refs = {ref for ref in _BUNDLE_EVIDENCE_REFS if _bundle_evidence_ref_available(ref, bundle)}
    # Reserved namespaces cannot serve as unambiguous raw request ids.
    results = {ref: row for ref, row in sorted(indexed.items())
               if ref not in ambiguous and ref not in _BUNDLE_EVIDENCE_REFS and _canonical_evidence_ref(ref) == ref}
    refs = sorted((bundle_refs | results.keys()) - ambiguous)
    successes = [ref for ref in refs if _successful_evidence_ref(ref, results, bundle)]
    summary = build_telemetry_summary_from_history(list(history))
    host_symbols = {str(s).strip().upper() for s in summary.get("symbols_examined", ()) if str(s).strip()}
    entries = (getattr(bundle, "multi_sleeve_portfolio", None) or {}).get("entry_eligibility") or {}
    obligations = ((policy or {}).get("prior_information_obligations") or {}).get("sleeves") or {}
    sleeves = {}
    for name in SLEEVES:
        methods, candidates = {}, {}
        sleeve_symbols = set()
        cost_refs = set()
        cost_symbols = set()
        cost_contracts = set()
        for ref in successes:
            row = results.get(ref, {})
            data = row.get("data")
            data = data if isinstance(data, Mapping) else {}
            scoped_symbols = _scoped_evidence_symbols(row, name, bundle) - {""}
            # Attribute scanner constituents separately, including mixed-family scans.
            contract = evidence_contract(data)
            observed_symbol = str(contract.get("symbol") or "").strip().upper()
            if row.get("tool") == "MARKET_SCANNER":
                for hit in data.get("results") or ():
                    if isinstance(hit, Mapping) and evidence_sleeve(hit, bundle=bundle) == name:
                        sleeve_symbols.add(str(evidence_contract(hit).get("symbol") or "").strip().upper())
            elif observed_symbol in scoped_symbols:
                sleeve_symbols.add(observed_symbol)
            for symbol in sorted(scoped_symbols):
                candidates.setdefault(symbol, []).append(ref)
            market = row.get("tool") in {"QUOTE", "BROKER_FEASIBILITY"}
            symbol = str(evidence_contract(data).get("symbol") or "").upper() if market else None
            declared = [symbol] if market else sorted(scoped_symbols)
            sleeve = SimpleNamespace(capital_sleeve=name, symbols_examined=declared)
            if not _method_evidence_ref_valid(ref, results, bundle, sleeve=sleeve):
                continue
            levels = [level for level in ("NONE", "MODELED", "EXECUTABLE")
                      if _method_evidence_ref_supports_level(SimpleNamespace(after_cost_evidence=level),
                                                             ref, results, bundle, sleeve=sleeve)]
            method = {"after_cost_levels": levels}
            if symbol:
                method["symbol_if_examined"] = symbol
            if not market and ref in results and "MODELED" in levels:
                method["modeled_requires_any_symbol"] = declared
            methods[ref] = method
            if (ref in results and observed_symbol in scoped_symbols and observed_symbol in host_symbols
                    and {"MODELED", "EXECUTABLE"}.intersection(levels)):
                cost_refs.add(ref)
                cost_symbols.add(observed_symbol)
                cost_contracts.add(str(contract.get("conId") or contract.get("con_id") or observed_symbol))

        sleeve_symbols.intersection_update(host_symbols)
        scopes = ["METHOD_FAMILY_ONLY", "INCOMPLETE_SEARCH"]
        if (entries.get(name) or {}).get("status") != "PASS":
            scopes.append("SESSION_UNAVAILABLE")
        minimum = _GLOBAL_MINIMUM_SYMBOLS[name]
        if len(sleeve_symbols) >= minimum and len(cost_symbols) >= 2 and len(cost_contracts) >= 2:
            scopes.append("GLOBAL_OPPORTUNITY_SET")

        attempts = {}
        for ref in refs:
            row = results.get(ref, {})
            codes = (_research_result_gap_codes(row) if row
                     else _bundle_evidence_failure_codes(ref, bundle, sleeve_name=name))
            if ref in results and row.get("success") is not True and not codes:
                continue
            optional = _redundant_script_failure_details(row)
            attempts[ref] = {"required": sorted(_canonical_gap_codes(codes - optional)),
                             "optional": sorted(optional)}
        gaps = {}
        for gap in (obligations.get(name) or {}).get("unresolved_gaps", ()):
            if not isinstance(gap, Mapping) or not gap.get("gap_id"):
                continue
            components = [ref for ref in successes
                          if _gap_evidence_matches(gap, ref, results, history, bundle, resolving=True)]
            eligible = [ref for ref in attempts if _gap_evidence_matches(
                gap, ref, results, history, bundle, resolving=False, sleeve_name=name)]
            fields = {key: gap[key] for key in (
                "gap_id", "classification", "required_information", "instrument_scope", "timeframe",
                "history_depth", "resolution", "freshness_requirement", "expected_source", "retry_trigger",
            ) if isinstance(gap.get(key), str) and gap[key].strip()}
            if gap.get("impact"):
                fields["decision_impact"] = gap["impact"]
            entry_ref = f"bundle:multi_sleeve_portfolio.entry_eligibility.{name}"
            entry_status = (entries.get(name) or {}).get("status")
            trigger = fields.get("retry_trigger", "")
            fired = entry_status == "PASS" and bool(re.match(rf"^{name}\s+changes?\s+to\s+PASS\b", trigger.strip(), re.I))
            entry_evidence = None
            if entry_ref in attempts and (
                entry_ref in eligible or "entry eligibility" in str(gap.get("expected_source") or "").lower()
            ):
                entry_evidence = {"ref": entry_ref, "status": entry_status, "acquisition_attempt_eligible": entry_ref in eligible}
            gaps[gap["gap_id"]] = {
                "carry_forward_fields": fields,
                "required_tool_groups": [sorted(group) for group in _gap_tool_groups(gap)],
                "retry_trigger_fired": fired,
                "deferral_eligible": (not fired and entry_status == "PASS" and gap.get("classification") == "TEMPORARILY_UNAVAILABLE"
                                      and bool(trigger.strip())),
                "entry_evidence": entry_evidence,
                "acquisition_attempt_refs": eligible,
                "resolution_component_refs": components,
                "complete_resolution_possible": _gap_resolution_supported(gap, components, results, history, bundle),
            }
        sleeves[name] = {
            "entry_status": (entries.get(name) or {}).get("status"),
            "conditional_decision_scopes": scopes, "global_minimum_declared_symbols": minimum,
            "sleeve_symbols_examined": sorted(sleeve_symbols),
            "global_cost_support_refs": sorted(cost_refs), "global_cost_support_symbols": sorted(cost_symbols),
            "method_refs": methods, "candidate_support_refs_by_symbol": candidates,
            "attempt_codes": attempts, "prior_gaps": gaps,
        }
    return {
        "schema": "CANARY_ASSESSMENT_CONTRACT_V1", "sleeves": sleeves,
        "host_symbols_examined": sorted(host_symbols), "candidate_context_refs": successes,
        "rules": {
            "scope": "INCOMPLETE_SEARCH requires a nonempty information_gaps list. SESSION_UNAVAILABLE requires "
                     "an unavailable sleeve and an exact gap. CLOSED requires FAMILY_SESSION_CLOSED. DOMINATES requires GLOBAL_OPPORTUNITY_SET.",
            "global": "Canary requires its sleeve minimum in sleeve_symbols_examined and cost-aware research on at least two distinct symbols and contracts. host_symbols_examined is cycle-wide. Declare only symbols actually assessed for this sleeve. "
                      "Show at least two distinct canonical cost-aware method families. Every method needs a non-bundle "
                      "ref and their union must have at least as many distinct non-bundle refs as method rows.",
            "method": "Every evidence_ref must appear in method_refs and meet symbol_if_examined when declaring symbols. "
                      "At least one ref must support the method's after_cost_evidence level, including any modeled_requires_any_symbol.",
            "candidate": "Use successful candidate_context_refs. Economic claims require at least one candidate_support_ref "
                         "for the exact symbol and sleeve. Relevance alone does not establish executable prices.",
            "gap": "Carry the ledger definition and expected_source from carry_forward_fields. Author the current "
                   "unresolved_consequence. Only acquisition_attempt_refs for this gap are admissible. A passing "
                   "entry prerequisite alone supplies neither a failed attempt nor resolution. Deferral requires "
                   "a truthful current reason. Deferred IDs alone do not satisfy INCOMPLETE_SEARCH. Combine all required outcome codes, plus only observed "
                   "optional details, using the host's timeout aliases. Resolution needs successful matching components "
                   "covering every required tool group and instrument. A component alone may leave the gap open.",
        },
    }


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
    if script_stdout_status(data) == "NO_DATA":
        return {"RUN_RESEARCH_SCRIPT_STATUS_NO_DATA"}
    return set()


def _redundant_script_failure_details(payload: Mapping[str, Any]) -> set[str]:
    data = payload.get("data")
    if (
        payload.get("success") is not False
        or payload.get("tool") != "RUN_RESEARCH_SCRIPT"
        or not isinstance(data, Mapping)
        or data.get("schema") != "AUTONOMY_WORKSPACE_SCRIPT_RUN_V1"
        or not any(
            isinstance(data.get(key), str) and data[key].strip() not in {"", "run_failed"}
            for key in ("failure_reason", "error_type")
        )
    ):
        return set()
    details = set()
    if type(data.get("returncode")) is int and data["returncode"] != 0:
        details.add(f"returncode:{data['returncode']}")
    if data.get("error") == "run_failed" or payload.get("error") == "run_failed":
        details.add("run_failed")
    return details


def _canonical_gap_codes(codes: set[str]) -> set[str]:
    """Collapse redundant transport details without accepting invented outcomes."""

    normalized = {
        "returncode:124"
        if str(code).strip().upper() == "RETURN_CODE_124"
        else str(code).strip()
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


def _gap_value(gap: Any, key: str) -> Any:
    return gap.get(key) if isinstance(gap, Mapping) else getattr(gap, key, None)


def _gap_tool_groups(gap: Any) -> tuple[frozenset[str], ...]:
    """Each recognized component is required; tools within one group are alternatives."""
    need = " ".join(str(_gap_value(gap, key) or "") for key in (
        "required_information", "history_depth", "resolution",
    )).lower()
    patterns = (
        (r"option.?chain|\bchain\b", {"OPTION_CHAIN"}),
        (r"historical|history|\bbars\b|ohlc|\d+\s*(?:trading|calendar)\s+days", {"HISTORICAL_BARS"}),
        (r"\bquotes?\b|\bbid\b|\bask\b|\bspread\b", {"QUOTE"}),
        (r"feasibility|what.?if|commission|margin", {"BROKER_FEASIBILITY"}),
        (r"news|headline|article", {"NEWS_SEARCH"}),
        (r"backtest|research script|simulation", {"RUN_RESEARCH_SCRIPT", "QUANTCONNECT"}),
        (r"\bpositions?\b", {"POSITIONS"}),
        (r"open orders?", {"OPEN_ORDERS"}),
        (r"account|buying power|cash balance", {"ACCOUNT_STATE"}),
    )
    return tuple(frozenset(tools) for pattern, tools in patterns if re.search(pattern, need))


def _gap_tools(gap: Any) -> set[str]:
    return set().union(*_gap_tool_groups(gap))


def _gap_resolution_supported(
    gap: Any, refs: Sequence[str], results: Mapping[str, Mapping[str, Any]],
    history: Sequence[Mapping[str, Any]], bundle: Any | None,
) -> bool:
    groups = _gap_tool_groups(gap)
    if not refs or not groups or not all(
        _gap_evidence_matches(gap, str(ref), results, history, bundle, resolving=True) for ref in refs
    ):
        return False
    snapshot_tools = {
        "bundle:positions_snapshot": "POSITIONS", "bundle:open_orders_snapshot": "OPEN_ORDERS",
        "bundle:broker_account_snapshot": "ACCOUNT_STATE",
    }
    observations = []
    for ref in refs:
        original_ref = str(ref)
        evidence_ref = _canonical_evidence_ref(original_ref)
        payload = results.get(evidence_ref) or {}
        observations.append(
            (
                snapshot_tools.get(original_ref)
                or snapshot_tools.get(evidence_ref)
                or str(payload.get("tool") or ""),
                str(
                    evidence_contract(payload.get("data") or {}).get("symbol")
                    or ""
                ).upper(),
            )
        )
    for group in groups:
        relevant = [(tool, symbol) for tool, symbol in observations if tool in group]
        if not relevant:
            return False
        if group & {"QUOTE", "OPTION_CHAIN", "HISTORICAL_BARS"}:
            if not _gap_scope_symbols(gap).issubset({symbol for _, symbol in relevant}):
                return False
    return True


def _gap_scope_symbols(gap: Any) -> set[str]:
    scope = str(_gap_value(gap, "instrument_scope") or "")
    scope = re.sub(r"\bU\.S\.(?=\W|$)", "", scope)
    return set(re.findall(r"\b[A-Z][A-Z0-9.\-]{0,11}\b", scope)) - {
        "PAXOS",
        "IBKR", "PAPER", "LIVE", "USD", "ETF", "ETFS", "STK", "OPT", "BAG", "FUT", "FOP", "CRYPTO", "FX", "US", "USA",
    }


def _evidence_request_context(ref: str, history: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
    for event in history:
        payload = event.get("payload")
        if event.get("type") == "source_provenance" and isinstance(payload, Mapping) and payload.get("request_id") == ref:
            return payload
    for event in history:
        payload = event.get("payload") or {}
        if event.get("type") != "model_turn" or not isinstance(payload, Mapping):
            continue
        for request in payload.get("research_requests", ()) or ():
            if isinstance(request, Mapping) and request.get("request_id") == ref:
                query = request.get("arguments")
                return {"query": query if isinstance(query, Mapping) else {}}
    return {}


def _required_workspace_paths(gap: Any) -> set[str]:
    text = " ".join(str(_gap_value(gap, key) or "") for key in ("required_information", "expected_source"))
    return {path.rstrip(".") for path in re.findall(r"(?:tools|datasets|research|memory|experiments)/[\w./-]+", text)}


def _workspace_acquisition_matches(
    gap: Any, result: Mapping[str, Any], context: Mapping[str, Any],
) -> bool:
    need = str(_gap_value(gap, "required_information") or "")
    source = str(_gap_value(gap, "expected_source") or "")
    if not re.search(r"workspace|registered artifact", f"{need} {source}", re.I):
        return False
    data = result.get("data") or {}
    named_paths = _required_workspace_paths(gap)
    if result.get("success") is not True:
        query = context.get("query") or {}
        return (context.get("tool") == "WORKSPACE" and isinstance(query, Mapping)
                and data.get("operation") in {"read", "read_version"}
                and isinstance(query.get("path"), str) and query["path"] in named_paths)
    paths = [str(data["path"])] if data.get("path") and "content" in data else []
    paths.extend(str(item["path"]) for item in data.get("artifacts") or ()
                 if isinstance(item, Mapping) and item.get("path"))
    if named_paths:
        return any(path in paths for path in named_paths)
    symbols = _gap_scope_symbols(gap)
    if symbols:
        return any(re.search(rf"(?<![A-Z0-9]){re.escape(symbol)}(?![A-Z0-9])", path.upper())
                   for symbol in symbols for path in paths)
    return bool(paths) or ("artifacts" in data and bool(re.search(r"inventory|listing|list of", need, re.I)))


def _gap_evidence_matches(
    gap: Any, ref: str, results: Mapping[str, Mapping[str, Any]],
    history: Sequence[Mapping[str, Any]], bundle: Any | None, *, resolving: bool, sleeve_name: str = "",
) -> bool:
    ref = _canonical_evidence_ref(ref)
    tools = _gap_tools(gap)
    if ref in _BUNDLE_EVIDENCE_REFS:
        required_snapshot = {
            "POSITIONS": "bundle:positions_snapshot", "OPEN_ORDERS": "bundle:open_orders_snapshot",
            "ACCOUNT_STATE": "bundle:broker_account_snapshot",
        }
        if not _bundle_evidence_ref_available(ref, bundle):
            return False
        if any(required_snapshot.get(tool) == ref for tool in tools):
            return True
        # Gate snapshots can prove why an acquisition could not proceed, but
        # never resolve the underlying information gap.
        if resolving or not tools.intersection({"OPTION_CHAIN", "QUOTE", "HISTORICAL_BARS", "BROKER_FEASIBILITY"}):
            return False
        if ref not in {"bundle:market_data_snapshot", f"bundle:multi_sleeve_portfolio.entry_eligibility.{sleeve_name}"}:
            return False
        return bool(_bundle_evidence_failure_codes(ref, bundle, sleeve_name=sleeve_name))
    result = results.get(ref)
    if result is None:
        return False
    tool = str(result.get("tool") or "")
    data = result.get("data") or {}
    if not isinstance(data, Mapping):
        return False
    context = _evidence_request_context(ref, history)
    query = context.get("query") or {}
    query = query if isinstance(query, Mapping) else {}
    if not resolving and tool == "WORKSPACE":
        return _workspace_acquisition_matches(gap, result, context)
    if tool == "RUN_RESEARCH_SCRIPT":
        required_scripts = {path for path in _required_workspace_paths(gap)
                            if path.startswith("tools/") and path.endswith(".py")}
        path = data.get("script_path")
        if path is None and context.get("tool") == tool:
            path = query.get("path") or query.get("script_path") or query.get("script")
        if required_scripts and (not isinstance(path, str) or path not in required_scripts):
            return False
    if tools and tool not in tools:
        return False
    if resolving and not tools:
        return False
    source = str(_gap_value(gap, "expected_source") or "").upper()
    if "IBKR" in source and tool in {"WORKSPACE", "RUN_RESEARCH_SCRIPT", "QUANTCONNECT"}:
        return False
    if tool == "OPTION_CHAIN" and not resolving and result.get("success") is False:
        observed_sleeve = evidence_sleeve(data, bundle=bundle)
        if observed_sleeve is not None and observed_sleeve != sleeve_name:
            return False
        requested_contract = evidence_contract(query) or query
    else:
        requested_contract = query.get("contract") or query
    contract = evidence_contract(data) or requested_contract
    contract = contract if isinstance(contract, Mapping) else {}
    symbol = str(contract.get("symbol") or context.get("symbol") or "").upper()
    scope = str(_gap_value(gap, "instrument_scope") or "")
    security_type = str(contract.get("secType") or contract.get("sec_type") or "").upper()
    if re.search(r"\bPAXOS\b", scope, re.I):
        if (str(contract.get("exchange") or "").upper() != "PAXOS" or security_type != "CRYPTO"
                or sleeve_name == "REGULAR_SLEEVE"):
            return False
    if re.search(r"(?<![\w.])(?:U\.S\.?|US|United States)\s+(?:stocks?|equities|ETFs?|(?:high|large)[ -]cap)\b", scope, re.I):
        # A universe described by region and asset type is not a wildcard for other sleeves.
        if (str(contract.get("currency") or "").upper() != "USD"
                or security_type not in {"STK", "OPT", "BAG"} or sleeve_name == "CONTINUOUS_SLEEVE"
                or evidence_sleeve({"contract": contract}, bundle=bundle) != "REGULAR_SLEEVE"):
            return False
    scope_symbols = _gap_scope_symbols(gap)
    if scope_symbols and symbol not in scope_symbols:
        return False
    if not resolving:
        return bool(tools or symbol or query)
    if result.get("success") is not True:
        return False
    if tool == "QUOTE":
        return usable_quote_evidence(data, reference_time=getattr(bundle, "utc_timestamp", None), maximum_age_seconds=_gap_max_age(gap))
    if tool == "BROKER_FEASIBILITY":
        return usable_feasibility_evidence(data)
    captured = evidence_time(data.get("captured_at_utc") or context.get("received_at_utc"))
    clocks = [clock for clock in (
        evidence_time(getattr(bundle, "utc_timestamp", None)),
        evidence_time(context.get("received_at_utc")), captured,
    ) if clock is not None]
    reference = max(clocks) if clocks else None
    if tool in {"OPTION_CHAIN", "NEWS_SEARCH"}:
        if captured is None or (reference is not None and not -5 <= (reference - captured).total_seconds() <= _gap_max_age(gap)):
            return False
    if tool == "OPTION_CHAIN":
        return bool(symbol) and any(isinstance(chain, Mapping) and chain.get("strikes") and chain.get("expirations") for chain in data.get("chains") or ())
    if tool == "HISTORICAL_BARS":
        return bool(symbol) and _historical_depth_satisfied(gap, data, query=query, reference=reference)
    if tool == "NEWS_SEARCH":
        return bool(data.get("headlines") or data.get("articles"))
    if tool in {"RUN_RESEARCH_SCRIPT", "QUANTCONNECT"}:
        return data.get("exit_code", data.get("returncode")) == 0 and bool(data.get("generated_artifacts") or data.get("artifacts"))
    return bool(data)


def _bar_size_seconds(value: Any) -> int | None:
    text = str(value or "").lower()
    sizes = {seconds for word, seconds in (("daily", 86400), ("hourly", 3600), ("weekly", 604800)) if re.search(rf"\b{word}\b", text)}
    for count, unit in re.findall(r"\b(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?)\b", text):
        factor = 1 if unit.startswith("sec") else 60 if unit.startswith("min") else 3600 if unit.startswith(("hour", "hr")) else 86400 if unit.startswith("day") else 604800
        sizes.add(int(count) * factor)
    return next(iter(sizes)) if len(sizes) == 1 and next(iter(sizes)) > 0 else None


def _historical_depth_satisfied(
    gap: Any, data: Mapping[str, Any], *, query: Mapping[str, Any], reference: datetime | None,
) -> bool:
    bars = [bar for bar in data.get("bars") or () if isinstance(bar, Mapping)
            and bar.get("date") and (close := finite_decimal(bar.get("close"))) is not None and close > 0]
    if not bars:
        return False
    required_size = _bar_size_seconds(" ".join(str(_gap_value(gap, key) or "") for key in ("required_information", "resolution")))
    actual_sizes = {_bar_size_seconds(value) for value in (data.get("bar_size"), query.get("bar_size")) if value is not None}
    if required_size is None or actual_sizes != {required_size}:
        return False  # An acquisition receipt cannot establish bar resolution.
    stamps: set[datetime] = set()
    for bar in bars:
        raw = str(bar["date"])
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}|\d{8}", raw):
            if required_size < 86400:
                return False  # A date alone cannot date an intraday bar.
            try:
                stamped = datetime.combine(date.fromisoformat(raw), datetime.min.time(), timezone.utc)
            except ValueError:
                return False
        else:
            stamped = evidence_time(raw)
            if stamped is None:
                return False
        stamps.add(stamped)
    ordered = sorted(stamps)
    if any((right - left).total_seconds() < required_size for left, right in zip(ordered, ordered[1:])):
        return False
    if reference is not None and (ordered[-1] - reference).total_seconds() > 5:
        return False
    depth = " ".join(str(_gap_value(gap, key) or "") for key in ("history_depth", "required_information")).lower()
    requirements = list(re.finditer(
        r"(\d+)\s*(?:(trading|calendar)\s+)?(?:daily\s+|hourly\s+|weekly\s+)?(?:historical\s+|ohlc\s+)?(days?|bars?)\b", depth,
    ))
    if not requirements:
        return False
    for requirement in requirements:
        minimum = int(requirement.group(1))
        days = {stamp.date() for stamp in ordered}
        measured = len(ordered) if requirement.group(3).startswith("bar") else (
            (max(days) - min(days)).days + 1 if requirement.group(2) == "calendar" else len(days)
        )
        if measured < minimum:
            return False
    timeframe = str(_gap_value(gap, "timeframe") or "").lower()
    try:
        endpoints = [date.fromisoformat(value) for value in re.findall(r"\b\d{4}-\d{2}-\d{2}\b", timeframe)]
    except ValueError:
        return False
    if endpoints and (ordered[-1].date() < endpoints[-1] or (len(endpoints) > 1 and ordered[0].date() > endpoints[0])):
        return False
    months = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
    month = re.search(r"\b(" + "|".join(months) + r")\s+(\d{4})\b", timeframe)
    if month and (ordered[-1].year, ordered[-1].month) != (int(month.group(2)), months.index(month.group(1)) + 1):
        return False
    freshness = " ".join(str(_gap_value(gap, key) or "") for key in ("required_information", "timeframe", "freshness_requirement")).lower()
    current = re.search(r"\b(current|latest|recent|fresh|now)\b|no older", freshness)
    if current:
        if reference is None or (reference - ordered[-1]).total_seconds() > required_size + _gap_max_age(gap):
            return False
    return bool(endpoints or month or current)  # Unknown temporal scope stays pending.


def _gap_max_age(gap: Any) -> float:
    freshness = str(_gap_value(gap, "freshness_requirement") or "").lower()
    match = re.search(r"(\d+)\s*(second|minute|hour)", freshness)
    if match:
        multiplier = {"second": 1, "minute": 60, "hour": 3600}[match.group(2)]
        return max(1, int(match.group(1))) * multiplier
    return 30.0


def _method_evidence_ref_valid(
    ref: str,
    results: Mapping[str, Mapping[str, Any]],
    bundle: Any | None,
    *,
    sleeve: Any | None = None,
) -> bool:
    """Validate provenance and relevance without requiring every ref to prove the level."""

    if not _successful_evidence_ref(ref, results, bundle):
        return False
    if ref in _BUNDLE_EVIDENCE_REFS:
        return True
    payload = results.get(ref)
    tool = str((payload or {}).get("tool") or "")
    if tool not in {"QUOTE", "BROKER_FEASIBILITY"}:
        return True
    data = (payload or {}).get("data") or {}
    if not isinstance(data, Mapping):
        return False
    if evidence_sleeve(data, bundle=bundle) != _enum_value(
        getattr(sleeve, "capital_sleeve", None)
    ):
        return False
    symbols = {
        str(value).strip().upper()
        for value in getattr(sleeve, "symbols_examined", ()) or ()
    }
    contract_symbol = str(evidence_contract(data).get("symbol") or "").upper()
    if not contract_symbol or (symbols and contract_symbol not in symbols):
        return False
    if tool == "QUOTE":
        return usable_quote_evidence(
            data,
            reference_time=getattr(bundle, "utc_timestamp", None),
        )
    return usable_feasibility_evidence(data)


def _method_evidence_ref_supports_level(
    method: Any,
    ref: str,
    results: Mapping[str, Mapping[str, Any]],
    bundle: Any | None,
    *,
    sleeve: Any | None = None,
) -> bool:
    evidence_level = str(getattr(method, "after_cost_evidence", "NONE") or "NONE")
    if evidence_level == "NONE":
        return True
    if ref == "bundle:multi_sleeve_portfolio.execution_economics":
        return evidence_level != "EXECUTABLE"  # Cost assumptions do not establish a live executable market.
    payload = results.get(ref)
    tool = str((payload or {}).get("tool") or "")
    if evidence_level == "EXECUTABLE":
        return tool in {"QUOTE", "BROKER_FEASIBILITY"} and _method_evidence_ref_valid(
            ref,
            results,
            bundle,
            sleeve=sleeve,
        )
    if tool not in {
        "HISTORICAL_BARS",
        "RUN_RESEARCH_SCRIPT",
        "QUANTCONNECT",
        "BROKER_FEASIBILITY",
    }:
        return False
    if tool == "BROKER_FEASIBILITY":
        return _method_evidence_ref_valid(
            ref, results, bundle, sleeve=sleeve
        )
    return _modeled_evidence_ref_relevant(
        ref,
        results,
        bundle,
        sleeve=sleeve,
    )


def _candidate_has_economic_claim(candidate: Any) -> bool:
    return any(
        getattr(candidate, field, None) is not None
        for field in (
            "gross_expected_value",
            "estimated_total_costs",
            "net_expected_value",
            "expected_move_pct",
            "break_even_move_pct",
            "expected_move_to_break_even_ratio",
            "after_cost_rationale",
        )
    )


def _research_evidence_symbols(data: Mapping[str, Any]) -> set[str]:
    symbols: set[str] = set()
    contract_symbol = str(evidence_contract(data).get("symbol") or "").strip().upper()
    if contract_symbol:
        symbols.add(contract_symbol)
    for result in data.get("results") or ():
        if not isinstance(result, Mapping):
            continue
        symbol = str(evidence_contract(result).get("symbol") or "").strip().upper()
        if symbol:
            symbols.add(symbol)
    for value in data.get("symbols") or ():
        symbol = str(value).strip().upper()
        if symbol:
            symbols.add(symbol)
    stdout = str(data.get("stdout") or "").strip()
    if stdout:
        try:
            payload = json.loads(stdout)
        except (TypeError, ValueError):
            payload = None
        if isinstance(payload, Mapping):
            for value in payload.get("symbols") or ():
                symbol = str(value).strip().upper()
                if symbol:
                    symbols.add(symbol)
    return symbols


def _evidence_matches_sleeve_and_symbols(
    payload: Mapping[str, Any],
    *,
    expected_sleeve: str,
    expected_symbols: set[str],
    bundle: Any | None,
) -> bool:
    return bool(expected_symbols & _scoped_evidence_symbols(payload, expected_sleeve, bundle))


def _scoped_evidence_symbols(
    payload: Mapping[str, Any], expected_sleeve: str, bundle: Any | None,
) -> set[str]:
    data = payload.get("data") or {}
    if not isinstance(data, Mapping):
        return set()
    if payload.get("tool") == "RUN_RESEARCH_SCRIPT":
        # Stdout cannot extend the scope of the script's authenticated input contract.
        context = data.get("host_sleeve_context") or {}
        cycle = getattr(bundle, "decision_cycle_id", None)
        if (data.get("input_request_ids") and usable_script_output(data)
                and cycle and context.get("decision_cycle_id") == cycle
                and evidence_sleeve(data, bundle=bundle) == expected_sleeve):
            return {str(evidence_contract(data).get("symbol") or "").upper()}
        return set()
    observed_sleeve = evidence_sleeve(data)
    if observed_sleeve is None and bundle is not None:
        observed_sleeve = evidence_sleeve(data, bundle=bundle)
    return _research_evidence_symbols(data) if observed_sleeve == expected_sleeve else set()


def _modeled_evidence_ref_relevant(
    ref: str,
    results: Mapping[str, Mapping[str, Any]],
    bundle: Any | None,
    *,
    sleeve: Any,
) -> bool:
    payload = results.get(ref) or {}
    data = payload.get("data") or {}
    if not isinstance(data, Mapping):
        return False
    expected_symbols = {
        str(value).strip().upper()
        for value in getattr(sleeve, "symbols_examined", ()) or ()
        if str(value).strip()
    }
    return _evidence_matches_sleeve_and_symbols(
        payload,
        expected_sleeve=_enum_value(getattr(sleeve, "capital_sleeve", None)),
        expected_symbols=expected_symbols,
        bundle=bundle,
    )


def _candidate_evidence_ref_relevant(
    candidate: Any,
    ref: str,
    results: Mapping[str, Mapping[str, Any]],
    bundle: Any | None,
    *,
    sleeve: Any,
) -> bool:
    if ref in _BUNDLE_EVIDENCE_REFS:
        return False
    payload = results.get(ref) or {}
    data = payload.get("data") or {}
    if not isinstance(data, Mapping):
        return False
    expected_symbol = str(getattr(candidate, "symbol", "") or "").strip().upper()
    return _evidence_matches_sleeve_and_symbols(
        payload,
        expected_sleeve=_enum_value(getattr(sleeve, "capital_sleeve", None)),
        expected_symbols={expected_symbol} if expected_symbol else set(),
        bundle=bundle,
    )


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
        if isinstance(entry, Mapping) and entry.get("status") == "BLOCK":
            codes.update(str(code) for code in entry.get("reason_codes") or ())
        return codes
    if ref != "bundle:market_data_snapshot":
        return codes
    snapshot = getattr(bundle, "market_data_snapshot", None)
    if not isinstance(snapshot, Mapping):
        return codes
    # V4 wraps the frozen REGULAR market gate. Its top-level reasons are
    # not independent evidence about CONTINUOUS availability.
    if snapshot.get("gate_status") == "BLOCK" and "regular_market_gate" not in snapshot:
        codes.update(str(code) for code in snapshot.get("reason_codes") or ())
    sleeve_gate = (snapshot.get("sleeve_gate_status") or {}).get(sleeve_name)
    if isinstance(sleeve_gate, Mapping) and sleeve_gate.get("status") == "BLOCK":
        codes.update(str(code) for code in sleeve_gate.get("reason_codes") or ())
    if sleeve_name == "REGULAR_SLEEVE":
        regular_gate = snapshot.get("regular_market_gate")
        if isinstance(regular_gate, Mapping) and regular_gate.get("gate_status") == "BLOCK":
            codes.update(
                str(code) for code in regular_gate.get("reason_codes") or ()
            )
    return codes
