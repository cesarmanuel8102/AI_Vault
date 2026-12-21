"""Strict event comparison of two canonical fills_qc.csv exports; never a QC adapter."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = "cartera,contrato,orden,hora_et,bid_envio,ask_envio,motivo,cantidad,precio,comision,multiplicador,opcion_origen".split(",")
KEY_FIELDS = "contrato,hora_utc,bid_envio,ask_envio,motivo,cantidad,precio,comision,multiplicador,opcion_origen".split(",")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def numeric(value, name):
    try:
        number = Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"missing or invalid {name}") from exc
    require(number.is_finite(), f"nonfinite {name}")
    return number


def read_ledger(path, portfolio):
    path = Path(path)
    data = path.read_bytes()
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    require(reader.fieldnames is not None and len(reader.fieldnames) == len(FIELDS)
            and set(reader.fieldnames) == set(FIELDS), "expected exact fills_qc.csv schema")
    rows = []
    for index, raw in enumerate(reader):
        if raw.get("cartera") != portfolio:
            continue
        require(None not in raw and all(isinstance(raw[key], str) for key in FIELDS), "malformed CSV row")
        require(all(raw[key].strip() for key in ("contrato", "orden", "motivo", "opcion_origen")), "missing event identity")
        timestamp = datetime.fromisoformat(raw["hora_et"].replace("Z", "+00:00"))
        require(timestamp.tzinfo is not None and timestamp.utcoffset() is not None, "timestamp must be timezone-aware")
        event = {key: raw[key] for key in ("contrato", "motivo", "opcion_origen")}
        event["hora_utc"] = timestamp.astimezone(timezone.utc).isoformat(timespec="microseconds")
        for name in ("cantidad", "precio", "comision", "multiplicador"):
            event[name] = numeric(raw[name], name)
        quantity, multiplier = event["cantidad"], event["multiplicador"]
        require(quantity != 0 and quantity == quantity.to_integral_value(), "invalid event quantity")
        require(event["precio"] >= 0 and event["comision"] >= 0, "negative price or fee")
        require(multiplier == (100 if raw["contrato"] == raw["opcion_origen"] else 1), "incorrect or missing multiplier")
        require(bool(raw["bid_envio"]) == bool(raw["ask_envio"]), "partially missing quote")
        for side in ("bid_envio", "ask_envio"):
            event[side] = numeric(raw[side], side) if raw[side] else None
        if event["bid_envio"] is not None:
            require(event["ask_envio"] >= event["bid_envio"] > 0, "invalid bid/ask")
        rows.append({"event": event, "key": tuple(event[key] for key in KEY_FIELDS),
                     "order_id": raw["orden"], "source_record": index + 1,
                     "source_timestamp": raw["hora_et"]})
    require(rows, f"no events for portfolio {portfolio!r}")
    rows.sort(key=lambda row: (row["event"]["hora_utc"], row["source_record"]))
    metadata = {"path": str(path.resolve()), "portfolio": portfolio, "sha256": hashlib.sha256(data).hexdigest(),
        "rows": len(rows), "entries": sum(row["event"]["motivo"] == "ENTRY" for row in rows),
        "unknown_quote_rows": sum(row["event"]["bid_envio"] is None for row in rows),
        "order_ids": [{"id": row["order_id"], "contract": row["event"]["contrato"],
                       "source_record": row["source_record"], "source_timestamp": row["source_timestamp"]} for row in rows]}
    return rows, metadata


def compare_ledgers(baseline, baseline_portfolio, replica, replica_portfolio,
                    expected_count=None, expected_entries=None):
    for expected in (expected_count, expected_entries):
        require(expected is None or isinstance(expected, int) and expected >= 0, "invalid expected count")
    left, left_meta = read_ledger(baseline, baseline_portfolio)
    right, right_meta = read_ledger(replica, replica_portfolio)
    left_counts, right_counts = Counter(row["key"] for row in left), Counter(row["key"] for row in right)
    sequences = []
    for rows in (left, right):
        grouped = defaultdict(list)
        for row in rows:
            grouped[row["event"]["contrato"]].append(row["key"])
        sequences.append(dict(grouped))
    multiset_equal, sequence_equal = left_counts == right_counts, sequences[0] == sequences[1]
    counts_equal = (expected_count is None or left_meta["rows"] == right_meta["rows"] == expected_count)
    counts_equal &= expected_entries is None or left_meta["entries"] == right_meta["entries"] == expected_entries
    matched = bool(multiset_equal and sequence_equal and counts_equal)
    same_bytes = left_meta["sha256"] == right_meta["sha256"]
    missing = [{"event": dict(zip(KEY_FIELDS, key)), "count": count} for key, count in (left_counts - right_counts).items()]
    added = [{"event": dict(zip(KEY_FIELDS, key)), "count": count} for key, count in (right_counts - left_counts).items()]
    return {"schema": "YOEL_CANONICAL_FILL_PARITY_V1", "matches": matched,
        "status": ("SELF_CHECK" if same_bytes else "EVENTS_MATCH_ORIGIN_UNVERIFIED") if matched else "DIFFERENT",
        "baseline": left_meta, "replica": right_meta, "event_multiset_equal": multiset_equal,
        "sequence_per_contract_equal": sequence_equal, "expected_counts_match": bool(counts_equal),
        "expected_rows": expected_count, "expected_entries": expected_entries,
        "missing_or_changed_events": missing, "additional_or_changed_events": added,
        "sequence_mismatch_contracts": sorted(key for key in set(sequences[0]) | set(sequences[1])
                                               if sequences[0].get(key) != sequences[1].get(key)),
        "source_independence": "IDENTICAL_SOURCE_BYTES" if same_bytes else "UNVERIFIED",
        "origin_verified": False, "economic_replication_verified": False,
        "order_ids_compared": False, "equal_timestamp_order": "PRESERVED_CSV_RELATIVE_ORDER_PER_CONTRACT",
        "note": "Matching exported events alone does not authenticate their QC origin or authorize a state change."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--baseline-portfolio", required=True)
    parser.add_argument("--replica", type=Path, required=True)
    parser.add_argument("--replica-portfolio", required=True)
    parser.add_argument("--expected-count", type=int, help="Expected number of execution/event rows in each ledger")
    parser.add_argument("--expected-entries", type=int, help="Expected number of ENTRY rows, e.g. 143 operations")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = compare_ledgers(args.baseline, args.baseline_portfolio, args.replica, args.replica_portfolio,
                             args.expected_count, args.expected_entries)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, default=str, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"status": result["status"], "matches": result["matches"], "origin_verified": False,
                      "report": str(args.out)}))
    return 0 if result["matches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
