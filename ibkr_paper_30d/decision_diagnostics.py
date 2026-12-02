from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from .canonical import canonical_bytes, sha256_json
from .economic_fills import effective_model_fills, recorded_by, utc_datetime
from .learning_contracts import learning_scope
from .multi_universe_models import CanonicalBagLeg, CanonicalContractIdentity
from .types import new_uuid7


REGRET_SCHEMA = "CODEX_REGRET_OBSERVATION_V1"
NO_CANDIDATE_SCHEMA = "CODEX_NO_IDENTIFIABLE_REJECTED_CANDIDATE_V1"
RISK_DIAGNOSTICS_SCHEMA = "CODEX_RISK_DIAGNOSTICS_V1"
ECONOMIC_HYPOTHESIS_SCHEMA = "CODEX_ECONOMIC_HYPOTHESIS_V1"
SHADOW_CANDIDATE_SCHEMA = "CODEX_SHADOW_CANDIDATE_V1"
SHADOW_OUTCOME_SCHEMA = "CODEX_SHADOW_OUTCOME_V1"
SHADOW_SCORING_VERSION = "EXACT_CONTRACT_SOURCE_PRICE_HORIZON_V3"
ADVISORY_PRIOR_COMPARISON_SCHEMA = "CODEX_ADVISORY_PRIOR_COMPARISON_V1"
TRADING_SKILL_KITS_PRIOR_ID = "TRADING_SKILL_KITS_ADVISORY_V1"

IDENTIFIABLE_CANDIDATE_FIELDS = ("symbol",)


class EconomicLearningIntegrityError(RuntimeError):
    """Canonical economic evidence failed structural integrity validation."""


def build_advisory_prior_comparison(
    db: Any, *, maximum_cycles_per_phase: int = 20
) -> dict[str, Any]:
    """Compare equal accepted-cycle windows before and after prior exposure.

    This is descriptive observability only.  It deliberately uses
    system-generated telemetry and labels sleeve equity movement as
    mark-to-market change, never as realized P&L or causal improvement.
    """

    if maximum_cycles_per_phase <= 0:
        raise ValueError("maximum_cycles_per_phase must be positive")

    attributed: list[tuple[int, str]] = []
    for rowid, cycle_id, raw_payload, payload_sha256 in db.execute(
        "SELECT r.rowid,r.decision_cycle_id,e.payload_json,e.payload_sha256 "
        "FROM trader_results r JOIN autonomous_research_events e "
        "ON e.invocation_id=r.invocation_id "
        "WHERE r.accepted=1 AND e.event_type='research_prior_attribution' "
        "ORDER BY r.rowid"
    ).fetchall():
        payload = _require_payload_integrity(
            raw_payload, payload_sha256, "RESEARCH_PRIOR_ATTRIBUTION"
        )
        event = payload.get("event") if isinstance(payload.get("event"), dict) else {}
        if event.get("prior_id") == TRADING_SKILL_KITS_PRIOR_ID:
            key = (int(rowid), str(cycle_id))
            if key not in attributed:
                attributed.append(key)

    post_rows = attributed[:maximum_cycles_per_phase]
    if not post_rows:
        empty = _summarize_advisory_phase(db, [])
        return {
            "schema": ADVISORY_PRIOR_COMPARISON_SCHEMA,
            "status": "AWAITING_POST_PRIOR_ACCEPTED_CYCLE",
            "prior_id": TRADING_SKILL_KITS_PRIOR_ID,
            "policy_effect": "NONE_ADVISORY_ONLY",
            "causal_claim": "NOT_ESTABLISHED",
            "baseline": empty,
            "post_prior": empty,
        }

    earliest_post_rowid = post_rows[0][0]
    baseline_rows = db.execute(
        "SELECT rowid,decision_cycle_id FROM trader_results "
        "WHERE accepted=1 AND rowid<? ORDER BY rowid DESC LIMIT ?",
        (earliest_post_rowid, len(post_rows)),
    ).fetchall()
    baseline_rows = list(reversed([(int(row[0]), str(row[1])) for row in baseline_rows]))
    baseline_summary = _summarize_advisory_phase(
        db, [cycle_id for _, cycle_id in baseline_rows]
    )
    post_summary = _summarize_advisory_phase(
        db, [cycle_id for _, cycle_id in post_rows]
    )
    if len(baseline_rows) != len(post_rows):
        status = "BASELINE_INCOMPLETE"
    elif any(
        summary.get("research", {}).get("status") != "COMPLETE"
        for summary in (baseline_summary, post_summary)
    ):
        status = "EVIDENCE_INCOMPLETE"
    else:
        status = "COMPARABLE"
    return {
        "schema": ADVISORY_PRIOR_COMPARISON_SCHEMA,
        "status": status,
        "prior_id": TRADING_SKILL_KITS_PRIOR_ID,
        "policy_effect": "NONE_ADVISORY_ONLY",
        "causal_claim": "NOT_ESTABLISHED",
        "window_policy": "EQUAL_NONOVERLAPPING_ACCEPTED_CYCLES_UP_TO_20",
        "baseline": baseline_summary,
        "post_prior": post_summary,
    }


def _summarize_advisory_phase(db: Any, cycle_ids: list[str]) -> dict[str, Any]:
    if not cycle_ids:
        return {
            "accepted_cycle_count": 0,
            "decision_cycle_ids": [],
            "decision_counts": {},
            "proposal_rate": "0.0000",
            "research": {
                "status": "NO_CYCLES",
                "telemetry_source": "SYSTEM_GENERATED_ONLY",
                "average_requests_per_cycle": "0.00",
                "average_scanner_queries_per_cycle": "0.00",
                "distinct_symbols_examined": 0,
            },
            "sleeves": {},
        }
    placeholders = ",".join("?" for _ in cycle_ids)
    decisions: dict[str, int] = {}
    for cycle_id, raw_payload, payload_sha256 in db.execute(
        f"SELECT decision_cycle_id,payload_json,payload_sha256 FROM trader_results "
        f"WHERE accepted=1 AND decision_cycle_id IN ({placeholders}) ORDER BY rowid",
        tuple(cycle_ids),
    ).fetchall():
        payload = _require_payload_integrity(raw_payload, payload_sha256, "TRADER_RESULT")
        decision = str(payload.get("decision") or "UNKNOWN")
        decisions[decision] = decisions.get(decision, 0) + 1

    requests = 0
    scanners = 0
    symbols: set[str] = set()
    seen_telemetry: set[str] = set()
    for cycle_id, raw_payload, payload_sha256 in db.execute(
        f"SELECT e.decision_cycle_id,e.payload_json,e.payload_sha256 "
        f"FROM autonomous_research_events e JOIN trader_results r "
        f"ON r.invocation_id=e.invocation_id "
        f"WHERE e.event_type='research_telemetry_summary' AND r.accepted=1 "
        f"AND e.decision_cycle_id IN ({placeholders}) ORDER BY e.sequence",
        tuple(cycle_ids),
    ).fetchall():
        if str(cycle_id) in seen_telemetry:
            continue
        payload = _require_payload_integrity(raw_payload, payload_sha256, "RESEARCH_TELEMETRY")
        event = payload.get("event") if isinstance(payload.get("event"), dict) else {}
        if event.get("telemetry_source") != "SYSTEM_GENERATED":
            continue
        seen_telemetry.add(str(cycle_id))
        requests += int(event.get("research_requests_executed") or 0)
        scanners += int(event.get("scanner_queries") or 0)
        symbols.update(
            str(symbol).upper()
            for symbol in (event.get("symbols_examined") or [])
            if str(symbol).strip()
        )

    sleeves: dict[str, dict[str, str]] = {}
    bundle_rows = db.execute(
        f"SELECT decision_cycle_id,payload_json,payload_sha256 FROM trader_input_bundles "
        f"WHERE decision_cycle_id IN ({placeholders}) ORDER BY rowid",
        tuple(cycle_ids),
    ).fetchall()
    histories: dict[str, list[Decimal]] = {
        "REGULAR_SLEEVE": [],
        "CONTINUOUS_SLEEVE": [],
    }
    for _cycle_id, raw_payload, payload_sha256 in bundle_rows:
        payload = _require_payload_integrity(raw_payload, payload_sha256, "TRADER_INPUT_BUNDLE")
        raw_sleeves = ((payload.get("multi_sleeve_portfolio") or {}).get("sleeves") or {})
        for label, keys in {
            "REGULAR_SLEEVE": ("regular", "REGULAR_SLEEVE"),
            "CONTINUOUS_SLEEVE": ("continuous", "extended", "CONTINUOUS_SLEEVE"),
        }.items():
            sleeve = next(
                (raw_sleeves.get(key) for key in keys if isinstance(raw_sleeves.get(key), dict)),
                None,
            )
            if sleeve is None or sleeve.get("equity_usd") is None:
                continue
            try:
                histories[label].append(Decimal(str(sleeve["equity_usd"])))
            except (InvalidOperation, TypeError, ValueError):
                continue
    for label, values in histories.items():
        if not values:
            continue
        sleeves[label] = {
            "first_equity_usd": f"{values[0]:.2f}",
            "last_equity_usd": f"{values[-1]:.2f}",
            "mark_to_market_equity_change_usd": f"{values[-1] - values[0]:.2f}",
            "metric_semantics": "MARK_TO_MARKET_CHANGE_NOT_REALIZED_PNL",
        }

    count = len(cycle_ids)
    telemetry_complete = len(seen_telemetry) == count
    return {
        "accepted_cycle_count": count,
        "decision_cycle_ids": list(cycle_ids),
        "decision_counts": dict(sorted(decisions.items())),
        "proposal_rate": f"{Decimal(decisions.get('PROPOSE_TRADE', 0)) / Decimal(count):.4f}",
        "research": {
            "status": (
                "COMPLETE" if telemetry_complete else "UNAVAILABLE_INCOMPLETE_TELEMETRY"
            ),
            "telemetry_source": "SYSTEM_GENERATED_ONLY",
            "cycles_with_telemetry": len(seen_telemetry),
            "missing_cycle_count": count - len(seen_telemetry),
            "average_requests_per_cycle": (
                f"{Decimal(requests) / Decimal(count):.2f}"
                if telemetry_complete
                else None
            ),
            "average_scanner_queries_per_cycle": (
                f"{Decimal(scanners) / Decimal(count):.2f}"
                if telemetry_complete
                else None
            ),
            "distinct_symbols_examined": len(symbols),
        },
        "sleeves": sleeves,
    }


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _require_identifiable_candidate(candidate: dict[str, Any]) -> None:
    if not isinstance(candidate, dict) or not any(
        str(candidate.get(field) or "").strip()
        for field in IDENTIFIABLE_CANDIDATE_FIELDS
    ):
        raise ValueError(
            "a regret record requires an identifiable candidate with at "
            "least a symbol; never fabricate a candidate from a NO_TRADE"
        )


def build_regret_record(
    *,
    decision_cycle_id: str,
    candidate: dict[str, Any],
    ex_ante_evidence: dict[str, Any],
    rejection_reason_codes: tuple[str, ...] | list[str],
    rejection_mechanism: str = "",
    sample_size: int = 1,
    repeated_mechanism: bool = False,
    uncertainty: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build an observational regret/counterfactual record.

    Rulings encoded here (user corrections 2026-09-23):
    - U2: sample_size and repeated_mechanism are descriptive fields only.
      No numeric threshold may ever transition policy_status; records are
      born OBSERVATION and only an explicit human/owner review can mark a
      hypothesis as under investigation.
    - U4: an identifiable candidate and real ex-ante evidence are required.
      NO_TRADE cycles without a concrete candidate must never produce a
      fabricated regret record.
    """

    _require_identifiable_candidate(candidate)
    if not ex_ante_evidence:
        raise ValueError(
            "a regret record requires real ex-ante evidence; an empty "
            "evidence snapshot cannot support a counterfactual"
        )
    reasons = [str(code) for code in rejection_reason_codes]
    if not reasons:
        raise ValueError("a regret record requires a real rejection reason")
    return {
        "schema": REGRET_SCHEMA,
        "record_id": f"regret-{new_uuid7()}",
        "decision_cycle_id": str(decision_cycle_id),
        "timestamp_utc": _utc_now(),
        "candidate": dict(candidate),
        "ex_ante_evidence": dict(ex_ante_evidence),
        "ex_ante_evidence_sha256": sha256_json(ex_ante_evidence),
        "rejection_reason_codes": reasons,
        "rejection_mechanism": str(
            rejection_mechanism or "MODEL_DECISION_OR_VALIDATION"
        ),
        "ex_post_outcome": None,
        "ex_post_observed_at_utc": None,
        "sample_size": int(sample_size),
        "repeated_mechanism": bool(repeated_mechanism),
        "uncertainty": dict(
            uncertainty
            or {
                "sample_size_note": (
                    "sample_size and repeated_mechanism are descriptive "
                    "observations; no automatic policy conclusion may be "
                    "drawn from any count"
                ),
                "ex_post_outcome_may_be_unobservable": True,
            }
        ),
        "policy_status": "OBSERVATION",
    }


def observation_without_identifiable_candidate(
    *,
    decision_cycle_id: str,
    reason_codes: tuple[str, ...] | list[str],
) -> dict[str, Any]:
    """Observational note for a NO_TRADE with no concrete rejected candidate.

    This is deliberately NOT a regret record: no candidate is fabricated.
    """

    return {
        "schema": NO_CANDIDATE_SCHEMA,
        "observation_type": "NO_IDENTIFIABLE_REJECTED_CANDIDATE",
        "decision_cycle_id": str(decision_cycle_id),
        "timestamp_utc": _utc_now(),
        "reason_codes": [str(code) for code in reason_codes],
    }


def extract_economic_learning_observations(
    outcome: Any, *, decision_cycle_id: str
) -> list[dict[str, Any]]:
    """Return descriptive economic observations from one final model outcome.

    The records are deliberately non-authoritative.  They describe what the
    model proposed or explicitly examined; they never create fills, change a
    decision, or infer a candidate that the model did not identify.
    """

    observations: list[dict[str, Any]] = []
    proposal = getattr(outcome, "proposal", None)
    decision = getattr(outcome, "decision", None)
    decision_value = getattr(decision, "value", str(decision or ""))
    if getattr(outcome, "accepted", False) and decision_value == "PROPOSE_TRADE" and proposal is not None:
        values = proposal.model_dump(mode="json")
        core = {
            "schema": ECONOMIC_HYPOTHESIS_SCHEMA,
            "decision_cycle_id": str(decision_cycle_id),
            "capital_sleeve": str(values.get("capital_sleeve") or "UNASSIGNED"),
            "method_family": str(values.get("method_family") or "UNCLASSIFIED"),
            "symbol": str(values.get("symbol") or ""),
            "sec_type": str(values.get("sec_type") or ""),
            "direction": str(values.get("direction") or "UNKNOWN"),
            "action": str(values.get("action") or "").upper(),
            "thesis": str(values.get("thesis") or ""),
            "expected_holding_period": str(values.get("expected_holding_period") or ""),
            "invalidation_condition": str(values.get("invalidation_condition") or ""),
            "exit_plan": str(values.get("exit_plan") or ""),
            "expected_economics": {
                "expected_gain": values.get("expected_gain"),
                "expected_loss": values.get("expected_loss"),
                "expected_value": values.get("expected_value"),
                "expected_reward_risk": values.get("expected_reward_risk"),
                "maximum_loss": values.get("maximum_loss"),
                "capital_required": values.get("capital_required"),
                "probability_profit": values.get("probability_profit"),
                "probability_loss": values.get("probability_loss"),
                "expected_holding_period": values.get("expected_holding_period"),
                "forecast_basis": values.get("forecast_basis"),
            },
            "proposal_sha256": sha256_json(values),
            "policy_status": "OBSERVATION",
        }
        if values.get("method_version_sha256"):
            core["method_version_sha256"] = values["method_version_sha256"]
        identity = sha256_json(core)
        observations.append(
            {
                **core,
                "observation_id": f"hypothesis-{identity}",
                "timestamp_utc": _utc_now(),
            }
        )

    quote_observations: dict[str, dict[str, Any]] = {}
    ambiguous_refs: set[str] = set()
    for event in list(getattr(outcome, "transcript", ()) or ()):
        if event.get("type") != "research_result":
            continue
        payload = dict(event.get("payload") or {})
        if payload.get("success") is not True or str(payload.get("tool") or "") != "QUOTE":
            continue
        ref = str(payload.get("request_id") or "")
        if not ref:
            continue
        if ref in quote_observations:
            ambiguous_refs.add(ref)
        quote_observations[ref] = dict(payload.get("data") or {})
        quote_observations[ref]["source_event_sha256"] = sha256_json(event)

    accountability = getattr(outcome, "economic_accountability", None)
    if accountability is None:
        return observations
    for sleeve_row in accountability.sleeves:
        for index, candidate in enumerate(sleeve_row.strongest_alternatives_examined):
            values = candidate.model_dump(mode="json")
            if (
                not str(values.get("symbol") or "").strip()
                or not values.get("evidence_refs")
                or str(values.get("direction") or "UNKNOWN") not in {"LONG", "SHORT"}
            ):
                continue
            entries: list[dict[str, Any]] = []
            for ref in values.get("evidence_refs") or ():
                if ref in ambiguous_refs:
                    continue
                data = quote_observations.get(ref)
                if not data:
                    continue
                entry = _shadow_quote_observation(data)
                identity = (entry or {}).get("contract_identity") or {}
                if identity.get("symbol") == str(values.get("symbol") or "").strip().upper() and identity.get("secType") == str(values.get("sec_type") or "").strip().upper():
                    entries.append({**entry, "request_id": ref, "source_event_sha256": data["source_event_sha256"]})
            identities = {sha256_json(entry["contract_identity"]) for entry in entries}
            entry_observation = max(entries, key=lambda entry: entry["source_price_time_utc"]) if len(identities) == 1 else None
            scoring_rule = _shadow_scoring_rule(values.get("expected_holding_horizon"), entry_observation)
            core = {
                "schema": SHADOW_CANDIDATE_SCHEMA,
                "decision_cycle_id": str(decision_cycle_id),
                "capital_sleeve": sleeve_row.capital_sleeve.value,
                "candidate_rank": index + 1,
                "candidate": values,
                "entry_observation": entry_observation,
                "scoring_rule": scoring_rule,
                "scoring_status": "PENDING_ENTRY_EVIDENCE" if entry_observation is None else "PENDING_HORIZON" if scoring_rule is None else "PENDING_MATURITY",
                "actual_fill": False,
                "policy_status": "OBSERVATION",
            }
            identity = sha256_json(core)
            observations.append(
                {
                    **core,
                    "observation_id": f"shadow-{identity}",
                    "timestamp_utc": _utc_now(),
                }
            )
    return observations


def persist_economic_learning_observation(db: Any, observation: dict[str, Any]) -> str:
    schema = observation.get("schema")
    event_type = {
        ECONOMIC_HYPOTHESIS_SCHEMA: "economic_hypothesis",
        SHADOW_CANDIDATE_SCHEMA: "shadow_candidate_observation",
    }.get(schema)
    if event_type is None:
        raise ValueError("unknown economic learning observation schema")
    observation_id = str(observation.get("observation_id") or "")
    if not observation_id:
        raise ValueError("economic learning observation identity required")
    cycle_id = str(observation.get("decision_cycle_id") or "")
    rows = db.execute(
        "SELECT event_id,payload_json,payload_sha256 FROM autonomous_research_events "
        "WHERE decision_cycle_id=? AND event_type=? ORDER BY rowid",
        (cycle_id, event_type),
    ).fetchall()
    for event_id, raw_payload, digest in rows:
        existing = _require_payload_integrity(raw_payload, digest, "ECONOMIC_OBSERVATION").get("observation")
        if existing is not None and existing.get("observation_id") == observation_id:
            if {key: value for key, value in existing.items() if key != "timestamp_utc"} != {key: value for key, value in observation.items() if key != "timestamp_utc"}:
                raise EconomicLearningIntegrityError("ECONOMIC_OBSERVATION_IDENTITY_CONFLICT")
            return str(event_id)
    event_id = str(new_uuid7())
    payload = {
        "decision_cycle_id": cycle_id,
        "invocation_id": "observation-only",
        "observation": observation,
    }
    db.execute(
        "INSERT INTO autonomous_research_events("
        "event_id,decision_cycle_id,invocation_id,round_index,event_type,"
        "payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (
            event_id,
            cycle_id,
            "observation-only",
            0,
            event_type,
            canonical_bytes(payload).decode("utf-8"),
            sha256_json(payload),
            _utc_now(),
        ),
    )
    return event_id


def load_pending_shadow_candidates(db: Any) -> list[dict[str, Any]]:
    resolved = {
        str(observation.get("shadow_observation_id") or "")
        for raw_payload, payload_sha256 in db.execute(
            "SELECT payload_json,payload_sha256 FROM autonomous_research_events "
            "WHERE event_type='shadow_candidate_outcome'"
        ).fetchall()
        for observation in [_observation_from_row(
            canonical_bytes(_require_payload_integrity(raw_payload, payload_sha256, "SHADOW_OUTCOME")).decode("utf-8")
        )]
        if observation is not None and (observation.get("scoring_rule") or {}).get("version") == SHADOW_SCORING_VERSION
    }
    pending: list[dict[str, Any]] = []
    for raw_payload, payload_sha256 in db.execute(
        "SELECT payload_json,payload_sha256 FROM autonomous_research_events "
        "WHERE event_type='shadow_candidate_observation' ORDER BY rowid"
    ).fetchall():
        payload = _require_payload_integrity(raw_payload, payload_sha256, "SHADOW_CANDIDATE")
        observation = payload.get("observation")
        if isinstance(observation, dict) and str(observation.get("observation_id") or "") not in resolved:
            pending.append(observation)
    return pending


def match_shadow_outcomes(
    pending: list[dict[str, Any]], transcript: list[dict[str, Any]], *, current_cycle_id: str
) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []
    observed_quotes: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for event in transcript:
        if event.get("type") != "research_result":
            continue
        payload = dict(event.get("payload") or {})
        if payload.get("success") is not True or str(payload.get("tool") or "") != "QUOTE":
            continue
        data = dict(payload.get("data") or {})
        quote = _shadow_quote_observation(data)
        if quote is None:
            continue
        observed_quotes.append((quote, event))
    resolved: set[str] = set()
    for quote, event in sorted(observed_quotes, key=lambda item: item[0]["source_price_time_utc"]):
        for observation in pending:
            shadow_id = str(observation.get("observation_id") or "")
            rule = observation.get("scoring_rule") or {}
            if shadow_id in resolved or rule.get("version") != SHADOW_SCORING_VERSION:
                continue
            candidate = dict(observation.get("candidate") or {})
            if str(observation.get("decision_cycle_id") or "") == str(current_cycle_id):
                continue
            entry = dict(observation.get("entry_observation") or {})
            if quote["contract_identity"] != entry.get("contract_identity"):
                continue
            try:
                market_time = utc_datetime(quote["source_price_time_utc"])
                if not (utc_datetime(rule["window_start_utc"]) <= market_time <= utc_datetime(rule["window_end_utc"])) or market_time <= utc_datetime(entry["source_price_time_utc"]):
                    continue
                entry_value = Decimal(str(entry.get("observed_value")))
                exit_value = Decimal(str(quote["observed_value"]))
            except (InvalidOperation, TypeError, ValueError, KeyError):
                continue
            direction = str(candidate.get("direction") or "UNKNOWN")
            sign = Decimal("1") if direction == "LONG" else Decimal("-1") if direction == "SHORT" else None
            if sign is None or entry_value <= 0:
                continue
            matches.append({
                "schema": SHADOW_OUTCOME_SCHEMA,
                "shadow_observation_id": shadow_id,
                "decision_cycle_id": str(observation.get("decision_cycle_id") or ""),
                "capital_sleeve": str(observation.get("capital_sleeve") or ""),
                "method_family": str(candidate.get("method_family") or "UNCLASSIFIED"),
                "symbol": quote["contract_identity"]["symbol"],
                "direction": direction,
                "entry_value": str(entry_value),
                "observed_value": str(exit_value),
                "raw_return_pct": str(((exit_value - entry_value) / entry_value * sign * Decimal("100")).quantize(Decimal("0.0001"))),
                "observed_at_utc": quote["source_price_time_utc"],
                "price_time_source": quote["price_time_source"],
                "captured_at_utc": quote["captured_at_utc"],
                "contract_identity": quote["contract_identity"],
                "scoring_rule": rule,
                "source_event_sha256": sha256_json(event),
                "policy_status": "OBSERVATION",
            })
            resolved.add(shadow_id)
    return matches


def persist_shadow_outcome(db: Any, observation: dict[str, Any]) -> str:
    if observation.get("schema") != SHADOW_OUTCOME_SCHEMA:
        raise ValueError("unknown shadow outcome schema")
    identity = (observation.get("shadow_observation_id"), (observation.get("scoring_rule") or {}).get("version"))
    for existing_id, raw, digest in db.execute(
        "SELECT event_id,payload_json,payload_sha256 FROM autonomous_research_events WHERE event_type='shadow_candidate_outcome'"
    ).fetchall():
        existing = _require_payload_integrity(raw, digest, "SHADOW_OUTCOME").get("observation") or {}
        existing_identity = (existing.get("shadow_observation_id"), (existing.get("scoring_rule") or {}).get("version"))
        if existing_identity == identity:
            if existing != observation:
                raise EconomicLearningIntegrityError("SHADOW_OUTCOME_IDENTITY_CONFLICT")
            return str(existing_id)
    payload = {
        "decision_cycle_id": str(observation.get("decision_cycle_id") or ""),
        "invocation_id": "observation-only",
        "observation": observation,
    }
    event_id = str(new_uuid7())
    db.execute(
        "INSERT INTO autonomous_research_events(event_id,decision_cycle_id,invocation_id,round_index,event_type,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (event_id, payload["decision_cycle_id"], "observation-only", 0, "shadow_candidate_outcome", canonical_bytes(payload).decode("utf-8"), sha256_json(payload), _utc_now()),
    )
    return event_id


def build_economic_learning_projection(
    db: Any, *, as_of_utc: datetime | None = None
) -> dict[str, Any]:
    """Project actual after-cost results by model-authored method family.

    Only `MODEL_FILL_IMPORTED` rows are economic fills.  A fill can open a
    scored position only when its entry order is bound to a persisted proposal
    hash.  Ambiguous and incomplete lifecycles remain explicit exclusions.
    """

    as_of_utc = None if as_of_utc is None else utc_datetime(as_of_utc)
    hypotheses: dict[str, dict[str, dict[str, Any]]] = {}
    invocation_cycles: dict[str, str] = {}
    accepted_proposals: dict[tuple[str, str], dict[str, Any]] = {}
    for raw_payload, payload_sha256, recorded_at in db.execute(
        "SELECT payload_json,payload_sha256,created_at_utc FROM autonomous_research_events "
        "WHERE event_type='economic_hypothesis' ORDER BY rowid"
    ).fetchall():
        if not recorded_by(recorded_at, as_of_utc):
            continue
        _require_payload_integrity(raw_payload, payload_sha256, "ECONOMIC_HYPOTHESIS")
        observation = _observation_from_row(str(raw_payload))
        if observation is None:
            continue
        proposal_sha = str(observation.get("proposal_sha256") or "")
        if proposal_sha:
            hypotheses.setdefault(proposal_sha, {})[str(observation.get("decision_cycle_id") or "")] = observation

    # Historical accepted proposals predate economic_hypothesis events.  They
    # remain useful evidence when their exact proposal hash is already bound
    # to an order.  This is a read-only projection, not a backfill write.
    for accepted, cycle_id, raw_payload, payload_sha256, recorded_at, invocation_id, result_sequence in db.execute(
        "SELECT accepted,decision_cycle_id,payload_json,payload_sha256,created_at_utc,invocation_id,rowid FROM trader_results "
        "WHERE accepted=1 ORDER BY rowid"
    ).fetchall():
        if int(accepted) != 1 or not recorded_by(recorded_at, as_of_utc):
            continue
        result = _require_payload_integrity(raw_payload, payload_sha256, "TRADER_RESULT")
        if result.get("decision_cycle_id", str(cycle_id)) != str(cycle_id) or result.get("accepted", True) is not True:
            raise EconomicLearningIntegrityError("ACCEPTED_RESULT_COLUMN_PAYLOAD_MISMATCH")
        invocation_cycles[str(invocation_id)] = str(cycle_id)
        proposal = result.get("proposal")
        if not isinstance(proposal, dict):
            continue
        proposal_sha = sha256_json(proposal)
        scope = None
        source_row = db.execute(
            "SELECT i.decision_cycle_id,i.payload_json,i.payload_sha256,"
            "b.decision_cycle_id,b.payload_json,b.payload_sha256,b.created_at_utc "
            "FROM trader_invocations i LEFT JOIN trader_input_bundles b ON b.bundle_id=i.bundle_id "
            "WHERE i.invocation_id=?", (str(invocation_id),)
        ).fetchone()
        if source_row is not None:
            invocation = _require_payload_integrity(source_row[1], source_row[2], "ACCEPTED_INVOCATION")
            if str(source_row[0]) != str(cycle_id) or invocation.get("decision_cycle_id", str(cycle_id)) != str(cycle_id) or invocation.get("invocation_id", str(invocation_id)) != str(invocation_id):
                raise EconomicLearningIntegrityError("ACCEPTED_INVOCATION_BINDING_MISMATCH")
            if source_row[4] is not None and recorded_by(source_row[6], as_of_utc):
                bundle = _require_payload_integrity(source_row[4], source_row[5], "ACCEPTED_BUNDLE")
                if str(source_row[3]) != str(cycle_id) or bundle.get("decision_cycle_id", str(cycle_id)) != str(cycle_id):
                    raise EconomicLearningIntegrityError("ACCEPTED_BUNDLE_BINDING_MISMATCH")
                bound_bundle_sha256 = invocation.get("input_bundle_sha256")
                if bound_bundle_sha256 not in (None, "") and bound_bundle_sha256 != source_row[5]:
                    raise EconomicLearningIntegrityError("ACCEPTED_INVOCATION_BUNDLE_HASH_MISMATCH")
                try:
                    if utc_datetime(source_row[6]) > utc_datetime(recorded_at):
                        raise ValueError("bundle recorded after acceptance")
                    if bound_bundle_sha256:
                        scope = learning_scope(bundle)
                except (TypeError, ValueError) as exc:
                    raise EconomicLearningIntegrityError("ACCEPTED_BUNDLE_SCOPE_INVALID") from exc
        accepted_proposals[(proposal_sha, str(cycle_id))] = {
            "accepted_result_sequence": int(result_sequence),
            "accepted_at_utc": utc_datetime(recorded_at).isoformat().replace("+00:00", "Z"),
            "accepted_scope": scope,
        }
        hypotheses.setdefault(proposal_sha, {}).setdefault(
            str(cycle_id),
            {
                "schema": ECONOMIC_HYPOTHESIS_SCHEMA,
                "decision_cycle_id": str(cycle_id),
                "capital_sleeve": str(
                    proposal.get("capital_sleeve") or "UNASSIGNED"
                ),
                "method_family": str(
                    proposal.get("method_family") or "UNCLASSIFIED"
                ),
                "symbol": str(proposal.get("symbol") or ""),
                "sec_type": str(proposal.get("sec_type") or ""),
                "direction": str(proposal.get("direction") or "UNKNOWN"),
                "action": str(proposal.get("action") or "").upper(),
                "proposal_sha256": proposal_sha,
                "method_version_sha256": proposal.get("method_version_sha256"),
                "expected_economics": {
                    key: proposal[key] for key in (
                        "expected_gain", "expected_loss", "expected_value",
                        "expected_reward_risk", "maximum_loss", "capital_required",
                        "probability_profit", "probability_loss", "expected_holding_period", "forecast_basis",
                    ) if key in proposal
                },
                "historical_projection": True,
                "policy_status": "OBSERVATION",
            },
        )

    order_hypotheses: dict[str, dict[str, Any]] = {}
    unbound_reasons: dict[str, str] = {}
    for order_ref, registry_action, registry_contract_id, raw_payload, payload_sha256, recorded_at in db.execute(
        "SELECT order_ref,action,contract_id,payload_json,payload_sha256,created_at_utc "
        "FROM experiment_order_registry ORDER BY sequence"
    ).fetchall():
        if not recorded_by(recorded_at, as_of_utc):
            continue
        payload = _require_payload_integrity(raw_payload, payload_sha256, "ORDER_REGISTRY")
        if str(payload.get("order_ref") or order_ref) != str(order_ref):
            raise EconomicLearningIntegrityError("ORDER_REGISTRY_COLUMN_PAYLOAD_MISMATCH")
        if str(payload.get("action") or registry_action).upper() != str(registry_action or "").upper():
            raise EconomicLearningIntegrityError("ORDER_REGISTRY_COLUMN_PAYLOAD_MISMATCH")
        if int(payload.get("contract_id") or registry_contract_id or 0) != int(registry_contract_id or 0):
            raise EconomicLearningIntegrityError("ORDER_REGISTRY_COLUMN_PAYLOAD_MISMATCH")
        proposal_sha = str(payload.get("proposal_sha256") or "")
        candidates = hypotheses.get(proposal_sha, {})
        registry_cycle = str(payload.get("decision_cycle_id") or invocation_cycles.get(str(payload.get("invocation_id") or "")) or "")
        hypothesis = candidates.get(registry_cycle) if registry_cycle else next(iter(candidates.values())) if len(candidates) == 1 else None
        if hypothesis is None and len(candidates) > 1:
            unbound_reasons[str(order_ref)] = "AMBIGUOUS_HYPOTHESIS_BINDING"
        if hypothesis is not None:
            contract_identity = str(payload.get("contract_identity_sha256") or "")
            action = str(registry_action or payload.get("action") or "").upper()
            expected_action = str(hypothesis.get("action") or "").upper()
            direction = str(hypothesis.get("direction") or "UNKNOWN").upper()
            if expected_action and action != expected_action:
                continue
            if direction == "LONG" and action != "BUY":
                continue
            if direction == "SHORT" and action != "SELL":
                continue
            candidate_binding = {
                "hypothesis": hypothesis,
                "action": action,
                "contract_identity_sha256": contract_identity,
                "contract_id": int(registry_contract_id or payload.get("contract_id") or 0),
                "contract": dict(payload.get("contract") or {}),
            }
            existing_binding = order_hypotheses.get(str(order_ref))
            if existing_binding is not None and existing_binding != candidate_binding:
                raise EconomicLearningIntegrityError("ORDER_REGISTRY_BINDING_AMBIGUOUS")
            order_hypotheses[str(order_ref)] = candidate_binding

    fills: list[dict[str, Any]] = []
    if _table_exists(db, "sleeve_ledger_events"):
        from .contract_ownership import ContractOwnershipStore
        from .sleeve_ledger import SleeveLedgerStore

        try:
            ledger_events = SleeveLedgerStore(db)._events()
            ownership = ContractOwnershipStore(db).projection()
        except RuntimeError as exc:
            raise EconomicLearningIntegrityError(str(exc)) from exc
        ownership_records = {
            record.contract_identity_sha256: record
            for record in (*ownership.active_contracts, *ownership.released_contracts)
        }
        sequences = dict(db.execute("SELECT event_id,sequence FROM sleeve_ledger_events").fetchall())
        try:
            fills = effective_model_fills(
                ({**event, "sequence": int(sequences[event["event_id"]])} for event in ledger_events),
                as_of_utc=as_of_utc,
            )
        except RuntimeError as exc:
            raise EconomicLearningIntegrityError(str(exc)) from exc

    exclusions: dict[str, int] = {}
    positions: dict[tuple[str, str], dict[str, Any]] = {}
    completed: list[dict[str, Any]] = []
    pending_closed: list[dict[str, Any]] = []

    def exclude(reason: str) -> None:
        exclusions[reason] = exclusions.get(reason, 0) + 1

    for fill in fills:
        cost_pending = fill.get("commission_status") != "KNOWN"
        if cost_pending:
            exclude("MODEL_FILL_COMMISSION_UNRESOLVED")
        try:
            quantity = Decimal(str(fill.get("quantity") or "0"))
            price = Decimal(str(fill.get("price") or "0"))
            multiplier = Decimal(str(fill.get("multiplier") or "1"))
            commission = Decimal(str(fill.get("commission_usd") or "0"))
        except (InvalidOperation, TypeError, ValueError):
            exclude("INVALID_MODEL_FILL")
            continue
        action = str(fill.get("action") or "").upper()
        if action not in {"BUY", "SELL"} or not all(value.is_finite() for value in (quantity, price, multiplier, commission)) or min(quantity, price, multiplier) <= 0:
            exclude("INVALID_MODEL_FILL")
            continue
        signed = quantity if action == "BUY" else -quantity
        key = (
            str(fill.get("sleeve") or ""),
            str(fill.get("contract_identity_sha256") or ""),
        )
        state = positions.get(key)
        order_ref = str(fill.get("order_ref") or "")
        binding = order_hypotheses.get(order_ref)
        linked = binding.get("hypothesis") if binding else None
        if state is None:
            if linked is None:
                positions[key] = {"unmatched": True, "quantity": signed, "pending_fees": int(cost_pending)}
                exclude(unbound_reasons.get(order_ref, "UNMATCHED_OPENING_FILL"))
                continue
            if binding.get("action") != action:
                positions[key] = {"unmatched": True, "quantity": signed, "pending_fees": int(cost_pending)}
                exclude("ORDER_BINDING_ACTION_MISMATCH")
                continue
            bound_contract = str(binding.get("contract_identity_sha256") or "")
            bound_contract_id = int(binding.get("contract_id") or 0)
            contract_matches = (
                bound_contract == key[1]
                if bound_contract
                else _registry_contract_matches_owner(
                    dict(binding.get("contract") or {}),
                    ownership_records.get(key[1]),
                    bound_contract_id,
                )
            )
            if not contract_matches:
                positions[key] = {"unmatched": True, "quantity": signed, "pending_fees": int(cost_pending)}
                exclude("ORDER_BINDING_CONTRACT_MISMATCH")
                continue
            positions[key] = {
                "unmatched": False,
                "quantity": signed,
                "average_price": price,
                "multiplier": multiplier,
                "fees": commission,
                "gross_pnl": Decimal("0"),
                "hypothesis": linked,
                "invalid": False,
                "opening_order_ref": order_ref,
                "opening_execution_id": fill["execution_id_sha256"],
                "opening_fill_sequence": fill["sequence"],
                "opened_at_utc": fill["created_at_utc"],
                "entered_quantity": quantity,
                "pending_fees": int(cost_pending),
            }
            continue
        if state.get("unmatched"):
            state["pending_fees"] += int(cost_pending)
            remaining = Decimal(str(state.get("quantity") or "0")) + signed
            if remaining == 0:
                positions.pop(key, None)
            else:
                state["quantity"] = remaining
            continue
        open_quantity = Decimal(str(state["quantity"]))
        state["pending_fees"] += int(cost_pending)
        if multiplier != state["multiplier"]:
            state["invalid"] = True
            exclude("POSITION_MULTIPLIER_MISMATCH")
        if (open_quantity > 0) == (signed > 0):
            same_entry = (
                order_ref == state["opening_order_ref"]
                and linked is not None
                and linked.get("proposal_sha256") == state["hypothesis"].get("proposal_sha256")
            )
            if not same_entry:
                state["invalid"] = True
                exclude("AMBIGUOUS_POSITION_ACCUMULATION")
            state["average_price"] = (state["average_price"] * abs(open_quantity) + price * quantity) / (abs(open_quantity) + quantity)
            state["quantity"] = open_quantity + signed
            state["entered_quantity"] += quantity
            state["fees"] += commission
            continue
        closing = min(abs(open_quantity), abs(signed))
        direction = Decimal("1") if open_quantity > 0 else Decimal("-1")
        state["gross_pnl"] += (
            (price - Decimal(str(state["average_price"])))
            * closing
            * state["multiplier"]
            * direction
        )
        state["fees"] += commission
        remaining = open_quantity + signed
        if abs(signed) > abs(open_quantity):
            state["invalid"] = True
            exclude("POSITION_CROSSED_WITHOUT_HYPOTHESIS")
        if remaining == 0:
            if not state.get("invalid"):
                hypothesis = state["hypothesis"]
                acceptance = accepted_proposals.get((
                    str(hypothesis.get("proposal_sha256") or ""),
                    str(hypothesis.get("decision_cycle_id") or ""),
                ), {})
                trade = {
                        "trade_id": "trade-" + sha256_json({
                            "sleeve": key[0], "contract": key[1],
                            "opening_execution_id": state["opening_execution_id"],
                        }),
                        "proposal_sha256": str(hypothesis.get("proposal_sha256") or ""),
                        "method_version_sha256": hypothesis.get("method_version_sha256"),
                        "method_family": str(
                            hypothesis.get("method_family") or "UNCLASSIFIED"
                        ),
                        "capital_sleeve": str(
                            key[0]
                        ),
                        "decision_cycle_id": str(
                            hypothesis.get("decision_cycle_id") or ""
                        ),
                        "accepted_result_sequence": acceptance.get("accepted_result_sequence"),
                        "accepted_at_utc": acceptance.get("accepted_at_utc"),
                        "accepted_scope": acceptance.get("accepted_scope"),
                        "contract_identity_sha256": key[1],
                        "opening_fill_sequence": state["opening_fill_sequence"],
                        "final_fill_sequence": fill["sequence"],
                        "opened_at_utc": state["opened_at_utc"],
                        "closed_at_utc": fill["created_at_utc"],
                        "timestamp_basis": "LEDGER_RECORDED_AT",
                        "quantity": str(state["entered_quantity"]),
                        "gross_pnl_usd": _exact_money_string(state["gross_pnl"]),
                        "fees_usd": _exact_money_string(state["fees"]),
                        "net_pnl_usd": None if state["pending_fees"] else _exact_money_string(state["gross_pnl"] - state["fees"]),
                        "commission_status": "PENDING" if state["pending_fees"] else "KNOWN",
                        "expected_economics": dict(hypothesis.get("expected_economics") or {}),
                        "forecast_comparability": (
                            "DECLARED_NET_AT_POSITION_CLOSE"
                            if (hypothesis.get("expected_economics") or {}).get("forecast_basis") == "REALIZED_NET_PNL_AT_POSITION_CLOSE"
                            else "UNVERIFIED_EXPECTATION_BASIS_AND_HORIZON"
                        ),
                        "causal_claim": "NOT_ESTABLISHED",
                    }
                if state["pending_fees"]:
                    pending_closed.append(trade)
                else:
                    completed.append(trade)
            positions.pop(key, None)
        else:
            state["quantity"] = remaining

    for state in positions.values():
        if not state.get("unmatched"):
            exclude("OPEN_POSITION_NOT_CLOSED")

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for trade in completed:
        grouped.setdefault(
            (trade["capital_sleeve"], trade["method_family"]), []
        ).append(trade)
    families: list[dict[str, Any]] = []
    for (sleeve, family), trades in sorted(grouped.items()):
        net_values = [Decimal(trade["net_pnl_usd"]) for trade in trades]
        wins = [value for value in net_values if value > 0]
        losses = [value for value in net_values if value < 0]
        net_total = sum(net_values, Decimal("0"))
        fees_total = sum((Decimal(trade["fees_usd"]) for trade in trades), Decimal("0"))
        families.append(
            {
                "capital_sleeve": sleeve,
                "method_family": family,
                "closed_trade_count": len(trades),
                "net_pnl_usd": _decimal_string(net_total),
                "expectancy_usd": _decimal_string(net_total / len(trades)),
                "fees_usd": _decimal_string(fees_total),
                "win_rate": f"{Decimal(len(wins)) / Decimal(len(trades)):.4f}",
                "average_win_usd": (
                    _decimal_string(sum(wins, Decimal("0")) / len(wins))
                    if wins
                    else None
                ),
                "average_loss_usd": (
                    _decimal_string(sum(losses, Decimal("0")) / len(losses))
                    if losses
                    else None
                ),
                "payoff_ratio": (
                    f"{(sum(wins, Decimal('0')) / len(wins)) / abs(sum(losses, Decimal('0')) / len(losses)):.4f}"
                    if wins and losses
                    else None
                ),
                "last_closed_at_utc": max(
                    (str(trade.get("closed_at_utc") or "") for trade in trades),
                    default="",
                ) or None,
                "uncertainty": "DESCRIPTIVE_SMALL_SAMPLE_NO_POLICY_CONCLUSION",
            }
        )

    shadow_candidates: dict[str, dict[str, Any]] = {}
    for raw_payload, digest, recorded_at in db.execute(
        "SELECT payload_json,payload_sha256,created_at_utc FROM autonomous_research_events WHERE event_type='shadow_candidate_observation' ORDER BY rowid"
    ).fetchall():
        if recorded_by(recorded_at, as_of_utc):
            observation = _require_payload_integrity(raw_payload, digest, "SHADOW_CANDIDATE").get("observation")
            if isinstance(observation, dict):
                shadow_candidates[str(observation.get("observation_id") or "")] = observation
    shadow_count = len(shadow_candidates)
    shadow_outcomes: list[dict[str, Any]] = []
    legacy_shadow_count = 0
    resolved_shadows: set[str] = set()
    for raw_payload, payload_sha256, recorded_at in db.execute(
        "SELECT payload_json,payload_sha256,created_at_utc FROM autonomous_research_events "
        "WHERE event_type='shadow_candidate_outcome' ORDER BY rowid"
    ).fetchall():
        if not recorded_by(recorded_at, as_of_utc):
            continue
        payload = _require_payload_integrity(raw_payload, payload_sha256, "SHADOW_OUTCOME")
        observation = payload.get("observation")
        if isinstance(observation, dict):
            if (observation.get("scoring_rule") or {}).get("version") != SHADOW_SCORING_VERSION:
                legacy_shadow_count += 1
                continue
            shadow_id = str(observation.get("shadow_observation_id") or "")
            if shadow_id in resolved_shadows:
                continue
            if shadow_id not in shadow_candidates:
                raise EconomicLearningIntegrityError("SHADOW_OUTCOME_CANDIDATE_REQUIRED")
            shadow_outcomes.append(observation)
            resolved_shadows.add(shadow_id)
    shadow_groups: dict[tuple[str, str], list[Decimal]] = {}
    for outcome in shadow_outcomes:
        try:
            value = Decimal(str(outcome.get("raw_return_pct")))
        except (InvalidOperation, TypeError, ValueError):
            continue
        shadow_groups.setdefault(
            (
                str(outcome.get("capital_sleeve") or ""),
                str(outcome.get("method_family") or "UNCLASSIFIED"),
            ),
            [],
        ).append(value)
    return {
        "schema": "CODEX_ECONOMIC_LEARNING_PROJECTION_V1",
        "calculation_version": "DAY1_ECONOMIC_EVIDENCE_V2",
        "as_of_utc": None if as_of_utc is None else as_of_utc.isoformat().replace("+00:00", "Z"),
        "status": "ADVISORY_OBSERVATION_ONLY",
        "actual": {
            "source_event_type": "MODEL_FILL_IMPORTED",
            "families": families,
            "closed_trade_count": len(completed),
            "closed_trades": completed,
            "pending_closed_trade_count": len(pending_closed),
            "pending_closed_trades": pending_closed,
            "open_position_count": len(positions),
            "open_positions": [
                {"capital_sleeve": key[0], "contract_identity_sha256": key[1],
                 "quantity": str(state["quantity"]), "unmatched": bool(state.get("unmatched")),
                 "pending_fee_count": state.get("pending_fees", 0)}
                for key, state in sorted(positions.items())
            ],
            "coverage": {
                "model_fill_count": len(fills),
                "commission_pending_fill_count": sum(fill.get("commission_status") != "KNOWN" for fill in fills),
                "known_fees_usd": _decimal_string(sum((Decimal(fill["commission_usd"]) for fill in fills), Decimal("0"))),
                "scored_fees_usd": _decimal_string(sum((Decimal(trade["fees_usd"]) for trade in completed), Decimal("0"))),
            },
        },
        "shadow": {
            "candidate_count": shadow_count,
            "scored_count": len(shadow_outcomes),
            "legacy_outcome_count": legacy_shadow_count,
            "pending_count": max(shadow_count - len(shadow_outcomes), 0),
            "families": [
                {
                    "capital_sleeve": sleeve,
                    "method_family": family,
                    "scored_count": len(values),
                    "average_raw_return_pct": str(
                        (sum(values, Decimal("0")) / len(values)).quantize(Decimal("0.0001"))
                    ),
                }
                for (sleeve, family), values in sorted(shadow_groups.items())
            ],
            "status": "OBSERVATIONAL_NON_FILL_EVIDENCE",
            "included_in_actual_pnl": False,
        },
        "exclusions": dict(sorted(exclusions.items())),
    }


def _table_exists(db: Any, table: str) -> bool:
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone() is not None


def _require_payload_integrity(
    raw_payload: Any, stored_sha256: Any, label: str
) -> dict[str, Any]:
    try:
        payload = json.loads(str(raw_payload))
    except (TypeError, json.JSONDecodeError) as exc:
        raise EconomicLearningIntegrityError(f"{label}_JSON_INVALID") from exc
    if not isinstance(payload, dict) or sha256_json(payload) != str(stored_sha256):
        raise EconomicLearningIntegrityError(f"{label}_PAYLOAD_HASH_MISMATCH")
    return payload


def _shadow_contract_identity(contract: dict[str, Any]) -> dict[str, Any]:
    """Keep canonical legs: a BAG's generic conId cannot identify a spread."""
    if not isinstance(contract, dict):
        return {}
    expiry = str(contract.get("expiry") or contract.get("lastTradeDateOrContractMonth") or "").strip()
    if contract.get("expiry") and contract.get("lastTradeDateOrContractMonth") and str(contract["expiry"]).strip() != str(contract["lastTradeDateOrContractMonth"]).strip():
        return {}
    try:
        raw_legs = contract.get("comboLegs") or contract.get("bag_legs") or ()
        if not isinstance(raw_legs, (tuple, list)) or any(not isinstance(leg, dict) for leg in raw_legs):
            return {}
        legs = tuple(CanonicalBagLeg(
            con_id=leg.get("conId", leg.get("con_id", 0)),
            ratio=leg.get("ratio", 0),
            action=str(leg.get("action") or "").upper(),
            exchange=str(leg.get("exchange") or ""),
        ) for leg in raw_legs)
        canonical = CanonicalContractIdentity(
            con_id=contract.get("conId", contract.get("con_id", 0)) or 0,
            security_type=str(contract.get("secType") or contract.get("security_type") or ""),
            currency=str(contract.get("currency") or ""),
            exchange=str(contract.get("exchange") or ""),
            primary_exchange=contract.get("primaryExchange") or contract.get("primary_exchange") or None,
            local_symbol=contract.get("localSymbol") or contract.get("local_symbol") or None,
            trading_class=contract.get("tradingClass") or contract.get("trading_class") or None,
            multiplier=contract.get("multiplier") or None,
            bag_legs=legs,
        )
        strike = Decimal(str(contract.get("strike") or "0"))
        if not strike.is_finite() or strike < 0:
            return {}
    except (InvalidOperation, TypeError, ValueError, OverflowError):
        return {}
    identity = {
        "symbol": str(contract.get("symbol") or "").strip().upper(),
        "secType": canonical.security_type,
        "conId": canonical.con_id,
        "expiry": expiry,
        "strike": format(strike.normalize(), "f"),
        "right": str(contract.get("right") or "").strip().upper(),
        "exchange": canonical.exchange,
        "currency": canonical.currency,
        "primaryExchange": canonical.primary_exchange or "",
        "localSymbol": canonical.local_symbol or "",
        "tradingClass": canonical.trading_class or "",
        "multiplier": "" if canonical.multiplier is None else format(canonical.multiplier.normalize(), "f"),
        "comboLegs": [leg.model_dump(mode="json") for leg in sorted(canonical.bag_legs, key=lambda leg: (leg.con_id, leg.ratio, leg.action, leg.exchange))],
    }
    return identity if identity["symbol"] else {}


def _shadow_quote_observation(data: dict[str, Any]) -> dict[str, Any] | None:
    """Accept only source time explicitly paired with the selected price."""
    identity = _shadow_contract_identity(data.get("contract") or {})
    try:
        captured = utc_datetime(data.get("captured_at_utc"))
    except (TypeError, ValueError, OverflowError):
        return None
    evidence = data.get("price_time_evidence")
    if not identity or data.get("market_data_type") != 1 or not isinstance(evidence, list):
        return None

    def positive(value: Any) -> Decimal | None:
        try:
            number = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            return None
        return number if number.is_finite() and number > 0 else None

    observations: list[dict[str, Any]] = []
    for item in evidence:
        if not isinstance(item, dict) or item.get("source") != "BROKER_PRICE_EVENT":
            continue
        try:
            market_time = utc_datetime(item.get("source_time_utc"))
        except (TypeError, ValueError, OverflowError):
            continue
        if not 0 <= (captured - market_time).total_seconds() <= 60:
            continue
        price: Decimal | None = None
        source = str(item.get("price_source") or "")
        if source == "last":
            price = positive(item.get("price"))
            if price != positive(data.get("last")):
                continue
        elif source == "bid_ask":
            bid, ask = positive(item.get("bid")), positive(item.get("ask"))
            if bid is None or ask is None or ask < bid or bid != positive(data.get("bid")) or ask != positive(data.get("ask")):
                continue
            price, source = (bid + ask) / 2, "midpoint"
        if price is None:
            continue
        observations.append({
            "observed_value": str(price), "price_source": source,
            "contract_identity": identity,
            "source_price_time_utc": market_time.isoformat().replace("+00:00", "Z"),
            "price_time_source": "BROKER_PRICE_EVENT",
            "captured_at_utc": captured.isoformat().replace("+00:00", "Z"),
            "market_data_type": 1,
        })
    return max(observations, key=lambda item: (item["source_price_time_utc"], item["price_source"] == "midpoint")) if observations else None


def _shadow_scoring_rule(horizon: Any, entry: dict[str, Any] | None) -> dict[str, Any] | None:
    """Translate only explicit elapsed durations, never infer a trading thesis."""
    if entry is None:
        return None
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:[-–]\s*(\d+(?:\.\d+)?)\s*)?(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?)\s*", str(horizon or ""), re.I)
    if match is None:
        return None
    unit = match[3].lower()
    scale = 86400 if unit.startswith("day") else 3600 if unit.startswith(("hour", "hr")) else 60 if unit.startswith(("minute", "min")) else 1
    lower = Decimal(match[1]) * scale
    upper = Decimal(match[2] or match[1]) * scale
    if lower <= 0 or upper < lower:
        return None
    # The deterministic, ex-ante observation window is stored with the candidate.
    # A single duration permits at most one hour (or 10% of its horizon) of lag.
    lag = min(Decimal("3600"), max(Decimal("60"), lower / 10)) if lower == upper else Decimal("0")
    try:
        start = utc_datetime(entry["source_price_time_utc"])
        window_start = start + timedelta(seconds=float(lower))
        window_end = start + timedelta(seconds=float(upper + lag))
    except (ValueError, OverflowError):
        return None
    return {
        "version": SHADOW_SCORING_VERSION, "clock_basis": "ELAPSED_UTC_TIME",
        "holding_horizon_seconds": str(lower), "maximum_horizon_seconds": str(upper),
        "window_start_utc": window_start.isoformat().replace("+00:00", "Z"),
        "window_end_utc": window_end.isoformat().replace("+00:00", "Z"),
        "maximum_quote_age_seconds": 60,
        "outcome_kind": "GROSS_PRICE_MOVEMENT_NOT_EXECUTABLE_PNL",
    }


def _registry_contract_matches_owner(contract: dict[str, Any], owner: Any, contract_id: int) -> bool:
    if owner is None or int(owner.contract.con_id) != int(contract_id):
        return False
    attributes = dict(contract.get("attributes") or {})
    values = {**contract, **attributes}
    checks = (
        (str(values.get("secType") or "").upper(), str(owner.contract.security_type).upper()),
        (str(values.get("currency") or "").upper(), str(owner.contract.currency).upper()),
        (str(values.get("exchange") or "").upper(), str(owner.contract.exchange).upper()),
        (str(values.get("localSymbol") or "").upper(), str(owner.contract.local_symbol or "").upper()),
        (str(values.get("tradingClass") or "").upper(), str(owner.contract.trading_class or "").upper()),
    )
    return all(left == right for left, right in checks)


def _decimal_string(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01")))


def _exact_money_string(value: Decimal) -> str:
    """Individual evidence preserves sub-cent economics before aggregation."""
    return format(value, "f") if value.as_tuple().exponent < -2 else format(value, ".2f")


def persist_regret_record(db: Any, record: dict[str, Any]) -> str:
    if record.get("schema") not in {REGRET_SCHEMA, NO_CANDIDATE_SCHEMA}:
        raise ValueError("unknown observation schema for persistence")
    event_id = str(new_uuid7())
    payload = {
        "decision_cycle_id": record.get("decision_cycle_id", ""),
        "invocation_id": "observation-only",
        "observation": record,
    }
    encoded = canonical_bytes(payload).decode("utf-8")
    db.execute(
        "INSERT INTO autonomous_research_events("
        "event_id,decision_cycle_id,invocation_id,round_index,event_type,"
        "payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (
            event_id,
            str(record.get("decision_cycle_id", "")),
            "observation-only",
            0,
            "regret_observation"
            if record["schema"] == REGRET_SCHEMA
            else "no_identifiable_rejected_candidate",
            encoded,
            sha256_json(payload),
            _utc_now(),
        ),
    )
    return event_id


def load_regret_records(db_path: Any) -> list[dict[str, Any]]:
    from pathlib import Path

    path = Path(db_path)
    if not path.exists():
        return []
    connection = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            "SELECT payload_json FROM autonomous_research_events "
            "WHERE event_type='regret_observation' ORDER BY created_at_utc, rowid"
        ).fetchall()
    finally:
        connection.close()

    records: list[dict[str, Any]] = []
    for (raw_payload,) in rows:
        try:
            payload = json.loads(str(raw_payload))
        except json.JSONDecodeError:
            continue
        observation = (
            payload.get("observation") if isinstance(payload, dict) else None
        )
        if isinstance(observation, dict):
            records.append(observation)
    return records
def _money_str(value: Any) -> str:
    from decimal import Decimal, InvalidOperation

    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return "unavailable"
    if not parsed.is_finite():
        return "unavailable"
    return str(parsed.quantize(Decimal("0.01")))


def _ratio(numerator: Any, denominator: Any) -> str:
    from decimal import Decimal, InvalidOperation

    try:
        num = Decimal(str(numerator))
        den = Decimal(str(denominator))
    except (InvalidOperation, TypeError, ValueError):
        return "unavailable"
    if den == 0 or not num.is_finite() or not den.is_finite():
        return "unavailable"
    return str((num / den).quantize(Decimal("0.01")))



def _closed_trade_pnls(fills: list[dict[str, Any]] | None) -> list[Any]:
    """Per-closed-trade P&L from the ledger's own validated fill events.

    Ruling U3: no new accounting engine. This is simple aggregation over
    the same append-only BROKER_FILL events the AutonomousExperimentLedger
    already accepts; a contract contributes a closed-trade P&L only when
    its signed quantity returns to exactly zero (full round trip), using
    weighted average open cost. Partial closes are NOT split into multiple
    realized trades — that would require lot accounting the ledger does
    not provide.
    """

    from decimal import Decimal

    if not fills:
        return []
    by_contract: dict[int, list[dict[str, Any]]] = {}
    for fill in fills:
        contract = fill.get("contract") or {}
        contract_id = int(contract.get("conId") or fill.get("contract_id") or 0)
        by_contract.setdefault(contract_id, []).append(fill)

    closed: list[Decimal] = []
    for contract_id in sorted(by_contract):
        open_qty = Decimal("0")
        open_cost = Decimal("0")
        realized = Decimal("0")
        commissions = Decimal("0")
        for fill in by_contract[contract_id]:
            side = str(fill.get("side") or fill.get("action") or "").upper()
            quantity = abs(Decimal(str(fill.get("quantity") or fill.get("shares") or "0")))
            price = Decimal(str(fill.get("price") or "0"))
            multiplier = Decimal(str((fill.get("contract") or {}).get("multiplier") or fill.get("multiplier") or "1"))
            commission = Decimal(str(fill.get("commission") or "0"))
            commissions += commission
            signed = quantity if side == "BUY" else -quantity
            if open_qty == 0 or (open_qty > 0) == (signed > 0):
                open_qty += signed
                open_cost += quantity * price * multiplier
            else:
                closing = min(quantity, abs(open_qty))
                avg_cost = open_cost / abs(open_qty) if open_qty != 0 else Decimal("0")
                direction = Decimal("1") if open_qty > 0 else Decimal("-1")
                proceeds = closing * price * multiplier
                basis = closing * avg_cost
                realized += (proceeds - basis) * direction
                open_qty += direction * closing * Decimal("-1")
                open_cost -= closing * avg_cost
                if open_cost < 0:
                    open_cost = Decimal("0")
                leftover = quantity - closing
                if open_qty == 0:
                    # A crossing execution splits its fee proportionally between
                    # the closing cycle and the newly opened opposite position.
                    opening_fee = commission * leftover / quantity if leftover else Decimal("0")
                    closed.append(realized - (commissions - opening_fee))
                    realized = Decimal("0")
                    commissions = opening_fee
                if leftover > 0:
                    open_qty = leftover if signed > 0 else -leftover
                    open_cost = leftover * price * multiplier
    return closed


def build_risk_diagnostics(state: Any, *, fills: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Observational risk diagnostics from an existing ledger projection.

    Ruling U3 (user correction 2026-09-23): continuous metrics only — no
    invented threshold flags, no labels from magic percentages. Metrics the
    current ledger state cannot support honestly are reported as
    "unavailable" instead of being estimated. These numbers exist to
    interpret terminal results; they are diagnostics only and are never
    consumed by validation, sizing or authorization paths.
    """

    from decimal import Decimal

    allocation = getattr(state, "allocation", None)
    equity = getattr(state, "equity", None)
    positions = tuple(getattr(state, "positions", ()) or ())
    fees = getattr(state, "fees", None)
    drawdown = getattr(state, "drawdown", None)

    closed_pnls = _closed_trade_pnls(fills)
    pending_commissions = sum(
        fill.get("commission_status") == "PENDING" or fill.get("commission") in (None, "")
        for fill in (fills or ())
    )
    known_fill_fees = sum((Decimal(str(fill.get("commission") or "0")) for fill in (fills or ())), Decimal("0"))

    traded_notional = Decimal("0")
    if fills is not None:
        for fill in fills:
            quantity = abs(
                Decimal(str(fill.get("quantity") or fill.get("shares") or "0"))
            )
            price = Decimal(str(fill.get("price") or "0"))
            multiplier = Decimal(
                str(
                    (fill.get("contract") or {}).get("multiplier")
                    or fill.get("multiplier")
                    or "1"
                )
            )
            traded_notional += quantity * price * multiplier

    wins = [pnl for pnl in closed_pnls if pnl > 0]
    losses = [pnl for pnl in closed_pnls if pnl < 0]
    win_total = sum(wins, Decimal("0"))
    loss_total = sum((abs(p) for p in losses), Decimal("0"))
    largest_win = max(wins, default=Decimal("0"))
    largest_loss = max((abs(p) for p in losses), default=Decimal("0"))
    realized = sum(closed_pnls, Decimal("0"))

    open_cycle_result = (
        Decimal(str(equity or "0"))
        - Decimal(str(allocation or "0"))
        - realized
    )
    unrealized = open_cycle_result if positions else Decimal("0")
    reconciliation_difference = open_cycle_result if not positions else None

    gross = sum(
        (abs(Decimal(str(getattr(p, "market_value", "0")))) for p in positions),
        Decimal("0"),
    )
    net = sum(
        (Decimal(str(getattr(p, "market_value", "0"))) for p in positions),
        Decimal("0"),
    )
    largest_position_value = max(
        (abs(Decimal(str(getattr(p, "market_value", "0")))) for p in positions),
        default=Decimal("0"),
    )

    if wins and losses:
        payoff_asymmetry = _ratio(win_total / len(wins), loss_total / len(losses))
    else:
        payoff_asymmetry = "unavailable"
    profit_concentration = (
        _ratio(largest_win, win_total) if win_total > 0 else "unavailable"
    )

    if fills is None or pending_commissions:
        # Without the ledger's fill events, per-trade realized P&L cannot be
        # computed honestly. Report unavailable rather than relabeling
        # equity drift as unrealized P&L or fabricating trade counts.
        realized_str = "unavailable"
        unrealized_str = "unavailable"
        win_count: object = "unavailable"
        loss_count: object = "unavailable"
        largest_winner_str = "unavailable"
        largest_loser_str = "unavailable"
        payoff_asymmetry = "unavailable"
        profit_concentration = "unavailable"
        turnover = "unavailable"
    else:
        realized_str = _money_str(realized)
        unrealized_str = _money_str(unrealized)
        win_count = len(wins)
        loss_count = len(losses)
        largest_winner_str = _money_str(largest_win)
        largest_loser_str = _money_str(largest_loss)
        turnover = (
            _ratio(traded_notional, allocation)
            if traded_notional > 0
            else "0.00"
        )

    return {
        "schema": RISK_DIAGNOSTICS_SCHEMA,
        "diagnostic_status": "OBSERVATION_ONLY",
        "current_equity": _money_str(equity),
        "realized_pnl": realized_str,
        "unrealized_pnl": unrealized_str,
        "unrealized_pnl_basis": "OPEN_CYCLE_NET_RESIDUAL_INCLUDING_COSTS" if positions else "NO_OPEN_POSITION",
        "commission_pending_fill_count": pending_commissions,
        "known_fill_fees_usd": _money_str(known_fill_fees) if fills is not None else "unavailable",
        "fees_reconciliation_difference_usd": _money_str(Decimal(str(fees or "0")) - known_fill_fees) if fills is not None else "unavailable",
        "reconciliation_difference_usd": _money_str(reconciliation_difference) if fills is not None and not pending_commissions and reconciliation_difference is not None else "unavailable",
        "max_drawdown": _money_str(drawdown),
        "equity_variability": "unavailable",
        "gross_exposure": _money_str(gross),
        "net_exposure": _money_str(net),
        "turnover": turnover,
        "win_count": win_count,
        "loss_count": loss_count,
        "payoff_asymmetry": payoff_asymmetry,
        "largest_winner_contribution": largest_winner_str,
        "largest_loser_contribution": largest_loser_str,
        "profit_concentration": profit_concentration,
        "time_under_water": "unavailable",
        "largest_position_fraction": _ratio(largest_position_value, gross),
        "peak_gross_exposure_ratio": _ratio(gross, allocation),
        "capital_utilization": _ratio(gross, allocation),
    }


REGRET_OUTCOME_SCHEMA = "CODEX_REGRET_OUTCOME_V1"
ANALYTICAL_FAILURE_SCHEMA = "CODEX_ANALYTICAL_OBSERVER_FAILURE_V1"
RISK_DIAGNOSTICS_EVENT = "risk_diagnostics"


def extract_regret_observations(
    outcome: Any, *, rejection_mechanism: str, decision_cycle_id: str = ""
) -> list[dict[str, Any]]:
    """Extract regret observations from a REAL cycle transcript.

    Only identifiable candidates that were actually proposed and then
    rejected by observable validation evidence produce records. Nothing is
    fabricated: no proposal, no rejection evidence, no record. This
    function is pure analysis over the in-memory transcript and never
    touches the broker, risk, sizing or authorization.
    """

    records: list[dict[str, Any]] = []
    transcripts = list(getattr(outcome, "transcript", ()) or ())
    validations: dict[int, dict[str, Any]] = {}
    for event in transcripts:
        if event.get("type") != "proposal_validation":
            continue
        payload = dict(event.get("payload") or {})
        if payload.get("passed") is False:
            validations[int(event.get("round") or 0)] = payload

    for event in transcripts:
        if event.get("type") != "model_turn":
            continue
        payload = dict(event.get("payload") or {})
        if str(payload.get("decision") or "") != "PROPOSE_TRADE":
            continue
        proposal = payload.get("proposal")
        if not isinstance(proposal, dict):
            continue
        symbol = str(proposal.get("symbol") or "").strip().upper()
        if not symbol:
            continue
        round_index = int(event.get("round") or 0)
        validation = validations.get(round_index)
        if validation is None:
            continue
        reasons = tuple(str(code) for code in (validation.get("reason_codes") or ()))
        if not reasons:
            continue
        ex_ante_evidence = {
            "proposal": {
                key: str(value)
                for key, value in proposal.items()
                if key
                in (
                    "symbol",
                    "sec_type",
                    "direction",
                    "action",
                    "quantity",
                    "order_type",
                    "limit_price",
                    "expiry",
                    "strike",
                    "right",
                    "maximum_loss",
                    "loss_is_bounded",
                    "entry_condition",
                    "thesis",
                    "catalyst",
                )
            },
            "broker_evidence": {
                key: value
                for key, value in dict(validation.get("broker_evidence") or {}).items()
                if isinstance(value, (str, int, float, bool))
            },
        }
        if not ex_ante_evidence["broker_evidence"]:
            ex_ante_evidence["broker_evidence"] = {
                "validation_passed": False
            }
        records.append(
            build_regret_record(
                decision_cycle_id=str(decision_cycle_id),
                candidate={
                    "symbol": symbol,
                    "sec_type": str(proposal.get("sec_type") or ""),
                },
                ex_ante_evidence=ex_ante_evidence,
                rejection_reason_codes=reasons,
                rejection_mechanism=rejection_mechanism,
            )
        )
    return records


def _cycle_id_from_transcript(transcripts: list[dict[str, Any]]) -> str:
    for event in transcripts:
        cycle = event.get("decision_cycle_id")
        if cycle:
            return str(cycle)
    return ""


def _observation_from_row(raw_payload: str) -> dict[str, Any] | None:
    try:
        payload = json.loads(str(raw_payload))
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    observation = payload.get("observation")
    return observation if isinstance(observation, dict) else None


def load_pending_regret_records(db: Any) -> list[dict[str, Any]]:
    """Regret records with no ex-post outcome yet (read-only structural read)."""

    rows = db.execute(
        "SELECT payload_json FROM autonomous_research_events "
        "WHERE event_type='regret_observation' ORDER BY created_at_utc, rowid"
    ).fetchall()
    resolved = load_resolved_regret_record_ids(db)
    pending: list[dict[str, Any]] = []
    for (raw_payload,) in rows:
        observation = _observation_from_row(raw_payload)
        if observation is None:
            continue
        record_id = str(observation.get("record_id") or "")
        if not record_id or record_id in resolved:
            continue
        pending.append(observation)
    return pending


def load_resolved_regret_record_ids(db: Any) -> set[str]:
    """Regret record ids closed by their first canonical ex-post outcome."""

    rows = db.execute(
        "SELECT payload_json FROM autonomous_research_events "
        "WHERE event_type='regret_outcome'"
    ).fetchall()
    resolved: set[str] = set()
    for (raw_payload,) in rows:
        observation = _observation_from_row(raw_payload)
        if observation is None:
            continue
        record_id = str(observation.get("regret_record_id") or "")
        if record_id:
            resolved.add(record_id)
    return resolved


def load_regret_outcome_source_keys(db: Any) -> set[str]:
    """Already-persisted (regret_record_id, source_event_sha256) keys."""

    rows = db.execute(
        "SELECT payload_json FROM autonomous_research_events "
        "WHERE event_type='regret_outcome'"
    ).fetchall()
    keys: set[str] = set()
    for (raw_payload,) in rows:
        observation = _observation_from_row(raw_payload)
        if observation is None:
            continue
        keys.add(_outcome_source_key(observation))
    return keys


def _outcome_source_key(observation: dict[str, Any]) -> str:
    return "{record}:{source}".format(
        record=str(observation.get("regret_record_id") or ""),
        source=str(observation.get("source_event_sha256") or ""),
    )


def match_post_outcome_observations(
    pending: list[dict[str, Any]],
    transcript: list[dict[str, Any]],
    *,
    current_cycle_id: str,
) -> list[dict[str, Any]]:
    """Match pending regrets against ALREADY-OBSERVED tool results.

    Strictly observational: this never requests market data, never calls
    the broker and never executes research. It only consumes results that
    the runtime legitimately observed in the current cycle's transcript.
    A cycle can never resolve its own rejection (same-cycle filter).
    """

    matches: list[dict[str, Any]] = []
    for event in transcript:
        if event.get("type") != "research_result":
            continue
        payload = dict(event.get("payload") or {})
        if str(payload.get("tool") or "") != "QUOTE":
            continue
        if payload.get("success") is not True:
            continue
        data = dict(payload.get("data") or {})
        contract = dict(data.get("contract") or {})
        observed_symbol = str(contract.get("symbol") or "").strip().upper()
        if not observed_symbol:
            continue
        price, price_source = _observable_quote_price(data)
        if price is None:
            continue
        source_event = {
            "type": "research_result",
            "decision_cycle_id": str(current_cycle_id),
            "round": event.get("round"),
            "tool": "QUOTE",
            "symbol": observed_symbol,
            "price": price,
            "price_source": price_source,
            "request_id": str(payload.get("request_id") or ""),
        }
        for record in pending:
            candidate = dict(record.get("candidate") or {})
            record_symbol = str(candidate.get("symbol") or "").strip().upper()
            if record_symbol != observed_symbol:
                continue
            if str(record.get("decision_cycle_id") or "") == str(current_cycle_id):
                continue
            matches.append(
                {
                    "schema": REGRET_OUTCOME_SCHEMA,
                    "regret_record_id": str(record.get("record_id") or ""),
                    "decision_cycle_id": str(record.get("decision_cycle_id") or ""),
                    "observed_at_utc": _utc_now(),
                    "observed_symbol": observed_symbol,
                    "observed_value": price,
                    "price_source": price_source,
                    "source_event_sha256": sha256_json(source_event),
                    "sample_size": 1,
                    "repeated_mechanism": bool(record.get("repeated_mechanism")),
                    "policy_status": "OBSERVATION",
                }
            )
    return matches


def _observable_quote_price(data: dict[str, Any]) -> tuple[str | None, str]:
    from decimal import Decimal, InvalidOperation

    def _finite(value: Any) -> Decimal | None:
        try:
            parsed = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            return None
        return parsed if parsed.is_finite() and parsed > 0 else None

    last = _finite(data.get("last"))
    if last is not None:
        return str(last), "last"
    bid = _finite(data.get("bid"))
    ask = _finite(data.get("ask"))
    if bid is not None and ask is not None and bid <= ask:
        return str((bid + ask) / 2), "mid"
    return None, ""


def persist_regret_outcome(db: Any, observation: dict[str, Any]) -> str:
    if observation.get("schema") != REGRET_OUTCOME_SCHEMA:
        raise ValueError("unknown regret outcome schema for persistence")
    event_id = str(new_uuid7())
    payload = {
        "decision_cycle_id": str(observation.get("decision_cycle_id") or ""),
        "invocation_id": "observation-only",
        "observation": observation,
    }
    db.execute(
        "INSERT INTO autonomous_research_events("
        "event_id,decision_cycle_id,invocation_id,round_index,event_type,"
        "payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (
            event_id,
            str(observation.get("decision_cycle_id") or ""),
            "observation-only",
            0,
            "regret_outcome",
            canonical_bytes(payload).decode("utf-8"),
            sha256_json(payload),
            _utc_now(),
        ),
    )
    return event_id


def persist_analytical_failure(
    db: Any, *, stage: str, error_class: str, decision_cycle_id: str
) -> str:
    """Sanitized note when the analytical observer itself fails.

    Only the observer's own analysis failures land here — never structural
    SQLite/ledger/identity/authorization errors, which keep propagating.
    The note carries stage + error class only; no raw messages or
    tracebacks are persisted.
    """

    event_id = str(new_uuid7())
    note = {
        "schema": ANALYTICAL_FAILURE_SCHEMA,
        "stage": str(stage),
        "error_class": str(error_class),
        "decision_cycle_id": str(decision_cycle_id),
        "timestamp_utc": _utc_now(),
        "authoritative": False,
    }
    payload = {
        "decision_cycle_id": str(decision_cycle_id),
        "invocation_id": "observation-only",
        "observation": note,
    }
    db.execute(
        "INSERT INTO autonomous_research_events("
        "event_id,decision_cycle_id,invocation_id,round_index,event_type,"
        "payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (
            event_id,
            str(decision_cycle_id),
            "observation-only",
            0,
            "analytical_observer_failure",
            canonical_bytes(payload).decode("utf-8"),
            sha256_json(payload),
            _utc_now(),
        ),
    )
    return event_id


def persist_risk_diagnostics(
    db: Any,
    *,
    decision_cycle_id: str,
    invocation_id: str,
    rounds: int,
    diagnostics: dict[str, Any],
) -> str:
    event_id = str(new_uuid7())
    payload = {
        "decision_cycle_id": str(decision_cycle_id),
        "invocation_id": str(invocation_id),
        "rounds": int(rounds),
        "observation": diagnostics,
    }
    db.execute(
        "INSERT INTO autonomous_research_events("
        "event_id,decision_cycle_id,invocation_id,round_index,event_type,"
        "payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
        (
            event_id,
            str(decision_cycle_id),
            str(invocation_id),
            int(rounds),
            RISK_DIAGNOSTICS_EVENT,
            canonical_bytes(payload).decode("utf-8"),
            sha256_json(payload),
            _utc_now(),
        ),
    )
    return event_id
