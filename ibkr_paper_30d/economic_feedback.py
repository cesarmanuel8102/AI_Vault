from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re
from typing import Any, Mapping


POLICY_SCHEMA = "CODEX_ECONOMIC_FEEDBACK_POLICY_V1"
MINIMUM_CLOSED_TRADES_FOR_QUARANTINE = 5
NO_CANDIDATE_CYCLES_FOR_ADAPTATION = 6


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
                "method_identity": _canonical_method_identity(family),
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
    )


def validate_economic_feedback_turn(
    turn: Any,
    policy: Mapping[str, Any] | None,
) -> str | None:
    """Validate learning discipline without choosing or requiring a trade."""

    if not isinstance(policy, Mapping) or policy.get("status") != "ACTIVE":
        return None
    mode = _enum_value(getattr(turn, "mode", None))
    if mode == "RESEARCH":
        return None
    decision = _enum_value(getattr(turn, "decision", None))
    if decision not in {"NO_TRADE", "PROPOSE_TRADE"}:
        return None

    if bool(policy.get("adaptation_required")):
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

    if decision != "PROPOSE_TRADE":
        return None
    proposal = getattr(turn, "proposal", None)
    if proposal is None:
        return None
    proposal_sleeve = _enum_value(getattr(proposal, "capital_sleeve", None))
    proposal_family = str(getattr(proposal, "method_family", "") or "").strip().upper()
    proposal_identity = _canonical_method_identity(proposal_family)
    for item in policy.get("quarantined_method_families") or ():
        if not isinstance(item, Mapping):
            continue
        sleeve = str(item.get("capital_sleeve") or "").strip().upper()
        family = str(item.get("method_family") or "").strip().upper()
        identity = str(
            item.get("method_identity") or _canonical_method_identity(family)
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
        "quarantined_method_families": list(quarantined),
        "quarantine_scope": "NEW_PROPOSALS_ONLY",
        "management_and_risk_reduction_exempt": True,
        "evidence_basis": "AUTHORITATIVE_CLOSED_MODEL_FILLS_AND_SYSTEM_PROCESS_TELEMETRY",
    }


def _enum_value(value: Any) -> str:
    raw = getattr(value, "value", value)
    return str(raw or "").strip().upper()


def _canonical_method_identity(value: str) -> str:
    normalized = re.sub(r"[^A-Z0-9]+", "_", str(value).strip().upper()).strip("_")
    alias_suffix = re.compile(
        r"_(?:V|VER|VERSION|REV|REVISION|VARIANT)_?\d+$"
    )
    while alias_suffix.search(normalized):
        normalized = alias_suffix.sub("", normalized).rstrip("_")
    return normalized
