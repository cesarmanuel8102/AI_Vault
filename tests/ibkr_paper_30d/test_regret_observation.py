from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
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
        transcript=[{
            "type": "research_result",
            "round": 1,
            "payload": {
                "tool": "QUOTE",
                "success": True,
                "data": {"contract": {"symbol": "SPY", "secType": "STK"}, "bid": "500", "ask": "500.20"},
            },
        }],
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
) -> None:
    payload = {
        "schema": "EXPERIMENT_ORDER_REGISTRY_V3",
        "lifecycle_event": "ISSUED_PRE_SEND",
        "order_ref": order_ref,
        "proposal_sha256": observation["proposal_sha256"],
        "contract_identity_sha256": contract * 64,
        "action": action,
    }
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
        transcript=[{
            "type": "research_result",
            "round": 1,
            "payload": {"tool": "QUOTE", "success": True, "data": {"contract": {"symbol": "SPY", "secType": "STK"}, "last": "500"}},
        }],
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
            [{"type": "research_result", "round": 1, "payload": {"tool": "QUOTE", "success": True, "data": {"contract": {"symbol": "SPY", "secType": "STK"}, "last": "510"}}}],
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
