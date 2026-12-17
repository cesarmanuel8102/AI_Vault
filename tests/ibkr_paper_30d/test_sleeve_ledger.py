from __future__ import annotations

from decimal import Decimal

import pytest

from ibkr_paper_30d.continuity_schema import install_continuity_schema_v3
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
from ibkr_paper_30d.contract_ownership import (
    ContractOwnershipStore,
    canonical_contract_identity,
)
from ibkr_paper_30d.multi_universe_schema import install_multi_universe_schema_v4
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.sleeve_ledger import (
    CarryForwardPosition,
    CurrencyBalance,
    RegularCarryForward,
    SleeveLedgerError,
    SleeveLedgerStore,
)
from ibkr_paper_30d.successor_schema import install_successor_schema_v2


def _store(tmp_path) -> tuple[Database, SleeveLedgerStore]:
    db = Database.open(tmp_path / "sleeves.sqlite3")
    install_successor_schema_v2(db)
    install_continuity_schema_v3(db)
    install_multi_universe_schema_v4(db)
    return db, SleeveLedgerStore(db)


def _carry(*, source_hash: str = "a" * 64) -> RegularCarryForward:
    return RegularCarryForward(
        allocation_usd=Decimal("500.00"),
        currency_balances=(
            CurrencyBalance(currency="USD", amount=Decimal("420.00")),
            CurrencyBalance(currency="EUR", amount=Decimal("40.00")),
        ),
        positions=(
            CarryForwardPosition(
                contract_identity_sha256="b" * 64,
                quantity=Decimal("2"),
                multiplier=Decimal("1"),
                average_cost=Decimal("35.00"),
                mark=Decimal("40.00"),
                market_value_usd=Decimal("80.00"),
            ),
        ),
        open_order_count=1,
        fill_count=3,
        fees_usd=Decimal("5.25"),
        realized_pnl_usd=Decimal("12.50"),
        unrealized_pnl_usd=Decimal("10.00"),
        historical_event_sha256=("c" * 64, "d" * 64),
        source_ledger_sha256=source_hash,
    )


def test_regular_bootstrap_preserves_exact_day1_economics(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        carry = _carry()
        receipt = store.bootstrap_regular(carry)
        state = store.project(CapitalSleeve.REGULAR_SLEEVE)

        assert receipt.duplicate is False
        assert state.initialized is True
        assert state.allocation_usd == Decimal("500.00")
        assert state.currency_balances == carry.currency_balances
        assert state.positions == carry.positions
        assert state.open_order_count == 1
        assert state.fill_count == 3
        assert state.fees_usd == Decimal("5.25")
        assert state.realized_pnl_usd == Decimal("12.50")
        assert state.unrealized_pnl_usd == Decimal("10.00")
        assert state.historical_event_sha256 == ("c" * 64, "d" * 64)
        assert state.source_ledger_sha256 == "a" * 64
    finally:
        db.close()


def test_continuous_bootstrap_is_exactly_usd_500_and_flat(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        receipt = store.bootstrap_continuous()
        state = store.project(CapitalSleeve.CONTINUOUS_SLEEVE)

        assert receipt.duplicate is False
        assert state.allocation_usd == Decimal("500.00")
        assert state.currency_balances == (
            CurrencyBalance(currency="USD", amount=Decimal("500.00")),
        )
        assert state.realized_pnl_usd == Decimal("0.00")
        assert state.unrealized_pnl_usd == Decimal("0.00")
        assert state.positions == ()
        assert state.open_order_count == 0
        assert state.fill_count == 0
    finally:
        db.close()


def test_bootstrap_in_transaction_variants_require_caller_transaction(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        with pytest.raises(
            SleeveLedgerError, match="ATOMIC_BOOTSTRAP_TRANSACTION_REQUIRED"
        ):
            store.bootstrap_regular_in_transaction(_carry())
        with pytest.raises(
            SleeveLedgerError, match="ATOMIC_BOOTSTRAP_TRANSACTION_REQUIRED"
        ):
            store.bootstrap_continuous_in_transaction()

        with db.transaction():
            regular = store.bootstrap_regular_in_transaction(_carry())
            continuous = store.bootstrap_continuous_in_transaction()
        assert regular.event_type == "REGULAR_BOOTSTRAP"
        assert continuous.event_type == "CONTINUOUS_BOOTSTRAP"
        assert store.project(CapitalSleeve.CONTINUOUS_SLEEVE).positions == ()
    finally:
        db.close()


def test_regular_bootstrap_retry_requires_identical_carry_hash(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        first = store.bootstrap_regular(_carry())
        retry = store.bootstrap_regular(_carry())
        assert retry.duplicate is True
        assert retry.event_sha256 == first.event_sha256

        with pytest.raises(SleeveLedgerError, match="BOOTSTRAP_CONFLICT"):
            store.bootstrap_regular(_carry(source_hash="e" * 64))
        assert store.project(CapitalSleeve.REGULAR_SLEEVE).event_count == 1
    finally:
        db.close()


def test_currency_balances_are_separate_and_aggregate_by_currency(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        store.bootstrap_regular(_carry())
        store.bootstrap_extended()
        store.append(
            CapitalSleeve.EXTENDED_SLEEVE,
            "CURRENCY_CREDIT",
            {"currency": "EUR", "amount": "25.00"},
        )

        all_state = store.project_all()
        assert all_state.regular.balance("USD") == Decimal("420.00")
        assert all_state.extended.balance("USD") == Decimal("500.00")
        assert all_state.regular.balance("EUR") == Decimal("40.00")
        assert all_state.extended.balance("EUR") == Decimal("25.00")
        assert all_state.aggregate_balance("USD") == Decimal("920.00")
        assert all_state.aggregate_balance("EUR") == Decimal("65.00")
    finally:
        db.close()


def test_one_sleeve_cannot_spend_or_pledge_the_others_currency(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        store.bootstrap_regular(_carry())
        store.bootstrap_extended()

        with pytest.raises(SleeveLedgerError, match="SLEEVE_CURRENCY_INSUFFICIENT"):
            store.append(
                CapitalSleeve.EXTENDED_SLEEVE,
                "CURRENCY_DEBIT",
                {"currency": "EUR", "amount": "1.00"},
            )
        with pytest.raises(SleeveLedgerError, match="CROSS_SLEEVE_PLEDGE_FORBIDDEN"):
            store.append(
                CapitalSleeve.EXTENDED_SLEEVE,
                "LIABILITY_RESERVED",
                {
                    "amount_usd": "100.00",
                    "collateral_sleeve": "REGULAR_SLEEVE",
                },
            )

        assert store.project(CapitalSleeve.REGULAR_SLEEVE).balance("EUR") == Decimal(
            "40.00"
        )
        assert store.project(CapitalSleeve.EXTENDED_SLEEVE).balance("EUR") == Decimal(
            "0.00"
        )
    finally:
        db.close()


def test_model_fill_import_posts_exact_economics_once_and_preserves_reservation(
    tmp_path,
) -> None:
    db, store = _store(tmp_path)
    sleeve = CapitalSleeve.CONTINUOUS_SLEEVE
    try:
        store.bootstrap_continuous()
        with db.transaction():
            store.reserve_liability_in_transaction(
                sleeve,
                amount_usd=Decimal("482.60"),
                reservation_key="model:sol-entry",
            )
        fill = {
            "execution_id_sha256": "e" * 64,
            "order_ref": "codex-ibkr-paper-30d-a-sol",
            "contract_identity_sha256": "f" * 64,
            "action": "BUY",
            "quantity": "4.7",
            "price": "102.22",
            "multiplier": "1",
            "commission_usd": "1.75",
            "authority_event_sha256": ["a" * 64],
        }

        first = store.import_model_fill(sleeve, fill)
        retry = store.import_model_fill(sleeve, fill)
        state = store.project(sleeve)

        assert first.duplicate is False
        assert retry.duplicate is True
        assert retry.event_sha256 == first.event_sha256
        assert state.balance("USD") == Decimal("17.816")
        assert state.fees_usd == Decimal("1.75")
        assert state.reserved_liability_usd == Decimal("482.60")
        assert (
            sum(
                event["event_type"] == "MODEL_FILL_IMPORTED"
                for event in store._events()
            )
            == 1
        )
    finally:
        db.close()


def test_model_fill_import_rejects_conflicting_replay_without_mutation(
    tmp_path,
) -> None:
    db, store = _store(tmp_path)
    sleeve = CapitalSleeve.CONTINUOUS_SLEEVE
    try:
        store.bootstrap_continuous()
        fill = {
            "execution_id_sha256": "e" * 64,
            "order_ref": "codex-ibkr-paper-30d-a-sol",
            "contract_identity_sha256": "f" * 64,
            "action": "BUY",
            "quantity": "1",
            "price": "100",
            "multiplier": "1",
            "commission_usd": "1",
            "authority_event_sha256": ["a" * 64],
        }
        store.import_model_fill(sleeve, fill)
        event_count = store.project(sleeve).event_count

        with pytest.raises(SleeveLedgerError, match="MODEL_FILL_IMPORT_CONFLICT"):
            store.import_model_fill(sleeve, {**fill, "price": "101"})

        assert store.project(sleeve).event_count == event_count
    finally:
        db.close()


def test_missing_model_fill_commission_is_adjusted_once_with_provenance(
    tmp_path,
) -> None:
    db, store = _store(tmp_path)
    sleeve = CapitalSleeve.REGULAR_SLEEVE
    try:
        store.bootstrap_regular(_carry())
        fill = {
            "execution_id_sha256": "e" * 64,
            "order_ref": "codex-ibkr-paper-30d-p-hae",
            "contract_identity_sha256": "f" * 64,
            "action": "SELL",
            "quantity": "4",
            "price": "118.25",
            "multiplier": "1",
            "commission_usd": "0",
            "authority_event_sha256": ["a" * 64],
        }
        store.import_model_fill(sleeve, fill)
        assert store.model_fill_commission_recorded("e" * 64) is False
        before = store.project(sleeve)

        first = store.adjust_model_fill_commission(
            sleeve,
            execution_id_sha256="e" * 64,
            effective_commission_usd=Decimal("1.0097558"),
            evidence_sha256="b" * 64,
        )
        retry = store.adjust_model_fill_commission(
            sleeve,
            execution_id_sha256="e" * 64,
            effective_commission_usd=Decimal("1.0097558"),
            evidence_sha256="c" * 64,
        )
        after = store.project(sleeve)

        assert first.duplicate is False
        assert retry.duplicate is True
        assert store.model_fill_commission_recorded("e" * 64) is True
        assert after.balance("USD") == before.balance("USD") - Decimal("1.0097558")
        assert after.fees_usd == before.fees_usd + Decimal("1.0097558")
        assert (
            sum(
                event["event_type"] == "MODEL_FILL_COMMISSION_ADJUSTED"
                for event in store._events()
            )
            == 1
        )
    finally:
        db.close()


def test_model_fill_commission_adjustment_rejects_conflict(tmp_path) -> None:
    db, store = _store(tmp_path)
    sleeve = CapitalSleeve.CONTINUOUS_SLEEVE
    try:
        store.bootstrap_continuous()
        fill = {
            "execution_id_sha256": "e" * 64,
            "order_ref": "codex-ibkr-paper-30d-a-sol",
            "contract_identity_sha256": "f" * 64,
            "action": "SELL",
            "quantity": "1",
            "price": "100",
            "multiplier": "1",
            "commission_usd": "0",
            "authority_event_sha256": ["a" * 64],
        }
        store.import_model_fill(sleeve, fill)
        store.adjust_model_fill_commission(
            sleeve,
            execution_id_sha256="e" * 64,
            effective_commission_usd=Decimal("1"),
            evidence_sha256="b" * 64,
        )

        with pytest.raises(SleeveLedgerError, match="MODEL_FILL_COMMISSION_CONFLICT"):
            store.adjust_model_fill_commission(
                sleeve,
                execution_id_sha256="e" * 64,
                effective_commission_usd=Decimal("2"),
                evidence_sha256="c" * 64,
            )
    finally:
        db.close()


def test_broker_snapshot_projects_owned_positions_orders_fills_and_fees(
    tmp_path,
) -> None:
    db, store = _store(tmp_path)
    contract = canonical_contract_identity(
        {
            "conId": 9001,
            "secType": "FUT",
            "currency": "USD",
            "exchange": "GLOBEX",
            "localSymbol": "MESZ6",
            "multiplier": "5",
        }
    )
    try:
        store.bootstrap_regular(_carry())
        store.bootstrap_extended()
        ownership = ContractOwnershipStore(db)
        ownership.claim(CapitalSleeve.EXTENDED_SLEEVE, contract)
        receipt = store.reconcile_broker_snapshot(
            {
                "positions": [
                    {
                        "contract_identity_sha256": contract.sha256,
                        "quantity": "1",
                        "multiplier": "5",
                        "average_cost": "10",
                        "mark": "11",
                        "market_value_usd": "55",
                    }
                ],
                "open_orders": [{"contract_identity_sha256": contract.sha256}],
                "executions": [
                    {
                        "contract_identity_sha256": contract.sha256,
                        "execution_id_hash": "e" * 64,
                        "commission": "1.25",
                    }
                ],
            },
            ownership.projection(),
        )
        state = store.project(CapitalSleeve.EXTENDED_SLEEVE)
        assert receipt[CapitalSleeve.EXTENDED_SLEEVE.value]
        assert state.positions[0].contract_identity_sha256 == contract.sha256
        assert state.open_order_count == 1
        assert state.fill_count == 1
        assert state.fees_usd == Decimal("1.25")
        observation_version = db.execute(
            "SELECT version FROM experiment_state WHERE experiment_id=?",
            (store.RECONCILIATION_OBSERVATION_ID,),
        ).fetchone()[0]
        again = store.reconcile_broker_snapshot(
            {
                "positions": [
                    {
                        "contract_identity_sha256": contract.sha256,
                        "quantity": "1",
                        "multiplier": "5",
                        "average_cost": "10",
                        "mark": "11",
                        "market_value_usd": "55",
                    }
                ],
                "open_orders": [{"contract_identity_sha256": contract.sha256}],
                "executions": [
                    {
                        "contract_identity_sha256": contract.sha256,
                        "execution_id_hash": "e" * 64,
                        "commission": "1.25",
                    }
                ],
            },
            ownership.projection(),
        )
        assert again == receipt
        assert (
            state.event_count + 0
            == store.project(CapitalSleeve.EXTENDED_SLEEVE).event_count
        )
        refreshed_version = db.execute(
            "SELECT version FROM experiment_state WHERE experiment_id=?",
            (store.RECONCILIATION_OBSERVATION_ID,),
        ).fetchone()[0]
        assert refreshed_version == observation_version + 1
    finally:
        db.close()


def test_broker_snapshot_recurrence_records_transition_back_to_prior_state(
    tmp_path,
) -> None:
    db, store = _store(tmp_path)
    contract = canonical_contract_identity(
        {
            "conId": 9002,
            "secType": "CRYPTO",
            "currency": "USD",
            "exchange": "PAXOS",
            "localSymbol": "BCH.USD",
            "multiplier": "1",
        }
    )
    try:
        store.bootstrap_regular(_carry())
        store.bootstrap_extended()
        ownership = ContractOwnershipStore(db)
        ownership.claim(CapitalSleeve.EXTENDED_SLEEVE, contract)

        flat_receipt = store.reconcile_broker_snapshot(
            {"positions": [], "open_orders": [], "executions": []},
            ownership.projection(),
        )
        store.reconcile_broker_snapshot(
            {
                "positions": [],
                "open_orders": [{"contract_identity_sha256": contract.sha256}],
                "executions": [],
            },
            ownership.projection(),
        )
        returned_flat_receipt = store.reconcile_broker_snapshot(
            {"positions": [], "open_orders": [], "executions": []},
            ownership.projection(),
        )

        state = store.project(CapitalSleeve.EXTENDED_SLEEVE)
        assert state.open_order_count == 0
        assert (
            returned_flat_receipt[CapitalSleeve.EXTENDED_SLEEVE.value]
            != flat_receipt[CapitalSleeve.EXTENDED_SLEEVE.value]
        )
    finally:
        db.close()


def test_fresh_broker_valuation_updates_pnl_without_resetting_allocation(tmp_path):
    db, store = _store(tmp_path)
    try:
        store.bootstrap_regular(_carry())
        store.bootstrap_extended()
        ownership = {
            "active_contracts": [
                {"contract_identity_sha256": "b" * 64, "sleeve": "REGULAR_SLEEVE"}
            ]
        }
        store.append(
            CapitalSleeve.EXTENDED_SLEEVE, "REALIZED_PNL", {"amount_usd": "-7.389627"}
        )
        store.reconcile_broker_snapshot(
            {
                "executions": [
                    {
                        "contract_identity_sha256": "b" * 64,
                        "execution_id_hash": "e" * 64,
                        "commission": "1.25",
                    }
                ],
                "positions": [
                    {
                        "contract_identity_sha256": "b" * 64,
                        "quantity": "2",
                        "multiplier": "1",
                        "average_cost": "36",
                        "mark": "42",
                        "market_value_usd": "84",
                        "mark_fresh": True,
                    }
                ],
            },
            ownership,
        )
        state = store.project(CapitalSleeve.REGULAR_SLEEVE)
        assert state.unrealized_pnl_usd == Decimal("12")
        assert state.realized_pnl_usd == Decimal("12.50")
        assert state.allocation_usd == Decimal("500")
        assert state.valuation_status == "FRESH"
        assert state.fees_usd == Decimal("1.25")
        assert state.fees_deductible_usd == Decimal("5.25")
        assert store.project(CapitalSleeve.EXTENDED_SLEEVE).realized_pnl_usd == Decimal(
            "-7.389627"
        )
        assert store.project(CapitalSleeve.EXTENDED_SLEEVE).allocation_usd == Decimal(
            "500"
        )
        store.reconcile_broker_snapshot(
            {
                "positions": [
                    {
                        "contract_identity_sha256": "b" * 64,
                        "quantity": "2",
                        "multiplier": "1",
                        "average_cost": "36",
                        "mark": "0",
                        "market_value_usd": "0",
                        "mark_fresh": False,
                    }
                ]
            },
            ownership,
        )
        stale = store.project(CapitalSleeve.REGULAR_SLEEVE)
        assert stale.unrealized_pnl_usd == Decimal("12")
        assert stale.valuation_status == "UNAVAILABLE"
    finally:
        db.close()


def test_capital_contribution_increases_allocation_and_cash_only(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        store.bootstrap_regular(_carry())
        before = store.project(CapitalSleeve.REGULAR_SLEEVE)

        with db.transaction():
            receipt = store.contribute_capital_in_transaction(
                CapitalSleeve.REGULAR_SLEEVE,
                amount_usd=Decimal("9500"),
                contribution_id="owner-capital-10k-regular",
                authorization_sha256="f" * 64,
            )

        after = store.project(CapitalSleeve.REGULAR_SLEEVE)
        assert receipt.duplicate is False
        assert after.allocation_usd == Decimal("10000.00")
        assert after.balance("USD") == before.balance("USD") + Decimal("9500")
        assert after.realized_pnl_usd == before.realized_pnl_usd
        assert after.unrealized_pnl_usd == before.unrealized_pnl_usd
        assert after.fees_usd == before.fees_usd
        assert after.positions == before.positions
    finally:
        db.close()


def test_capital_contribution_is_idempotent_and_conflicts_fail_closed(tmp_path) -> None:
    db, store = _store(tmp_path)
    try:
        store.bootstrap_continuous()
        with db.transaction():
            first = store.contribute_capital_in_transaction(
                CapitalSleeve.CONTINUOUS_SLEEVE,
                amount_usd=Decimal("9500"),
                contribution_id="owner-capital-10k-continuous",
                authorization_sha256="e" * 64,
            )
        with db.transaction():
            retry = store.contribute_capital_in_transaction(
                CapitalSleeve.CONTINUOUS_SLEEVE,
                amount_usd=Decimal("9500"),
                contribution_id="owner-capital-10k-continuous",
                authorization_sha256="e" * 64,
            )
        assert retry.duplicate is True
        assert retry.event_sha256 == first.event_sha256
        assert store.project(CapitalSleeve.CONTINUOUS_SLEEVE).allocation_usd == Decimal(
            "10000"
        )

        with db.transaction(), pytest.raises(
            SleeveLedgerError, match="CAPITAL_CONTRIBUTION_CONFLICT"
        ):
            store.contribute_capital_in_transaction(
                CapitalSleeve.CONTINUOUS_SLEEVE,
                amount_usd=Decimal("9499"),
                contribution_id="owner-capital-10k-continuous",
                authorization_sha256="e" * 64,
            )
    finally:
        db.close()

def test_assisted_exit_is_visible_only_in_broker_reconciliation(tmp_path):
    db, store = _store(tmp_path)
    with db:
        store.bootstrap_continuous()
        fill = {"contract_identity_sha256": "2"*64, "commission_usd": "0.6051"}
        store.append(CapitalSleeve.CONTINUOUS_SLEEVE, "OWNER_ASSISTED_EXIT_IMPORTED",
                     {"execution_id_sha256": "1"*64, "fill": fill})
        assert not store.durable_model_fill_executions()
        assert store.durable_broker_fill_executions() == (
            {"execution_id_hash": "1"*64, "contract_identity_sha256": "2"*64, "commission": "0.6051"},
        )
