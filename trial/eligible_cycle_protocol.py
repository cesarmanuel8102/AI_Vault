"""Offline V3 scoring for prospectively registered eligible Day1 cycles."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any

from ibkr_paper_30d.screener_trial.counterfactual import score_case
from ibkr_paper_30d.screener_trial.protocol import (
    PROTOCOL_V2,
    file_sha256,
    load_protocol,
    protocol_sha256,
    write_protocol,
)
from ibkr_paper_30d.screener_trial.runner import _arm_order, _include_aa, sleeve_eligibility
from ibkr_paper_30d.screener_trial.screener import _timestamp
from ibkr_paper_30d.screener_trial.snapshot import open_live_ro, pair_eligibility
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from trial.synthetic_pair_proof import _strict_object


ROOT = Path(__file__).resolve().parents[1]
V2_SHA256 = "1a950ab3d6634c884a592321949578278d6f8aff9de34098fb0ed2faa74adaae"
V3_SCHEMA = "DAY1_SCREENER_SHADOW_TRIAL_PROTOCOL_V3"
SLEEVES = ("regular", "continuous")
ARMS = ("A", "B", "C", "AA")
COMPARISONS = (("A", "B"), ("C", "A"), ("C", "B"), ("A", "AA"))


def build_protocol_v3(v2: dict[str, Any]) -> dict[str, Any]:
    if (v2.get("schema") != PROTOCOL_V2 or v2.get("live_enabled") is not False
            or v2.get("protocol_sha256") != V2_SHA256 or protocol_sha256(v2) != V2_SHA256):
        raise ValueError("FROZEN_V2_REQUIRED")
    protocol = {
        "schema": V3_SCHEMA,
        "parent_protocol_sha256": V2_SHA256,
        "evaluator_sha256": file_sha256(__file__),
        "mode": "SYNTHETIC_FIXTURE",
        "live_enabled": False,
        "arms": v2["arms"],
        "ceilings": v2["ceilings"],
        "scoring": {
            "metric": "AFTER_COST_NET_USD_PER_PROSPECTIVELY_ELIGIBLE_CYCLE",
            "horizons": v2["scoring"]["horizons"],
            "primary_horizon": "1h",
            "normalized_notional_usd": v2["scoring"]["normalized_notional_usd"],
            "max_entries_per_arm_and_sleeve": 1,
            "minimum_regular_priority_instruments": 50,
            "ranking_coverage": v2["screener"]["coverage_note"],
            "mechanical_reference": "top eligible direct entry per sleeve",
            "zero_exposure_evidence": "confirmed no new exposure and no unvalued existing exposure",
            "missing_economic_evidence": "indeterminate, counted in eligible denominator",
        },
    }
    return {**protocol, "protocol_sha256": protocol_sha256(protocol)}


def load_protocol_v3(path: str | Path, v2: dict[str, Any]) -> dict[str, Any]:
    protocol = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_strict_object)
    if protocol != build_protocol_v3(v2):
        raise ValueError("V3_PROTOCOL_MISMATCH")
    return protocol


def _validate_cycle(cycle: dict, v2: dict) -> tuple[dict, list[str]]:
    eligibility = cycle["eligibility"]
    cycle_id = eligibility.get("cycle_id")
    flags = eligibility.get("sleeves") or {}
    if (not isinstance(cycle_id, str) or not cycle_id.strip() or set(flags) != set(SLEEVES)
            or any(type(flags[name]) is not bool for name in SLEEVES) or not any(flags.values())):
        raise ValueError("ELIGIBILITY_INVALID")
    digest = cycle.get("eligibility_sha256")
    if digest != protocol_sha256(eligibility):
        raise ValueError("ELIGIBILITY_HASH_MISMATCH")
    for key in ("bundle_sha256", "ranking_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", str(eligibility.get(key, ""))):
            raise ValueError("FROZEN_INPUT_IDENTITY_REQUIRED")
    source_time, frozen = (_timestamp(eligibility.get(key)) for key in ("input_utc", "frozen_utc"))
    if (source_time is None or frozen is None
            or not 0 <= (frozen - source_time).total_seconds() <= v2["snapshot"]["max_bundle_age_s"]):
        raise ValueError("ELIGIBILITY_TIME_INVALID")
    symbols = eligibility.get("regular_priority_pass_symbols")
    if not isinstance(symbols, list) or any(not isinstance(s, str) or not s.strip() for s in symbols):
        raise ValueError("COVERAGE_SYMBOLS_INVALID")

    assigned = _arm_order(cycle_id, v2)
    if _include_aa(cycle_id, v2):
        assigned.insert(assigned.index("A") + 1, "AA")
    assigned.append("C")
    if set(cycle["arms"]) - set(assigned):
        raise ValueError("UNASSIGNED_ARM")
    previous_terminal = frozen
    starts = {}
    for arm in assigned:
        if arm not in cycle["arms"]:
            continue
        observed = cycle["arms"][arm]
        if observed.get("eligibility_sha256") != digest:
            raise ValueError("ARM_ELIGIBILITY_BINDING_MISMATCH")
        started, terminal = (_timestamp(observed.get(key)) for key in ("started_utc", "terminal_utc"))
        if started is None or terminal is None or not previous_terminal <= started <= terminal:
            raise ValueError("ARM_TIME_INVALID")
        starts[arm] = started
        previous_terminal = terminal
        for sleeve, observation in observed["sleeves"].items():
            if not flags.get(sleeve):
                raise ValueError("OUTCOME_FOR_INELIGIBLE_SLEEVE")
            decision = observation.get("decision")
            decisions = {"PROPOSED", "FAILED", "NO_ENTRY"} if arm == "C" else {"PROPOSED", "FAILED", "NO_TRADE", "TIMEOUT"}
            if decision not in decisions:
                raise ValueError("SLEEVE_OUTCOME_INVALID")
            if decision == "PROPOSED":
                case = observation.get("case")
                at = _timestamp(case.get("decision_utc")) if isinstance(case, dict) else None
                if at is None or not started <= at <= terminal:
                    raise ValueError("PROPOSAL_TIME_INVALID")
            elif observation.get("case") is not None or observation.get("exit_quotes"):
                raise ValueError("NON_PROPOSAL_HAS_PRICE_EVIDENCE")
    if "A" in starts and "B" in starts:
        gap = abs((starts["A"] - starts["B"]).total_seconds())
        if gap > v2["pairing"]["non_comparable_start_gap_s"]:
            raise ValueError("PAIR_START_GAP_EXCEEDED")
    return eligibility, assigned


def _observation(arm: dict, sleeve: str, input_utc: str, horizon: str, v2: dict) -> dict:
    outcome = (arm.get("sleeves") or {}).get(sleeve)
    if outcome is None:
        return {"decision": "MISSING", "net": None, "price_compatible": False, "latency_s": None,
                "reason": "ARM_OR_SLEEVE_OUTCOME_MISSING"}
    decision = outcome["decision"]
    seconds = (_timestamp(arm["terminal_utc"]) - _timestamp(input_utc)).total_seconds()
    result = {"decision": decision, "net": None, "price_compatible": False, "latency_s": seconds,
              "reason": "UNVALUED_OR_UNCONFIRMED_EXPOSURE"}
    existing_exposure_known = outcome.get("existing_exposure") in {"NONE", "VALUED"}
    if decision == "PROPOSED":
        case = outcome["case"]
        entry = score_case(case, "1h", None, v2, synthetic=True)
        result["price_compatible"] = entry["reason"] == "HORIZON_QUOTE_MISSING"
        if existing_exposure_known:
            scored = score_case(case, horizon, (outcome.get("exit_quotes") or {}).get(horizon), v2, synthetic=True)
            result["net"] = scored["net_usd"]
            result["reason"] = scored["reason"]
    elif decision in {"NO_TRADE", "TIMEOUT", "NO_ENTRY"}:
        if existing_exposure_known and outcome.get("new_exposure") == "CONFIRMED_NONE":
            result.update(net="0", reason="CONFIRMED_NO_NEW_EXPOSURE")
    else:
        result["reason"] = "PROVIDER_OR_ARM_FAILURE"
    return result


def _summary(rows: list[dict]) -> dict:
    known = [Decimal(row["net"]) for row in rows if row["net"] is not None]
    count = len(rows)
    totals = Counter(row["decision"] for row in rows)
    latencies = [row["latency_s"] for row in rows if row["latency_s"] is not None]
    return {
        "eligible_cycles": count,
        "terminal_observations": len(latencies),
        "valid_no_trade": totals["NO_TRADE"],
        "proposals": totals["PROPOSED"],
        "timeouts": totals["TIMEOUT"],
        "other_failures": totals["FAILED"],
        "missing": totals["MISSING"],
        "indeterminate": count - len(known),
        "price_compatible_opportunities": sum(row["price_compatible"] for row in rows),
        "price_compatible_per_eligible_cycle": sum(row["price_compatible"] for row in rows) / count if count else None,
        "known_net_usd": str(sum(known)) if known else None,
        "mean_net_usd_per_eligible_cycle": str(sum(known) / count) if known and len(known) == count else None,
        "mean_input_to_terminal_seconds": sum(latencies) / len(latencies) if latencies else None,
    }


def _comparison(rows: list[dict], a: str, b: str) -> dict:
    paired = [row for row in rows if a in row and b in row]
    differences = [
        Decimal(row[b]["net"]) - Decimal(row[a]["net"])
        for row in paired if row[a]["net"] is not None and row[b]["net"] is not None
    ]
    return {
        "eligible_cycles": len(paired),
        "known_pair_count": len(differences),
        "indeterminate_pair_count": len(paired) - len(differences),
        "only_a_price_compatible": sum(row[a]["price_compatible"] and not row[b]["price_compatible"] for row in paired),
        "only_b_price_compatible": sum(row[b]["price_compatible"] and not row[a]["price_compatible"] for row in paired),
        "mean_net_usd_per_eligible_cycle": (
            str(sum(differences) / len(paired)) if differences and len(differences) == len(paired) else None
        ),
        "diagnostic_known_pairs_mean_usd": str(sum(differences) / len(differences)) if differences else None,
    }


def evaluate_batch(package: dict[str, Any], protocol: dict[str, Any], v2: dict[str, Any]) -> dict[str, Any]:
    if protocol != build_protocol_v3(v2) or package.get("protocol_sha256") != protocol["protocol_sha256"]:
        raise ValueError("V3_PROTOCOL_MISMATCH")
    if package.get("schema") != "DAY1_SCREENER_ELIGIBLE_CYCLE_INPUT_V3" or package.get("mode") != "SYNTHETIC_FIXTURE":
        raise ValueError("SYNTHETIC_FIXTURE_REQUIRED")
    horizons = protocol["scoring"]["horizons"]
    minimum = protocol["scoring"]["minimum_regular_priority_instruments"]
    by_sleeve: dict[str, list[dict]] = {sleeve: [] for sleeve in SLEEVES}
    coverage = []
    seen = set()
    for cycle in package["cycles"]:
        eligibility, assigned = _validate_cycle(cycle, v2)
        cycle_id = eligibility["cycle_id"]
        if cycle_id in seen:
            raise ValueError("DUPLICATE_CYCLE")
        seen.add(cycle_id)
        if eligibility["sleeves"]["regular"]:
            coverage.append(len({s.strip().upper() for s in eligibility["regular_priority_pass_symbols"]}))
        for sleeve in SLEEVES:
            if not eligibility["sleeves"][sleeve]:
                continue
            by_sleeve[sleeve].append({
                horizon: {
                    arm: _observation(cycle["arms"].get(arm, {}), sleeve, eligibility["input_utc"], horizon, v2)
                    for arm in assigned
                }
                for horizon in horizons
            })

    results = {}
    for sleeve, cycles in by_sleeve.items():
        summary = {}
        for horizon in horizons:
            rows = [cycle[horizon] for cycle in cycles]
            summary[horizon] = {
                "arms": {arm: _summary([row[arm] for row in rows if arm in row]) for arm in ARMS},
                **{f"{b}_minus_{a}": _comparison(rows, a, b) for a, b in COMPARISONS},
            }
        results[sleeve] = {"eligible_cycles": len(cycles), "horizons": summary}
    return {
        "schema": "DAY1_SCREENER_ELIGIBLE_CYCLE_REPORT_V3",
        "mode": "SYNTHETIC_FIXTURE",
        "protocol_sha256": protocol["protocol_sha256"],
        "fixture_sha256": protocol_sha256(package),
        "actual_economic_result": None,
        "actual_broker_calls": 0,
        "actual_model_calls": 0,
        "regular_priority_pass": {"eligible_cycles": len(coverage), "met_minimum": sum(n >= minimum for n in coverage),
                                  "minimum_distinct": minimum},
        "sleeves": results,
    }


def check_day1_capture(path: str | Path, *, now: datetime, v2: dict[str, Any]) -> dict[str, Any]:
    """Inspect eligibility only. A positive result cannot authorize a live pair."""
    base = {"live_enabled": False, "model_calls": 0, "broker_calls": 0}
    with closing(open_live_ro(path)) as db:
        row = db.execute(
            "SELECT b.decision_cycle_id, b.payload_json, b.payload_sha256, r.payload_json, r.created_at_utc "
            "FROM trader_results r JOIN trader_invocations i ON i.invocation_id=r.invocation_id "
            "JOIN trader_input_bundles b ON b.bundle_id=i.bundle_id "
            "WHERE r.accepted=1 AND r.decision_cycle_id=b.decision_cycle_id "
            "AND i.decision_cycle_id=b.decision_cycle_id "
            "ORDER BY r.created_at_utc DESC LIMIT 1"
        ).fetchone()
    if row is None:
        return {**base, "status": "BLOCK", "reason_codes": ["NO_ACCEPTED_DAY1_BUNDLE"]}
    cycle_id, bundle_json, digest, decision_json, accepted_utc = row
    bundle = TraderInputBundle.model_validate_json(bundle_json)
    if bundle.sha256 != digest or bundle.decision_cycle_id != cycle_id:
        raise ValueError("DAY1_BUNDLE_IDENTITY_MISMATCH")
    _, reasons = pair_eligibility(bundle, now, max_age_s=v2["snapshot"]["max_bundle_age_s"])
    flags = sleeve_eligibility(bundle)
    if not any(flags.values()) and "NO_ELIGIBLE_SLEEVE" not in reasons:
        reasons.append("NO_ELIGIBLE_SLEEVE")
    accepted_at, input_at = _timestamp(accepted_utc), _timestamp(bundle.utc_timestamp)
    if accepted_at is None or input_at is None or now.tzinfo is None or not input_at <= accepted_at <= now:
        reasons.append("ACCEPTED_TIMESTAMP_INVALID")
    if json.loads(decision_json).get("decision") not in {"NO_TRADE", "MONITOR_POSITION"}:
        reasons.append("DAY1_ACTED_ON_BUNDLE")
    return {
        **base,
        "status": "BLOCK" if reasons else "CAPTURE_ELIGIBLE",
        "decision_cycle_id": cycle_id,
        "bundle_sha256": digest,
        "input_utc": bundle.utc_timestamp,
        "accepted_utc": accepted_utc,
        "eligible_sleeves": flags,
        "reason_codes": reasons,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--fixture", type=Path)
    actions.add_argument("--verify-protocol", action="store_true")
    actions.add_argument("--check-day1", type=Path)
    args = parser.parse_args(argv)
    try:
        v2 = load_protocol(ROOT / "trial" / "PROTOCOL_v2.json",
                           screener_path=ROOT / "ibkr_paper_30d" / "screener_trial" / "screener.py")
        protocol = load_protocol_v3(ROOT / "trial" / "PROTOCOL_v3.json", v2)
        if args.verify_protocol:
            result = {"status": "PASS", "protocol_sha256": protocol["protocol_sha256"], "live_enabled": False}
        elif args.check_day1:
            result = check_day1_capture(args.check_day1, now=datetime.now(timezone.utc), v2=v2)
        else:
            package = json.loads(args.fixture.read_text(encoding="utf-8"), object_pairs_hook=_strict_object)
            result = {"status": "PASS", **evaluate_batch(package, protocol, v2)}
    except (KeyError, ValueError, TypeError, RuntimeError, OSError, sqlite3.Error) as exc:
        reason = str(exc)
        result = {"status": "BLOCK", "reason_code": reason if re.fullmatch(r"[A-Z0-9_]+", reason)
                  else "V3_INPUT_VALIDATION_FAILED", "actual_economic_result": None}
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["status"] in {"PASS", "CAPTURE_ELIGIBLE"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
