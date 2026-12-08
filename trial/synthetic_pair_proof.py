"""Qualified offline fixture comparisons using the frozen V2 scorer.

Separate from the V2 runner. A self-hash binds fixture bytes, not live
provenance. All validation statuses and market envelopes are synthetic input;
this module cannot certify broker feasibility, actual fills or profitability.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path
from typing import Any

from ibkr_paper_30d.screener_trial.counterfactual import score_case
from ibkr_paper_30d.screener_trial.evaluate import paired_descriptive
from ibkr_paper_30d.screener_trial.mechanical import mechanical_entries
from ibkr_paper_30d.screener_trial.protocol import PROTOCOL_V2,load_protocol,protocol_sha256
from ibkr_paper_30d.screener_trial.runner import _arm_order,_include_aa
from ibkr_paper_30d.screener_trial.screener import material_sha256,_timestamp,_decimal
from ibkr_paper_30d.screener_trial.snapshot import _freeze_hash


def _need(condition,code):
    if not condition:
        raise ValueError(code)


def _hash(value):
    return isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None


def _same(a,b):
    return material_sha256(a)==material_sha256(b)


def _arm_context(data):
    base=copy.deepcopy(data.get("context"))
    _need(isinstance(base,dict),"ARM_CONTEXT_MISSING")
    return base


def _case_binding(case,intent,arm,start,end):
    _need(isinstance(case,dict) and case.get("source_intent_sha256")==material_sha256(intent),
          "CASE_SOURCE_INTENT_MISMATCH")
    _need(case.get("validation_evidence_kind")=="SYNTHETIC_HOST_FIXTURE","SYNTHETIC_VALIDATION_REQUIRED")
    contract=case.get("contract")
    _need(isinstance(contract,dict),"CASE_CONTRACT_MISSING")
    decision=_timestamp(case.get("decision_utc"))
    _need(decision is not None and start<=decision<=end,"CASE_DECISION_OUTSIDE_ARM")
    if arm=="C":
        _need(_same(contract,intent.get("contract")) and case.get("direction")=="LONG"
              and case.get("action")=="BUY" and case.get("order_type")=="MKT"
              and case.get("limit_price") is None,"MECHANICAL_CASE_MISMATCH")
    else:
        _need(contract.get("symbol")==intent.get("symbol") and contract.get("secType")==intent.get("sec_type")
              and all(case.get(k)==intent.get(k) for k in ("action","direction","order_type")),
              "PROPOSAL_CASE_MISMATCH")
        if intent.get("order_type")=="LMT":
            limit=_decimal(intent.get("limit_price"))
            _need(limit is not None and limit==_decimal(case.get("limit_price")),"PROPOSAL_LIMIT_MISMATCH")
        else:
            _need(case.get("limit_price") is None and intent.get("limit_price") is None,"PROPOSAL_LIMIT_MISMATCH")


def evaluate_fixture(package:dict[str,Any],protocol:dict[str,Any])->dict[str,Any]:
    _need(protocol.get("schema")==PROTOCOL_V2 and protocol.get("live_enabled") is False
          and protocol.get("protocol_sha256")==protocol_sha256(protocol),"FROZEN_OFFLINE_V2_REQUIRED")
    _need(package.get("schema")=="DAY1_SYNTHETIC_PAIR_INPUT_V1","FIXTURE_SCHEMA_INVALID")
    record=package.get("pair_record");quotes=package.get("horizon_quotes")
    _need(isinstance(record,dict) and material_sha256(record)==package.get("pair_record_sha256"),
          "PAIR_RECORD_HASH_MISMATCH")
    _need(isinstance(quotes,dict) and material_sha256(quotes)==package.get("horizon_quotes_sha256"),
          "HORIZON_HASH_MISMATCH")
    _need(record.get("schema")=="TRIAL_PAIR_RECORD_V2" and record.get("mode")=="SYNTHETIC_FIXTURE",
          "SYNTHETIC_FIXTURE_REQUIRED")
    _need(record.get("protocol_sha256")==protocol["protocol_sha256"],"PAIR_PROTOCOL_MISMATCH")
    _need(isinstance(record.get("run_id"),str) and bool(record["run_id"]),"PAIR_ID_REQUIRED")
    _need(record.get("day1_acted_on_bundle") is False and record.get("stop_reasons")==[],
          "PAIR_CONTAMINATED_OR_STOPPED")
    budget=record.get("budget") or {}
    _need(all(type(budget.get(key)) is int and budget[key]==0 for key in
              ("real_model_invocations","real_ibkr_requests")),"REAL_ACTIVITY_NOT_ALLOWED")
    meta=record.get("bundle_meta") or {}
    bundle_hash=meta.get("bundle_sha256");cycle=meta.get("decision_cycle_id")
    _need(_hash(bundle_hash) and isinstance(cycle,str) and bool(cycle),"BUNDLE_IDENTITY_REQUIRED")
    expected=_arm_order(cycle,protocol)
    if _include_aa(cycle,protocol):
        expected.insert(expected.index("A")+1,"AA")
    expected.append("C")
    arms=record.get("arms") or {}
    _need(record.get("arms_planned")==expected and record.get("arms_run")==expected
          and set(arms)==set(expected),"PAIR_ARM_SET_OR_ORDER_MISMATCH")
    pair_start,pair_end=_timestamp(record.get("started_utc")),_timestamp(record.get("finished_utc"))
    _need(pair_start is not None and pair_end is not None and pair_start<=pair_end,"PAIR_TIME_INVALID")
    ranking=record.get("ranking") or {}
    entries=ranking.get("entries")
    _need(isinstance(entries,list),"RANKING_ENTRIES_REQUIRED")
    material={key:ranking.get(key) for key in ("cutoff_utc","coverage","inputs","entries")}
    _need(material_sha256(material)==ranking.get("sha256"),"RANKING_HASH_MISMATCH")
    selected=mechanical_entries(entries,protocol)
    limit=int(protocol["screener"]["top_n_advisory"])
    advisory=[entry for sleeve in ("regular","continuous")
              for entry in [value for value in entries if value.get("sleeve")==sleeve][:limit]]
    baseline=_arm_context(arms["A"])
    _need("advisory_candidate_screen" not in baseline,"CONTROL_HAS_RANKING")
    workspace_hash=arms["A"].get("workspace_sha256")
    _need(_hash(workspace_hash),"WORKSPACE_IDENTITY_REQUIRED")
    bootstrap=arms["A"].get("bootstrap");methods=arms["A"].get("learning_method_definitions")
    _need(isinstance(methods,dict),"METHOD_DEFINITIONS_REQUIRED")
    context_hash=hashlib.sha256((_freeze_hash(bundle_hash,baseline,bootstrap,methods)+workspace_hash).encode()).hexdigest()

    starts={};previous_end=pair_start;invocations=set();rows=[];known_quote_keys=set()
    horizons=protocol["scoring"]["horizons"]
    for arm in expected:
        data=arms[arm]
        _need(data.get("status")=="COMPLETED" and data.get("bundle_sha256")==bundle_hash,
              "ARM_INCOMPLETE_OR_BUNDLE_MISMATCH")
        start,end=_timestamp(data.get("started_utc")),_timestamp(data.get("finished_utc"))
        _need(start is not None and end is not None and previous_end<=start<=end<=pair_end,"ARM_TIME_INVALID")
        previous_end=end;starts[arm]=start
        cases=data.get("counterfactual_cases")
        _need(isinstance(cases,list),"ARM_CASES_REQUIRED")
        if arm=="C":
            _need(_same(data.get("mechanical_entries"),selected) and data.get("ranking_sha256")==ranking["sha256"],
                  "MECHANICAL_RANKING_MISMATCH")
            intents=selected
        else:
            context=_arm_context(data)
            if arm=="B":
                _need(bool(advisory) and _same(context.pop("advisory_candidate_screen",None),advisory),
                      "ADVISORY_RANKING_MISMATCH")
            _need(_same(context,baseline) and _same(data.get("bootstrap"),bootstrap)
                  and _same(data.get("learning_method_definitions"),methods)
                  and data.get("workspace_sha256")==workspace_hash
                  and data.get("context_sha256")==context_hash,"FROZEN_CONTEXT_MISMATCH")
            inv=data.get("invocation_id")
            _need(isinstance(inv,str) and bool(inv) and inv not in invocations,"ARM_INVOCATION_ID_INVALID")
            invocations.add(inv)
            intent=data.get("proposed_intent")
            if intent is None:
                outcome=data.get("outcome") or {}
                _need(outcome.get("accepted") is True and outcome.get("decision")=="NO_TRADE",
                      "ARM_INTENT_NOT_AVAILABLE")
                intents=[]
            else:
                _need(isinstance(intent,dict),"ARM_INTENT_INVALID")
                intents=[intent]
        _need(len(cases)==len(intents),"ARM_CASE_COVERAGE_MISMATCH")
        for case,intent in zip(cases,intents):
            _case_binding(case,intent,arm,start,end)
        by_horizon={};totals={};means={};coverage={}
        for horizon in horizons:
            scored=[]
            for index,case in enumerate(cases):
                key=f"{arm}:{index}:{horizon}"
                known_quote_keys.add(key)
                scored.append(score_case(case,horizon,quotes.get(key),protocol,synthetic=True))
            by_horizon[horizon]=scored
            observed=[Decimal(row["net_usd"]) for row in scored if row["net_usd"] is not None]
            complete=bool(scored) and len(observed)==len(scored)
            totals[horizon]=str(sum(observed,Decimal(0))) if complete else None
            means[horizon]=str(sum(observed,Decimal(0))/len(observed)) if complete else None
            coverage[horizon]={"entries":len(scored),"observed":len(observed),
                               "indeterminate":len(scored)-len(observed),
                               "hypothetical_no_fill":sum(row["status"]=="HYPOTHETICAL_NO_FILL" for row in scored)}
        rows.append({"arm":arm,"arm_status":"COMPLETED","entry_count":len(cases),
                     "no_entry":not bool(cases),"cases_by_horizon":by_horizon,"coverage":coverage,
                     "counterfactual_net_usd_by_horizon":means,"total_net_usd_by_horizon":totals,
                     "primary_pnl_usd":None})
    _need(set(quotes)<=known_quote_keys,"UNBOUND_HORIZON_QUOTE")
    gap=abs((starts["A"]-starts["B"]).total_seconds())
    _need(gap<=protocol["pairing"]["non_comparable_start_gap_s"],"PAIR_START_GAP_EXCEEDED")
    by_arm={row["arm"]:row for row in rows}
    comparisons={}
    for x,y in (("A","B"),("C","A"),("C","B"),("A","AA")):
        if x not in by_arm or y not in by_arm:
            continue
        comparisons[y+"_minus_"+x]={}
        for horizon in horizons:
            a=by_arm[x]["counterfactual_net_usd_by_horizon"][horizon]
            b=by_arm[y]["counterfactual_net_usd_by_horizon"][horizon]
            comparisons[y+"_minus_"+x][horizon]=str(Decimal(b)-Decimal(a)) if a is not None and b is not None else None
    return {"schema":"DAY1_QUALIFIED_SYNTHETIC_PAIR_V1","status":"PASS",
            "mode":"SYNTHETIC_FIXTURE","run_id":record["run_id"],"protocol_sha256":protocol["protocol_sha256"],
            "pair_record_sha256":package["pair_record_sha256"],"horizon_quotes_sha256":package["horizon_quotes_sha256"],
            "session_day":pair_start.date().isoformat(),"cluster_basis":"UTC_FIXTURE_DAY",
            "metric":"MEAN_NET_USD_PER_NORMALIZED_ENTRY","normalized_notional_usd":protocol["scoring"]["normalized_notional_usd"],
            "start_gap_s":gap,"stop_reasons":[],"day1_acted_on_bundle":False,"rows":rows,"comparisons":comparisons,
            "actual_economic_result":None,"broker_feasibility":"NOT_EVALUATED",
            "actual_model_calls":0,"actual_broker_calls":0}


def aggregate_fixtures(packages,protocol,*,horizon="1h",samples=2000):
    qualified=[evaluate_fixture(package,protocol) for package in packages]
    identities=[row["run_id"] for row in qualified]
    _need(len(identities)==len(set(identities)),"DUPLICATE_OR_MISSING_PAIR_ID")
    _need(horizon in protocol["scoring"]["horizons"] and type(samples) is int and 1<=samples<=10000,
          "AGGREGATION_ARGUMENT_INVALID")
    result={"schema":"DAY1_SYNTHETIC_PAIRED_AGGREGATE_V1","metric":"MEAN_NET_USD_PER_NORMALIZED_ENTRY",
            "horizon":horizon,"cluster_basis":"UTC_FIXTURE_DAY","actual_economic_result":None}
    for x,y in (("A","B"),("C","A"),("C","B"),("A","AA")):
        result[y+"_minus_"+x]=paired_descriptive(qualified,arm_x=x,arm_y=y,horizon=horizon,samples=samples)
    return result


def _strict_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_KEY")
        result[key]=value
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture",type=Path,required=True)
    args=parser.parse_args(argv)
    root=Path(__file__).resolve().parents[1]
    try:
        protocol=load_protocol(root/"trial"/"PROTOCOL_v2.json",
                               screener_path=root/"ibkr_paper_30d"/"screener_trial"/"screener.py")
        package=json.loads(args.fixture.read_text(encoding="utf-8"),object_pairs_hook=_strict_object)
        result=evaluate_fixture(package,protocol)
    except (ValueError,RuntimeError,TypeError,KeyError,OSError) as exc:
        reason=str(exc)
        result={"status":"BLOCK","reason_code":reason if re.fullmatch(r"[A-Z0-9_]+",reason) else "FIXTURE_VALIDATION_FAILED",
                "actual_economic_result":None,"actual_model_calls":0,"actual_broker_calls":0}
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if result["status"]=="PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
