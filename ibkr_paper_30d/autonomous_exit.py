"""Generalized fill recognition, native protection proposals and watchdog.

Pure logic only: this module creates no new authority and sends nothing.
It produces *decisions and proposed orders* for the single existing broker
writer (client 19761) to validate and transmit, per
``Verdad_Economica_Spec.md`` section 1.

Three pieces:

1. **Recognition.**  The 2026-12-17 incident pattern -- an immediately
   filled order absent from the first open-order snapshot, identifiable only
   by joining the completed-order record (routed contract, positive permId,
   zeroed API ids/total quantity) with parent executions (API ids, filled
   quantity) -- generalized from BAG full fills to partial fills and to
   non-BAG instruments.  Identity, direction, contract and quantity are all
   validated; partial or conflicting evidence is ``UNRESOLVED``, never
   fabricated.  Exact duplicate evidence is deduplicated, so reprocessing
   the same events after a restart yields the same result.
2. **Native protection proposal.**  A ``STP`` order proposal with
   ``stopPrice``, ``ocaGroup`` and a family-attributed ``orderRef`` for a
   long or short position.  Without a valid stop (positive, and on the
   protective side of a reference price) the proposal is rejected.
3. **Watchdog.**  A pure decision from (open position, live stop, research
   heartbeat, reconciliation) to ``HOLD`` / ``PROTECT`` / ``CLOSE`` /
   ``PAUSE_INCIDENT``.  Corrupt or absent inputs fail closed to
   ``PAUSE_INCIDENT``; an unprotected position with a stale research
   heartbeat is proposed for closing, while a live native stop keeps
   protecting even if research is down.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Iterable, Protocol, Sequence

__all__ = [
    "CompletedOrderEvidence",
    "ContractIdentity",
    "EvidenceSource",
    "ExecutionEvidence",
    "LegIdentity",
    "PositionSnapshot",
    "ProposedOrder",
    "ProtectionOrderRejected",
    "RecognitionResult",
    "RecognitionStatus",
    "SubmittedOrder",
    "WatchdogAction",
    "WatchdogDecision",
    "WatchdogState",
    "build_close_order",
    "build_protection_order",
    "recognize_fill",
    "recognize_from_source",
    "watchdog_decision",
]

_ACTIONS = frozenset({"BUY", "SELL"})
_SIDE_TO_ACTION = {"BOT": "BUY", "SLD": "SELL", "BUY": "BUY", "SELL": "SELL"}
_COMPLETED_STATUSES = frozenset({"Filled", "Cancelled", "Canceled", "Inactive"})
_PROPOSAL_AUTHORITY = "PROPOSAL_ONLY_FOR_SINGLE_WRITER"


# --------------------------------------------------------------------------
# Evidence model
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class LegIdentity:
    con_id: int
    ratio: int
    action: str  # BUY or SELL, as routed in the combo


@dataclass(frozen=True)
class ContractIdentity:
    con_id: int  # <= 0 means "not yet resolved" (submitted BAG parent)
    symbol: str
    sec_type: str
    currency: str = "USD"
    legs: tuple[LegIdentity, ...] = ()


@dataclass(frozen=True)
class SubmittedOrder:
    """What the writer transmitted; the identity evidence must match."""

    order_ref: str
    order_id: int
    client_id: int
    account: str
    action: str  # BUY or SELL
    order_type: str
    total_quantity: Decimal
    contract: ContractIdentity
    perm_id: int = 0


@dataclass(frozen=True)
class CompletedOrderEvidence:
    """One completed-order record as read back from the broker.

    IBKR may zero ``order_id``/``client_id``/``total_quantity`` on this
    record for an immediately filled combo; ``perm_id`` and the routed
    contract are what it reliably supplies.
    """

    order_ref: str
    order_id: int
    client_id: int
    perm_id: int
    account: str
    action: str
    order_type: str
    status: str
    total_quantity: Decimal
    filled_quantity: Decimal
    contract: ContractIdentity


@dataclass(frozen=True)
class ExecutionEvidence:
    """One execution record.  ``side`` is IBKR's BOT/SLD (BUY/SELL accepted)."""

    exec_id: str
    order_ref: str
    perm_id: int
    order_id: int
    client_id: int
    account: str
    side: str
    shares: Decimal
    price: Decimal
    cum_quantity: Decimal
    avg_price: Decimal
    contract: ContractIdentity


class RecognitionStatus(str, Enum):
    RESOLVED = "RESOLVED"  # fully filled, evidence complete
    RESOLVED_PARTIAL = "RESOLVED_PARTIAL"  # proven partial fill, remainder known
    RESOLVED_NO_FILL = "RESOLVED_NO_FILL"  # proven terminal with zero filled
    UNRESOLVED = "UNRESOLVED"  # absent/partial/conflicting evidence: fabricate nothing


@dataclass(frozen=True)
class RecognitionResult:
    status: RecognitionStatus
    reason_codes: tuple[str, ...]
    filled_quantity: Decimal | None  # None when UNRESOLVED
    remaining_quantity: Decimal | None
    perm_id: int | None
    contract: ContractIdentity | None  # resolved contract when known
    execution_ids: tuple[str, ...]
    avg_fill_price: Decimal | None

    @property
    def resolved(self) -> bool:
        return self.status is not RecognitionStatus.UNRESOLVED

    @property
    def is_partial(self) -> bool:
        return self.status is RecognitionStatus.RESOLVED_PARTIAL


class EvidenceSource(Protocol):
    """Read-only broker evidence the recognizer joins (fakes implement this)."""

    def completed_orders(self) -> Sequence[CompletedOrderEvidence]:
        ...

    def executions(self) -> Sequence[ExecutionEvidence]:
        ...


# --------------------------------------------------------------------------
# Recognition
# --------------------------------------------------------------------------


def _finite_decimal(value: Any) -> Decimal | None:
    if isinstance(value, bool) or isinstance(value, float):
        return None
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return result if result.is_finite() else None


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value > 0 else None


def _unresolved(*reason_codes: str) -> RecognitionResult:
    return RecognitionResult(
        status=RecognitionStatus.UNRESOLVED,
        reason_codes=tuple(reason_codes),
        filled_quantity=None,
        remaining_quantity=None,
        perm_id=None,
        contract=None,
        execution_ids=(),
        avg_fill_price=None,
    )


def _submitted_problems(submitted: SubmittedOrder) -> list[str]:
    problems: list[str] = []
    if not str(submitted.order_ref or "").strip():
        problems.append("CORRUPT_SUBMITTED_ORDER_REF")
    if _positive_int(submitted.order_id) is None:
        problems.append("CORRUPT_SUBMITTED_ORDER_ID")
    if _positive_int(submitted.client_id) is None:
        problems.append("CORRUPT_SUBMITTED_CLIENT_ID")
    if not str(submitted.account or "").strip():
        problems.append("CORRUPT_SUBMITTED_ACCOUNT")
    if str(submitted.action or "").upper() not in _ACTIONS:
        problems.append("CORRUPT_SUBMITTED_ACTION")
    total = _finite_decimal(submitted.total_quantity)
    if total is None or total <= 0:
        problems.append("CORRUPT_SUBMITTED_QUANTITY")
    contract = submitted.contract
    if not isinstance(contract, ContractIdentity):
        problems.append("CORRUPT_SUBMITTED_CONTRACT")
    else:
        if not str(contract.symbol or "").strip():
            problems.append("CORRUPT_SUBMITTED_SYMBOL")
        if not str(contract.sec_type or "").strip():
            problems.append("CORRUPT_SUBMITTED_SEC_TYPE")
        if str(contract.sec_type or "").upper() != "BAG" and (
            _positive_int(contract.con_id) is None
        ):
            problems.append("CORRUPT_SUBMITTED_CON_ID")
        for leg in contract.legs:
            if (
                _positive_int(leg.con_id) is None
                or _positive_int(leg.ratio) is None
                or str(leg.action or "").upper() not in _ACTIONS
            ):
                problems.append("CORRUPT_SUBMITTED_LEG")
                break
    return problems


def _contract_problems(
    submitted: ContractIdentity, completed: ContractIdentity
) -> list[str]:
    """Completed contract must be the submitted one, with identity resolved."""

    if not isinstance(completed, ContractIdentity):
        return ["CORRUPT_COMPLETED_CONTRACT"]
    problems: list[str] = []
    if str(completed.sec_type or "").upper() != str(submitted.sec_type or "").upper():
        problems.append("CONTRACT_SEC_TYPE_MISMATCH")
    if str(completed.symbol or "").upper() != str(submitted.symbol or "").upper():
        problems.append("CONTRACT_SYMBOL_MISMATCH")
    if str(completed.currency or "").upper() != str(submitted.currency or "").upper():
        problems.append("CONTRACT_CURRENCY_MISMATCH")
    if _positive_int(completed.con_id) is None:
        problems.append("COMPLETED_CON_ID_UNRESOLVED")
    elif _positive_int(submitted.con_id) is not None and (
        completed.con_id != submitted.con_id
    ):
        problems.append("CONTRACT_CON_ID_MISMATCH")
    is_bag = str(submitted.sec_type or "").upper() == "BAG"
    if is_bag:
        if not completed.legs:
            problems.append("COMPLETED_LEGS_MISSING")
        elif submitted.legs and tuple(completed.legs) != tuple(submitted.legs):
            # Leg ordering is part of the identity (continuity registrar
            # retains the original ordering); a reorder is a conflict.
            problems.append("CONTRACT_LEGS_MISMATCH")
        for leg in completed.legs:
            if (
                _positive_int(leg.con_id) is None
                or _positive_int(leg.ratio) is None
                or str(leg.action or "").upper() not in _ACTIONS
            ):
                problems.append("CORRUPT_COMPLETED_LEG")
                break
    elif completed.legs:
        problems.append("UNEXPECTED_LEGS_ON_NON_BAG")
    return problems


def _dedupe(items: Iterable[Any]) -> tuple[list[Any], bool]:
    """Drop exact duplicates; report whether any item was dropped."""

    seen: list[Any] = []
    dropped = False
    for item in items:
        if item in seen:
            dropped = True
        else:
            seen.append(item)
    return seen, dropped


def recognize_fill(
    submitted: SubmittedOrder,
    completed_orders: Iterable[CompletedOrderEvidence],
    executions: Iterable[ExecutionEvidence],
) -> RecognitionResult:
    """Join completed-order + execution evidence for one submitted order.

    Handles the disappearance pattern for full and partial fills, BAG and
    non-BAG.  Anything absent, partial or conflicting is ``UNRESOLVED``
    with reason codes; quantities are only reported when both records agree
    exactly.  Identical duplicate records (re-reads, restart replays) are
    idempotent; the same ``exec_id`` with different content is a conflict.
    """

    problems = _submitted_problems(submitted)
    if problems:
        return _unresolved(*problems)
    action = str(submitted.action).upper()
    total = _finite_decimal(submitted.total_quantity)
    assert total is not None  # validated above

    completed_matches, _ = _dedupe(
        item
        for item in completed_orders
        if isinstance(item, CompletedOrderEvidence)
        and item.order_ref == submitted.order_ref
    )
    execution_matches = [
        item
        for item in executions
        if isinstance(item, ExecutionEvidence)
        and item.order_ref == submitted.order_ref
    ]
    if not completed_matches:
        if execution_matches:
            return _unresolved("MISSING_COMPLETED_ORDER")
        return _unresolved("EVIDENCE_ABSENT")
    if len(completed_matches) > 1:
        return _unresolved("CONFLICTING_COMPLETED_ORDERS")
    completed = completed_matches[0]

    reasons: list[str] = []
    if completed.status not in _COMPLETED_STATUSES:
        reasons.append("COMPLETED_ORDER_NOT_TERMINAL")
    if _positive_int(completed.perm_id) is None:
        reasons.append("COMPLETED_PERM_ID_MISSING")
    elif submitted.perm_id not in (0, completed.perm_id):
        reasons.append("PERM_ID_MISMATCH")
    if completed.order_id not in (0, submitted.order_id):
        reasons.append("ORDER_ID_MISMATCH")
    if completed.client_id not in (0, submitted.client_id):
        reasons.append("CLIENT_ID_MISMATCH")
    if str(completed.account or "") != str(submitted.account):
        reasons.append("ACCOUNT_MISMATCH")
    if str(completed.action or "").upper() != action:
        reasons.append("ACTION_MISMATCH")
    if str(completed.order_type or "").upper() != str(submitted.order_type or "").upper():
        reasons.append("ORDER_TYPE_MISMATCH")
    completed_total = _finite_decimal(completed.total_quantity)
    if completed_total is None or completed_total not in (Decimal(0), total):
        reasons.append("TOTAL_QUANTITY_MISMATCH")
    filled = _finite_decimal(completed.filled_quantity)
    if filled is None or filled < 0 or filled > total:
        reasons.append("FILLED_QUANTITY_INVALID")
        filled = None
    elif completed.status == "Filled" and filled != total:
        reasons.append("FILLED_STATUS_QUANTITY_MISMATCH")
    reasons.extend(_contract_problems(submitted.contract, completed.contract))
    if reasons:
        return _unresolved(*reasons)
    assert filled is not None

    # Deduplicate executions idempotently; conflicting reuse of an exec_id
    # is evidence corruption, not a second fill.
    by_id: dict[str, ExecutionEvidence] = {}
    for execution in execution_matches:
        exec_id = str(execution.exec_id or "").strip()
        if not exec_id:
            return _unresolved("EXECUTION_ID_MISSING")
        previous = by_id.get(exec_id)
        if previous is not None and previous != execution:
            return _unresolved("CONFLICTING_EXECUTION_DUPLICATE")
        by_id[exec_id] = execution
    unique_executions = list(by_id.values())

    if filled == 0:
        if unique_executions:
            return _unresolved("EXECUTIONS_FOR_ZERO_FILL")
        return RecognitionResult(
            status=RecognitionStatus.RESOLVED_NO_FILL,
            reason_codes=("TERMINAL_ZERO_FILL",),
            filled_quantity=Decimal(0),
            remaining_quantity=total,
            perm_id=completed.perm_id,
            contract=completed.contract,
            execution_ids=(),
            avg_fill_price=None,
        )
    if not unique_executions:
        return _unresolved("MISSING_EXECUTIONS")

    is_bag = str(submitted.contract.sec_type).upper() == "BAG"
    parents: list[ExecutionEvidence] = []
    leg_executions: list[ExecutionEvidence] = []
    for execution in unique_executions:
        exec_reasons: list[str] = []
        if execution.perm_id != completed.perm_id:
            exec_reasons.append("EXECUTION_PERM_ID_MISMATCH")
        if execution.order_id != submitted.order_id:
            exec_reasons.append("EXECUTION_ORDER_ID_MISMATCH")
        if execution.client_id != submitted.client_id:
            exec_reasons.append("EXECUTION_CLIENT_ID_MISMATCH")
        if str(execution.account or "") != str(submitted.account):
            exec_reasons.append("EXECUTION_ACCOUNT_MISMATCH")
        shares = _finite_decimal(execution.shares)
        if shares is None or shares <= 0:
            exec_reasons.append("EXECUTION_SHARES_INVALID")
        if _finite_decimal(execution.price) is None:
            exec_reasons.append("EXECUTION_PRICE_INVALID")
        if _finite_decimal(execution.avg_price) is None:
            exec_reasons.append("EXECUTION_AVG_PRICE_INVALID")
        cum = _finite_decimal(execution.cum_quantity)
        if cum is None or cum <= 0:
            exec_reasons.append("EXECUTION_CUM_QUANTITY_INVALID")
        contract = execution.contract
        if not isinstance(contract, ContractIdentity):
            exec_reasons.append("CORRUPT_EXECUTION_CONTRACT")
            contract = None
        if exec_reasons:
            return _unresolved(*exec_reasons)
        assert contract is not None
        if is_bag and str(contract.sec_type or "").upper() != "BAG":
            leg_executions.append(execution)
        else:
            parents.append(execution)

    if not parents:
        return _unresolved("MISSING_PARENT_EXECUTIONS")

    for execution in parents:
        contract = execution.contract
        if (
            str(contract.sec_type or "").upper()
            != str(submitted.contract.sec_type).upper()
            or contract.con_id != completed.contract.con_id
            or str(contract.symbol or "").upper()
            != str(completed.contract.symbol).upper()
        ):
            return _unresolved("PARENT_EXECUTION_CONTRACT_MISMATCH")
        if _SIDE_TO_ACTION.get(str(execution.side or "").upper()) != action:
            return _unresolved("PARENT_EXECUTION_DIRECTION_MISMATCH")
        cum = _finite_decimal(execution.cum_quantity)
        assert cum is not None
        if cum > filled:
            return _unresolved("EXECUTION_CUM_EXCEEDS_FILLED")

    parent_shares = sum(
        (_finite_decimal(item.shares) or Decimal(0)) for item in parents
    )
    if parent_shares != filled:
        return _unresolved("EXECUTION_QUANTITY_MISMATCH")
    last = max(
        parents, key=lambda item: _finite_decimal(item.cum_quantity) or Decimal(0)
    )
    if _finite_decimal(last.cum_quantity) != filled:
        return _unresolved("EXECUTION_CUM_QUANTITY_MISMATCH")

    if leg_executions:
        leg_reasons = _leg_execution_problems(
            completed.contract, leg_executions, action=action, filled=filled
        )
        if leg_reasons:
            return _unresolved(*leg_reasons)

    partial = filled < total
    return RecognitionResult(
        status=(
            RecognitionStatus.RESOLVED_PARTIAL
            if partial
            else RecognitionStatus.RESOLVED
        ),
        reason_codes=("PARTIAL_FILL_RECOGNIZED",) if partial else ("FILL_RECOGNIZED",),
        filled_quantity=filled,
        remaining_quantity=total - filled,
        perm_id=completed.perm_id,
        contract=completed.contract,
        execution_ids=tuple(sorted(by_id)),
        avg_fill_price=_finite_decimal(last.avg_price),
    )


def _leg_execution_problems(
    contract: ContractIdentity,
    leg_executions: Sequence[ExecutionEvidence],
    *,
    action: str,
    filled: Decimal,
) -> list[str]:
    """If leg executions are present they must explain the fill completely."""

    legs_by_con_id = {leg.con_id: leg for leg in contract.legs}
    totals: dict[int, Decimal] = {}
    for execution in leg_executions:
        leg = legs_by_con_id.get(execution.contract.con_id)
        if leg is None:
            return ["LEG_EXECUTION_CONTRACT_MISMATCH"]
        expected_action = (
            str(leg.action).upper()
            if action == "BUY"
            else ("SELL" if str(leg.action).upper() == "BUY" else "BUY")
        )
        if _SIDE_TO_ACTION.get(str(execution.side or "").upper()) != expected_action:
            return ["LEG_EXECUTION_DIRECTION_MISMATCH"]
        shares = _finite_decimal(execution.shares) or Decimal(0)
        totals[leg.con_id] = totals.get(leg.con_id, Decimal(0)) + shares
    for leg in contract.legs:
        if totals.get(leg.con_id, Decimal(0)) != filled * leg.ratio:
            return ["LEG_EXECUTION_QUANTITY_MISMATCH"]
    return []


def recognize_from_source(
    submitted: SubmittedOrder, source: EvidenceSource
) -> RecognitionResult:
    """Recognize via a read-only evidence source, fail-closed on I/O errors.

    A timeout or a closed session is absent evidence, not a zero fill:
    the result is ``UNRESOLVED`` and the caller pauses/raises an incident
    instead of fabricating an outcome.
    """

    try:
        completed = source.completed_orders()
        executions = source.executions()
    except (TimeoutError, ConnectionError, OSError):
        return _unresolved("EVIDENCE_UNAVAILABLE")
    return recognize_fill(submitted, completed, executions)


# --------------------------------------------------------------------------
# Proposed orders (protection / close) -- proposals only, never transmitted
# --------------------------------------------------------------------------


class ProtectionOrderRejected(ValueError):
    """No valid protective order can be proposed from the given inputs."""


@dataclass(frozen=True)
class PositionSnapshot:
    contract: ContractIdentity
    quantity: Decimal  # signed: long > 0, short < 0
    family_id: str
    account: str


@dataclass(frozen=True)
class ProposedOrder:
    """An order *proposal* for the single existing writer to validate/send."""

    action: str
    order_type: str  # STP or MKT
    quantity: Decimal
    contract: ContractIdentity
    account: str
    order_ref: str
    stop_price: Decimal | None = None
    oca_group: str | None = None
    time_in_force: str = "GTC"
    authority: str = _PROPOSAL_AUTHORITY


def _require_decimal(value: Any, name: str) -> Decimal:
    result = _finite_decimal(value)
    if result is None:
        raise ProtectionOrderRejected(f"{name} must be a finite Decimal")
    return result


def _validated_position(position: PositionSnapshot) -> tuple[Decimal, str]:
    family = str(position.family_id or "").strip()
    if not family:
        raise ProtectionOrderRejected("family_id must be non-empty")
    if not str(position.account or "").strip():
        raise ProtectionOrderRejected("account must be non-empty")
    contract = position.contract
    if not isinstance(contract, ContractIdentity) or (
        _positive_int(contract.con_id) is None
        or not str(contract.symbol or "").strip()
        or not str(contract.sec_type or "").strip()
    ):
        raise ProtectionOrderRejected("position contract identity is unresolved")
    quantity = _require_decimal(position.quantity, "position quantity")
    if quantity == 0:
        raise ProtectionOrderRejected("flat position needs no protective order")
    return quantity, family


def build_protection_order(
    position: PositionSnapshot,
    *,
    stop_price: Any,
    reference_price: Any,
    oca_group: str,
    quantity: Any = None,
    order_ref: str | None = None,
    time_in_force: str = "GTC",
) -> ProposedOrder:
    """Propose a native ``STP`` protection order for an open position.

    Long positions get a ``SELL`` stop below ``reference_price``; short
    positions a ``BUY`` stop above it.  A missing, non-positive or
    wrong-sided stop is rejected -- an unprotectable position must surface
    as an incident, not as a silently unprotected one.  ``quantity``
    defaults to the full position and may not exceed it (no over-hedge).
    The generated ``order_ref`` is deterministic (restart-safe) and carries
    the family attribution; a supplied ref must contain the family id.
    """

    position_quantity, family = _validated_position(position)
    stop = _require_decimal(stop_price, "stop_price")
    reference = _require_decimal(reference_price, "reference_price")
    if stop <= 0:
        raise ProtectionOrderRejected("stop_price must be positive")
    if reference <= 0:
        raise ProtectionOrderRejected("reference_price must be positive")
    long_position = position_quantity > 0
    if long_position and stop >= reference:
        raise ProtectionOrderRejected(
            "long protection stop must be below the reference price"
        )
    if not long_position and stop <= reference:
        raise ProtectionOrderRejected(
            "short protection stop must be above the reference price"
        )
    cover = (
        abs(position_quantity)
        if quantity is None
        else _require_decimal(quantity, "quantity")
    )
    if cover <= 0 or cover > abs(position_quantity):
        raise ProtectionOrderRejected(
            "protection quantity must be in (0, |position quantity|]"
        )
    group = str(oca_group or "").strip()
    if not group:
        raise ProtectionOrderRejected("oca_group must be non-empty")
    tif = str(time_in_force or "").upper()
    if tif not in {"GTC", "DAY"}:
        raise ProtectionOrderRejected("time_in_force must be GTC or DAY")
    action = "SELL" if long_position else "BUY"
    if order_ref is None:
        ref = (
            f"PROTECT:{family}:{position.contract.con_id}:"
            f"{action}:{cover}:{stop}"
        )
    else:
        ref = str(order_ref).strip()
        if not ref or family not in ref:
            raise ProtectionOrderRejected(
                "order_ref must carry the family attribution"
            )
    return ProposedOrder(
        action=action,
        order_type="STP",
        quantity=cover,
        contract=position.contract,
        account=position.account,
        order_ref=ref,
        stop_price=stop,
        oca_group=group,
        time_in_force=tif,
    )


def build_close_order(
    position: PositionSnapshot, *, order_ref: str | None = None
) -> ProposedOrder:
    """Propose flattening the full position (watchdog fail-closed exit)."""

    position_quantity, family = _validated_position(position)
    action = "SELL" if position_quantity > 0 else "BUY"
    if order_ref is None:
        ref = f"CLOSE:{family}:{position.contract.con_id}:{action}:{abs(position_quantity)}"
    else:
        ref = str(order_ref).strip()
        if not ref or family not in ref:
            raise ProtectionOrderRejected(
                "order_ref must carry the family attribution"
            )
    return ProposedOrder(
        action=action,
        order_type="MKT",
        quantity=abs(position_quantity),
        contract=position.contract,
        account=position.account,
        order_ref=ref,
        time_in_force="DAY",
    )


# --------------------------------------------------------------------------
# Watchdog
# --------------------------------------------------------------------------


class WatchdogAction(str, Enum):
    HOLD = "HOLD"
    PROTECT = "PROTECT"
    CLOSE = "CLOSE"
    PAUSE_INCIDENT = "PAUSE_INCIDENT"


@dataclass(frozen=True)
class WatchdogState:
    """Everything the watchdog may look at; ``None`` means absent evidence."""

    position: PositionSnapshot | None
    stop_live: bool | None
    stop_quantity: Decimal | None = None
    stop_action: str | None = None
    research_heartbeat_age_seconds: Decimal | None = None
    heartbeat_max_age_seconds: Decimal = Decimal("900")
    reconciliation_status: str | None = None  # OK / MISMATCH / UNKNOWN
    stop_price: Decimal | None = None
    reference_price: Decimal | None = None
    oca_group: str | None = None


@dataclass(frozen=True)
class WatchdogDecision:
    action: WatchdogAction
    reason_codes: tuple[str, ...]
    proposed_order: ProposedOrder | None = None


def _pause(*reason_codes: str) -> WatchdogDecision:
    return WatchdogDecision(
        action=WatchdogAction.PAUSE_INCIDENT, reason_codes=tuple(reason_codes)
    )


def watchdog_decision(state: WatchdogState) -> WatchdogDecision:
    """Pure, fail-closed watchdog decision.

    Decision table (first matching row wins):

    * absent/corrupt position, heartbeat or reconciliation -> PAUSE_INCIDENT
    * reconciliation not ``OK`` -> PAUSE_INCIDENT (never trade on a
      book that does not reconcile; closing could double the position)
    * flat position with a live stop -> PAUSE_INCIDENT (orphan stop could
      open a reverse position; a human/writer must cancel it)
    * flat position, no stop -> HOLD
    * open position, live stop with correct side and full quantity -> HOLD
      (native stop keeps protecting even if research heartbeat is stale)
    * open position, live stop covering only part -> PROTECT the remainder
      when research is fresh and a valid stop can be proposed, else
      PAUSE_INCIDENT; wrong-sided/over-sized/corrupt stop -> PAUSE_INCIDENT
    * open position, no stop, research fresh -> PROTECT (valid stop
      required, otherwise PAUSE_INCIDENT)
    * open position, no stop, research stale -> CLOSE (unprotected and
      unmanaged: flatten via the single writer)
    """

    if state.position is None:
        return _pause("POSITION_EVIDENCE_ABSENT")
    heartbeat_age = _finite_decimal(state.research_heartbeat_age_seconds)
    heartbeat_max = _finite_decimal(state.heartbeat_max_age_seconds)
    if heartbeat_age is None or heartbeat_age < 0 or heartbeat_max is None or heartbeat_max <= 0:
        return _pause("HEARTBEAT_EVIDENCE_CORRUPT")
    reconciliation = str(state.reconciliation_status or "").strip().upper()
    if reconciliation != "OK":
        return _pause(
            "RECONCILIATION_MISMATCH"
            if reconciliation == "MISMATCH"
            else "RECONCILIATION_EVIDENCE_ABSENT"
        )
    if state.stop_live is None:
        return _pause("STOP_EVIDENCE_ABSENT")

    position = state.position
    quantity = _finite_decimal(position.quantity)
    if quantity is None:
        return _pause("POSITION_QUANTITY_CORRUPT")
    research_fresh = heartbeat_age <= heartbeat_max

    if quantity == 0:
        if state.stop_live:
            return _pause("ORPHAN_STOP_ON_FLAT_POSITION")
        return WatchdogDecision(
            action=WatchdogAction.HOLD, reason_codes=("FLAT_NO_STOP",)
        )

    # Validate the position identity before proposing anything.
    try:
        _, _family = _validated_position(position)
    except ProtectionOrderRejected:
        return _pause("POSITION_IDENTITY_CORRUPT")

    expected_stop_action = "SELL" if quantity > 0 else "BUY"
    uncovered = abs(quantity)
    if state.stop_live:
        stop_quantity = _finite_decimal(state.stop_quantity)
        if stop_quantity is None or stop_quantity <= 0:
            return _pause("LIVE_STOP_QUANTITY_CORRUPT")
        if str(state.stop_action or "").upper() != expected_stop_action:
            return _pause("LIVE_STOP_WRONG_SIDE")
        if stop_quantity > abs(quantity):
            return _pause("LIVE_STOP_OVER_COVERS_POSITION")
        uncovered = abs(quantity) - stop_quantity
        if uncovered == 0:
            return WatchdogDecision(
                action=WatchdogAction.HOLD,
                reason_codes=(
                    ("PROTECTED_RESEARCH_FRESH",)
                    if research_fresh
                    else ("PROTECTED_RESEARCH_STALE_NATIVE_STOP_LIVE",)
                ),
            )

    if not research_fresh:
        if state.stop_live:
            # Partially covered and unmanaged: the uncovered remainder has
            # neither native protection nor a live manager.
            return WatchdogDecision(
                action=WatchdogAction.CLOSE,
                reason_codes=("PARTIALLY_PROTECTED_RESEARCH_STALE",),
                proposed_order=build_close_order(position),
            )
        return WatchdogDecision(
            action=WatchdogAction.CLOSE,
            reason_codes=("UNPROTECTED_RESEARCH_STALE",),
            proposed_order=build_close_order(position),
        )

    if state.stop_price is None or state.reference_price is None or not str(
        state.oca_group or ""
    ).strip():
        return _pause("NO_VALID_STOP_TO_PROPOSE")
    try:
        proposal = build_protection_order(
            position,
            stop_price=state.stop_price,
            reference_price=state.reference_price,
            oca_group=str(state.oca_group),
            quantity=uncovered,
        )
    except ProtectionOrderRejected:
        return _pause("NO_VALID_STOP_TO_PROPOSE")
    return WatchdogDecision(
        action=WatchdogAction.PROTECT,
        reason_codes=(
            ("UNPROTECTED_RESEARCH_FRESH",)
            if not state.stop_live
            else ("PARTIALLY_PROTECTED_RESEARCH_FRESH",)
        ),
        proposed_order=proposal,
    )
