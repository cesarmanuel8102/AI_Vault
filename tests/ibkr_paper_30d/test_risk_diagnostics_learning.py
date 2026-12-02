from ibkr_paper_30d.decision_diagnostics import build_risk_diagnostics
from ibkr_paper_30d.experiment_ledger import AutonomousExperimentLedger
from ibkr_paper_30d.persistence import Database


def _fill(symbol, side, quantity, price, commission="1", con_id=1):
    return {
        "contract": {"conId": con_id, "symbol": symbol, "secType": "STK", "multiplier": "1"},
        "side": side, "quantity": str(quantity), "price": price, "commission": commission,
    }


def test_learning_reliability_repeated_round_trips_are_distinct_samples(tmp_path):
    fills = [
        {**_fill("A", "BUY", 1, "100", con_id=1), "execution_id_hash": "a"},
        {**_fill("A", "SELL", 1, "110", con_id=1), "execution_id_hash": "b"},
        {**_fill("A", "BUY", 1, "100", con_id=1), "execution_id_hash": "c"},
        {**_fill("A", "SELL", 1, "90", con_id=1), "execution_id_hash": "d"},
    ]
    with Database.open(tmp_path / "round-trips.sqlite3") as db:
        ledger = AutonomousExperimentLedger(db)
        for fill in fills:
            ledger.record_fill(fill)
        state = ledger.project()
    diagnostics = build_risk_diagnostics(state, fills=fills)
    assert diagnostics["win_count"] == 1
    assert diagnostics["loss_count"] == 1
    assert diagnostics["realized_pnl"] == "-4.00"


def test_learning_reliability_late_cost_is_not_unrealized_pnl(tmp_path):
    with Database.open(tmp_path / "late.sqlite3") as db:
        ledger = AutonomousExperimentLedger(db)
        entry = {**_fill("A", "BUY", 1, "100", commission=None), "execution_id_hash": "entry"}
        ledger.record_fill(entry)
        ledger.record_fill({**_fill("A", "SELL", 1, "110"), "execution_id_hash": "exit"})
        ledger.record_fill({**entry, "commission": "2"})
        diagnostics = build_risk_diagnostics(ledger.project(), fills=ledger.canonical_fill_events())
    assert diagnostics["realized_pnl"] == "7.00"
    assert diagnostics["unrealized_pnl"] == "0.00"
    assert diagnostics["reconciliation_difference_usd"] == "0.00"


def test_learning_reliability_unresolved_fees_have_explicit_diagnostic_coverage(tmp_path):
    with Database.open(tmp_path / "pending.sqlite3") as db:
        ledger = AutonomousExperimentLedger(db)
        ledger.record_fill({**_fill("A", "BUY", 1, "100", commission=None), "execution_id_hash": "entry"})
        ledger.record_fill({**_fill("A", "SELL", 1, "110"), "execution_id_hash": "exit"})
        diagnostics = build_risk_diagnostics(ledger.project(), fills=ledger.canonical_fill_events())
    assert diagnostics["realized_pnl"] == "unavailable"
    assert diagnostics["unrealized_pnl"] == "unavailable"
    assert diagnostics["commission_pending_fill_count"] == 1
