from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from ibkr_paper_30d.autonomous_exit import (
    CompletedOrderEvidence,
    ContractIdentity,
    ExecutionEvidence,
    LegIdentity,
    PositionSnapshot,
    ProtectionOrderRejected,
    RecognitionStatus,
    SubmittedOrder,
    WatchdogAction,
    WatchdogState,
    build_close_order,
    build_protection_order,
    recognize_fill,
    recognize_from_source,
    watchdog_decision,
)

D = Decimal
ACCOUNT = "DU0000000"
REF = "entry-FAM-1"
LEGS = (LegIdentity(111, 1, "SELL"), LegIdentity(222, 1, "BUY"))
BAG_SUBMITTED_CONTRACT = ContractIdentity(0, "SPY", "BAG", "USD", LEGS)
BAG_RESOLVED_CONTRACT = ContractIdentity(999, "SPY", "BAG", "USD", LEGS)
STK_CONTRACT = ContractIdentity(756733, "SPY", "STK", "USD")


def bag_submitted(**overrides) -> SubmittedOrder:
    base = SubmittedOrder(
        order_ref=REF, order_id=237, client_id=19761, account=ACCOUNT,
        action="BUY", order_type="LMT", total_quantity=D(2),
        contract=BAG_SUBMITTED_CONTRACT,
    )
    return replace(base, **overrides)


def bag_completed(**overrides) -> CompletedOrderEvidence:
    # The 2026-12-17 pattern: zeroed API ids and total quantity, routed
    # contract and positive permId supplied by the completed-order record.
    base = CompletedOrderEvidence(
        order_ref=REF, order_id=0, client_id=0, perm_id=123456,
        account=ACCOUNT, action="BUY", order_type="LMT", status="Filled",
        total_quantity=D(0), filled_quantity=D(2),
        contract=BAG_RESOLVED_CONTRACT,
    )
    return replace(base, **overrides)


def bag_parent_execution(**overrides) -> ExecutionEvidence:
    base = ExecutionEvidence(
        exec_id="exec-parent-1", order_ref=REF, perm_id=123456, order_id=237,
        client_id=19761, account=ACCOUNT, side="BOT", shares=D(2),
        price=D("-1.20"), cum_quantity=D(2), avg_price=D("-1.20"),
        contract=BAG_RESOLVED_CONTRACT,
    )
    return replace(base, **overrides)


def leg_execution(con_id, side, shares=D(2), exec_id=None) -> ExecutionEvidence:
    return ExecutionEvidence(
        exec_id=exec_id or f"exec-leg-{con_id}", order_ref=REF, perm_id=123456,
        order_id=237, client_id=19761, account=ACCOUNT, side=side,
        shares=shares, price=D("2.00"), cum_quantity=shares,
        avg_price=D("2.00"),
        contract=ContractIdentity(con_id, "SPY", "OPT", "USD"),
    )


def stk_submitted(**overrides) -> SubmittedOrder:
    base = SubmittedOrder(
        order_ref=REF, order_id=238, client_id=19761, account=ACCOUNT,
        action="BUY", order_type="LMT", total_quantity=D(10),
        contract=STK_CONTRACT,
    )
    return replace(base, **overrides)


def stk_completed(**overrides) -> CompletedOrderEvidence:
    base = CompletedOrderEvidence(
        order_ref=REF, order_id=0, client_id=0, perm_id=654321,
        account=ACCOUNT, action="BUY", order_type="LMT", status="Filled",
        total_quantity=D(0), filled_quantity=D(10), contract=STK_CONTRACT,
    )
    return replace(base, **overrides)


def stk_execution(**overrides) -> ExecutionEvidence:
    base = ExecutionEvidence(
        exec_id="exec-stk-1", order_ref=REF, perm_id=654321, order_id=238,
        client_id=19761, account=ACCOUNT, side="BOT", shares=D(10),
        price=D("500.00"), cum_quantity=D(10), avg_price=D("500.00"),
        contract=STK_CONTRACT,
    )
    return replace(base, **overrides)


class FakeEvidenceSource:
    """In-memory double for the read-only broker evidence source."""

    def __init__(self, completed=(), executions=(), error=None):
        self._completed = list(completed)
        self._executions = list(executions)
        self._error = error

    def completed_orders(self):
        if self._error is not None:
            raise self._error
        return list(self._completed)

    def executions(self):
        if self._error is not None:
            raise self._error
        return list(self._executions)


# ---------------------------------------------------------------------------
# Recognition: the incident pattern, generalized
# ---------------------------------------------------------------------------


def test_bag_immediate_full_fill_recognized_from_join():
    result = recognize_fill(
        bag_submitted(),
        [bag_completed()],
        [bag_parent_execution(), leg_execution(111, "SLD"), leg_execution(222, "BOT")],
    )
    assert result.status is RecognitionStatus.RESOLVED
    assert result.filled_quantity == D(2)
    assert result.remaining_quantity == D(0)
    assert result.perm_id == 123456
    assert result.contract == BAG_RESOLVED_CONTRACT
    assert result.avg_fill_price == D("-1.20")
    assert len(result.execution_ids) == 3


def test_non_bag_immediate_fill_recognized():
    result = recognize_fill(stk_submitted(), [stk_completed()], [stk_execution()])
    assert result.status is RecognitionStatus.RESOLVED
    assert result.filled_quantity == D(10)


def test_partial_immediate_fill_bag_and_non_bag():
    # Partial fill that vanished from the snapshot: terminal record says
    # Cancelled with 1 of 2 filled; executions explain exactly that 1.
    bag = recognize_fill(
        bag_submitted(),
        [bag_completed(status="Cancelled", filled_quantity=D(1))],
        [bag_parent_execution(shares=D(1), cum_quantity=D(1))],
    )
    assert bag.status is RecognitionStatus.RESOLVED_PARTIAL
    assert bag.is_partial
    assert bag.filled_quantity == D(1)
    assert bag.remaining_quantity == D(1)

    stk = recognize_fill(
        stk_submitted(),
        [stk_completed(status="Cancelled", filled_quantity=D(4))],
        [stk_execution(shares=D(4), cum_quantity=D(4))],
    )
    assert stk.status is RecognitionStatus.RESOLVED_PARTIAL
    assert stk.remaining_quantity == D(6)


def test_multiple_parent_executions_sum_to_fill():
    result = recognize_fill(
        stk_submitted(),
        [stk_completed()],
        [
            stk_execution(exec_id="e1", shares=D(4), cum_quantity=D(4)),
            stk_execution(exec_id="e2", shares=D(6), cum_quantity=D(10)),
        ],
    )
    assert result.status is RecognitionStatus.RESOLVED
    assert result.execution_ids == ("e1", "e2")


def test_sell_direction_recognized():
    result = recognize_fill(
        stk_submitted(action="SELL"),
        [stk_completed(action="SELL")],
        [stk_execution(side="SLD")],
    )
    assert result.status is RecognitionStatus.RESOLVED


def test_terminal_zero_fill_is_resolved_no_fill():
    result = recognize_fill(
        stk_submitted(),
        [stk_completed(status="Cancelled", filled_quantity=D(0))],
        [],
    )
    assert result.status is RecognitionStatus.RESOLVED_NO_FILL
    assert result.filled_quantity == D(0)
    assert result.remaining_quantity == D(10)


def test_absent_evidence_is_unresolved_never_zero_fill():
    result = recognize_fill(stk_submitted(), [], [])
    assert result.status is RecognitionStatus.UNRESOLVED
    assert result.reason_codes == ("EVIDENCE_ABSENT",)
    assert result.filled_quantity is None


def test_executions_without_completed_order_unresolved():
    result = recognize_fill(stk_submitted(), [], [stk_execution()])
    assert result.status is RecognitionStatus.UNRESOLVED
    assert "MISSING_COMPLETED_ORDER" in result.reason_codes


def test_completed_without_executions_unresolved():
    result = recognize_fill(stk_submitted(), [stk_completed()], [])
    assert result.status is RecognitionStatus.UNRESOLVED
    assert "MISSING_EXECUTIONS" in result.reason_codes


@pytest.mark.parametrize("error", [TimeoutError(), ConnectionError(), OSError("closed")])
def test_timeout_or_closed_session_is_absent_evidence(error):
    source = FakeEvidenceSource(error=error)
    result = recognize_from_source(stk_submitted(), source)
    assert result.status is RecognitionStatus.UNRESOLVED
    assert result.reason_codes == ("EVIDENCE_UNAVAILABLE",)
    assert result.filled_quantity is None


def test_recognize_from_source_happy_path():
    source = FakeEvidenceSource([stk_completed()], [stk_execution()])
    assert recognize_from_source(stk_submitted(), source).resolved


def test_duplicates_idempotent_and_restart_replay_identical():
    completed = [bag_completed(), bag_completed()]
    executions = [
        bag_parent_execution(), bag_parent_execution(),
        leg_execution(111, "SLD"), leg_execution(111, "SLD"),
        leg_execution(222, "BOT"), leg_execution(222, "BOT"),
    ]
    first = recognize_fill(bag_submitted(), completed, executions)
    # Simulated restart: reprocess the same events, in another order.
    replay = recognize_fill(
        bag_submitted(), list(reversed(completed)), list(reversed(executions))
    )
    assert first.status is RecognitionStatus.RESOLVED
    assert first == replay


def test_conflicting_duplicate_exec_id_unresolved():
    result = recognize_fill(
        stk_submitted(),
        [stk_completed()],
        [stk_execution(), stk_execution(shares=D(9), cum_quantity=D(9))],
    )
    assert result.status is RecognitionStatus.UNRESOLVED
    assert "CONFLICTING_EXECUTION_DUPLICATE" in result.reason_codes


def test_conflicting_completed_orders_unresolved():
    result = recognize_fill(
        stk_submitted(),
        [stk_completed(), stk_completed(perm_id=999999)],
        [stk_execution()],
    )
    assert result.status is RecognitionStatus.UNRESOLVED
    assert "CONFLICTING_COMPLETED_ORDERS" in result.reason_codes


@pytest.mark.parametrize(
    "completed_overrides,code",
    [
        ({"status": "Submitted"}, "COMPLETED_ORDER_NOT_TERMINAL"),
        ({"perm_id": 0}, "COMPLETED_PERM_ID_MISSING"),
        ({"order_id": 999}, "ORDER_ID_MISMATCH"),
        ({"client_id": 42}, "CLIENT_ID_MISMATCH"),
        ({"account": "DU9999999"}, "ACCOUNT_MISMATCH"),
        ({"action": "SELL"}, "ACTION_MISMATCH"),
        ({"order_type": "MKT"}, "ORDER_TYPE_MISMATCH"),
        ({"total_quantity": D(11)}, "TOTAL_QUANTITY_MISMATCH"),
        ({"filled_quantity": D(11)}, "FILLED_QUANTITY_INVALID"),
        ({"filled_quantity": D(9)}, "FILLED_STATUS_QUANTITY_MISMATCH"),
        ({"filled_quantity": D("NaN")}, "FILLED_QUANTITY_INVALID"),
        ({"contract": ContractIdentity(1, "SPY", "STK", "USD")},
         "CONTRACT_CON_ID_MISMATCH"),
        ({"contract": ContractIdentity(756733, "QQQ", "STK", "USD")},
         "CONTRACT_SYMBOL_MISMATCH"),
        ({"contract": ContractIdentity(0, "SPY", "STK", "USD")},
         "COMPLETED_CON_ID_UNRESOLVED"),
    ],
)
def test_completed_order_conflicts_unresolved(completed_overrides, code):
    result = recognize_fill(
        stk_submitted(), [stk_completed(**completed_overrides)], [stk_execution()]
    )
    assert result.status is RecognitionStatus.UNRESOLVED
    assert code in result.reason_codes
    assert result.filled_quantity is None


@pytest.mark.parametrize(
    "execution_overrides,code",
    [
        ({"perm_id": 111}, "EXECUTION_PERM_ID_MISMATCH"),
        ({"order_id": 999}, "EXECUTION_ORDER_ID_MISMATCH"),
        ({"client_id": 42}, "EXECUTION_CLIENT_ID_MISMATCH"),
        ({"account": "DU9999999"}, "EXECUTION_ACCOUNT_MISMATCH"),
        ({"side": "SLD"}, "PARENT_EXECUTION_DIRECTION_MISMATCH"),
        ({"side": "XXX"}, "PARENT_EXECUTION_DIRECTION_MISMATCH"),
        ({"shares": D(9)}, "EXECUTION_QUANTITY_MISMATCH"),
        ({"shares": D(0)}, "EXECUTION_SHARES_INVALID"),
        ({"shares": D("NaN")}, "EXECUTION_SHARES_INVALID"),
        ({"price": D("Infinity")}, "EXECUTION_PRICE_INVALID"),
        ({"cum_quantity": D(11)}, "EXECUTION_CUM_EXCEEDS_FILLED"),
        ({"cum_quantity": D(9)}, "EXECUTION_CUM_QUANTITY_MISMATCH"),
        ({"exec_id": ""}, "EXECUTION_ID_MISSING"),
        ({"contract": ContractIdentity(1, "SPY", "STK", "USD")},
         "PARENT_EXECUTION_CONTRACT_MISMATCH"),
    ],
)
def test_execution_conflicts_unresolved(execution_overrides, code):
    result = recognize_fill(
        stk_submitted(), [stk_completed()], [stk_execution(**execution_overrides)]
    )
    assert result.status is RecognitionStatus.UNRESOLVED
    assert code in result.reason_codes


def test_bag_leg_conflicts_unresolved():
    # Leg quantity does not explain the parent fill.
    result = recognize_fill(
        bag_submitted(), [bag_completed()],
        [bag_parent_execution(), leg_execution(111, "SLD", shares=D(1)),
         leg_execution(222, "BOT")],
    )
    assert result.status is RecognitionStatus.UNRESOLVED
    assert "LEG_EXECUTION_QUANTITY_MISMATCH" in result.reason_codes
    # Leg direction flipped.
    result = recognize_fill(
        bag_submitted(), [bag_completed()],
        [bag_parent_execution(), leg_execution(111, "BOT"),
         leg_execution(222, "BOT")],
    )
    assert "LEG_EXECUTION_DIRECTION_MISMATCH" in result.reason_codes
    # Unknown leg contract.
    result = recognize_fill(
        bag_submitted(), [bag_completed()],
        [bag_parent_execution(), leg_execution(333, "SLD"),
         leg_execution(222, "BOT")],
    )
    assert "LEG_EXECUTION_CONTRACT_MISMATCH" in result.reason_codes
    # Only leg executions, no parent: quantity cannot be proven.
    result = recognize_fill(
        bag_submitted(), [bag_completed()],
        [leg_execution(111, "SLD"), leg_execution(222, "BOT")],
    )
    assert "MISSING_PARENT_EXECUTIONS" in result.reason_codes


def test_bag_completed_contract_conflicts_unresolved():
    reordered = ContractIdentity(999, "SPY", "BAG", "USD", tuple(reversed(LEGS)))
    result = recognize_fill(
        bag_submitted(), [bag_completed(contract=reordered)],
        [bag_parent_execution()],
    )
    assert "CONTRACT_LEGS_MISMATCH" in result.reason_codes
    no_legs = ContractIdentity(999, "SPY", "BAG", "USD", ())
    result = recognize_fill(
        bag_submitted(), [bag_completed(contract=no_legs)],
        [bag_parent_execution()],
    )
    assert "COMPLETED_LEGS_MISSING" in result.reason_codes


def test_other_orders_evidence_ignored_and_zero_fill_with_executions_conflicts():
    other = stk_completed(order_ref="someone-else")
    result = recognize_fill(stk_submitted(), [other], [])
    assert result.reason_codes == ("EVIDENCE_ABSENT",)
    result = recognize_fill(
        stk_submitted(),
        [stk_completed(status="Cancelled", filled_quantity=D(0))],
        [stk_execution()],
    )
    assert "EXECUTIONS_FOR_ZERO_FILL" in result.reason_codes


@pytest.mark.parametrize(
    "submitted_overrides",
    [
        {"order_ref": ""},
        {"order_id": 0},
        {"client_id": -1},
        {"account": ""},
        {"action": "HOLD"},
        {"total_quantity": D(0)},
        {"total_quantity": D("NaN")},
        {"contract": ContractIdentity(0, "SPY", "STK", "USD")},
        {"contract": ContractIdentity(756733, "", "STK", "USD")},
    ],
)
def test_corrupt_submitted_order_unresolved(submitted_overrides):
    result = recognize_fill(
        stk_submitted(**submitted_overrides), [stk_completed()], [stk_execution()]
    )
    assert result.status is RecognitionStatus.UNRESOLVED
    assert result.filled_quantity is None


def test_more_corrupt_evidence_shapes_unresolved():
    cases = [
        # submitted contract not a ContractIdentity / corrupt leg / empty sec_type
        (bag_submitted(contract="SPY"), [bag_completed()], [bag_parent_execution()]),
        (bag_submitted(contract=ContractIdentity(
            0, "SPY", "BAG", "USD", (LegIdentity(0, 1, "BUY"),))),
         [bag_completed()], [bag_parent_execution()]),
        (stk_submitted(contract=ContractIdentity(756733, "SPY", "", "USD")),
         [stk_completed()], [stk_execution()]),
        # completed contract corrupt / sec_type / currency / unexpected legs
        (stk_submitted(), [stk_completed(contract=None)], [stk_execution()]),
        (stk_submitted(),
         [stk_completed(contract=ContractIdentity(756733, "SPY", "OPT", "USD"))],
         [stk_execution()]),
        (stk_submitted(),
         [stk_completed(contract=ContractIdentity(756733, "SPY", "STK", "EUR"))],
         [stk_execution()]),
        (stk_submitted(),
         [stk_completed(contract=ContractIdentity(756733, "SPY", "STK", "USD", LEGS))],
         [stk_execution()]),
        # completed BAG leg corrupt
        (bag_submitted(),
         [bag_completed(contract=ContractIdentity(
             999, "SPY", "BAG", "USD",
             (LegIdentity(111, 0, "SELL"), LegIdentity(222, 1, "BUY"))))],
         [bag_parent_execution()]),
        # execution contract / avg price / cum corrupt
        (stk_submitted(), [stk_completed()], [stk_execution(contract=None)]),
        (stk_submitted(), [stk_completed()],
         [stk_execution(avg_price=D("NaN"))]),
        (stk_submitted(), [stk_completed()],
         [stk_execution(cum_quantity=D(0))]),
    ]
    for submitted, completed, executions in cases:
        result = recognize_fill(submitted, completed, executions)
        assert result.status is RecognitionStatus.UNRESOLVED
        assert result.filled_quantity is None


def test_close_order_supplied_ref_must_carry_family():
    order = build_close_order(long_position(), order_ref="CLOSE:FAM:manual")
    assert order.order_ref == "CLOSE:FAM:manual"
    with pytest.raises(ProtectionOrderRejected):
        build_close_order(long_position(), order_ref="close-without-family")


def test_submitted_perm_id_mismatch_unresolved():
    result = recognize_fill(
        stk_submitted(perm_id=111), [stk_completed()], [stk_execution()]
    )
    assert "PERM_ID_MISMATCH" in result.reason_codes


# ---------------------------------------------------------------------------
# Native protection proposal
# ---------------------------------------------------------------------------


def long_position(**overrides) -> PositionSnapshot:
    base = PositionSnapshot(
        contract=STK_CONTRACT, quantity=D(10), family_id="FAM", account=ACCOUNT
    )
    return replace(base, **overrides)


def test_protection_order_long_and_short():
    long_order = build_protection_order(
        long_position(), stop_price=D("450"), reference_price=D("500"),
        oca_group="oca-FAM-1",
    )
    assert long_order.action == "SELL"
    assert long_order.order_type == "STP"
    assert long_order.stop_price == D("450")
    assert long_order.quantity == D(10)
    assert long_order.oca_group == "oca-FAM-1"
    assert "FAM" in long_order.order_ref
    assert long_order.authority == "PROPOSAL_ONLY_FOR_SINGLE_WRITER"

    short_order = build_protection_order(
        long_position(quantity=D(-10)), stop_price=D("550"),
        reference_price=D("500"), oca_group="oca-FAM-1",
    )
    assert short_order.action == "BUY"
    assert short_order.quantity == D(10)


def test_protection_order_deterministic_ref_and_partial_quantity():
    kwargs = dict(stop_price=D("450"), reference_price=D("500"), oca_group="g")
    first = build_protection_order(long_position(), quantity=D(4), **kwargs)
    second = build_protection_order(long_position(), quantity=D(4), **kwargs)
    assert first == second
    assert first.quantity == D(4)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"stop_price": None},
        {"stop_price": D(0)},
        {"stop_price": D(-5)},
        {"stop_price": D("NaN")},
        {"stop_price": 450.0},  # float money rejected
        {"stop_price": D("500")},  # at reference: would trigger immediately
        {"stop_price": D("550")},  # wrong side for a long
        {"reference_price": D(0)},
        {"oca_group": ""},
        {"quantity": D(0)},
        {"quantity": D(11)},  # over-hedge
        {"order_ref": "no-family-here"},
        {"time_in_force": "IOC"},
    ],
)
def test_protection_order_rejects_invalid_stop_or_inputs(kwargs):
    base = dict(stop_price=D("450"), reference_price=D("500"), oca_group="g")
    base.update(kwargs)
    with pytest.raises(ProtectionOrderRejected):
        build_protection_order(long_position(), **base)


def test_protection_order_rejects_flat_or_corrupt_position():
    kwargs = dict(stop_price=D("450"), reference_price=D("500"), oca_group="g")
    for position in (
        long_position(quantity=D(0)),
        long_position(quantity=D("NaN")),
        long_position(family_id=""),
        long_position(account=""),
        long_position(contract=ContractIdentity(0, "SPY", "STK", "USD")),
    ):
        with pytest.raises(ProtectionOrderRejected):
            build_protection_order(position, **kwargs)
    # Short stop on the wrong side is rejected too.
    with pytest.raises(ProtectionOrderRejected):
        build_protection_order(
            long_position(quantity=D(-10)), stop_price=D("450"),
            reference_price=D("500"), oca_group="g",
        )


def test_close_order_proposal():
    order = build_close_order(long_position(quantity=D(-10)))
    assert (order.action, order.order_type, order.quantity) == ("BUY", "MKT", D(10))
    assert "FAM" in order.order_ref
    with pytest.raises(ProtectionOrderRejected):
        build_close_order(long_position(quantity=D(0)))


# ---------------------------------------------------------------------------
# Watchdog
# ---------------------------------------------------------------------------


def watchdog_state(**overrides) -> WatchdogState:
    base = WatchdogState(
        position=long_position(),
        stop_live=True,
        stop_quantity=D(10),
        stop_action="SELL",
        research_heartbeat_age_seconds=D(30),
        reconciliation_status="OK",
        stop_price=D("450"),
        reference_price=D("500"),
        oca_group="oca-FAM-1",
    )
    return replace(base, **overrides)


def test_watchdog_hold_when_protected_even_if_research_stale():
    fresh = watchdog_decision(watchdog_state())
    assert fresh.action is WatchdogAction.HOLD
    stale = watchdog_decision(
        watchdog_state(research_heartbeat_age_seconds=D(100000))
    )
    assert stale.action is WatchdogAction.HOLD
    assert "NATIVE_STOP_LIVE" in stale.reason_codes[0]


def test_watchdog_protect_when_unprotected_and_research_fresh():
    decision = watchdog_decision(
        watchdog_state(stop_live=False, stop_quantity=None, stop_action=None)
    )
    assert decision.action is WatchdogAction.PROTECT
    assert decision.proposed_order is not None
    assert decision.proposed_order.order_type == "STP"
    assert decision.proposed_order.quantity == D(10)


def test_watchdog_protects_only_uncovered_remainder():
    decision = watchdog_decision(watchdog_state(stop_quantity=D(6)))
    assert decision.action is WatchdogAction.PROTECT
    assert decision.proposed_order.quantity == D(4)


def test_watchdog_close_when_unprotected_and_research_stale():
    decision = watchdog_decision(
        watchdog_state(
            stop_live=False, stop_quantity=None, stop_action=None,
            research_heartbeat_age_seconds=D(100000),
        )
    )
    assert decision.action is WatchdogAction.CLOSE
    assert decision.proposed_order.order_type == "MKT"
    assert decision.proposed_order.action == "SELL"
    partial_stale = watchdog_decision(
        watchdog_state(stop_quantity=D(6), research_heartbeat_age_seconds=D(100000))
    )
    assert partial_stale.action is WatchdogAction.CLOSE


def test_watchdog_flat_position():
    flat = watchdog_decision(
        watchdog_state(position=long_position(quantity=D(0)), stop_live=False)
    )
    assert flat.action is WatchdogAction.HOLD
    orphan = watchdog_decision(
        watchdog_state(position=long_position(quantity=D(0)), stop_live=True)
    )
    assert orphan.action is WatchdogAction.PAUSE_INCIDENT
    assert "ORPHAN_STOP" in orphan.reason_codes[0]


@pytest.mark.parametrize(
    "overrides,code",
    [
        ({"position": None}, "POSITION_EVIDENCE_ABSENT"),
        ({"research_heartbeat_age_seconds": None}, "HEARTBEAT_EVIDENCE_CORRUPT"),
        ({"research_heartbeat_age_seconds": D(-1)}, "HEARTBEAT_EVIDENCE_CORRUPT"),
        ({"research_heartbeat_age_seconds": D("NaN")}, "HEARTBEAT_EVIDENCE_CORRUPT"),
        ({"reconciliation_status": None}, "RECONCILIATION_EVIDENCE_ABSENT"),
        ({"reconciliation_status": "UNKNOWN"}, "RECONCILIATION_EVIDENCE_ABSENT"),
        ({"reconciliation_status": "MISMATCH"}, "RECONCILIATION_MISMATCH"),
        ({"stop_live": None}, "STOP_EVIDENCE_ABSENT"),
        ({"stop_quantity": None}, "LIVE_STOP_QUANTITY_CORRUPT"),
        ({"stop_quantity": D(0)}, "LIVE_STOP_QUANTITY_CORRUPT"),
        ({"stop_action": "BUY"}, "LIVE_STOP_WRONG_SIDE"),
        ({"stop_action": None}, "LIVE_STOP_WRONG_SIDE"),
        ({"stop_quantity": D(11)}, "LIVE_STOP_OVER_COVERS_POSITION"),
        ({"position": long_position(quantity=D("NaN"))},
         "POSITION_QUANTITY_CORRUPT"),
        ({"position": long_position(family_id="")}, "POSITION_IDENTITY_CORRUPT"),
    ],
)
def test_watchdog_fail_closed_on_corrupt_or_absent_data(overrides, code):
    decision = watchdog_decision(watchdog_state(**overrides))
    assert decision.action is WatchdogAction.PAUSE_INCIDENT
    assert code in decision.reason_codes
    assert decision.proposed_order is None


def test_watchdog_no_valid_stop_to_propose_pauses_instead_of_unprotected():
    for overrides in (
        {"stop_price": None},
        {"reference_price": None},
        {"oca_group": None},
        {"stop_price": D("550")},  # wrong side for a long
    ):
        decision = watchdog_decision(
            watchdog_state(stop_live=False, stop_quantity=None,
                           stop_action=None, **overrides)
        )
        assert decision.action is WatchdogAction.PAUSE_INCIDENT
        assert "NO_VALID_STOP_TO_PROPOSE" in decision.reason_codes


def test_watchdog_short_position_protection_side():
    decision = watchdog_decision(
        watchdog_state(
            position=long_position(quantity=D(-10)),
            stop_live=False, stop_quantity=None, stop_action=None,
            stop_price=D("550"),
        )
    )
    assert decision.action is WatchdogAction.PROTECT
    assert decision.proposed_order.action == "BUY"
