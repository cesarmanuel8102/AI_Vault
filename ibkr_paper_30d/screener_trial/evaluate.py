"""Reconstruct offline shadow metrics without making a broker/model request."""
from __future__ import annotations
import hashlib
import json
import random
from decimal import Decimal
from pathlib import Path
from typing import Any

from .counterfactual import score_case, horizon_due, quote_for
from .screener import _timestamp


def _read_record(run_dir: str | Path) -> dict[str, Any]:
    return json.loads((Path(run_dir)/"pair_record.json").read_text(encoding="utf-8"))


def _horizon_file(run_dir):
    return Path(run_dir)/"horizons.json"


def _read_horizons(run_dir):
    path = _horizon_file(run_dir)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def score(run_dir: str | Path, protocol: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    record = _read_record(run_dir)
    horizons = _read_horizons(run_dir)
    rows = []
    for arm in record.get("arms_run", []):
        data = record.get("arms", {}).get(arm, {})
        outcome = data.get("outcome") or {}
        cases = data.get("counterfactual_cases") or []
        results = []
        synthetic = record.get("mode") == "SYNTHETIC_FIXTURE"
        if protocol is not None and record.get("protocol_sha256") != protocol.get("protocol_sha256"):
            raise ValueError("SCORING_PROTOCOL_MISMATCH")
        if protocol is not None:
            for index, case in enumerate(cases):
                for horizon in protocol["scoring"]["horizons"]:
                    key = f"{arm}:{index}:{horizon}"
                    result = score_case(case,horizon,horizons.get(key),protocol,synthetic=synthetic)
                    results.append({"case_index":index,"horizon":horizon,**result})
        net = {}
        if protocol is not None and cases:
            for horizon in protocol["scoring"]["horizons"]:
                group = [r for r in results if r["horizon"]==horizon]
                net[horizon] = str(sum(Decimal(r["net_usd"]) for r in group)) if (
                    len(group)==len(cases) and all(r["net_usd"] is not None for r in group)) else None
        rows.append({"run_id":record["run_id"],"arm":arm,
                     "arm_status":data.get("status","UNKNOWN"),
                     "model_invocations":data.get("model_invocations"),
                     "ibkr_requests":data.get("ibkr_requests"),
                     "accepted":outcome.get("accepted",False),"decision":outcome.get("decision"),
                     "reason_codes":outcome.get("reason_codes",[]),
                     "proposals":data.get("proposals",int(bool(data.get("proposed_intent") or outcome.get("proposal")))),
                     "mechanical_entries":len(data.get("mechanical_entries",[])) if arm=="C" else None,
                     "primary_pnl_usd":None, "counterfactual_net_usd_by_horizon":net,
                     "counterfactual_cases":results,
                     "status":"SYNTHETIC_ONLY" if synthetic else "NO_VERIFIED_ECONOMIC_OBSERVATION"})
    return rows


def summarize(run_dir: str | Path, protocol: dict | None = None) -> tuple[dict[str, Any], str]:
    record = _read_record(run_dir)
    rows = score(run_dir, protocol)
    table = {"schema":"TRIAL_SUMMARY_V2","run_id":record["run_id"],
             "protocol_sha256":record.get("protocol_sha256"),"mode":record.get("mode","LEGACY"),
             "bundle_meta":record.get("bundle_meta"),"day1_acted_on_bundle":record.get("day1_acted_on_bundle"),
             "budget":record.get("budget"),"ranking":record.get("ranking"),"stop_reasons":record.get("stop_reasons"),
             "rows":rows,"actual_economic_result":None}
    canonical = json.dumps(table,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return table,hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def capture_due_horizons(run_dir: str | Path, recorded_quotes: dict, now_utc: Any, *, protocol: dict) -> list[dict]:
    """Capture only supplied synthetic envelopes. No callable broker API.
    Each case/horizon is frozen once, with evidence identity and due-time checks.
    """
    record = _read_record(run_dir)
    if record.get("mode") != "SYNTHETIC_FIXTURE":
        raise ValueError("LIVE_HORIZON_CAPTURE_DISABLED")
    if record.get("protocol_sha256") != protocol.get("protocol_sha256"):
        raise ValueError("SCORING_PROTOCOL_MISMATCH")
    path = _horizon_file(run_dir)
    for part in (path.absolute(),*path.absolute().parents):
        if part.is_symlink() or (part.exists() and getattr(part.stat(follow_symlinks=False),"st_file_attributes",0)&1024):
            raise ValueError("HORIZON_OUTPUT_LINK")
    if path.exists() and path.stat().st_nlink != 1:
        raise ValueError("HORIZON_OUTPUT_HARDLINK")
    saved = _read_horizons(run_dir)
    new = []
    now = _timestamp(now_utc)
    if now is None:
        raise ValueError("timezone-aware now required")
    for arm,data in record.get("arms",{}).items():
        for index,case in enumerate(data.get("counterfactual_cases") or []):
            for horizon in protocol["scoring"]["horizons"]:
                key = f"{arm}:{index}:{horizon}"
                due = horizon_due(case,horizon)
                q = recorded_quotes.get(key)
                if key in saved or due is None or now<due or not isinstance(q,dict):
                    continue
                stamp = _timestamp(q.get("captured_at_utc"))
                if stamp is None or stamp>now:
                    continue
                if quote_for(case.get("contract") or {},q,due,protocol,synthetic=True) is None:
                    continue
                saved[key] = q
                new.append({"key":key,"quote":q})
    if new:
        from uuid import uuid4
        temp = path.with_name("horizons."+str(uuid4())+".tmp")
        with temp.open("x",encoding="utf-8") as f:
            json.dump(saved,f,sort_keys=True,separators=(",",":"))
        temp.replace(path)
    return new


def paired_descriptive(pairs: list[dict], *, arm_x="A", arm_y="B", horizon="1h",
                       samples=2000, seed=20261207) -> dict:
    """Synthetic paired diagnostic; clusters must be provided as session/day.
    Missing or incomplete arms are excluded, never imputed as zero.
    """
    clusters = {}
    excluded = 0
    only_x = only_y = 0
    seen = set()
    for pair in pairs:
        run_id = pair.get("run_id")
        if not run_id or run_id in seen:
            raise ValueError("DUPLICATE_OR_MISSING_PAIR_ID")
        seen.add(run_id)
        if pair.get("mode") != "SYNTHETIC_FIXTURE" or pair.get("stop_reasons") or pair.get("day1_acted_on_bundle"):
            excluded += 1
            continue
        rows = {row["arm"]:row for row in pair.get("rows",[])}
        x,y = rows.get(arm_x,{}),rows.get(arm_y,{})
        a,b = (x.get("counterfactual_net_usd_by_horizon",{}).get(horizon),
               y.get("counterfactual_net_usd_by_horizon",{}).get(horizon))
        cluster = pair.get("session_day")
        if a is None or b is None or not cluster:
            excluded += 1
            continue
        a,b = Decimal(a),Decimal(b)
        if not a.is_finite() or not b.is_finite():
            excluded += 1
            continue
        only_x += int(a>0 and b<=0)
        only_y += int(b>0 and a<=0)
        clusters.setdefault(cluster,[]).append(b-a)
    values = [v for cluster in clusters.values() for v in cluster]
    mean = sum(values)/len(values) if values else None
    interval = None
    if len(clusters)>=2 and samples>0:
        groups = list(clusters.values())
        rng = random.Random(seed)
        draws = []
        for _ in range(samples):
            draw = [v for _ in groups for v in rng.choice(groups)]
            draws.append(sum(draw)/len(draw))
        draws.sort()
        interval = [str(draws[int((len(draws)-1)*q)]) for q in (.025,.975)]
    return {"mode":"SYNTHETIC_DESCRIPTIVE_ONLY","pairs":len(values),"excluded":excluded,
            "clusters":len(clusters),"positive_only_x":only_x,"positive_only_y":only_y,
            "mean_y_minus_x_usd":str(mean) if mean is not None else None,"cluster_bootstrap_95":interval}
