from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path

import pytest

from ibkr_paper_30d.screener_trial.counterfactual import score_case
from ibkr_paper_30d.screener_trial.evaluate import capture_due_horizons, score, paired_descriptive
from ibkr_paper_30d.screener_trial.protocol import build_protocol, protocol_sha256

AT = datetime(2026,12,5,12,tzinfo=timezone.utc)
CONTRACT = {"conId":101,"symbol":"SPY","secType":"STK","exchange":"SMART","currency":"USD"}


def protocol(tmp_path):
    p = build_protocol(screener_path=Path(__file__))
    p["protocol_sha256"]=protocol_sha256(p)
    return p


def quote(at, bid, ask, **kwargs):
    return {"contract":CONTRACT,"market_data_type":1,"captured_at_utc":at.isoformat(),
            "source_time_utc":at.isoformat(),"bid":str(bid),"ask":str(ask),
            "evidence_kind":"SYNTHETIC_SOURCE_TIME",**kwargs}


def case():
    return {"contract":CONTRACT,"action":"BUY","direction":"LONG","order_type":"LMT",
            "limit_price":"100","structural_status":"PASS","continuity_status":"PASS",
            "decision_utc":AT.isoformat(),"entry_quote":quote(AT,99,100)}


def test_net_after_two_sides_and_estimated_commission(tmp_path):
    r = score_case(case(),"1h",quote(AT+timedelta(hours=1),102,103),protocol(tmp_path),synthetic=True)
    assert Decimal(r["gross_usd"]) == 20
    assert Decimal(r["estimated_cost_usd"]) == 2
    assert Decimal(r["net_usd"]) == 18
    assert r["actual_fill"] is False and r["broker_feasibility"]=="NOT_EVALUATED"


def test_no_fill_is_distinct_from_missing_quote(tmp_path):
    c=case();c["limit_price"]="99"
    r=score_case(c,"1h",None,protocol(tmp_path),synthetic=True)
    assert r["status"]=="HYPOTHETICAL_NO_FILL" and r["net_usd"]=="0"
    assert score_case(case(),"1h",None,protocol(tmp_path),synthetic=True)["net_usd"] is None


@pytest.mark.parametrize("bad",[
    {"market_data_type":3},{"source_time_utc":None},{"contract":{**CONTRACT,"conId":999}},
    {"captured_at_utc":(AT+timedelta(hours=1,seconds=6)).isoformat()},
])
def test_rejects_wrong_or_stale_exit(tmp_path,bad):
    r=score_case(case(),"1h",quote(AT+timedelta(hours=1),102,103,**bad),protocol(tmp_path),synthetic=True)
    assert r["net_usd"] is None


def test_live_labels_cannot_manufacture_evidence(tmp_path):
    assert score_case(case(),"1h",quote(AT+timedelta(hours=1),102,103),protocol(tmp_path),synthetic=False)["net_usd"] is None


def test_idempotent_synthetic_capture_and_three_arm_scoring(tmp_path):
    p=protocol(tmp_path)
    record={"run_id":"r","mode":"SYNTHETIC_FIXTURE","protocol_sha256":p["protocol_sha256"],
            "arms_run":["A","B","C"],"arms":{arm:{"counterfactual_cases":[case()]} for arm in ("A","B","C")}}
    (tmp_path/"pair_record.json").write_text(json.dumps(record))
    at=AT+timedelta(hours=1)
    quotes={f"{arm}:0:1h":quote(at,102,103) for arm in ("A","B","C")}
    assert len(capture_due_horizons(tmp_path,quotes,at,protocol=p))==3
    assert capture_due_horizons(tmp_path,quotes,at,protocol=p)==[]
    rows=score(tmp_path,p)
    assert all(Decimal(r["counterfactual_net_usd_by_horizon"]["1h"])==18 for r in rows)
    assert all(r["primary_pnl_usd"] is None for r in rows)


def test_paired_bootstrap_does_not_impute_missing_arms():
    pairs=[]
    for i,(a,b) in enumerate([("1","3"),("3","1"),("1",None)]):
        pairs.append({"run_id":str(i),"mode":"SYNTHETIC_FIXTURE","session_day":str(i),
                      "rows":[{"arm":"A","counterfactual_net_usd_by_horizon":{"1h":a}},
                              {"arm":"B","counterfactual_net_usd_by_horizon":{"1h":b}}]})
    r=paired_descriptive(pairs,samples=100)
    assert r["pairs"]==2 and r["excluded"]==1 and Decimal(r["mean_y_minus_x_usd"])==0
    assert r["cluster_bootstrap_95"] is not None
