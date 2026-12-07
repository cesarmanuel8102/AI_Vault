from ibkr_paper_30d.screener_trial.budget import BudgetLedger, BudgetExceeded
import pytest

CEILINGS = {"model_invocations":2,"ibkr_requests":3,"screener_requests_per_pair":2,
            "historical_bars_per_10min":1}


def test_attempt_reservations_survive_reopen_and_charge_failures(tmp_path):
    path = tmp_path/"budget.sqlite3"
    ledger = BudgetLedger(path, CEILINGS)
    a = ledger.reserve("simulated_model_turn","r1","A")
    ledger.complete(a,status="FAILED")
    ledger.reserve("simulated_model_turn","r1","A")
    ledger = BudgetLedger(path, CEILINGS)
    with pytest.raises(BudgetExceeded,match="model_invocations"):
        ledger.reserve("simulated_model_turn","r2","B")
    assert ledger.counts() == {"simulated_model_turn":2}


def test_offline_budget_never_reserves_paid_or_broker_attempts(tmp_path):
    ledger = BudgetLedger(tmp_path/"budget.sqlite3", CEILINGS)
    for kind in ("provider_attempt","broker_request"):
        with pytest.raises(BudgetExceeded,match="LIVE_ACTIVITY_DISABLED"):
            ledger.reserve(kind,"r","A")
    assert ledger.counts() == {}


def test_screener_and_history_ceiling_before_call(tmp_path):
    ledger = BudgetLedger(tmp_path/"budget.sqlite3", CEILINGS)
    ledger.reserve("simulated_tool_call","r","SCREENER",tool="HISTORICAL_BARS")
    with pytest.raises(BudgetExceeded,match="historical_bars_per_10min"):
        ledger.reserve("simulated_tool_call","r","SCREENER",tool="HISTORICAL_BARS")
    ledger.reserve("simulated_tool_call","r","SCREENER",tool="QUOTE")
    with pytest.raises(BudgetExceeded,match="screener_requests_per_pair"):
        ledger.reserve("simulated_tool_call","r","SCREENER",tool="QUOTE")
