"""Read-only fill and cost projections shared by economic reports.

These functions never create accounting events or trading authority. Recorded
time, rather than a later correction's economic date, bounds historical replay.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Iterable, Iterator, Mapping

from .canonical import sha256_json


def utc_datetime(value: Any) -> datetime:
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("economic evidence time must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def recorded_by(value: Any, as_of_utc: datetime | None) -> bool:
    return as_of_utc is None or utc_datetime(value) <= as_of_utc


def effective_model_fills(
    events: Iterable[Mapping[str, Any]], *, as_of_utc: datetime | None = None
) -> list[dict[str, Any]]:
    """Keep every fill, including fills whose final commission is unknown."""

    visible = [event for event in events if recorded_by(event.get("created_at_utc"), as_of_utc)]
    adjustments: dict[str, Decimal] = {}
    for event in visible:
        if event.get("event_type") != "MODEL_FILL_COMMISSION_ADJUSTED":
            continue
        identity = str(event.get("execution_id_sha256") or "")
        value = Decimal(str(event["effective_commission_usd"]))
        if not value.is_finite() or value < 0 or identity in adjustments:
            raise RuntimeError("ECONOMIC_LEARNING_COMMISSION_ADJUSTMENT_AMBIGUOUS")
        adjustments[identity] = value
    fills: list[dict[str, Any]] = []
    for event in visible:
        if event.get("event_type") != "MODEL_FILL_IMPORTED":
            continue
        fill = dict(event.get("fill") or {})
        identity = str(fill.get("execution_id_sha256") or event.get("execution_id_sha256") or "")
        initial = Decimal(str(fill.get("commission_usd") or "0"))
        effective = adjustments.get(identity, initial)
        if not initial.is_finite() or initial < 0 or effective < initial:
            raise RuntimeError("ECONOMIC_LEARNING_COMMISSION_INVALID")
        known = identity in adjustments or initial > 0 or fill.get("commission_known") is True
        fills.append({
            **fill,
            "execution_id_sha256": identity,
            "sequence": event.get("sequence"),
            "sleeve": str(event.get("sleeve") or ""),
            "created_at_utc": str(event.get("created_at_utc") or ""),
            "commission_usd": str(effective),
            "commission_status": "KNOWN" if known else "PENDING",
        })
    return fills


def broker_events_with_fee_deltas(
    events: Iterable[Mapping[str, Any]],
) -> Iterator[tuple[Mapping[str, Any], Decimal | None]]:
    """Check the recorded fee chain and replay only supported fee changes."""
    recorded: dict[str, Decimal] = {}
    applied: dict[str, Decimal] = {}
    for event in events:
        kind = event.get("event_type")
        identity = str(event.get("execution_id_hash") or "")
        if kind == "BROKER_FILL":
            if identity in recorded:
                raise RuntimeError("BROKER_FILL_IDENTITY_DUPLICATED")
            initial = Decimal(str(event.get("commission") or "0"))
            recorded[identity] = applied[identity] = initial
        if kind != "BROKER_COMMISSION_ADJUSTMENT":
            yield event, None
            continue
        if identity not in recorded:
            raise RuntimeError("BROKER_COMMISSION_FILL_REQUIRED")
        effective = recorded[identity] + Decimal(str(event["commission_delta"]))
        if not effective.is_finite() or effective < 0 or effective != Decimal(str(event["effective_commission"])):
            raise RuntimeError("BROKER_COMMISSION_ADJUSTMENT_INVALID")
        recorded[identity] = effective
        # Older IBKR readers could serialize an empty commission report as zero.
        # A zero without USD report provenance cannot reverse a recorded debit.
        if effective == 0 and applied[identity] > 0 and event.get("commission_currency") != "USD":
            continue
        delta = effective - applied[identity]
        applied[identity] = effective
        yield event, delta


def effective_broker_fills(events: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Apply append-only broker fee adjustments without duplicating executions."""
    fills: dict[str, dict[str, Any]] = {}
    for event, fee_delta in broker_events_with_fee_deltas(events):
        kind = event.get("event_type")
        identity = str(event.get("execution_id_hash") or "")
        if kind == "BROKER_FILL":
            initial = Decimal(str(event.get("commission") or "0"))
            fills[identity] = {
                **event, "commission": str(initial),
                "original_commission": str(initial),
                "commission_status": "KNOWN" if event.get("commission_known") is True or initial > 0 else "PENDING",
                "commission_evidence_sha256": sha256_json(event),
            }
        elif fee_delta is not None:
            fills[identity]["commission"] = str(event["effective_commission"])
            fills[identity]["commission_status"] = "KNOWN"
            fills[identity]["commission_evidence_sha256"] = sha256_json(event)
    return list(fills.values())
