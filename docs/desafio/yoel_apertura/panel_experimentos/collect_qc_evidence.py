"""Read-only, bounded collection of an already completed QC research backtest.

Raw means the SDK-returned JSON structure, not original HTTP response bytes.
This never submits a backtest, modifies its state, calculates profit or approves
fill parity. Every attempt uses a new output directory, preserving partials.
"""
import argparse
import json
from pathlib import Path

from cloud_runner import LeanCloud, digest, now, save

TAGS = ("BOOK", "CHECK", "PANELDATA", "PANELENTRY", "PANELEXIT", "TPNET",
        "EXPIRY", "LIQUIDITY", "RANK_PREFIX", "SELECT")


def binding(spec_path, state_path, variant):
    spec_raw, state_raw = Path(spec_path).read_bytes(), Path(state_path).read_bytes()
    spec, state = json.loads(spec_raw.decode("utf-8-sig")), json.loads(state_raw.decode("utf-8-sig"))
    fingerprint = digest(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode())
    if (spec.get("schema") != "yoel-qc-plan-v1" or state.get("schema") != "yoel-qc-state-v1"
            or state.get("plan_sha256") != fingerprint or variant not in spec.get("variants", {})):
        raise ValueError("Plan/state/variant binding mismatch")
    run = state.get("runs", {}).get(variant, {})
    parameters = {**spec["base_parameters"], **spec["variants"][variant]}
    if run.get("status") != "COMPLETED" or run.get("parameters") != parameters:
        raise ValueError("A completed backtest with the frozen parameters is required")
    project, backtest = state.get("project_id"), run.get("backtest_id")
    if (isinstance(project, bool) or not isinstance(project, int) or project <= 0
            or not isinstance(backtest, str) or not backtest.strip()):
        raise ValueError("Registered project/backtest identifiers are missing")
    return spec_raw, state_raw, fingerprint, project, backtest


def collect(spec_path, state_path, variant, output, api, *, max_pages=80):
    if isinstance(max_pages, bool) or not isinstance(max_pages, int) or not 1 <= max_pages <= 500:
        raise ValueError("max_pages must be an integer from 1 to 500")
    spec_raw, state_raw, fingerprint, project, backtest = binding(spec_path, state_path, variant)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"schema": "yoel-qc-evidence-v1", "started": now(), "status": "INCOMPLETE",
        "plan_sha256": fingerprint, "project_id": project, "backtest_id": backtest,
        "variant": variant, "max_pages": max_pages, "requests_used": 0, "files": [],
        "baseline_fill_by_fill_parity": "NOT_ASSESSED", "economic_result": "NOT_ASSESSED",
        "raw_format": "SDK response objects serialized as UTF-8 JSON; not original HTTP bytes",
        "datasets": {name: {"complete": False, "count": 0, "pages": 0,
                           "reason": "NOT_REQUESTED"} for name in ("orders", *TAGS)}}

    def persist():
        manifest["updated"] = now()
        save(output / "manifest.json", manifest)

    def record_bytes(relative, data):
        path = output / relative; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        manifest["files"].append({"path": relative, "sha256": digest(data), "bytes": len(data)})

    def record_json(relative, value):
        data = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
        record_bytes(relative, data)

    record_bytes("spec_snapshot.json", spec_raw)
    record_bytes("state_snapshot.json", state_raw)
    persist()
    for name, summary in manifest["datasets"].items():
        rows, seen_order_ids = [], set()
        folder = "orders" if name == "orders" else "logs_" + name
        summary["reason"] = "PAGE_BUDGET_EXHAUSTED"
        while manifest["requests_used"] < max_pages:
            start = len(rows); end = start + 99
            manifest["requests_used"] += 1; summary["pages"] += 1
            summary["last_request"] = {"start": start, "end": end}
            summary["reason"] = "REQUEST_STARTED"
            persist()  # Attempt is durable before reading the remote API.
            try:
                if name == "orders":
                    response = api.api.post("backtests/orders/read", {
                        "projectId": project, "backtestId": backtest, "start": start, "end": end})
                else:
                    response = api.log_page(project, backtest, name, start, end)
            except Exception as exc:
                summary.update(reason="REQUEST_FAILED", error_type=type(exc).__name__)
                break
            try:
                record_json(f"{folder}/page_{summary['pages']:04d}.json", response)
                if not isinstance(response, dict) or response.get("success") is False:
                    raise ValueError("UNSUCCESSFUL_RESPONSE")
                if response.get("status") == "loading":
                    summary["reason"] = "LOADING_PAGE_BUDGET_EXHAUSTED"
                    persist()
                    continue
                if "status" in response:
                    raise ValueError("UNKNOWN_RESPONSE_STATUS")
                field = "orders" if name == "orders" else "logs"
                chunk, length = response.get(field), response.get("length")
                if (not isinstance(chunk, list) or isinstance(length, bool)
                        or not isinstance(length, int) or length < 0):
                    raise ValueError("MISSING_OR_INVALID_PAGE_FIELDS")
                summary["reported_length"] = length
                if name != "orders" and summary.setdefault("first_reported_length", length) != length:
                    raise ValueError("LOG_TOTAL_CHANGED_DURING_COLLECTION")
                if name == "orders":
                    ids = [r.get("id") if isinstance(r, dict) else None for r in chunk]
                    if any(isinstance(i, bool) or not isinstance(i, int) or i < 0 for i in ids):
                        raise ValueError("MISSING_OR_INVALID_ORDER_ID")
                    if len(set(ids)) != len(ids) or seen_order_ids.intersection(ids):
                        raise ValueError("REPEATED_ORDER_PAGE")
                    seen_order_ids.update(ids)
                elif any(not isinstance(line, str) for line in chunk):
                    raise ValueError("INVALID_LOG_LINE")
                if not chunk:
                    if length > start:
                        raise ValueError("EMPTY_PAGE_BEFORE_REPORTED_END")
                    summary.update(complete=True, reason="TERMINAL_EMPTY_PAGE")
                    break
                rows.extend(chunk); summary["count"] = len(rows)
                # Logs declare a total filtered-line count. Orders are also
                # read through a terminal empty page rather than infer total
                # completeness from the ambiguously documented length field.
                if name != "orders":
                    if len(rows) > length:
                        raise ValueError("LOG_COUNT_EXCEEDS_REPORTED_TOTAL")
                    if len(rows) == length:
                        summary.update(complete=True, reason="REPORTED_LOG_TOTAL_REACHED")
                        break
                summary["reason"] = "PAGE_BUDGET_EXHAUSTED"
            except (ValueError, TypeError) as exc:
                summary.update(reason=str(exc), error_type=type(exc).__name__)
                break
            finally:
                persist()
        record_json(f"{folder}/collected.json", rows)
        persist()
    manifest["status"] = "COLLECTED" if all(s["complete"] for s in manifest["datasets"].values()) else "INCOMPLETE"
    manifest["finished"] = now(); persist()
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-pages", type=int, default=80)
    args = parser.parse_args()
    binding(args.spec, args.state, args.variant)  # Reject bad binding before SDK initialization.
    if args.out.exists(): raise FileExistsError("Output directory must be new")
    result = collect(args.spec, args.state, args.variant, args.out, LeanCloud(), max_pages=args.max_pages)
    print(json.dumps({"status": result["status"], "requests_used": result["requests_used"],
                      "output": str(args.out.resolve()), "fill_parity": "NOT_ASSESSED"}, indent=2))
    return 0 if result["status"] == "COLLECTED" else 2


if __name__ == "__main__": raise SystemExit(main())
