from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from typing import Any, Callable, Mapping

from .autonomous_research import (
    EconomicDecisionAccountability,
    PAPER_SELECTION_POLICY,
    ResearchRequest,
    ResearchTool,
)
from .canonical import sha256_json
from .continuity_store import ContinuityStore
from .contract_ownership import ContractOwnershipStore
from .multi_universe_models import (
    CapitalSleeve,
    REGULAR_DAY1_PRODUCT_FAMILY,
    TransitionPhase,
    continuous_new_entries_allowed,
    regular_new_entries_allowed,
)
from .multi_universe_transition import (
    MultiUniverseTransitionError,
    current_cash_classifications,
)
from .experiment_control import ExperimentClock, ExperimentClockStore, KillSwitchStore
from .experiment_epoch import ExperimentEpochStore
from .experiment_ledger import AutonomousExperimentLedger
from .ibkr_research_tools import IBKRResearchToolbox
from .open_order_management import (
    EXECUTION_CLIENT_ID,
    EXPERIMENT_ORDER_PREFIX,
    V2_OWNERSHIP_ANCHOR_KEYS,
    append_order_registry_event,
)
from .persistence import Database
from .physical_canary import PhysicalCanaryState, PhysicalCanaryStore
from .market_data import DecisionClass
from .repositories import utc_now
from .product_capability import ProductFamilyCertificationStore
from .runtime_integrity import RuntimeMarketDataGate
from .sleeve_ledger import SleeveLedgerError, SleeveLedgerStore, authoritative_sleeve_equity
from .execution_economics import execution_break_even_economics
from .economic_feedback import canonical_method_identity
from .measurement_segment import measurement_segment_report
from .sleeve_reconciliation import SleeveReconciler
from .successor_clock import clock_for_epoch
from .successor_epoch import (
    SuccessorEpochError,
    current_epoch_authority_bindings,
)
from .trader_invocation import TraderInputBundle
from .types import new_uuid7


class AutonomousStateBuildError(RuntimeError):
    pass


class TransientBrokerStateBuildError(AutonomousStateBuildError):
    pass


PROCESS_OBSERVATION_CYCLE_LIMIT = 20
INSTRUMENT_COVERAGE_MIN_CYCLES = 10
PROVIDER_STATE_CONTEXT_LIMIT = 5
# Ledger bookkeeping fields that are not equity components: model fills settle
# realized results and commissions in cash, so exposing these as P&L misleads.
_NON_AUTHORITATIVE_SLEEVE_ACCOUNTING_FIELDS = frozenset(
    {"realized_pnl_usd", "unrealized_pnl_usd", "fees_usd", "fees_deductible_usd"}
)


def _commission_adjusted_cash_matches(
    *,
    actual: Decimal,
    expected: Decimal,
    commission: Decimal,
    quantum: Decimal,
) -> bool:
    """Compare broker cash without depending on ambient Decimal precision."""

    values = (actual, expected, commission, quantum)
    if not all(value.is_finite() for value in values) or quantum <= 0:
        return False
    fractional_places = max(0, -quantum.as_tuple().exponent)
    integer_places = max(1, *(value.adjusted() + 1 for value in values))
    coefficient_places = max(len(value.as_tuple().digits) for value in values)
    with localcontext() as context:
        context.prec = max(
            context.prec,
            integer_places + fractional_places + 4,
            coefficient_places + 4,
        )
        return (expected - commission).quantize(quantum) == actual.quantize(
            quantum
        )


def _trusted_commission_from_outcome(
    fill: Mapping[str, Any],
    authority: Mapping[str, Any],
    result: Mapping[str, Any],
) -> Decimal | None:
    """Return a what-if commission only for an exactly bound accepted action."""

    execution_key = str(authority.get("execution_key") or "")
    parts = execution_key.split(":")
    if (
        len(parts) != 5
        or parts[0] != "model"
        or authority.get("event_type") != "EXECUTION_AUTHORITY_RESERVED"
        or authority.get("order_ref") != fill.get("orderRef")
        or result.get("accepted") is not True
        or result.get("validation") != "PASS"
        or result.get("invocation_id") != parts[2]
    ):
        return None
    if parts[3] == "NEW_TRADE":
        proposal = result.get("proposal")
        validation = result.get("broker_validation")
        evidence = (
            validation.get("what_if") if isinstance(validation, dict) else None
        )
        if (
            authority.get("operation") != "NEW_TRADE"
            or result.get("decision") != "PROPOSE_TRADE"
            or not isinstance(proposal, dict)
            or not isinstance(evidence, dict)
            or sha256_json(proposal) != parts[4]
        ):
            return None
        contract = fill.get("contract") or {}
        evidence_contract = evidence.get("contract") or {}
        try:
            fill_quantity = Decimal(str(fill.get("quantity") or ""))
            proposal_quantity = Decimal(str(proposal.get("quantity") or ""))
            commission = Decimal(str(evidence.get("commission") or ""))
        except (ValueError, ArithmeticError):
            return None
        if (
            proposal.get("capital_sleeve") != authority.get("capital_sleeve")
            or str(proposal.get("action") or "").upper()
            != str(fill.get("side") or "").upper()
            or int(evidence_contract.get("conId") or 0)
            != int(contract.get("conId") or fill.get("contract_id") or 0)
            or str(evidence_contract.get("currency") or "").upper() != "USD"
            or evidence.get("success") is not True
            or evidence.get("whatIf") is not True
            or not all(
                value.is_finite() and value > 0
                for value in (fill_quantity, proposal_quantity, commission)
            )
            or fill_quantity != proposal_quantity
        ):
            return None
        return commission
    if (
        parts[3] != "POSITION_ACTION"
        or authority.get("operation") != "POSITION_ACTION"
        or result.get("decision") not in {"CLOSE_POSITION", "REDUCE_POSITION"}
    ):
        return None
    action = result.get("position_action")
    evidence = result.get("broker_validation")
    if not isinstance(action, dict) or not isinstance(evidence, dict):
        return None
    if sha256_json(action) != parts[4]:
        return None
    contract = fill.get("contract") or {}
    evidence_contract = evidence.get("contract") or {}
    try:
        fill_quantity = Decimal(str(fill.get("quantity") or ""))
        action_quantity = Decimal(str(action.get("quantity") or ""))
        requested_quantity = Decimal(str(evidence.get("requested_quantity") or ""))
        commission = Decimal(str(evidence.get("commission") or ""))
    except (ValueError, ArithmeticError):
        return None
    if (
        action.get("capital_sleeve") != authority.get("capital_sleeve")
        or str(action.get("action") or "").upper()
        != str(fill.get("side") or "").upper()
        or int(action.get("contract_id") or 0)
        != int(contract.get("conId") or fill.get("contract_id") or 0)
        or int(evidence_contract.get("conId") or 0)
        != int(action.get("contract_id") or 0)
        or str(evidence_contract.get("currency") or "").upper() != "USD"
        or evidence.get("success") is not True
        or evidence.get("whatIf") is not True
        or not all(
            value.is_finite() and value > 0
            for value in (
                fill_quantity,
                action_quantity,
                requested_quantity,
                commission,
            )
        )
        or fill_quantity != action_quantity
        or requested_quantity != action_quantity
    ):
        return None
    return commission


def _resolved_market_session_state(
    requested_state: str, session_evidence: Mapping[str, Any]
) -> str:
    requested = str(requested_state or "UNKNOWN").upper()
    if requested != "UNKNOWN":
        return requested
    authenticated = str(session_evidence.get("session") or "UNKNOWN").upper()
    if authenticated in {
        "REGULAR",
        "PREMARKET",
        "AFTER_HOURS",
        "CLOSED",
    }:
        return authenticated
    return "UNKNOWN"


def _effective_market_data_snapshot(
    frozen_regular_gate: Mapping[str, Any],
    multi_sleeve_portfolio: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Project the model-visible gate without weakening sleeve authority."""

    result = dict(frozen_regular_gate)
    if not multi_sleeve_portfolio:
        return result
    entry = multi_sleeve_portfolio.get("entry_eligibility") or {}
    management = multi_sleeve_portfolio.get("management_eligibility") or {}
    action_available = any(
        isinstance(item, Mapping) and item.get("status") == "PASS"
        for item in (*entry.values(), *management.values())
    )
    result["regular_market_gate"] = dict(frozen_regular_gate)
    result["sleeve_gate_status"] = {
        str(sleeve): dict(status)
        for sleeve, status in entry.items()
        if isinstance(status, Mapping)
    }
    result["effective_gate_basis"] = "V4_SLEEVE_ELIGIBILITY_OR_MANAGEMENT"
    if action_available:
        result["gate_status"] = "PASS"
        result["reason_codes"] = []
    return result


class AutonomousStateBuilder:
    """Build a fresh decision bundle from isolated experiment state + IBKR.

    No predefined candidate universe is injected. The bundle contains only the
    current isolated portfolio, broker feasibility context and experiment clock.
    Opportunity discovery remains entirely model-directed.
    """

    def __init__(
        self,
        db: Database,
        toolbox: IBKRResearchToolbox,
        *,
        allocation: Decimal = Decimal("500.00"),
        experiment_start_utc: datetime | None,
        experiment_clock: ExperimentClock | None = None,
        duration_days: int = 30,
        kill_switch_state: str | None = None,
        runtime_market_gate: RuntimeMarketDataGate | None = None,
        sleeve_ledger_store: SleeveLedgerStore | None = None,
        contract_ownership_store: ContractOwnershipStore | None = None,
        product_certification_store: ProductFamilyCertificationStore | None = None,
        session_evidence_reader: Callable[[], dict[str, Any] | None] | None = None,
    ) -> None:
        if experiment_start_utc is not None and (
            experiment_start_utc.tzinfo is None
            or experiment_start_utc.utcoffset() is None
        ):
            raise ValueError("experiment_start_utc must be timezone-aware")
        if duration_days <= 0:
            raise ValueError("duration_days must be positive")
        self.db = db
        self.toolbox = toolbox
        self.ledger = AutonomousExperimentLedger(db, allocation=allocation)
        if experiment_clock is None:
            self.experiment_clock = ExperimentClockStore(db).initialize_or_load(
                requested_start_utc=experiment_start_utc,
                duration_days=duration_days,
                initial_allocation=allocation,
            )
        else:
            if (
                experiment_clock.epoch_id is None
                or experiment_start_utc != experiment_clock.start_utc
                or experiment_clock.duration_days != duration_days
                or experiment_clock.initial_allocation != allocation
                or clock_for_epoch(db, experiment_clock.epoch_id).event_sha256
                != experiment_clock.event_sha256
            ):
                raise AutonomousStateBuildError("SUCCESSOR_CLOCK_BINDING_MISMATCH")
            self.experiment_clock = experiment_clock
        self.epoch_store = ExperimentEpochStore(db)
        self.kill_switch_store = KillSwitchStore(db)
        if (
            kill_switch_state is not None
            and kill_switch_state != self.kill_switch_store.current()
        ):
            raise AutonomousStateBuildError("KILL_SWITCH_OVERRIDE_FORBIDDEN")
        expected_hash = getattr(toolbox, "expected_account_hash", None)
        self.runtime_market_gate = runtime_market_gate or (
            RuntimeMarketDataGate(expected_account_hash=expected_hash)
            if expected_hash
            else None
        )
        stores = (
            sleeve_ledger_store,
            contract_ownership_store,
            product_certification_store,
        )
        if any(store is not None for store in stores) and not all(
            store is not None for store in stores
        ):
            raise ValueError("V4 state dependencies must be supplied together")
        self.sleeve_ledger_store = sleeve_ledger_store
        self.contract_ownership_store = contract_ownership_store
        self.product_certification_store = product_certification_store
        self.session_evidence_reader = session_evidence_reader
        self._latest_executions: list[dict[str, Any]] = []

    def _tool(
        self, tool: ResearchTool, arguments: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        request = ResearchRequest(
            request_id=f"state-{new_uuid7()}",
            tool=tool,
            arguments=arguments or {},
            purpose="Build fresh autonomous experiment state",
        )
        result = self.toolbox.execute(request, self._minimal_placeholder_bundle())
        if not result.success:
            message = f"{tool.value}_FAILED:{result.error}"
            error_type = str(result.error or "").partition(":")[0]
            if error_type in {
                "TimeoutError",
                "ConnectionError",
                "ConnectionAbortedError",
                "ConnectionRefusedError",
                "ConnectionResetError",
                "BrokenPipeError",
                "OSError",
            }:
                raise TransientBrokerStateBuildError(message)
            raise AutonomousStateBuildError(message)
        return result.data

    def _minimal_placeholder_bundle(self) -> TraderInputBundle:
        now = utc_now()
        return TraderInputBundle(
            decision_cycle_id=f"state-placeholder-{new_uuid7()}",
            utc_timestamp=now,
            market_session_state="UNKNOWN",
            reconciliation_receipt={"status": "PREFLIGHT"},
            experiment_subledger_snapshot={"equity": "0.01"},
            broker_account_snapshot={},
            positions_snapshot=[],
            open_orders_snapshot=[],
            risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
            kill_switch_state="KILL_SWITCH_TRIGGERED",
            market_data_snapshot={
                "gate_status": "BLOCK",
                "scope": "state_builder_placeholder",
                "reason_codes": ["PLACEHOLDER_BUNDLE_FAIL_CLOSED"],
            },
            candidate_screen_results=[],
            relevant_previous_immutable_decisions=[],
            process_policy_version="AUTONOMOUS_RESEARCH_V1",
            execution_realism_version="PAPER_V1",
            benchmark_state={},
            experiment_clock={"expired": True, "remaining_seconds": 0},
            continuity_context={
                "status": "NOT_INSTALLED",
                "authority_contract_required": False,
            },
        )

    def _registered_fill(self, fill: dict[str, Any]) -> bool:
        order_ref = str(fill.get("orderRef") or "")
        if not order_ref.startswith(f"{EXPERIMENT_ORDER_PREFIX}-"):
            return False
        try:
            order_id = int(fill.get("orderId") or 0)
            perm_id = int(fill.get("permId") or 0)
            client_id = int(fill.get("clientId") or 0)
            contract_id = int((fill.get("contract") or {}).get("conId") or 0)
        except (TypeError, ValueError):
            return False
        side = str(fill.get("side") or "").upper()
        if (
            order_id <= 0
            or client_id != EXECUTION_CLIENT_ID
            or contract_id <= 0
            or side not in {"BUY", "SELL"}
        ):
            return False
        rows = self.db.execute(
            "SELECT client_order_id,perm_id,ibkr_order_id,contract_id,action,"
            "quantity,payload_json,payload_sha256 "
            "FROM experiment_order_registry "
            "WHERE order_ref=? ORDER BY sequence DESC",
            (order_ref,),
        ).fetchall()
        anchors: list[tuple[Any, dict[str, Any]]] = []
        for row in rows:
            try:
                payload = json.loads(row[6] or "{}")
            except (TypeError, ValueError):
                continue
            if not isinstance(payload, dict) or payload.get("schema") not in {
                "EXPERIMENT_ORDER_REGISTRY_V2",
                "EXPERIMENT_ORDER_REGISTRY_V3",
            }:
                continue
            if payload.get("lifecycle_event") not in {
                "ISSUED_PRE_SEND",
                "BROKER_BOUND",
                "BROKER_IDENTITY_BOUND",
            }:
                continue
            required_keys = set(V2_OWNERSHIP_ANCHOR_KEYS)
            if payload.get("schema") == "EXPERIMENT_ORDER_REGISTRY_V3":
                required_keys.add("contract")
            if not required_keys.issubset(payload) or sha256_json(payload) != str(
                row[7] or ""
            ):
                return False
            try:
                coherent = (
                    str(payload.get("order_ref") or "") == order_ref
                    and int(payload.get("client_order_id") or 0) == int(row[0] or 0)
                    and int(payload.get("perm_id") or 0) == int(row[1] or 0)
                    and int(payload.get("ibkr_order_id") or 0) == int(row[2] or 0)
                    and int(payload.get("contract_id") or 0) == int(row[3] or 0)
                    and str(payload.get("action") or "").upper()
                    == str(row[4] or "").upper()
                    and Decimal(str(payload.get("quantity") or 0))
                    == Decimal(str(row[5] or 0))
                    and (
                        payload.get("schema") != "EXPERIMENT_ORDER_REGISTRY_V3"
                        or int((payload.get("contract") or {}).get("conId") or 0)
                        == int(payload.get("contract_id") or 0)
                    )
                )
            except (TypeError, ValueError):
                return False
            if not coherent:
                return False
            anchors.append((row, payload))

        if not anchors:
            return False
        source_anchor_hashes = [
            str(row[7] or "")
            for row, payload in reversed(anchors)
            if payload.get("lifecycle_event") != "BROKER_IDENTITY_BOUND"
        ]
        if any(
            payload.get("source_anchor_sha256") != source_anchor_hashes
            for _, payload in anchors
            if payload.get("lifecycle_event") == "BROKER_IDENTITY_BOUND"
        ):
            return False
        if any(
            int(row[0] or 0) != order_id
            or int(row[2] or 0) != order_id
            or int(payload.get("execution_client_id") or 0) != EXECUTION_CLIENT_ID
            or not str(payload.get("account") or "")
            for row, payload in anchors
        ):
            return False
        positive_perm_ids = {int(row[1]) for row, _ in anchors if int(row[1] or 0) > 0}
        if positive_perm_ids and positive_perm_ids != {perm_id}:
            return False
        try:
            issued_quantities = {Decimal(str(row[5] or 0)) for row, _ in anchors}
            fill_quantity = Decimal(
                str(fill.get("quantity") or fill.get("shares") or 0)
            )
            cumulative_quantity = Decimal(str(fill.get("cumQty") or fill_quantity))
        except (TypeError, ValueError):
            return False
        if (
            len(issued_quantities) != 1
            or not all(value.is_finite() and value > 0 for value in issued_quantities)
            or not fill_quantity.is_finite()
            or fill_quantity <= 0
            or not cumulative_quantity.is_finite()
            or cumulative_quantity < fill_quantity
        ):
            return False

        v3_contracts = [
            payload.get("contract")
            for _, payload in anchors
            if payload.get("schema") == "EXPERIMENT_ORDER_REGISTRY_V3"
        ]
        bag_contracts = [
            contract
            for contract in v3_contracts
            if isinstance(contract, dict)
            and str(contract.get("secType") or "").upper() == "BAG"
        ]
        if bag_contracts:
            if len(bag_contracts) != len(v3_contracts):
                return False
            positive_parent_ids = {
                int(contract.get("conId") or 0)
                for contract in bag_contracts
                if int(contract.get("conId") or 0) > 0
            }
            if len(positive_parent_ids) != 1:
                return False
            canonical_legs = bag_contracts[-1].get("comboLegs")
            if not isinstance(canonical_legs, list) or not canonical_legs:
                return False
            if any(
                contract.get("comboLegs") != canonical_legs
                for contract in bag_contracts
            ):
                return False
            expected_accounts = {
                str(payload.get("account") or "") for _, payload in anchors
            }
            if expected_accounts != {str(fill.get("account") or "")}:
                return False
            parent_actions = {str(row[4]).upper() for row, _ in anchors}
            if len(parent_actions) != 1 or not parent_actions <= {"BUY", "SELL"}:
                return False
            leg_side = side if parent_actions == {"BUY"} else {"BUY": "SELL", "SELL": "BUY"}[side]
            matching_legs = [
                leg
                for leg in canonical_legs
                if int(leg.get("conId") or 0) == contract_id
                and str(leg.get("action") or "").upper() == leg_side
            ]
            if len(matching_legs) != 1:
                return False
            try:
                ratio = Decimal(str(matching_legs[0].get("ratio") or 0))
            except (TypeError, ValueError):
                return False
            maximum_leg_quantity = next(iter(issued_quantities)) * ratio
            return (
                ratio.is_finite()
                and ratio > 0
                and fill_quantity <= maximum_leg_quantity
                and cumulative_quantity <= maximum_leg_quantity
            )

        issued_quantity = next(iter(issued_quantities))
        return (
            all(int(row[3] or 0) == contract_id for row, _ in anchors)
            and all(str(row[4] or "").upper() == side for row, _ in anchors)
            and fill_quantity <= issued_quantity
            and cumulative_quantity <= issued_quantity
        )

    def _covered_bag_summaries(self, rows: list[dict[str, Any]]) -> set[str]:
        """Remove a BAG aggregate only when its registered option executions explain it."""
        covered = set()
        parent_refs = {f.get("orderRef") for f in rows if (f.get("contract") or {}).get("secType") == "BAG"}
        for ref in parent_refs:
            if not str(ref or "").startswith(f"{EXPERIMENT_ORDER_PREFIX}-"):
                continue
            group = [f for f in rows if f.get("orderRef") == ref]
            bound = self.db.execute(
                "SELECT payload_json,payload_sha256 FROM experiment_order_registry "
                "WHERE order_ref=? ORDER BY sequence DESC", (ref,)
            ).fetchall()
            anchors = []
            for raw, digest in bound:
                try:
                    payload = json.loads(raw)
                except (TypeError, ValueError):
                    break
                if not isinstance(payload, dict) or sha256_json(payload) != digest:
                    break
                anchors.append(payload)
            if len(anchors) != len(bound):
                continue
            anchor = next((a for a in anchors if a.get("lifecycle_event") == "BROKER_BOUND"
                           and (a.get("contract") or {}).get("secType") == "BAG"), None)
            if anchor is None:
                continue
            parents = [f for f in group if f["contract"].get("secType") == "BAG"]
            children = [f for f in group if f not in parents]
            ids = {f.get("execution_id_hash") for f in group}
            if not all(ids) or len(ids) != len(group) or not children:
                continue
            if not all(self._registered_fill(f) for f in children):
                continue
            if not all(
                f.get("permId") == anchor["perm_id"] > 0
                and f.get("orderId") == anchor["ibkr_order_id"]
                and f.get("clientId") == anchor["execution_client_id"]
                and f.get("account") == anchor["account"] and f.get("side") == anchor["action"]
                and f["contract"].get("conId") == anchor["contract_id"] > 0
                for f in parents
            ):
                continue
            qty = sum(Decimal(str(f["quantity"])) for f in parents)
            if not (0 < qty <= Decimal(str(anchor["quantity"]))):
                continue
            observed = {}
            for f in children:
                key = f["contract"]["conId"]
                observed[key] = observed.get(key, Decimal(0)) + Decimal(str(f["quantity"]))
            expected = {leg["conId"]: qty * Decimal(str(leg["ratio"])) for leg in anchor["contract"]["comboLegs"]}
            if expected != observed:
                continue
            parent_fee = sum(Decimal(str(f.get("commission") or 0)) for f in parents)
            if parent_fee and (any(f.get("commission") in (None, "") for f in children)
                               or parent_fee != sum(Decimal(str(f["commission"])) for f in children)):
                continue
            covered.update(f["execution_id_hash"] for f in parents)
        return covered

    def _sync_executions(self) -> list[str]:
        executions = self._tool(ResearchTool.EXECUTIONS)
        rows = list(executions.get("executions", []) or [])
        summaries = self._covered_bag_summaries(rows)
        if summaries:
            self.ledger.classify_bag_summaries(summaries)
        self._latest_executions = [f for f in rows if f.get("execution_id_hash") not in summaries]
        reasons: list[str] = []
        for fill in self._latest_executions:
            order_ref = str(fill.get("orderRef") or "")
            if not order_ref.startswith("codex-ibkr-paper-30d-"):
                continue
            if getattr(self, "sleeve_ledger_store", None) is not None:
                from .canary_broker_accounting import CanaryBrokerAccounting

                if CanaryBrokerAccounting.recognizes_fill(self.db, fill):
                    continue
            if not self._registered_fill(fill):
                reasons.append(
                    f"UNREGISTERED_EXPERIMENT_FILL:{int(fill.get('orderId') or 0)}"
                )
                continue
            try:
                self._backfill_late_broker_identity(fill)
            except (TypeError, ValueError, json.JSONDecodeError):
                reasons.append(
                    f"BROKER_IDENTITY_BACKFILL_FAILED:{int(fill.get('orderId') or 0)}"
                )
                continue
            self.ledger.record_fill(fill)
        if getattr(self, "contract_ownership_store", None) is not None:
            reasons.extend(self._import_durable_sleeve_fills())
        return reasons

    def _backfill_late_broker_identity(self, fill: dict[str, Any]) -> bool:
        order_ref = str(fill.get("orderRef") or "")
        perm_id = int(fill.get("permId") or 0)
        if not order_ref or perm_id <= 0:
            raise ValueError("late broker identity is incomplete")
        with self.db.transaction():
            rows = self.db.execute(
                "SELECT perm_id,payload_json,payload_sha256 "
                "FROM experiment_order_registry WHERE order_ref=? "
                "ORDER BY sequence DESC",
                (order_ref,),
            ).fetchall()
            if any(int(row[0] or 0) == perm_id for row in rows):
                return False
            if any(int(row[0] or 0) > 0 for row in rows):
                raise ValueError("conflicting broker identity")
            if not rows:
                raise ValueError("order registry anchor is missing")
            source = json.loads(str(rows[0][1]))
            if not isinstance(source, dict) or sha256_json(source) != str(rows[0][2]):
                raise ValueError("order registry anchor is invalid")
            source["lifecycle_event"] = "BROKER_BOUND"
            source["perm_id"] = perm_id
            source["created_at_utc"] = utc_now()
            source["identity_recovery"] = "BROKER_EXECUTION_OBSERVED"
            append_order_registry_event(self.db, source)
        return True

    def _import_durable_sleeve_fills(self) -> list[str]:
        """Recover authority-bound fills after broker execution history expires."""

        if (
            self.sleeve_ledger_store is None
            or getattr(self, "contract_ownership_store", None) is None
        ):
            return []
        from .sleeve_execution_authority import SleeveAuthorityReservationStore

        reservations = [
            event
            for event in SleeveAuthorityReservationStore(self.db)._events()
            if event.get("event_type") == "EXECUTION_AUTHORITY_RESERVED"
        ]
        ownership = self.contract_ownership_store.projection()
        records = (*ownership.active_contracts, *ownership.released_contracts)
        by_con_id: dict[int, list[Any]] = {}
        for record in records:
            by_con_id.setdefault(int(record.contract.con_id), []).append(record)

        reasons: list[str] = []
        for event in self.ledger.canonical_fill_events():
            order_ref = str(event.get("orderRef") or "")
            matching_authority = [
                item for item in reservations if item.get("order_ref") == order_ref
            ]
            # Pre-V4 carry-forward fills and technical canaries do not have model
            # sleeve authority and must not be posted a second time.
            if not matching_authority:
                continue
            contract_id = int(event.get("contract_id") or 0)
            authority_contracts = {
                str(item.get("contract_identity_sha256") or "")
                for item in matching_authority
            }
            authority_sleeves = {
                str(item.get("capital_sleeve") or "")
                for item in matching_authority
            }
            if len(authority_contracts) != 1 or len(authority_sleeves) != 1:
                reasons.append(f"MODEL_FILL_AUTHORITY_AMBIGUOUS:{contract_id}")
                continue
            authority_contract = next(iter(authority_contracts))
            authority_sleeve = next(iter(authority_sleeves))
            # The entry authority binds the whole BAG. Only its own reserved
            # ownership group can attribute a broker leg execution to this sleeve.
            authority_groups = {f"order:{order_ref}"} | {
                f"execution:{item['execution_key']}" for item in matching_authority if item.get("execution_key")
            }
            bound_groups = {
                (owner.group_id, owner.group_sha256)
                for owner in records
                if owner.contract_identity_sha256 == authority_contract
                and owner.sleeve.value == authority_sleeve
                and owner.contract.security_type == "BAG"
                and owner.group_sha256
                and owner.group_id in authority_groups
                and contract_id in {leg.con_id for leg in owner.contract.bag_legs}
            }
            candidates = [
                item for item in by_con_id.get(contract_id, [])
                if item.sleeve.value == authority_sleeve and (
                    item.contract_identity_sha256 == authority_contract
                    or (item.group_id, item.group_sha256) in bound_groups
                )
            ]
            identities = {
                (item.contract_identity_sha256, item.sleeve.value)
                for item in candidates
            }
            if len(identities) != 1:
                reasons.append(f"MODEL_FILL_OWNERSHIP_AMBIGUOUS:{contract_id}")
                continue
            contract_sha, sleeve_value = next(iter(identities))
            sleeve = CapitalSleeve(sleeve_value)
            owner = next(
                item
                for item in candidates
                if item.contract_identity_sha256 == contract_sha
                and item.sleeve is sleeve
            )
            if owner.contract.currency != "USD":
                reasons.append(f"MODEL_FILL_CURRENCY_UNSUPPORTED:{contract_id}")
                continue
            registry_row = self.db.execute(
                "SELECT payload_json FROM experiment_order_registry "
                "WHERE order_ref=? ORDER BY sequence DESC LIMIT 1",
                (order_ref,),
            ).fetchone()
            try:
                registry_payload = json.loads(str(registry_row[0]))
            except (TypeError, ValueError, json.JSONDecodeError):
                reasons.append(f"MODEL_FILL_REGISTRY_INVALID:{contract_id}")
                continue
            fill = {
                "execution_id_sha256": str(event.get("execution_id_hash") or ""),
                "execution_id_hash": str(event.get("execution_id_hash") or ""),
                "orderRef": order_ref,
                "orderId": int(event.get("orderId") or 0),
                "permId": int(event.get("permId") or 0),
                "clientId": int(event.get("clientId") or 0),
                "account": str(registry_payload.get("account") or ""),
                "side": str(event.get("side") or "").upper(),
                "quantity": str(event.get("quantity") or ""),
                "cumQty": str(event.get("quantity") or ""),
                "price": str(event.get("price") or ""),
                # Effective fees are a reporting projection. The immutable
                # imported fill must retain the original broker-fill bytes.
                "commission": str(event.get("original_commission", event.get("commission")) or "0"),
                "contract": {
                    "conId": contract_id,
                    "symbol": str(event.get("symbol") or ""),
                    "secType": str(event.get("sec_type") or ""),
                    "multiplier": str(event.get("multiplier") or "1"),
                },
            }
            if not self._registered_fill(fill):
                reasons.append(f"UNREGISTERED_DURABLE_EXPERIMENT_FILL:{contract_id}")
                continue
            authority_hashes = sorted(
                str(item.get("event_sha256") or "") for item in matching_authority
            )
            try:
                with self.db.transaction():
                    self.sleeve_ledger_store.import_model_fill_in_transaction(
                        sleeve,
                        {
                            "execution_id_sha256": fill["execution_id_sha256"],
                            "order_ref": order_ref,
                            "contract_identity_sha256": contract_sha,
                            "action": fill["side"],
                            "quantity": fill["quantity"],
                            "price": fill["price"],
                            "multiplier": fill["contract"]["multiplier"],
                            "commission_usd": fill["commission"],
                            "authority_event_sha256": authority_hashes,
                        },
                    )
                    effective_fee = Decimal(str(event.get("commission") or "0"))
                    original_fee = Decimal(fill["commission"])
                    if event.get("commission_status") == "KNOWN" and (
                        original_fee == 0 or effective_fee != original_fee
                    ):
                        # A confirmed zero also needs a durable known-cost
                        # marker. Provenance is the verified broker event's
                        # payload hash, never an inferred cash discrepancy.
                        self.sleeve_ledger_store.adjust_model_fill_commission_in_transaction(
                            sleeve,
                            execution_id_sha256=fill["execution_id_sha256"],
                            effective_commission_usd=effective_fee,
                            evidence_sha256=str(event["commission_evidence_sha256"]),
                        )
            except SleeveLedgerError as exc:
                reasons.append(f"MODEL_FILL_IMPORT_FAILED:{contract_id}:{exc}")
        return reasons

    def _reconciliation_executions(
        self, contract_hash: Callable[[dict[str, Any]], str]
    ) -> list[dict[str, Any]]:
        executions_by_id: dict[str, dict[str, Any]] = {}
        for raw in self._latest_executions:
            if not str(raw.get("orderRef") or "").startswith(
                f"{EXPERIMENT_ORDER_PREFIX}-"
            ):
                continue
            commission = raw.get("commission")
            if commission in {None, ""}:
                execution_hash = str(raw.get("execution_id_hash") or "")
                effective = self.ledger._effective_commission_for_execution(
                    execution_hash
                )
                if effective is not None and effective > 0:
                    commission = str(effective)
            execution_id = str(raw.get("execution_id_hash") or "")
            executions_by_id[execution_id] = {
                "contract_identity_sha256": contract_hash(raw),
                "execution_id_hash": execution_id,
                "commission": commission,
            }
        durable_reader = getattr(
            self.sleeve_ledger_store, "durable_broker_fill_executions", None
        )
        if callable(durable_reader):
            for durable in durable_reader():
                execution_id = str(durable["execution_id_hash"])
                current = executions_by_id.get(execution_id)
                if current is None:
                    executions_by_id[execution_id] = dict(durable)
                    continue
                if (
                    current["contract_identity_sha256"]
                    != durable["contract_identity_sha256"]
                ):
                    raise AutonomousStateBuildError(
                        "DURABLE_EXECUTION_IDENTITY_CONFLICT"
                    )
                current["commission"] = durable["commission"]
        return list(executions_by_id.values())

    @staticmethod
    def _usd_cash_values(
        account_snapshot: Mapping[str, Any], ledger_payload: Mapping[str, Any]
    ) -> tuple[Decimal, Decimal, Decimal] | None:
        if account_snapshot.get("cash_balance_basis") != (
            "IBKR_LEDGER_CASH_BALANCE_USD_V1"
        ):
            return None
        reference = account_snapshot.get("cash_rounding_reference") or {}
        reference_sha256 = str(
            reference.get("provenance_sha256")
            or account_snapshot.get("broker_snapshot_sha256")
            or ""
        )
        if len(reference_sha256) != 64:
            return None
        try:
            baseline_quantum = Decimal(
                str(
                    reference.get("quantum_usd")
                    or account_snapshot["cash_reporting_quantum_usd"]
                )
            )
            actual = sum(
                (
                    Decimal(str(item.get("amount") or "0"))
                    for item in account_snapshot.get("currency_balances", ())
                    if str(item.get("currency") or "").upper() == "USD"
                ),
                Decimal("0"),
            )
            expected = sum(
                (
                    Decimal(str(item.get("amount") or "0"))
                    for item in ledger_payload.get(
                        "aggregate_currency_balances", ()
                    )
                    if str(item.get("currency") or "").upper() == "USD"
                ),
                Decimal("0"),
            )
            for field in (
                "classified_canary_currency_balances",
                "classified_non_experiment_currency_balances",
            ):
                expected += sum(
                    (
                        Decimal(str(item.get("amount") or "0"))
                        for item in account_snapshot.get(field, ())
                        if str(item.get("currency") or "").upper() == "USD"
                    ),
                    Decimal("0"),
                )
            observed_quantum = Decimal(1).scaleb(actual.as_tuple().exponent)
        except (KeyError, TypeError, ValueError, ArithmeticError):
            return None
        if not all(
            quantum.is_finite()
            and Decimal("0") < quantum <= Decimal("0.01")
            for quantum in (baseline_quantum, observed_quantum)
        ):
            return None
        return actual, expected, max(baseline_quantum, observed_quantum)

    def _recover_missing_commission(
        self,
        *,
        account_snapshot: Mapping[str, Any],
        ledger_payload: Mapping[str, Any],
        receipt: Mapping[str, Any],
    ) -> bool:
        """Recover one omitted broker commission from exact accepted evidence."""

        if set(receipt.get("reason_codes") or ()) != {
            "AGGREGATE_CURRENCY_MISMATCH:USD"
        }:
            return False
        cash = self._usd_cash_values(account_snapshot, ledger_payload)
        if cash is None:
            return False
        actual, expected, quantum = cash
        from .sleeve_execution_authority import SleeveAuthorityReservationStore

        reservations = [
            event
            for event in SleeveAuthorityReservationStore(self.db)._events()
            if event.get("event_type") == "EXECUTION_AUTHORITY_RESERVED"
        ]
        candidates: list[tuple[dict[str, Any], dict[str, Any], Decimal, str]] = []
        for fill in self._latest_executions:
            execution_hash = str(fill.get("execution_id_hash") or "")
            if (
                fill.get("commission") not in {None, ""}
                or not str(fill.get("orderRef") or "").startswith(
                    f"{EXPERIMENT_ORDER_PREFIX}-"
                )
                or self.sleeve_ledger_store.model_fill_commission_recorded(
                    execution_hash
                )
            ):
                continue
            matching = [
                event
                for event in reservations
                if event.get("order_ref") == fill.get("orderRef")
            ]
            if len(matching) != 1:
                continue
            authority = matching[0]
            parts = str(authority.get("execution_key") or "").split(":")
            if len(parts) != 5:
                continue
            rows = self.db.execute(
                "SELECT payload_json,payload_sha256 FROM trader_results "
                "WHERE invocation_id=? AND accepted=1",
                (parts[2],),
            ).fetchall()
            if len(rows) != 1:
                continue
            result = self._json_mapping(rows[0][0])
            if result is None or sha256_json(result) != str(rows[0][1]):
                continue
            commission = _trusted_commission_from_outcome(
                fill, authority, result
            )
            if commission is None:
                continue
            if not _commission_adjusted_cash_matches(
                actual=actual,
                expected=expected,
                commission=commission,
                quantum=quantum,
            ):
                continue
            evidence_sha = sha256_json(
                {
                    "schema": "MISSING_COMMISSION_RECOVERY_EVIDENCE_V1",
                    "execution_id_hash": fill.get("execution_id_hash"),
                    "authority_event_sha256": authority.get("event_sha256"),
                    "trader_result_sha256": str(rows[0][1]),
                    "account_snapshot_sha256": sha256_json(dict(account_snapshot)),
                    "commission_usd": str(commission),
                    "comparison_quantum_usd": str(quantum),
                }
            )
            candidates.append((fill, authority, commission, evidence_sha))
        if len(candidates) != 1:
            return False

        fill, authority, commission, evidence_sha = candidates[0]
        execution_hash = str(fill.get("execution_id_hash") or "")
        self.sleeve_ledger_store.adjust_model_fill_commission(
            CapitalSleeve(str(authority["capital_sleeve"])),
            execution_id_sha256=execution_hash,
            effective_commission_usd=commission,
            evidence_sha256=evidence_sha,
        )
        self.ledger.record_fill({**fill, "commission": str(commission)})
        return True

    def _sync_and_reconcile_v4(
        self,
        *,
        account: dict[str, Any],
        broker_positions: dict[str, Any],
        open_orders: dict[str, Any],
    ) -> dict[str, Any]:
        if self.sleeve_ledger_store is None:
            raise AutonomousStateBuildError("V4_STATE_DEPENDENCIES_REQUIRED")
        assert self.contract_ownership_store is not None
        ownership = self.contract_ownership_store.projection()
        ownership_records = (
            *getattr(ownership, "released_contracts", ()),
            *ownership.active_contracts,
        )
        by_con_id = {
            int(item.contract.con_id): item.contract_identity_sha256
            for item in ownership_records
            if int(item.contract.con_id) > 0
        }
        active_by_con_id: dict[int, str] = {}
        for item in ownership.active_contracts:
            con_id = int(item.contract.con_id)
            if con_id <= 0:
                continue
            previous = active_by_con_id.get(con_id)
            if previous is not None and previous != item.contract_identity_sha256:
                raise AutonomousStateBuildError("CONTRACT_OWNERSHIP_AMBIGUOUS")
            active_by_con_id[con_id] = item.contract_identity_sha256

        def contract_hash(raw: dict[str, Any]) -> str:
            contract = raw.get("contract") or {}
            con_id = int(
                contract.get("conId")
                or contract.get("con_id")
                or raw.get("contract_id")
                or 0
            )
            return str(by_con_id.get(con_id) or "")

        positions: list[dict[str, Any]] = []
        for raw in broker_positions.get("positions", ()) or ():
            quantity = Decimal(str(raw.get("position") or raw.get("quantity") or "0"))
            if quantity == 0:
                continue
            positions.append(self._marked_broker_position(raw, contract_hash(raw)))
        orders = [
            {"contract_identity_sha256": contract_hash(raw)}
            for raw in open_orders.get("open_orders", ()) or ()
            if str(raw.get("orderRef") or "").startswith(f"{EXPERIMENT_ORDER_PREFIX}-")
        ]
        executions = self._reconciliation_executions(contract_hash)
        broker_snapshot = {
            "positions": positions,
            "open_orders": orders,
            "executions": executions,
        }
        self.sleeve_ledger_store.reconcile_broker_snapshot(broker_snapshot, ownership)
        ledgers = self.sleeve_ledger_store.project_all()
        ledger_payload = self._dump(ledgers)
        try:
            account_snapshot = dict(
                self.toolbox.account_reconciliation_snapshot(
                    observed_at_utc=str(account["server_time_utc"])
                )
            )
        except Exception as exc:
            raise AutonomousStateBuildError("V4_BROKER_CASH_EVIDENCE_REQUIRED") from exc
        account_snapshot.update(self._transition_cash_classifications())
        account_snapshot.update(
            {
                "positions": positions,
                "open_orders": orders,
                "executions": executions,
                "fees": [
                    {
                        "contract_identity_sha256": item["contract_identity_sha256"],
                        "amount": item["commission"],
                    }
                    for item in executions
                    if item.get("commission") not in {None, ""}
                ],
                "financing": [],
            }
        )
        receipt = SleeveReconciler.reconcile(
            account_snapshot, ledger_payload, self._dump(ownership)
        )
        if self._recover_missing_commission(
            account_snapshot=account_snapshot,
            ledger_payload=ledger_payload,
            receipt=receipt.model_dump(mode="json"),
        ):
            executions = self._reconciliation_executions(contract_hash)
            broker_snapshot = {
                "positions": positions,
                "open_orders": orders,
                "executions": executions,
            }
            self.sleeve_ledger_store.reconcile_broker_snapshot(
                broker_snapshot, ownership
            )
            ledgers = self.sleeve_ledger_store.project_all()
            ledger_payload = self._dump(ledgers)
            account_snapshot.update(
                {
                    "executions": executions,
                    "fees": [
                        {
                            "contract_identity_sha256": item[
                                "contract_identity_sha256"
                            ],
                            "amount": item["commission"],
                        }
                        for item in executions
                        if item.get("commission") not in {None, ""}
                    ],
                }
            )
            receipt = SleeveReconciler.reconcile(
                account_snapshot, ledger_payload, self._dump(ownership)
            )
        if receipt.status == "PASS":
            from .sleeve_execution_authority import (
                SleeveAuthorityReservationStore,
            )

            terminal_snapshot = {
                **broker_snapshot,
                "pending_execution_contract_sha256": [],
                "fill_ambiguity": False,
                "fresh": True,
            }
            finalized = SleeveAuthorityReservationStore(
                self.db
            ).finalize_terminal_reservations(
                terminal_snapshot,
                observation_id=sha256_json(
                    {
                        "account": account,
                        "broker_snapshot": broker_snapshot,
                        "observed_at_utc": utc_now(),
                    }
                ),
            )
            if finalized["released"]:
                ownership = self.contract_ownership_store.projection()
                self.sleeve_ledger_store.reconcile_broker_snapshot(
                    broker_snapshot, ownership
                )
                ledgers = self.sleeve_ledger_store.project_all()
                receipt = SleeveReconciler.reconcile(
                    account_snapshot,
                    self._dump(ledgers),
                    self._dump(ownership),
                )
        return receipt.model_dump(mode="json")

    def _transition_cash_classifications(
        self,
    ) -> dict[str, list[dict[str, str]]]:
        try:
            return current_cash_classifications(self.db)
        except MultiUniverseTransitionError as exc:
            raise AutonomousStateBuildError(
                "V4_CURRENT_CASH_CLASSIFICATION_REQUIRED"
            ) from exc

    def _marked_broker_position(self, raw: dict[str, Any], contract_hash: str) -> dict[str, Any]:
        contract = raw.get("contract") or {}
        con_id = int(contract.get("conId") or raw.get("contract_id") or 0)
        marks = getattr(self, "_fresh_position_marks", {})
        mark = marks.get(con_id)
        if mark is None:
            quote_arguments = (
                {"conId": con_id, "symbol": contract.get("symbol"),
                 "local_symbol": contract.get("localSymbol"),
                 "sec_type": contract.get("secType"),
                 "exchange": contract.get("exchange"),
                 "currency": contract.get("currency")}
                if contract.get("exchange")
                else {"conId": con_id}
            )
            result = self.toolbox.execute(ResearchRequest(
                request_id=f"sleeve-mark-{new_uuid7()}", tool=ResearchTool.QUOTE,
                arguments=quote_arguments,
                purpose="Value the owned sleeve position from broker market data",
            ), self._minimal_placeholder_bundle())
            if result.success:
                for key in ("marketPrice", "last", "bid", "ask"):
                    try:
                        candidate = Decimal(str(result.data.get(key)))
                    except Exception:
                        continue
                    if candidate.is_finite() and candidate > 0:
                        mark = candidate
                        break
        fresh = mark is not None
        if not fresh:
            self._extra_mark_reasons.append(f"MARK_QUOTE_FAILED:{con_id}")
        quantity = Decimal(str(raw.get("position") or raw.get("quantity") or "0"))
        multiplier = Decimal(str(contract.get("multiplier") or "1"))
        # IB position avgCost is cost per contract, not per underlying unit.
        average_cost = Decimal(str(raw.get("avgCost") or raw.get("average_cost") or "0")) / multiplier
        mark = mark if fresh else Decimal("0")
        return {"contract_identity_sha256": contract_hash, "quantity": str(quantity),
                "multiplier": str(multiplier), "average_cost": str(average_cost),
                "mark": str(mark), "market_value_usd": str(quantity * multiplier * mark),
                "mark_fresh": fresh}

    def _mark_open_positions(self) -> list[str]:
        self._fresh_position_marks: dict[int, Decimal] = {}
        self._extra_mark_reasons: list[str] = []
        state = self.ledger.project()
        reasons: list[str] = []
        for position in state.positions:
            quote_arguments = (
                {"conId": position.contract_id}
                if str(position.sec_type).upper() == "CRYPTO"
                else {
                    "conId": position.contract_id,
                    "symbol": position.symbol,
                    "sec_type": position.sec_type,
                }
            )
            result = self.toolbox.execute(
                ResearchRequest(
                    request_id=f"mark-{new_uuid7()}",
                    tool=ResearchTool.QUOTE,
                    arguments=quote_arguments,
                    purpose="Mark isolated open position before decision",
                ),
                self._minimal_placeholder_bundle(),
            )
            if not result.success:
                reasons.append(f"MARK_QUOTE_FAILED:{position.contract_id}")
                continue
            raw_price = (
                result.data.get("marketPrice")
                or result.data.get("last")
                or result.data.get("bid")
                or result.data.get("ask")
            )
            try:
                price = Decimal(str(raw_price))
            except Exception:
                reasons.append(f"MARK_QUOTE_INVALID:{position.contract_id}")
                continue
            if price.is_finite() and price > 0:
                self._fresh_position_marks[position.contract_id] = price
                self.ledger.record_mark(
                    contract_id=position.contract_id,
                    symbol=position.symbol,
                    price=price,
                )
            else:
                reasons.append(f"MARK_QUOTE_INVALID:{position.contract_id}")
        return reasons

    @staticmethod
    def _broker_position_map(payload: dict[str, Any]) -> dict[int, Decimal]:
        result: dict[int, Decimal] = {}
        for item in payload.get("positions", []) or []:
            contract = item.get("contract") or {}
            con_id = int(contract.get("conId") or 0)
            if con_id <= 0:
                continue
            try:
                qty = Decimal(str(item.get("position", "0")))
            except Exception:
                continue
            result[con_id] = qty
        return result

    def _reconcile(
        self,
        ledger_state: Any,
        broker_positions: dict[str, Any],
    ) -> dict[str, Any]:
        broker_map = self._broker_position_map(broker_positions)
        reasons: list[str] = []
        for position in ledger_state.positions:
            broker_qty = broker_map.get(position.contract_id)
            if broker_qty is None:
                reasons.append(f"MISSING_BROKER_POSITION:{position.contract_id}")
            elif broker_qty != position.quantity:
                reasons.append(f"POSITION_QUANTITY_MISMATCH:{position.contract_id}")
        if not ledger_state.valid:
            reasons.extend(ledger_state.reason_codes)
        return {
            "status": "PASS" if not reasons else "BLOCK",
            "reason_codes": reasons,
            "ledger_event_count": ledger_state.event_count,
            "ledger_sha256": sha256_json(
                {
                    "equity": str(ledger_state.equity),
                    "positions": [
                        {
                            "contract_id": item.contract_id,
                            "quantity": str(item.quantity),
                            "mark": str(item.mark),
                        }
                        for item in ledger_state.positions
                    ],
                }
            ),
        }

    def _previous_decisions(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.db.execute(
            "SELECT payload_json FROM autonomous_research_events "
            "WHERE event_type='final_outcome' ORDER BY sequence DESC LIMIT ?",
            (limit,),
        ).fetchall()
        items: list[dict[str, Any]] = []
        for (payload_json,) in rows:
            try:
                items.append(json.loads(payload_json))
            except json.JSONDecodeError:
                continue
        return list(reversed(items))

    @staticmethod
    def _json_mapping(raw: Any) -> dict[str, Any] | None:
        try:
            value = json.loads(str(raw))
        except (TypeError, json.JSONDecodeError):
            return None
        return value if isinstance(value, dict) else None

    @staticmethod
    def _instrument_family_coverage(
        process_observation: Mapping[str, Any],
        product_capability_snapshot: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        available: set[str] = set()
        for item in (product_capability_snapshot or {}).get("families", []) or []:
            if not isinstance(item, Mapping):
                continue
            if item.get("executable") is not True:
                continue
            if str(item.get("status") or "") != "FULL_LIFECYCLE_VERIFIED":
                continue
            family = item.get("family") or {}
            if not isinstance(family, Mapping):
                continue
            security_type = str(family.get("security_type") or "").upper()
            available.update(part for part in security_type.split("_") if part)

        asset_counts = process_observation.get("asset_class_cycle_counts") or {}
        examined = {
            str(asset_class).upper()
            for asset_class, count in asset_counts.items()
            if int(count or 0) > 0
        }
        if int(process_observation.get("scanner_queries") or 0) > 0:
            examined.add("STK")
        if int(process_observation.get("option_chains_queried") or 0) > 0:
            examined.update({"OPT", "BAG"})
        examined.intersection_update(available)

        unexamined = sorted(available - examined)
        telemetry_cycles = int(
            process_observation.get("telemetry_cycles_observed") or 0
        )
        diagnostic_reason_codes = []
        if telemetry_cycles >= INSTRUMENT_COVERAGE_MIN_CYCLES:
            diagnostic_reason_codes = [
                f"AVAILABLE_INSTRUMENT_FAMILY_UNEXAMINED:{family}"
                for family in unexamined
            ]
        return {
            "schema": "INSTRUMENT_FAMILY_COVERAGE_OBSERVATION_V1",
            "telemetry_cycles_observed": telemetry_cycles,
            "minimum_cycles_for_gap_diagnostic": INSTRUMENT_COVERAGE_MIN_CYCLES,
            "available_families": sorted(available),
            "examined_families": sorted(examined),
            "unexamined_available_families": unexamined,
            "diagnostic_reason_codes": diagnostic_reason_codes,
            "diagnostic_only": True,
            "host_enforcement": False,
        }

    def _process_observation(
        self,
        *,
        positions_snapshot: list[dict[str, Any]],
        equity: Decimal,
        limit: int = PROCESS_OBSERVATION_CYCLE_LIMIT,
    ) -> dict[str, Any]:
        rows = self.db.execute(
            "SELECT decision_cycle_id,invocation_id,payload_json,payload_sha256 "
            "FROM autonomous_research_events WHERE event_type='final_outcome' "
            "ORDER BY sequence DESC LIMIT ?",
            (limit,),
        ).fetchall()
        trigger_counts: dict[str, int] = {}
        decision_counts: dict[str, int] = {}
        symbol_cycle_counts: dict[str, int] = {}
        asset_class_cycle_counts: dict[str, int] = {}
        tools_used: set[str] = set()
        accepted_results = 0
        rejected_results = 0
        telemetry_cycles_observed = 0
        cycles_with_no_candidates = 0
        cycles_without_research_requests = 0
        consecutive_cycles_with_no_candidates = 0
        still_counting_no_candidates = True
        aggregate_fields = {
            "research_requests_executed": 0,
            "scanner_queries": 0,
            "scanner_results_received": 0,
            "option_chains_queried": 0,
            "feasibility_checks": 0,
            "blocked_requests": 0,
        }
        cycles_observed = 0
        for cycle_id, invocation_id, final_json, final_sha256 in rows:
            final = self._json_mapping(final_json)
            if final is None or sha256_json(final) != str(final_sha256):
                continue
            cycles_observed += 1
            if final.get("accepted") is True:
                accepted_results += 1
            else:
                rejected_results += 1
            decision = str(final.get("decision") or "UNKNOWN")
            decision_counts[decision] = decision_counts.get(decision, 0) + 1

            invocation_row = self.db.execute(
                "SELECT payload_json,payload_sha256 FROM trader_invocations "
                "WHERE invocation_id=? AND decision_cycle_id=?",
                (str(invocation_id), str(cycle_id)),
            ).fetchone()
            invocation = None
            if invocation_row is not None:
                candidate = self._json_mapping(invocation_row[0])
                if candidate is not None and sha256_json(candidate) == str(
                    invocation_row[1]
                ):
                    invocation = candidate
            trigger = str((invocation or {}).get("invocation_trigger") or "UNKNOWN")
            trigger_counts[trigger] = trigger_counts.get(trigger, 0) + 1

            telemetry_row = self.db.execute(
                "SELECT payload_json,payload_sha256 "
                "FROM autonomous_research_events "
                "WHERE decision_cycle_id=? AND invocation_id=? "
                "AND event_type='research_telemetry_summary' "
                "ORDER BY sequence DESC LIMIT 1",
                (str(cycle_id), str(invocation_id)),
            ).fetchone()
            telemetry_wrapper = None
            if telemetry_row is not None:
                candidate = self._json_mapping(telemetry_row[0])
                if candidate is not None and sha256_json(candidate) == str(
                    telemetry_row[1]
                ):
                    telemetry_wrapper = candidate
            telemetry = (telemetry_wrapper or {}).get("event")
            if not isinstance(telemetry, dict):
                still_counting_no_candidates = False
                continue
            telemetry_cycles_observed += 1
            for field in aggregate_fields:
                try:
                    aggregate_fields[field] += int(telemetry.get(field) or 0)
                except (TypeError, ValueError):
                    continue
            cycle_symbols = {
                str(symbol).upper()
                for symbol in telemetry.get("symbols_examined", []) or []
                if str(symbol).strip()
            }
            for symbol in cycle_symbols:
                symbol_cycle_counts[symbol] = symbol_cycle_counts.get(symbol, 0) + 1
            cycle_asset_classes = {
                str(asset_class).upper()
                for asset_class in telemetry.get("asset_classes_examined", []) or []
                if str(asset_class).strip()
            }
            for asset_class in cycle_asset_classes:
                asset_class_cycle_counts[asset_class] = (
                    asset_class_cycle_counts.get(asset_class, 0) + 1
                )
            tools_used.update(
                str(tool)
                for tool in telemetry.get("tools_used", []) or []
                if str(tool).strip()
            )
            try:
                candidates = int(telemetry.get("candidates_generated") or 0)
                requests = int(telemetry.get("research_requests_executed") or 0)
            except (TypeError, ValueError):
                still_counting_no_candidates = False
                continue
            if candidates == 0:
                cycles_with_no_candidates += 1
                if still_counting_no_candidates:
                    consecutive_cycles_with_no_candidates += 1
            else:
                still_counting_no_candidates = False
            if requests == 0:
                cycles_without_research_requests += 1

        largest_position_symbol = None
        largest_position_value = Decimal("0")
        for position in positions_snapshot:
            try:
                market_value = abs(Decimal(str(position.get("market_value") or 0)))
            except Exception:
                continue
            if market_value > largest_position_value:
                largest_position_value = market_value
                largest_position_symbol = str(position.get("symbol") or "") or None
        largest_share = Decimal("0")
        if equity.is_finite() and equity > 0:
            largest_share = (largest_position_value / equity).quantize(
                Decimal("0.0001")
            )

        latest_kill_switch_event: dict[str, Any] | None = None
        kill_switch_row = self.db.execute(
            "SELECT state,payload_json,payload_sha256 FROM kill_switch_events "
            "ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        if kill_switch_row is not None:
            kill_switch_payload = self._json_mapping(kill_switch_row[1])
            if (
                kill_switch_payload is not None
                and sha256_json(kill_switch_payload) == str(kill_switch_row[2])
                and str(kill_switch_payload.get("state")) == str(kill_switch_row[0])
            ):
                recovery_receipt = kill_switch_payload.get("recovery_receipt")
                reason = str(kill_switch_payload.get("reason") or "")
                reason_code = (
                    reason
                    if re.fullmatch(r"[A-Z][A-Z0-9_]{2,127}", reason)
                    else None
                )
                latest_kill_switch_event = {
                    "state": str(kill_switch_row[0]),
                    "actor": str(kill_switch_payload.get("actor") or ""),
                    "reason_code": reason_code,
                    "recovery_receipt_present": isinstance(recovery_receipt, dict),
                }
                if isinstance(recovery_receipt, dict):
                    latest_kill_switch_event["recovery_receipt"] = {
                        key: recovery_receipt.get(key)
                        for key in (
                            "approved_head",
                            "broker_server_time_utc",
                            "broker_write_count",
                            "collected_at_utc",
                            "open_orders_count",
                            "positions_count",
                            "recovery_reason_code",
                        )
                    }

        information_quality_sleeves = (
            self._durable_information_quality_obligations()
        )
        sleeve_stagnation = self._durable_candidate_stagnation()

        return {
            "schema": "AUTONOMOUS_PROCESS_OBSERVATION_V1",
            "telemetry_source": "SYSTEM_GENERATED_DURABLE_EVENTS",
            "window_cycle_limit": limit,
            "cycles_observed": cycles_observed,
            "telemetry_cycles_observed": telemetry_cycles_observed,
            "accepted_results": accepted_results,
            "rejected_results": rejected_results,
            "trigger_counts": dict(sorted(trigger_counts.items())),
            "decision_counts": dict(sorted(decision_counts.items())),
            "symbols_examined": sorted(symbol_cycle_counts),
            "symbol_cycle_counts": dict(sorted(symbol_cycle_counts.items())),
            "asset_class_cycle_counts": dict(
                sorted(asset_class_cycle_counts.items())
            ),
            "tools_used": sorted(tools_used),
            **aggregate_fields,
            "cycles_with_no_candidates": cycles_with_no_candidates,
            "consecutive_cycles_with_no_candidates": (
                consecutive_cycles_with_no_candidates
            ),
            **({"consecutive_cycles_with_no_candidates_by_sleeve": sleeve_stagnation}
               if sleeve_stagnation is not None else {}),
            "cycles_without_research_requests": cycles_without_research_requests,
            "largest_position_symbol": largest_position_symbol,
            "largest_position_market_value": str(largest_position_value),
            "largest_position_share_of_equity": str(largest_share),
            "latest_kill_switch_event": latest_kill_switch_event,
            "information_quality_obligations": {
                "schema": "INFORMATION_QUALITY_OBLIGATIONS_V1",
                "source": "HASH_VERIFIED_ACCEPTED_FINAL_OUTCOMES",
                "sleeves": information_quality_sleeves,
            },
        }

    def _durable_candidate_stagnation(self) -> dict[str, int] | None:
        """Count ordinary eligible cycles; another sleeve or closed session cannot reset them."""
        from .research_telemetry import CANDIDATE_PROGRESS_SCOPE

        names = ("REGULAR_SLEEVE", "CONTINUOUS_SLEEVE")
        counts = {name: 0 for name in names}
        pending = set(names)
        scoped_seen = False
        rows = self.db.execute(
            "SELECT f.payload_json,f.payload_sha256,t.payload_json,t.payload_sha256,"
            "b.payload_json,b.payload_sha256 FROM autonomous_research_events f "
            "JOIN trader_invocations i ON i.invocation_id=f.invocation_id "
            "AND i.decision_cycle_id=f.decision_cycle_id "
            "JOIN trader_input_bundles b ON b.bundle_id=i.bundle_id "
            "LEFT JOIN autonomous_research_events t ON t.invocation_id=f.invocation_id "
            "AND t.decision_cycle_id=f.decision_cycle_id AND t.event_type='research_telemetry_summary' "
            "AND t.sequence=(SELECT MAX(sequence) FROM autonomous_research_events "
            "WHERE invocation_id=f.invocation_id AND decision_cycle_id=f.decision_cycle_id "
            "AND event_type='research_telemetry_summary') "
            "WHERE f.event_type='final_outcome' ORDER BY f.sequence DESC"
        )
        # Stream newest first so resolving both sleeve streaks stops the SQL scan.
        for final_json, final_hash, telemetry_json, telemetry_hash, bundle_json, bundle_hash in rows:
            final = self._json_mapping(final_json)
            telemetry_wrapper = self._json_mapping(telemetry_json)
            bundle = self._json_mapping(bundle_json)
            if (final is None or sha256_json(final) != str(final_hash)
                    or telemetry_wrapper is None or sha256_json(telemetry_wrapper) != str(telemetry_hash)
                    or bundle is None or sha256_json(bundle) != str(bundle_hash)):
                return counts  # Unknown attribution cannot inherit the aggregate fallback streak.
            if final.get("decision") not in {"NO_TRADE", "PROPOSE_TRADE"}:
                continue
            telemetry = telemetry_wrapper.get("event") or {}
            progress = telemetry.get("candidates_generated_by_sleeve")
            portfolio = bundle.get("multi_sleeve_portfolio") or {}
            if isinstance(portfolio, Mapping) and portfolio.get("schema") == "MULTI_SLEEVE_PORTFOLIO_V4":
                scoped_seen = True  # Unknown V4 attribution must not fall back to an aggregate streak.
            if telemetry.get("candidate_progress_scope") != CANDIDATE_PROGRESS_SCOPE or not isinstance(progress, Mapping):
                break  # Legacy security-type guesses cannot establish a sleeve's progress.
            scoped_seen = True
            progress_status = telemetry.get("candidate_progress_status_by_sleeve") or {}
            eligibility = portfolio.get("entry_eligibility") or {}
            for name in tuple(pending):
                entry = eligibility.get(name) or {}
                if entry.get("status") != "PASS":
                    continue
                if not isinstance(progress_status, Mapping) or progress_status.get(name) != "KNOWN":
                    pending.remove(name)
                    continue
                try:
                    candidates = int(progress[name])
                except (KeyError, TypeError, ValueError):
                    pending.remove(name)
                    continue
                if candidates < 0:
                    pending.remove(name)
                elif candidates > 0:
                    pending.remove(name)
                else:
                    counts[name] += 1
            if not pending:
                break
        return counts if scoped_seen else None

    def _durable_information_quality_obligations(
        self,
    ) -> dict[str, dict[str, Any]]:
        """Replay accepted quality decisions so gaps outlive telemetry windows."""

        rows = self.db.execute(
            "SELECT decision_cycle_id,payload_json,payload_sha256 "
            "FROM autonomous_research_events WHERE event_type='final_outcome' "
            "ORDER BY sequence ASC"
        ).fetchall()
        states: dict[str, dict[str, Any]] = {}
        for cycle_id, payload_json, payload_sha256 in rows:
            final = self._json_mapping(payload_json)
            if (
                final is None
                or sha256_json(final) != str(payload_sha256)
                or final.get("accepted") is not True
                or str(final.get("decision") or "")
                not in {"NO_TRADE", "PROPOSE_TRADE"}
            ):
                continue
            try:
                accountability = EconomicDecisionAccountability.model_validate(
                    final.get("economic_accountability")
                )
            except (TypeError, ValueError):
                continue
            for sleeve_record in accountability.sleeves:
                if sleeve_record.carries_closed_regular_obligations:
                    # A session closure contributes no new research, attempts, or resolutions.
                    continue
                sleeve = sleeve_record.capital_sleeve.value
                state = states.setdefault(
                    sleeve,
                    {
                        "decision_scope": "",
                        "gaps": {},
                        "prior_method_identities": set(),
                        "prior_sources": set(),
                    },
                )
                state["decision_scope"] = sleeve_record.decision_scope
                state["prior_method_identities"] = {
                    canonical_method_identity(item.method_family)
                    for item in sleeve_record.method_family_assessments
                    if canonical_method_identity(item.method_family)
                }
                state["prior_sources"] = {
                    str(source).strip()
                    for source in (
                        *sleeve_record.primary_sources_used,
                        *sleeve_record.executable_sources_used,
                    )
                    if str(source).strip()
                }
                gaps: dict[str, dict[str, Any]] = state["gaps"]
                for resolution in sleeve_record.resolved_information_gaps:
                    gaps.pop(resolution.gap_id, None)
                for gap in sleeve_record.information_gaps:
                    existing = gaps.get(gap.gap_id)
                    if existing is None:
                        gaps[gap.gap_id] = {
                            "gap_id": gap.gap_id,
                            "classification": gap.classification,
                            "required_information": gap.required_information,
                            "instrument_scope": gap.instrument_scope,
                            "timeframe": gap.timeframe,
                            "history_depth": gap.history_depth,
                            "resolution": gap.resolution,
                            "freshness_requirement": gap.freshness_requirement,
                            "expected_source": gap.expected_source,
                            "retry_trigger": gap.retry_trigger,
                            "impact": gap.unresolved_consequence,
                            "repeated_count": 1,
                            "first_cycle_id": str(cycle_id),
                            "latest_cycle_id": str(cycle_id),
                        }
                    else:
                        existing.update(
                            {
                                "classification": gap.classification,
                                "retry_trigger": gap.retry_trigger,
                                "impact": gap.unresolved_consequence,
                                "repeated_count": int(
                                    existing.get("repeated_count") or 0
                                )
                                + 1,
                                "latest_cycle_id": str(cycle_id),
                            }
                        )

        projected: dict[str, dict[str, Any]] = {}
        for sleeve, state in sorted(states.items()):
            gaps = state["gaps"]
            if not gaps:
                continue
            projected[sleeve] = {
                "decision_scope": state["decision_scope"],
                "unresolved_gaps": [gaps[key] for key in sorted(gaps)],
                "prior_method_identities": sorted(
                    state["prior_method_identities"]
                ),
                "prior_sources": sorted(state["prior_sources"]),
            }
        return projected

    def _clock(self, now: datetime) -> dict[str, Any]:
        snapshot = self.experiment_clock.snapshot(now)
        epoch = self.epoch_store.projection(now)
        snapshot.update(
            {
                "epoch_state": epoch["state"],
                "epoch_id": epoch["epoch_id"],
                "epoch_activation_required": epoch["activation_required"],
                "historical_cycle_count": epoch["historical_cycle_count"],
                "historical_ledger_event_count": epoch["historical_ledger_event_count"],
                "previous_history_classification": epoch[
                    "previous_history_classification"
                ],
            }
        )
        if epoch["state"] == "ACTIVE":
            snapshot.update(
                {
                    key: value
                    for key, value in epoch.items()
                    if key not in {"state", "activation_required"}
                }
            )
        return snapshot

    @staticmethod
    def _clock_datetime(clock: dict[str, Any]) -> datetime:
        raw = clock.get("now_utc")
        if isinstance(raw, datetime):
            value = raw
        else:
            try:
                value = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            except ValueError as exc:
                raise AutonomousStateBuildError("EXPERIMENT_CLOCK_INVALID") from exc
        if value.tzinfo is None or value.utcoffset() is None:
            raise AutonomousStateBuildError("EXPERIMENT_CLOCK_INVALID")
        return value.astimezone(timezone.utc)

    @staticmethod
    def _plan_has_open_order(plan: Any, open_orders: list[dict[str, Any]]) -> bool:
        binding = plan.order_binding
        for order in open_orders:
            if str(order.get("orderRef") or "") != binding.order_ref:
                continue
            if (
                binding.ibkr_order_id is not None
                and int(order.get("orderId") or 0) != binding.ibkr_order_id
            ):
                continue
            if (
                binding.perm_id is not None
                and int(order.get("permId") or 0) != binding.perm_id
            ):
                continue
            return True
        return False

    def _plan_bound_position_present(
        self,
        plan: Any,
        positions_snapshot: list[dict[str, Any]],
    ) -> bool:
        position_contract_ids: set[int] = set()
        for position in positions_snapshot:
            try:
                contract_id = int(position.get("contract_id") or 0)
                quantity = Decimal(str(position.get("quantity") or 0))
            except Exception:
                continue
            if contract_id > 0 and quantity.is_finite() and quantity != 0:
                position_contract_ids.add(contract_id)
        if not position_contract_ids:
            return False
        rows = self.db.execute(
            "SELECT contract_id,payload_json,payload_sha256 "
            "FROM experiment_order_registry WHERE order_ref=? "
            "ORDER BY sequence DESC",
            (plan.order_binding.order_ref,),
        ).fetchall()
        for contract_id, payload_json, payload_sha256 in rows:
            payload = self._json_mapping(payload_json)
            if payload is None or sha256_json(payload) != str(payload_sha256):
                continue
            if payload.get("lifecycle_event") not in {
                "BROKER_BOUND",
                "BROKER_IDENTITY_BOUND",
            }:
                continue
            try:
                registry_contract_id = int(contract_id or 0)
            except (TypeError, ValueError):
                continue
            return registry_contract_id in position_contract_ids
        return False

    def _continuity_context(
        self,
        clock: dict[str, Any],
        *,
        open_orders_snapshot: list[dict[str, Any]] | None = None,
        positions_snapshot: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        installed = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' "
            "AND name='continuity_plan_events'"
        ).fetchone()
        if installed is None:
            return {
                "status": "NOT_INSTALLED",
                "authority_contract_required": False,
                "active_plans": [],
                "inactive_plan_summaries": [],
                "provider_states": [],
                "provider_state_summary": {
                    "total_invocations": 0,
                    "state_counts": {},
                    "recent_states_limit": PROVIDER_STATE_CONTEXT_LIMIT,
                },
                "pending_factual_reports": [],
                "prior_reflections": [],
            }
        authority = None
        if clock.get("epoch_state") == "ACTIVE":
            try:
                authority = current_epoch_authority_bindings(self.db)
            except SuccessorEpochError as exc:
                raise AutonomousStateBuildError("CONTINUITY_AUTHORITY_INVALID") from exc
            if authority is None or any(
                clock.get(key) != authority[key]
                for key in (
                    "epoch_id",
                    "definition_sha256",
                    "clock_event_sha256",
                )
            ):
                raise AutonomousStateBuildError("CONTINUITY_AUTHORITY_BINDING_MISMATCH")
        store = ContinuityStore(self.db)
        order_refs = [
            str(row[0])
            for row in self.db.execute(
                "SELECT DISTINCT order_ref FROM continuity_plan_events"
            ).fetchall()
        ]
        active_plans = []
        inactive_plan_summaries = []
        current_time = self._clock_datetime(clock)
        open_orders = open_orders_snapshot or []
        positions = positions_snapshot or []
        for order_ref in order_refs:
            plan = store.active_plan(order_ref)
            if plan is not None:
                expired_with_position = (
                    plan.plan_valid_until <= current_time
                    and not self._plan_has_open_order(plan, open_orders)
                    and self._plan_bound_position_present(plan, positions)
                )
                if expired_with_position:
                    inactive_plan_summaries.append(
                        {
                            "plan_id": plan.plan_id,
                            "plan_sha256": plan.sha256,
                            "order_ref": plan.order_binding.order_ref,
                            "plan_valid_until": plan.model_dump(mode="json")[
                                "plan_valid_until"
                            ],
                            "reason": "EXPIRED_NO_OPEN_ORDER_POSITION_PRESENT",
                        }
                    )
                    continue
                active_plans.append(
                    {
                        "plan": plan.model_dump(mode="json"),
                        "plan_sha256": plan.sha256,
                    }
                )
        provider_ids = [
            str(row[0])
            for row in self.db.execute(
                "SELECT invocation_id,MAX(sequence) AS latest_sequence "
                "FROM provider_invocation_events GROUP BY invocation_id "
                "ORDER BY latest_sequence DESC"
            ).fetchall()
        ]
        all_provider_states = [
            store.provider_projection(invocation_id) for invocation_id in provider_ids
        ]
        provider_state_counts: dict[str, int] = {}
        for state in all_provider_states:
            name = str(state.get("state") or "UNKNOWN")
            provider_state_counts[name] = provider_state_counts.get(name, 0) + 1
        provider_states = all_provider_states[:PROVIDER_STATE_CONTEXT_LIMIT]
        reflections = []
        for reflection_id, payload_json in self.db.execute(
            "SELECT reflection_id,payload_json FROM continuity_reflection_events "
            "ORDER BY sequence"
        ).fetchall():
            reflections.append(
                {
                    "reflection_id": str(reflection_id),
                    "content": json.loads(str(payload_json)),
                    "trust": "UNTRUSTED_MODEL_REFLECTION",
                }
            )
        return {
            "status": "AVAILABLE",
            "authority_contract_required": True,
            "epoch_id": clock.get("epoch_id"),
            "definition_sha256": clock.get("definition_sha256"),
            "clock_event_sha256": (
                authority["clock_event_sha256"]
                if authority is not None
                else clock.get("clock_event_sha256")
            ),
            "owner_authorization_sha256": (
                authority["owner_authorization_receipt_sha256"]
                if authority is not None
                else clock.get("owner_authorization_sha256")
                or clock.get("owner_authorization_receipt_sha256")
            ),
            "active_plans": active_plans,
            "inactive_plan_summaries": inactive_plan_summaries,
            "provider_states": provider_states,
            "provider_state_summary": {
                "total_invocations": len(all_provider_states),
                "state_counts": dict(sorted(provider_state_counts.items())),
                "recent_states_limit": PROVIDER_STATE_CONTEXT_LIMIT,
            },
            "pending_factual_reports": store.pending_reports(),
            "prior_reflections": reflections,
        }

    @staticmethod
    def _broker_now(account: dict[str, Any]) -> datetime:
        raw = account.get("server_time_utc")
        if not isinstance(raw, str) or not raw:
            raise AutonomousStateBuildError("BROKER_SERVER_TIME_MISSING")
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError as exc:
            raise AutonomousStateBuildError("BROKER_SERVER_TIME_INVALID") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise AutonomousStateBuildError("BROKER_SERVER_TIME_INVALID")
        return parsed.astimezone(timezone.utc)

    @staticmethod
    def _broker_snapshot(account: dict[str, Any], equity: Decimal) -> dict[str, Any]:
        experiment_buying_power = max(equity, Decimal("0"))
        return {
            "paper_account": bool(account.get("paper_account")),
            "declared_options_level": account.get("declared_options_level"),
            "experiment_buying_power": str(experiment_buying_power),
            "global_broker_balances_redacted": True,
            "note": (
                "Model-facing buying power is limited to isolated experiment equity; "
                "broker feasibility is enforced separately by per-order what-if validation."
            ),
        }

    def _measurement_segment_context(
        self, equity_valuations: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        db = getattr(self, "db", None)
        if db is None:
            return None
        return measurement_segment_report(
            db,
            current_equity_usd={
                CapitalSleeve.REGULAR_SLEEVE.value: getattr(
                    equity_valuations.get("regular"), "equity_usd", None
                ),
                CapitalSleeve.CONTINUOUS_SLEEVE.value: getattr(
                    equity_valuations.get("continuous"), "equity_usd", None
                ),
            },
        )

    def _observed_sleeve_commissions(self) -> dict[str, dict[str, Any]]:
        """Median commission per executed model order, per sleeve (non-zero reports only)."""

        events_reader = getattr(self.sleeve_ledger_store, "_events", None)
        if not callable(events_reader):
            return {}
        observed: dict[str, list[tuple[Decimal, str]]] = {}
        for event in events_reader():
            if event.get("event_type") != "MODEL_FILL_IMPORTED":
                continue
            fill = event.get("fill") or {}
            try:
                commission = Decimal(str(fill.get("commission_usd") or "0"))
            except Exception:
                continue
            if commission > 0:
                observed.setdefault(str(event.get("sleeve")), []).append(
                    (commission, str(event.get("created_at_utc") or ""))
                )
        result: dict[str, dict[str, Any]] = {}
        for sleeve, items in observed.items():
            values = sorted(value for value, _ in items)
            middle = len(values) // 2
            median = (
                values[middle]
                if len(values) % 2
                else (values[middle - 1] + values[middle]) / 2
            )
            result[sleeve] = {
                "median_commission_per_order_usd": str(median.quantize(Decimal("0.0001"))),
                "fills": len(values),
                "last_fill_utc": max(stamp for _, stamp in items) or None,
            }
        return result

    @staticmethod
    def _economic_bundle_fields(
        account: dict[str, Any],
        ledger_state: Any,
        multi_sleeve_portfolio: Mapping[str, Any] | None,
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        """Return (subledger, broker account, risk) bundle fields.

        With isolated sleeves active, the single legacy ledger mixes both sleeves
        and is not an economic authority; only per-sleeve equity is exposed.
        """

        if multi_sleeve_portfolio is None:
            return (
                {
                    "allocation": str(ledger_state.allocation),
                    "cash": str(ledger_state.cash),
                    "market_value": str(ledger_state.market_value),
                    "equity": str(ledger_state.equity),
                    "high_water_mark": str(ledger_state.high_water_mark),
                    "drawdown": str(ledger_state.drawdown),
                    "fees": str(ledger_state.fees),
                    "valid": ledger_state.valid,
                    "reason_codes": list(ledger_state.reason_codes),
                },
                AutonomousStateBuilder._broker_snapshot(account, ledger_state.equity),
                {
                    "policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1",
                    "maximum_experiment_liability": str(
                        max(ledger_state.equity, Decimal("0"))
                    ),
                    "fixed_percent_limits": False,
                },
            )
        sleeves = multi_sleeve_portfolio.get("sleeves") or {}
        names = {
            CapitalSleeve.REGULAR_SLEEVE.value: "regular",
            CapitalSleeve.CONTINUOUS_SLEEVE.value: "continuous",
        }

        def per_sleeve(field: str) -> dict[str, Any]:
            return {
                sleeve: (sleeves.get(name) or {}).get(field)
                for sleeve, name in names.items()
            }

        return (
            {
                "authority": "LEGACY_SINGLE_LEDGER_NON_AUTHORITATIVE",
                "authoritative_equity_source": (
                    "multi_sleeve_portfolio.sleeves.<sleeve>.equity_usd"
                ),
                "allocation": str(ledger_state.allocation),
                "valid": ledger_state.valid,
                "reason_codes": list(ledger_state.reason_codes),
            },
            {
                "paper_account": bool(account.get("paper_account")),
                "declared_options_level": account.get("declared_options_level"),
                "sleeve_available_capital_usd": per_sleeve("available_capital_usd"),
                "global_broker_balances_redacted": True,
                "note": (
                    "Each sleeve may only use its own available capital "
                    "(equity minus reserved liability); broker feasibility is "
                    "enforced separately by per-order what-if validation."
                ),
            },
            {
                "policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1",
                "maximum_liability_by_sleeve_usd": per_sleeve("equity_usd"),
                "fixed_percent_limits": False,
            },
        )

    @staticmethod
    def _dump(value: Any) -> dict[str, Any]:
        if hasattr(value, "model_dump"):
            return dict(value.model_dump(mode="json"))
        return dict(value)

    def _multi_sleeve_context(
        self,
        *,
        reconciliation: dict[str, Any],
        account: dict[str, Any],
        broker_positions: dict[str, Any],
        open_orders: dict[str, Any],
        transition_phase: str = TransitionPhase.ACTIVE.value,
        transition_target_sha256: str | None = None,
        writer_binding_sha256: str | None = None,
        family_sessions: Mapping[str, Mapping[str, Any]] | None = None,
        regular_entry_open: bool = False,
        regular_session_open: bool | None = None,
        regular_market_gate_reason_codes: tuple[str, ...] = (),
        unmarked_contract_ids: set[int] | None = None,
        mark_reason_codes: tuple[str, ...] = (),
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        if (
            self.sleeve_ledger_store is None
            or self.contract_ownership_store is None
            or self.product_certification_store is None
        ):
            raise AutonomousStateBuildError("V4_STATE_DEPENDENCIES_REQUIRED")
        ledger = self._dump(self.sleeve_ledger_store.project_all())
        continuous_ledger = ledger.get("continuous") or ledger.get("extended") or {}
        canonical_ledger = {
            "regular": ledger.get("regular") or {},
            "continuous": continuous_ledger,
        }
        if not all(
            bool((canonical_ledger.get(name) or {}).get("initialized"))
            for name in ("regular", "continuous")
        ):
            raise AutonomousStateBuildError("V4_SLEEVE_BOOTSTRAP_REQUIRED")
        ownership_projection = self._dump(self.contract_ownership_store.projection())
        capabilities = [
            self._dump(item) for item in self.product_certification_store.projections()
        ]
        regular_family_sha256 = REGULAR_DAY1_PRODUCT_FAMILY.sha256
        if not any(
            item.get("family_sha256") == regular_family_sha256 for item in capabilities
        ):
            capabilities.append(
                {
                    "family": REGULAR_DAY1_PRODUCT_FAMILY.model_dump(mode="json"),
                    "family_sha256": regular_family_sha256,
                    "status": "FULL_LIFECYCLE_VERIFIED",
                    "completed_steps": ["INHERITED_DAY1_PRODUCTION_PATH"],
                    "account_sha256": None,
                    "adapter_sha256": None,
                    "observed_at_utc": None,
                    "expires_at_utc": None,
                    "paper_limitations": ["PAPER_SIMULATION_ONLY"],
                    "executable": True,
                    "revoked_reason": None,
                }
            )
        capability_by_sha = {
            str(item.get("family_sha256") or ""): item
            for item in capabilities
            if item.get("family_sha256")
        }
        authenticated_sessions = {
            family_sha: dict(evidence)
            for family_sha, evidence in sorted((family_sessions or {}).items())
            if family_sha in capability_by_sha and isinstance(evidence, Mapping)
        }
        session_open = (
            bool(regular_entry_open)
            if regular_session_open is None
            else bool(regular_session_open)
        )
        authenticated_sessions[regular_family_sha256] = {
            "authenticated": session_open,
            "tradable_now": session_open,
            "session": "REGULAR" if session_open else "CLOSED",
            "eligible_sleeves": [CapitalSleeve.REGULAR_SLEEVE.value],
        }
        executable_family_sha256 = sorted(
            family_sha
            for family_sha, item in capability_by_sha.items()
            if item.get("executable") is True
        )
        open_family_sha256 = sorted(
            family_sha
            for family_sha in executable_family_sha256
            if (authenticated_sessions.get(family_sha) or {}).get("authenticated")
            is True
            and (
                (authenticated_sessions.get(family_sha) or {}).get("tradable_now")
                is True
                or str(
                    (authenticated_sessions.get(family_sha) or {}).get("session") or ""
                ).upper()
                == "REGULAR"
            )
        )
        eligible_families_by_sleeve: dict[str, list[str]] = {
            CapitalSleeve.REGULAR_SLEEVE.value: [],
            CapitalSleeve.CONTINUOUS_SLEEVE.value: [],
        }
        for family_sha in open_family_sha256:
            declared = tuple(
                str(item)
                for item in (
                    authenticated_sessions[family_sha].get("eligible_sleeves")
                    or (CapitalSleeve.CONTINUOUS_SLEEVE.value,)
                )
            )
            for sleeve_name in declared:
                if sleeve_name in eligible_families_by_sleeve:
                    eligible_families_by_sleeve[sleeve_name].append(family_sha)
        regular_eligible_families = eligible_families_by_sleeve[
            CapitalSleeve.REGULAR_SLEEVE.value
        ]
        continuous_eligible_families = eligible_families_by_sleeve[
            CapitalSleeve.CONTINUOUS_SLEEVE.value
        ]
        regular_phase_active = regular_new_entries_allowed(transition_phase)
        continuous_phase_active = continuous_new_entries_allowed(transition_phase)
        reconciliation_pass = reconciliation.get("status") == "PASS"
        unmarked = set(unmarked_contract_ids or ())

        def entry_eligibility(
            *,
            phase_allowed: bool,
            available: bool,
            eligible_families: list[str],
            unavailable_reasons: tuple[str, ...] = ("FAMILY_SESSION_CLOSED",),
        ) -> dict[str, Any]:
            reasons: list[str] = []
            if not phase_allowed:
                reasons.append("SUCCESSOR_NOT_ACTIVE")
            if not reconciliation_pass:
                reasons.append("BROKER_RECONCILIATION_REQUIRED")
            if not available:
                reasons.extend(unavailable_reasons)
            return {
                "status": "PASS" if not reasons else "BLOCK",
                "reason_codes": reasons,
                "eligible_family_sha256": eligible_families,
            }

        regular_entry_eligibility = entry_eligibility(
            phase_allowed=regular_phase_active,
            available=regular_entry_open and bool(regular_eligible_families),
            eligible_families=regular_eligible_families,
            unavailable_reasons=(
                ("FAMILY_SESSION_CLOSED",)
                if not session_open
                else tuple(
                    dict.fromkeys(
                        (
                            "MARKET_DATA_GATE_BLOCK",
                            *regular_market_gate_reason_codes,
                        )
                    )
                )
            ),
        )
        continuous_entry_eligibility = entry_eligibility(
            phase_allowed=continuous_phase_active,
            available=bool(continuous_eligible_families),
            eligible_families=continuous_eligible_families,
        )

        contract_sleeves: dict[str, str] = {}
        management_eligibility: dict[str, dict[str, Any]] = {}
        account_positions = list(broker_positions.get("positions", []) or [])
        account_orders = list(open_orders.get("open_orders", []) or [])

        def observed_contract_id(raw: Mapping[str, Any]) -> int:
            contract = raw.get("contract") or {}
            return int(
                raw.get("contract_id")
                or raw.get("con_id")
                or contract.get("conId")
                or contract.get("con_id")
                or 0
            )

        for item in ownership_projection.get("active_contracts", []):
            contract = item.get("contract") or {}
            contract_id = int(contract.get("con_id") or contract.get("conId") or 0)
            if contract_id > 0:
                contract_sleeves[str(contract_id)] = str(item.get("sleeve") or "")
                observations = [
                    raw
                    for raw in (*account_positions, *account_orders)
                    if observed_contract_id(raw) == contract_id
                ]
                owner_sleeve = str(item.get("sleeve") or "")
                explicitly_manageable = any(
                    raw.get("management_tradable") is True for raw in observations
                )
                observed_families = {
                    str(raw.get("product_family_sha256") or "")
                    for raw in observations
                    if raw.get("product_family_sha256")
                }
                contract_security_type = str(
                    contract.get("security_type")
                    or contract.get("secType")
                    or ""
                ).upper()
                contract_venue = str(contract.get("exchange") or "").upper()
                contract_representation = (
                    "BAG" if contract_security_type == "BAG" else "DIRECT"
                )
                durable_family_matches = [
                    family_sha
                    for family_sha, capability in capability_by_sha.items()
                    if str(
                        (capability.get("family") or {}).get("security_type")
                        or ""
                    ).upper()
                    == contract_security_type
                    and str(
                        (capability.get("family") or {}).get("venue_or_routing")
                        or ""
                    ).upper()
                    == contract_venue
                    and str(
                        (capability.get("family") or {}).get("order_representation")
                        or ""
                    ).upper()
                    == contract_representation
                ]
                if len(durable_family_matches) == 1:
                    observed_families.add(durable_family_matches[0])
                fresh_mark_available = contract_id not in unmarked
                manageable = bool(
                    fresh_mark_available
                    and (
                        explicitly_manageable
                        or (
                            owner_sleeve == CapitalSleeve.REGULAR_SLEEVE.value
                            and session_open
                        )
                        or observed_families.intersection(continuous_eligible_families)
                    )
                )
                management_eligibility[str(contract_id)] = {
                    "status": "PASS" if manageable else "BLOCK",
                    "reason_codes": (
                        []
                        if manageable
                        else (
                            ["FRESH_MARK_REQUIRED"]
                            if not fresh_mark_available
                            else ["INSTRUMENT_NOT_CURRENTLY_MANAGEABLE"]
                        )
                    ),
                    "capital_sleeve": owner_sleeve,
                    "contract_identity_sha256": item.get("contract_identity_sha256"),
                }
        redacted_account = {
            key: value
            for key, value in account.items()
            if key.lower() not in {"account", "account_id", "account_code"}
        }
        equity_valuations = {
            name: authoritative_sleeve_equity(canonical_ledger.get(name) or {})
            for name in ("regular", "continuous")
        }
        for name, eligibility in (
            ("regular", regular_entry_eligibility),
            ("continuous", continuous_entry_eligibility),
        ):
            valuation_reasons = list(equity_valuations[name].reason_codes)
            if (canonical_ledger.get(name) or {}).get("valuation_status") == "UNAVAILABLE":
                valuation_reasons.append("SLEEVE_FRESH_VALUATION_REQUIRED")
            if valuation_reasons:
                eligibility["status"] = "BLOCK"
                eligibility["reason_codes"] = list(dict.fromkeys(
                    [*eligibility.get("reason_codes", []), *valuation_reasons]
                ))

        def model_facing_sleeve(name: str) -> dict[str, Any]:
            ledger_view = {
                key: value
                for key, value in dict(canonical_ledger.get(name) or {}).items()
                if key not in _NON_AUTHORITATIVE_SLEEVE_ACCOUNTING_FIELDS
            }
            valuation = equity_valuations[name]
            allocation = Decimal(str(ledger_view.get("allocation_usd") or "0"))
            return {
                **ledger_view,
                "equity_usd": (
                    None if valuation.equity_usd is None else str(valuation.equity_usd)
                ),
                "equity_status": valuation.status,
                "equity_reason_codes": list(valuation.reason_codes),
                "equity_formula": valuation.formula,
                "cash_usd": str(valuation.cash_usd),
                "positions_market_value_usd": str(valuation.positions_market_value_usd),
                "available_capital_usd": (
                    None
                    if valuation.available_capital_usd is None
                    else str(valuation.available_capital_usd)
                ),
                "net_pnl_vs_allocation_usd": (
                    None
                    if valuation.equity_usd is None
                    else str(valuation.equity_usd - allocation)
                ),
            }

        portfolio = {
            "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
            "paper_selection_policy": PAPER_SELECTION_POLICY,
            "sleeve_authority_sha256": {},
            "sleeves": {
                name: model_facing_sleeve(name)
                for name in ("regular", "continuous")
            },
            "execution_economics": execution_break_even_economics(
                {
                    CapitalSleeve.REGULAR_SLEEVE.value: equity_valuations["regular"].available_capital_usd,
                    CapitalSleeve.CONTINUOUS_SLEEVE.value: equity_valuations["continuous"].available_capital_usd,
                },
                observed_commissions=self._observed_sleeve_commissions(),
                as_of_utc=utc_now(),
            ),
            "measurement_segment": self._measurement_segment_context(equity_valuations),
            "transition_phase": transition_phase,
            "transition_target_sha256": transition_target_sha256,
            "writer_binding_sha256": writer_binding_sha256,
            "entry_eligibility": {
                CapitalSleeve.REGULAR_SLEEVE.value: regular_entry_eligibility,
                CapitalSleeve.CONTINUOUS_SLEEVE.value: continuous_entry_eligibility,
            },
            "management_eligibility": management_eligibility,
            "aggregate_currency_balances": ledger.get(
                "aggregate_currency_balances", []
            ),
            "account_observation": {
                "authority": False,
                "account_state": redacted_account,
                "positions": account_positions,
                "open_orders": account_orders,
                "position_count": len(account_positions),
                "open_order_count": len(account_orders),
            },
            "reconciliation": dict(reconciliation),
            "new_entries_enabled": any(
                item["status"] == "PASS"
                for item in (
                    regular_entry_eligibility,
                    continuous_entry_eligibility,
                )
            ),
            "market_data_advisories": list(mark_reason_codes),
        }
        from .multi_universe_authority import MultiUniverseAuthorityStore

        if getattr(self, "db", None) is not None:
            authority_store = MultiUniverseAuthorityStore(self.db)
            for sleeve in (CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE):
                authority = authority_store.sleeve_authority(sleeve)
                if authority is not None:
                    portfolio["sleeve_authority_sha256"][sleeve.value] = authority.sha256
        ownership = {
            **ownership_projection,
            "contract_sleeves": contract_sleeves,
        }
        capability_snapshot = {
            "families": capabilities,
            "executable_family_sha256": executable_family_sha256,
            "authenticated_sessions": authenticated_sessions,
        }
        return portfolio, ownership, capability_snapshot

    def _multi_universe_transition_context(self) -> dict[str, Any]:
        row = self.db.execute(
            "SELECT phase,payload_json FROM successor_transition_events "
            "ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return {
                "phase": TransitionPhase.PREPARED.value,
                "target_sha256": None,
                "writer_binding_sha256": None,
            }
        try:
            payload = json.loads(str(row[1]))
            target = dict(payload.get("target") or {})
            phase = TransitionPhase(str(row[0])).value
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise AutonomousStateBuildError("TRANSITION_PROJECTION_AMBIGUOUS") from exc
        return {
            "phase": phase,
            "target_sha256": payload.get("target_sha256"),
            "writer_binding_sha256": target.get("writer_binding_sha256"),
        }

    def _complete_pending_canary_economics(self) -> None:
        from .canary_broker_accounting import CanaryBrokerAccounting

        if self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='canary_authorization_events'").fetchone() is None:
            return
        if self.db.execute("SELECT 1 FROM canary_authorization_events WHERE event_type='CANARY_ECONOMICS_BASELINE' LIMIT 1").fetchone() is None:
            return
        if self.db.connection.in_transaction:
            raise AutonomousStateBuildError('CANARY_ECONOMICS_NETWORK_TRANSACTION_FORBIDDEN')
        files = self.db.execute('PRAGMA database_list').fetchall()
        path = next((row[2] for row in files if row[1] == 'main'), '')
        if not path:
            raise AutonomousStateBuildError('CANARY_ECONOMICS_DATABASE_PATH_REQUIRED')
        accounting = CanaryBrokerAccounting(path)
        pending = accounting.pending_flat_request()
        if pending is not None:
            broker = self.toolbox._connect()
            try:
                accounting.complete_pending_with_broker(pending, broker)
            finally:
                broker.disconnect()

    def _reconcile_canary_legs(
        self, store, projection, entry_ref, member_ids, exit_members, positions,
        broker_positions, open_orders, snapshot_reconciled,
    ) -> None:
        """Reconcile registered option executions by leg. Never net different contracts."""
        directive = projection.directive
        previous = store.latest_evidence(directive.canary_id)
        def transition(state, details):
            if projection.state != state or any(previous.get(k) != v for k, v in details.items()):
                store.append_transition(directive.canary_id, state,
                                        capital_sleeve=directive.capital_sleeve, evidence=details)

        entries = dict.fromkeys(member_ids, Decimal(0))
        exits = entries.copy()
        seen = {}
        try:
            for fill in self._latest_executions:
                ref = fill.get("orderRef")
                if ref != entry_ref and ref not in exit_members:
                    continue
                contract = fill["contract"]
                if contract.get("secType") == "BAG":
                    continue  # Parent execution is not an option position.
                member = int(contract["conId"])
                qty = Decimal(str(fill["quantity"]))
                key = fill["execution_id_hash"]
                if (not key or member not in member_ids or contract.get("secType") != "OPT"
                        or (ref != entry_ref and exit_members[ref] != member)
                        or not self._registered_fill(fill)):
                    raise ValueError("unverified execution")
                signed = qty if fill["side"] == "BUY" else -qty
                identity = (ref, member, signed)
                if key in seen:
                    if seen[key] != identity:
                        raise ValueError("conflicting execution identifier")
                    continue
                seen[key] = identity
                totals = entries if ref == entry_ref else exits
                totals[member] += signed
            net = {i: entries[i] + exits[i] for i in member_ids}
            if any(exits[i] and (entries[i] * exits[i] >= 0 or abs(exits[i]) > abs(entries[i]))
                   for i in member_ids):
                raise ValueError("unmatched exit")
            def observed(rows, broker):
                result = {}
                for item in rows:
                    i = int(item["contract"]["conId"] if broker else item["contract_id"])
                    if i not in member_ids:
                        continue
                    if i in result:
                        raise ValueError("duplicate position")
                    result[i] = Decimal(str(item["position"] if broker else item["quantity"]))
                return {i: result.get(i, Decimal(0)) for i in member_ids}
            if observed(positions, False) != net or (
                broker_positions is not None and observed(broker_positions, True) != net
            ):
                raise ValueError("broker and ledger positions disagree with executions")
        except (ArithmeticError, KeyError, TypeError, ValueError) as exc:
            if projection.state != PhysicalCanaryState.UNCERTAIN:
                transition(PhysicalCanaryState.UNCERTAIN, {
                    "reason_code": "PHYSICAL_CANARY_LEG_EVIDENCE_UNRESOLVED", "detail": str(exc),
                    "managed_leg_id": None,
                })
            return
        # A one-shot begins account-flat. No new position action while orders are working.
        if open_orders or not snapshot_reconciled:
            if projection.state == PhysicalCanaryState.ACTIVE_MANAGEMENT and previous.get("managed_leg_id") is not None:
                transition(projection.state, {"managed_leg_id": None})
            return
        quantities = {str(i): str(net[i]) for i in sorted(member_ids)}
        open_members = [i for i in sorted(member_ids) if net[i]]
        details = {"leg_net_quantities": quantities, "fill_count": len(seen),
                   "entry_leg_quantities": {str(i): str(q) for i, q in entries.items()},
                   "exit_leg_quantities": {str(i): str(q) for i, q in exits.items()}}
        if open_members:
            # Cover outstanding shorts before selling the protective long option.
            details["managed_leg_id"] = next((i for i in open_members if net[i] < 0), open_members[0])
            transition(PhysicalCanaryState.ACTIVE_MANAGEMENT, details)
        elif all(entries.values()) and all(exits.values()) and seen:
            details.update(managed_leg_id=None, net_quantity="0", broker_open_order_count=0)
            if projection.state == PhysicalCanaryState.BROKER_BOUND:
                transition(PhysicalCanaryState.ACTIVE_MANAGEMENT, details)
            transition(PhysicalCanaryState.FLAT_RECONCILED, details)

    def _reconcile_physical_canary_lifecycle(
        self,
        *,
        open_orders: list[dict[str, Any]],
        positions: list[dict[str, Any]],
        broker_positions: list[dict[str, Any]] | None = None,
        account_orders: list[dict[str, Any]] | None = None,
        snapshot_reconciled: bool = True,
    ) -> None:
        store = PhysicalCanaryStore(self.db)
        projection = store.active()
        if projection is None or projection.state not in {
            PhysicalCanaryState.BROKER_BOUND,
            PhysicalCanaryState.ACTIVE_MANAGEMENT,
            PhysicalCanaryState.UNCERTAIN,
        }:
            return
        evidence = store.latest_evidence(projection.directive.canary_id)
        order_ref = str(evidence.get("order_ref") or "")
        contract = evidence.get("contract") or {}
        if not isinstance(contract, dict):
            contract = {}
        contract_id = int(contract.get("conId") or 0)
        is_bag = contract.get("secType") == "BAG"
        legs = contract.get("comboLegs") or []
        try:
            member_ids = {int(leg["conId"]) for leg in legs} if is_bag else {contract_id}
        except (TypeError, KeyError, ValueError):
            member_ids = set()
        if not order_ref or not member_ids or min(member_ids) <= 0 or (is_bag and (len(member_ids) < 2 or len(member_ids) != len(legs))):
            if projection.state is not PhysicalCanaryState.UNCERTAIN:
                store.append_transition(
                    projection.directive.canary_id,
                    PhysicalCanaryState.UNCERTAIN,
                    capital_sleeve=projection.directive.capital_sleeve,
                    evidence={"reason_code": "PHYSICAL_CANARY_IDENTITY_UNRESOLVED"},
                )
            return
        canary_order_refs = {order_ref}
        exit_members: dict[str, int] = {}
        result_rows = self.db.execute(
            "SELECT decision_cycle_id,payload_json,created_at_utc "
            "FROM trader_results WHERE accepted=1 ORDER BY created_at_utc",
        ).fetchall()
        for decision_cycle_id, payload_json, created_at_utc in result_rows:
            try:
                created_at = datetime.fromisoformat(
                    str(created_at_utc).replace("Z", "+00:00")
                )
                payload = json.loads(str(payload_json))
                position_action = payload.get("position_action") or {}
                candidate_ref = (
                    f"{EXPERIMENT_ORDER_PREFIX}-p-"
                    f"{str(decision_cycle_id)[-12:]}"
                )
                linked = (
                    created_at >= projection.directive.requested_at_utc
                    and str(payload.get("validation") or "") == "PASS"
                    and str(payload.get("decision") or "")
                    in {"CLOSE_POSITION", "REDUCE_POSITION"}
                    and int(position_action.get("contract_id") or 0)
                    in member_ids
                    and (not is_bag or position_action.get("capital_sleeve") == projection.directive.capital_sleeve.value)
                )
            except (json.JSONDecodeError, TypeError, ValueError):
                continue
            if not linked:
                continue
            registry_row = self.db.execute(
                "SELECT 1 FROM experiment_order_registry "
                "WHERE order_ref=? AND contract_id=? LIMIT 1",
                (candidate_ref, int(position_action["contract_id"])),
            ).fetchone()
            if registry_row is not None:
                canary_order_refs.add(candidate_ref)
                exit_members[candidate_ref] = int(position_action["contract_id"])
        if is_bag:
            self._reconcile_canary_legs(
                store, projection, order_ref, member_ids, exit_members, positions, broker_positions,
                open_orders if account_orders is None else account_orders, snapshot_reconciled,
            )
            return
        matching_orders = [
            item
            for item in open_orders
            if str(item.get("orderRef") or "") in canary_order_refs
        ]
        matching_positions = []
        for item in positions:
            try:
                if (
                    int(item.get("contract_id") or 0) == contract_id
                    and Decimal(str(item.get("quantity") or 0)) != 0
                ):
                    matching_positions.append(item)
            except (ArithmeticError, TypeError, ValueError):
                continue
        matching_fills = [
            item
            for item in getattr(self, "_latest_executions", ())
            if str(item.get("orderRef") or "") in canary_order_refs
        ]
        if matching_positions:
            if projection.state is not PhysicalCanaryState.ACTIVE_MANAGEMENT:
                store.append_transition(
                    projection.directive.canary_id,
                    PhysicalCanaryState.ACTIVE_MANAGEMENT,
                    capital_sleeve=projection.directive.capital_sleeve,
                    evidence={
                        "order_ref": order_ref,
                        "contract": contract,
                        "position": matching_positions[0],
                        "partial_or_full_fill_observed": bool(matching_fills),
                    },
                )
            return
        if matching_orders:
            return
        net_quantity = Decimal("0")
        for fill in matching_fills:
            try:
                quantity = Decimal(str(fill.get("quantity") or 0))
            except (ArithmeticError, TypeError, ValueError):
                continue
            side = str(fill.get("side") or "").upper()
            net_quantity += quantity if side in {"BUY", "BOT"} else -quantity
        if matching_fills and net_quantity == 0:
            if projection.state is PhysicalCanaryState.BROKER_BOUND:
                projection = store.append_transition(
                    projection.directive.canary_id,
                    PhysicalCanaryState.ACTIVE_MANAGEMENT,
                    capital_sleeve=projection.directive.capital_sleeve,
                    evidence={
                        "order_ref": order_ref,
                        "contract": contract,
                        "management_inferred_from_balanced_fill_history": True,
                    },
                )
            store.append_transition(
                projection.directive.canary_id,
                PhysicalCanaryState.FLAT_RECONCILED,
                capital_sleeve=projection.directive.capital_sleeve,
                evidence={
                    "order_ref": order_ref,
                    "contract": contract,
                    "fill_count": len(matching_fills),
                    "net_quantity": "0",
                    "broker_open_order_count": 0,
                    "broker_position_quantity": "0",
                },
            )
        elif matching_fills and projection.state is not PhysicalCanaryState.UNCERTAIN:
            store.append_transition(
                projection.directive.canary_id,
                PhysicalCanaryState.UNCERTAIN,
                capital_sleeve=projection.directive.capital_sleeve,
                evidence={
                    "reason_code": "PHYSICAL_CANARY_FILL_POSITION_MISMATCH",
                    "order_ref": order_ref,
                    "contract": contract,
                    "net_fill_quantity": str(net_quantity),
                },
            )

    def build(
        self,
        *,
        trigger: str,
        market_session_state: str = "UNKNOWN",
        benchmark_state: dict[str, Any] | None = None,
    ) -> TraderInputBundle:
        if self.sleeve_ledger_store is not None:
            self._complete_pending_canary_economics()
        execution_reasons = self._sync_executions()
        mark_reasons = self._mark_open_positions()
        ledger_state = self.ledger.project()
        account = self._tool(ResearchTool.ACCOUNT_STATE)
        broker_positions = self._tool(ResearchTool.POSITIONS)
        open_orders = self._tool(ResearchTool.OPEN_ORDERS)
        reconciliation = self._reconcile(ledger_state, broker_positions)
        if self.sleeve_ledger_store is not None:
            reconciliation = self._sync_and_reconcile_v4(
                account=account,
                broker_positions=broker_positions,
                open_orders=open_orders,
            )
            mark_reasons.extend(getattr(self, "_extra_mark_reasons", []))
        state_reasons = list(execution_reasons)
        if self.sleeve_ledger_store is None:
            state_reasons.extend(mark_reasons)
        elif mark_reasons:
            reconciliation["advisory_reason_codes"] = list(mark_reasons)
        if state_reasons:
            reconciliation["status"] = "BLOCK"
            reconciliation["reason_codes"] = list(
                dict.fromkeys(
                    list(reconciliation.get("reason_codes", [])) + state_reasons
                )
            )
        now = self._broker_now(account)
        clock = self._clock(now)

        isolated_orders = [
            item
            for item in open_orders.get("open_orders", []) or []
            if str(item.get("orderRef") or "").startswith("codex-ibkr-paper-30d-")
        ]
        isolated_positions = [
            {
                "contract_id": item.contract_id,
                "symbol": item.symbol,
                "sec_type": item.sec_type,
                "multiplier": str(item.multiplier),
                "quantity": str(item.quantity),
                "average_cost": str(item.average_cost),
                "mark": str(item.mark),
                "market_value": str(item.market_value),
            }
            for item in ledger_state.positions
        ]
        self._reconcile_physical_canary_lifecycle(
            open_orders=isolated_orders, positions=isolated_positions,
            broker_positions=broker_positions["positions"],
            account_orders=open_orders["open_orders"],
            snapshot_reconciled=reconciliation.get("status") == "PASS",
        )

        kill_switch_state = self.kill_switch_store.current()
        decision_class = (
            DecisionClass.OPEN_POSITION_MANAGEMENT
            if trigger == "POSITION_EVENT"
            else DecisionClass.NEW_TRADE
        )
        if self.runtime_market_gate is None:
            market_gate = {
                "gate_status": "BLOCK",
                "reason_codes": ["EXPECTED_PAPER_IDENTITY_REQUIRED_FOR_MARKET_GATE"],
            }
        else:
            market_gate = self.runtime_market_gate.evaluate(decision_class)
        projected_benchmark_state = dict(benchmark_state or {})
        process_observation = self._process_observation(
            positions_snapshot=isolated_positions,
            equity=ledger_state.equity,
        )
        projected_benchmark_state["autonomous_process_observation"] = (
            process_observation
        )
        multi_sleeve_portfolio = None
        contract_ownership_snapshot = None
        product_capability_snapshot = None
        if self.sleeve_ledger_store is not None:
            transition = self._multi_universe_transition_context()
            session_evidence: dict[str, Any] = {}
            if self.session_evidence_reader is not None:
                try:
                    session_evidence = dict(self.session_evidence_reader() or {})
                except Exception:
                    session_evidence = {}
            market_session_state = _resolved_market_session_state(
                market_session_state, session_evidence
            )
            regular_session_open = (
                market_session_state.upper() == "REGULAR"
                or str(session_evidence.get("session") or "").upper() == "REGULAR"
            )
            market_gate_pass = market_gate.get("gate_status") == "PASS"
            (
                multi_sleeve_portfolio,
                contract_ownership_snapshot,
                product_capability_snapshot,
            ) = self._multi_sleeve_context(
                reconciliation=reconciliation,
                account=account,
                broker_positions=broker_positions,
                open_orders=open_orders,
                transition_phase=str(transition["phase"]),
                transition_target_sha256=transition["target_sha256"],
                writer_binding_sha256=transition["writer_binding_sha256"],
                family_sessions=(session_evidence.get("family_sessions") or {}),
                regular_entry_open=market_gate_pass and regular_session_open,
                regular_session_open=regular_session_open,
                regular_market_gate_reason_codes=tuple(
                    str(reason)
                    for reason in (market_gate.get("reason_codes") or ())
                ),
                unmarked_contract_ids={
                    int(reason.rsplit(":", 1)[-1])
                    for reason in mark_reasons
                    if reason.startswith(("MARK_QUOTE_FAILED:", "MARK_QUOTE_INVALID:"))
                    and reason.rsplit(":", 1)[-1].isdigit()
                },
                mark_reason_codes=tuple(mark_reasons),
            )
            process_observation["instrument_family_coverage"] = (
                self._instrument_family_coverage(
                    process_observation,
                    product_capability_snapshot,
                )
            )
        experiment_subledger_snapshot, broker_account_snapshot, risk_snapshot = (
            self._economic_bundle_fields(account, ledger_state, multi_sleeve_portfolio)
        )
        effective_market_gate = _effective_market_data_snapshot(
            market_gate, multi_sleeve_portfolio
        )
        return TraderInputBundle(
            decision_cycle_id=f"cycle-{new_uuid7()}",
            utc_timestamp=clock["now_utc"],
            market_session_state=market_session_state,
            reconciliation_receipt=reconciliation,
            experiment_subledger_snapshot=experiment_subledger_snapshot,
            broker_account_snapshot=broker_account_snapshot,
            positions_snapshot=isolated_positions,
            open_orders_snapshot=isolated_orders,
            risk_snapshot=risk_snapshot,
            kill_switch_state=kill_switch_state,
            market_data_snapshot={
                **effective_market_gate,
                "scope": "runtime_frozen_policy_and_fresh_ibkr_quotes",
                "specific_contract_data_validated_on_demand": True,
            },
            candidate_screen_results=[],
            relevant_previous_immutable_decisions=self._previous_decisions(),
            process_policy_version="AUTONOMOUS_RESEARCH_V1",
            execution_realism_version="IBKR_PAPER_WHATIF_AND_PAPER_EXECUTION_V1",
            benchmark_state=projected_benchmark_state,
            experiment_clock=clock,
            continuity_context=self._continuity_context(
                clock,
                open_orders_snapshot=isolated_orders,
                positions_snapshot=isolated_positions,
            ),
            multi_sleeve_portfolio=multi_sleeve_portfolio,
            contract_ownership_snapshot=contract_ownership_snapshot,
            product_capability_snapshot=product_capability_snapshot,
        )
