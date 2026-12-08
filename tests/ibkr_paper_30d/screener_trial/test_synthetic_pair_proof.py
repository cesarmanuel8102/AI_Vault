"""Evidence-qualified synthetic comparison; never a live trial result."""
import copy
import hashlib
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from pathlib import Path

import pytest

from ibkr_paper_30d.screener_trial.protocol import load_protocol
from ibkr_paper_30d.screener_trial.runner import _arm_order,_include_aa
from ibkr_paper_30d.screener_trial.screener import material_sha256
from ibkr_paper_30d.screener_trial.snapshot import _freeze_hash
from ibkr_paper_30d.screener_trial.mechanical import mechanical_entries

ROOT=Path(__file__).resolve().parents[3]
AT=datetime(2026,12,5,12,tzinfo=timezone.utc)


def protocol():
    return load_protocol(ROOT/"trial"/"PROTOCOL_v2.json",
        screener_path=ROOT/"ibkr_paper_30d"/"screener_trial"/"screener.py")


def envelope(contract,at,bid,ask):
    return {"contract":contract,"market_data_type":1,"captured_at_utc":at.isoformat(),
            "source_time_utc":at.isoformat(),"bid":str(bid),"ask":str(ask),
            "evidence_kind":"SYNTHETIC_SOURCE_TIME"}


def fixture(p,run_id="r1",at=AT):
    entries=[]
    for index,symbol in enumerate(("AAA","BBB","CCC")):
        contract={"conId":101+index,"symbol":symbol,"secType":"STK","exchange":"SMART","currency":"USD"}
        entries.append({"symbol":symbol,"sec_type":"STK","contract":contract,"direction":"LONG",
                        "score":3-index,"is_direct":True,"sleeve":"regular","is_etf":False})
    ranking={"cutoff_utc":at.isoformat(),"coverage":"SYNTHETIC_FIXTURE","inputs":[],"entries":entries}
    ranking["sha256"]=material_sha256(ranking)
    bundle_hash="a"*64;workspace_hash="b"*64
    context={"economic_feedback_policy":{"status":"FIXTURE"}}
    bootstrap=None;methods={}
    frozen=hashlib.sha256((_freeze_hash(bundle_hash,context,bootstrap,methods)+workspace_hash).encode()).hexdigest()
    cycle="cycle-"+run_id
    arms=_arm_order(cycle,p)
    if _include_aa(cycle,p):
        arms.insert(arms.index("A")+1,"AA")
    arms.append("C")
    record={"schema":"TRIAL_PAIR_RECORD_V2","mode":"SYNTHETIC_FIXTURE","run_id":run_id,
            "protocol_sha256":p["protocol_sha256"],"bundle_meta":{"decision_cycle_id":cycle,"bundle_sha256":bundle_hash},
            "started_utc":at.isoformat(),"finished_utc":(at+timedelta(seconds=30)).isoformat(),
            "arms_planned":arms,"arms_run":arms,"arms":{},"ranking":ranking,
            "budget":{"real_model_invocations":0,"real_ibkr_requests":0},
            "day1_acted_on_bundle":False,"stop_reasons":[]}
    quotes={}
    for index,arm in enumerate(arms):
        start=at+timedelta(seconds=3*index);decision=start+timedelta(seconds=1)
        data={"status":"COMPLETED","bundle_sha256":bundle_hash,"started_utc":start.isoformat(),
              "finished_utc":decision.isoformat(),"counterfactual_cases":[]}
        if arm=="C":
            selected=mechanical_entries(entries,p)
            data.update(mechanical_entries=selected,ranking_sha256=ranking["sha256"])
            intents=selected
        else:
            selected=entries[0] if arm in {"A","AA"} else entries[1]
            intent={"symbol":selected["symbol"],"sec_type":"STK","action":"BUY","direction":"LONG",
                    "order_type":"LMT","limit_price":"100"}
            data.update(context=copy.deepcopy(context),bootstrap=bootstrap,learning_method_definitions=methods,
                        context_sha256=frozen,workspace_sha256=workspace_hash,invocation_id="shadow-"+arm,
                        proposed_intent=intent)
            if arm=="B":
                data["context"]["advisory_candidate_screen"]=entries[:p["screener"]["top_n_advisory"]]
            intents=[intent]
        for ci,intent in enumerate(intents):
            contract=intent["contract"] if arm=="C" else next(x["contract"] for x in entries if x["symbol"]==intent["symbol"])
            case={"source_intent_sha256":material_sha256(intent),"contract":contract,
                  "action":"BUY","direction":"LONG","order_type":"MKT" if arm=="C" else "LMT",
                  "limit_price":None if arm=="C" else "100","structural_status":"PASS",
                  "continuity_status":"PASS","validation_evidence_kind":"SYNTHETIC_HOST_FIXTURE",
                  "decision_utc":decision.isoformat(),"entry_quote":envelope(contract,decision,99,100)}
            data["counterfactual_cases"].append(case)
            exit_bid=102 if arm in {"A","AA"} else (104 if arm=="B" else 103)
            quotes[f"{arm}:{ci}:1h"]=envelope(contract,decision+timedelta(hours=1),exit_bid,exit_bid+1)
        record["arms"][arm]=data
    return package(record,quotes)


def package(record,quotes):
    return {"schema":"DAY1_SYNTHETIC_PAIR_INPUT_V1","pair_record":record,
            "pair_record_sha256":material_sha256(record),"horizon_quotes":quotes,
            "horizon_quotes_sha256":material_sha256(quotes)}


def rehash(value):
    return package(value["pair_record"],value["horizon_quotes"])


def test_qualified_three_arm_fixture_scores_per_entry_and_not_total_exposure():
    from trial.synthetic_pair_proof import evaluate_fixture
    p=protocol();result=evaluate_fixture(fixture(p),p)
    rows={r["arm"]:r for r in result["rows"]}
    assert result["status"]=="PASS" and result["actual_economic_result"] is None
    assert Decimal(rows["A"]["counterfactual_net_usd_by_horizon"]["1h"])==18
    assert Decimal(rows["B"]["counterfactual_net_usd_by_horizon"]["1h"])==38
    assert Decimal(rows["C"]["counterfactual_net_usd_by_horizon"]["1h"])==28
    assert Decimal(rows["C"]["total_net_usd_by_horizon"]["1h"])==84
    assert rows["C"]["entry_count"]==3
    assert Decimal(result["comparisons"]["B_minus_A"]["1h"])==20
    assert Decimal(result["comparisons"]["B_minus_C"]["1h"])==10
    assert result["comparisons"]["B_minus_A"]["4h"] is None


@pytest.mark.parametrize("defect",["failed_arm","context_drift","wrong_ranking","wrong_source","day1_acted",
                                    "wrong_contract","different_invocation","time_gap","wrong_protocol"])
def test_contaminated_pairs_rejected_even_if_self_hashed(defect):
    from trial.synthetic_pair_proof import evaluate_fixture
    p=protocol();value=fixture(p);r=value["pair_record"]
    if defect=="failed_arm":r["arms"]["B"]["status"]="FAILED"
    elif defect=="context_drift":r["arms"]["B"]["context"]["extra"]="different"
    elif defect=="wrong_ranking":r["ranking"]["entries"][0]["score"]=9
    elif defect=="wrong_source":r["arms"]["A"]["counterfactual_cases"][0]["source_intent_sha256"]="0"*64
    elif defect=="day1_acted":r["day1_acted_on_bundle"]=True
    elif defect=="wrong_contract":r["arms"]["C"]["counterfactual_cases"][0]["contract"]["conId"]=999
    elif defect=="different_invocation":r["arms"]["B"]["invocation_id"]=r["arms"]["A"]["invocation_id"]
    elif defect=="time_gap":r["arms"]["B"]["started_utc"]=(AT+timedelta(hours=1)).isoformat()
    else:r["protocol_sha256"]="0"*64
    with pytest.raises(ValueError):
        evaluate_fixture(rehash(value),p)


def test_missing_quote_is_not_zero_and_instrumentation_never_promoted():
    from trial.synthetic_pair_proof import evaluate_fixture
    p=protocol();value=fixture(p)
    del value["horizon_quotes"]["B:0:1h"]
    r=evaluate_fixture(rehash(value),p)
    assert r["comparisons"]["B_minus_A"]["1h"] is None
    value["pair_record"]["mode"]="INSTRUMENTATION_ONLY"
    with pytest.raises(ValueError,match="SYNTHETIC_FIXTURE_REQUIRED"):
        evaluate_fixture(rehash(value),p)


def test_unbound_input_hash_and_duplicate_pair_identity_rejected():
    from trial.synthetic_pair_proof import evaluate_fixture,aggregate_fixtures
    p=protocol();value=fixture(p)
    value["horizon_quotes_sha256"]="0"*64
    with pytest.raises(ValueError,match="HORIZON_HASH_MISMATCH"):
        evaluate_fixture(value,p)
    value=fixture(p)
    with pytest.raises(ValueError,match="DUPLICATE_OR_MISSING_PAIR_ID"):
        aggregate_fixtures([value,value],p,samples=100)


def test_paired_aggregation_groups_utc_fixture_days_and_uses_entry_means():
    from trial.synthetic_pair_proof import aggregate_fixtures
    p=protocol()
    report=aggregate_fixtures([fixture(p,"r1"),fixture(p,"r2",AT+timedelta(days=1))],p,samples=100)
    assert report["B_minus_A"]["pairs"]==2 and report["B_minus_A"]["clusters"]==2
    assert Decimal(report["B_minus_A"]["mean_y_minus_x_usd"])==20
    assert report["B_minus_A"]["cluster_bootstrap_95"]==["20","20"]
