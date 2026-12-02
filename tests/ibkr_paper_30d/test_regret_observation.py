from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.decision_diagnostics import (
    build_economic_learning_projection,
    build_regret_record,
    extract_economic_learning_observations,
    load_regret_records,
    load_pending_shadow_candidates,
    match_shadow_outcomes,
    observation_without_identifiable_candidate,
    persist_economic_learning_observation,
    persist_regret_record,
    persist_shadow_outcome,
)
from ibkr_paper_30d.autonomous_research import (
    AutonomousTradeProposal,
    EconomicCandidateAssessment,
    EconomicDecisionAccountability,
    SleeveEconomicAccountability,
)
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
from ibkr_paper_30d.canonical import canonical_bytes
from ibkr_paper_30d.continuity_schema import install_continuity_schema_v3
from ibkr_paper_30d.multi_universe_schema import install_multi_universe_schema_v4
from ibkr_paper_30d.sleeve_ledger import SleeveLedgerStore
from ibkr_paper_30d.successor_schema import install_successor_schema_v2
from ibkr_paper_30d.trader_invocation import TraderDecision
from ibkr_paper_30d.persistence import Database


EX_ANTE_EVIDENCE = {
    "quote": {"bid": "4.45", "ask": "4.55"},
    "feasibility": {"initMarginChange": "455.00"},
}


def _proposal() -> AutonomousTradeProposal:
    return AutonomousTradeProposal(
        thesis="Liquid momentum continuation",
        method_family="LIQUID_MOMENTUM_CONTINUATION",
        symbol="NVDA",
        sec_type="STK",
        direction="LONG",
        action="BUY",
        quantity="2",
        order_type="LMT",
        limit_price="200",
        capital_required="400",
        maximum_loss="20",
        loss_is_bounded=True,
        probability_profit="0.55",
        probability_loss="0.45",
        expected_gain="30",
        expected_loss="20",
        expected_value="7.5",
        expected_reward_risk="1.5",
        expected_holding_period="1-3 days",
        entry_condition="Breakout holds",
        invalidation_condition="Close below breakout",
        exit_plan="Exit on invalidation or target",
        alternatives_considered=["cash"],
        evidence_used=["quote", "history"],
        disconfirming_evidence=["event risk"],
        confidence="0.6",
        capital_sleeve=CapitalSleeve.REGULAR_SLEEVE,
    )


def _accountability(*, with_candidate: bool = True) -> EconomicDecisionAccountability:
    candidate = EconomicCandidateAssessment(
        symbol="SPY",
        sec_type="STK",
        method_family="INDEX_PULLBACK",
        direction="LONG",
        disposition="REJECT_AFTER_COSTS",
        gross_expected_value="8",
        estimated_total_costs="3",
        net_expected_value="5",
        estimate_basis="Observed quote and historical distribution",
        reason="Did not beat the selected trade.",
        evidence_refs=["QUOTE:SPY"],
        expected_move_pct="0.5",
        expected_holding_horizon="1 day",
        break_even_move_pct="0.2",
        expected_move_to_break_even_ratio="2.5",
        after_cost_rationale="Positive but inferior net expectancy.",
    )
    now = datetime(2026, 11, 15, 15, 0, tzinfo=timezone.utc)
    rows = []
    for sleeve in (CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE):
        candidates = [candidate] if with_candidate and sleeve is CapitalSleeve.REGULAR_SLEEVE else []
        rows.append(
            SleeveEconomicAccountability(
                capital_sleeve=sleeve,
                availability="AVAILABLE",
                strongest_alternatives_examined=candidates,
                no_identifiable_candidate=not candidates,
                incomplete_evidence=[],
                evidence_as_of_utc=now,
                staleness_condition="New price evidence",
                next_recheck_trigger="Next cycle",
                methodology_assessment="PRODUCTIVE",
            )
        )
    return EconomicDecisionAccountability(
        sleeves=rows,
        aggregate_assessment="Selected the strongest after-cost alternative.",
    )


def test_economic_learning_extracts_trade_hypothesis_and_separate_shadow_candidate():
    outcome = SimpleNamespace(
        accepted=True,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=_proposal(),
        economic_accountability=_accountability(),
        transcript=[_timed_shadow_quote("QUOTE:SPY", "500.10")],
    )

    observations = extract_economic_learning_observations(
        outcome, decision_cycle_id="cycle-learning-1"
    )

    hypotheses = [item for item in observations if item["schema"] == "CODEX_ECONOMIC_HYPOTHESIS_V1"]
    shadows = [item for item in observations if item["schema"] == "CODEX_SHADOW_CANDIDATE_V1"]
    assert len(hypotheses) == 1
    assert hypotheses[0]["method_family"] == "LIQUID_MOMENTUM_CONTINUATION"
    assert hypotheses[0]["expected_economics"]["expected_value"] == "7.5"
    assert len(shadows) == 1
    assert shadows[0]["candidate"]["symbol"] == "SPY"
    assert shadows[0]["actual_fill"] is False
    assert shadows[0]["policy_status"] == "OBSERVATION"
    assert shadows[0]["entry_observation"]["observed_value"] == "500.10"


def test_economic_learning_does_not_fabricate_shadow_for_no_candidate():
    outcome = SimpleNamespace(
        accepted=True,
        decision=TraderDecision.NO_TRADE,
        proposal=None,
        economic_accountability=_accountability(with_candidate=False),
    )

    observations = extract_economic_learning_observations(
        outcome, decision_cycle_id="cycle-learning-2"
    )

    assert observations == []


def test_economic_learning_persistence_is_idempotent_by_observation_identity(tmp_path):
    outcome = SimpleNamespace(
        accepted=True,
        decision=TraderDecision.PROPOSE_TRADE,
        proposal=_proposal(),
        economic_accountability=_accountability(with_candidate=False),
    )
    observation = extract_economic_learning_observations(
        outcome, decision_cycle_id="cycle-learning-3"
    )[0]

    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        first = persist_economic_learning_observation(db, observation)
        replay = persist_economic_learning_observation(db, observation)
        count = db.execute(
            "SELECT COUNT(*) FROM autonomous_research_events "
            "WHERE event_type='economic_hypothesis'"
        ).fetchone()[0]

    assert replay == first
    assert count == 1


def _install_multi_universe(db: Database) -> SleeveLedgerStore:
    install_successor_schema_v2(db)
    install_continuity_schema_v3(db)
    install_multi_universe_schema_v4(db)
    store = SleeveLedgerStore(db)
    store.bootstrap_continuous()
    return store


def _persist_hypothesis(db: Database, *, cycle: str, family: str, symbol: str) -> dict:
    selected = _proposal().model_copy(
        update={
            "method_family": family,
            "symbol": symbol,
            "capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE,
        }
    )
    observation = extract_economic_learning_observations(
        SimpleNamespace(
            accepted=True,
            decision=TraderDecision.PROPOSE_TRADE,
            proposal=selected,
            economic_accountability=None,
        ),
        decision_cycle_id=cycle,
    )[0]
    persist_economic_learning_observation(db, observation)
    return observation


def _bind_entry_order(
    db: Database,
    *,
    observation: dict,
    order_ref: str,
    contract: str = "b",
    action: str = "BUY",
    cycle: str | None = None,
) -> None:
    payload = {
        "schema": "EXPERIMENT_ORDER_REGISTRY_V3",
        "lifecycle_event": "ISSUED_PRE_SEND",
        "order_ref": order_ref,
        "proposal_sha256": observation["proposal_sha256"],
        "contract_identity_sha256": contract * 64,
        "action": action,
    }
    if cycle:
        payload["decision_cycle_id"] = cycle
    db.execute(
        "INSERT INTO experiment_order_registry("
        "registry_id,order_ref,action,quantity,payload_json,payload_sha256,created_at_utc"
        ") VALUES(?,?,?,?,?,?,?)",
        (
            f"registry-{order_ref}",
            order_ref,
            action,
            "2",
            canonical_bytes(payload).decode("utf-8"),
            sha256_json(payload),
            "2026-11-15T15:00:00Z",
        ),
    )


def _model_fill(*, execution: str, order_ref: str, contract: str, action: str, price: str, quantity: str = "2", commission: str = "1") -> dict:
    return {
        "execution_id_sha256": execution * 64,
        "order_ref": order_ref,
        "contract_identity_sha256": contract * 64,
        "action": action,
        "quantity": quantity,
        "price": price,
        "multiplier": "1",
        "commission_usd": commission,
        "authority_event_sha256": ["a" * 64],
    }


def test_economic_projection_uses_only_closed_model_fills_and_deducts_commissions(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(
            db,
            cycle="cycle-actual-win",
            family="LIQUID_MOMENTUM_CONTINUATION",
            symbol="NVDA",
        )
        _bind_entry_order(db, observation=observation, order_ref="entry-win")
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="1", order_ref="entry-win", contract="b", action="BUY", price="100"),
        )
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="2", order_ref="exit-win", contract="b", action="SELL", price="110"),
        )
        # A technical canary event must never become model expectancy.
        store._insert(
            sleeve=CapitalSleeve.CONTINUOUS_SLEEVE,
            currency="USD",
            event_type="CANARY_FILL_IMPORTED",
            payload={"fill": {"price": "999", "quantity": "99"}},
        )

        projection = build_economic_learning_projection(db)

    family = projection["actual"]["families"][0]
    assert family["method_family"] == "LIQUID_MOMENTUM_CONTINUATION"
    assert family["closed_trade_count"] == 1
    assert family["net_pnl_usd"] == "18.00"
    assert family["fees_usd"] == "2.00"
    assert family["win_rate"] == "1.0000"
    assert projection["actual"]["source_event_type"] == "MODEL_FILL_IMPORTED"


def test_economic_projection_excludes_unmatched_and_open_positions_instead_of_guessing(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(
            db,
            cycle="cycle-open",
            family="UNCLASSIFIED",
            symbol="ETH",
        )
        _bind_entry_order(db, observation=observation, order_ref="entry-open", contract="c")
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="3", order_ref="entry-open", contract="c", action="BUY", price="50", quantity="1"),
        )
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="4", order_ref="unknown", contract="d", action="BUY", price="20", quantity="1"),
        )

        projection = build_economic_learning_projection(db)

    assert projection["actual"]["families"] == []
    assert projection["exclusions"]["OPEN_POSITION_NOT_CLOSED"] == 1
    assert projection["exclusions"]["UNMATCHED_OPENING_FILL"] == 1


def test_economic_projection_backfills_legacy_accepted_proposal_as_unclassified(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        proposal_payload = _proposal().model_dump(mode="json", exclude={"method_family"})
        bundle_payload = {"decision_cycle_id": "legacy-cycle"}
        request_payload = {"invocation_id": "legacy-invocation"}
        result_payload = {
            "decision_cycle_id": "legacy-cycle",
            "accepted": True,
            "decision": "PROPOSE_TRADE",
            "proposal": proposal_payload,
        }
        db.execute(
            "INSERT INTO trader_input_bundles(bundle_id,decision_cycle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?)",
            ("legacy-bundle", "legacy-cycle", canonical_bytes(bundle_payload).decode("utf-8"), sha256_json(bundle_payload), "2026-11-01T15:00:00Z"),
        )
        db.execute(
            "INSERT INTO trader_invocations(invocation_id,decision_cycle_id,bundle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?)",
            ("legacy-invocation", "legacy-cycle", "legacy-bundle", canonical_bytes(request_payload).decode("utf-8"), sha256_json(request_payload), "2026-11-01T15:00:01Z"),
        )
        db.execute(
            "INSERT INTO trader_results(result_id,invocation_id,decision_cycle_id,accepted,accepted_cycle_key,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)",
            ("legacy-result", "legacy-invocation", "legacy-cycle", 1, "legacy-cycle", canonical_bytes(result_payload).decode("utf-8"), sha256_json(result_payload), "2026-11-01T15:00:02Z"),
        )
        observation = {
            "proposal_sha256": sha256_json(proposal_payload),
        }
        _bind_entry_order(db, observation=observation, order_ref="legacy-entry", contract="e")
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="5", order_ref="legacy-entry", contract="e", action="BUY", price="10", quantity="1"),
        )
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="6", order_ref="legacy-exit", contract="e", action="SELL", price="12", quantity="1"),
        )

        projection = build_economic_learning_projection(db)

    assert projection["actual"]["families"][0]["method_family"] == "UNCLASSIFIED"
    assert projection["actual"]["families"][0]["net_pnl_usd"] == "0.00"


def test_economic_projection_rejects_tampered_authoritative_payload(tmp_path, monkeypatch):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="cycle-tampered", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry-tampered")
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="7", order_ref="entry-tampered", contract="b", action="BUY", price="100"),
        )
        rows = store._rows()
        tampered = []
        for row in rows:
            mutable = list(row)
            if row[3] == "MODEL_FILL_IMPORTED":
                mutable[4] = str(mutable[4]).replace('"price":"100"', '"price":"999"')
            tampered.append(tuple(mutable))
        monkeypatch.setattr(SleeveLedgerStore, "_rows", lambda self: tampered)

        with pytest.raises(RuntimeError, match="SLEEVE_LEDGER_PAYLOAD_HASH_MISMATCH"):
            build_economic_learning_projection(db)


def test_economic_projection_uses_late_effective_commissions(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="cycle-adjusted", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry-adjusted")
        entry = _model_fill(execution="8", order_ref="entry-adjusted", contract="b", action="BUY", price="100", commission="0")
        exit_fill = _model_fill(execution="9", order_ref="exit-adjusted", contract="b", action="SELL", price="110", commission="0")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, entry)
        store.adjust_model_fill_commission(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            execution_id_sha256=entry["execution_id_sha256"],
            effective_commission_usd=Decimal("1.25"),
            evidence_sha256="d" * 64,
        )
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, exit_fill)
        store.adjust_model_fill_commission(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            execution_id_sha256=exit_fill["execution_id_sha256"],
            effective_commission_usd=Decimal("1.75"),
            evidence_sha256="e" * 64,
        )

        projection = build_economic_learning_projection(db)

    assert projection["actual"]["families"][0]["fees_usd"] == "3.00"
    assert projection["actual"]["families"][0]["net_pnl_usd"] == "17.00"


def test_economic_projection_excludes_wrong_contract_binding(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="cycle-contract", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry-contract", contract="c")
        store.import_model_fill(
            CapitalSleeve.CONTINUOUS_SLEEVE,
            _model_fill(execution="a", order_ref="entry-contract", contract="b", action="BUY", price="100"),
        )
        projection = build_economic_learning_projection(db)

    assert projection["actual"]["families"] == []
    assert projection["exclusions"]["ORDER_BINDING_CONTRACT_MISMATCH"] == 1


def test_economic_projection_reports_losing_trade_payoff_and_recency(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="cycle-loss", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry-loss")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="b", order_ref="entry-loss", contract="b", action="BUY", price="100"))
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="c", order_ref="exit-loss", contract="b", action="SELL", price="90"))
        projection = build_economic_learning_projection(db)

    family = projection["actual"]["families"][0]
    assert family["net_pnl_usd"] == "-22.00"
    assert family["average_loss_usd"] == "-22.00"
    assert family["payoff_ratio"] is None
    assert family["last_closed_at_utc"] is not None


def test_economic_projection_excludes_entry_action_mismatch(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="cycle-action", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry-action", action="BUY")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="d", order_ref="entry-action", contract="b", action="SELL", price="100"))
        projection = build_economic_learning_projection(db)

    assert projection["actual"]["families"] == []
    assert projection["exclusions"]["ORDER_BINDING_ACTION_MISMATCH"] == 1


def test_learning_reliability_pending_fee_does_not_erase_inventory(tmp_path):
    with Database.open(tmp_path / "pending.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="pending", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry")
        for execution, action, fee in (("1", "BUY", "0"), ("2", "BUY", "1"), ("3", "SELL", "1")):
            store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(
                execution=execution, order_ref="entry" if action == "BUY" else "exit",
                contract="b", action=action, price="100" if action == "BUY" else "110",
                quantity="1", commission=fee,
            ))
        projection = build_economic_learning_projection(db)
    assert projection["actual"]["closed_trade_count"] == 0
    assert projection["actual"]["open_positions"][0]["quantity"] == "1"
    assert projection["actual"]["coverage"]["commission_pending_fill_count"] == 1


def test_learning_reliability_same_order_partials_are_one_stable_attributed_trade(tmp_path):
    with Database.open(tmp_path / "partials.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="partial-entry", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry")
        for execution, action, price in (("1", "BUY", "100"), ("2", "BUY", "102"), ("3", "SELL", "110"), ("4", "SELL", "112")):
            store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(
                execution=execution, order_ref="entry" if action == "BUY" else "later-cycle-exit",
                contract="b", action=action, price=price, quantity="1",
            ))
        projection = build_economic_learning_projection(db)
        replay = build_economic_learning_projection(db)
    assert projection["actual"]["closed_trade_count"] == 1
    trade = projection["actual"]["closed_trades"][0]
    assert trade["trade_id"] == replay["actual"]["closed_trades"][0]["trade_id"]
    assert trade["proposal_sha256"] == observation["proposal_sha256"]
    assert trade["decision_cycle_id"] == "partial-entry"
    assert trade["quantity"] == "2"
    assert trade["gross_pnl_usd"] == "20.00"
    assert trade["fees_usd"] == "4.00"
    assert trade["net_pnl_usd"] == "16.00"
    assert trade["expected_economics"]["expected_value"] == "7.5"
    assert trade["opening_fill_sequence"] < trade["final_fill_sequence"]
    assert trade["opened_at_utc"] <= trade["closed_at_utc"]
    assert trade["accepted_result_sequence"] is None
    assert trade["accepted_at_utc"] is None
    assert trade["accepted_scope"] is None
    json.dumps(projection, allow_nan=False)


def _persist_review_acceptance(db, *, cycle, proposal, corrupt_bundle_hash=False, bundle_binding="matching"):
    scope = {"experiment_id": "experiment-a", "epoch_id": "epoch-a", "clock_event_sha256": "c" * 64}
    bundle = {"decision_cycle_id": cycle, "experiment_clock": scope,
              "multi_sleeve_portfolio": {"measurement_segment": {"segment_id": "segment-a"}}}
    invocation = {"invocation_id": "inv-" + cycle, "decision_cycle_id": cycle}
    if bundle_binding != "missing":
        invocation["input_bundle_sha256"] = sha256_json(bundle) if bundle_binding == "matching" else "f" * 64
    result = {"decision_cycle_id": cycle, "accepted": True, "decision": "PROPOSE_TRADE", "proposal": proposal}
    db.execute("INSERT INTO trader_input_bundles(bundle_id,decision_cycle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?)", (
        "bundle-" + cycle, cycle, canonical_bytes(bundle).decode(), "0" * 64 if corrupt_bundle_hash else sha256_json(bundle), "2026-11-15T12:00:00Z"))
    db.execute("INSERT INTO trader_invocations(invocation_id,decision_cycle_id,bundle_id,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?)", (
        "inv-" + cycle, cycle, "bundle-" + cycle, canonical_bytes(invocation).decode(), sha256_json(invocation), "2026-11-15T12:00:01Z"))
    return db.execute("INSERT INTO trader_results(result_id,invocation_id,decision_cycle_id,accepted,accepted_cycle_key,payload_json,payload_sha256,created_at_utc) VALUES(?,?,?,?,?,?,?,?)", (
        "result-" + cycle, "inv-" + cycle, cycle, 1, cycle, canonical_bytes(result).decode(), sha256_json(result), "2026-11-15T12:05:00Z")).lastrowid


@pytest.mark.parametrize("corrupt_bundle_hash", [False, True])
def test_review_projection_binds_accepted_result_and_verified_bundle_scope(tmp_path, corrupt_bundle_hash):
    with Database.open(tmp_path / "accepted.sqlite3") as db:
        store = _install_multi_universe(db)
        hypothesis = _persist_hypothesis(db, cycle="acceptance", family="FAMILY", symbol="NVDA")
        proposal = _proposal().model_copy(update={"method_family": "FAMILY", "capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE}).model_dump(mode="json")
        accepted_sequence = _persist_review_acceptance(db, cycle="acceptance", proposal=proposal, corrupt_bundle_hash=corrupt_bundle_hash)
        _bind_entry_order(db, observation=hypothesis, order_ref="entry", cycle="acceptance")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="1", order_ref="entry", contract="b", action="BUY", price="100"))
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="2", order_ref="exit", contract="b", action="SELL", price="110"))
        if corrupt_bundle_hash:
            with pytest.raises(RuntimeError, match="ACCEPTED_BUNDLE_PAYLOAD_HASH_MISMATCH"):
                build_economic_learning_projection(db)
        else:
            trade = build_economic_learning_projection(db)["actual"]["closed_trades"][0]
            assert trade["accepted_result_sequence"] == accepted_sequence
            assert trade["accepted_at_utc"] == "2026-11-15T12:05:00Z"
            assert trade["accepted_scope"] == {
                "experiment_id": "experiment-a", "epoch_id": "epoch-a",
                "clock_event_sha256": "c" * 64, "measurement_segment_id": "segment-a",
            }
            assert trade["accepted_at_utc"] < trade["opened_at_utc"]


@pytest.mark.parametrize("binding", ["missing", "wrong"])
def test_review_acceptance_scope_requires_bundle_bound_by_invocation(tmp_path, binding):
    with Database.open(tmp_path / "invocation-binding.sqlite3") as db:
        store = _install_multi_universe(db)
        hypothesis = _persist_hypothesis(db, cycle="acceptance", family="FAMILY", symbol="NVDA")
        proposal = _proposal().model_copy(update={"method_family": "FAMILY", "capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE}).model_dump(mode="json")
        _persist_review_acceptance(db, cycle="acceptance", proposal=proposal, bundle_binding=binding)
        _bind_entry_order(db, observation=hypothesis, order_ref="entry", cycle="acceptance")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="1", order_ref="entry", contract="b", action="BUY", price="100"))
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="2", order_ref="exit", contract="b", action="SELL", price="110"))
        if binding == "wrong":
            with pytest.raises(RuntimeError, match="ACCEPTED_INVOCATION_BUNDLE_HASH_MISMATCH"):
                build_economic_learning_projection(db)
        else:
            trade = build_economic_learning_projection(db)["actual"]["closed_trades"][0]
            assert trade["accepted_at_utc"] == "2026-11-15T12:05:00Z"
            assert trade["accepted_scope"] is None


def test_learning_reliability_future_fee_cannot_rewrite_historical_cutoff(tmp_path, monkeypatch):
    import ibkr_paper_30d.decision_diagnostics as diagnostics
    import ibkr_paper_30d.sleeve_ledger as ledger_module

    monkeypatch.setattr(diagnostics, "_utc_now", lambda: "2026-11-16T12:00:00Z")
    with Database.open(tmp_path / "cutoff.sqlite3") as db:
        monkeypatch.setattr(ledger_module, "utc_now", lambda: "2026-11-16T12:00:00Z")
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="historical", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry")
        entry = _model_fill(execution="1", order_ref="entry", contract="b", action="BUY", price="100", commission="0")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, entry)
        monkeypatch.setattr(ledger_module, "utc_now", lambda: "2026-11-16T13:00:00Z")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="2", order_ref="exit", contract="b", action="SELL", price="110"))
        monkeypatch.setattr(ledger_module, "utc_now", lambda: "2026-11-17T12:00:00Z")
        store.adjust_model_fill_commission(CapitalSleeve.CONTINUOUS_SLEEVE, execution_id_sha256=entry["execution_id_sha256"], effective_commission_usd=Decimal("2"), evidence_sha256="e" * 64)
        before = build_economic_learning_projection(db, as_of_utc=datetime(2026, 11, 16, 14, tzinfo=timezone.utc))
        current = build_economic_learning_projection(db)
    assert before["actual"]["closed_trade_count"] == 0
    assert before["actual"]["pending_closed_trade_count"] == 1
    assert current["actual"]["closed_trades"][0]["net_pnl_usd"] == "17.00"
    assert before["actual"]["coverage"]["known_fees_usd"] == "1.00"


def test_learning_reliability_different_entry_orders_remain_ambiguous(tmp_path):
    with Database.open(tmp_path / "ambiguous.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="ambiguous", family="FAMILY", symbol="NVDA")
        for order_ref in ("entry-a", "entry-b"):
            _bind_entry_order(db, observation=observation, order_ref=order_ref)
        for execution, order_ref in (("1", "entry-a"), ("2", "entry-b")):
            store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution=execution, order_ref=order_ref, contract="b", action="BUY", price="100", quantity="1"))
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="3", order_ref="exit", contract="b", action="SELL", price="110"))
        projection = build_economic_learning_projection(db)
    assert projection["actual"]["closed_trade_count"] == 0
    assert projection["exclusions"]["AMBIGUOUS_POSITION_ACCUMULATION"] == 1


def _timed_shadow_quote(request_id, price, *, when="2026-11-15T15:00:00Z", sec_type="STK", con_id=123, captured=None):
    return {"type": "research_result", "round": 1, "payload": {
        "request_id": request_id, "tool": "QUOTE", "success": True,
        "data": {"contract": {"symbol": "SPY", "secType": sec_type, "conId": con_id, "currency": "USD", "exchange": "SMART"},
                 "last": price, "captured_at_utc": captured or when,
                 "price_time_evidence": [{"price_source": "last", "source": "BROKER_PRICE_EVENT", "source_time_utc": when, "price": price}],
                 "market_data_type": 1},
    }}


def _timed_shadow_observation(*, transcript=None, horizon="1 day", sec_type="STK"):
    accountability = _accountability()
    regular = accountability.sleeves[0]
    candidate = regular.strongest_alternatives_examined[0].model_copy(update={"expected_holding_horizon": horizon, "sec_type": sec_type})
    accountability = accountability.model_copy(update={"sleeves": [regular.model_copy(update={"strongest_alternatives_examined": [candidate]}), accountability.sleeves[1]]})
    return extract_economic_learning_observations(SimpleNamespace(
        accepted=True, decision=TraderDecision.NO_TRADE, proposal=None,
        economic_accountability=accountability,
        transcript=transcript if transcript is not None else [_timed_shadow_quote("QUOTE:SPY", "500")],
    ), decision_cycle_id="shadow-entry")[0]


def test_learning_reliability_shadow_uses_cited_contract_not_last_symbol_quote():
    observation = _timed_shadow_observation(transcript=[
        _timed_shadow_quote("QUOTE:SPY", "500"),
        _timed_shadow_quote("unrelated-option", "5", sec_type="OPT", con_id=456),
    ])
    assert observation["entry_observation"]["observed_value"] == "500"
    assert observation["entry_observation"]["contract_identity"]["secType"] == "STK"


@pytest.mark.parametrize("change", ["missing_source", "wrong_price", "transport_source"])
def test_review_shadow_does_not_use_local_or_unbound_price_time(change):
    quote = _timed_shadow_quote("QUOTE:SPY", "500")
    data = quote["payload"]["data"]
    data["quote_time_utc"] = "2026-11-15T15:00:00Z"  # Unproven legacy timestamp.
    data["transport_received_at_utc"] = "2026-11-15T15:00:00Z"
    if change == "missing_source":
        data["price_time_evidence"] = []
    elif change == "wrong_price":
        data["price_time_evidence"][0]["price"] = "499"
    else:
        data["price_time_evidence"][0]["source"] = "LOCAL_TRANSPORT_RECEIPT"
    observation = _timed_shadow_observation(transcript=[quote])
    assert observation["scoring_status"] == "PENDING_ENTRY_EVIDENCE"
    assert observation["entry_observation"] is None


def _review_bag_contract(legs):
    return {"symbol": "SPY", "secType": "BAG", "conId": 28812380,
            "currency": "USD", "exchange": "SMART", "comboLegs": legs}


@pytest.mark.parametrize("change", ["different_leg", "missing_legs", "ratio", "action", "venue"])
def test_review_shadow_bag_identity_retains_exact_canonical_legs(change):
    from ibkr_paper_30d.decision_diagnostics import _shadow_contract_identity
    legs = [{"conId": 101, "ratio": 1, "action": "BUY", "exchange": "SMART"},
            {"conId": 102, "ratio": 1, "action": "SELL", "exchange": "SMART"}]
    changed = [dict(leg) for leg in legs]
    if change == "different_leg":
        changed[1]["conId"] = 103
    elif change == "missing_legs":
        changed = []
    elif change == "ratio":
        changed[1]["ratio"] = 2
    elif change == "action":
        changed[1]["action"] = "BUY"
    else:
        changed[1]["exchange"] = "CBOE"
    original = _shadow_contract_identity(_review_bag_contract(legs))
    assert original
    assert _shadow_contract_identity(_review_bag_contract(list(reversed(legs)))) == original
    assert _shadow_contract_identity(_review_bag_contract(changed)) != original
    if not changed:
        assert _shadow_contract_identity(_review_bag_contract(changed)) == {}


def test_review_shadow_contract_uses_serializer_expiry():
    from ibkr_paper_30d.decision_diagnostics import _shadow_contract_identity
    base = {"symbol": "SPY", "secType": "OPT", "conId": 123, "currency": "USD", "exchange": "SMART", "strike": 500, "right": "C"}
    first = _shadow_contract_identity({**base, "expiry": "20261218"})
    assert first != _shadow_contract_identity({**base, "expiry": "20270115"})
    assert first == _shadow_contract_identity({**base, "lastTradeDateOrContractMonth": "20261218"})


def test_review_shadow_different_bag_legs_do_not_close_candidate():
    legs = [{"conId": 101, "ratio": 1, "action": "BUY", "exchange": "SMART"},
            {"conId": 102, "ratio": 1, "action": "SELL", "exchange": "SMART"}]
    entry_quote = _timed_shadow_quote("QUOTE:SPY", "5", sec_type="BAG")
    entry_quote["payload"]["data"]["contract"] = _review_bag_contract(legs)
    entry_quote["payload"]["data"]["quote_time_utc"] = "2026-11-15T15:00:00Z"
    observation = _timed_shadow_observation(transcript=[entry_quote], sec_type="BAG")
    assert observation["scoring_status"] == "PENDING_MATURITY"
    different = _timed_shadow_quote("later", "6", when="2026-11-16T15:00:00Z", sec_type="BAG")
    different["payload"]["data"]["contract"] = _review_bag_contract([legs[0], {**legs[1], "conId": 103}])
    different["payload"]["data"]["quote_time_utc"] = "2026-11-16T15:00:00Z"
    assert match_shadow_outcomes([observation], [different], current_cycle_id="later") == []
    same = _timed_shadow_quote("same", "6", when="2026-11-16T15:00:00Z", sec_type="BAG")
    same["payload"]["data"]["contract"] = _review_bag_contract(list(reversed(legs)))
    assert len(match_shadow_outcomes([observation], [same], current_cycle_id="later")) == 1


@pytest.mark.parametrize("quote", [
    _timed_shadow_quote("later", "510", when="2026-11-15T16:00:00Z"),
    _timed_shadow_quote("later", "510", when="2026-11-15T15:00:00Z", captured="2026-11-16T15:00:00Z"),
    _timed_shadow_quote("later", "510", when="2026-11-18T15:00:00Z"),
    _timed_shadow_quote("later", "510", when="2026-11-16T15:00:00Z", con_id=456),
])
def test_learning_reliability_shadow_rejects_early_stale_expired_or_wrong_contract(quote):
    assert match_shadow_outcomes([_timed_shadow_observation()], [quote], current_cycle_id="later-cycle") == []


def test_learning_reliability_unknown_shadow_horizon_stays_pending():
    observation = _timed_shadow_observation(horizon="until market conditions improve")
    assert observation["scoring_status"] == "PENDING_HORIZON"
    assert match_shadow_outcomes([observation], [_timed_shadow_quote("later", "510", when="2026-11-16T15:00:00Z")], current_cycle_id="later") == []


def test_learning_reliability_ambiguous_cited_shadow_identity_stays_pending():
    observation = _timed_shadow_observation(transcript=[
        _timed_shadow_quote("QUOTE:SPY", "500"),
        _timed_shadow_quote("QUOTE:SPY", "501", con_id=456),
    ])
    assert observation["scoring_status"] == "PENDING_ENTRY_EVIDENCE"
    assert not observation["entry_observation"]


def test_learning_reliability_mature_shadow_outcome_is_idempotent(tmp_path):
    observation = _timed_shadow_observation()
    quote = _timed_shadow_quote("later", "510", when="2026-11-16T15:00:00Z")
    matches = match_shadow_outcomes([observation], [quote], current_cycle_id="later")
    assert len(matches) == 1
    assert matches[0]["raw_return_pct"] == "2.0000"
    with Database.open(tmp_path / "shadow.sqlite3") as db:
        persist_economic_learning_observation(db, observation)
        first = persist_shadow_outcome(db, matches[0])
        replay = persist_shadow_outcome(db, matches[0])
        assert first == replay
        assert build_economic_learning_projection(db)["shadow"]["scored_count"] == 1


def test_learning_reliability_trade_forecasts_preserve_explicit_probabilities_and_version(tmp_path):
    proposal = _proposal().model_copy(update={"capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE, "method_version_sha256": "e" * 64})
    observation = extract_economic_learning_observations(SimpleNamespace(accepted=True, decision=TraderDecision.PROPOSE_TRADE, proposal=proposal, economic_accountability=None), decision_cycle_id="forecast")[0]
    assert observation["expected_economics"]["probability_profit"] == "0.55"
    assert observation["expected_economics"]["expected_holding_period"] == "1-3 days"
    with Database.open(tmp_path / "forecast.sqlite3") as db:
        store = _install_multi_universe(db)
        persist_economic_learning_observation(db, observation)
        _bind_entry_order(db, observation=observation, order_ref="entry")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="1", order_ref="entry", contract="b", action="BUY", price="100"))
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="2", order_ref="exit", contract="b", action="SELL", price="110"))
        trade = build_economic_learning_projection(db)["actual"]["closed_trades"][0]
    assert trade["method_version_sha256"] == "e" * 64
    assert trade["expected_economics"]["probability_loss"] == "0.45"
    assert trade["forecast_comparability"] == "UNVERIFIED_EXPECTATION_BASIS_AND_HORIZON"
    assert "confidence" not in trade["expected_economics"]


def test_learning_reliability_declared_net_forecast_keeps_comparable_basis(tmp_path):
    values = _proposal().model_dump(mode="json")
    values.update(capital_sleeve="CONTINUOUS_SLEEVE", forecast_basis="REALIZED_NET_PNL_AT_POSITION_CLOSE")
    observation = extract_economic_learning_observations(SimpleNamespace(
        accepted=True, decision=TraderDecision.PROPOSE_TRADE,
        proposal=SimpleNamespace(model_dump=lambda **kwargs: values), economic_accountability=None,
    ), decision_cycle_id="net-forecast")[0]
    assert observation["expected_economics"]["forecast_basis"] == "REALIZED_NET_PNL_AT_POSITION_CLOSE"
    with Database.open(tmp_path / "net-forecast.sqlite3") as db:
        store = _install_multi_universe(db)
        persist_economic_learning_observation(db, observation)
        _bind_entry_order(db, observation=observation, order_ref="entry")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="1", order_ref="entry", contract="b", action="BUY", price="100"))
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="2", order_ref="exit", contract="b", action="SELL", price="110"))
        trade = build_economic_learning_projection(db)["actual"]["closed_trades"][0]
    assert trade["forecast_comparability"] == "DECLARED_NET_AT_POSITION_CLOSE"


def test_learning_reliability_subcent_results_keep_precision_until_aggregation(tmp_path):
    with Database.open(tmp_path / "precision.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="precision", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="entry")
        for execution, action, price in (("1", "BUY", "1"), ("2", "SELL", "3.004"), ("3", "BUY", "1"), ("4", "SELL", "3.004")):
            store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution=execution, order_ref="entry" if action == "BUY" else "exit", contract="b", action=action, price=price, quantity="1"))
        actual = build_economic_learning_projection(db)["actual"]
    assert actual["closed_trades"][0]["net_pnl_usd"] == "0.004"
    assert actual["families"][0]["net_pnl_usd"] == "0.01"
    assert actual["families"][0]["win_rate"] == "1.0000"


def test_learning_reliability_bad_binding_still_retains_fill_inventory(tmp_path):
    with Database.open(tmp_path / "binding.sqlite3") as db:
        store = _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="binding", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=observation, order_ref="wrong", contract="c")
        _bind_entry_order(db, observation=observation, order_ref="entry")
        for execution, order_ref, action in (("1", "wrong", "BUY"), ("2", "entry", "BUY"), ("3", "exit", "SELL")):
            store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution=execution, order_ref=order_ref, contract="b", action=action, price="100", quantity="1"))
        actual = build_economic_learning_projection(db)["actual"]
    assert actual["closed_trade_count"] == 0
    assert actual["open_positions"][0]["quantity"] == "1"


def test_learning_reliability_repeated_proposal_hash_preserves_bound_cycle(tmp_path):
    with Database.open(tmp_path / "cycle.sqlite3") as db:
        store = _install_multi_universe(db)
        first = _persist_hypothesis(db, cycle="first", family="FAMILY", symbol="NVDA")
        _persist_hypothesis(db, cycle="second", family="FAMILY", symbol="NVDA")
        _bind_entry_order(db, observation=first, order_ref="entry", cycle="first")
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="1", order_ref="entry", contract="b", action="BUY", price="100"))
        store.import_model_fill(CapitalSleeve.CONTINUOUS_SLEEVE, _model_fill(execution="2", order_ref="exit", contract="b", action="SELL", price="110"))
        trade = build_economic_learning_projection(db)["actual"]["closed_trades"][0]
    assert trade["decision_cycle_id"] == "first"


def test_learning_reliability_observation_id_cannot_be_reused_for_changed_content(tmp_path):
    with Database.open(tmp_path / "observation.sqlite3") as db:
        _install_multi_universe(db)
        observation = _persist_hypothesis(db, cycle="immutable", family="FAMILY", symbol="NVDA")
        with pytest.raises(RuntimeError, match="IDENTITY_CONFLICT"):
            persist_economic_learning_observation(db, {**observation, "method_family": "RENAMED"})


def test_learning_reliability_legacy_shadow_is_visible_but_not_a_timed_score(tmp_path):
    with Database.open(tmp_path / "legacy-shadow.sqlite3") as db:
        observation = _timed_shadow_observation()
        persist_economic_learning_observation(db, observation)
        persist_shadow_outcome(db, {
            "schema": "CODEX_SHADOW_OUTCOME_V1", "shadow_observation_id": observation["observation_id"],
            "decision_cycle_id": "shadow-entry", "capital_sleeve": "REGULAR_SLEEVE",
            "method_family": "INDEX_PULLBACK", "raw_return_pct": "2.0",
        })
        shadow = build_economic_learning_projection(db)["shadow"]
        assert len(load_pending_shadow_candidates(db)) == 1
    assert shadow["scored_count"] == 0
    assert shadow["legacy_outcome_count"] == 1


def test_shadow_candidate_requires_real_ex_ante_evidence():
    candidate = EconomicCandidateAssessment(
        symbol="NVDA",
        sec_type="STK",
        method_family="MOMENTUM",
        direction="LONG",
        disposition="REJECT_AFTER_COSTS",
        estimate_basis="No durable source",
        reason="Insufficient evidence",
        evidence_refs=[],
    )
    accountability = EconomicDecisionAccountability(
        sleeves=[
            SleeveEconomicAccountability(
                capital_sleeve=CapitalSleeve.CONTINUOUS_SLEEVE,
                availability="AVAILABLE",
                strongest_alternatives_examined=[candidate],
                no_identifiable_candidate=False,
                incomplete_evidence=["NO_DURABLE_EVIDENCE"],
                evidence_as_of_utc=datetime(2026, 11, 15, 15, 0, tzinfo=timezone.utc),
                staleness_condition="New evidence",
                next_recheck_trigger="Next cycle",
                methodology_assessment="PRODUCTIVE",
            ),
            SleeveEconomicAccountability(
                capital_sleeve=CapitalSleeve.REGULAR_SLEEVE,
                availability="CLOSED",
                strongest_alternatives_examined=[],
                no_identifiable_candidate=True,
                incomplete_evidence=[],
                evidence_as_of_utc=datetime(2026, 11, 15, 15, 0, tzinfo=timezone.utc),
                staleness_condition="Session opens",
                next_recheck_trigger="Next session",
                methodology_assessment="PRODUCTIVE",
            ),
        ],
        aggregate_assessment="No trade",
    )
    observations = extract_economic_learning_observations(
        SimpleNamespace(
            accepted=True,
            decision=TraderDecision.NO_TRADE,
            proposal=None,
            economic_accountability=accountability,
            transcript=[],
        ),
        decision_cycle_id="cycle-no-evidence",
    )
    assert observations == []


def test_shadow_candidate_is_scored_only_by_later_observed_quote(tmp_path):
    outcome = SimpleNamespace(
        accepted=True,
        decision=TraderDecision.NO_TRADE,
        proposal=None,
        economic_accountability=_accountability(),
        transcript=[_timed_shadow_quote("QUOTE:SPY", "500")],
    )
    observation = [
        item for item in extract_economic_learning_observations(outcome, decision_cycle_id="shadow-entry")
        if item["schema"] == "CODEX_SHADOW_CANDIDATE_V1"
    ][0]
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        persist_economic_learning_observation(db, observation)
        pending = load_pending_shadow_candidates(db)
        matches = match_shadow_outcomes(
            pending,
            [_timed_shadow_quote("later", "510", when="2026-11-16T15:00:00Z")],
            current_cycle_id="shadow-exit",
        )
        assert len(matches) == 1
        assert matches[0]["raw_return_pct"] == "2.0000"
        persist_shadow_outcome(db, matches[0])
        projection = build_economic_learning_projection(db)

    assert projection["shadow"]["scored_count"] == 1
    assert projection["shadow"]["pending_count"] == 0
    assert projection["shadow"]["included_in_actual_pnl"] is False


def record(**overrides):
    return build_regret_record(
        decision_cycle_id="cycle-regret-1",
        candidate={"symbol": "NVDA", "sec_type": "OPT", "strike": "200", "right": "C"},
        ex_ante_evidence=EX_ANTE_EVIDENCE,
        rejection_reason_codes=("EXPERIMENT_CAPITAL_BOUNDARY",),
        **overrides,
    )


def test_regret_record_preserves_candidate_cycle_evidence_and_reason():
    item = record()

    assert item["candidate"]["symbol"] == "NVDA"
    assert item["decision_cycle_id"] == "cycle-regret-1"
    assert item["ex_ante_evidence_sha256"] == sha256_json(EX_ANTE_EVIDENCE)
    assert item["rejection_reason_codes"] == ["EXPERIMENT_CAPITAL_BOUNDARY"]
    assert item["rejection_mechanism"]
    assert item["ex_ante_evidence"] == EX_ANTE_EVIDENCE
    assert item["timestamp_utc"]
    assert item["ex_post_outcome"] is None


def test_regret_record_rejects_unidentifiable_candidate():
    with pytest.raises(ValueError, match="identifiable candidate"):
        build_regret_record(
            decision_cycle_id="cycle-regret-2",
            candidate={},
            ex_ante_evidence=EX_ANTE_EVIDENCE,
            rejection_reason_codes=("NO_EDGE_FOUND",),
        )


def test_regret_record_requires_real_ex_ante_evidence():
    with pytest.raises(ValueError, match="ex-ante evidence"):
        build_regret_record(
            decision_cycle_id="cycle-regret-3",
            candidate={"symbol": "AAPL", "sec_type": "STK"},
            ex_ante_evidence={},
            rejection_reason_codes=("NO_EDGE_FOUND",),
        )


def test_no_identifiable_candidate_yields_observational_note_not_fake_record():
    note = observation_without_identifiable_candidate(
        decision_cycle_id="cycle-regret-4",
        reason_codes=("NO_EDGE_FOUND",),
    )

    assert note["observation_type"] == "NO_IDENTIFIABLE_REJECTED_CANDIDATE"
    assert "candidate" not in note
    assert note["reason_codes"] == ["NO_EDGE_FOUND"]


def test_record_is_observational_only_despite_sample_size():
    """Ruling U2: sample_size/repeated_mechanism are descriptive fields.

    No count, however large, may automatically transition policy status.
    """

    item = record()
    for sample_size in (1, 3, 10, 1000):
        item = record(
            sample_size=sample_size,
            repeated_mechanism=(sample_size > 1),
        )
        assert item["policy_status"] == "OBSERVATION"
        assert item["sample_size"] == sample_size
        assert item["repeated_mechanism"] == (sample_size > 1)


def test_no_automatic_policy_change_states_exist():
    import ibkr_paper_30d.decision_diagnostics as module

    source = json.dumps(
        {
            "module": inspect_source(module),
        }
    ).lower()
    for forbidden in (
        "policy_changed",
        "loosen_threshold",
        "tighten_threshold",
        "change_strategy",
    ):
        assert forbidden not in source, forbidden


def inspect_source(module):
    import inspect

    return inspect.getsource(module)


def test_ex_post_outcome_attached_later_without_policy_flip():
    item = record()
    updated = {
        **item,
        "ex_post_outcome": {"observed_price": "6.10", "direction_favorable": True},
        "ex_post_observed_at_utc": "2026-09-24T21:00:00Z",
    }

    assert updated["ex_post_outcome"]["observed_price"] == "6.10"
    assert updated["policy_status"] == "OBSERVATION"


def test_uncertainty_is_recorded_descriptively():
    item = record()
    assert "uncertainty" in item
    assert item["uncertainty"]["sample_size_note"]


def test_persist_and_load_round_trip(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        event_id = persist_regret_record(db, record())
        rows = db.execute(
            "SELECT payload_json FROM autonomous_research_events "
            "WHERE event_type='regret_observation'"
        ).fetchall()

    assert rows
    loaded = load_regret_records(tmp_path / "autonomous.sqlite3")
    assert len(loaded) == 1
    assert loaded[0]["candidate"]["symbol"] == "NVDA"
    assert loaded[0]["ex_ante_evidence_sha256"] == record()["ex_ante_evidence_sha256"]


def test_persisted_payload_hash_matches(tmp_path):
    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        persist_regret_record(db, record())
        row = db.execute(
            "SELECT payload_json, payload_sha256 FROM autonomous_research_events "
            "WHERE event_type='regret_observation'"
        ).fetchone()

    payload = json.loads(row[0])
    assert sha256_json(payload) == row[1]


def test_persist_survives_decimal_evidence_in_ex_ante_snapshot(tmp_path):
    """A record whose ex-ante evidence contains canonical-JSON extended
    types (Decimal) must persist identically to how it hashes."""

    from decimal import Decimal as D

    item = build_regret_record(
        decision_cycle_id="cycle-decimal-1",
        candidate={"symbol": "AAPL", "sec_type": "STK"},
        ex_ante_evidence={"implied_vol": D("0.23"), "delta": D("-0.42")},
        rejection_reason_codes=("NO_EDGE_FOUND",),
    )

    with Database.open(tmp_path / "autonomous.sqlite3") as db:
        persist_regret_record(db, item)
        row = db.execute(
            "SELECT payload_json, payload_sha256 FROM autonomous_research_events "
            "WHERE event_type='regret_observation'"
        ).fetchone()

    payload = json.loads(row[0])
    assert payload["observation"]["candidate"]["symbol"] == "AAPL"
    assert sha256_json(payload) == row[1]
