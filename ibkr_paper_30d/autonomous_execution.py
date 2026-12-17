from __future__ import annotations

import copy
import inspect
import json
import os
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timezone
from decimal import Decimal
from typing import Any, Callable

from .autonomous_research import (
    AutonomousOpenOrderAction,
    AutonomousPositionAction,
    AutonomousTradeProposal,
    effective_broker_time_in_force,
)
from .canonical import canonical_bytes, sha256_json
from .continuity_binding import (
    ContinuityBindingError,
    ContinuityBindingService,
    PendingContinuityBinding,
)
from .continuity_models import CodexOrderContinuityPlan, TimeInForce
from .ibkr_research_tools import (
    IBKRResearchToolbox,
    PositionExecutionContractError,
    resolve_position_execution_contract,
)
from .open_order_management import (
    ACTIONABLE_ORDER_STATUSES,
    CANCELLED_ORDER_STATUSES,
    EXECUTION_CLIENT_ID,
    EXPERIMENT_ORDER_PREFIX,
    OpenOrderOwnershipError,
    _contract_identity_matches,
    append_order_registry_event,
    canonical_contract_identity,
    canonical_open_order,
    lifecycle_attempt_exists,
    preserved_open_order_sha256,
    resolve_owned_open_trade,
)
from .persistence import Database
from .physical_canary import (
    PhysicalCanaryCapabilityTarget,
    PhysicalCanaryState,
    PhysicalCanaryStore,
)
from .repositories import utc_now
from .types import new_uuid7
from .trader_invocation import TraderDecision, TraderInputBundle


class AutonomousPaperExecutionNotArmed(PermissionError):
    pass


@dataclass(frozen=True)
class PaperExecutionResult:
    success: bool
    status: str
    reason_codes: tuple[str, ...]
    order: dict[str, Any]
    broker_validation: dict[str, Any]


class WriterOwnedModelExecutionMechanics:
    """Paper-only executor for an already researched Codex proposal.

    No strategy-level percentage caps are enforced here. Immediately before
    transmission, the proposal is revalidated against the current isolated
    experimental equity and IBKR what-if feasibility.
    """

    execution_client_id = EXECUTION_CLIENT_ID

    @staticmethod
    def _physical_canary_order_ref(directive: dict[str, Any]) -> str:
        canary_id = str(directive.get("canary_id") or "")
        sleeve = str(directive.get("capital_sleeve") or "")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", canary_id):
            raise ValueError("PHYSICAL_CANARY_ID_INVALID")
        sleeve_token = {
            "REGULAR_SLEEVE": "regular",
            "CONTINUOUS_SLEEVE": "continuous",
        }.get(sleeve)
        if sleeve_token is None:
            raise ValueError("PHYSICAL_CANARY_SLEEVE_INVALID")
        return (
            f"{EXPERIMENT_ORDER_PREFIX}-physical-{sleeve_token}-{canary_id}"
        )

    @staticmethod
    def _physical_canary_capability_matches(
        proposal: AutonomousTradeProposal,
        target_value: object,
    ) -> bool:
        try:
            target = PhysicalCanaryCapabilityTarget(
                str(target_value or PhysicalCanaryCapabilityTarget.LEGACY_ANY.value)
            )
        except ValueError:
            return False
        if target is PhysicalCanaryCapabilityTarget.LEGACY_ANY:
            return True
        sec_type = proposal.sec_type.strip().upper()
        action = proposal.action.strip().upper()
        legs = proposal.legs
        if target is PhysicalCanaryCapabilityTarget.OPT_LONG:
            return (
                sec_type == "OPT"
                and action == "BUY"
                and not legs
                and proposal.loss_is_bounded
            )
        if sec_type != "BAG" or not proposal.loss_is_bounded:
            return False
        leg_actions = [leg.action.strip().upper() for leg in legs]
        if any(leg.sec_type.strip().upper() != "OPT" for leg in legs):
            return False
        if target is PhysicalCanaryCapabilityTarget.BAG_DEBIT_VERTICAL:
            return (
                action == "BUY"
                and len(legs) == 2
                and sorted(leg_actions) == ["BUY", "SELL"]
            )
        if target is PhysicalCanaryCapabilityTarget.BAG_CREDIT_VERTICAL:
            if action != "SELL" or len(legs) != 2 or sorted(leg_actions) != ["BUY", "SELL"]:
                return False
            first, second = legs
            return (
                first.symbol.upper() == second.symbol.upper() == proposal.symbol.upper()
                and first.right in {"C", "P"} and first.right == second.right
                and bool(first.expiry) and first.expiry == second.expiry
                and first.ratio == second.ratio == 1
                and first.strike is not None and second.strike is not None
                and first.strike != second.strike and proposal.limit_price is not None
                and 0 < proposal.limit_price < abs(first.strike - second.strike)
            )
        if target is PhysicalCanaryCapabilityTarget.BAG_CALENDAR:
            if (
                action != "BUY"
                or len(legs) != 2
                or sorted(leg_actions) != ["BUY", "SELL"]
            ):
                return False
            long_leg = next(leg for leg in legs if leg.action.strip().upper() == "BUY")
            short_leg = next(
                leg for leg in legs if leg.action.strip().upper() == "SELL"
            )
            return (
                long_leg.symbol.strip().upper()
                == short_leg.symbol.strip().upper()
                and long_leg.right.strip().upper()
                == short_leg.right.strip().upper()
                and long_leg.strike == short_leg.strike
                and long_leg.expiry != short_leg.expiry
                and long_leg.expiry > short_leg.expiry
            )
        return (
            target
            is PhysicalCanaryCapabilityTarget.BAG_FOUR_LEG_DEFINED_RISK
            and len(legs) == 4
            and leg_actions.count("BUY") == 2
            and leg_actions.count("SELL") == 2
        )

    def _existing_physical_canary_result(
        self, order_ref: str
    ) -> PaperExecutionResult | None:
        if self.database is None:
            return None
        row = self.database.execute(
            "SELECT payload_json FROM experiment_order_registry "
            "WHERE order_ref=? ORDER BY sequence DESC LIMIT 1",
            (order_ref,),
        ).fetchone()
        if row is None:
            return None
        payload = json.loads(str(row[0]))
        return PaperExecutionResult(
            success=True,
            status="BROKER_BOUND",
            reason_codes=(),
            order={
                "orderRef": order_ref,
                "orderId": int(payload.get("ibkr_order_id") or 0),
                "permId": int(payload.get("perm_id") or 0),
                "clientId": int(
                    payload.get("execution_client_id")
                    or self.execution_client_id
                ),
                "status": "EXISTING_IDENTITY",
                "paper_only": True,
            },
            broker_validation={"idempotent_replay": True},
        )

    @staticmethod
    def _authority_contract(
        contract: Any,
        bundle: TraderInputBundle,
    ) -> dict[str, Any]:
        if not bundle.multi_sleeve_v4_active:
            return canonical_contract_identity(contract)
        from .contract_ownership import canonical_contract_identity as v4_identity

        return v4_identity(
            {
                "conId": int(getattr(contract, "conId", 0) or 0),
                "secType": str(getattr(contract, "secType", "") or ""),
                "currency": str(getattr(contract, "currency", "") or ""),
                "exchange": str(getattr(contract, "exchange", "") or ""),
                "primaryExchange": str(
                    getattr(contract, "primaryExchange", "") or ""
                )
                or None,
                "localSymbol": str(getattr(contract, "localSymbol", "") or "")
                or None,
                "tradingClass": str(
                    getattr(contract, "tradingClass", "") or ""
                )
                or None,
                "multiplier": str(getattr(contract, "multiplier", "") or "")
                or None,
                "comboLegs": [
                    {
                        "conId": int(getattr(leg, "conId", 0) or 0),
                        "ratio": int(getattr(leg, "ratio", 0) or 0),
                        "action": str(getattr(leg, "action", "") or ""),
                        "exchange": str(getattr(leg, "exchange", "") or ""),
                    }
                    for leg in list(getattr(contract, "comboLegs", None) or [])
                ],
            }
        ).model_dump(mode="json")

    def __init__(
        self,
        toolbox: IBKRResearchToolbox,
        *,
        armed: bool | None = None,
        fill_wait_seconds: float = 3.0,
        database: Database | None = None,
        fresh_safety_check: Callable[[str], tuple[str, ...]] | None = None,
        operator_control_check: Callable[[], tuple[str, ...]] | None = None,
        continuity_binding_service: ContinuityBindingService | None = None,
        final_write_authority_required: bool = False,
    ) -> None:
        self.toolbox = toolbox
        self.armed = (
            os.environ.get("IBKR_AUTONOMOUS_PAPER_ARMED", "false").lower() == "true"
            if armed is None
            else bool(armed)
        )
        self.fill_wait_seconds = fill_wait_seconds
        self.database = database
        self.fresh_safety_check = fresh_safety_check
        self.operator_control_check = operator_control_check
        self.continuity_binding_service = continuity_binding_service
        self._runtime_final_write_authority_required = bool(
            final_write_authority_required
        )
        self._writer_owned_broker: Any | None = None
        self._final_write_authority_check: Callable[..., tuple[str, ...]] | None = None
        self._writer_authority_context_active = False
        self._bound_final_write_authority_required = False

    @staticmethod
    def _fills_payload(
        trade: Any,
        *,
        fallback_order_ref: str = "",
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        trade_order = getattr(trade, "order", None)
        for fill in getattr(trade, "fills", []) or []:
            execution = getattr(fill, "execution", None)
            contract = getattr(fill, "contract", None)
            commission_report = getattr(fill, "commissionReport", None)
            raw_side = str(getattr(execution, "side", "") or "").upper()
            side = "BUY" if raw_side in {"BOT", "BUY"} else "SELL" if raw_side in {"SLD", "SELL"} else raw_side
            execution_id = str(getattr(execution, "execId", "") or "")
            import hashlib
            items.append({
                "execution_id_hash": hashlib.sha256(execution_id.encode("utf-8")).hexdigest() if execution_id else None,
                "orderRef": str(
                    getattr(execution, "orderRef", "")
                    or fallback_order_ref
                    or getattr(trade_order, "orderRef", "")
                    or ""
                ),
                "permId": int(
                    getattr(execution, "permId", 0)
                    or getattr(trade_order, "permId", 0)
                    or 0
                ),
                "orderId": int(
                    getattr(execution, "orderId", 0)
                    or getattr(trade_order, "orderId", 0)
                    or 0
                ),
                "clientId": int(
                    getattr(execution, "clientId", 0)
                    or getattr(trade_order, "clientId", 0)
                    or 0
                ),
                "account": str(
                    getattr(execution, "acctNumber", "")
                    or getattr(trade_order, "account", "")
                    or ""
                ),
                "execution_time": str(getattr(execution, "time", "") or ""),
                "cumQty": str(getattr(execution, "cumQty", "") or ""),
                "avgPrice": str(getattr(execution, "avgPrice", "") or ""),
                "side": side,
                "quantity": str(getattr(execution, "shares", "") or ""),
                "price": str(getattr(execution, "price", "") or ""),
                "commission": (
                    None
                    if commission_report is None
                    else str(getattr(commission_report, "commission", 0))
                ),
                "contract": {
                    "conId": int(getattr(contract, "conId", 0) or 0),
                    "symbol": str(getattr(contract, "symbol", "") or ""),
                    "localSymbol": str(getattr(contract, "localSymbol", "") or ""),
                    "secType": str(getattr(contract, "secType", "") or ""),
                    "exchange": str(getattr(contract, "exchange", "") or ""),
                    "currency": str(getattr(contract, "currency", "") or ""),
                    "expiry": str(getattr(contract, "lastTradeDateOrContractMonth", "") or ""),
                    "strike": str(getattr(contract, "strike", 0) or 0),
                    "right": str(getattr(contract, "right", "") or ""),
                    "multiplier": str(getattr(contract, "multiplier", "") or "1"),
                },
            })
        return items

    def _fresh_safety_reasons(self, scope: str) -> tuple[str, ...]:
        if self.fresh_safety_check is None:
            return ("FRESH_SAFETY_CHECK_REQUIRED",)
        try:
            return tuple(self.fresh_safety_check(scope))
        except Exception as exc:
            return (f"FRESH_SAFETY_CHECK_FAILED:{type(exc).__name__}",)

    def _operator_control_reasons(self) -> tuple[str, ...]:
        if self.operator_control_check is None:
            return ("FRESH_OPERATOR_CONTROL_CHECK_REQUIRED",)
        try:
            return tuple(self.operator_control_check())
        except Exception as exc:
            return (f"FRESH_OPERATOR_CONTROL_CHECK_FAILED:{type(exc).__name__}",)

    def _final_write_authority_reasons(
        self, write_context: dict[str, Any] | None = None
    ) -> tuple[str, ...]:
        if self._bound_final_write_authority_required and (
            not self._writer_authority_context_active
            or self._final_write_authority_check is None
        ):
            return ("SLEEVE_FINAL_WRITE_AUTHORITY_REQUIRED",)
        if self._final_write_authority_check is None:
            return ()
        try:
            parameters = inspect.signature(
                self._final_write_authority_check
            ).parameters.values()
            accepts_context = any(
                parameter.kind
                in {
                    inspect.Parameter.POSITIONAL_ONLY,
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                    inspect.Parameter.VAR_POSITIONAL,
                }
                for parameter in parameters
            )
            if write_context is None or not accepts_context:
                return tuple(self._final_write_authority_check())
            return tuple(self._final_write_authority_check(write_context))
        except Exception as exc:
            return (f"FINAL_WRITE_AUTHORITY_CHECK_FAILED:{type(exc).__name__}",)

    def _connect_execution(self):
        if self._writer_owned_broker is None:
            raise AutonomousPaperExecutionNotArmed("WRITER_OWNED_BROKER_REQUIRED")
        return self._writer_owned_broker

    def _disconnect_execution(self, ib: Any) -> None:
        if ib is not self._writer_owned_broker:
            raise RuntimeError("WRITER_BROKER_IDENTITY_MISMATCH")

    @contextmanager
    def _using_writer_owned_broker(
        self,
        broker: Any,
        final_write_authority_check: Callable[..., tuple[str, ...]] | None,
        *,
        final_write_authority_required: bool,
    ):
        if broker is None:
            raise ValueError("writer-owned broker is required")
        if self._writer_owned_broker is not None:
            raise RuntimeError("WRITER_BROKER_ALREADY_BOUND")
        self._writer_owned_broker = broker
        self._final_write_authority_check = final_write_authority_check
        self._writer_authority_context_active = True
        self._bound_final_write_authority_required = bool(
            final_write_authority_required
        )
        try:
            yield
        finally:
            self._bound_final_write_authority_required = False
            self._writer_authority_context_active = False
            self._final_write_authority_check = None
            self._writer_owned_broker = None

    def _requires_final_write_authority(self, bundle: TraderInputBundle) -> bool:
        return bool(
            self._runtime_final_write_authority_required
            or bundle.multi_sleeve_v4_active
        )

    def _writer_authority_binding_reasons(
        self, bundle: TraderInputBundle
    ) -> tuple[str, ...]:
        if not self._requires_final_write_authority(bundle):
            return ()
        if (
            not self._writer_authority_context_active
            or not self._bound_final_write_authority_required
            or self._final_write_authority_check is None
        ):
            return ("SLEEVE_FINAL_WRITE_AUTHORITY_REQUIRED",)
        return ()

    def execute_with_broker(
        self,
        broker: Any,
        proposal: AutonomousTradeProposal,
        bundle: TraderInputBundle,
        *,
        continuity_plan: CodexOrderContinuityPlan | None = None,
        invocation_id: str | None = None,
        final_write_authority_check: Callable[..., tuple[str, ...]] | None = None,
    ) -> PaperExecutionResult:
        authority_required = self._requires_final_write_authority(bundle)
        if authority_required and final_write_authority_check is None:
            return PaperExecutionResult(
                False,
                "BLOCKED",
                ("SLEEVE_FINAL_WRITE_AUTHORITY_REQUIRED",),
                {},
                {},
            )
        with self._using_writer_owned_broker(
            broker,
            final_write_authority_check,
            final_write_authority_required=authority_required,
        ):
            return self.execute(
                proposal,
                bundle,
                continuity_plan=continuity_plan,
                invocation_id=invocation_id,
            )

    def execute_open_order_action_with_broker(
        self,
        broker: Any,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
        *,
        invocation_id: str | None = None,
        final_write_authority_check: Callable[..., tuple[str, ...]] | None = None,
    ) -> PaperExecutionResult:
        authority_required = self._requires_final_write_authority(bundle)
        if authority_required and final_write_authority_check is None:
            return PaperExecutionResult(
                False,
                "BLOCKED",
                ("SLEEVE_FINAL_WRITE_AUTHORITY_REQUIRED",),
                {},
                {},
            )
        with self._using_writer_owned_broker(
            broker,
            final_write_authority_check,
            final_write_authority_required=authority_required,
        ):
            return self.execute_open_order_action(
                action,
                bundle,
                decision,
                invocation_id=invocation_id,
            )

    def execute_position_action_with_broker(
        self,
        broker: Any,
        action: AutonomousPositionAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
        *,
        final_write_authority_check: Callable[..., tuple[str, ...]] | None = None,
    ) -> PaperExecutionResult:
        authority_required = self._requires_final_write_authority(bundle)
        if authority_required and final_write_authority_check is None:
            return PaperExecutionResult(
                False,
                "BLOCKED",
                ("SLEEVE_FINAL_WRITE_AUTHORITY_REQUIRED",),
                {},
                {},
            )
        with self._using_writer_owned_broker(
            broker,
            final_write_authority_check,
            final_write_authority_required=authority_required,
        ):
            return self.execute_position_action(action, bundle, decision)

    def _completed_bag_trade(self, reader, trade, submitted_identity, order_ref):
        """A filled combo can disappear before the first open-order readback.

        Completed orders identify its legs and permanent ID. Parent executions
        independently identify the original API order, client and filled size.
        IBKR may zero the API IDs and totalQuantity on the completed order.
        """
        order = trade.order
        matches = [
            t for t in reader.reqCompletedOrders(apiOnly=True)
            if t.order.orderRef == order_ref
        ]
        if len(matches) != 1:
            return None
        completed = matches[0]
        snapshot = canonical_open_order(completed)
        contract = snapshot["contract"]
        quantity = Decimal(str(order.totalQuantity))
        perm_id = snapshot["permId"]
        if not (
            snapshot["status"] == "Filled" and perm_id > 0
            and int(order.permId or 0) in (0, perm_id)
            and snapshot["account"] == order.account
            and snapshot["action"] == order.action
            and snapshot["orderType"] == order.orderType
            and snapshot["orderId"] in (0, order.orderId)
            and snapshot["clientId"] in (0, self.execution_client_id)
            and Decimal(snapshot["totalQuantity"]) in (0, quantity)
            and Decimal(str(completed.order.filledQuantity)) == quantity > 0
            and contract["conId"] > 0
            and _contract_identity_matches(submitted_identity, contract, allow_zero_parent=True)
        ):
            return None
        fills = [f for f in reader.reqExecutions() if f.execution.orderRef == order_ref]
        if not fills or any(
            f.execution.permId != perm_id or f.execution.clientId != self.execution_client_id
            or f.execution.orderId != order.orderId or f.execution.acctNumber != order.account
            for f in fills
        ):
            return None
        parents = [f for f in fills if f.contract.secType == "BAG"]
        ids = {f.execution.execId for f in parents}
        if not parents or len(ids) != len(parents) or not all(ids):
            return None
        for f in parents:
            e = f.execution
            if (f.contract.conId != contract["conId"]
                    or f.contract.symbol != contract["symbol"]
                    or {"BOT": "BUY", "SLD": "SELL"}.get(e.side, e.side) != order.action
                    or Decimal(str(e.shares)) <= 0):
                return None
        if sum(Decimal(str(f.execution.shares)) for f in parents) != quantity:
            return None
        last = max(parents, key=lambda f: f.execution.cumQty).execution
        if Decimal(str(last.cumQty)) != quantity:
            return None
        result = copy.copy(completed)
        result.order = copy.copy(order)
        result.order.permId = perm_id
        result.order.clientId = self.execution_client_id
        result.orderStatus = copy.copy(completed.orderStatus)
        result.orderStatus.filled = float(quantity)
        result.orderStatus.remaining = 0
        result.orderStatus.avgFillPrice = last.avgPrice
        result.fills = fills
        return result

    def _reconcile_post_send_trade(
        self,
        ib: Any,
        trade: Any,
        *,
        submitted_contract: Any,
        order_ref: str,
    ) -> Any:
        trade_identity = canonical_contract_identity(trade.contract)
        needs_resolved_bag_identity = (
            trade_identity["secType"] == "BAG" and trade_identity["conId"] <= 0
        )
        if (
            int(getattr(trade.order, "permId", 0) or 0) > 0
            and not needs_resolved_bag_identity
        ):
            return trade
        reader = ib
        auxiliary = None
        if self._writer_owned_broker is None or needs_resolved_bag_identity:
            try:
                auxiliary = self.toolbox._connect()
                if auxiliary is not None and auxiliary is not ib:
                    reader = auxiliary
            except Exception:
                auxiliary = None
        request_open_orders = getattr(reader, "reqAllOpenOrders", None)
        if not callable(request_open_orders):
            if reader is not ib:
                reader.disconnect()
            return trade

        submitted_order = trade.order
        submitted_identity = canonical_contract_identity(submitted_contract)
        submitted_quantity = Decimal(
            str(getattr(submitted_order, "totalQuantity", 0) or 0)
        )
        try:
            for attempt in range(20):
                candidates = list(request_open_orders())
                exact = []
                for candidate in candidates:
                    snapshot = canonical_open_order(candidate)
                    contract_identity = snapshot["contract"]
                    if submitted_identity["secType"] == "BAG":
                        contract_matches = (
                            _contract_identity_matches(
                                submitted_identity,
                                contract_identity,
                                allow_zero_parent=True,
                            )
                            and contract_identity["conId"] > 0
                        )
                    else:
                        contract_matches = (
                            contract_identity["conId"]
                            == submitted_identity["conId"]
                            and contract_identity["conId"] > 0
                        )
                    if (
                        snapshot["orderRef"] == order_ref
                        and snapshot["orderId"]
                        == int(getattr(submitted_order, "orderId", 0) or 0)
                        and snapshot["clientId"] == self.execution_client_id
                        and snapshot["account"]
                        == str(getattr(submitted_order, "account", "") or "")
                        and snapshot["action"]
                        == str(getattr(submitted_order, "action", "") or "").upper()
                        and Decimal(snapshot["totalQuantity"])
                        == submitted_quantity
                        and snapshot["permId"] > 0
                        and contract_matches
                    ):
                        exact.append(candidate)
                if len(exact) == 1:
                    return exact[0]
                if len(exact) > 1:
                    break
                if (needs_resolved_bag_identity and attempt in (0, 19)
                        and callable(getattr(reader, "reqCompletedOrders", None))
                        and callable(getattr(reader, "reqExecutions", None))):
                    try:
                        completed = self._completed_bag_trade(reader, trade, submitted_identity, order_ref)
                    except (TimeoutError, ConnectionError):
                        completed = None
                    if completed is not None:
                        return completed
                if attempt < 19:
                    reader.sleep(0.5)
        except Exception:
            pass
        finally:
            if reader is not ib:
                try:
                    reader.disconnect()
                except Exception:  # nosec B110
                    pass
        return trade

    @staticmethod
    def _execution_account(ib: Any) -> str:
        accounts = list(ib.managedAccounts())
        if len(accounts) != 1 or not str(accounts[0]).upper().startswith("DU"):
            raise PermissionError("single DU paper account identity required")
        return str(accounts[0])

    def _register_order(
        self,
        *,
        order: Any,
        contract: Any,
        order_ref: str,
        action: str,
        quantity: Decimal,
        lifecycle_event: str,
    ) -> None:
        if self.database is None:
            raise RuntimeError("persistent database required for armed paper execution")
        account = str(getattr(order, "account", "") or "")
        if not account:
            raise RuntimeError("order account identity required")
        payload = {
            "schema": "EXPERIMENT_ORDER_REGISTRY_V3",
            "order_ref": order_ref,
            "client_order_id": int(getattr(order, "orderId", 0) or 0),
            "perm_id": int(getattr(order, "permId", 0) or 0),
            "ibkr_order_id": int(getattr(order, "orderId", 0) or 0),
            "contract_id": int(getattr(contract, "conId", 0) or 0),
            "action": action,
            "quantity": str(quantity),
            "execution_client_id": self.execution_client_id,
            "account": account,
            "contract": canonical_contract_identity(contract),
            "lifecycle_event": lifecycle_event,
            "created_at_utc": utc_now(),
        }
        append_order_registry_event(self.database, payload)

    @staticmethod
    def _broker_bound_identity_available(trade: Any) -> bool:
        identity = canonical_contract_identity(trade.contract)
        return int(getattr(trade.order, "permId", 0) or 0) > 0 and (
            identity["secType"] != "BAG" or identity["conId"] > 0
        )

    @staticmethod
    def _broker_rejection_reason_codes(trade: Any) -> tuple[str, ...]:
        status = str(getattr(trade.orderStatus, "status", "") or "").upper()
        error_codes = sorted(
            {
                int(getattr(entry, "errorCode", 0) or 0)
                for entry in list(getattr(trade, "log", ()) or ())
                if int(getattr(entry, "errorCode", 0) or 0) > 0
            }
        )
        if status not in {"INACTIVE", "CANCELLED", "API CANCELLED"} and not error_codes:
            return ()
        return (
            "BROKER_REJECTED_OR_CANCELLED",
            *(f"BROKER_ERROR_CODE:{code}" for code in error_codes),
        )

    @staticmethod
    def _broker_trade_log(trade: Any) -> list[dict[str, Any]]:
        return [
            {
                "time": str(getattr(entry, "time", "") or ""),
                "status": str(getattr(entry, "status", "") or ""),
                "message": str(getattr(entry, "message", "") or ""),
                "error_code": int(getattr(entry, "errorCode", 0) or 0),
            }
            for entry in list(getattr(trade, "log", ()) or ())
        ]

    def _register_lifecycle_event(
        self,
        *,
        lifecycle_event: str,
        decision: TraderDecision,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        snapshot: dict[str, Any],
        reason_codes: tuple[str, ...] = (),
        broker_evidence: dict[str, Any] | None = None,
        invocation_id: str | None = None,
    ) -> None:
        if self.database is None:
            raise RuntimeError("persistent database required for lifecycle evidence")
        payload = {
            "schema": "EXPERIMENT_ORDER_REGISTRY_LIFECYCLE_V1",
            "lifecycle_event": lifecycle_event,
            "decision_cycle_id": bundle.decision_cycle_id,
            "decision": decision.value,
            "order_ref": action.order_ref,
            "order_id": action.order_id,
            "perm_id": action.perm_id,
            "execution_client_id": self.execution_client_id,
            "account": snapshot.get("account", ""),
            "contract_id": action.contract_id,
            "side": snapshot.get("action", ""),
            "quantity": snapshot.get("totalQuantity", "0"),
            "observed_state_sha256": action.observed_state_sha256,
            "reason_codes": list(reason_codes),
            "broker_evidence": broker_evidence or {},
            "previous_snapshot": snapshot,
            "requested_change": {
                "new_total_quantity": (
                    None
                    if action.new_total_quantity is None
                    else str(action.new_total_quantity)
                ),
                "new_limit_price": (
                    None
                    if action.new_limit_price is None
                    else str(action.new_limit_price)
                ),
            },
            "action_invocation_id": invocation_id
            or f"{bundle.decision_cycle_id}:{decision.value}:{action.order_id}",
            "confirmation_state_sha256": (
                (broker_evidence or {})
                .get("post_action_reconciliation", {})
                .get("confirmed_state_sha256")
            ),
            "created_at_utc": utc_now(),
        }
        self.database.execute(
            "INSERT INTO experiment_order_registry("
            "registry_id,order_ref,client_order_id,perm_id,ibkr_order_id,"
            "contract_id,action,quantity,payload_json,payload_sha256,created_at_utc"
            ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                str(new_uuid7()),
                action.order_ref,
                action.order_id,
                int(action.perm_id or 0),
                action.order_id,
                action.contract_id,
                str(snapshot.get("action") or ""),
                str(snapshot.get("totalQuantity") or "0"),
                canonical_bytes(payload).decode("utf-8"),
                sha256_json(payload),
                utc_now(),
            ),
        )

    @staticmethod
    def _frozen_bundle_reasons(bundle: TraderInputBundle) -> tuple[str, ...]:
        reasons = []
        if bundle.reconciliation_receipt.get("status") != "PASS":
            reasons.append("BROKER_RECONCILIATION_REQUIRED")
        if bundle.kill_switch_state != "KILL_SWITCH_CLEAR":
            reasons.append("KILL_SWITCH_TRIGGERED")
        if not bundle.market_context_available:
            reasons.append("MARKET_DATA_GATE_BLOCK")
        return tuple(reasons)

    def execute_open_order_action(
        self,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
        *,
        invocation_id: str | None = None,
    ) -> PaperExecutionResult:
        authority_reasons = self._writer_authority_binding_reasons(bundle)
        if authority_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=authority_reasons,
                order={},
                broker_validation={},
            )
        if decision == TraderDecision.CANCEL_ORDER:
            return self._cancel_open_order(
                action, bundle, invocation_id=invocation_id
            )
        if decision == TraderDecision.MODIFY_ORDER:
            return self._modify_open_order(
                action, bundle, invocation_id=invocation_id
            )
        raise ValueError("unsupported open-order decision")

    def _modify_open_order(
        self,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        *,
        invocation_id: str | None = None,
    ) -> PaperExecutionResult:
        if not self.armed:
            raise AutonomousPaperExecutionNotArmed(
                "set IBKR_AUTONOMOUS_PAPER_ARMED=true only when the paper experiment is explicitly started"
            )
        frozen_reasons = self._frozen_bundle_reasons(bundle)
        if frozen_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=frozen_reasons,
                order={},
                broker_validation={},
            )
        if self.database is None:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=("PERSISTENT_ORDER_REGISTRY_REQUIRED",),
                order={},
                broker_validation={},
            )
        fresh_reasons = self._fresh_safety_reasons("OPEN_ORDER_MANAGEMENT")
        if fresh_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=fresh_reasons,
                order={},
                broker_validation={},
            )

        try:
            ib = self._connect_execution()
        except Exception:
            try:
                ib = self._connect_execution()
            except Exception as exc:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(f"BROKER_CONNECTION_FAILED:{type(exc).__name__}",),
                    order={},
                    broker_validation={},
                )

        try:
            trades = list(ib.reqOpenOrders())
            if lifecycle_attempt_exists(
                self.database,
                order_ref=action.order_ref,
                decision_cycle_id=bundle.decision_cycle_id,
            ):
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("DUPLICATE_ORDER_ACTION_REQUEST",),
                    order={},
                    broker_validation={},
                )
            try:
                selected_trade, snapshot = resolve_owned_open_trade(
                    self.database,
                    trades,
                    action,
                    execution_client_id=self.execution_client_id,
                )
            except OpenOrderOwnershipError as exc:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(exc.reason_code,),
                    order={},
                    broker_validation={},
                )

            validation = self.toolbox.validate_open_order_action(
                action,
                bundle,
                TraderDecision.MODIFY_ORDER,
                ib=ib,
            )
            if not validation.passed:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=validation.reason_codes,
                    order={},
                    broker_validation=validation.broker_evidence,
                )

            try:
                selected_trade, refreshed_snapshot = resolve_owned_open_trade(
                    self.database,
                    list(ib.reqOpenOrders()),
                    action,
                    execution_client_id=self.execution_client_id,
                )
            except OpenOrderOwnershipError as exc:
                reason = (
                    "OPEN_ORDER_STATE_CHANGED_AFTER_WHAT_IF"
                    if exc.reason_code == "OPEN_ORDER_STATE_CHANGED"
                    else exc.reason_code
                )
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(reason,),
                    order={},
                    broker_validation=validation.broker_evidence,
                )

            operator_reasons = self._operator_control_reasons()
            if operator_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=operator_reasons,
                    order={},
                    broker_validation=validation.broker_evidence,
                )

            requested_total = (
                action.new_total_quantity
                if action.new_total_quantity is not None
                else Decimal(refreshed_snapshot["totalQuantity"])
            )
            requested_limit = (
                action.new_limit_price
                if action.new_limit_price is not None
                else Decimal(refreshed_snapshot["limitPrice"])
            )
            requested_tif = (
                action.new_tif.value
                if action.new_tif is not None
                else str(refreshed_snapshot["tif"])
            )
            requested_good_till = (
                action.new_good_till_date_utc.astimezone(timezone.utc).strftime(
                    "%Y%m%d %H:%M:%S UTC"
                )
                if action.new_good_till_date_utc is not None
                else str(
                    (refreshed_snapshot.get("orderAttributes") or {}).get(
                        "goodTillDate"
                    )
                    or ""
                )
            )
            expected_preserved_sha256 = preserved_open_order_sha256(
                refreshed_snapshot
            )
            modified = copy.deepcopy(selected_trade.order)
            modified.totalQuantity = float(requested_total)
            if action.new_limit_price is not None:
                modified.lmtPrice = float(requested_limit)
            if action.new_tif is not None:
                modified.tif = requested_tif
                modified.goodTillDate = requested_good_till

            final_authority_reasons = self._final_write_authority_reasons(
                {
                    "canonical_contract": self._authority_contract(
                        selected_trade.contract, bundle
                    ),
                    "order_ref": action.order_ref,
                    "action": str(getattr(modified, "action", "") or "").upper(),
                    "quantity": str(requested_total),
                }
            )
            if final_authority_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=final_authority_reasons,
                    order={},
                    broker_validation=validation.broker_evidence,
                )

            try:
                self._register_lifecycle_event(
                    lifecycle_event="MODIFY_ATTEMPT",
                    decision=TraderDecision.MODIFY_ORDER,
                    action=action,
                    bundle=bundle,
                    snapshot=refreshed_snapshot,
                    broker_evidence=validation.broker_evidence,
                    invocation_id=invocation_id,
                )
            except sqlite3.IntegrityError as exc:
                if "experiment_order_registry_action_cycle" in str(exc):
                    return PaperExecutionResult(
                        success=False,
                        status="BLOCKED",
                        reason_codes=("DUPLICATE_ORDER_ACTION_REQUEST",),
                        order={},
                        broker_validation=validation.broker_evidence,
                    )
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("LIFECYCLE_ATTEMPT_PERSISTENCE_FAILED",),
                    order={},
                    broker_validation=validation.broker_evidence,
                )
            except Exception:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("LIFECYCLE_ATTEMPT_PERSISTENCE_FAILED",),
                    order={},
                    broker_validation=validation.broker_evidence,
                )

            try:
                ib.placeOrder(selected_trade.contract, modified)
            except Exception as exc:
                return self._modify_result(
                    action=action,
                    bundle=bundle,
                    snapshot=refreshed_snapshot,
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=("BROKER_CONFIRMATION_UNAVAILABLE",),
                    post_action_reconciliation={
                        "acknowledged": False,
                        "confirmation_stage": "BROKER_INVOCATION",
                    },
                    broker_evidence={
                        **validation.broker_evidence,
                        "confirmation_stage": "BROKER_INVOCATION",
                        "exception_type": type(exc).__name__,
                    },
                    invocation_id=invocation_id,
                )
            try:
                ib.sleep(self.fill_wait_seconds)
                post_trades = list(ib.reqOpenOrders())
                post_snapshots = [canonical_open_order(item) for item in post_trades]
                matching = [
                    item
                    for item in post_snapshots
                    if item["orderRef"] == action.order_ref
                    and item["orderId"] == action.order_id
                    and item["clientId"] == action.client_id
                    and item["contract"]["conId"] == action.contract_id
                ]
                confirmed_state = matching[0] if len(matching) == 1 else None
                confirmed_preserved_sha256 = (
                    preserved_open_order_sha256(confirmed_state)
                    if confirmed_state is not None
                    else None
                )
                preserved_state_matches = (
                    confirmed_preserved_sha256 == expected_preserved_sha256
                )
                acknowledged = (
                    len(matching) == 1
                    and Decimal(matching[0]["totalQuantity"]) == requested_total
                    and Decimal(matching[0]["limitPrice"]) == requested_limit
                    and matching[0]["tif"] == requested_tif
                    and str(
                        (matching[0].get("orderAttributes") or {}).get(
                            "goodTillDate"
                        )
                        or ""
                    )
                    == requested_good_till
                    and matching[0]["status"].upper() in ACTIONABLE_ORDER_STATUSES
                    and preserved_state_matches
                )
                post_reconciliation = {
                    "acknowledged": acknowledged,
                    "matching_order_count": len(matching),
                    "requested_total_quantity": str(requested_total),
                    "requested_limit_price": str(requested_limit),
                    "requested_tif": requested_tif,
                    "requested_good_till_date": requested_good_till,
                    "confirmed_state": confirmed_state,
                    "confirmed_state_sha256": (
                        confirmed_state.get("state_sha256")
                        if confirmed_state is not None
                        else None
                    ),
                    "expected_preserved_state_sha256": expected_preserved_sha256,
                    "confirmed_preserved_state_sha256": confirmed_preserved_sha256,
                    "preserved_state_matches": preserved_state_matches,
                }
            except Exception as exc:
                return self._modify_result(
                    action=action,
                    bundle=bundle,
                    snapshot=refreshed_snapshot,
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=("BROKER_CONFIRMATION_UNAVAILABLE",),
                    post_action_reconciliation={
                        "acknowledged": False,
                        "confirmation_stage": "POST_WRITE_RECONCILIATION",
                    },
                    broker_evidence={
                        **validation.broker_evidence,
                        "confirmation_stage": "POST_WRITE_RECONCILIATION",
                        "exception_type": type(exc).__name__,
                    },
                    invocation_id=invocation_id,
                )
            reasons = () if acknowledged else ("BROKER_MODIFICATION_UNCONFIRMED",)
            return self._modify_result(
                action=action,
                bundle=bundle,
                snapshot=refreshed_snapshot,
                success=acknowledged,
                status="SUBMITTED" if acknowledged else "UNCERTAIN",
                reason_codes=reasons,
                post_action_reconciliation=post_reconciliation,
                broker_evidence=validation.broker_evidence,
                invocation_id=invocation_id,
            )
        finally:
            try:
                self._disconnect_execution(ib)
            # Durable broker confirmation is authoritative; teardown is best effort.
            except Exception:  # nosec B110
                pass

    def _modify_result(
        self,
        *,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        snapshot: dict[str, Any],
        success: bool,
        status: str,
        reason_codes: tuple[str, ...],
        post_action_reconciliation: dict[str, Any],
        broker_evidence: dict[str, Any],
        invocation_id: str | None = None,
    ) -> PaperExecutionResult:
        evidence = {
            **broker_evidence,
            "post_action_reconciliation": post_action_reconciliation,
        }
        try:
            self._register_lifecycle_event(
                lifecycle_event="MODIFY_RESULT",
                decision=TraderDecision.MODIFY_ORDER,
                action=action,
                bundle=bundle,
                snapshot=snapshot,
                reason_codes=reason_codes,
                broker_evidence=evidence,
                invocation_id=invocation_id,
            )
        except Exception:
            return PaperExecutionResult(
                success=False,
                status="UNCERTAIN",
                reason_codes=("LIFECYCLE_RESULT_PERSISTENCE_FAILED",),
                order={
                    "order_management": TraderDecision.MODIFY_ORDER.value,
                    "pre_action_state": snapshot,
                    "post_action_reconciliation": post_action_reconciliation,
                },
                broker_validation=evidence,
            )
        return PaperExecutionResult(
            success=success,
            status=status,
            reason_codes=reason_codes,
            order={
                "order_management": TraderDecision.MODIFY_ORDER.value,
                "pre_action_state": snapshot,
                "post_action_reconciliation": post_action_reconciliation,
            },
            broker_validation=evidence,
        )

    def _cancel_open_order(
        self,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        *,
        invocation_id: str | None = None,
    ) -> PaperExecutionResult:
        if not self.armed:
            raise AutonomousPaperExecutionNotArmed(
                "set IBKR_AUTONOMOUS_PAPER_ARMED=true only when the paper experiment is explicitly started"
            )
        frozen_reasons = self._frozen_bundle_reasons(bundle)
        if frozen_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=frozen_reasons,
                order={},
                broker_validation={},
            )
        if self.database is None:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=("PERSISTENT_ORDER_REGISTRY_REQUIRED",),
                order={},
                broker_validation={},
            )
        fresh_reasons = self._fresh_safety_reasons("OPEN_ORDER_MANAGEMENT")
        if fresh_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=fresh_reasons,
                order={},
                broker_validation={},
            )

        try:
            ib = self._connect_execution()
        except Exception:
            try:
                ib = self._connect_execution()
            except Exception as exc:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(f"BROKER_CONNECTION_FAILED:{type(exc).__name__}",),
                    order={},
                    broker_validation={},
                )

        try:
            trades = list(ib.reqOpenOrders())
            if lifecycle_attempt_exists(
                self.database,
                order_ref=action.order_ref,
                decision_cycle_id=bundle.decision_cycle_id,
            ):
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("DUPLICATE_ORDER_ACTION_REQUEST",),
                    order={},
                    broker_validation={},
                )
            frozen_matches = [
                item
                for item in bundle.open_orders_snapshot
                if item.get("orderRef") == action.order_ref
                and int(item.get("orderId") or 0) == action.order_id
                and int(item.get("clientId") or 0) == action.client_id
                and int((item.get("contract") or {}).get("conId") or 0)
                == action.contract_id
            ]
            if len(frozen_matches) != 1:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("OPEN_ORDER_FROZEN_STATE_ABSENT",),
                    order={},
                    broker_validation={},
                )
            frozen_snapshot = frozen_matches[0]
            if frozen_snapshot.get("state_sha256") != action.observed_state_sha256:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("OPEN_ORDER_FROZEN_STATE_MISMATCH",),
                    order={},
                    broker_validation={},
                )
            try:
                selected_trade, snapshot = resolve_owned_open_trade(
                    self.database,
                    trades,
                    action,
                    execution_client_id=self.execution_client_id,
                    cancel_observed_snapshot=frozen_snapshot,
                )
            except OpenOrderOwnershipError as exc:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(exc.reason_code,),
                    order={},
                    broker_validation={},
                )

            operator_reasons = self._operator_control_reasons()
            if operator_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=operator_reasons,
                    order={},
                    broker_validation={},
                )
            final_authority_reasons = self._final_write_authority_reasons(
                {
                    "canonical_contract": self._authority_contract(
                        selected_trade.contract, bundle
                    ),
                    "order_ref": action.order_ref,
                    "action": str(
                        getattr(selected_trade.order, "action", "") or ""
                    ).upper(),
                    "quantity": str(
                        getattr(selected_trade.order, "totalQuantity", "0") or "0"
                    ),
                }
            )
            if final_authority_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=final_authority_reasons,
                    order={},
                    broker_validation={},
                )
            try:
                self._register_lifecycle_event(
                    lifecycle_event="CANCEL_ATTEMPT",
                    decision=TraderDecision.CANCEL_ORDER,
                    action=action,
                    bundle=bundle,
                    snapshot=snapshot,
                    invocation_id=invocation_id,
                )
            except sqlite3.IntegrityError as exc:
                if "experiment_order_registry_action_cycle" in str(exc):
                    return PaperExecutionResult(
                        success=False,
                        status="BLOCKED",
                        reason_codes=("DUPLICATE_ORDER_ACTION_REQUEST",),
                        order={},
                        broker_validation={},
                    )
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("LIFECYCLE_ATTEMPT_PERSISTENCE_FAILED",),
                    order={},
                    broker_validation={},
                )
            except Exception:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("LIFECYCLE_ATTEMPT_PERSISTENCE_FAILED",),
                    order={},
                    broker_validation={},
                )

            try:
                ib.cancelOrder(selected_trade.order)
            except Exception as exc:
                return self._cancel_result(
                    action=action,
                    bundle=bundle,
                    snapshot=snapshot,
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=("BROKER_CONFIRMATION_UNAVAILABLE",),
                    post_action_reconciliation={
                        "target_actionable": True,
                        "confirmation_stage": "BROKER_INVOCATION",
                    },
                    broker_evidence={
                        "confirmation_stage": "BROKER_INVOCATION",
                        "exception_type": type(exc).__name__,
                    },
                    invocation_id=invocation_id,
                )

            try:
                ib.sleep(self.fill_wait_seconds)
                refreshed = list(ib.reqOpenOrders())
                refreshed_snapshots = [
                    canonical_open_order(item) for item in refreshed
                ]
                target_snapshots = [
                    item
                    for item in refreshed_snapshots
                    if item["orderRef"] == action.order_ref
                    and item["orderId"] == action.order_id
                ]
                target_actionable = any(
                    item["status"].upper() in ACTIONABLE_ORDER_STATUSES
                    for item in target_snapshots
                )
                target_cancelled = (
                    str(getattr(selected_trade.orderStatus, "status", "")).upper()
                    in CANCELLED_ORDER_STATUSES
                )
                selected_status = str(
                    getattr(selected_trade.orderStatus, "status", "") or ""
                ).upper()
                selected_filled = Decimal(
                    str(getattr(selected_trade.orderStatus, "filled", 0) or 0)
                )
                selected_remaining = Decimal(
                    str(getattr(selected_trade.orderStatus, "remaining", 0) or 0)
                )
                target_filled = selected_status == "FILLED" or (
                    selected_filled > 0 and selected_remaining == 0
                )
                terminal_snapshot = canonical_open_order(selected_trade)
                reconciliation = {
                    "target_present": bool(target_snapshots),
                    "target_actionable": target_actionable,
                    "target_cancelled": target_cancelled,
                    "target_filled": target_filled,
                    "open_order_count": len(refreshed_snapshots),
                    "confirmed_state": terminal_snapshot,
                    "confirmed_state_sha256": terminal_snapshot["state_sha256"],
                }
                success = not target_actionable and target_cancelled
                if success:
                    status = "CANCELLED"
                    reason_codes = ()
                elif target_filled:
                    status = "FILLED"
                    reason_codes = ("ORDER_FILLED_DURING_CANCELLATION",)
                else:
                    status = "UNCERTAIN"
                    reason_codes = ("BROKER_CANCELLATION_UNCONFIRMED",)
            except Exception as exc:
                return self._cancel_result(
                    action=action,
                    bundle=bundle,
                    snapshot=snapshot,
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=("BROKER_CONFIRMATION_UNAVAILABLE",),
                    post_action_reconciliation={
                        "target_actionable": True,
                        "confirmation_stage": "POST_WRITE_RECONCILIATION",
                    },
                    broker_evidence={
                        "confirmation_stage": "POST_WRITE_RECONCILIATION",
                        "exception_type": type(exc).__name__,
                    },
                    invocation_id=invocation_id,
                )
            return self._cancel_result(
                action=action,
                bundle=bundle,
                snapshot=snapshot,
                success=success,
                status=status,
                reason_codes=reason_codes,
                post_action_reconciliation=reconciliation,
                invocation_id=invocation_id,
            )
        finally:
            try:
                self._disconnect_execution(ib)
            # Durable broker confirmation is authoritative; teardown is best effort.
            except Exception:  # nosec B110
                pass

    def _cancel_result(
        self,
        *,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        snapshot: dict[str, Any],
        success: bool,
        status: str,
        reason_codes: tuple[str, ...],
        post_action_reconciliation: dict[str, Any],
        broker_evidence: dict[str, Any] | None = None,
        invocation_id: str | None = None,
    ) -> PaperExecutionResult:
        evidence = {
            **(broker_evidence or {}),
            "post_action_reconciliation": post_action_reconciliation,
        }
        try:
            self._register_lifecycle_event(
                lifecycle_event="CANCEL_RESULT",
                decision=TraderDecision.CANCEL_ORDER,
                action=action,
                bundle=bundle,
                snapshot=snapshot,
                reason_codes=reason_codes,
                broker_evidence=evidence,
                invocation_id=invocation_id,
            )
        except Exception:
            return PaperExecutionResult(
                success=False,
                status="UNCERTAIN",
                reason_codes=("LIFECYCLE_RESULT_PERSISTENCE_FAILED",),
                order={
                    "order_management": TraderDecision.CANCEL_ORDER.value,
                    "pre_action_state": snapshot,
                    "post_action_reconciliation": post_action_reconciliation,
                },
                broker_validation=evidence,
            )
        return PaperExecutionResult(
            success=success,
            status=status,
            reason_codes=reason_codes,
            order={
                "order_management": TraderDecision.CANCEL_ORDER.value,
                "pre_action_state": snapshot,
                "post_action_reconciliation": post_action_reconciliation,
            },
            broker_validation=evidence,
        )

    def execute(
        self,
        proposal: AutonomousTradeProposal,
        bundle: TraderInputBundle,
        *,
        continuity_plan: CodexOrderContinuityPlan | None = None,
        invocation_id: str | None = None,
    ) -> PaperExecutionResult:
        if not self.armed:
            raise AutonomousPaperExecutionNotArmed(
                "set IBKR_AUTONOMOUS_PAPER_ARMED=true only when the paper experiment is explicitly started"
            )
        authority_reasons = self._writer_authority_binding_reasons(bundle)
        if authority_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=authority_reasons,
                order={},
                broker_validation={},
            )
        safety_reasons = list(self._frozen_bundle_reasons(bundle))
        if safety_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=tuple(safety_reasons),
                order={},
                broker_validation={},
            )
        if self.database is None:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=("PERSISTENT_ORDER_REGISTRY_REQUIRED",),
                order={},
                broker_validation={},
            )
        physical_directive = bundle.physical_canary_directive
        physical_store: PhysicalCanaryStore | None = None
        physical_projection = None
        physical_order_ref: str | None = None
        if physical_directive is not None:
            if physical_directive.get("management_only"):
                return PaperExecutionResult(
                    success=False, status="BLOCKED", reason_codes=("PHYSICAL_CANARY_MANAGEMENT_ONLY",),
                    order={}, broker_validation={},
                )
            target_sleeve = str(
                physical_directive.get("capital_sleeve") or ""
            )
            selected_sleeve = (
                None
                if proposal.capital_sleeve is None
                else proposal.capital_sleeve.value
            )
            if selected_sleeve != target_sleeve:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("PHYSICAL_CANARY_SLEEVE_MISMATCH",),
                    order={},
                    broker_validation={},
                )
            if not self._physical_canary_capability_matches(
                proposal, physical_directive.get("capability_target")
            ):
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("PHYSICAL_CANARY_CAPABILITY_MISMATCH",),
                    order={},
                    broker_validation={},
                )
            try:
                physical_order_ref = self._physical_canary_order_ref(
                    physical_directive
                )
            except ValueError as exc:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(str(exc),),
                    order={},
                    broker_validation={},
                )
            physical_store = PhysicalCanaryStore(self.database)
            physical_projection = physical_store.active()
            if (
                physical_projection is None
                or physical_projection.directive.canary_id
                != str(physical_directive.get("canary_id") or "")
                or physical_projection.directive.capital_sleeve.value
                != target_sleeve
                or physical_projection.directive.capability_target.value
                != str(
                    physical_directive.get("capability_target")
                    or PhysicalCanaryCapabilityTarget.LEGACY_ANY.value
                )
            ):
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("PHYSICAL_CANARY_DIRECTIVE_NOT_ACTIVE",),
                    order={},
                    broker_validation={},
                )
            if physical_projection.state in {
                PhysicalCanaryState.ISSUED_PRE_SEND,
                PhysicalCanaryState.BROKER_BOUND,
                PhysicalCanaryState.ACTIVE_MANAGEMENT,
            }:
                existing = self._existing_physical_canary_result(
                    physical_order_ref
                )
                if existing is not None:
                    return existing
                return PaperExecutionResult(
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=("PHYSICAL_CANARY_IDENTITY_UNRESOLVED",),
                    order={"orderRef": physical_order_ref},
                    broker_validation={},
                )
        continuity_required = bool(
            bundle.continuity_context.get("authority_contract_required", False)
        )
        if continuity_required and continuity_plan is None:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=("CONTINUITY_PLAN_REQUIRED",),
                order={},
                broker_validation={},
            )
        if continuity_plan is not None and self.continuity_binding_service is None:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=("CONTINUITY_BINDING_SERVICE_REQUIRED",),
                order={},
                broker_validation={},
            )

        from ib_insync import Order

        ib = self._connect_execution()
        try:
            fresh_reasons = self._fresh_safety_reasons("NEW_TRADE")
            if fresh_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=fresh_reasons,
                    order={},
                    broker_validation={},
                )

            contract = self.toolbox._proposal_contract(ib, proposal)
            live_quote = self.toolbox.live_contract_quote_evidence(ib, contract)
            if not live_quote.get("success"):
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(
                        "TRADE_CONTRACT_MARKET_DATA_BLOCK",
                        str(live_quote.get("reason") or "UNKNOWN"),
                    ),
                    order={},
                    broker_validation={"trade_contract_market_data": live_quote},
                )

            # Final broker what-if occurs after fresh gates and exact-contract
            # market data, leaving only a DB-only operator-control check before send.
            validation = self.toolbox.validate_proposal(proposal, bundle, ib=ib)
            if not validation.passed:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=validation.reason_codes,
                    order={},
                    broker_validation={
                        **validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )

            operator_reasons = self._operator_control_reasons()
            if operator_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=operator_reasons,
                    order={},
                    broker_validation={
                        **validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )

            order_ref = (
                continuity_plan.order_binding.order_ref
                if continuity_plan is not None
                else (
                    physical_order_ref
                    or f"{EXPERIMENT_ORDER_PREFIX}-a-{bundle.decision_cycle_id[-12:]}"
                )
            )
            if not order_ref.startswith(f"{EXPERIMENT_ORDER_PREFIX}-"):
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("CONTINUITY_ORDER_REF_NAMESPACE_MISMATCH",),
                    order={},
                    broker_validation=validation.broker_evidence,
                )
            order = Order(
                action=proposal.action.upper(),
                orderType=proposal.order_type.upper(),
                totalQuantity=float(proposal.quantity),
                tif=effective_broker_time_in_force(
                    sec_type=proposal.sec_type,
                    order_type=proposal.order_type,
                    requested=proposal.time_in_force,
                ).value,
                transmit=True,
                whatIf=False,
                orderRef=order_ref,
                account=self._execution_account(ib),
            )
            if proposal.limit_price is not None:
                order.lmtPrice = float(proposal.limit_price)
            if proposal.good_till_date_utc is not None:
                order.goodTillDate = proposal.good_till_date_utc.astimezone(timezone.utc).strftime("%Y%m%d %H:%M:%S UTC")
            if not int(getattr(order, "orderId", 0) or 0):
                order.orderId = int(ib.client.getReqId())
            pending_binding: PendingContinuityBinding | None = None
            if continuity_plan is None:
                self._register_order(
                    order=order,
                    contract=contract,
                    order_ref=order_ref,
                    action=proposal.action.upper(),
                    quantity=proposal.quantity,
                    lifecycle_event="ISSUED_PRE_SEND",
                )
            operator_reasons = self._operator_control_reasons()
            if operator_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=operator_reasons,
                    order={},
                    broker_validation={
                        **validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )
            if continuity_plan is not None:
                assert self.continuity_binding_service is not None
                try:
                    identity = canonical_contract_identity(contract)
                    pending_binding = self.continuity_binding_service.stage_new_order(
                        continuity_plan,
                        proposal_sha256=sha256_json(proposal),
                        order_ref=order_ref,
                        client_order_id=int(order.orderId),
                        contract_identity=identity,
                        account=str(order.account),
                        action=proposal.action.upper(),
                        quantity=str(proposal.quantity),
                        order_type=proposal.order_type.upper(),
                        routing=str(identity.get("exchange") or "").upper(),
                        execution_client_id=self.execution_client_id,
                        invocation_id=str(invocation_id or ""),
                        attempt_id=str(new_uuid7()),
                    )
                except ContinuityBindingError as exc:
                    return PaperExecutionResult(
                        success=False,
                        status="BLOCKED",
                        reason_codes=(f"CONTINUITY_BINDING_FAILED:{exc}",),
                        order={},
                        broker_validation={
                            **validation.broker_evidence,
                            "trade_contract_market_data": live_quote,
                        },
                    )
            final_authority_reasons = self._final_write_authority_reasons(
                {
                    "canonical_contract": self._authority_contract(
                        contract, bundle
                    ),
                    "order_ref": order_ref,
                    "action": proposal.action.upper(),
                    "quantity": str(proposal.quantity),
                }
            )
            if final_authority_reasons:
                if pending_binding is not None:
                    assert self.continuity_binding_service is not None
                    try:
                        self.continuity_binding_service.terminate_pending_before_send(
                            pending_binding,
                            reason_code=final_authority_reasons[0],
                        )
                    except Exception as exc:
                        final_authority_reasons = (
                            *final_authority_reasons,
                            "CONTINUITY_PRE_SEND_TERMINALIZATION_FAILED:"
                            f"{type(exc).__name__}",
                        )
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=final_authority_reasons,
                    order={},
                    broker_validation={
                        **validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )
            if physical_store is not None and physical_projection is not None:
                if physical_projection.state is PhysicalCanaryState.REQUESTED:
                    physical_projection = physical_store.append_transition(
                        physical_projection.directive.canary_id,
                        PhysicalCanaryState.ENTRY_SELECTED,
                        capital_sleeve=physical_projection.directive.capital_sleeve,
                        evidence={
                            "proposal_sha256": sha256_json(proposal),
                            "decision_cycle_id": bundle.decision_cycle_id,
                        },
                    )
                if physical_projection.state is PhysicalCanaryState.ENTRY_SELECTED:
                    physical_projection = physical_store.append_transition(
                        physical_projection.directive.canary_id,
                        PhysicalCanaryState.ISSUED_PRE_SEND,
                        capital_sleeve=physical_projection.directive.capital_sleeve,
                        evidence={
                            "order_ref": order_ref,
                            "client_order_id": int(order.orderId),
                            "execution_client_id": self.execution_client_id,
                            "contract": canonical_contract_identity(contract),
                        },
                    )
            try:
                trade = ib.placeOrder(contract, order)
            except Exception:
                if (
                    physical_store is not None
                    and physical_projection is not None
                    and physical_projection.state
                    is PhysicalCanaryState.ISSUED_PRE_SEND
                ):
                    physical_store.append_transition(
                        physical_projection.directive.canary_id,
                        PhysicalCanaryState.UNCERTAIN,
                        capital_sleeve=physical_projection.directive.capital_sleeve,
                        evidence={"reason_code": "PLACE_ORDER_RESULT_UNCERTAIN"},
                    )
                raise
            ib.sleep(self.fill_wait_seconds)
            trade = self._reconcile_post_send_trade(
                ib,
                trade,
                submitted_contract=contract,
                order_ref=order_ref,
            )
            broker_identity_available = self._broker_bound_identity_available(trade)
            if broker_identity_available:
                if pending_binding is not None:
                    assert self.continuity_binding_service is not None
                    try:
                        self.continuity_binding_service.activate_broker_binding(
                            pending_binding,
                            canonical_open_order(trade),
                            plan_sha256=continuity_plan.sha256,
                        )
                    except ContinuityBindingError as exc:
                        return PaperExecutionResult(
                            success=False,
                            status="UNCERTAIN",
                            reason_codes=(
                                f"CONTINUITY_BROKER_BINDING_UNCERTAIN:{exc}",
                            ),
                            order={
                                "orderId": getattr(trade.order, "orderId", None),
                                "permId": getattr(trade.order, "permId", None),
                                "orderRef": order_ref,
                            },
                            broker_validation=validation.broker_evidence,
                        )
                else:
                    self._register_order(
                        order=trade.order,
                        contract=trade.contract,
                        order_ref=order_ref,
                        action=proposal.action.upper(),
                        quantity=proposal.quantity,
                        lifecycle_event="BROKER_BOUND",
                    )
                if (
                    physical_store is not None
                    and physical_projection is not None
                    and physical_projection.state
                    is PhysicalCanaryState.ISSUED_PRE_SEND
                ):
                    physical_projection = physical_store.append_transition(
                        physical_projection.directive.canary_id,
                        PhysicalCanaryState.BROKER_BOUND,
                        capital_sleeve=physical_projection.directive.capital_sleeve,
                        evidence={
                            "order_ref": order_ref,
                            "order_id": int(
                                getattr(trade.order, "orderId", 0) or 0
                            ),
                            "perm_id": int(
                                getattr(trade.order, "permId", 0) or 0
                            ),
                            "client_id": int(
                                getattr(trade.order, "clientId", 0) or 0
                            ),
                            "contract": canonical_contract_identity(
                                trade.contract
                            ),
                        },
                    )
            status = getattr(trade.orderStatus, "status", "UNKNOWN") or "UNKNOWN"
            payload = {
                "orderId": getattr(trade.order, "orderId", None),
                "permId": getattr(trade.order, "permId", None),
                "orderRef": order_ref,
                "status": status,
                "filled": getattr(trade.orderStatus, "filled", None),
                "remaining": getattr(trade.orderStatus, "remaining", None),
                "avgFillPrice": getattr(trade.orderStatus, "avgFillPrice", None),
                "fills": self._fills_payload(trade, fallback_order_ref=order_ref),
                "broker_trade_log": self._broker_trade_log(trade),
                "paper_only": True,
            }
            rejection_reasons = self._broker_rejection_reason_codes(trade)
            if not rejection_reasons and not broker_identity_available:
                return PaperExecutionResult(
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=("BROKER_IDENTITY_UNRESOLVED",),
                    order=payload,
                    broker_validation=validation.broker_evidence,
                )
            return PaperExecutionResult(
                success=not rejection_reasons,
                status=str(status),
                reason_codes=rejection_reasons,
                order=payload,
                broker_validation=validation.broker_evidence,
            )
        finally:
            self._disconnect_execution(ib)


    def execute_position_action(
        self,
        action: AutonomousPositionAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
    ) -> PaperExecutionResult:
        if not self.armed:
            raise AutonomousPaperExecutionNotArmed(
                "set IBKR_AUTONOMOUS_PAPER_ARMED=true only when the paper experiment is explicitly started"
            )
        authority_reasons = self._writer_authority_binding_reasons(bundle)
        if authority_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=authority_reasons,
                order={},
                broker_validation={},
            )
        safety_reasons = list(self._frozen_bundle_reasons(bundle))
        if safety_reasons:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=tuple(safety_reasons),
                order={},
                broker_validation={},
            )
        if self.database is None:
            return PaperExecutionResult(
                success=False,
                status="BLOCKED",
                reason_codes=("PERSISTENT_ORDER_REGISTRY_REQUIRED",),
                order={},
                broker_validation={},
            )

        from ib_insync import Order

        ib = self._connect_execution()
        try:
            fresh_reasons = self._fresh_safety_reasons("POSITION_MANAGEMENT")
            if fresh_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=fresh_reasons,
                    order={},
                    broker_validation={},
                )

            position = self.toolbox._resolve_open_position(ib, action)
            if position is None:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("POSITION_NOT_FOUND_BEFORE_VALIDATION",),
                    order={},
                    broker_validation={},
                )
            current_position = Decimal(str(position.position))
            required_action = "SELL" if current_position > 0 else "BUY"
            if action.action.upper() != required_action:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("POSITION_ACTION_WOULD_INCREASE_EXPOSURE_AFTER_RECHECK",),
                    order={},
                    broker_validation={"current_position": str(current_position)},
                )
            current_size = abs(current_position)
            if action.quantity > current_size:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("POSITION_ACTION_EXCEEDS_OPEN_SIZE_AFTER_RECHECK",),
                    order={},
                    broker_validation={"current_position": str(current_position)},
                )
            if decision == TraderDecision.CLOSE_POSITION and action.quantity != current_size:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("CLOSE_POSITION_SIZE_CHANGED_AFTER_VALIDATION",),
                    order={},
                    broker_validation={"current_position": str(current_position)},
                )
            if decision == TraderDecision.REDUCE_POSITION and action.quantity >= current_size:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("REDUCE_POSITION_SIZE_CHANGED_AFTER_VALIDATION",),
                    order={},
                    broker_validation={"current_position": str(current_position)},
                )

            try:
                execution_contract = resolve_position_execution_contract(
                    ib, position.contract
                )
            except PositionExecutionContractError as exc:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(exc.reason_code,),
                    order={},
                    broker_validation={"current_position": str(current_position)},
                )

            if str(getattr(execution_contract, "secType", "") or "").upper() == "CRYPTO":
                session_evidence = self.toolbox.live_contract_session_evidence(
                    ib, execution_contract
                )
                if session_evidence.get("tradable_now") is not True:
                    session = str(session_evidence.get("session") or "UNKNOWN").upper()
                    return PaperExecutionResult(
                        success=False,
                        status="BLOCKED",
                        reason_codes=(f"TRADE_CONTRACT_SESSION_{session}",),
                        order={},
                        broker_validation={
                            "current_position": str(current_position),
                            "trade_contract_session": session_evidence,
                        },
                    )

            live_quote = self.toolbox.live_contract_quote_evidence(
                ib, execution_contract
            )
            if not live_quote.get("success"):
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(
                        "TRADE_CONTRACT_MARKET_DATA_BLOCK",
                        str(live_quote.get("reason") or "UNKNOWN"),
                    ),
                    order={},
                    broker_validation={"trade_contract_market_data": live_quote},
                )

            # Perform one broker what-if after exact-contract market data and
            # immediately before the final position/control checks. A second
            # identical what-if can consume the writer's entire request budget.
            final_validation = self.toolbox.validate_position_action(
                action, bundle, decision, ib=ib
            )
            if not final_validation.passed:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=final_validation.reason_codes,
                    order={},
                    broker_validation={
                        **final_validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )

            # One final quantity snapshot after the final what-if.
            position = self.toolbox._resolve_open_position(ib, action)
            if position is None:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("POSITION_NOT_FOUND_BEFORE_SEND",),
                    order={},
                    broker_validation=final_validation.broker_evidence,
                )
            final_position = Decimal(str(position.position))
            final_required_action = "SELL" if final_position > 0 else "BUY"
            if action.action.upper() != final_required_action:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("POSITION_ACTION_WOULD_INCREASE_EXPOSURE_BEFORE_SEND",),
                    order={},
                    broker_validation=final_validation.broker_evidence,
                )
            final_size = abs(final_position)
            if action.quantity > final_size:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("POSITION_ACTION_EXCEEDS_OPEN_SIZE_BEFORE_SEND",),
                    order={},
                    broker_validation=final_validation.broker_evidence,
                )
            if decision == TraderDecision.CLOSE_POSITION and action.quantity != final_size:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=("CLOSE_POSITION_SIZE_CHANGED_BEFORE_SEND",),
                    order={},
                    broker_validation=final_validation.broker_evidence,
                )

            try:
                execution_contract = resolve_position_execution_contract(
                    ib, position.contract
                )
            except PositionExecutionContractError as exc:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=(exc.reason_code,),
                    order={},
                    broker_validation={
                        **final_validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )

            operator_reasons = self._operator_control_reasons()
            if operator_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=operator_reasons,
                    order={},
                    broker_validation={
                        **final_validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )

            order_ref = f"codex-ibkr-paper-30d-p-{bundle.decision_cycle_id[-12:]}"
            order = Order(
                action=action.action.upper(),
                orderType=action.order_type.upper(),
                totalQuantity=float(action.quantity),
                tif=effective_broker_time_in_force(
                    sec_type=action.sec_type,
                    order_type=action.order_type,
                    requested=action.time_in_force,
                ).value,
                transmit=True,
                whatIf=False,
                orderRef=order_ref,
                account=self._execution_account(ib),
            )
            if action.limit_price is not None:
                order.lmtPrice = float(action.limit_price)
            if action.good_till_date_utc is not None:
                order.goodTillDate = action.good_till_date_utc.astimezone(timezone.utc).strftime("%Y%m%d %H:%M:%S UTC")
            if not int(getattr(order, "orderId", 0) or 0):
                order.orderId = int(ib.client.getReqId())
            self._register_order(
                order=order,
                contract=execution_contract,
                order_ref=order_ref,
                action=action.action.upper(),
                quantity=action.quantity,
                lifecycle_event="ISSUED_PRE_SEND",
            )
            operator_reasons = self._operator_control_reasons()
            if operator_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=operator_reasons,
                    order={},
                    broker_validation={
                        **final_validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )
            final_authority_reasons = self._final_write_authority_reasons(
                {
                    "canonical_contract": self._authority_contract(
                        execution_contract, bundle
                    ),
                    "trade_contract_market_data": live_quote,
                    "order_ref": order_ref,
                    "action": action.action.upper(),
                    "quantity": str(action.quantity),
                }
            )
            if final_authority_reasons:
                return PaperExecutionResult(
                    success=False,
                    status="BLOCKED",
                    reason_codes=final_authority_reasons,
                    order={},
                    broker_validation={
                        **final_validation.broker_evidence,
                        "trade_contract_market_data": live_quote,
                    },
                )
            trade = ib.placeOrder(execution_contract, order)
            ib.sleep(self.fill_wait_seconds)
            trade = self._reconcile_post_send_trade(
                ib,
                trade,
                submitted_contract=execution_contract,
                order_ref=order_ref,
            )
            broker_identity_available = self._broker_bound_identity_available(trade)
            if broker_identity_available:
                self._register_order(
                    order=trade.order,
                    contract=trade.contract,
                    order_ref=order_ref,
                    action=action.action.upper(),
                    quantity=action.quantity,
                    lifecycle_event="BROKER_BOUND",
                )
            status = getattr(trade.orderStatus, "status", "UNKNOWN") or "UNKNOWN"
            payload = {
                "orderId": getattr(trade.order, "orderId", None),
                "permId": getattr(trade.order, "permId", None),
                "orderRef": order_ref,
                "status": status,
                "filled": getattr(trade.orderStatus, "filled", None),
                "remaining": getattr(trade.orderStatus, "remaining", None),
                "avgFillPrice": getattr(trade.orderStatus, "avgFillPrice", None),
                "fills": self._fills_payload(trade, fallback_order_ref=order_ref),
                "broker_trade_log": self._broker_trade_log(trade),
                "paper_only": True,
                "position_management": decision.value,
            }
            rejection_reasons = self._broker_rejection_reason_codes(trade)
            if not rejection_reasons and not broker_identity_available:
                return PaperExecutionResult(
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=("BROKER_IDENTITY_UNRESOLVED",),
                    order=payload,
                    broker_validation=final_validation.broker_evidence,
                )
            if not rejection_reasons and str(status).upper().replace(" ", "") in {
                "PENDINGSUBMIT",
                "APIPENDING",
            }:
                return PaperExecutionResult(
                    success=False,
                    status="UNCERTAIN",
                    reason_codes=(
                        "POSITION_ACTION_PENDING_BROKER_ACKNOWLEDGEMENT",
                    ),
                    order=payload,
                    broker_validation=final_validation.broker_evidence,
                )
            return PaperExecutionResult(
                success=not rejection_reasons,
                status=str(status),
                reason_codes=rejection_reasons,
                order=payload,
                broker_validation=final_validation.broker_evidence,
            )
        finally:
            self._disconnect_execution(ib)


class AutonomousPaperExecutor(WriterOwnedModelExecutionMechanics):
    """Explicit non-production adapter that owns a direct PAPER connection."""

    def _connect_execution(self):
        if self._writer_owned_broker is not None:
            return super()._connect_execution()
        return self.toolbox._connect(client_id=self.execution_client_id)

    def _disconnect_execution(self, ib: Any) -> None:
        if self._writer_owned_broker is not None:
            super()._disconnect_execution(ib)
            return
        ib.disconnect()
