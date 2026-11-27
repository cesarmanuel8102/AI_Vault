"""Concrete production composition for Continuity V3 in IBKR PAPER."""

from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Mapping

from .broker_write_coordinator import BrokerCommandType, BrokerWriteCoordinator
from .canonical import canonical_bytes, sha256_json
from .continuity_store import ContinuityStore, ContinuityStoreError
from .ibkr_readonly import expected_identity_hash
from .multi_universe_models import (
    CapitalSleeve,
    ProductFamilyKey,
    REGULAR_DAY1_PRODUCT_FAMILY,
    TransitionPhase,
    continuous_new_entries_allowed,
    regular_new_entries_allowed,
)
from .multi_universe_transition import MultiUniverseTransitionCoordinator
from .persistence import Database
from .repositories import utc_now
from .types import new_uuid7

WRITER_CLIENT_ID = 19761
OBSERVER_CLIENT_ID = 19762
IBKR_CONNECT_TIMEOUT_SECONDS = 15.0
DEFAULT_SMTP_CONFIG = Path("Secrets/email_alerts.env")


class ProductionRuntimeConfigurationError(RuntimeError):
    pass


def _uses_inherited_regular_day1_capability(
    sleeve: CapitalSleeve, family: ProductFamilyKey
) -> bool:
    """Match the regular execution path already exposed in decision bundles."""

    return (
        sleeve is CapitalSleeve.REGULAR_SLEEVE
        and family == REGULAR_DAY1_PRODUCT_FAMILY
    )


@dataclass(frozen=True)
class MultiUniverseRuntimeAuthority:
    """DB-derived launch authority shared by the one successor runtime graph."""

    schema: str
    transition_phase: str
    supervision_binding_sha256: str
    continuous_authority_sha256: str
    entry_authority_mode: str
    writer_start_allowed: bool
    management_actions_allowed: bool
    continuity_actions_allowed: bool
    new_regular_entries_allowed: bool
    new_continuous_entries_allowed: bool
    legacy_predecessor_allowed: bool


def _is_sha256(value: Any) -> bool:
    return bool(
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def normalize_multi_universe_launch_authority(
    decision: Mapping[str, Any],
) -> MultiUniverseRuntimeAuthority:
    """Reject caller-shaped authority and freeze the DB-derived decision."""

    payload = dict(decision)
    if payload.get("schema") != "MULTI_UNIVERSE_LAUNCH_DECISION_V1":
        raise ProductionRuntimeConfigurationError(
            "MULTI_UNIVERSE_LAUNCH_AUTHORITY_INVALID"
        )
    if not _is_sha256(payload.get("supervision_binding_sha256")):
        raise ProductionRuntimeConfigurationError("SUPERVISION_BINDING_AMBIGUOUS")
    if not _is_sha256(payload.get("continuous_authority_sha256")):
        raise ProductionRuntimeConfigurationError(
            "CONTINUOUS_ENTRY_AUTHORITY_AMBIGUOUS"
        )
    if payload.get("legacy_predecessor_allowed") is not False:
        raise ProductionRuntimeConfigurationError("PREDECESSOR_REACTIVATION_ATTEMPT")
    if payload.get("writer_start_allowed") is not True:
        raise ProductionRuntimeConfigurationError("SUCCESSOR_WRITER_AUTHORITY_REQUIRED")
    boolean_fields = (
        "management_actions_allowed",
        "continuity_actions_allowed",
        "new_regular_entries_allowed",
        "new_continuous_entries_allowed",
    )
    if any(type(payload.get(field)) is not bool for field in boolean_fields):
        raise ProductionRuntimeConfigurationError(
            "MULTI_UNIVERSE_LAUNCH_AUTHORITY_INVALID"
        )

    phase = str(payload.get("transition_phase") or "")
    mode = str(payload.get("entry_authority_mode") or "")
    phases = {
        "SUCCESSOR_COMMITTED",
        "SUPERVISION_BOUND",
        "CANARY_EXCLUSIVE",
        "CANARY_PASS",
        "RUNTIME_BOUND",
        "DUAL_SLEEVE_ACTIVE",
        "ACTIVE",
    }
    if phase not in phases:
        raise ProductionRuntimeConfigurationError("SUCCESSOR_TRANSITION_NOT_ELIGIBLE")
    regular_entries = regular_new_entries_allowed(phase)
    continuous_entries = continuous_new_entries_allowed(phase)
    expected_mode = (
        "CANARY_EXCLUSIVE"
        if phase == "CANARY_EXCLUSIVE"
        else (
            "NORMAL"
            if phase in {"ACTIVE", "DUAL_SLEEVE_ACTIVE"}
            else "REGULAR_ONLY" if regular_entries else "FROZEN"
        )
    )
    if mode != expected_mode and mode != "UNCERTAIN_FREEZE":
        raise ProductionRuntimeConfigurationError("ENTRY_AUTHORITY_PHASE_MISMATCH")
    if mode == "UNCERTAIN_FREEZE" and phase not in {
        "CANARY_EXCLUSIVE",
        "CANARY_PASS",
        "RUNTIME_BOUND",
        "DUAL_SLEEVE_ACTIVE",
        "ACTIVE",
    }:
        raise ProductionRuntimeConfigurationError("ENTRY_AUTHORITY_PHASE_MISMATCH")
    if mode == "UNCERTAIN_FREEZE":
        regular_entries = False
        continuous_entries = False
    if bool(payload.get("new_regular_entries_allowed")) is not regular_entries:
        raise ProductionRuntimeConfigurationError("ENTRY_AUTHORITY_PHASE_MISMATCH")
    if bool(payload.get("new_continuous_entries_allowed")) and not continuous_entries:
        raise ProductionRuntimeConfigurationError("ENTRY_AUTHORITY_PHASE_MISMATCH")
    phase_order = (
        "SUCCESSOR_COMMITTED",
        "SUPERVISION_BOUND",
        "CANARY_EXCLUSIVE",
        "CANARY_PASS",
        "RUNTIME_BOUND",
        "DUAL_SLEEVE_ACTIVE",
        "ACTIVE",
    )
    management_expected = phase_order.index(phase) >= phase_order.index(
        "SUPERVISION_BOUND"
    )
    if (
        payload.get("management_actions_allowed") is not management_expected
        or payload.get("continuity_actions_allowed") is not management_expected
    ):
        raise ProductionRuntimeConfigurationError("MANAGEMENT_AUTHORITY_PHASE_MISMATCH")

    return MultiUniverseRuntimeAuthority(
        schema="MULTI_UNIVERSE_RUNTIME_AUTHORITY_V1",
        transition_phase=phase,
        supervision_binding_sha256=str(payload["supervision_binding_sha256"]),
        continuous_authority_sha256=str(payload["continuous_authority_sha256"]),
        entry_authority_mode=mode,
        writer_start_allowed=True,
        management_actions_allowed=management_expected,
        continuity_actions_allowed=management_expected,
        new_regular_entries_allowed=regular_entries,
        new_continuous_entries_allowed=bool(
            payload.get("new_continuous_entries_allowed")
        ),
        legacy_predecessor_allowed=False,
    )


def inject_multi_universe_runtime_authority(
    authority: MultiUniverseRuntimeAuthority, *components: Any
) -> None:
    """Attach one immutable authority object to every runtime component."""

    for component in components:
        if component is None:
            raise ProductionRuntimeConfigurationError(
                "MULTI_UNIVERSE_COMPONENT_MISSING"
            )
        existing = getattr(component, "multi_universe_runtime_authority", None)
        if existing is not None and existing is not authority:
            raise ProductionRuntimeConfigurationError(
                "MULTI_UNIVERSE_RUNTIME_AUTHORITY_CONFLICT"
            )
        setattr(component, "multi_universe_runtime_authority", authority)


@dataclass(frozen=True)
class MultiUniverseRuntimeStores:
    """The V4 authorities injected into the existing single runtime graph."""

    ledger: Any
    ownership: Any
    capability: Any
    reconciliation: Any
    transition: Any


class _PathSleeveAuthorityReservationStore:
    """Open the V4 reservation store on the writer thread for each commit."""

    def __init__(self, db_path: Path, snapshot_reader: Any) -> None:
        self.db_path = Path(db_path)
        self.snapshot_reader = snapshot_reader

    def reserve(self, request: Any, broker_evidence: Any, snapshot_reader: Any) -> Any:
        from .persistence import Database
        from .sleeve_execution_authority import SleeveAuthorityReservationStore

        with Database.open(self.db_path) as db:
            return SleeveAuthorityReservationStore(db).reserve(
                request,
                broker_evidence,
                lambda: self.snapshot_reader.read_in_transaction(request, db),
            )


def _database_sleeve_authority_sha256(db: Any, sleeve: Any) -> str:
    from .multi_universe_authority import MultiUniverseAuthorityStore

    authority = MultiUniverseAuthorityStore(db).sleeve_authority(sleeve)
    if authority is None:
        raise ProductionRuntimeConfigurationError("SLEEVE_DATABASE_AUTHORITY_REQUIRED")
    return authority.sha256


def _capital_authority_chain_valid(
    *,
    target: Any,
    roots: Mapping[str, str],
    regular_authority: Any,
    continuous_authority: Any,
    economic_authorization: Any,
    regular_allocation: Decimal,
    continuous_allocation: Decimal,
    now_utc: datetime,
) -> bool:
    """Verify target roots, effective authority, allocations and validity window."""

    if any(
        item is None
        for item in (
            regular_authority,
            continuous_authority,
            economic_authorization,
        )
    ):
        return False
    return bool(
        roots.get(CapitalSleeve.REGULAR_SLEEVE.value)
        == target.regular_sleeve_authority_sha256
        and roots.get(CapitalSleeve.CONTINUOUS_SLEEVE.value)
        == target.continuous_sleeve_authority_sha256
        and roots.get("ECONOMIC") == target.economic_risk_authorization_sha256
        and economic_authorization.successor_definition_sha256
        == target.successor_definition_sha256
        and economic_authorization.issued_at_utc <= now_utc
        < economic_authorization.expires_at_utc
        and regular_authority.authorized_principal_usd == regular_allocation
        and continuous_authority.authorized_principal_usd == continuous_allocation
        and economic_authorization.regular_allocation_usd == regular_allocation
        and economic_authorization.extended_allocation_usd == continuous_allocation
    )


class _ProductionSleeveAuthoritySnapshotReader:
    def __init__(
        self,
        db_path: Path,
        config: Any,
        current_adapter_sha256: str,
    ) -> None:
        if len(str(current_adapter_sha256)) != 64 or any(
            char not in "0123456789abcdef" for char in str(current_adapter_sha256)
        ):
            raise ProductionRuntimeConfigurationError("CURRENT_ADAPTER_SHA256_REQUIRED")
        self.db_path = Path(db_path)
        self.config = config
        self.current_adapter_sha256 = str(current_adapter_sha256)

    def __call__(self, request: Any, *, transaction_db: Any | None = None) -> Any:
        from contextlib import nullcontext
        from .contract_ownership import ContractOwnershipStore
        from .coordinated_model_executor import ModelExecutionOperation
        from .multi_universe_models import (
            ProductFamilyKey,
            TransitionPhase,
            TransitionTarget,
        )
        from .persistence import Database
        from .multi_universe_authority import MultiUniverseAuthorityStore
        from .product_capability import ProductFamilyCertificationStore
        from .sleeve_execution_authority import SleeveAuthoritySnapshot
        from .sleeve_ledger import SleeveLedgerStore, authoritative_sleeve_equity

        db_context = (
            nullcontext(transaction_db)
            if transaction_db is not None
            else Database.open(self.db_path)
        )
        with db_context as db:
            ledger = SleeveLedgerStore(db).project(request.capital_sleeve)
            if not ledger.initialized:
                raise ProductionRuntimeConfigurationError("SLEEVE_NOT_INITIALIZED")
            sleeve_authority_sha256 = _database_sleeve_authority_sha256(
                db, request.capital_sleeve
            )
            ownership = ContractOwnershipStore(db).projection()
            family_payload = next(
                (
                    item.get("family")
                    for item in (
                        request.input_bundle.product_capability_snapshot or {}
                    ).get("families", ())
                    if item.get("family_sha256") == request.product_family_sha256
                ),
                None,
            )
            if family_payload is None:
                raise ProductionRuntimeConfigurationError(
                    "PRODUCT_FAMILY_DB_AUTHORITY_REQUIRED"
                )
            family = ProductFamilyKey.model_validate(family_payload)
            inherited_regular_capability = _uses_inherited_regular_day1_capability(
                request.capital_sleeve, family
            )
            capability = None
            if not inherited_regular_capability:
                capability = ProductFamilyCertificationStore(
                    db,
                    current_adapter_sha256=self.current_adapter_sha256,
                ).projection(family)
            row = db.execute(
                "SELECT phase,payload_json FROM successor_transition_events "
                "ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            if row is None:
                raise ProductionRuntimeConfigurationError(
                    "SUCCESSOR_TRANSITION_REQUIRED"
                )
            transition_payload = json.loads(str(row[1]))
            target = TransitionTarget.model_validate(transition_payload.get("target"))
            effective_approved_head = MultiUniverseTransitionCoordinator(
                db
            ).effective_approved_git_head(target)
            if (
                target.successor_epoch_id != request.epoch_id
                or target.successor_definition_sha256
                != str(self.config.target_successor_definition_sha256)
            ):
                raise ProductionRuntimeConfigurationError(
                    "SUCCESSOR_TRANSITION_BINDING_MISMATCH"
                )
            authority_store = MultiUniverseAuthorityStore(db)
            economic = authority_store.economic_authorization()
            regular_authority = authority_store.sleeve_authority(
                CapitalSleeve.REGULAR_SLEEVE
            )
            continuous_authority = authority_store.sleeve_authority(
                CapitalSleeve.CONTINUOUS_SLEEVE
            )
            ledger_store = SleeveLedgerStore(db)
            economic_valid = _capital_authority_chain_valid(
                target=target,
                roots=authority_store.authority_lineage_roots(),
                regular_authority=regular_authority,
                continuous_authority=continuous_authority,
                economic_authorization=economic,
                regular_allocation=ledger_store.project(
                    CapitalSleeve.REGULAR_SLEEVE
                ).allocation_usd,
                continuous_allocation=ledger_store.project(
                    CapitalSleeve.CONTINUOUS_SLEEVE
                ).allocation_usd,
                now_utc=datetime.now(timezone.utc),
            )
            valuation = authoritative_sleeve_equity(ledger)
            equity = (
                valuation.equity_usd
                if valuation.equity_usd is not None
                else Decimal("0")
            )
            proposed = Decimal("0")
            if request.operation.value == "NEW_TRADE":
                proposed = Decimal(str(request.payload.maximum_loss))
            phase = TransitionPhase(str(row[0]))
            phase_index = tuple(TransitionPhase).index(phase)
            supervision_bound = phase_index >= tuple(TransitionPhase).index(
                TransitionPhase.SUPERVISION_BOUND
            )
            regular_entry = bool(
                request.capital_sleeve is CapitalSleeve.REGULAR_SLEEVE
                and regular_new_entries_allowed(phase)
            )
            continuous_entry = bool(
                request.capital_sleeve is CapitalSleeve.CONTINUOUS_SLEEVE
                and continuous_new_entries_allowed(phase)
            )
            entry_authority = (
                "ACTIVE"
                if regular_entry or continuous_entry
                else (
                    "CANARY_ONLY"
                    if phase is TransitionPhase.CANARY_EXCLUSIVE
                    else "FROZEN"
                )
            )
            management = request.operation in {
                ModelExecutionOperation.OPEN_ORDER_ACTION,
                ModelExecutionOperation.POSITION_ACTION,
            }
            contract_id = int(getattr(request.payload, "contract_id", 0) or 0)
            observations = (
                request.input_bundle.open_orders_snapshot
                if request.operation is ModelExecutionOperation.OPEN_ORDER_ACTION
                else request.input_bundle.positions_snapshot
            )
            observed = next(
                (
                    item
                    for item in observations
                    if int(item.get("contract_id") or item.get("con_id") or 0)
                    == contract_id
                ),
                None,
            )
            owner = next(
                (
                    item
                    for item in ownership.active_contracts
                    if item.contract.con_id == contract_id
                ),
                None,
            )
            inherited_position = bool(
                management
                and owner is not None
                and owner.sleeve is request.capital_sleeve
                and (
                    owner.group_id.startswith("inherited-")
                    or bool((observed or {}).get("inherited_position"))
                )
            )
            instrument_management_tradable = bool(
                management
                and observed is not None
                and observed.get("management_tradable") is True
            )
            reconciliation = request.input_bundle.reconciliation_receipt or {}
            return SleeveAuthoritySnapshot(
                capital_sleeve=request.capital_sleeve,
                sleeve_authority_sha256=sleeve_authority_sha256,
                ownership_projection_sha256=ownership.projection_sha256,
                product_family_sha256=(
                    family.sha256
                    if inherited_regular_capability
                    else capability.family_sha256
                ),
                economic_authorization_sha256=economic.sha256,
                transition_target_sha256=target.sha256,
                writer_binding_sha256=target.writer_binding_sha256,
                epoch_id=target.successor_epoch_id,
                approved_head=effective_approved_head,
                account_identity_sha256=target.account_identity_sha256,
                transition_phase=str(row[0]),
                supervision_bound=supervision_bound,
                inherited_position=inherited_position,
                entry_authority=entry_authority,
                instrument_management_tradable=instrument_management_tradable,
                reconciliation_fresh=(
                    reconciliation.get("status") == "PASS"
                    and reconciliation.get("fresh", True) is True
                ),
                paper_only=True,
                family_executable=(
                    True
                    if inherited_regular_capability
                    else capability.executable
                ),
                capability_fresh=(
                    inherited_regular_capability
                    or (
                        capability.expires_at_utc is not None
                        and capability.expires_at_utc > datetime.now(timezone.utc)
                    )
                ),
                ownership_conflict=(
                    ownership.projection_sha256 != request.ownership_projection_sha256
                ),
                economic_authorization_valid=economic_valid,
                equity_usd=equity,
                equity_valuation_fresh=valuation.status == "FRESH",
                reserved_liability_usd=ledger.reserved_liability_usd,
                proposed_maximum_loss_usd=proposed,
                continuity_required=bool(
                    request.input_bundle.continuity_context.get(
                        "authority_contract_required", False
                    )
                ),
                continuity_plan_sha256=request.continuity_plan_sha256,
            )

    def read_in_transaction(self, request: Any, db: Any) -> Any:
        """Re-read every DB authority through the reservation transaction."""

        return self(request, transaction_db=db)


def _compatible_owned_contract(
    observed: Any,
    ownership: Mapping[str, Any],
) -> Mapping[str, Any] | None:
    """Resolve harmless broker enrichment to one durable owned identity."""

    candidates: list[Mapping[str, Any]] = []
    for raw in ownership.get("active_contracts", ()):
        if not isinstance(raw, Mapping) or not isinstance(raw.get("contract"), Mapping):
            continue
        try:
            durable = observed.__class__.model_validate(raw["contract"])
        except Exception:
            continue
        if durable.sha256 == observed.sha256:
            candidates.append(raw)
            continue
        if durable.con_id <= 0 or durable.con_id != observed.con_id:
            continue
        if (
            durable.security_type != observed.security_type
            or durable.currency != observed.currency
            or durable.bag_legs != observed.bag_legs
        ):
            continue
        optional_fields = (
            "primary_exchange",
            "local_symbol",
            "trading_class",
            "multiplier",
        )
        if any(
            getattr(durable, field) not in (None, "")
            and getattr(observed, field) not in (None, "")
            and getattr(durable, field) != getattr(observed, field)
            for field in optional_fields
        ):
            continue
        candidates.append(raw)
    return candidates[0] if len(candidates) == 1 else None


def _sleeve_broker_evidence_collector(
    expected_account_sha256: str,
) -> Callable[[Any, Any, dict[str, Any]], dict[str, Any]]:
    def collect(_broker: Any, request: Any, evidence: dict[str, Any]) -> dict[str, Any]:
        context = dict(evidence.get("model_write_context") or {})
        contract = context.get("canonical_contract")
        contract_sha = None
        broker_contract_sha = None
        parent = None
        ownership_contracts: list[dict[str, Any]] = []
        if contract is not None:
            from .contract_ownership import (
                CanonicalContractIdentity,
                canonical_contract_identity,
            )

            parent = CanonicalContractIdentity.model_validate(contract)
            contract_sha = parent.sha256
            broker_contract_sha = parent.sha256
            ownership_contracts.append(parent.model_dump(mode="json"))
            if parent.security_type == "BAG":
                from ib_insync import Contract

                for leg in parent.bag_legs:
                    details = list(
                        _broker.reqContractDetails(Contract(conId=leg.con_id))
                    )
                    if len(details) != 1:
                        raise RuntimeError("BAG_LEG_CONTRACT_IDENTITY_UNCERTAIN")
                    resolved = details[0].contract
                    identity = canonical_contract_identity(
                        {
                            "conId": int(getattr(resolved, "conId", 0) or 0),
                            "secType": str(getattr(resolved, "secType", "") or ""),
                            "currency": str(getattr(resolved, "currency", "") or ""),
                            "exchange": str(getattr(resolved, "exchange", "") or ""),
                            "primaryExchange": str(
                                getattr(resolved, "primaryExchange", "") or ""
                            )
                            or None,
                            "localSymbol": str(
                                getattr(resolved, "localSymbol", "") or ""
                            )
                            or None,
                            "tradingClass": str(
                                getattr(resolved, "tradingClass", "") or ""
                            )
                            or None,
                            "multiplier": str(getattr(resolved, "multiplier", "") or "")
                            or None,
                        }
                    )
                    if identity.con_id != leg.con_id:
                        raise RuntimeError("BAG_LEG_CONTRACT_IDENTITY_MISMATCH")
                    ownership_contracts.append(identity.model_dump(mode="json"))
        bundle = getattr(request, "input_bundle", None)
        portfolio = (
            dict(getattr(bundle, "multi_sleeve_portfolio", None) or {})
            if bundle is not None
            else {}
        )
        ownership = (
            dict(getattr(bundle, "contract_ownership_snapshot", None) or {})
            if bundle is not None
            else {}
        )
        reconciliation = (
            dict(getattr(bundle, "reconciliation_receipt", None) or {})
            if bundle is not None
            else {}
        )
        owned_sleeve = None
        if parent is not None:
            owned = _compatible_owned_contract(parent, ownership)
            if owned is not None:
                durable = CanonicalContractIdentity.model_validate(owned["contract"])
                contract = durable.model_dump(mode="json")
                contract_sha = durable.sha256
                owned_sleeve = owned.get("sleeve")
        if (
            contract_sha is not None
            and owned_sleeve is None
            and not ownership.get("active_contracts")
        ):
            owned_sleeve = (ownership.get("contract_sleeves") or {}).get(contract_sha)
        payload_contract_id = int(
            getattr(getattr(request, "payload", None), "contract_id", 0) or 0
        )
        management_identity_match = bool(
            contract is not None
            and (
                payload_contract_id == 0
                or int(contract.get("con_id") or contract.get("conId") or 0)
                == payload_contract_id
            )
        )
        quote = dict(context.get("trade_contract_market_data") or {})
        try:
            bid = Decimal(str(quote.get("bid")))
            ask = Decimal(str(quote.get("ask")))
            instrument_management_tradable = bool(
                quote.get("success") is True
                and quote.get("market_data_type") == 1
                and bid.is_finite()
                and ask.is_finite()
                and bid > 0
                and ask > 0
                and ask >= bid
            )
        except Exception:
            instrument_management_tradable = False
        return {
            "paper_only": True,
            "fresh": True,
            "account_identity_sha256": expected_account_sha256,
            "transition_target_sha256": portfolio.get("transition_target_sha256"),
            "writer_binding_sha256": portfolio.get("writer_binding_sha256"),
            "reconciliation_status": reconciliation.get("status"),
            "owned_contract_sleeve": owned_sleeve,
            "management_identity_match": management_identity_match,
            "instrument_management_tradable": instrument_management_tradable,
            "possible_live_connection": False,
            "contract_identity_sha256": contract_sha,
            "broker_contract_identity_sha256": broker_contract_sha,
            "canonical_contract": contract,
            "ownership_contracts": ownership_contracts,
            "order_ref": str(context.get("order_ref") or ""),
            "observed_at_utc": datetime.now(timezone.utc),
            "production_authority_sha256": (
                evidence.get("production_authority") or {}
            ).get("authority_snapshot_sha256"),
            "request_sha256": request.sha256,
        }

    return collect


def build_multi_universe_runtime_stores(
    db: Any, *, current_adapter_sha256: str
) -> MultiUniverseRuntimeStores:
    from .contract_ownership import ContractOwnershipStore
    from .multi_universe_transition import MultiUniverseTransitionCoordinator
    from .product_capability import ProductFamilyCertificationStore
    from .sleeve_ledger import SleeveLedgerStore
    from .sleeve_reconciliation import SleeveReconciler

    return MultiUniverseRuntimeStores(
        ledger=SleeveLedgerStore(db),
        ownership=ContractOwnershipStore(db),
        capability=ProductFamilyCertificationStore(
            db, current_adapter_sha256=current_adapter_sha256
        ),
        reconciliation=SleeveReconciler(),
        transition=MultiUniverseTransitionCoordinator(db),
    )


def validate_multi_universe_runtime_topology(
    *,
    providers: tuple[Any, ...],
    service_loops: tuple[Any, ...],
    coordinators: tuple[Any, ...],
    writers: tuple[Any, ...],
    write_capable_client_ids: tuple[int, ...],
    execution_locks: tuple[Any, ...],
    stores: MultiUniverseRuntimeStores,
    direct_executor_selected: bool,
) -> dict[str, Any]:
    counts = {
        "providers": len(providers),
        "service_loops": len(service_loops),
        "coordinators": len(coordinators),
        "writers": len(writers),
        "write_capable_clients": len(write_capable_client_ids),
        "execution_locks": len(execution_locks),
    }
    reasons: list[str] = []
    checks = (
        (counts["providers"] == 1, "PROVIDER_COUNT_INVALID"),
        (counts["service_loops"] == 1, "SERVICE_LOOP_COUNT_INVALID"),
        (counts["coordinators"] == 1, "COORDINATOR_COUNT_INVALID"),
        (counts["writers"] == 1, "WRITER_COUNT_INVALID"),
        (counts["write_capable_clients"] == 1, "WRITE_CLIENT_COUNT_INVALID"),
        (counts["execution_locks"] == 1, "EXECUTION_LOCK_COUNT_INVALID"),
        (not direct_executor_selected, "DIRECT_EXECUTOR_FORBIDDEN"),
    )
    reasons.extend(reason for valid, reason in checks if not valid)
    if write_capable_client_ids and write_capable_client_ids != (WRITER_CLIENT_ID,):
        reasons.append("WRITE_CLIENT_IDENTITY_INVALID")
    if (
        writers
        and int(getattr(writers[0], "execution_client_id", -1)) != WRITER_CLIENT_ID
    ):
        reasons.append("WRITER_CLIENT_IDENTITY_INVALID")
    store_names = tuple(
        name
        for name in (
            "ledger",
            "ownership",
            "capability",
            "reconciliation",
            "transition",
        )
        if getattr(stores, name, None) is not None
    )
    if len(store_names) != 5:
        reasons.append("MULTI_UNIVERSE_STORE_INJECTION_INCOMPLETE")
    return {
        "schema": "MULTI_UNIVERSE_RUNTIME_TOPOLOGY_V1",
        "status": "PASS" if not reasons else "BLOCK",
        "reason_codes": list(dict.fromkeys(reasons)),
        "authority_counts": counts,
        "injected_stores": store_names,
        "writer_client_id": WRITER_CLIENT_ID,
        "observer_client_id": OBSERVER_CLIENT_ID,
        "legacy_direct_executor_selected": direct_executor_selected,
    }


def inject_multi_universe_runtime_stores(
    stores: MultiUniverseRuntimeStores, *components: Any
) -> None:
    """Bind the same V4 authority graph to every component in the one runtime."""

    for component in components:
        if component is None:
            raise ProductionRuntimeConfigurationError(
                "MULTI_UNIVERSE_COMPONENT_MISSING"
            )
        existing = getattr(component, "multi_universe_stores", None)
        if existing is not None and existing is not stores:
            raise ProductionRuntimeConfigurationError(
                "MULTI_UNIVERSE_STORE_BINDING_CONFLICT"
            )
        setattr(component, "multi_universe_stores", stores)


def validate_production_runtime_configuration(config: Any) -> dict[str, Path]:
    repo_root = Path(config.repo_root).resolve()
    smtp_config = repo_root / DEFAULT_SMTP_CONFIG
    if not smtp_config.is_file():
        raise ProductionRuntimeConfigurationError(
            "EXTERNAL_ALERT_CONFIGURATION_MISSING"
        )
    return {"smtp_config": smtp_config}


def build_ibkr_session_factory(
    *,
    host: str,
    port: int,
    expected_account_hash: str,
    client_id: int,
    read_only: bool,
    ib_factory: Callable[[], Any] | None = None,
) -> Callable[[], Any]:
    if client_id not in {WRITER_CLIENT_ID, OBSERVER_CLIENT_ID}:
        raise ProductionRuntimeConfigurationError("IBKR_CLIENT_ID_NOT_AUTHORIZED")
    if read_only is not (client_id == OBSERVER_CLIENT_ID):
        raise ProductionRuntimeConfigurationError("IBKR_CLIENT_MODE_MISMATCH")
    if len(expected_account_hash) != 64:
        raise ProductionRuntimeConfigurationError("PAPER_ACCOUNT_HASH_INVALID")

    def create() -> Any:
        if ib_factory is None:
            from ib_insync import IB

            broker = IB()
        else:
            broker = ib_factory()
        try:
            if hasattr(broker, "RequestTimeout"):
                broker.RequestTimeout = IBKR_CONNECT_TIMEOUT_SECONDS
            broker.connect(
                host,
                int(port),
                clientId=client_id,
                timeout=IBKR_CONNECT_TIMEOUT_SECONDS,
                readonly=read_only,
            )
            if broker.isConnected() is not True:
                raise ConnectionError("IBKR_PAPER_CONNECTION_FAILED")
            accounts = tuple(str(value) for value in broker.managedAccounts())
            if len(accounts) != 1 or not accounts[0].upper().startswith("DU"):
                raise PermissionError("SINGLE_PAPER_ACCOUNT_REQUIRED")
            if expected_identity_hash(accounts[0]) != expected_account_hash:
                raise PermissionError("PAPER_ACCOUNT_IDENTITY_MISMATCH")
            broker.client_id = client_id
            broker.read_only = read_only
            broker.all_order_visibility = True
            return broker
        except BaseException:
            try:
                broker.disconnect()
            except Exception:
                pass
            raise

    return create


def create_broker_write_coordinator() -> BrokerWriteCoordinator:
    return BrokerWriteCoordinator()


def create_continuity_store(db: Any) -> ContinuityStore:
    return ContinuityStore(db)


def _current_head(repo_root: Path) -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()


def _accepted_result_sha256(db_path: Path, invocation_id: str) -> str:
    from .persistence import Database

    with Database.open(db_path) as db:
        row = db.execute(
            "SELECT accepted,payload_sha256 FROM trader_results "
            "WHERE invocation_id=? ORDER BY rowid DESC LIMIT 1",
            (invocation_id,),
        ).fetchone()
    if row is None or int(row[0]) != 1:
        raise ProductionRuntimeConfigurationError("ACCEPTED_RESULT_NOT_DURABLE")
    return str(row[1])


def _invocation_id(db_path: Path, decision_cycle_id: str) -> str:
    from .persistence import Database

    with Database.open(db_path) as db:
        row = db.execute(
            "SELECT invocation_id FROM trader_invocations "
            "WHERE decision_cycle_id=? ORDER BY rowid DESC LIMIT 1",
            (decision_cycle_id,),
        ).fetchone()
    if row is None:
        raise ProductionRuntimeConfigurationError("INVOCATION_ID_NOT_DURABLE")
    return str(row[0])


def _sequence_allocator(coordinator: BrokerWriteCoordinator) -> Callable[[], int]:
    lock = getattr(coordinator, "_production_sequence_lock", None)
    if lock is None:
        lock = threading.Lock()
        coordinator._production_sequence_lock = lock
        coordinator._production_sequence = 0

    def allocate() -> int:
        with lock:
            coordinator._production_sequence += 1
            return int(coordinator._production_sequence)

    return allocate


def _canary_family_exposure(bundle: Any, proposal: Any) -> tuple[int, int]:
    portfolio = getattr(bundle, "multi_sleeve_portfolio", None) or {}
    observation = portfolio.get("account_observation") or {}
    positions = observation.get("positions")
    orders = observation.get("open_orders")
    if not isinstance(positions, list) or not isinstance(orders, list):
        raise ProductionRuntimeConfigurationError("CANARY_RECERTIFICATION_UNSAFE")
    if observation.get("position_count", len(positions)) != len(positions) or (
        observation.get("open_order_count", len(orders)) != len(orders)
    ):
        raise ProductionRuntimeConfigurationError("CANARY_RECERTIFICATION_UNSAFE")

    def same_family(item: Mapping[str, Any]) -> bool:
        if item.get("product_family_sha256"):
            return item["product_family_sha256"] == proposal.product_family.sha256
        contract = item.get("contract") or {}
        sec_type = contract.get("secType") or contract.get("security_type")
        exchange = contract.get("exchange") or contract.get("primaryExchange")
        if not sec_type:
            raise ProductionRuntimeConfigurationError("CANARY_RECERTIFICATION_UNSAFE")
        if sec_type != proposal.product_family.security_type:
            return False
        # An unclassified exposure of the same security type must block a reset.
        return not exchange or exchange == proposal.product_family.venue_or_routing

    return sum(same_family(item) for item in orders), sum(
        same_family(item) for item in positions
    )


def create_canary_pilot_orchestrator(
    *,
    coordinator: BrokerWriteCoordinator,
    db_path: Path,
    provider: Any,
    toolbox: Any,
    owner_pilot_authorization: Any,
    writer_binding_sha256: str,
    model: str,
    reasoning_effort: str,
    timeout_seconds: int,
    product_certification_store: Any,
    effective_approved_head: str,
) -> Any:
    from .autonomous_research import (
        CanaryCandidateDiscoveryLoop,
        build_canary_candidate_bindings,
    )
    from .autonomous_runtime import build_request
    from .canary_pilot import (
        CanaryPilotOrchestrator,
        collect_canary_capability_evidence,
    )

    store = _ProductionCanaryStore(Path(db_path))
    store.persist_owner_pilot_authorization(owner_pilot_authorization)
    candidate_bindings_by_invocation: dict[str, dict[str, str]] = {}

    def discover(bundle: Any, persister: Any) -> Any:
        request = build_request(
            bundle,
            model=model,
            reasoning_effort=reasoning_effort,
            experiment_id="ibkr-paper-30d-multi-universe-canary",
            timeout_seconds=timeout_seconds,
            trigger="CANARY_DISCOVERY",
        )
        request = request.model_copy(
            update={
                "model_configuration": {
                    **request.model_configuration,
                    "canary_authority_context": {
                        "account_identity_sha256": (
                            owner_pilot_authorization.account_identity_sha256
                        ),
                        "successor_definition_sha256": (
                            owner_pilot_authorization.successor_definition_sha256
                        ),
                        "approved_head": effective_approved_head,
                    },
                    "canary_pilot_limits": {
                        "authorization_sha256": owner_pilot_authorization.sha256,
                        "maximum_debit_usd": str(owner_pilot_authorization.maximum_debit_usd),
                        "maximum_loss_usd": str(owner_pilot_authorization.maximum_loss_usd),
                        "total_fee_allowance_usd": str(owner_pilot_authorization.fee_allowance_usd),
                        "maximum_order_count": owner_pilot_authorization.maximum_order_count,
                        "expires_at_utc": owner_pilot_authorization.expires_at_utc.isoformat(),
                    },
                }
            }
        )
        candidate_bindings_by_invocation[request.invocation_id] = (
            build_canary_candidate_bindings(request)
        )
        return CanaryCandidateDiscoveryLoop(
            provider,
            toolbox,
            event_persister=persister,
        ).run(request, bundle)

    def capability(bundle: Any, proposal: Any) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        expected_bindings = candidate_bindings_by_invocation.get(
            proposal.invocation_id
        )
        if expected_bindings is None:
            stored = store.load_candidate()
            if stored is not None and stored[0].proposal == proposal:
                prior_evidence = stored[1]
                binding_fields = (
                    "invocation_id",
                    "invocation_sha256",
                    "result_sha256",
                    "account_identity_sha256",
                    "successor_definition_sha256",
                    "approved_head",
                )
                expected_bindings = {
                    field: str(prior_evidence[field]) for field in binding_fields
                }
        return collect_canary_capability_evidence(
            toolbox,
            bundle,
            proposal,
            now_utc=now,
            expected_candidate_bindings=expected_bindings,
        )

    def finalize_candidate(
        proposal: Any,
        evidence: Mapping[str, Any],
        validation: Any,
        *,
        bundle: Any | None = None,
    ) -> None:
        observed = evidence["observed_at_utc"]
        evidence_expiry = evidence["expires_at_utc"]
        if isinstance(observed, str):
            observed = datetime.fromisoformat(observed.replace("Z", "+00:00"))
        if isinstance(evidence_expiry, str):
            evidence_expiry = datetime.fromisoformat(evidence_expiry.replace("Z", "+00:00"))
        if (observed.tzinfo is None or evidence_expiry.tzinfo is None
                or not observed <= datetime.now(timezone.utc) < evidence_expiry):
            raise ProductionRuntimeConfigurationError("CANARY_CAPABILITY_EVIDENCE_STALE")
        if owner_pilot_authorization.expires_at_utc <= datetime.now(timezone.utc):
            raise ProductionRuntimeConfigurationError("CANARY_CAPABILITY_OWNER_WINDOW_EXPIRED")
        order_count, position_count = _canary_family_exposure(bundle, proposal)
        reconciliation = (
            getattr(bundle, "reconciliation_receipt", None) or {}
            if bundle is not None
            else {}
        )
        runtime_authorization = {
            "allow_generation_restart": True,
            "account_sha256": proposal.account_identity_sha256,
            "successor_definition_sha256": (
                proposal.successor_definition_sha256
            ),
            "approved_git_head": effective_approved_head,
            "transition_phase": (getattr(bundle, "multi_sleeve_portfolio", None) or {}).get(
                "transition_phase", "UNKNOWN"
            ),
            "reconciliation_status": reconciliation.get("status") or "PENDING",
            "family_open_orders": order_count,
            "family_positions": position_count,
        }
        if runtime_authorization["transition_phase"] == "ACTIVE":
            from .multi_universe_transition import MultiUniverseTransitionCoordinator
            runtime_authorization["active_recertification_release_sha256"] = (
                MultiUniverseTransitionCoordinator(product_certification_store.db)
                .active_recertification_release_sha256(
                    proposal.account_identity_sha256, effective_approved_head,
                    product_certification_store.current_adapter_sha256))
        product_certification_store.record_read_only_candidate_evidence(
            proposal.product_family,
            evidence_sha256=validation.capability_evidence_sha256,
            account_sha256=proposal.account_identity_sha256,
            adapter_sha256=product_certification_store.current_adapter_sha256,
            observed_at_utc=observed,
            # Static capability is Owner-bounded; per-order evidence stays fresh.
            expires_at_utc=owner_pilot_authorization.expires_at_utc,
            paper_limitations=("PAPER_SIMULATION_ONLY",),
            runtime_authorization=runtime_authorization,
        )

    def finalize_lifecycle(proposal: Any, result: Any) -> None:
        if result.projection is None:
            return
        certification = product_certification_store.projection(
            proposal.product_family
        )
        certified_adapter_sha256 = certification.adapter_sha256
        if certified_adapter_sha256 is None:
            raise ProductionRuntimeConfigurationError(
                "CANARY_CERTIFICATION_ADAPTER_MISSING"
            )
        observed = datetime.now(timezone.utc)
        if ((result.status == "PASS" and result.projection.status == "PASS")
                or (result.status == "TERMINAL_NO_FILL" and getattr(result.projection, "terminal_no_fill", False) is True)):
            from .canary_broker_accounting import CanaryBrokerAccounting
            request = store.load_request(proposal.sha256)
            if request is None:
                raise ProductionRuntimeConfigurationError("CANARY_RESOURCE_RELEASE_REQUEST_REQUIRED")
            CanaryBrokerAccounting(Path(db_path)).release_verified_lifecycle_resources(request, result)
        product_certification_store.record_canary_lifecycle(
            proposal.product_family,
            result.projection,
            account_sha256=proposal.account_identity_sha256,
            adapter_sha256=certified_adapter_sha256,
            observed_at_utc=observed,
            expires_at_utc=owner_pilot_authorization.expires_at_utc,
            paper_limitations=("PAPER_SIMULATION_ONLY",),
        )

    def finalize_read_only_recertification(
        proposal: Any,
        evidence: Mapping[str, Any],
        *,
        bundle: Any | None = None,
    ) -> None:
        if bundle is None:
            raise ProductionRuntimeConfigurationError(
                "READ_ONLY_RECERTIFICATION_BUNDLE_REQUIRED"
            )
        reconciliation = getattr(bundle, "reconciliation_receipt", None) or {}
        order_count, position_count = _canary_family_exposure(bundle, proposal)
        from .multi_universe_transition import MultiUniverseTransitionCoordinator

        release_sha = MultiUniverseTransitionCoordinator(
            product_certification_store.db
        ).active_recertification_release_sha256(
            proposal.account_identity_sha256,
            effective_approved_head,
            product_certification_store.current_adapter_sha256,
        )
        clock = getattr(bundle, "experiment_clock", None) or {}
        valid_until_raw = clock.get("end_utc")
        if not isinstance(valid_until_raw, str):
            raise ProductionRuntimeConfigurationError(
                "READ_ONLY_RECERTIFICATION_CLOCK_REQUIRED"
            )
        valid_until = datetime.fromisoformat(valid_until_raw.replace("Z", "+00:00"))
        observed = evidence.get("observed_at_utc")
        if isinstance(observed, str):
            observed = datetime.fromisoformat(observed.replace("Z", "+00:00"))
        if (
            release_sha is None
            or reconciliation.get("status") != "PASS"
            or not isinstance(observed, datetime)
            or observed.tzinfo is None
            or valid_until.tzinfo is None
            or valid_until <= observed
        ):
            raise ProductionRuntimeConfigurationError(
                "READ_ONLY_RECERTIFICATION_UNSAFE"
            )
        product_certification_store.refresh_full_lifecycle_validity(
            proposal.product_family,
            evidence_sha256=sha256_json(evidence),
            account_sha256=proposal.account_identity_sha256,
            adapter_sha256=product_certification_store.current_adapter_sha256,
            observed_at_utc=observed,
            expires_at_utc=valid_until,
            paper_limitations=("PAPER_SIMULATION_ONLY",),
            runtime_authorization={
                "active_recertification_release_sha256": release_sha,
                "reconciliation_status": "PASS",
                "family_open_orders": order_count,
                "family_positions": position_count,
                "broker_write_count": evidence.get("broker_write_count"),
                "fresh_read_only_capability": evidence.get("fresh") is True,
            },
        )

    orchestrator = CanaryPilotOrchestrator(
        discovery_runner=discover,
        capability_evidence_collector=capability,
        store=store,
        coordinator=coordinator,
        owner_pilot_authorization=owner_pilot_authorization,
        writer_binding_sha256=writer_binding_sha256,
        effective_approved_head=effective_approved_head,
        durable_sequence_allocator=_sequence_allocator(coordinator),
        now_utc=lambda: datetime.now(timezone.utc),
        candidate_finalizer=finalize_candidate,
        lifecycle_finalizer=finalize_lifecycle,
        read_only_recertification_finalizer=finalize_read_only_recertification,
    )
    def recertification_required() -> bool:
        from .multi_universe_transition import MultiUniverseTransitionCoordinator
        from .product_capability import ProductCapabilityError
        db = product_certification_store.db
        if MultiUniverseTransitionCoordinator(db).active_recertification_release_sha256(
                owner_pilot_authorization.account_identity_sha256, effective_approved_head,
                product_certification_store.current_adapter_sha256) is None:
            return False
        for family in product_certification_store.projections():
            try:
                product_certification_store.assert_executable(
                    family.family, datetime.now(timezone.utc), owner_pilot_authorization.account_identity_sha256)
                return False
            except ProductCapabilityError:
                continue
        return True
    orchestrator.recertification_required = recertification_required
    return orchestrator


def create_model_executor(
    *,
    coordinator: BrokerWriteCoordinator,
    db_path: Path,
    config: Any,
    preflight: Any,
    production_validation_sha256: str | None,
) -> Any:
    from .coordinated_model_executor import CoordinatedModelExecutor

    approved_head = _current_head(Path(config.repo_root))
    return CoordinatedModelExecutor(
        coordinator=coordinator,
        launch_attempt_id=str(config.launch_attempt_id),
        epoch_id=str(config.target_successor_epoch_id or "AUTONOMY_EPOCH_1"),
        approved_head=approved_head,
        account_identity_sha256=str(preflight.expected_account_hash),
        accepted_result_sha256_reader=lambda invocation_id: _accepted_result_sha256(
            Path(db_path), invocation_id
        ),
        invocation_id_reader=lambda bundle: _invocation_id(
            Path(db_path), bundle.decision_cycle_id
        ),
        durable_sequence_allocator=_sequence_allocator(coordinator),
        now_utc=lambda: datetime.now(timezone.utc),
        result_timeout_seconds=300.0,
        production_validation_sha256=production_validation_sha256,
    )


class _DurableNewOrderAuthority:
    def __init__(self, db: Any) -> None:
        self.db = db

    def revoke_new_orders(self, correlation_id: str) -> None:
        from .experiment_control import KillSwitchStore

        store = KillSwitchStore(self.db)
        if store.current() == "KILL_SWITCH_TRIGGERED":
            return
        with self.db.transaction():
            store.set(
                "KILL_SWITCH_TRIGGERED",
                reason=f"critical runtime event {correlation_id}",
                actor="CONTINUITY_V3_RUNTIME",
            )


class ProductionCriticalAlertReporter:
    def __init__(
        self,
        *,
        db_path: Path,
        smtp_config_path: Path,
        launch_attempt_id: str,
        smtp_factory: Callable[[Path], Any] | None = None,
        event_log_factory: Callable[[], Any] | None = None,
        now_utc: Callable[[], datetime] | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.smtp_config_path = Path(smtp_config_path)
        self.launch_attempt_id = launch_attempt_id
        self.smtp_factory = smtp_factory
        self.event_log_factory = event_log_factory
        self.now_utc = now_utc or (lambda: datetime.now(timezone.utc))

    def __call__(self, reason_code: str) -> None:
        from .alerts import (
            CRITICAL_EVENT_TYPES,
            AlertEvent,
            AlertRepository,
            AlertService,
            WindowsEventLogChannel,
            load_smtp_channel,
        )
        from .persistence import Database

        event_type = (
            reason_code if reason_code in CRITICAL_EVENT_TYPES else "FAIL_CLOSED"
        )
        fingerprint = hashlib.sha256(
            f"{self.launch_attempt_id}:{reason_code}".encode("utf-8")
        ).hexdigest()[:32]
        correlation_id = f"continuity-v3-{fingerprint}"
        with Database.open(self.db_path) as db:
            authority = _DurableNewOrderAuthority(db)
            authority.revoke_new_orders(correlation_id)
            repository = AlertRepository(db)
            if repository.exists(f"alert-{correlation_id}"):
                return
            smtp = (
                load_smtp_channel(self.smtp_config_path)
                if self.smtp_factory is None
                else self.smtp_factory(self.smtp_config_path)
            )
            event_log = (
                WindowsEventLogChannel()
                if self.event_log_factory is None
                else self.event_log_factory()
            )
            service = AlertService(repository, authority, smtp, event_log)
            result = service.raise_critical(
                AlertEvent(
                    event_type=event_type,
                    correlation_id=correlation_id,
                    occurred_at_utc=self.now_utc(),
                    detail=f"runtime_reason_code={reason_code}",
                )
            )
            if result.external_status not in {"CONFIRMED", "RETRY_SCHEDULED"}:
                raise RuntimeError("EXTERNAL_OWNER_ALERT_NOT_DURABLE")


def create_critical_alert_reporter(
    *, db_path: Path, config: Any, preflight: Any
) -> ProductionCriticalAlertReporter:
    paths = validate_production_runtime_configuration(config)
    return ProductionCriticalAlertReporter(
        db_path=Path(db_path),
        smtp_config_path=paths["smtp_config"],
        launch_attempt_id=str(config.launch_attempt_id),
    )


def _canonical_contract(contract: Any) -> dict[str, Any]:
    return {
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
    }


def _canonical_positions(values: list[Any]) -> list[dict[str, Any]]:
    result = []
    for value in values:
        result.append(
            {
                "account_identity_sha256": expected_identity_hash(
                    str(getattr(value, "account", "") or "")
                ),
                "position": str(getattr(value, "position", 0) or 0),
                "average_cost": str(getattr(value, "avgCost", 0) or 0),
                "contract": _canonical_contract(getattr(value, "contract", None)),
            }
        )
    return sorted(result, key=sha256_json)


def _canonical_executions(values: list[Any]) -> list[dict[str, Any]]:
    result = []
    for value in values:
        execution = getattr(value, "execution", value)
        contract = getattr(value, "contract", None)
        result.append(
            {
                "exec_id_sha256": hashlib.sha256(
                    str(getattr(execution, "execId", "") or "").encode("utf-8")
                ).hexdigest(),
                "order_id": int(getattr(execution, "orderId", 0) or 0),
                "perm_id": int(getattr(execution, "permId", 0) or 0),
                "client_id": int(getattr(execution, "clientId", 0) or 0),
                "side": str(getattr(execution, "side", "") or ""),
                "shares": str(getattr(execution, "shares", 0) or 0),
                "price": str(getattr(execution, "price", 0) or 0),
                "time": str(getattr(execution, "time", "") or ""),
                "contract": _canonical_contract(contract),
            }
        )
    return sorted(result, key=sha256_json)


class ReadOnlyContinuityBroker:
    """Narrow observer surface for factual continuity collection only."""

    read_only = True
    client_id = OBSERVER_CLIENT_ID
    environment = "PAPER"
    all_order_visibility = True

    def __init__(
        self,
        broker: Any,
        *,
        account_identity_sha256: str,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._broker = broker
        self.account_identity_sha256 = account_identity_sha256
        self._monotonic = monotonic
        self._last_server_time: datetime | None = None
        self._last_server_time_observed_at: float | None = None
        self._instrument: Callable[[str, float, BaseException | None], None] | None = None
        self._poll_orders: list[Any] | None = None

    def begin_poll(self) -> None:
        self._poll_orders = None

    def _instrumented_call(self, name: str, fn: Callable, *args: Any, **kwargs: Any) -> Any:
        if self._instrument is None:
            return fn(*args, **kwargs)
        start = self._monotonic()
        try:
            result = fn(*args, **kwargs)
            self._instrument(name, self._monotonic() - start, None)
            return result
        except BaseException as exc:
            self._instrument(name, self._monotonic() - start, exc)
            raise

    def reqCurrentTime(self) -> datetime:
        observed_at = self._monotonic()
        if (
            self._last_server_time is not None
            and self._last_server_time_observed_at is not None
            and 0 <= observed_at - self._last_server_time_observed_at < 4.0
        ):
            return self._last_server_time
        server_time = self._instrumented_call("CURRENT_TIME", self._broker.reqCurrentTime)
        self._last_server_time = server_time
        self._last_server_time_observed_at = observed_at
        return server_time

    def disconnect(self) -> None:
        self._broker.disconnect()

    def _matching_order(self, binding: Any) -> dict[str, Any] | None:
        from .open_order_management import canonical_open_order

        matches = []
        if self._poll_orders is None:
            self._poll_orders = list(self._broker.reqAllOpenOrders())
        for trade in self._poll_orders:
            snapshot = canonical_open_order(trade)
            if (
                snapshot["orderRef"] == binding.order_ref
                and snapshot["orderId"] == int(binding.ibkr_order_id or 0)
                and snapshot["permId"] == int(binding.perm_id or 0)
                and snapshot["clientId"] == int(binding.execution_client_id)
                and expected_identity_hash(snapshot["account"])
                == binding.account_identity_sha256
                and sha256_json(snapshot["contract"])
                == binding.contract_identity_sha256
            ):
                matches.append(snapshot)
        if len(matches) > 1:
            raise RuntimeError("OPEN_ORDER_IDENTITY_AMBIGUOUS")
        return None if not matches else matches[0]

    def current_order_snapshot(self, binding: Any) -> dict[str, Any] | None:
        return self._matching_order(binding)

    def collect_continuity_facts(
        self, binding: Any, now: datetime
    ) -> dict[str, dict[str, Any]]:
        snapshot = self._instrumented_call("REQ_ALL_OPEN_ORDERS", self._matching_order, binding)
        source = "IBKR_PAPER_READ_ONLY_CLIENT_19762"

        def fact(value: Any, max_age_seconds: int = 15) -> dict[str, Any]:
            return {
                "value": value,
                "source": source,
                "collected_at_utc": now,
                "max_age_seconds": max_age_seconds,
            }

        values: dict[str, dict[str, Any]] = {
            "MARKET_SESSION_STATE": fact("UNKNOWN", 30),
        }
        if snapshot is None:
            values.update(
                {
                    "ORDER_STATUS": fact("ABSENT"),
                    "ORDER_FILLED_QUANTITY": fact("0"),
                    "ORDER_REMAINING_QUANTITY": fact("0"),
                    "ORDER_TOTAL_QUANTITY": fact("0"),
                }
            )
        else:
            raw_status = str(snapshot["status"] or "").upper()
            filled = Decimal(str(snapshot["filled"]))
            if raw_status in {"PENDINGCANCEL", "PENDING_CANCEL"}:
                order_state = "PENDING_CANCEL"
            elif raw_status in {"CANCELLED", "APICANCELLED"}:
                order_state = "CANCELLED"
            elif raw_status in {"REJECTED", "INACTIVE"}:
                order_state = "REJECTED"
            elif raw_status == "FILLED":
                order_state = "FILLED"
            elif filled > 0:
                order_state = "PARTIALLY_FILLED"
            else:
                order_state = "UNFILLED"
            values.update(
                {
                    "ORDER_STATUS": fact(order_state),
                    "ORDER_FILLED_QUANTITY": fact(snapshot["filled"]),
                    "ORDER_REMAINING_QUANTITY": fact(snapshot["remaining"]),
                    "ORDER_TOTAL_QUANTITY": fact(snapshot["totalQuantity"]),
                }
            )

        quantity = Decimal("0")
        for position in self._instrumented_call("POSITIONS", lambda: list(self._broker.positions())):
            account = str(getattr(position, "account", "") or "")
            from .open_order_management import canonical_contract_identity

            contract = canonical_contract_identity(getattr(position, "contract", None))
            expected_contract_id = int(getattr(binding, "contract_id", 0) or 0)
            observed_contract_id = int(contract.get("conId") or 0)
            contract_matches = (
                expected_contract_id > 0
                and observed_contract_id == expected_contract_id
            ) or sha256_json(contract) == binding.contract_identity_sha256
            if (
                expected_identity_hash(account) == binding.account_identity_sha256
                and contract_matches
            ):
                quantity += Decimal(str(getattr(position, "position", 0) or 0))
        values["POSITION_EXISTS"] = fact(quantity != 0)
        values["POSITION_QUANTITY"] = fact(str(quantity))
        return values


def _latest_broker_observation(db: Any) -> dict[str, Any]:
    row = db.execute(
        "SELECT payload_json,payload_sha256 FROM state_events "
        "WHERE event_type='BROKER_AUTHORITY_OBSERVATION_V1' "
        "ORDER BY sequence DESC LIMIT 1"
    ).fetchone()
    if row is None:
        raise ProductionRuntimeConfigurationError(
            "BROKER_AUTHORITY_OBSERVATION_MISSING"
        )
    payload = json.loads(str(row[0]))
    if sha256_json(payload) != str(row[1]):
        raise ProductionRuntimeConfigurationError(
            "BROKER_AUTHORITY_OBSERVATION_CORRUPT"
        )
    return payload


class _ProductionSnapshotReader:
    def __init__(
        self,
        *,
        db_path: Path,
        config: Any,
        preflight: Any,
        execution_lock_verifier: Callable[[], bool],
    ) -> None:
        self.db_path = Path(db_path)
        self.config = config
        self.preflight = preflight
        self.execution_lock_verifier = execution_lock_verifier

    def __call__(self, request: Any) -> Any:
        from .broker_write_coordinator import AuthorizedBrokerCommand
        from .coordinated_model_executor import ModelExecutionRequest
        from .experiment_control import (
            ExperimentClockStore,
            KillSwitchStore,
            OwnerAuthorizationStore,
        )
        from .experiment_epoch import ExperimentEpochStore
        from .experiment_ledger import AutonomousExperimentLedger
        from .persistence import Database
        from .production_authority import ProductionAuthoritySnapshot
        from .runtime_provenance import (
            build_approved_runtime_material,
            verify_runtime_provenance,
        )
        from .successor_authorization import validate_successor_authorization_record

        with Database.open(self.db_path) as db:
            store = ContinuityStore(db)
            observation = _latest_broker_observation(db)
            if self.config.target_successor_epoch_id is not None:
                clock = ExperimentClockStore(db).clock_for_epoch(
                    str(self.config.target_successor_epoch_id)
                )
            else:
                clock = ExperimentClockStore(db).load()
            now = datetime.now(timezone.utc)
            clock_active = bool(
                clock is not None and clock.start_utc <= now < clock.end_utc
            )
            if self.config.target_successor_epoch_id is not None:
                try:
                    validate_successor_authorization_record(
                        db=db,
                        epoch_id=str(self.config.target_successor_epoch_id),
                        definition_sha256=str(
                            self.config.target_successor_definition_sha256
                        ),
                        expected_actor_sid=str(self.preflight.owner_sid),
                        receipt=dict(self.preflight.owner_authorization_receipt),
                    )
                    owner_valid = True
                except Exception:
                    owner_valid = False
            else:
                owner_valid = bool(
                    clock is not None
                    and OwnerAuthorizationStore(db).current(
                        clock_event_sha256=clock.event_sha256
                    )
                    == "AUTHORIZED"
                )
            continuity_schema_valid = True
            authority_chains_valid = True
            try:
                store.verify_all_chains()
                ExperimentEpochStore(db).current()
            except Exception:
                continuity_schema_valid = False
                authority_chains_valid = False

            active_plan_sha256 = None
            binding_plan_sha256 = None
            order_state_sha256 = "0" * 64
            execution_count = 0
            review_allows = True
            if isinstance(request, AuthorizedBrokerCommand):
                active = store.active_plan(request.order_ref)
                active_plan_sha256 = None if active is None else active.sha256
                binding = (
                    None if active is None else _verified_registry_binding(db, active)
                )
                if binding is not None:
                    if any(
                        (
                            binding["order_ref"] != request.order_ref,
                            binding["order_id"] != request.order_id,
                            binding["perm_id"] != request.perm_id,
                            binding["execution_client_id"]
                            != request.execution_client_id,
                            binding["account_identity_sha256"]
                            != request.account_identity_sha256,
                            binding["contract_identity_sha256"]
                            != request.contract_identity_sha256,
                        )
                    ):
                        raise ProductionRuntimeConfigurationError(
                            "ORDER_REGISTRY_IDENTITY_MISMATCH"
                        )
                    binding_plan_sha256 = active.sha256
                    order_state_sha256 = str(
                        observation.get("target_order_state_sha256") or "0" * 64
                    )
                execution_count = int(
                    db.execute(
                        "SELECT COUNT(*) FROM continuity_execution_events "
                        "WHERE plan_id=? AND order_ref=?",
                        (request.plan_id, request.order_ref),
                    ).fetchone()[0]
                )
            else:
                order_state_sha256 = str(
                    observation.get("target_order_state_sha256") or "0" * 64
                )

            used_execution_keys = tuple(
                str(json.loads(str(row[0])).get("execution_key") or "")
                for row in db.execute(
                    "SELECT payload_json FROM state_events "
                    "WHERE event_type='BROKER_WRITE_ATTEMPT_V1' ORDER BY sequence"
                ).fetchall()
            )
            accepted_result = getattr(request, "accepted_result_sha256", "0" * 64)
            if isinstance(request, AuthorizedBrokerCommand):
                accepted_result = "0" * 64
            ledger_state = AutonomousExperimentLedger(
                db, allocation=Decimal(str(self.config.initial_allocation))
            ).project()
            capital = ledger_state.equity if ledger_state.valid else Decimal("0")

            provider_state_allows = False
            if isinstance(request, ModelExecutionRequest):
                provider = store.provider_projection(request.invocation_id)
                provider_state_allows = provider.get("state") == "COMPLETED_ACCEPTED"
            elif isinstance(request, AuthorizedBrokerCommand):
                provider_state_allows = store.latest_provider_projection().get(
                    "state"
                ) in {"TIMEOUT_CONFIRMED", "PROCESS_ERROR", "ABANDONED"}

            runtime_provenance_valid = False
            try:
                root = Path(self.config.repo_root)
                head = _current_head(root)
                material = build_approved_runtime_material(root, head)
                runtime_provenance_valid = (
                    verify_runtime_provenance(root, material).get("gate_status")
                    == "PASS"
                )
            except Exception:
                runtime_provenance_valid = False

            auditor_ok = (
                hashlib.sha256(
                    Path(self.config.auditor_receipt_path).read_bytes()
                ).hexdigest()
                == self.preflight.auditor_receipt_sha256
            )
            market_ok = (
                hashlib.sha256(
                    Path(self.config.market_policy_path).read_bytes()
                ).hexdigest()
                == self.preflight.market_policy_sha256
                and hashlib.sha256(
                    Path(self.config.market_validation_path).read_bytes()
                ).hexdigest()
                == self.preflight.market_validation_sha256
            )
            return ProductionAuthoritySnapshot(
                snapshot_id=f"authority-{observation['evidence_id']}",
                observed_at_utc=now,
                lock_owned_by_process=self.execution_lock_verifier() is True,
                approved_head=_current_head(Path(self.config.repo_root)),
                runtime_provenance_valid=runtime_provenance_valid,
                environment="PAPER",
                account_identity_sha256=str(self.preflight.expected_account_hash),
                owner_authorization_valid=owner_valid,
                epoch_id=str(
                    self.config.target_successor_epoch_id or "AUTONOMY_EPOCH_1"
                ),
                clock_active=clock_active,
                kill_switch_clear=(
                    KillSwitchStore(db).current() == "KILL_SWITCH_CLEAR"
                ),
                auditor_gate_pass=auditor_ok,
                market_data_gate_pass=market_ok,
                continuity_schema_valid=continuity_schema_valid,
                authority_chains_valid=authority_chains_valid,
                active_plan_sha256=active_plan_sha256,
                binding_plan_sha256=binding_plan_sha256,
                provider_state_allows=provider_state_allows,
                accepted_result_sha256=str(accepted_result),
                review_allows=review_allows,
                execution_count=execution_count,
                maximum_execution_count=1,
                used_execution_keys=used_execution_keys,
                order_state_sha256=order_state_sha256,
                positions_sha256=str(observation["positions_sha256"]),
                executions_sha256=str(observation["executions_sha256"]),
                experiment_capital_boundary=capital,
                sqlite_write_transaction_active=db.connection.in_transaction,
            )


def _broker_evidence_collector(
    db_path: Path,
    *,
    now_utc: Callable[[], datetime] | None = None,
) -> Callable[..., Any]:
    clock = now_utc or (lambda: datetime.now(timezone.utc))
    last_broker: Any | None = None
    last_broker_time: datetime | None = None
    last_broker_time_collected_at: datetime | None = None
    broker_time_pacing_window = timedelta(seconds=15)

    def collect(broker: Any, request: Any, raw: dict[str, Any]) -> Any:
        nonlocal last_broker
        nonlocal last_broker_time
        nonlocal last_broker_time_collected_at

        from .broker_write_coordinator import AuthorizedBrokerCommand
        from .persistence import Database
        from .production_authority import ProductionBrokerEvidence
        from .repositories import EventRepository

        collected = clock()
        reuse_broker_time = bool(
            broker is last_broker
            and last_broker_time is not None
            and last_broker_time_collected_at is not None
            and last_broker_time_collected_at <= collected
            and collected - last_broker_time_collected_at < broker_time_pacing_window
        )
        if reuse_broker_time:
            broker_time = last_broker_time
            broker_time_collected_at = last_broker_time_collected_at
        else:
            for read_attempt in range(2):
                try:
                    broker_time = broker.reqCurrentTime()
                    break
                except TimeoutError:
                    if read_attempt == 1:
                        raise
            broker_time_collected_at = clock()
            last_broker = broker
            last_broker_time = broker_time
            last_broker_time_collected_at = broker_time_collected_at
        if broker_time.tzinfo is None or broker_time.utcoffset() is None:
            broker_time = broker_time.replace(tzinfo=timezone.utc)
        accounts = tuple(str(value) for value in broker.managedAccounts())
        if len(accounts) != 1:
            raise PermissionError("BROKER_ACCOUNT_AMBIGUOUS")
        open_hash = sha256_json(raw["open_orders"])
        positions_hash = sha256_json(_canonical_positions(raw["positions"]))
        executions_hash = sha256_json(_canonical_executions(raw["executions"]))
        target_hash = "0" * 64
        if isinstance(request, AuthorizedBrokerCommand):
            matching = [
                item
                for item in raw["open_orders"]
                if item["orderRef"] == request.order_ref
                and item["orderId"] == request.order_id
                and item["permId"] == request.perm_id
            ]
            if len(matching) != 1:
                raise RuntimeError("TARGET_ORDER_IDENTITY_UNCERTAIN")
            target_hash = str(matching[0]["state_sha256"])
        body = {
            "evidence_id": f"broker-{sha256_json([collected, open_hash])[:24]}",
            "collected_at_utc": collected,
            "broker_time_utc": broker_time,
            "account_identity_sha256": expected_identity_hash(accounts[0]),
            "all_order_visibility": bool(
                getattr(broker, "all_order_visibility", False)
            ),
            "open_orders_sha256": open_hash,
            "positions_sha256": positions_hash,
            "executions_sha256": executions_hash,
            "target_order_state_sha256": target_hash,
        }
        persisted_body = {"schema": "BROKER_AUTHORITY_OBSERVATION_V1", **body}
        evidence_sha256 = sha256_json(persisted_body)
        payload = {**persisted_body, "evidence_sha256": evidence_sha256}
        with Database.open(db_path) as db, db.transaction():
            EventRepository(db).append("BROKER_AUTHORITY_OBSERVATION_V1", payload)
        return ProductionBrokerEvidence(
            **body,
            # Clock retry must not renew the age of the other broker evidence.
            fresh_until_utc=min(collected, broker_time_collected_at) + timedelta(seconds=30),
            evidence_sha256=evidence_sha256,
        )

    return collect


class _LazyProductionModelEngine:
    def __init__(
        self,
        *,
        db_path: Path,
        toolbox: Any,
        final_write_authority_required: bool = False,
    ) -> None:
        self.db_path = Path(db_path)
        self.toolbox = toolbox
        self.final_write_authority_required = bool(final_write_authority_required)
        self.fresh_safety_check: Callable[[str], tuple[str, ...]] | None = None
        self.operator_control_check: Callable[[], tuple[str, ...]] | None = None
        self.db = None
        self.engine = None

    def bind_runtime_safety_checks(
        self,
        *,
        fresh_safety_check: Callable[[str], tuple[str, ...]],
        operator_control_check: Callable[[], tuple[str, ...]],
    ) -> None:
        self.fresh_safety_check = fresh_safety_check
        self.operator_control_check = operator_control_check
        if self.engine is not None:
            self.engine.mechanics.fresh_safety_check = fresh_safety_check
            self.engine.mechanics.operator_control_check = operator_control_check

    def _load(self) -> Any:
        if self.engine is None:
            from .autonomous_execution import WriterOwnedModelExecutionMechanics
            from .continuity_binding import ContinuityBindingService
            from .model_execution_engine import ModelExecutionEngine
            from .persistence import Database

            self.db = Database.open(self.db_path)
            store = ContinuityStore(self.db)
            mechanics = WriterOwnedModelExecutionMechanics(
                self.toolbox,
                armed=True,
                database=self.db,
                fresh_safety_check=self.fresh_safety_check,
                operator_control_check=self.operator_control_check,
                continuity_binding_service=ContinuityBindingService(self.db, store),
                final_write_authority_required=(self.final_write_authority_required),
            )
            self.engine = ModelExecutionEngine(mechanics=mechanics)
        return self.engine

    def execute(self, *args: Any, **kwargs: Any) -> Any:
        return self._load().execute(*args, **kwargs)

    def close(self) -> None:
        if self.db is not None:
            self.db.close()
            self.db = None
            self.engine = None


def _request_id(request: Any) -> str:
    return str(getattr(request, "request_id", None) or request.command_id)


def _production_persistence(
    db_path: Path,
) -> tuple[Callable[..., None], Callable[..., None]]:
    from .persistence import Database

    def persist_attempt(request: Any, evidence: dict[str, Any]) -> None:
        authority = dict(evidence.get("production_authority") or {})
        with Database.open(db_path) as db:
            ContinuityStore(db).append_production_write_attempt(
                request_id=_request_id(request),
                request_sha256=request.sha256,
                execution_key=request.execution_key,
                authority_snapshot_sha256=str(authority["authority_snapshot_sha256"]),
                broker_evidence_sha256=str(authority["broker_evidence_sha256"]),
                liability_evidence_sha256=authority.get("liability_evidence_sha256"),
            )

    def persist_result(request: Any, result: Any, evidence: dict[str, Any]) -> None:
        with Database.open(db_path) as db:
            ContinuityStore(db).append_production_write_result(
                request_id=_request_id(request),
                request_sha256=request.sha256,
                execution_key=request.execution_key,
                result_sha256=sha256_json(
                    {
                        "success": result.success,
                        "status": result.status,
                        "reason_codes": result.reason_codes,
                        "order": result.order,
                        "broker_validation": result.broker_validation,
                    }
                ),
                status=result.status,
                success=result.success,
            )

    return persist_attempt, persist_result


def _exact_continuity_maximum_loss(
    broker: Any,
    contract: Any,
    order: Any,
) -> tuple[bool, Decimal | None, tuple[str, ...], list[dict[str, Any]]]:
    from ib_insync import Contract
    from .open_order_management import canonical_contract_identity

    identity = canonical_contract_identity(contract)
    sec_type = str(identity["secType"]).upper()
    action = str(getattr(order, "action", "") or "").upper()
    quantity = Decimal(str(getattr(order, "totalQuantity", 0) or 0))
    limit_price = Decimal(str(getattr(order, "lmtPrice", 0) or 0))
    currency = str(identity["currency"] or "").upper()
    if quantity <= 0 or limit_price <= 0 or len(currency) != 3:
        return False, None, (), []

    combo_legs = list(identity.get("comboLegs") or [])
    if sec_type != "BAG":
        covered = (sha256_json(identity),)
        multiplier = Decimal(str(identity.get("multiplier") or "1"))
        if action == "BUY" and sec_type in {"OPT", "STK"}:
            return True, limit_price * multiplier * quantity, covered, [identity]
        if action == "SELL" and sec_type == "OPT" and identity.get("right") == "P":
            strike = Decimal(str(identity.get("strike") or "0"))
            maximum_loss = max(strike - limit_price, Decimal("0"))
            return True, maximum_loss * multiplier * quantity, covered, [identity]
        return False, None, covered, [identity]

    if not combo_legs:
        return False, None, (), []
    covered = tuple(sha256_json(leg) for leg in combo_legs)
    resolved: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for leg in combo_legs:
        details = list(
            broker.reqContractDetails(
                Contract(
                    conId=int(leg["conId"]),
                    exchange=str(leg.get("exchange") or "SMART"),
                )
            )
        )
        matches = [
            item
            for item in details
            if int(getattr(getattr(item, "contract", None), "conId", 0) or 0)
            == int(leg["conId"])
        ]
        if len(matches) != 1:
            return False, None, covered, []
        resolved.append((leg, canonical_contract_identity(matches[0].contract)))

    terms = [contract_identity for _leg, contract_identity in resolved]
    if any(str(term["secType"]).upper() != "OPT" for term in terms):
        return False, None, covered, terms
    if len({str(term["symbol"]).upper() for term in terms}) != 1:
        return False, None, covered, terms
    if len({str(term["expiry"]) for term in terms}) != 1:
        return False, None, covered, terms
    if {str(term["currency"]).upper() for term in terms} != {currency}:
        return False, None, covered, terms
    multipliers = {Decimal(str(term.get("multiplier") or "1")) for term in terms}
    if len(multipliers) != 1 or next(iter(multipliers)) <= 0:
        return False, None, covered, terms
    multiplier = next(iter(multipliers))

    direction = Decimal("1") if action == "BUY" else Decimal("-1")
    if action not in {"BUY", "SELL"}:
        return False, None, covered, terms
    signed_legs: list[tuple[Decimal, Decimal, str]] = []
    net_upper_slope = Decimal("0")
    strikes: set[Decimal] = set()
    for leg, term in resolved:
        right = str(term["right"]).upper()
        if right not in {"C", "P"}:
            return False, None, covered, terms
        strike = Decimal(str(term["strike"]))
        ratio = Decimal(str(leg["ratio"]))
        leg_direction = (
            Decimal("1") if str(leg["action"]).upper() == "BUY" else Decimal("-1")
        )
        signed_ratio = direction * leg_direction * ratio
        signed_legs.append((signed_ratio, strike, right))
        strikes.add(strike)
        if right == "C":
            net_upper_slope += signed_ratio
    if net_upper_slope < 0:
        return False, None, covered, terms

    initial_cash = (
        -limit_price * multiplier * quantity
        if action == "BUY"
        else limit_price * multiplier * quantity
    )
    minimum_pnl: Decimal | None = None
    for underlying in sorted({Decimal("0"), *strikes}):
        pnl = initial_cash
        for signed_ratio, strike, right in signed_legs:
            payoff = (
                max(underlying - strike, Decimal("0"))
                if right == "C"
                else max(strike - underlying, Decimal("0"))
            )
            pnl += signed_ratio * payoff * multiplier * quantity
        minimum_pnl = pnl if minimum_pnl is None else min(minimum_pnl, pnl)
    maximum_loss = max(-(minimum_pnl or Decimal("0")), Decimal("0"))
    return True, maximum_loss, covered, terms


def _collect_continuity_liability_evidence(
    broker: Any,
    command: Any,
    _broker_evidence: dict[str, Any],
) -> Any:
    from .continuity_liability import (
        LiabilityEvidenceSource,
        MaximumLiabilityEvidence,
    )
    from .open_order_management import canonical_contract_identity, canonical_open_order

    matches = []
    for trade in broker.reqAllOpenOrders():
        snapshot = canonical_open_order(trade)
        if (
            snapshot["orderRef"] == command.order_ref
            and snapshot["orderId"] == command.ibkr_order_id
            and snapshot["permId"] == command.perm_id
            and snapshot["clientId"] == command.execution_client_id
            and expected_identity_hash(snapshot["account"])
            == command.account_identity_sha256
            and sha256_json(snapshot["contract"]) == command.contract_identity_sha256
        ):
            matches.append((trade, snapshot))
    if len(matches) != 1:
        raise ProductionRuntimeConfigurationError("LIABILITY_ORDER_IDENTITY_UNCERTAIN")
    trade, snapshot = matches[0]
    proposed_order = copy.deepcopy(trade.order)
    proposed_order.totalQuantity = float(command.resolved_total_quantity)
    proposed_order.lmtPrice = float(command.resolved_limit_price)
    if command.new_tif is not None:
        proposed_order.tif = str(command.new_tif.value)
        proposed_order.goodTillDate = (
            ""
            if command.new_good_till_date_utc is None
            else command.new_good_till_date_utc.astimezone(timezone.utc).strftime(
                "%Y%m%d %H:%M:%S UTC"
            )
        )
    proposed_order.whatIf = True
    proposed_order.transmit = True
    what_if_state = broker.whatIfOrder(trade.contract, proposed_order)
    if what_if_state is None:
        raise ProductionRuntimeConfigurationError("LIABILITY_WHAT_IF_UNAVAILABLE")

    bounded, maximum_loss, covered_legs, resolved_terms = (
        _exact_continuity_maximum_loss(broker, trade.contract, proposed_order)
    )
    collected = datetime.now(timezone.utc)
    maximum_age = min(
        Decimal("30"),
        Decimal(str(command.liability_requirement.maximum_evidence_age_seconds)),
    )
    broker_evidence = {
        "schema": "CONTINUITY_LIABILITY_BROKER_EVIDENCE_V1",
        "command_sha256": command.sha256,
        "proposed_order_sha256": command.proposed_order_sha256,
        "current_order_state_sha256": snapshot["state_sha256"],
        "contract": canonical_contract_identity(trade.contract),
        "resolved_terms": resolved_terms,
        "covered_leg_identity_sha256": list(covered_legs),
        "bounded": bounded,
        "maximum_loss": None if maximum_loss is None else str(maximum_loss),
        "what_if": {
            "commission": str(getattr(what_if_state, "commission", "") or ""),
            "init_margin_change": str(
                getattr(what_if_state, "initMarginChange", "") or ""
            ),
            "maint_margin_change": str(
                getattr(what_if_state, "maintMarginChange", "") or ""
            ),
            "warning_text": str(getattr(what_if_state, "warningText", "") or ""),
        },
        "collected_at_utc": collected,
    }
    evidence_sha256 = sha256_json(broker_evidence)
    currency = str(
        canonical_contract_identity(trade.contract).get("currency") or ""
    ).upper()
    return MaximumLiabilityEvidence(
        evidence_id=f"liability:{command.sha256}:{evidence_sha256}",
        source=LiabilityEvidenceSource.PROVEN_EXACT_FORMULA,
        collected_at_utc=collected,
        fresh_until_utc=collected + timedelta(seconds=float(maximum_age)),
        account_identity_sha256=command.account_identity_sha256,
        contract_identity_sha256=command.contract_identity_sha256,
        proposed_order_sha256=command.proposed_order_sha256,
        command_sha256=command.sha256,
        bounded=bounded,
        maximum_loss=maximum_loss,
        currency=currency,
        covered_leg_identity_sha256=covered_legs,
        broker_evidence_sha256=evidence_sha256,
    )


def create_authoritative_writer(
    *,
    coordinator: BrokerWriteCoordinator,
    db_path: Path,
    config: Any,
    preflight: Any,
    execution_lock_verifier: Callable[[], bool],
    uncertainty_reporter: Callable[[str], None],
    toolbox: Any,
    production_validation_sha256: str | None,
    validation_broker_factory: Callable[[], Any] | None = None,
    current_adapter_sha256: str | None = None,
) -> Any:
    from .authoritative_broker_writer import AuthoritativeBrokerWriter
    from .canary_broker_accounting import CanaryBrokerAccounting
    from .canary_execution import CanaryExecutionAdapter
    from .production_authority import ProductionAuthorityValidator
    from .contract_order_quarantine import ContractOrderQuarantineStore

    validate_production_runtime_configuration(config)
    session_factory = build_ibkr_session_factory(
        host=str(config.paper_host),
        port=int(config.paper_port),
        expected_account_hash=str(preflight.expected_account_hash),
        client_id=WRITER_CLIENT_ID,
        read_only=False,
    )
    v4_active = getattr(config, "target_successor_definition_sha256", None) is not None
    lazy_engine = _LazyProductionModelEngine(
        db_path=Path(db_path),
        toolbox=toolbox,
        final_write_authority_required=v4_active,
    )
    snapshot_reader = _ProductionSnapshotReader(
        db_path=Path(db_path),
        config=config,
        preflight=preflight,
        execution_lock_verifier=execution_lock_verifier,
    )
    attempt_persister, result_persister = _production_persistence(Path(db_path))
    validator = ProductionAuthorityValidator(
        snapshot_reader=snapshot_reader,
        expected_approved_head=_current_head(Path(config.repo_root)),
    )
    effective_session_factory = validation_broker_factory or session_factory
    sleeve_snapshot_reader = (
        _ProductionSleeveAuthoritySnapshotReader(
            Path(db_path), config, str(current_adapter_sha256 or "")
        )
        if v4_active
        else None
    )
    sleeve_reservation_store = (
        _PathSleeveAuthorityReservationStore(Path(db_path), sleeve_snapshot_reader)
        if v4_active
        else None
    )
    sleeve_broker_collector = (
        _sleeve_broker_evidence_collector(str(preflight.expected_account_hash))
        if v4_active
        else None
    )
    canary_store = _ProductionCanaryStore(Path(db_path)) if v4_active else None
    canary_adapter = (
        CanaryExecutionAdapter(
            begin_write=canary_store.begin_write,
            receipt_persister=canary_store.persist_receipt,
        )
        if canary_store is not None
        else None
    )
    quarantine_store = ContractOrderQuarantineStore(
        Path(config.repo_root)
        / "state" / "ibkr_paper_30d" / "reports"
        / "contract_order_quarantine_v1.json"
    )
    return AuthoritativeBrokerWriter(
        coordinator,
        broker_factory=lambda client_id: (
            effective_session_factory()
            if client_id == WRITER_CLIENT_ID
            else (_ for _ in ()).throw(
                ProductionRuntimeConfigurationError("WRITER_CLIENT_ID_MISMATCH")
            )
        ),
        execution_client_id=WRITER_CLIENT_ID,
        execution_lock_verifier=execution_lock_verifier,
        authority_validator=lambda request, evidence: (),
        attempt_persister=attempt_persister,
        result_persister=result_persister,
        model_execution_engine=lazy_engine,
        production_validation_sha256=production_validation_sha256,
        production_authority_validator=validator,
        production_broker_evidence_collector=_broker_evidence_collector(Path(db_path)),
        liability_evidence_collector=_collect_continuity_liability_evidence,
        resource_closer=lazy_engine.close,
        uncertainty_reporter=uncertainty_reporter,
        sleeve_authority_reservation_store=sleeve_reservation_store,
        sleeve_authority_snapshot_reader=sleeve_snapshot_reader,
        sleeve_broker_evidence_collector=sleeve_broker_collector,
        canary_execution_adapter=canary_adapter,
        canary_broker_accounting=(
            CanaryBrokerAccounting(Path(db_path)) if canary_store is not None else None
        ),
        canary_evidence_collector=(
            canary_store.authority_evidence if canary_store is not None else None
        ),
        contract_write_quarantine_check=quarantine_store.write_reasons,
    )


class _ProductionCanaryStore:
    """Durable canary authorization, idempotency, and lifecycle receipts."""

    SCHEMA = "PRODUCTION_CANARY_EVENT_V1"

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)

    @staticmethod
    def _verified_events(db: Any) -> list[dict[str, Any]]:
        rows = db.execute(
            "SELECT payload_json,payload_sha256,previous_event_sha256,event_sha256 "
            "FROM canary_authorization_events ORDER BY sequence"
        ).fetchall()
        events: list[dict[str, Any]] = []
        previous: str | None = None
        for payload_json, payload_sha256, stored_previous, event_sha256 in rows:
            try:
                payload = json.loads(str(payload_json))
            except (TypeError, json.JSONDecodeError) as exc:
                raise ProductionRuntimeConfigurationError(
                    "CANARY_AUTHORITY_CHAIN_INVALID"
                ) from exc
            normalized_previous = (
                None if stored_previous is None else str(stored_previous)
            )
            expected_event = sha256_json(
                {"previous_event_sha256": previous, "payload": payload}
            )
            if (
                payload.get("schema") != _ProductionCanaryStore.SCHEMA
                or sha256_json(payload) != str(payload_sha256)
                or normalized_previous != previous
                or expected_event != str(event_sha256)
            ):
                raise ProductionRuntimeConfigurationError(
                    "CANARY_AUTHORITY_CHAIN_INVALID"
                )
            events.append({**payload, "event_sha256": str(event_sha256)})
            previous = str(event_sha256)
        return events

    @staticmethod
    def _append_in_transaction(
        db: Any,
        *,
        authorization_id: str,
        event_type: str,
        body: Mapping[str, Any],
    ) -> str:
        previous_row = db.execute(
            "SELECT event_sha256 FROM canary_authorization_events "
            "ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous = None if previous_row is None else str(previous_row[0])
        payload = {
            "schema": _ProductionCanaryStore.SCHEMA,
            "authorization_id": authorization_id,
            "event_type": event_type,
            **dict(body),
        }
        event_sha256 = sha256_json(
            {"previous_event_sha256": previous, "payload": payload}
        )
        db.execute(
            "INSERT INTO canary_authorization_events("
            "event_id,authorization_id,event_type,payload_json,payload_sha256,"
            "previous_event_sha256,event_sha256,created_at_utc) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (
                str(new_uuid7()),
                authorization_id,
                event_type,
                canonical_bytes(payload).decode("utf-8"),
                sha256_json(payload),
                previous,
                event_sha256,
                utc_now(),
            ),
        )
        return event_sha256

    def persist_authorization(
        self, *, candidate_sha256: str, authorization: Any
    ) -> str:
        payload = authorization.model_dump(mode="json")
        with Database.open(self.db_path) as db, db.transaction():
            existing = next(
                (
                    event
                    for event in reversed(self._verified_events(db))
                    if event.get("authorization_id") == authorization.authorization_id
                    and event.get("event_type") == "AUTHORIZED"
                ),
                None,
            )
            if existing is not None:
                stored = existing
                if (
                    stored.get("candidate_sha256") != candidate_sha256
                    or stored.get("authorization_sha256") != authorization.sha256
                ):
                    raise ProductionRuntimeConfigurationError(
                        "CANARY_AUTHORIZATION_CONFLICT"
                    )
                return str(existing["event_sha256"])
            return self._append_in_transaction(
                db,
                authorization_id=authorization.authorization_id,
                event_type="AUTHORIZED",
                body={
                    "candidate_sha256": candidate_sha256,
                    "authorization_sha256": authorization.sha256,
                    "authorization": payload,
                },
            )

    def load_authorization(self, candidate_sha256: str) -> Any | None:
        from .multi_universe_models import CanaryAuthorization

        with Database.open(self.db_path) as db:
            authorized = next(
                (
                    event
                    for event in reversed(self._verified_events(db))
                    if event.get("event_type") == "AUTHORIZED"
                    and event.get("candidate_sha256") == candidate_sha256
                ),
                None,
            )
        if authorized is None:
            return None
        authorization = CanaryAuthorization.model_validate(
            authorized.get("authorization")
        )
        if authorization.sha256 != authorized.get("authorization_sha256"):
            raise ProductionRuntimeConfigurationError(
                "CANARY_AUTHORIZATION_HASH_MISMATCH"
            )
        return authorization

    def persist_request(self, candidate_sha256: str, request: Any) -> str:
        with Database.open(self.db_path) as db, db.transaction():
            existing = next(
                (
                    event
                    for event in reversed(self._verified_events(db))
                    if event.get("event_type") == "EXECUTION_REQUEST"
                    and event.get("candidate_sha256") == candidate_sha256
                ),
                None,
            )
            if existing is not None:
                if existing.get("request_sha256") != request.sha256:
                    raise ProductionRuntimeConfigurationError(
                        "CANARY_EXECUTION_REQUEST_CONFLICT"
                    )
                return str(existing["event_sha256"])
            return self._append_in_transaction(
                db,
                authorization_id=request.canary_id,
                event_type="EXECUTION_REQUEST",
                body={
                    "candidate_sha256": candidate_sha256,
                    "request_sha256": request.sha256,
                    "request": request.model_dump(mode="json"),
                },
            )

    def load_request(self, candidate_sha256: str) -> Any | None:
        from .canary_execution import CanaryExecutionRequest

        with Database.open(self.db_path) as db:
            requested = next(
                (
                    event
                    for event in reversed(self._verified_events(db))
                    if event.get("event_type") == "EXECUTION_REQUEST"
                    and event.get("candidate_sha256") == candidate_sha256
                ),
                None,
            )
        if requested is None:
            return None
        request = CanaryExecutionRequest.model_validate(requested.get("request"))
        if request.sha256 != requested.get("request_sha256"):
            raise ProductionRuntimeConfigurationError(
                "CANARY_EXECUTION_REQUEST_HASH_MISMATCH"
            )
        return request

    def recover_terminal_result(self, candidate_sha256: str) -> dict[str, Any] | None:
        """Recover a writer-completed canary whose certification step crashed.

        Recovery is read-only with respect to the broker. It accepts only an
        exact durable request, execution claim, and cryptographically chained
        terminal lifecycle receipts for the same canary identity.
        """

        from .canary_authority import (
            CanaryBrokerLifecycleReceipt,
            CanaryLifecycleRecorder,
        )
        from .canary_execution import CanaryExecutionResult

        request = self.load_request(candidate_sha256)
        authorization = self.load_authorization(candidate_sha256)
        if request is None or authorization is None:
            return None
        with Database.open(self.db_path) as db:
            events = self._verified_events(db)
        if not any(
            event.get("event_type") == "EXECUTION_CLAIMED"
            and event.get("execution_key") == request.execution_key
            for event in events
        ):
            return None
        receipts = []
        for event in events:
            if event.get("event_type") != "LIFECYCLE_RECEIPT":
                continue
            payload = event.get("receipt") or {}
            if payload.get("canary_id") == request.canary_id:
                receipts.append(CanaryBrokerLifecycleReceipt.model_validate(payload))
        if not receipts:
            return None
        recorder = CanaryLifecycleRecorder(
            request.canary_id,
            request.account_identity_sha256,
            request.product_family.sha256,
            request.canonical_contract.sha256,
        )
        try:
            for receipt in receipts:
                recorder.record(receipt)
        except Exception as exc:
            raise ProductionRuntimeConfigurationError(
                "CANARY_TERMINAL_RECOVERY_INVALID"
            ) from exc
        projection = recorder.projection()
        if projection.status == "PASS":
            status = "PASS"
        elif projection.terminal_no_fill is True:
            status = "TERMINAL_NO_FILL"
        else:
            return None
        return {
            "authorization_sha256": authorization.sha256,
            "result": CanaryExecutionResult(
                status=status,
                request_sha256=request.sha256,
                projection=projection,
                broker_write_boundary_crossed=True,
            ),
        }

    def execution_claimed(self, execution_key: str) -> bool:
        with Database.open(self.db_path) as db:
            return any(
                event.get("event_type") == "EXECUTION_CLAIMED"
                and event.get("execution_key") == execution_key
                for event in self._verified_events(db)
            )

    def persist_owner_pilot_authorization(self, authorization: Any) -> str:
        payload = authorization.model_dump(mode="json")
        with Database.open(self.db_path) as db, db.transaction():
            existing = next(
                (
                    event
                    for event in reversed(self._verified_events(db))
                    if event.get("event_type") == "OWNER_PILOT_AUTHORIZED"
                    and event.get("owner_pilot_authorization_sha256")
                    == authorization.sha256
                ),
                None,
            )
            if existing is not None:
                return str(existing["event_sha256"])
            return self._append_in_transaction(
                db,
                authorization_id=authorization.authorization_id,
                event_type="OWNER_PILOT_AUTHORIZED",
                body={
                    "owner_pilot_authorization_sha256": authorization.sha256,
                    "owner_pilot_authorization": payload,
                },
            )

    def persist_discovery_event(
        self, event_type: str, payload: Mapping[str, Any]
    ) -> str:
        with Database.open(self.db_path) as db, db.transaction():
            return self._append_in_transaction(
                db,
                authorization_id="CANARY_DISCOVERY",
                event_type=str(event_type),
                body={"discovery": dict(payload)},
            )

    def last_discovery_attempt_utc(self) -> datetime | None:
        with Database.open(self.db_path) as db:
            row = db.execute(
                "SELECT created_at_utc FROM canary_authorization_events "
                "WHERE authorization_id = ? ORDER BY sequence DESC LIMIT 1",
                ("CANARY_DISCOVERY",),
            ).fetchone()
        if row is None:
            return None
        created = row[0]
        if isinstance(created, str):
            return datetime.fromisoformat(created)
        return None

    def has_orphaned_durable_state(self) -> bool:
        """Return True if any non-active candidate has pending or ambiguous
        protected events that indicate in-flight work.

        Only proven terminal results with lifecycle evidence are completed
        history. Everything else for a
        non-active candidate is treated as pending/ambiguous and blocks
        recovery. Fail-closed on chain verification errors."""
        with Database.open(self.db_path) as db:
            try:
                events = self._verified_events(db)
            except ProductionRuntimeConfigurationError:
                return True
            active = self._active_candidate_event(events)
            recovered_candidates = self._reconciled_recovery_candidates(events)
            active_sha256 = (
                str(active.get("candidate_sha256") or "") if active else ""
            )

            # Build candidate_id -> candidate_sha256 map from CANDIDATE_SELECTED
            candidate_id_to_sha: dict[str, str] = {}
            for event in events:
                if event.get("event_type") == "CANDIDATE_SELECTED":
                    body = event.get("outcome") or {}
                    proposal = body.get("proposal") or {}
                    cid = str(proposal.get("candidate_id") or "")
                    csha = str(event.get("candidate_sha256") or "")
                    if cid and csha:
                        candidate_id_to_sha[cid] = csha

            # Group protected events by candidate_sha256
            by_candidate: dict[str, set[str]] = {}
            prewrite_blocked: set[str] = set()
            terminal_results: dict[str, Mapping[str, Any]] = {}
            lifecycle_events: dict[str, list[dict[str, Any]]] = {}
            for event in events:
                event_type = str(event.get("event_type") or "")
                if event_type not in {
                    "AUTHORIZED",
                    "EXECUTION_REQUEST",
                    "CANARY_RESULT",
                    "LIFECYCLE_RECEIPT",
                }:
                    continue

                candidate_sha256 = str(event.get("candidate_sha256") or "")
                if event_type == "LIFECYCLE_RECEIPT" and not candidate_sha256:
                    # LIFECYCLE_RECEIPT stores canary_id in authorization_id
                    # and inside body.receipt.canary_id
                    receipt = (event.get("receipt") or {})
                    canary_id = str(receipt.get("canary_id") or "")
                    candidate_sha256 = candidate_id_to_sha.get(canary_id, "")

                if not candidate_sha256:
                    # Ambiguous attribution → fail-closed
                    return True
                by_candidate.setdefault(candidate_sha256, set()).add(event_type)
                if event_type == "LIFECYCLE_RECEIPT":
                    lifecycle_events.setdefault(candidate_sha256, []).append(event)
                result = event.get("result") or {}
                completed = self._completed_canary_result(result)
                if (
                    event_type == "CANARY_RESULT"
                    and completed
                ):
                    if result.get("status") == "BLOCKED":
                        prewrite_blocked.add(candidate_sha256)
                    else:
                        terminal_results[candidate_sha256] = result

            for candidate_sha256, event_types in by_candidate.items():
                if candidate_sha256 == active_sha256:
                    continue
                if candidate_sha256 in recovered_candidates:
                    continue
                if candidate_sha256 in prewrite_blocked and "LIFECYCLE_RECEIPT" not in event_types:
                    continue
                # A receipt alone may only prove submission, not completion.
                if (
                    candidate_sha256 in terminal_results
                    and "LIFECYCLE_RECEIPT" in event_types
                    and self._terminal_receipts_match(
                        terminal_results[candidate_sha256],
                        lifecycle_events.get(candidate_sha256, []),
                    )
                ):
                    continue
                # Anything else for a non-active candidate is pending or ambiguous
                return True
        return False

    def persist_candidate(
        self, outcome: Any, evidence: Mapping[str, Any], validation: Any
    ) -> str:
        proposal = outcome.proposal
        if proposal is None:
            raise ProductionRuntimeConfigurationError("CANARY_CANDIDATE_REQUIRED")
        with Database.open(self.db_path) as db, db.transaction():
            existing = self._active_candidate_event(self._verified_events(db))
            if existing is not None:
                if existing.get("candidate_sha256") != proposal.sha256:
                    raise ProductionRuntimeConfigurationError(
                        "CANARY_CANDIDATE_CONFLICT"
                    )
                return str(existing["event_sha256"])
            return self._append_in_transaction(
                db,
                authorization_id=proposal.candidate_id,
                event_type="CANDIDATE_SELECTED",
                body={
                    "candidate_sha256": proposal.sha256,
                    "outcome": outcome.model_dump(mode="json"),
                    "capability_evidence": dict(evidence),
                    "validation": validation.model_dump(mode="json"),
                },
            )

    @staticmethod
    def _terminal_receipts_match(
        result: Mapping[str, Any], events: list[dict[str, Any]]
    ) -> bool:
        from .canary_authority import (
            CanaryBrokerLifecycleReceipt, CanaryLifecycleError,
            CanaryLifecycleProjection, CanaryLifecycleRecorder,
        )

        try:
            expected = CanaryLifecycleProjection.model_validate(result.get("projection"))
            recorder = CanaryLifecycleRecorder(
                expected.canary_id, expected.account_identity_sha256,
                expected.product_family_sha256, expected.contract_identity_sha256,
            )
            for event in events:
                receipt = CanaryBrokerLifecycleReceipt.model_validate(event.get("receipt"))
                if receipt.sha256 != event.get("receipt_sha256"):
                    return False
                recorder.record(receipt)
            return recorder.projection() == expected
        except (ValueError, TypeError, CanaryLifecycleError):
            return False

    @staticmethod
    def _completed_canary_result(result: Mapping[str, Any]) -> bool:
        from .canary_authority import CanaryLifecycleProjection, CanaryLifecycleRecorder

        if not isinstance(result, Mapping):
            return False
        status = result.get("status")
        if status == "BLOCKED":
            return (
                result.get("broker_write_boundary_crossed") is False
                and result.get("projection") is None
            )
        if status not in {"PASS", "TERMINAL_NO_FILL"}:
            return False
        if result.get("broker_write_boundary_crossed") is not True:
            return False
        try:
            projection = CanaryLifecycleProjection.model_validate(result.get("projection"))
        except ValueError:
            return False
        if projection.terminal_event_sha256 is None:
            return False
        if status == "PASS":
            return (
                projection.status == "PASS"
                and projection.full_lifecycle_verified is True
                and projection.flat is True
                and projection.terminal_no_fill is False
                and projection.completed_steps == CanaryLifecycleRecorder._SEQUENCE
            )
        return (
            projection.status == "TRANSMIT_ONLY"
            and projection.terminal_no_fill is True
            and projection.full_lifecycle_verified is False
            and projection.completed_steps == ("SUBMITTED", "BROKER_BOUND", "TERMINAL_NO_FILL")
        )

    @staticmethod
    def _reconciled_recovery_candidates(events: list[dict[str, Any]]) -> set[str]:
        """Retire proven Owner recoveries without granting lifecycle certification."""
        retired: set[str] = set()
        for index, marker in enumerate(events):
            if marker.get("event_type") == "CANARY_PREWRITE_ABORT_RECONCILED":
                candidate = str(marker.get("candidate_sha256") or "")
                prior = events[:index]
                requests = [e for e in prior if e.get("event_type") == "EXECUTION_REQUEST"
                            and e.get("candidate_sha256") == candidate]
                if len(requests) == 1:
                    from .canary_execution import CanaryExecutionRequest
                    try:
                        request = CanaryExecutionRequest.model_validate(requests[0].get("request"))
                        if (request.sha256 == marker.get("request_sha256") == requests[0].get("request_sha256")
                                and sha256_json(marker.get("broker_evidence")) == marker.get("broker_evidence_sha256")
                                and _ProductionCanaryStore._prewrite_abort_proven(events, request)):
                            retired.add(candidate)
                    except (ValueError, TypeError):
                        pass
                continue
            if marker.get("event_type") != "CANARY_RECOVERY_RECONCILED":
                continue
            candidate = marker.get("candidate_sha256")
            request_sha = marker.get("request_sha256")
            evidence_sha = marker.get("evidence_sha256")
            prior = events[:index]
            requests = [e.get("request") for e in prior
                        if e.get("event_type") == "EXECUTION_REQUEST"
                        and e.get("candidate_sha256") == candidate
                        and sha256_json(e.get("request")) == request_sha]
            if len(requests) != 1 or not isinstance(requests[0], dict):
                continue
            request = requests[0]
            net_reconciled = any(
                e.get("event_type") == "BROKER_NET_PNL_RECONCILED"
                and e.get("candidate_sha256") == candidate
                and e.get("request_sha256") == request_sha
                and e.get("evidence_sha256") == evidence_sha
                for e in prior
            )
            if not net_reconciled:
                continue
            for event in prior:
                if (event.get("event_type") != "CANARY_RECOVERY_RESULT"
                        or event.get("candidate_sha256") != candidate
                        or event.get("original_request_sha256") != request_sha):
                    continue
                result = event.get("result") or {}
                facts = (result.get("broker_validation") or {}).get("broker_facts") or {}
                if not facts:
                    # Older immediate-fill recoveries stored compact order facts.
                    # Bind their exact execution identities to a verified flat snapshot.
                    compact = result.get("broker_validation") or {}
                    order = result.get("order") or {}
                    for observed in prior:
                        value = observed.get("facts") or {}
                        if (observed.get("event_type") != "BROKER_FACTS_OBSERVED"
                                or observed.get("request_sha256") != request_sha
                                or observed.get("facts_sha256") != marker.get("facts_sha256")
                                or sha256_json(value) != observed.get("facts_sha256")):
                            continue
                        try:
                            fills = value.get("fills") or []
                            entry_id = compact.get("entry_execution_id_sha256")
                            exit_ids = compact.get("exit_execution_ids_sha256") or []
                            entry = [f for f in fills if f.get("execution_id_sha256") == entry_id]
                            exits = [f for f in fills if f.get("execution_id_sha256") in exit_ids]
                            if (compact.get("original_request_sha256") != request_sha
                                    or compact.get("request_sha256") != event.get("request_sha256")
                                    or compact.get("account_identity_sha256") != request.get("account_identity_sha256")
                                    or compact.get("contract_identity_sha256") != value.get("contract_identity_sha256")
                                    or value.get("contract_identity_sha256") != sha256_json(request.get("canonical_contract"))
                                    or Decimal(str(compact.get("post_position_quantity"))) != 0
                                    or len(entry) != 1 or not exit_ids
                                    or len(set(exit_ids)) != len(exit_ids) or len(exits) != len(exit_ids)
                                    or len(fills) != len(entry) + len(exits)
                                    or len({f.get("execution_id_sha256") for f in fills}) != len(fills)
                                    or order.get("clientId") != WRITER_CLIENT_ID
                                    or int(order.get("permId", 0)) <= 0
                                    or order.get("orderRef") != f"codex-ibkr-paper-30d-canary-recovery-{event.get('request_sha256', '')[:12]}"):
                                continue
                            entry = entry[0]
                            if (entry.get("order_id") != compact.get("entry_order_id")
                                    or entry.get("perm_id") != compact.get("entry_perm_id")
                                    or int(entry.get("perm_id", 0)) <= 0
                                    or entry.get("client_id") != WRITER_CLIENT_ID
                                    or entry.get("order_ref") != f"codex-ibkr-paper-30d-canary-entry-{request_sha[:12]}"
                                    or entry.get("action") != request["entry_terms"]["action"]
                                    or Decimal(str(entry.get("price"))) != Decimal(str(compact.get("entry_price")))
                                    or Decimal(str(entry.get("quantity"))) != Decimal(request["quantity"])
                                    or sum((Decimal(str(f.get("quantity"))) for f in exits), Decimal(0)) != Decimal(request["quantity"])
                                    or any(f.get("order_id") != order.get("orderId")
                                           or f.get("perm_id") != order.get("permId")
                                           or f.get("client_id") != WRITER_CLIENT_ID
                                           or f.get("order_ref") != order.get("orderRef")
                                           or f.get("action") != request["flat_return_plan"]["action"]
                                           or Decimal(str(f.get("quantity"))) <= 0 for f in exits)):
                                continue
                        except (ValueError, TypeError, KeyError, ArithmeticError):
                            continue
                        facts = value
                        break
                if sha256_json(facts) != marker.get("facts_sha256"):
                    def terminal_signature(value):
                        return sha256_json({k:v for k,v in value.items()
                            if k not in {"observed_at_utc", "average_cost"}})
                    refreshed = next((e.get("facts") for e in prior
                        if e.get("event_type") == "BROKER_FACTS_OBSERVED"
                        and e.get("request_sha256") == request_sha
                        and e.get("facts_sha256") == marker.get("facts_sha256")
                        and sha256_json(e.get("facts")) == e.get("facts_sha256")
                        and terminal_signature(e.get("facts") or {}) == terminal_signature(facts)), None)
                    if refreshed is not None:
                        facts = refreshed
                try:
                    flat = Decimal(str(facts.get("position_quantity"))) == 0
                    orders_empty = int(facts.get("open_order_count")) == 0
                except (ValueError, TypeError, ArithmeticError):
                    continue
                if (result.get("success") is True and result.get("status") == "FILLED"
                        and facts.get("complete") is True and flat and orders_empty
                        and facts.get("request_sha256") == request_sha
                        and facts.get("account_identity_sha256") == request.get("account_identity_sha256")
                        and sha256_json(facts) == marker.get("facts_sha256")
                        and evidence_sha):
                    retired.add(str(candidate))
        return retired

    @staticmethod
    def _prewrite_abort_proven(events: list[dict[str, Any]], request: Any) -> bool:
        from .canary_authority import CanaryBrokerLifecycleReceipt
        results = [e.get("result") or {} for e in events if e.get("event_type") == "CANARY_RESULT"
                   and e.get("candidate_sha256") == request.candidate_sha256]
        receipts = [e for e in events if e.get("event_type") == "LIFECYCLE_RECEIPT"
                    and (e.get("receipt") or {}).get("canary_id") == request.canary_id]
        if len(results) != 1 or len(receipts) != 1:
            return False
        result = results[0]
        try:
            receipt = CanaryBrokerLifecycleReceipt.model_validate(receipts[0].get("receipt"))
        except ValueError:
            return False
        return (result.get("status") == "BLOCKED" and result.get("broker_write_boundary_crossed") is False
                and result.get("projection") is None and result.get("request_sha256") == request.sha256
                and receipt.sha256 == receipts[0].get("receipt_sha256") and receipt.step == "SUBMITTED"
                and receipt.previous_receipt_sha256 is None and receipt.endpoint == "PAPER"
                and receipt.account_identity_sha256 == request.account_identity_sha256
                and receipt.contract_identity_sha256 == request.canonical_contract.sha256
                and receipt.product_family_sha256 == request.product_family.sha256
                and receipt.positions == 0 and receipt.open_orders == 0
                and receipt.broker_snapshot_sha256 == sha256_json({"request_sha256":request.sha256,"pre_write":True})
                and receipt.broker_event_id_sha256 == sha256_json({"request_sha256":request.sha256,"step":"SUBMITTED"}))

    def settle_prewrite_aborts(self) -> None:
        from .canary_execution import CanaryExecutionRequest
        from .ibkr_readonly_session import IBKRReadOnlySessionCollector
        with Database.open(self.db_path) as db:
            events = self._verified_events(db)
        retired = self._reconciled_recovery_candidates(events)
        for event in events:
            if event.get("event_type") != "EXECUTION_REQUEST":
                continue
            request = CanaryExecutionRequest.model_validate(event.get("request"))
            if (request.sha256 != event.get("request_sha256")
                    or request.candidate_sha256 in retired
                    or not self._prewrite_abort_proven(events, request)):
                continue
            # No SQLite transaction is held during broker collection.
            evidence = IBKRReadOnlySessionCollector().collect(client_id=19739, symbols=())
            self.reconcile_prewrite_abort(request, evidence)

    def reconcile_prewrite_abort(self, request: Any, evidence: Any) -> bool:
        """Settle a proven no-write intent using fresh read-only broker evidence."""
        from dataclasses import asdict
        from .ibkr_readonly_session import ReadOnlyBrokerEvidence
        from .ibkr_readonly import expected_identity_hash
        from .contract_ownership import ReleaseEvidence, ContractOwnershipStore
        from .sleeve_ledger import SleeveLedgerStore
        if not isinstance(evidence, ReadOnlyBrokerEvidence):
            raise ValueError("CANARY_PREWRITE_BROKER_EVIDENCE_REQUIRED")
        required = {"managed_accounts","account_summary","account_values","positions","open_orders","executions","current_time"}
        observed = datetime.fromisoformat(str(evidence.server_timestamp_utc).replace("Z", "+00:00"))
        if (not evidence.authenticated or not evidence.connected or not evidence.heartbeat_ok
                or observed.tzinfo is None or not 0 <= (datetime.now(timezone.utc)-observed).total_seconds() < 60
                or len(evidence.managed_accounts) != 1
                or expected_identity_hash(evidence.managed_accounts[0]) != request.account_identity_sha256
                or any(evidence.query_completeness.get(k) is not True for k in required)
                or evidence.open_orders
                or any(int(p.get("contract_id",0)) == request.canonical_contract.con_id
                       and Decimal(str(p.get("quantity"))) != 0 for p in evidence.positions)
                ):
            raise ValueError("CANARY_PREWRITE_FRESH_FLAT_EVIDENCE_REQUIRED")
        snapshot = asdict(evidence)
        snapshot_sha = sha256_json(snapshot)
        with Database.open(self.db_path) as db, db.transaction():
            events = self._verified_events(db)
            if request.candidate_sha256 in self._reconciled_recovery_candidates(events):
                return False
            original, proposal, _ = self._reservation_binding(events, request.execution_key, recovery=True)
            if original.sha256 != request.sha256 or not self._prewrite_abort_proven(events, request):
                raise ValueError("CANARY_PREWRITE_ABORT_PROOF_REQUIRED")
            ledger = SleeveLedgerStore(db)
            known_executions = {e.get("execution_id_sha256") for e in ledger._events()
                                if e.get("event_type") == "CANARY_FILL_IMPORTED"}
            if any(int(e.get("contract_id",0)) == request.canonical_contract.con_id
                   and e.get("execution_id_sha256") not in known_executions
                   and e.get("canonical_execution_id_sha256") not in known_executions for e in evidence.executions):
                raise ValueError("CANARY_PREWRITE_EXECUTION_UNCERTAIN")
            if any(p.contract_identity_sha256 == request.canonical_contract.sha256 and p.quantity != 0
                   for p in ledger.project(CapitalSleeve.CONTINUOUS_SLEEVE).positions):
                raise ValueError("CANARY_PREWRITE_LEDGER_NOT_FLAT")
            if not any(e["event_type"] == "LIABILITY_RELEASED" and e.get("reservation_key") == request.execution_key
                       for e in ledger._events()):
                ledger.release_liability_in_transaction(CapitalSleeve.CONTINUOUS_SLEEVE,
                    amount_usd=request.maximum_loss_usd, reservation_key=request.execution_key,
                    broker_snapshot_sha256=snapshot_sha)
            ownership = ContractOwnershipStore(db)
            owned = ownership.projection().owner_of(request.canonical_contract.sha256)
            if owned is not None:
                if owned.sleeve is not CapitalSleeve.CONTINUOUS_SLEEVE or owned.group_id != proposal.contract_group.group_id:
                    raise ValueError("CANARY_PREWRITE_OWNER_MISMATCH")
                ownership.release_in_transaction(request.canonical_contract.sha256,
                    ReleaseEvidence(position_quantity=Decimal(0),open_order_count=0,pending_execution_count=0,
                        child_position_count=0,fill_ambiguity=False,broker_snapshot_sha256=snapshot_sha,
                        expected_broker_snapshot_sha256=snapshot_sha,broker_snapshot_fresh=True))
            self._append_in_transaction(db, authorization_id=request.canary_id,
                event_type="CANARY_PREWRITE_ABORT_RECONCILED", body={
                    "candidate_sha256":request.candidate_sha256,"request_sha256":request.sha256,
                    "broker_evidence":snapshot,"broker_evidence_sha256":snapshot_sha,"broker_write_count":0})
        return True

    @staticmethod
    def _active_candidate_event(
        events: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        retired = _ProductionCanaryStore._reconciled_recovery_candidates(events)
        for event in reversed(events):
            candidate_sha256 = str(event.get("candidate_sha256") or "")
            if event.get("event_type") == "CANDIDATE_EXPIRED_UNUSED" or (
                event.get("event_type") == "CANARY_RESULT"
                and _ProductionCanaryStore._completed_canary_result(event.get("result") or {})
            ):
                retired.add(candidate_sha256)
            elif (
                event.get("event_type") == "CANDIDATE_SELECTED"
                and candidate_sha256 not in retired
            ):
                return event
        return None

    def expire_unused_candidate(
        self, candidate_sha256: str, now_utc: datetime
    ) -> bool:
        with Database.open(self.db_path) as db, db.transaction():
            events = self._verified_events(db)
            selected = self._active_candidate_event(events)
            if selected is None or selected.get("candidate_sha256") != candidate_sha256:
                return False
            protected_types = {
                "AUTHORIZED",
                "EXECUTION_REQUEST",
                "CANARY_RESULT",
                "LIFECYCLE_RECEIPT",
            }
            if any(
                event.get("event_type") in protected_types
                and event.get("candidate_sha256") == candidate_sha256
                for event in events
            ):
                return False
            from .canary_candidate import CanaryDiscoveryOutcome

            outcome = CanaryDiscoveryOutcome.model_validate(selected.get("outcome"))
            if (
                outcome.proposal is None
                or outcome.proposal.sha256 != candidate_sha256
                or now_utc < outcome.proposal.expires_at_utc
            ):
                return False
            self._append_in_transaction(
                db,
                authorization_id=outcome.proposal.candidate_id,
                event_type="CANDIDATE_EXPIRED_UNUSED",
                body={
                    "candidate_sha256": candidate_sha256,
                    "expired_at_utc": now_utc.isoformat(),
                },
            )
            return True

    def load_candidate(self) -> tuple[Any, dict[str, Any], Any] | None:
        from .canary_candidate import (
            CanaryCandidateValidationReceipt,
            CanaryDiscoveryOutcome,
        )

        with Database.open(self.db_path) as db:
            selected = self._active_candidate_event(self._verified_events(db))
        if selected is None:
            return None
        outcome = CanaryDiscoveryOutcome.model_validate(selected.get("outcome"))
        if outcome.proposal is None or outcome.proposal.sha256 != selected.get(
            "candidate_sha256"
        ):
            raise ProductionRuntimeConfigurationError("CANARY_CANDIDATE_HASH_MISMATCH")
        validation = CanaryCandidateValidationReceipt.model_validate(
            selected.get("validation")
        )
        return outcome, dict(selected.get("capability_evidence") or {}), validation

    def load_last_successful_candidate(self) -> tuple[Any, dict[str, Any], Any] | None:
        from .canary_candidate import (
            CanaryCandidateValidationReceipt,
            CanaryDiscoveryOutcome,
        )

        with Database.open(self.db_path) as db:
            events = self._verified_events(db)
        candidate_sha256 = next(
            (
                str(event.get("candidate_sha256") or "")
                for event in reversed(events)
                if event.get("event_type") == "CANARY_RESULT"
                and self._completed_canary_result(event.get("result") or {})
                and event.get("candidate_sha256")
            ),
            "",
        )
        if not candidate_sha256:
            return None
        selected = next(
            (
                event
                for event in reversed(events)
                if event.get("event_type") == "CANDIDATE_SELECTED"
                and event.get("candidate_sha256") == candidate_sha256
            ),
            None,
        )
        if selected is None:
            raise ProductionRuntimeConfigurationError(
                "CANARY_SUCCESSFUL_CANDIDATE_MISSING"
            )
        outcome = CanaryDiscoveryOutcome.model_validate(selected.get("outcome"))
        if outcome.proposal is None or outcome.proposal.sha256 != candidate_sha256:
            raise ProductionRuntimeConfigurationError("CANARY_CANDIDATE_HASH_MISMATCH")
        validation = CanaryCandidateValidationReceipt.model_validate(
            selected.get("validation")
        )
        return outcome, dict(selected.get("capability_evidence") or {}), validation

    def persist_result(self, candidate_sha256: str, result: Mapping[str, Any]) -> str:
        with Database.open(self.db_path) as db, db.transaction():
            existing = next(
                (
                    event
                    for event in reversed(self._verified_events(db))
                    if event.get("event_type") == "CANARY_RESULT"
                    and event.get("candidate_sha256") == candidate_sha256
                ),
                None,
            )
            if existing is not None:
                if existing.get("result") != dict(result):
                    raise ProductionRuntimeConfigurationError("CANARY_RESULT_CONFLICT")
                return str(existing["event_sha256"])
            return self._append_in_transaction(
                db,
                authorization_id=candidate_sha256,
                event_type="CANARY_RESULT",
                body={
                    "candidate_sha256": candidate_sha256,
                    "result": dict(result),
                },
            )

    def load_result(self, candidate_sha256: str) -> dict[str, Any] | None:
        with Database.open(self.db_path) as db:
            result = next(
                (
                    event
                    for event in reversed(self._verified_events(db))
                    if event.get("event_type") == "CANARY_RESULT"
                    and event.get("candidate_sha256") == candidate_sha256
                ),
                None,
            )
        return None if result is None else dict(result.get("result") or {})

    @staticmethod
    def _reservation_binding(
        events: list[dict[str, Any]], execution_key: str, *, recovery: bool = False
    ) -> tuple[Any, Any, Any]:
        from .canary_authority import CanaryAuthorityValidator, CanaryExecutionTarget
        from .canary_candidate import CanaryCandidateProposal
        from .canary_execution import CanaryExecutionRequest, CanaryPreWriteBlocked
        from .multi_universe_models import CanaryAuthorization

        requested = [
            event for event in events
            if event.get("event_type") == "EXECUTION_REQUEST"
            and (event.get("request") or {}).get("execution_key") == execution_key
        ]
        if len(requested) != 1:
            raise CanaryPreWriteBlocked(("CANARY_EXECUTION_REQUEST_REQUIRED",))
        request_event = requested[0]
        try:
            request = CanaryExecutionRequest.model_validate(request_event.get("request"))
            candidate = next((
                event for event in reversed(events)
                if event.get("event_type") == "CANDIDATE_SELECTED"
                and event.get("candidate_sha256") == request.candidate_sha256
            ), None)
            authorized = next((
                event for event in reversed(events)
                if event.get("event_type") == "AUTHORIZED"
                and event.get("candidate_sha256") == request.candidate_sha256
                and event.get("authorization_sha256") == request.authorization_sha256
            ), None)
            if candidate is None or authorized is None:
                raise CanaryPreWriteBlocked(("CANARY_RESERVATION_BINDING_REQUIRED",))
            proposal = CanaryCandidateProposal.model_validate(
                (candidate.get("outcome") or {}).get("proposal"))
            authorization = CanaryAuthorization.model_validate(authorized.get("authorization"))
        except ValueError as exc:
            raise CanaryPreWriteBlocked(("CANARY_RESERVATION_BINDING_INVALID",)) from exc
        if (
            request.sha256 != request_event.get("request_sha256")
            or request.candidate_sha256 != request_event.get("candidate_sha256")
            or proposal.sha256 != request.candidate_sha256
            or authorization.sha256 != request.authorization_sha256
            or request.canary_id != proposal.candidate_id
            or proposal.contract_group.sleeve is not CapitalSleeve.CONTINUOUS_SLEEVE
            or any(getattr(request, field) != getattr(proposal, field) for field in (
                "account_identity_sha256", "successor_definition_sha256",
                "product_family", "canonical_contract", "entry_terms", "quantity",
                "maximum_debit_usd", "maximum_loss_usd", "fee_allowance_usd",
                "flat_return_plan",
            ))
            or not {member.sha256 for member in proposal.contract_group.member_contracts}
            <= set(authorization.contract_scope_sha256)
        ):
            raise CanaryPreWriteBlocked(("CANARY_RESERVATION_BINDING_MISMATCH",))
        now = request.created_at_utc if recovery else datetime.now(timezone.utc)
        if not recovery and (
            _ProductionCanaryStore._active_candidate_event(events) != candidate
            or not proposal.created_at_utc <= now < proposal.expires_at_utc
        ):
            raise CanaryPreWriteBlocked(("CANARY_CANDIDATE_NOT_ACTIVE",))
        authority = CanaryAuthorityValidator.validate(authorization, CanaryExecutionTarget(
            endpoint="PAPER", account_identity_sha256=request.account_identity_sha256,
            successor_definition_sha256=request.successor_definition_sha256,
            product_family_sha256=request.product_family.sha256,
            contract_identity_sha256=request.canonical_contract.sha256,
            debit_usd=request.maximum_debit_usd, maximum_loss_usd=request.maximum_loss_usd,
            estimated_fees_usd=request.fee_allowance_usd, order_count=2,
            capital_replenishment_usd=Decimal("0"), sleeve_transfer_usd=Decimal("0"),
        ), now)
        if authority.status != "PASS":
            raise CanaryPreWriteBlocked(authority.reason_codes)
        return request, proposal, authorization

    @staticmethod
    def _reserve_ownership_in_transaction(db: Any, request: Any, proposal: Any) -> None:
        from .canary_execution import CanaryPreWriteBlocked
        from .contract_ownership import ContractOwnershipStore, OwnershipError
        from .sleeve_ledger import SleeveLedgerStore, SleeveLedgerError

        try:
            ContractOwnershipStore(db).reserve_group_in_transaction(proposal.contract_group)
            ledger = SleeveLedgerStore(db)
            reservations = [
                event for event in ledger._events()
                if event.get("event_type") == "LIABILITY_RESERVED"
                and event.get("reservation_key") == request.execution_key
            ]
            if reservations:
                if len(reservations) != 1 or (
                    reservations[0].get("sleeve") != CapitalSleeve.CONTINUOUS_SLEEVE.value
                    or Decimal(str(reservations[0].get("amount_usd"))) != request.maximum_loss_usd
                ):
                    raise CanaryPreWriteBlocked(("CANARY_LIABILITY_RESERVATION_CONFLICT",))
                if any(
                    event.get("event_type") == "LIABILITY_RELEASED"
                    and event.get("reservation_key") == request.execution_key
                    for event in ledger._events()
                ):
                    raise CanaryPreWriteBlocked(("CANARY_LIABILITY_ALREADY_RELEASED",))
            else:
                ledger.reserve_liability_in_transaction(
                    CapitalSleeve.CONTINUOUS_SLEEVE,
                    amount_usd=request.maximum_loss_usd,
                    reservation_key=request.execution_key,
                )
        except (OwnershipError, SleeveLedgerError) as exc:
            raise CanaryPreWriteBlocked((str(exc),)) from exc

    @staticmethod
    def _reservation_body(request: Any, proposal: Any) -> dict[str, Any]:
        return {
            "execution_key": request.execution_key,
            "candidate_sha256": proposal.sha256,
            "request_sha256": request.sha256,
            "authorization_sha256": request.authorization_sha256,
            "contract_group_sha256": proposal.contract_group.sha256,
            "maximum_loss_usd": str(request.maximum_loss_usd),
            "capital_sleeve": CapitalSleeve.CONTINUOUS_SLEEVE.value,
        }

    def reserve_recovery_ownership(self, request: Any) -> str:
        """Attribute the original claimed canary without changing broker authority."""
        from .canary_execution import CanaryPreWriteBlocked

        with Database.open(self.db_path) as db, db.transaction():
            events = self._verified_events(db)
            original, proposal, _ = self._reservation_binding(
                events, request.execution_key, recovery=True)
            if request.sha256 != original.sha256:
                raise CanaryPreWriteBlocked(("CANARY_EXECUTION_REQUEST_HASH_MISMATCH",))
            claims = [
                event for event in events
                if event.get("event_type") == "EXECUTION_CLAIMED"
                and event.get("execution_key") == original.execution_key
            ]
            if len(claims) != 1:
                raise CanaryPreWriteBlocked(("CANARY_EXECUTION_CLAIM_REQUIRED",))
            body = self._reservation_body(original, proposal)
            if any(
                field in claims[0] and claims[0][field] != value
                for field, value in body.items()
            ):
                raise CanaryPreWriteBlocked(("CANARY_EXECUTION_CLAIM_MISMATCH",))
            self._reserve_ownership_in_transaction(db, original, proposal)
            existing = next((
                event for event in events
                if event.get("event_type") == "RECOVERY_OWNERSHIP_RESERVED"
                and event.get("execution_key") == original.execution_key
            ), None)
            if existing is not None:
                if any(existing.get(field) != value for field, value in body.items()):
                    raise CanaryPreWriteBlocked(("CANARY_RECOVERY_RESERVATION_CONFLICT",))
                return str(existing["event_sha256"])
            return self._append_in_transaction(
                db, authorization_id=original.execution_key,
                event_type="RECOVERY_OWNERSHIP_RESERVED", body=body)

    def begin_write(self, execution_key: str) -> bool:
        with Database.open(self.db_path) as db, db.transaction():
            from .experiment_control import KillSwitchStore

            events = self._verified_events(db)
            if KillSwitchStore(db).current() != "KILL_SWITCH_CLEAR":
                return False
            if any(
                event.get("event_type") == "EXECUTION_CLAIMED"
                and event.get("execution_key") == execution_key
                for event in events
            ):
                return False
            request, proposal, _ = self._reservation_binding(events, execution_key)
            self._reserve_ownership_in_transaction(db, request, proposal)
            self._append_in_transaction(
                db,
                authorization_id=execution_key,
                event_type="EXECUTION_CLAIMED",
                body=self._reservation_body(request, proposal),
            )
            return True

    def persist_receipt(self, receipt: Any) -> None:
        with Database.open(self.db_path) as db, db.transaction():
            if any(
                event.get("authorization_id") == receipt.canary_id
                and event.get("event_type") == "LIFECYCLE_RECEIPT"
                and event.get("receipt_sha256") == receipt.sha256
                for event in self._verified_events(db)
            ):
                return
            self._append_in_transaction(
                db,
                authorization_id=receipt.canary_id,
                event_type="LIFECYCLE_RECEIPT",
                body={
                    "receipt_sha256": receipt.sha256,
                    "receipt": receipt.model_dump(mode="json"),
                },
            )

    def authority_evidence(
        self, broker: Any, request: Any, base_evidence: dict[str, Any]
    ) -> dict[str, Any]:
        del broker, base_evidence
        from .multi_universe_models import CanaryAuthorization

        with Database.open(self.db_path) as db:
            from .experiment_control import KillSwitchStore

            kill_switch_clear = KillSwitchStore(db).current() == "KILL_SWITCH_CLEAR"
            events = self._verified_events(db)
            transition_row = db.execute(
                "SELECT phase,payload_json FROM successor_transition_events "
                "ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            active_release = None
            if transition_row is not None and str(transition_row[0]) == "ACTIVE":
                from .epoch_manifest import PRODUCT_ADAPTER_CONTRACT_SHA256
                from .multi_universe_transition import MultiUniverseTransitionCoordinator
                root = self.db_path.resolve().parents[2]
                active_release = MultiUniverseTransitionCoordinator(db).active_recertification_release_sha256(
                    request.account_identity_sha256,
                    _current_head(root),
                    PRODUCT_ADAPTER_CONTRACT_SHA256,
                )
        if transition_row is None:
            return {"fresh": False}
        transition_payload = json.loads(str(transition_row[1]))
        target = dict(transition_payload.get("target") or {})
        authorization = None
        candidate_sha256 = None
        for payload in reversed(events):
            if payload.get("event_type") != "AUTHORIZED":
                continue
            if payload.get("authorization_sha256") == request.authorization_sha256:
                authorization = CanaryAuthorization.model_validate(
                    payload.get("authorization")
                )
                candidate_sha256 = payload.get("candidate_sha256")
                break
        now = datetime.now(timezone.utc)
        return {
            "kill_switch_clear": kill_switch_clear,
            "transition_phase": str(transition_row[0]),
            "active_recertification_authorized": active_release is not None,
            "active_recertification_release_sha256": active_release,
            "ordinary_entry_authority": False,
            "paper_only": True,
            "fresh": bool(
                authorization is not None
                and authorization.issued_at_utc <= now < authorization.expires_at_utc
            ),
            "candidate_sha256": candidate_sha256,
            "authorization_sha256": (
                None if authorization is None else authorization.sha256
            ),
            "authorization": authorization,
            "account_identity_sha256": target.get("account_identity_sha256"),
            "successor_definition_sha256": target.get("successor_definition_sha256"),
            "writer_binding_sha256": target.get("writer_binding_sha256"),
            "request_sha256": request.sha256,
        }


class _ProductionClock:
    def __init__(self, db: Any, epoch_id: str | None) -> None:
        self.db = db
        self.epoch_id = epoch_id

    def state(self) -> str:
        from .experiment_control import ExperimentClockStore

        store = ExperimentClockStore(self.db)
        clock = (
            store.load()
            if self.epoch_id is None
            else store.clock_for_epoch(self.epoch_id)
        )
        now = datetime.now(timezone.utc)
        if now < clock.start_utc:
            return "NOT_STARTED"
        if now >= clock.end_utc:
            return "EXPIRED"
        return "ACTIVE"


def _verified_registry_binding(db: Any, plan: Any) -> dict[str, Any] | None:
    rows = db.execute(
        "SELECT payload_json,payload_sha256 FROM experiment_order_registry "
        "WHERE order_ref=? AND perm_id>0 ORDER BY sequence DESC",
        (plan.order_binding.order_ref,),
    ).fetchall()
    row = next(
        (
            candidate
            for candidate in rows
            if (
                (payload := json.loads(str(candidate[0]))).get("lifecycle_event")
                == "BROKER_BOUND"
                or (
                    payload.get("lifecycle_event") is None
                    and payload.get("plan_sha256") is not None
                    and isinstance(payload.get("contract"), dict)
                )
            )
        ),
        None,
    )
    if row is None:
        return None
    payload = json.loads(str(row[0]))
    if sha256_json(payload) != str(row[1]):
        raise ProductionRuntimeConfigurationError("ORDER_REGISTRY_HASH_MISMATCH")
    if (
        payload.get("plan_sha256") != plan.sha256
        and plan.predecessor_plan_sha256 is None
    ):
        raise ProductionRuntimeConfigurationError("PLAN_BINDING_MISMATCH")
    account = str(payload.get("account") or "")
    contract = dict(payload.get("contract") or {})
    binding = plan.order_binding
    checks = (
        str(payload.get("order_ref") or "") == binding.order_ref,
        binding.ibkr_order_id is None
        or int(payload.get("ibkr_order_id") or 0) == binding.ibkr_order_id,
        binding.perm_id is None or int(payload.get("perm_id") or 0) == binding.perm_id,
        int(payload.get("execution_client_id") or -1) == binding.execution_client_id,
        expected_identity_hash(account) == binding.account_identity_sha256,
        sha256_json(contract) == binding.contract_identity_sha256,
        str(payload.get("action") or "").upper() == binding.action,
    )
    if not all(checks):
        raise ProductionRuntimeConfigurationError("ORDER_REGISTRY_IDENTITY_MISMATCH")
    combo_legs = list(contract.get("comboLegs") or [])
    leg_hashes = tuple(sha256_json(leg) for leg in combo_legs) or (
        sha256_json(contract),
    )
    return {
        "plan_id": plan.plan_id,
        "plan_sha256": plan.sha256,
        "order_ref": str(payload.get("order_ref") or ""),
        "order_id": int(payload.get("ibkr_order_id") or 0),
        "perm_id": int(payload.get("perm_id") or 0),
        "execution_client_id": int(payload.get("execution_client_id") or -1),
        "account_identity_sha256": expected_identity_hash(account),
        "contract_id": int(contract.get("conId") or 0),
        "contract_identity_sha256": sha256_json(contract),
        "contract_leg_identity_sha256": leg_hashes,
    }


class ProductionContinuityPoller:
    """Evaluate durable model-authored plans and submit at most one exact command."""

    _TERMINAL_FLAT_GRACE_SECONDS = 60

    def __init__(
        self,
        *,
        coordinator: BrokerWriteCoordinator,
        config: Any,
        preflight: Any,
    ) -> None:
        self.coordinator = coordinator
        self.config = config
        self.preflight = preflight
        self.allocate_sequence = _sequence_allocator(coordinator)
        self.poll_results: list[dict[str, Any]] = []

    @staticmethod
    def _execution_counts(db: Any, plan_id: str) -> dict[str, int]:
        rows = db.execute(
            "SELECT json_extract(e.payload_json,'$.selected_contingency_id'),COUNT(*) "
            "FROM continuity_execution_events x "
            "JOIN continuity_evaluation_events e ON e.evaluation_id=x.evaluation_id "
            "WHERE x.plan_id=? GROUP BY 1",
            (plan_id,),
        ).fetchall()
        return {str(key): int(count) for key, count in rows if key is not None}

    @classmethod
    def _expired_plan_is_broker_flat(cls, plan: Any, facts: Any) -> bool:
        if facts.broker_time_utc < (
            plan.plan_valid_until
            + timedelta(seconds=cls._TERMINAL_FLAT_GRACE_SECONDS)
        ):
            return False
        values = {
            item.fact.value: item.canonical_value for item in facts.facts
        }
        try:
            remaining = Decimal(str(values["ORDER_REMAINING_QUANTITY"]))
        except (KeyError, ArithmeticError, ValueError):
            return False
        return bool(
            str(values.get("ORDER_STATUS") or "")
            in {"ABSENT", "CANCELLED", "REJECTED", "FILLED"}
            and remaining == 0
            and values.get("POSITION_EXISTS") is False
        )

    @contextmanager
    def _poll_phase(
        self, store: ContinuityStore, correlation_id: str, phase: str
    ):
        """Structured instrumentation for poll_once operations.
        Logs phase start/end to the continuity watchdog event stream
        without exposing account identifiers or secrets."""
        start = time.monotonic()
        exc_info: BaseException | None = None
        try:
            yield
        except BaseException as exc:
            exc_info = exc
            raise
        finally:
            try:
                store.append_watchdog_event(
                    "__continuity_watchdog__",
                    "POLL_PHASE",
                    {
                        "correlation_id": correlation_id,
                        "phase": phase,
                        "duration_seconds": round(time.monotonic() - start, 3),
                        "error_type": type(exc_info).__name__ if exc_info else None,
                    },
                )
            except Exception:
                pass

    def __call__(self, db: Any, broker: ReadOnlyContinuityBroker, _: Any) -> Any:
        from concurrent.futures import TimeoutError as FutureTimeout
        from types import SimpleNamespace

        from .continuity_evaluator import ContinuityEvaluator, ContinuityFactCollector
        from .continuity_executor import ContinuityExecutor
        from .experiment_ledger import AutonomousExperimentLedger
        from .provider_lifecycle import BrokerTimeEvidence

        correlation_id = str(new_uuid7())
        store = ContinuityStore(db)
        self.poll_results = []
        if callable(getattr(broker, "begin_poll", None)):
            broker.begin_poll()
        with self._poll_phase(store, correlation_id, "POLL_ENTER"):
            for plan in store.active_plans():
                binding = _verified_registry_binding(db, plan)
                if binding is None:
                    continue
                identity = SimpleNamespace(
                    order_ref=binding["order_ref"],
                    ibkr_order_id=binding["order_id"],
                    perm_id=binding["perm_id"],
                    execution_client_id=binding["execution_client_id"],
                    account_identity_sha256=binding["account_identity_sha256"],
                    contract_id=binding["contract_id"],
                    contract_identity_sha256=binding["contract_identity_sha256"],
                )
                observed_at = datetime.now(timezone.utc)
                with self._poll_phase(store, correlation_id, "BROKER_TIME"):
                    broker_time = broker.reqCurrentTime()
                if broker_time.tzinfo is None or broker_time.utcoffset() is None:
                    broker_time = broker_time.replace(tzinfo=timezone.utc)
                time_evidence = BrokerTimeEvidence.create_authenticated_paper(
                    time_utc=broker_time,
                    observed_at_utc=observed_at,
                    account_identity_sha256=str(self.preflight.expected_account_hash),
                )
                collector = ContinuityFactCollector(
                    store,
                    broker,
                    AutonomousExperimentLedger(
                        db, allocation=Decimal(str(self.config.initial_allocation))
                    ),
                    _ProductionClock(db, self.config.target_successor_epoch_id),
                )
                def _log_broker_phase(name: str, duration: float, exc: BaseException | None) -> None:
                    try:
                        store.append_watchdog_event(
                            "__continuity_watchdog__",
                            "POLL_PHASE",
                            {
                                "correlation_id": correlation_id,
                                "phase": f"BROKER_{name}",
                                "duration_seconds": round(duration, 3),
                                "error_type": type(exc).__name__ if exc else None,
                            },
                        )
                    except Exception:
                        pass

                broker._instrument = _log_broker_phase
                try:
                    with self._poll_phase(store, correlation_id, "COLLECT_FACTS"):
                        facts = collector.collect(
                            SimpleNamespace(order_binding=identity),
                            broker_time_utc=time_evidence,
                        )
                finally:
                    broker._instrument = None
                if self._expired_plan_is_broker_flat(plan, facts):
                    store.append_plan_event(
                        "TERMINAL",
                        plan,
                        event_id=f"continuity-terminal-flat:{plan.plan_id}:{plan.sha256}",
                        bindings={
                            "reason_code": "EXPIRED_PLAN_BROKER_FLAT",
                            "fact_snapshot_sha256": facts.evidence_sha256,
                            "broker_time_utc": facts.broker_time_utc.isoformat(),
                        },
                    )
                    self.poll_results.append(
                        {
                            "plan_id": plan.plan_id,
                            "order_ref": plan.order_binding.order_ref,
                            "action": "TERMINALIZED",
                            "reason": "EXPIRED_PLAN_BROKER_FLAT",
                        }
                    )
                    continue
                evaluation = ContinuityEvaluator(
                    execution_counts=self._execution_counts(db, plan.plan_id)
                ).evaluate(plan, facts)
                store.append_evaluation(evaluation, plan.order_binding.order_ref)
                if (
                    evaluation.authority_active is not True
                    or evaluation.selected_action is None
                    or evaluation.execution_ordinal is None
                ):
                    continue
                with self._poll_phase(store, correlation_id, "ORDER_SNAPSHOT"):
                    snapshot = broker.current_order_snapshot(identity)
                if snapshot is None:
                    self.poll_results.append({
                        "plan_id": plan.plan_id,
                        "order_ref": plan.order_binding.order_ref,
                        "action": "NO_ACTION",
                        "reason": "ORDER_SNAPSHOT_ABSENT",
                    })
                    continue
                active_binding = {
                    **binding,
                    "observed_state_sha256": snapshot["state_sha256"],
                    "current_total_quantity": snapshot["totalQuantity"],
                    "current_limit_price": snapshot["limitPrice"],
                    "current_tif": snapshot["tif"],
                    "current_good_till_date_utc": snapshot["orderAttributes"].get(
                        "goodTillDate"
                    ),
                    "current_maximum_liability": str(
                        plan.order_binding.original_maximum_liability
                        or plan.maximum_authorized_liability
                    ),
                }
                fact_values = {
                    item.fact.value: item.canonical_value for item in facts.facts
                }
                executor = ContinuityExecutor(
                    plan_reader=lambda plan_id, value=plan: value,
                    active_binding_reader=lambda plan_id, value=active_binding: value,
                    fact_values_reader=lambda digest, value=fact_values: value,
                    fresh_gate_checker=lambda authority_class: (),
                    durable_sequence_allocator=self.allocate_sequence,
                )
                command = executor.build_command(evaluation)

                active_intent = store.active_execution_intent()
                if active_intent is not None:
                    same_scope = (
                        active_intent["plan_id"] == plan.plan_id
                        and active_intent["order_ref"]
                        == plan.order_binding.order_ref
                    )
                    reason = (
                        "ACTIVE_INTENT_BARRIER"
                        if same_scope
                        else "GLOBAL_ACTIVE_INTENT_BARRIER"
                    )
                    store.append_watchdog_event(
                        "__continuity_watchdog__",
                        "RECONCILIATION_REQUIRED",
                        {
                            "correlation_id": correlation_id,
                            "plan_id": plan.plan_id,
                            "order_ref": plan.order_binding.order_ref,
                            "reason": reason,
                            "blocking_intent_id": active_intent["intent_id"],
                        },
                    )
                    self.poll_results.append(
                        {
                            "plan_id": plan.plan_id,
                            "order_ref": plan.order_binding.order_ref,
                            "action": "BLOCKED",
                            "reason": reason,
                        }
                    )
                    continue

                # Durable idempotency barrier: atomically reserve intent.
                # If an active intent already blocks this scope, skip.
                try:
                    _, intent_id = store.reserve_execution_intent(
                        plan_id=plan.plan_id,
                        order_ref=plan.order_binding.order_ref,
                        evaluation_id=evaluation.evaluation_id,
                        execution_key=command.execution_key,
                        command_type=command.command_type.value,
                        command_sha256=command.sha256,
                        payload={
                            "correlation_id": correlation_id,
                            "evaluation_sha256": evaluation.sha256,
                            "fact_snapshot_sha256": evaluation.fact_snapshot_sha256,
                        },
                    )
                except ContinuityStoreError as exc:
                    if "ACTIVE_INTENT_BARRIER" in str(exc):
                        store.append_watchdog_event(
                            "__continuity_watchdog__",
                            "RECONCILIATION_REQUIRED",
                            {
                                "correlation_id": correlation_id,
                                "plan_id": plan.plan_id,
                                "order_ref": plan.order_binding.order_ref,
                                "reason": "ACTIVE_INTENT_BARRIER",
                            },
                        )
                        self.poll_results.append({
                            "plan_id": plan.plan_id,
                            "order_ref": plan.order_binding.order_ref,
                            "action": "BLOCKED",
                            "reason": "ACTIVE_INTENT_BARRIER",
                        })
                        continue
                    raise
                with self._poll_phase(store, correlation_id, "COORDINATOR_SUBMIT"):
                    future = self.coordinator.submit(command)
                # Update intent to reflect that submission was attempted.
                store.transition_execution_intent(
                    intent_id=intent_id,
                    plan_id=plan.plan_id,
                    order_ref=plan.order_binding.order_ref,
                    evaluation_id=evaluation.evaluation_id,
                    execution_key=command.execution_key,
                    intent_state="SUBMISSION_ATTEMPTED",
                    command_type=command.command_type.value,
                    command_sha256=command.sha256,
                    payload={"correlation_id": correlation_id},
                )
                with self._poll_phase(store, correlation_id, "COORDINATOR_RESULT"):
                    try:
                        result = future.result(timeout=30.0)
                    except FutureTimeout as exc:
                        # Record uncertain outcome before propagating failure.
                        store.transition_execution_intent(
                            intent_id=intent_id,
                            plan_id=plan.plan_id,
                            order_ref=plan.order_binding.order_ref,
                            evaluation_id=evaluation.evaluation_id,
                            execution_key=command.execution_key,
                            intent_state="RESULT_UNKNOWN",
                            command_type=command.command_type.value,
                            command_sha256=command.sha256,
                            payload={
                                "correlation_id": correlation_id,
                                "error": "CONTINUITY_WRITER_RESULT_TIMEOUT",
                            },
                        )
                        raise RuntimeError("CONTINUITY_WRITER_RESULT_TIMEOUT") from exc
                # Record confirmed outcome in execution events (canonical).
                store.append_execution_event(
                    execution_id=command.execution_key,
                    evaluation_id=evaluation.evaluation_id,
                    plan_id=plan.plan_id,
                    order_ref=plan.order_binding.order_ref,
                    execution_ordinal=evaluation.execution_ordinal,
                    event_type=str(result.status),
                    payload={
                        "schema": "CONTINUITY_EXECUTION_RESULT_V1",
                        "command_sha256": command.sha256,
                        "success": bool(result.success),
                        "status": str(result.status),
                        "reason_codes": list(result.reason_codes),
                    },
                )
                # Only liberate the barrier when the broker has confirmed
                # a successful, authorized outcome backed by non-empty broker
                # validation evidence. A bare success=True without broker
                # evidence is treated as unauthenticated and blocked.
                allowed_statuses = {
                    BrokerCommandType.RETAIN: {"RETAINED"},
                    BrokerCommandType.MODIFY: {"MODIFY_CONFIRMED"},
                    BrokerCommandType.CANCEL: {"CANCEL_CONFIRMED"},
                    BrokerCommandType.REDUCE_POSITION: {"BROKER_BOUND", "FILLED"},
                    BrokerCommandType.CLOSE_POSITION: {"BROKER_BOUND", "FILLED"},
                }
                broker_validation = getattr(result, "broker_validation", {}) or {}
                trusted_completion = bool(
                    getattr(self.coordinator, "is_writer_completion", lambda *_: False)(
                        command, result
                    )
                )
                if (
                    getattr(result, "success", False)
                    and trusted_completion
                    and str(result.status) in allowed_statuses[command.command_type]
                    and bool(broker_validation)
                ):
                    intent_final_state = "BROKER_CONFIRMED"
                else:
                    intent_final_state = "RESULT_UNKNOWN"
                store.transition_execution_intent(
                    intent_id=intent_id,
                    plan_id=plan.plan_id,
                    order_ref=plan.order_binding.order_ref,
                    evaluation_id=evaluation.evaluation_id,
                    execution_key=command.execution_key,
                    intent_state=intent_final_state,
                    command_type=command.command_type.value,
                    command_sha256=command.sha256,
                    payload={
                        "correlation_id": correlation_id,
                        "result_status": str(result.status),
                        "result_success": bool(getattr(result, "success", False)),
                    },
                )
                self.poll_results.append({
                    "plan_id": plan.plan_id,
                    "order_ref": plan.order_binding.order_ref,
                    "action": "SUBMITTED" if intent_final_state == "BROKER_CONFIRMED" else "TIMEOUT",
                    "intent_final_state": intent_final_state,
                    "result_status": str(result.status),
                    "result_success": bool(getattr(result, "success", False)),
                })
                break


def create_continuity_watchdog(
    *,
    coordinator: BrokerWriteCoordinator,
    db_path: Path,
    config: Any,
    preflight: Any,
    uncertainty_reporter: Callable[[str], None],
    validation_broker_factory: Callable[[], Any] | None = None,
) -> Any:
    from .continuity_watchdog import ContinuityWatchdog
    from .persistence import Database

    validate_production_runtime_configuration(config)
    from .continuity_schema import verify_continuity_schema_v4

    db_check = Database.open(Path(db_path))
    try:
        verify_continuity_schema_v4(db_check)
    finally:
        db_check.close()
    raw_factory = build_ibkr_session_factory(
        host=str(config.paper_host),
        port=int(config.paper_port),
        expected_account_hash=str(preflight.expected_account_hash),
        client_id=OBSERVER_CLIENT_ID,
        read_only=True,
    )

    effective_session_factory = validation_broker_factory or raw_factory

    def broker_factory() -> ReadOnlyContinuityBroker:
        return ReadOnlyContinuityBroker(
            effective_session_factory(),
            account_identity_sha256=str(preflight.expected_account_hash),
        )

    return ContinuityWatchdog(
        db_factory=lambda: Database.open(Path(db_path)),
        broker_factory=broker_factory,
        poll_once=ProductionContinuityPoller(
            coordinator=coordinator,
            config=config,
            preflight=preflight,
        ),
        coordinator=coordinator,
        broker_time_reader=lambda broker: broker.reqCurrentTime(),
        poll_interval_seconds=5.0,
        heartbeat_max_age_seconds=20.0,
        uncertainty_reporter=uncertainty_reporter,
        recover_after_failure_limit=True,
    )


class _ValidationBroker:
    """Socket-free PAPER boundary used only by composition validation."""

    all_order_visibility = True
    environment = "PAPER"

    def __init__(self, *, client_id: int, read_only: bool) -> None:
        self.client_id = client_id
        self.read_only = read_only
        self.disconnected = False

    def reqCurrentTime(self) -> datetime:
        return datetime.now(timezone.utc)

    def reqAllOpenOrders(self) -> list[Any]:
        return []

    def reqExecutions(self) -> list[Any]:
        return []

    def positions(self) -> list[Any]:
        return []

    def disconnect(self) -> None:
        self.disconnected = True


def _validation_block(reason_code: str) -> dict[str, Any]:
    return {
        "status": "BLOCK",
        "reason_codes": [reason_code],
        "broker_connections": 0,
        "broker_writes": 0,
    }


def _verify_installed_continuity_schema(db_path: Path) -> None:
    from .continuity_schema import verify_continuity_schema_v4
    from .persistence import Database

    target = Path(db_path).resolve()
    if not target.is_file():
        raise ProductionRuntimeConfigurationError("CONTINUITY_SCHEMA_V4_INVALID")
    connection = sqlite3.connect(f"file:{target.as_posix()}?mode=ro", uri=True)
    try:
        verify_continuity_schema_v4(Database(connection))
    except Exception as exc:
        reason = str(exc)
        if "CONTINUITY_SCHEMA_V4_INVALID" not in reason:
            reason = "CONTINUITY_SCHEMA_V4_INVALID"
        raise ProductionRuntimeConfigurationError(reason) from exc
    finally:
        connection.close()


def validate_production_composition(
    *,
    config: Any,
    preflight: Any,
    toolbox: Any,
    production_validation_sha256: str,
) -> dict[str, Any]:
    """Exercise the production graph with socket-free, write-free boundaries."""

    writer = None
    watchdog = None
    writer_started = False
    watchdog_started = False
    writer_stopped = False
    watchdog_stopped = False
    stage = "CONFIGURATION"
    try:
        validate_production_runtime_configuration(config)
        if (
            not isinstance(production_validation_sha256, str)
            or len(production_validation_sha256) != 64
            or any(
                character not in "0123456789abcdef"
                for character in production_validation_sha256
            )
        ):
            return _validation_block("PRODUCTION_VALIDATION_SHA256_INVALID")
        _verify_installed_continuity_schema(Path(config.db_path))

        with tempfile.TemporaryDirectory(prefix="ibkr-continuity-v4-validate-") as root:
            from .continuity_schema import install_continuity_schema_v4
            from .persistence import Database
            from .successor_schema import install_successor_schema_v2

            validation_db_path = Path(root) / "validation.sqlite3"
            with Database.open(validation_db_path) as db:
                install_successor_schema_v2(db)
                install_continuity_schema_v4(db)
                if getattr(config, "target_successor_definition_sha256", None):
                    from .multi_universe_schema import install_multi_universe_schema_v4

                    install_multi_universe_schema_v4(db)
            validation_config = SimpleNamespace(
                **{
                    **vars(config),
                    "db_path": validation_db_path,
                }
            )
            coordinator = create_broker_write_coordinator()
            model_executor = create_model_executor(
                coordinator=coordinator,
                db_path=validation_db_path,
                config=validation_config,
                preflight=preflight,
                production_validation_sha256=None,
            )
            if (
                getattr(model_executor, "is_coordinated_model_executor", False)
                is not True
                or getattr(model_executor, "armed", True) is not False
            ):
                raise ProductionRuntimeConfigurationError(
                    "PRODUCTION_COMPOSITION_MODEL_EXECUTOR_INVALID"
                )
            reporter = create_critical_alert_reporter(
                db_path=validation_db_path,
                config=validation_config,
                preflight=preflight,
            )
            writer = create_authoritative_writer(
                coordinator=coordinator,
                db_path=validation_db_path,
                config=validation_config,
                preflight=preflight,
                execution_lock_verifier=lambda: False,
                uncertainty_reporter=reporter,
                toolbox=toolbox,
                production_validation_sha256=None,
                current_adapter_sha256=production_validation_sha256,
                validation_broker_factory=lambda: _ValidationBroker(
                    client_id=WRITER_CLIENT_ID, read_only=False
                ),
            )
            watchdog = create_continuity_watchdog(
                coordinator=coordinator,
                db_path=validation_db_path,
                config=validation_config,
                preflight=preflight,
                uncertainty_reporter=reporter,
                validation_broker_factory=lambda: _ValidationBroker(
                    client_id=OBSERVER_CLIENT_ID, read_only=True
                ),
            )

            stage = "START"
            writer.start()
            writer_started = True
            if writer.wait_until_ready(2.0) is not True:
                raise RuntimeError("AUTHORITATIVE_WRITER_NOT_READY")
            writer_sole_capability = False
            if getattr(writer, "coordinator", None) is coordinator:
                try:
                    coordinator.attach_writer()
                except RuntimeError as exc:
                    writer_sole_capability = (
                        str(exc) == "AUTHORITATIVE_WRITER_ALREADY_ATTACHED"
                    )
            watchdog.start(2.0)
            watchdog_started = True

            v4_active = (
                getattr(config, "target_successor_definition_sha256", None) is not None
            )
            production_gates_callable = all(
                (
                    callable(getattr(writer, "execution_lock_verifier", None)),
                    callable(
                        getattr(
                            getattr(writer, "production_authority_validator", None),
                            "validate_before_write",
                            None,
                        )
                    ),
                    callable(reporter),
                    callable(getattr(writer, "liability_evidence_collector", None)),
                    (
                        not v4_active
                        or getattr(writer, "canary_execution_adapter", None) is not None
                    ),
                    (
                        not v4_active
                        or callable(getattr(writer, "canary_evidence_collector", None))
                    ),
                )
            )
            if production_gates_callable is not True:
                raise ProductionRuntimeConfigurationError(
                    "PRODUCTION_COMPOSITION_GATE_INVALID"
                )
            watchdog_shutdown = watchdog.stop(2.0)
            watchdog_stopped = bool(getattr(watchdog_shutdown, "stopped", False))
            writer_stopped = bool(writer.stop(2.0))
            if not watchdog_stopped or not writer_stopped:
                raise RuntimeError("PRODUCTION_COMPOSITION_SHUTDOWN_INCOMPLETE")

            return {
                "status": "PASS",
                "reason_codes": [],
                "broker_connections": 0,
                "broker_writes": 0,
                "model_executor_coordinated": bool(
                    getattr(model_executor, "is_coordinated_model_executor", False)
                ),
                "model_executor_armed": bool(getattr(model_executor, "armed", True)),
                "writer_client_id": int(writer.execution_client_id),
                "observer_client_id": OBSERVER_CLIENT_ID,
                "observer_read_only": True,
                "writer_started": writer_started,
                "writer_stopped": writer_stopped,
                "watchdog_started": watchdog_started,
                "watchdog_stopped": watchdog_stopped,
                "writer_sole_capability": writer_sole_capability,
                "legacy_direct_executor_selected": False,
                "production_gates_callable": production_gates_callable,
                "liability_evidence_collector_callable": callable(
                    getattr(writer, "liability_evidence_collector", None)
                ),
                "canary_execution_adapter_wired": (
                    getattr(writer, "canary_execution_adapter", None) is not None
                ),
                "canary_evidence_collector_callable": callable(
                    getattr(writer, "canary_evidence_collector", None)
                ),
            }
    except ProductionRuntimeConfigurationError as exc:
        return _validation_block(str(exc))
    except Exception as exc:
        prefix = (
            "PRODUCTION_COMPOSITION_START_FAILED"
            if stage == "START"
            else "PRODUCTION_COMPOSITION_CONSTRUCTION_FAILED"
        )
        return _validation_block(f"{prefix}:{type(exc).__name__}")
    finally:
        if watchdog is not None and not watchdog_stopped:
            try:
                stopped = watchdog.stop(2.0)
                watchdog_stopped = bool(getattr(stopped, "stopped", False))
            except Exception:
                pass
        if writer is not None and not writer_stopped:
            try:
                writer_stopped = bool(writer.stop(2.0))
            except Exception:
                pass
