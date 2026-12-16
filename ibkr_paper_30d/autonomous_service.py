from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from .autonomous_research import (
    CodexAutonomousCLIProvider,
    ProviderOutputContractError,
    _paper_selection_sleeves,
)
from .autonomous_runtime import run_autonomous_cycle
from .autonomous_state import (
    AutonomousStateBuilder,
    TransientBrokerStateBuildError,
)
from .autonomy_toolbox import AutonomyToolbox
from .autonomy_workspace import AutonomyWorkspace
from .canonical import canonical_bytes, sha256_json
from .experiment_control import (
    ExperimentClock,
    ExperimentClockStore,
    KillSwitchStore,
    OwnerAuthorizationStore,
)
from .successor_authorization import (
    SuccessorAuthorizationError,
    validate_successor_authorization_record,
)
from .successor_clock import clock_for_epoch
from .experiment_epoch import ExperimentEpochStore
from .experiment_ledger import AutonomousExperimentLedger
from .ibkr_research_tools import IBKRResearchToolbox
from .market_data import DecisionClass
from .multi_universe_models import CapitalSleeve
from .persistence import Database
from .physical_canary import PhysicalCanaryState, PhysicalCanaryStore
from .provider_consumption import PERSISTENT_PROVIDER_FAILURES
from .provider_lifecycle import BrokerTimeEvidence
from .repositories import EventRepository, utc_now
from .research_sandbox import WSLResearchSandbox
from .runtime_integrity import RuntimeAuditorGate, RuntimeMarketDataGate
from .session_orchestration import (
    OrchestrationAction,
    SessionOrchestrationDecision,
    decide_multi_universe_orchestration,
    decide_session_orchestration,
)
from .trader_invocation import TraderDecision, TraderInputBundle
from .types import new_uuid7


_SESSION_EVIDENCE_UNSET = object()
PROVIDER_COOLDOWN_SECONDS = 900.0
_PAPER_ENTRY_REPEAT_FAILURES = frozenset({
    "FAST_ACTIVATION_DEADLINE_EXCEEDED",
    "PAPER_DISCOVERY_BUDGET_EXHAUSTED",
    "PAPER_EXACT_PROBE_BUDGET_EXHAUSTED",
    "PAPER_SELECTION_EXACT_PROBE_REQUIRED",
    "PAPER_SELECTION_EXACT_PROBE_REJECTED",
    "INFORMATION_QUALITY_EVIDENCE_REF_INVALID",
    "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED",
    "ECONOMIC_FEEDBACK_ADAPTATION_ARTIFACT_NOT_VERIFIED",
    "ECONOMIC_ACCOUNTABILITY_INVALID",
    "OUTPUT_INVALID",
})
_PAPER_LEARNING_FAILURE_PREFIXES = (
    "ECONOMIC_FEEDBACK_",
    "INFORMATION_QUALITY_",
    "CANARY_ADAPTATION_BEFORE_FAST_ACTIVATION_REQUIRED:",
)


class AutonomousServiceError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        reason_codes: tuple[str, ...] = (),
    ) -> None:
        super().__init__(message)
        self.reason_codes = reason_codes


class RecoverableProviderInvocationError(RuntimeError):
    pass


def _is_recoverable_provider_failure(
    exc: Exception,
    failure_code: str | None,
    failure_detail: str | None = None,
) -> bool:
    code = str(failure_code or "")
    if code == "TIMEOUT":
        return isinstance(exc, TimeoutError)
    if code.startswith("RETURN_CODE_") or code in PERSISTENT_PROVIDER_FAILURES:
        return (
            isinstance(exc, RuntimeError)
            and str(exc) in {
                "AUTONOMOUS_CODEX_PROVIDER_FAILED", "CANARY_DISCOVERY_CODEX_PROVIDER_FAILED",
            }
        )
    if code == "OUTPUT_INVALID":
        return (
            isinstance(exc, RuntimeError)
            and str(exc) == "AUTONOMOUS_CODEX_OUTPUT_INVALID"
        )
    if code in ("ATTESTATION_INVALID_JSONL", "CODEX_PROVIDER_INVALID_JSONL"):
        return isinstance(exc, RuntimeError) and str(exc).endswith(":invalid_jsonl")
    if code == "ATTESTATION_PROTOCOL_INCOMPLETE":
        return isinstance(exc, RuntimeError) and str(exc).endswith(
            (":invalid_jsonl", ":actual_model_missing")
        )
    if code in {"ECONOMIC_ACCOUNTABILITY_INVALID", "CONTINUITY_OUTPUT_INVALID"}:
        return (
            isinstance(exc, ProviderOutputContractError)
            and bool(failure_detail)
            and str(exc) == failure_detail
        )
    return False


OPERATIONAL_DECISIONS = frozenset(
    {
        "NO_TRADE",
        "PROPOSE_TRADE",
        "CANCEL_ORDER",
        "MODIFY_ORDER",
        "MONITOR_POSITION",
        "REDUCE_POSITION",
        "CLOSE_POSITION",
    }
)


def _append_alert(db: Database, event_type: str, payload: dict[str, Any]) -> None:
    body = {
        "schema": "AUTONOMOUS_SERVICE_ALERT_V1",
        "event_type": event_type,
        "created_at_utc": utc_now(),
        **payload,
    }
    db.execute(
        "INSERT INTO alerts(alert_id,event_type,payload_json,payload_sha256,created_at_utc) "
        "VALUES(?,?,?,?,?)",
        (
            str(new_uuid7()),
            event_type,
            canonical_bytes(body).decode("utf-8"),
            sha256_json(body),
            utc_now(),
        ),
    )


def _append_state_event(db: Database, event_type: str, payload: dict[str, Any]) -> None:
    body = {
        "schema": "AUTONOMOUS_SERVICE_STATE_EVENT_V1",
        "event_type": event_type,
        "created_at_utc": utc_now(),
        **payload,
    }
    EventRepository(db).append(event_type, body)


class AutonomousExperimentService:
    """Continuous capital-adaptive 30-day PAPER experiment service.

    Discovery and position cadences are observation/reasoning clocks, never a
    requirement to trade. Every executable action is gated again immediately
    before broker transmission.
    """

    def __init__(
        self,
        db: Database,
        *,
        experiment_start_utc: datetime | None,
        experiment_clock: ExperimentClock | None = None,
        successor_owner_authorization_receipt: dict[str, Any] | None = None,
        successor_owner_sid: str | None = None,
        allocation: Decimal = Decimal("500.00"),
        duration_days: int = 30,
        scan_interval_seconds: float = 300.0,
        position_interval_seconds: float = 60.0,
        model: str = "gpt-5.6-sol",
        reasoning_effort: str = "max",
        timeout_seconds: int = 180,
        options_level: int | None = 4,
        execute_paper: bool = False,
        toolbox: Any | None = None,
        provider: Any | None = None,
        executor: Any | None = None,
        runtime_market_gate: RuntimeMarketDataGate | None = None,
        runtime_auditor_gate: RuntimeAuditorGate | None = None,
        broker_now: Callable[[], datetime] | None = None,
        launch_attempt_id: str | None = None,
        continuity_watchdog: Any | None = None,
        continuity_store: Any | None = None,
        provider_lifecycle: Any | None = None,
        provider_account_identity_sha256: str | None = None,
        critical_alert_reporter: Callable[[str], None] | None = None,
        watchdog_shutdown_timeout_seconds: float = 5.0,
        session_evidence_reader: Callable[[], dict[str, Any] | None] | None = None,
        sleeve_ledger_store: Any | None = None,
        contract_ownership_store: Any | None = None,
        product_certification_store: Any | None = None,
        multi_universe_runtime_authority: Any | None = None,
        canary_pilot_orchestrator: Any | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        canary_fair_cycle_limit: int | None = None,
        contract_order_quarantine_store: Any | None = None,
    ) -> None:
        if scan_interval_seconds < 60:
            raise ValueError("scan cadence below 60 seconds is unsupported")
        if position_interval_seconds < 60:
            raise ValueError("position cadence below 60 seconds is unsupported")
        if canary_fair_cycle_limit is not None and canary_fair_cycle_limit < 1:
            raise ValueError("canary_fair_cycle_limit must be at least 1")
        if model != "gpt-5.6-sol":
            raise ValueError("autonomous experiment requires gpt-5.6-sol")
        if reasoning_effort.lower() != "max":
            raise ValueError("autonomous experiment requires max reasoning effort")
        if execute_paper and (
            executor is None
            or not getattr(executor, "is_coordinated_model_executor", False)
        ):
            raise AutonomousServiceError(
                "COORDINATED_MODEL_EXECUTOR_REQUIRED",
                reason_codes=("COORDINATED_MODEL_EXECUTOR_REQUIRED",),
            )
        if execute_paper and not getattr(executor, "armed", False):
            raise AutonomousServiceError(
                "COORDINATED_MODEL_EXECUTOR_NOT_ARMED",
                reason_codes=("COORDINATED_MODEL_EXECUTOR_NOT_ARMED",),
            )

        self.db = db
        self.allocation = allocation
        self.duration_days = duration_days
        if experiment_clock is None:
            self.clock = ExperimentClockStore(db).initialize_or_load(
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
                raise AutonomousServiceError("SUCCESSOR_CLOCK_BINDING_MISMATCH")
            self.clock = experiment_clock
        self.successor_owner_authorization_receipt = (
            successor_owner_authorization_receipt
        )
        self.successor_owner_sid = successor_owner_sid
        self.epoch_store = ExperimentEpochStore(db)
        self.epoch_state = self.epoch_store.projection(datetime.now(timezone.utc))
        self.experiment_start_utc = self.clock.start_utc
        self.scan_interval_seconds = scan_interval_seconds
        self.position_interval_seconds = position_interval_seconds
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.timeout_seconds = timeout_seconds
        self.options_level = options_level
        self.execute_paper = execute_paper
        base_toolbox = toolbox or IBKRResearchToolbox(
            declared_options_level=options_level,
            persistent_session=True,
        )
        workspace_root = Path(
            os.environ.get(
                "IBKR_AUTONOMY_WORKSPACE_ROOT",
                "state/ibkr_paper_30d/autonomy_workspace",
            )
        )
        self.workspace = AutonomyWorkspace(
            workspace_root,
            sandbox=WSLResearchSandbox(repo_root=Path(__file__).resolve().parents[1]),
        )
        self.toolbox = (
            base_toolbox
            if isinstance(base_toolbox, AutonomyToolbox)
            else AutonomyToolbox(base_toolbox, self.workspace)
        )
        self.broker_now = broker_now or self._read_broker_time
        self.launch_attempt_id = launch_attempt_id
        self.continuity_watchdog = continuity_watchdog
        self.continuity_store = continuity_store
        self.provider_lifecycle = provider_lifecycle
        self.provider_account_identity_sha256 = provider_account_identity_sha256
        self.critical_alert_reporter = critical_alert_reporter
        self.watchdog_shutdown_timeout_seconds = watchdog_shutdown_timeout_seconds
        self.session_evidence_reader = session_evidence_reader
        self.sleeve_ledger_store = sleeve_ledger_store
        self.contract_ownership_store = contract_ownership_store
        self.product_certification_store = product_certification_store
        self.multi_universe_runtime_authority = multi_universe_runtime_authority
        self.physical_canary_scope: tuple[str, str] | None = None
        self.canary_pilot_orchestrator = canary_pilot_orchestrator
        self.contract_order_quarantine_store = contract_order_quarantine_store
        self._last_orchestration_action: OrchestrationAction | None = None
        self._contract_quarantine_monitor_idle = False
        self._successor_supervision_pending_emitted = False
        self._watchdog_started = False
        self._watchdog_alert_active = False
        self._running_event_emitted = False
        self._last_recovery_gate_failure_fingerprint: (
            tuple[str, tuple[str, ...]] | None
        ) = None
        self._last_recoverable_provider_failure_code: str | None = None
        self._service_started_at_utc: datetime | None = None
        expected_hash = getattr(self.toolbox, "expected_account_hash", None)
        self.runtime_market_gate = runtime_market_gate or (
            RuntimeMarketDataGate(
                expected_account_hash=expected_hash,
                now_utc=self.broker_now,
            )
            if expected_hash
            else None
        )
        self.runtime_auditor_gate = runtime_auditor_gate or RuntimeAuditorGate(
            now_utc=self.broker_now
        )
        self.kill_switch = KillSwitchStore(db)
        self.owner_authorization = OwnerAuthorizationStore(db)
        self.physical_canary_store = PhysicalCanaryStore(db)
        self.provider = provider or CodexAutonomousCLIProvider()
        self.executor = executor
        self.sleep = sleep
        self.monotonic = monotonic
        self.stop_event = threading.Event()
        self._provider_cooldown_until = 0.0
        self._provider_cooldown_failure: str | None = None
        self._provider_resume_after_utc: str | None = None
        self._restore_provider_cooldown()
        self._paper_entry_scope: tuple[
            tuple[str, str] | None, tuple[tuple[str, tuple[str, ...]], ...],
        ] | None = None
        self._paper_entry_retry_reason: str | None = None
        self._paper_entry_failures = 0
        self._paper_entry_retry_until = 0.0
        self.canary_fair_cycle_limit = (
            canary_fair_cycle_limit
            if canary_fair_cycle_limit is not None
            else max(1, int(scan_interval_seconds / position_interval_seconds))
        )
        self._regular_cycles_since_canary = self._reconstruct_regular_cycles_since_canary()

        if execute_paper:
            self._assert_arm_prerequisites()
        else:
            _append_alert(
                self.db,
                "PAPER_EXECUTION_UNARMED",
                {"message": "service started in observation/reasoning-only mode"},
            )

    def stop(self) -> None:
        self.stop_event.set()
        self._stop_continuity_watchdog()

    def _restore_provider_cooldown(self) -> None:
        rows = self.db.execute(
            "SELECT event_type,payload_json,payload_sha256 FROM state_events "
            "WHERE event_type IN ('AUTONOMOUS_PROVIDER_COOLDOWN',"
            "'AUTONOMOUS_PROVIDER_COOLDOWN_EXPIRED') ORDER BY sequence DESC"
        )
        for event_type, raw, digest in rows:
            try:
                payload = json.loads(raw)
                if (not isinstance(payload, dict) or sha256_json(payload) != digest
                        or payload.get("event_type") != event_type):
                    raise ValueError("invalid cooldown event")
                if (payload.get("epoch_id") != self.clock.epoch_id
                        or payload.get("clock_event_sha256") != self.clock.event_sha256):
                    continue
                if event_type == "AUTONOMOUS_PROVIDER_COOLDOWN_EXPIRED":
                    return
                failure = payload["failure_code"]
                resume_after = datetime.fromisoformat(payload["resume_after_utc"].replace("Z", "+00:00"))
                if (failure not in PERSISTENT_PROVIDER_FAILURES
                        or resume_after.tzinfo is None or resume_after.utcoffset() is None
                        or payload.get("cooldown_seconds") != PROVIDER_COOLDOWN_SECONDS):
                    raise ValueError("invalid cooldown scope or expiry")
                remaining = min(PROVIDER_COOLDOWN_SECONDS, max(
                    0.0, (resume_after - datetime.now(timezone.utc)).total_seconds(),
                ))
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                raise AutonomousServiceError("PROVIDER_COOLDOWN_EVENT_INVALID") from exc
            self._provider_cooldown_failure = failure
            self._provider_resume_after_utc = payload["resume_after_utc"]
            self._provider_cooldown_until = self.monotonic() + remaining
            return

    def _start_provider_cooldown(self, failure_code: str) -> None:
        if failure_code not in PERSISTENT_PROVIDER_FAILURES:
            raise ValueError("persistent provider failure required")
        if self._provider_cooldown_remaining() > 0:
            return
        resume_after = (
            datetime.now(timezone.utc) + timedelta(seconds=PROVIDER_COOLDOWN_SECONDS)
        ).isoformat().replace("+00:00", "Z")
        _append_state_event(self.db, "AUTONOMOUS_PROVIDER_COOLDOWN", {
            "epoch_id": self.clock.epoch_id,
            "clock_event_sha256": self.clock.event_sha256,
            "failure_code": failure_code,
            "cooldown_seconds": PROVIDER_COOLDOWN_SECONDS,
            "resume_after_utc": resume_after,
            "model_invoked": False,
        })
        self._provider_cooldown_failure = failure_code
        self._provider_resume_after_utc = resume_after
        self._provider_cooldown_until = self.monotonic() + PROVIDER_COOLDOWN_SECONDS

    def _provider_cooldown_remaining(self) -> float:
        if self._provider_cooldown_failure is None:
            return 0.0
        remaining = max(0.0, self._provider_cooldown_until - self.monotonic())
        if remaining == 0:
            _append_state_event(self.db, "AUTONOMOUS_PROVIDER_COOLDOWN_EXPIRED", {
                "epoch_id": self.clock.epoch_id,
                "clock_event_sha256": self.clock.event_sha256,
                "failure_code": self._provider_cooldown_failure,
                "resume_after_utc": self._provider_resume_after_utc,
            })
            self._provider_cooldown_failure = None
            self._provider_resume_after_utc = None
            self._provider_cooldown_until = 0.0
        return remaining

    def _provider_cooldown_observation(self) -> dict[str, Any]:
        result = self._observation_refresh()
        result["provider_cooldown"] = {
            "failure_code": self._provider_cooldown_failure,
            "resume_after_utc": self._provider_resume_after_utc,
            "model_invoked": False,
        }
        return result

    def _start_continuity_watchdog(self) -> None:
        if self.continuity_watchdog is None or self._watchdog_started:
            return
        try:
            self.continuity_watchdog.start()
        except Exception as exc:
            _append_alert(
                self.db,
                "CONTINUITY_WATCHDOG_START_FAILURE",
                {"error_type": type(exc).__name__},
            )
            if self.critical_alert_reporter is not None:
                self.critical_alert_reporter("CONTINUITY_WATCHDOG_FAILED")
            raise AutonomousServiceError(
                "continuity watchdog failed to start",
                reason_codes=("CONTINUITY_WATCHDOG_START_FAILURE",),
            ) from exc
        self._watchdog_started = True

    def _stop_continuity_watchdog(self) -> None:
        if self.continuity_watchdog is None or not self._watchdog_started:
            return
        result = self.continuity_watchdog.stop(self.watchdog_shutdown_timeout_seconds)
        self._watchdog_started = False
        if getattr(result, "timed_out", False):
            _append_alert(
                self.db,
                "CONTINUITY_WATCHDOG_SHUTDOWN_TIMEOUT",
                {"continuity_state": "UNCERTAIN"},
            )
            if self.critical_alert_reporter is not None:
                self.critical_alert_reporter("CONTINUITY_WATCHDOG_SHUTDOWN_TIMEOUT")

    def _owner_authorization_is_current(self, db: Database | None = None) -> bool:
        if self.clock.epoch_id is None:
            owner = self.owner_authorization if db is None else OwnerAuthorizationStore(db)
            return (
                owner.current(
                    clock_event_sha256=self.clock.event_sha256
                )
                == "AUTHORIZED"
            )
        if (
            self.successor_owner_authorization_receipt is None
            or not self.successor_owner_sid
        ):
            return False
        try:
            epochs = self.epoch_store if db is None else ExperimentEpochStore(db)
            current = epochs.current()
            if current is None or current.epoch_id != self.clock.epoch_id:
                return False
            validate_successor_authorization_record(
                db=self.db if db is None else db,
                epoch_id=self.clock.epoch_id,
                definition_sha256=current.definition_sha256,
                expected_actor_sid=self.successor_owner_sid,
                receipt=self.successor_owner_authorization_receipt,
            )
        except (SuccessorAuthorizationError, RuntimeError):
            return False
        return True

    def _read_broker_time(self) -> datetime:
        try:
            raw = self.toolbox.broker_server_time_utc()
        except (TimeoutError, ConnectionError, OSError) as exc:
            if isinstance(exc, PermissionError):
                raise
            raise TransientBrokerStateBuildError("BROKER_TIME_UNAVAILABLE_FRESH") from exc
        if not isinstance(raw, str) or not raw:
            raise AutonomousServiceError("broker server time unavailable")
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError as exc:
            raise AutonomousServiceError("broker server time invalid") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise AutonomousServiceError("broker server time invalid")
        return parsed.astimezone(timezone.utc)

    def _current_operator_controls(self, db: Database | None) -> tuple[str, bool]:
        if db is None:
            return self.kill_switch.current(), self._owner_authorization_is_current()
        return KillSwitchStore(db).current(), self._owner_authorization_is_current(db)

    def _fresh_execution_safety(
        self, scope: str, *, include_market_gate: bool = True, db: Database | None = None,
        broker_clock: Callable[[], datetime] | None = None,
    ) -> tuple[str, ...]:
        reasons: list[str] = []
        try:
            broker_now = self.broker_now() if broker_clock is None else broker_clock()
        except Exception:
            reasons.append("BROKER_TIME_UNAVAILABLE_FRESH")
            broker_now = None
        clock_snapshot = (
            self.clock.snapshot(broker_now)
            if broker_now is not None
            else {"not_started": True, "expired": True}
        )
        if clock_snapshot.get("not_started"):
            reasons.append("EXPERIMENT_NOT_STARTED_FRESH")
        if clock_snapshot.get("expired"):
            reasons.append("EXPERIMENT_EXPIRED_FRESH")
        kill_state, authorized = self._current_operator_controls(db)
        if kill_state != "KILL_SWITCH_CLEAR":
            reasons.append("KILL_SWITCH_TRIGGERED_FRESH")
        if not authorized:
            reasons.append("OWNER_AUTHORIZATION_REQUIRED_FRESH")
        auditor = self.runtime_auditor_gate.evaluate()
        if auditor.get("gate_status") != "PASS":
            reasons.append("AUDITOR_GATE_BLOCK_FRESH")
            reasons.extend(str(x) for x in auditor.get("reason_codes", []) or [])
        if include_market_gate and self.runtime_market_gate is None:
            reasons.append("MARKET_DATA_GATE_UNAVAILABLE_FRESH")
        elif include_market_gate:
            decision_class = (
                DecisionClass.OPEN_POSITION_MANAGEMENT
                if scope == "POSITION_MANAGEMENT"
                else DecisionClass.NEW_TRADE
            )
            market = self.runtime_market_gate.evaluate(decision_class)
            if market.get("gate_status") != "PASS":
                reasons.append("MARKET_DATA_GATE_BLOCK_FRESH")
                reasons.extend(str(x) for x in market.get("reason_codes", []) or [])
        if (
            scope == "NEW_TRADE"
            and self._watchdog_started
            and self.continuity_watchdog is not None
            and broker_now is not None
        ):
            healthy = self.continuity_watchdog.is_healthy(broker_now)
            if not healthy:
                reasons.append("CONTINUITY_WATCHDOG_UNHEALTHY")
                if not self._watchdog_alert_active:
                    _append_alert(
                        self.db if db is None else db,
                        "CONTINUITY_WATCHDOG_HEALTH_FAILURE",
                        {"reason_codes": ["CONTINUITY_WATCHDOG_UNHEALTHY"]},
                    )
                    recovering = getattr(
                        self.continuity_watchdog, "is_temporarily_unavailable", lambda: False
                    )()
                    if self.critical_alert_reporter is not None and not recovering:
                        self.critical_alert_reporter("CONTINUITY_WATCHDOG_STALE")
                    self._watchdog_alert_active = True
            elif self._watchdog_alert_active:
                _append_alert(
                    self.db if db is None else db,
                    "CONTINUITY_WATCHDOG_HEALTH_RECOVERED",
                    {"reason_codes": []},
                )
                self._watchdog_alert_active = False
        return tuple(dict.fromkeys(reasons))

    def _fresh_operator_controls(self, *, db: Database | None = None) -> tuple[str, ...]:
        """DB-only controls checked immediately before broker transmission."""
        reasons: list[str] = []
        kill_state, authorized = self._current_operator_controls(db)
        if kill_state != "KILL_SWITCH_CLEAR":
            reasons.append("KILL_SWITCH_TRIGGERED_IMMEDIATE")
        if not authorized:
            reasons.append("OWNER_AUTHORIZATION_REQUIRED_IMMEDIATE")
        return tuple(reasons)

    def _reconstruct_regular_cycles_since_canary(self) -> int:
        """Recover the deferred-cycle counter from durable state events.

        Counts non-CANARY cycles completed since the most recent CANARY cycle.
        This keeps fair scheduling deterministic across restarts without
        opening new SQLite transactions during broker/model I/O.
        """
        try:
            rows = self.db.execute(
                "SELECT payload_json FROM state_events "
                "WHERE event_type = 'AUTONOMOUS_CYCLE_COMPLETED' "
                "AND created_at_utc > datetime('now', '-2 days') "
                "ORDER BY sequence DESC"
            ).fetchall()
        except Exception:
            return 0
        count = 0
        for (payload_json,) in rows:
            try:
                payload = json.loads(payload_json)
            except Exception:
                continue
            if payload.get("gate") == "CANARY":
                break
            count += 1
        return count

    @staticmethod
    def _extract_contract_id(item: dict[str, Any]) -> int | None:
        """Extract a positive contract id from broker position/order dicts."""
        contract = item.get("contract") or {}
        cid = int(
            contract.get("conId")
            or contract.get("con_id")
            or item.get("contract_id")
            or item.get("con_id")
            or 0
        )
        return cid if cid > 0 else None

    def _regular_urgent_obligation(self, bundle: TraderInputBundle) -> bool:
        """Return True when the regular sleeve has an open order or unresolved
        continuity obligation.

        Canary fair scheduling always yields to these obligations. A
        continuous-only obligation must not be misclassified as regular.
        """
        portfolio = getattr(bundle, "multi_sleeve_portfolio", None) or {}
        observation = portfolio.get("account_observation") or {}
        ownership = getattr(bundle, "contract_ownership_snapshot", None) or {}
        continuity = getattr(bundle, "continuity_context", None) or {}
        reconciliation = getattr(bundle, "reconciliation_receipt", None) or {}

        if reconciliation.get("status") != "PASS":
            return True

        if observation.get("order_state_uncertain") is True:
            return True

        contract_sleeves = ownership.get("contract_sleeves") or {}

        for active in continuity.get("active_plans") or []:
            plan = active.get("plan") or {}
            if plan.get("capital_sleeve") == "REGULAR_SLEEVE":
                return True

        open_orders = observation.get("open_orders") or []
        if observation.get("open_order_count", 0) > 0 and not open_orders:
            return True
        for order in open_orders:
            cid = self._extract_contract_id(order)
            if cid is None:
                return True
            sleeve = contract_sleeves.get(str(cid))
            if sleeve in {"REGULAR_SLEEVE", None}:
                return True

        positions = observation.get("positions") or []
        if observation.get("position_count", 0) > 0 and not positions:
            return True
        for position in positions:
            cid = self._extract_contract_id(position)
            if cid is None:
                return True
            if contract_sleeves.get(str(cid)) is None:
                return True

        return False

    def _assert_arm_prerequisites(self) -> None:
        if not getattr(self.executor, "armed", False):
            raise AutonomousServiceError(
                "paper execution requested but IBKR_AUTONOMOUS_PAPER_ARMED is not true",
                reason_codes=("PAPER_EXECUTION_UNARMED",),
            )
        if not self._owner_authorization_is_current():
            raise AutonomousServiceError(
                "paper execution requires explicit owner authorization bound to this experiment clock",
                reason_codes=("OWNER_AUTHORIZATION_REQUIRED_FRESH",),
            )
        if self.multi_universe_runtime_authority is not None:
            authority = self.multi_universe_runtime_authority
            if (
                getattr(authority, "schema", None)
                != "MULTI_UNIVERSE_RUNTIME_AUTHORITY_V1"
                or getattr(authority, "writer_start_allowed", None) is not True
                or getattr(authority, "legacy_predecessor_allowed", None) is not False
            ):
                raise AutonomousServiceError(
                    "MULTI_UNIVERSE_RUNTIME_AUTHORITY_INVALID",
                    reason_codes=("MULTI_UNIVERSE_RUNTIME_AUTHORITY_INVALID",),
                )
        reasons = self._fresh_execution_safety(
            "NEW_TRADE",
            include_market_gate=self.multi_universe_runtime_authority is None,
        )
        if reasons:
            raise AutonomousServiceError(
                "paper execution prerequisites are not PASS: " + ",".join(reasons),
                reason_codes=reasons,
            )
        # Expiry/not-started is already evaluated from broker server time by
        # _fresh_execution_safety; do not reintroduce wall-clock authority here.

    def _builder(self) -> AutonomousStateBuilder:
        return AutonomousStateBuilder(
            self.db,
            self.toolbox,
            allocation=self.allocation,
            experiment_start_utc=self.experiment_start_utc,
            experiment_clock=(self.clock if self.clock.epoch_id is not None else None),
            duration_days=self.duration_days,
            runtime_market_gate=self.runtime_market_gate,
            sleeve_ledger_store=self.sleeve_ledger_store,
            contract_ownership_store=self.contract_ownership_store,
            product_certification_store=self.product_certification_store,
            session_evidence_reader=self.session_evidence_reader,
        )

    def _provider_broker_time_evidence(self) -> BrokerTimeEvidence:
        if not self.provider_account_identity_sha256:
            raise AutonomousServiceError(
                "PROVIDER_BROKER_TIME_ACCOUNT_IDENTITY_REQUIRED"
            )
        return BrokerTimeEvidence.create_authenticated_paper(
            time_utc=self.broker_now(),
            observed_at_utc=datetime.now(timezone.utc),
            account_identity_sha256=self.provider_account_identity_sha256,
        )

    def _paper_entry_retry(self, bundle: TraderInputBundle) -> tuple[str, float | None] | None:
        scope = None
        if isinstance(bundle, TraderInputBundle) and not bundle.positions_snapshot and not bundle.open_orders_snapshot:
            entries = (bundle.multi_sleeve_portfolio or {}).get("entry_eligibility") or {}
            qualification = self.physical_canary_scope
            if qualification is None:
                sleeves = tuple(sleeve.value for sleeve in _paper_selection_sleeves(bundle))
            else:
                directive = bundle.physical_canary_directive or {}
                target = directive.get("capital_sleeve")
                # The host already checked the scoped canary before reaching this gate.
                sleeves = ()
                if (
                    isinstance(target, str)
                    and (directive.get("canary_id"), directive.get("approved_head")) == qualification
                    and directive.get("state") == PhysicalCanaryState.REQUESTED.value
                    and directive.get("management_only") is False
                    and (entries.get(target) or {}).get("status") == "PASS"
                ):
                    # Adaptation can be required in either eligible sleeve.
                    sleeves = tuple(
                        sleeve.value for sleeve in (CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE)
                        if (entries.get(sleeve.value) or {}).get("status") == "PASS"
                    )
            if sleeves:
                scope = (qualification, tuple(
                    (sleeve, tuple(sorted(entries[sleeve].get("eligible_family_sha256") or ())))
                    for sleeve in sleeves
                ))
        if scope != self._paper_entry_scope:
            self._paper_entry_scope = scope
            self._record_paper_entry_outcome(())
        if scope is not None and scope[0] is not None and self._paper_entry_failures >= 2:
            # A one-shot qualification cannot retry unchanged learning evidence on a timer.
            return "PAPER_ENTRY_RETRY_BLOCKED", None
        remaining = self._paper_entry_retry_until - self.monotonic()
        return ("PAPER_ENTRY_RETRY_DEFERRED", remaining) if remaining > 0 else None

    def _record_paper_entry_outcome(self, reason_codes: tuple[str, ...]) -> None:
        reason = None
        qualification = False
        if self._paper_entry_scope is not None:
            qualification = self._paper_entry_scope[0] is not None
            if qualification:
                reason = next(
                    (code for code in reason_codes if code.startswith(_PAPER_LEARNING_FAILURE_PREFIXES)),
                    None,
                )
            else:
                reason = next(
                    (base for code in reason_codes if (base := code.partition(":")[0]) in _PAPER_ENTRY_REPEAT_FAILURES),
                    None,
                )
        if reason is None or reason != self._paper_entry_retry_reason:
            self._paper_entry_retry_reason = reason
            self._paper_entry_failures = 0
            self._paper_entry_retry_until = 0.0
        if reason is not None:
            self._paper_entry_failures += 1
            if not qualification and self._paper_entry_failures >= 2:
                self._paper_entry_retry_until = self.monotonic() + PROVIDER_COOLDOWN_SECONDS

    def _run_cycle(
        self,
        trigger: str,
        *,
        allow_execution: bool | None = None,
    ) -> dict[str, Any]:
        if self._provider_cooldown_remaining() > 0:
            return self._provider_cooldown_observation()
        auditor = self.runtime_auditor_gate.evaluate()
        if auditor.get("gate_status") != "PASS":
            return {
                "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                "status": "STATE_GATE_BLOCK",
                "gate": "AUDITOR",
                "auditor": auditor,
            }

        bundle = self._builder().build(trigger=trigger)
        quarantine_reasons = self._reconcile_contract_order_quarantine(bundle)
        if quarantine_reasons:
            return {
                "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                "status": "STATE_GATE_BLOCK",
                "gate": "CONTRACT_ORDER_QUARANTINE",
                "reason_codes": list(quarantine_reasons),
                "bundle": bundle.model_dump(mode="json"),
                "auditor": auditor,
            }
        bundle = self._with_contract_order_quarantine_context(bundle)
        bundle = self._with_physical_canary_directive(bundle)
        if bundle.experiment_clock.get("not_started"):
            return {
                "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                "status": "EXPERIMENT_NOT_STARTED",
                "bundle": bundle.model_dump(mode="json"),
            }
        if bundle.experiment_clock.get("expired"):
            return {
                "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                "status": "EXPERIMENT_EXPIRED",
                "bundle": bundle.model_dump(mode="json"),
            }
        canary_phase = str(
            getattr(self.multi_universe_runtime_authority, "transition_phase", "")
        )
        canary_result = None
        active_recertification = bool(
            canary_phase == "ACTIVE"
            and self.canary_pilot_orchestrator is not None
            and callable(getattr(self.canary_pilot_orchestrator, "recertification_required", None))
            and self.canary_pilot_orchestrator.recertification_required() is True
        )
        if self.physical_canary_scope is not None:
            canary_id, approved_head = self.physical_canary_scope
            projection = self.physical_canary_store.projection(canary_id)
            visible = bundle.physical_canary_directive or {}
            if projection is None or projection.directive.approved_head != approved_head:
                reason = "IDENTITY_UNVERIFIED"
            elif projection.state not in {
                PhysicalCanaryState.REQUESTED, PhysicalCanaryState.BROKER_BOUND,
                PhysicalCanaryState.ACTIVE_MANAGEMENT,
            }:
                reason = projection.state.value
            elif not bundle.multi_sleeve_v4_active:
                reason = "V4_REQUIRED"
            elif (visible.get("canary_id") != canary_id
                  and projection.state in {PhysicalCanaryState.BROKER_BOUND, PhysicalCanaryState.ACTIVE_MANAGEMENT}
                  and (self.physical_canary_store.latest_evidence(canary_id).get("contract") or {}).get("secType") == "BAG"):
                # The next complete broker observation determines the manageable leg.
                # The scoped writer cannot submit anything during this interval.
                return {"status": "STATE_GATE_BLOCK", "gate": "PHYSICAL_CANARY_SCOPE",
                        "reason_codes": ["PHYSICAL_CANARY_AWAITING_LEG_RECONCILIATION"]}
            elif visible.get("canary_id") != canary_id:
                reason = ("FLAT_ELIGIBLE_ENTRY_REQUIRED" if projection.state is PhysicalCanaryState.REQUESTED
                          else "BROKER_IDENTITY_REQUIRED")
            elif canary_phase != "ACTIVE" or active_recertification:
                reason = "AUTHORITY_NOT_READY"
            else:
                reason = None
            if reason is not None:
                self.stop_event.set()
                return {
                    "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                    "status": "STATE_GATE_BLOCK",
                    "gate": "PHYSICAL_CANARY_SCOPE",
                    "reason_codes": ["PHYSICAL_CANARY_SCOPE_" + reason],
                }
        if self.canary_pilot_orchestrator is not None and (active_recertification or canary_phase in {
            "SUPERVISION_BOUND",
            "CANARY_EXCLUSIVE",
            "DUAL_SLEEVE_ACTIVE",
        }):
            if bundle.reconciliation_receipt.get("status") != "PASS":
                return {
                    "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                    "status": "STATE_GATE_BLOCK",
                    "gate": "CANARY",
                    "reason_codes": ["BROKER_RECONCILIATION_REQUIRED"],
                    "bundle": bundle.model_dump(mode="json"),
                    "auditor": auditor,
                }
            if bundle.kill_switch_state != "KILL_SWITCH_CLEAR":
                return {
                    "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                    "status": "STATE_GATE_BLOCK",
                    "gate": "CANARY",
                    "reason_codes": ["KILL_SWITCH_TRIGGERED"],
                    "bundle": bundle.model_dump(mode="json"),
                    "auditor": auditor,
                }
            portfolio = getattr(bundle, "multi_sleeve_portfolio", None) or {}
            regular_entry = (portfolio.get("entry_eligibility") or {}).get(
                "REGULAR_SLEEVE", {}
            ).get("status") == "PASS"
            regular_management = any(
                item.get("status") == "PASS"
                and item.get("capital_sleeve") == "REGULAR_SLEEVE"
                for item in (portfolio.get("management_eligibility") or {}).values()
                if isinstance(item, dict)
            )
            # In DUAL_SLEEVE_ACTIVE, canary always runs (continuous sleeve)
            # and regular sleeve also runs later in the same cycle.
            # In CANARY_EXCLUSIVE with active regular management, fair scheduling
            # gives the canary a bounded opportunity while preserving regular
            # position supervision and yielding to urgent obligations.
            if canary_phase == "DUAL_SLEEVE_ACTIVE":
                run_canary = True
            elif canary_phase == "SUPERVISION_BOUND":
                run_canary = not (regular_entry or regular_management)
            elif canary_phase == "CANARY_EXCLUSIVE" or active_recertification:
                if self._regular_urgent_obligation(bundle):
                    run_canary = False
                elif not (regular_entry or regular_management):
                    run_canary = True
                else:
                    run_canary = (
                        self._regular_cycles_since_canary
                        >= self.canary_fair_cycle_limit
                    )
            else:
                run_canary = False
            if run_canary:
                self._regular_cycles_since_canary = 0
                if active_recertification:
                    canary = self.canary_pilot_orchestrator.refresh_read_only(bundle)
                elif canary_phase == "SUPERVISION_BOUND":
                    canary = self.canary_pilot_orchestrator.discover(bundle)
                else:
                    canary = self.canary_pilot_orchestrator.execute(bundle)
            else:
                if (canary_phase == "CANARY_EXCLUSIVE" or active_recertification) and (regular_entry or regular_management):
                    self._regular_cycles_since_canary += 1
                canary = None
            if canary is not None:
                canary_status = str(canary.get("status") or "BLOCK")
                terminal_success = canary_status in {
                    "PASS",
                    "TERMINAL_NO_FILL",
                }
                canary_result = {
                    "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                    "status": "PASS" if terminal_success else canary_status,
                    "gate": "CANARY",
                    "reason_codes": list(canary.get("reason_codes") or []),
                    "outcome": {
                        "validation": "PASS" if terminal_success else "BLOCK",
                        "decision": str(canary.get("decision") or "CANARY_BLOCKED"),
                        "reason_codes": list(canary.get("reason_codes") or []),
                    },
                    "canary": canary,
                    "bundle": bundle.model_dump(mode="json"),
                    "auditor_gate": auditor,
                }
                # Legacy phases return immediately; DUAL_SLEEVE_ACTIVE continues
                # to run_autonomous_cycle for REGULAR_SLEEVE management.
                if canary_phase != "DUAL_SLEEVE_ACTIVE":
                    return canary_result
                if "paper_selection_policy" in portfolio:
                    # The already-authorized technical pilot owns this cycle's
                    # new entry decision. Retain the existing management path.
                    portfolio = dict(portfolio)
                    portfolio.pop("paper_selection_policy", None)
                    bundle = bundle.model_copy(update={"multi_sleeve_portfolio": portfolio})
        state_reasons: list[str] = []
        if bundle.reconciliation_receipt.get("status") != "PASS":
            state_reasons.append("BROKER_RECONCILIATION_REQUIRED")
        if bundle.kill_switch_state != "KILL_SWITCH_CLEAR":
            state_reasons.append("KILL_SWITCH_TRIGGERED")
        if bundle.market_data_snapshot.get("gate_status") != "PASS":
            portfolio = getattr(bundle, "multi_sleeve_portfolio", None) or {}
            action_eligibility = [
                *(portfolio.get("entry_eligibility") or {}).values(),
                *(portfolio.get("management_eligibility") or {}).values(),
            ]
            v4_action_available = bool(
                getattr(bundle, "multi_sleeve_v4_active", False)
                and any(
                    isinstance(item, dict) and item.get("status") == "PASS"
                    for item in action_eligibility
                )
            )
            if not v4_action_available:
                state_reasons.append("MARKET_DATA_GATE_BLOCK")
        if state_reasons:
            return {
                "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                "status": "STATE_GATE_BLOCK",
                "reason_codes": state_reasons,
                "bundle": bundle.model_dump(mode="json"),
                "auditor": auditor,
            }

        paper_retry = self._paper_entry_retry(bundle)
        if paper_retry is not None:
            retry_status, retry_after_seconds = paper_retry
            result = {
                "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                "status": retry_status,
                "gate": "PAPER_ENTRY_RETRY",
                "model_invoked": False,
                "blocking_reason_code": self._paper_entry_retry_reason,
                "retry_after_seconds": retry_after_seconds,
                "reason_codes": [retry_status, self._paper_entry_retry_reason],
                "auditor_gate": auditor,
            }
            if retry_status == "PAPER_ENTRY_RETRY_BLOCKED":
                result["outcome"] = {"accepted": False, "validation": "BLOCK"}
                self._record_physical_canary_terminal_result(result, bundle=bundle)
            return result

        execution_allowed = (
            self.execute_paper if allow_execution is None else bool(allow_execution)
        )
        self.provider.last_failure_code = None
        self.provider.last_failure_detail = None
        try:
            result = run_autonomous_cycle(
                bundle,
                model=self.model,
                reasoning_effort=self.reasoning_effort,
                timeout_seconds=self.timeout_seconds,
                trigger=trigger,
                options_level=self.options_level,
                execute_paper=execution_allowed,
                database=self.db,
                provider=self.provider,
                toolbox=self.toolbox,
                executor=self.executor,
                continuity_store=self.continuity_store,
                provider_lifecycle=self.provider_lifecycle,
                broker_time_reader=(
                    self._provider_broker_time_evidence
                    if self.provider_lifecycle is not None
                    else None
                ),
            )
        except Exception as exc:
            provider_failure_code = getattr(self.provider, "last_failure_code", None)
            provider_failure_detail = getattr(
                self.provider, "last_failure_detail", None
            )
            if _is_recoverable_provider_failure(
                exc, provider_failure_code, provider_failure_detail
            ):
                if self.physical_canary_scope is not None and isinstance(exc, ProviderOutputContractError):
                    # Mixed contract errors are labeled as continuity failures by the provider.
                    self._record_paper_entry_outcome(tuple(str(exc).split("; ")))
                elif isinstance(provider_failure_code, str):
                    self._record_paper_entry_outcome((provider_failure_code,))
                if provider_failure_code != self._last_recoverable_provider_failure_code:
                    _append_alert(
                        self.db,
                        "AUTONOMOUS_PROVIDER_FAILURE_OBSERVATION",
                        {
                            "provider_failure_code": str(provider_failure_code),
                            "provider_failure_detail": (
                                str(provider_failure_detail)[:2000]
                                if provider_failure_detail
                                else None
                            ),
                            "error_type": type(exc).__name__,
                            "provider_policy_attribution": "UNDETERMINED",
                            "provider_policy_visibility": "NOT_DIRECTLY_OBSERVABLE",
                        },
                    )
                    self._last_recoverable_provider_failure_code = provider_failure_code
                raise RecoverableProviderInvocationError(str(exc)) from exc
            raise
        outcome = result.get("outcome") or {}
        self._record_paper_entry_outcome(
            tuple(str(code) for code in outcome.get("reason_codes") or ())
            if outcome.get("validation") == "BLOCK" else (),
        )
        execution = result.get("execution")
        if isinstance(execution, dict) and execution.get("success") is False:
            execution_status = str(execution.get("status") or "BLOCKED").upper()
            result["status"] = (
                "EXECUTION_UNCERTAIN"
                if execution_status == "UNCERTAIN"
                else "EXECUTION_BLOCKED"
            )
            result["gate"] = "EXECUTION"
            result["reason_codes"] = [
                str(code) for code in execution.get("reason_codes", []) or []
            ]
        elif "status" not in result:
            result["status"] = (
                "PASS"
                if outcome.get("validation") == "PASS"
                and str(outcome.get("decision") or "") in OPERATIONAL_DECISIONS
                else "BLOCK"
            )
        result["auditor_gate"] = auditor
        # Merge canary result when in DUAL_SLEEVE_ACTIVE so both sleeves
        # are visible in the final cycle response.
        if canary_result is not None:
            result["canary"] = canary_result["canary"]
            result["canary_outcome"] = canary_result["outcome"]
            if result.get("status") == "PASS" and canary_result.get("status") != "PASS":
                result["status"] = canary_result["status"]
                result["reason_codes"] = list(
                    dict.fromkeys(
                        (result.get("reason_codes") or [])
                        + (canary_result.get("reason_codes") or [])
                    )
                )
        self._record_physical_canary_terminal_result(result, bundle=bundle)
        return result

    def _reconcile_contract_order_quarantine(
        self, bundle: TraderInputBundle
    ) -> tuple[str, ...]:
        if self.contract_order_quarantine_store is None:
            return ()
        return self._observe_contract_order_quarantine(
            open_orders=bundle.open_orders_snapshot,
            positions=bundle.positions_snapshot,
            observed_at=getattr(bundle, "utc_timestamp", None),
        )

    def _observe_contract_order_quarantine(
        self,
        *,
        open_orders: Any,
        positions: Any,
        observed_at: Any,
    ) -> tuple[str, ...]:
        store = self.contract_order_quarantine_store
        if store is None:
            return ()
        try:
            if not isinstance(observed_at, datetime):
                observed_at = datetime.fromisoformat(
                    str(observed_at).replace("Z", "+00:00")
                ).astimezone(timezone.utc)
            observation = store.observe(
                open_orders=open_orders,
                positions=positions,
                observed_at_utc=observed_at,
            )
            if observation.status in {"RELEASE_PENDING", "RELEASED"}:
                _append_state_event(
                    self.db,
                    "CONTRACT_ORDER_QUARANTINE_OBSERVED",
                    {
                        "status": observation.status,
                        "reason_codes": list(observation.reason_codes),
                        "artifact_sha256": observation.artifact_sha256,
                    },
                )
            return ()
        except Exception as exc:
            reason = str(exc) or "CONTRACT_ORDER_QUARANTINE_UNCERTAIN"
            if not reason.startswith(("QUARANTINED_", "UNEXPECTED_", "CONTRACT_")):
                reason = "CONTRACT_ORDER_QUARANTINE_UNCERTAIN"
            self.kill_switch.set(
                "KILL_SWITCH_TRIGGERED",
                reason=reason,
                actor="CONTRACT_ORDER_QUARANTINE_MONITOR",
            )
            _append_alert(
                self.db,
                "CONTRACT_ORDER_QUARANTINE_FAILURE",
                {"reason_codes": [reason], "error_type": type(exc).__name__},
            )
            if self.critical_alert_reporter is not None:
                self.critical_alert_reporter(reason)
            self.stop_event.set()
            return (reason,)

    def _with_contract_order_quarantine_context(
        self, bundle: TraderInputBundle
    ) -> TraderInputBundle:
        store = self.contract_order_quarantine_store
        if store is None:
            return bundle
        payload = store.load()
        if payload is None or payload.get("state") == "RELEASED":
            return bundle
        order = payload["order"]
        context = {
            "schema": "CONTRACT_ORDER_QUARANTINE_MODEL_CONTEXT_V1",
            "state": payload["state"],
            "scope": "EXACT_CONTRACT_AND_ORDER_ONLY",
            "quarantined_contract_id": int(order["con_id"]),
            "quarantined_order_ref": str(order["order_ref"]),
            "quarantined_order_status": str(order["status"]),
            "global_entry_block": False,
            "other_contract_execution_policy": "NORMAL_RUNTIME_GATES_APPLY",
            "prohibited_actions": [
                "SUBMIT_MODIFY_OR_CANCEL_QUARANTINED_ORDER",
                "SUBMIT_ORDER_FOR_QUARANTINED_CONTRACT",
            ],
            "release_condition": (
                "TWO_FRESH_ORDER_ABSENT_OBSERVATIONS_WITH_POSITION_UNCHANGED"
            ),
            "artifact_sha256": str(payload["artifact_sha256"]),
        }
        benchmark_state = dict(bundle.benchmark_state)
        benchmark_state["contract_order_quarantine"] = context
        return bundle.model_copy(update={"benchmark_state": benchmark_state})

    def _with_physical_canary_directive(
        self, bundle: TraderInputBundle
    ) -> TraderInputBundle:
        projection = self.physical_canary_store.active()
        scope = self.physical_canary_scope
        scoped_fields = {}
        if scope is not None and bundle.physical_canary_directive is not None:
            bundle = bundle.model_copy(update={"physical_canary_directive": None})
        if projection is None:
            return bundle
        directive = projection.directive
        if scope is None:
            if projection.state is not PhysicalCanaryState.REQUESTED:
                return bundle
        elif scope != (directive.canary_id, directive.approved_head):
            return bundle
        elif projection.state is PhysicalCanaryState.REQUESTED:
            scoped_fields["management_only"] = False
        elif projection.state in {PhysicalCanaryState.BROKER_BOUND, PhysicalCanaryState.ACTIVE_MANAGEMENT}:
            evidence = self.physical_canary_store.latest_evidence(directive.canary_id)
            contract = evidence.get("contract")
            contract_id = contract.get("conId") if isinstance(contract, dict) else None
            if isinstance(contract, dict) and contract.get("secType") == "BAG":
                contract_id = evidence.get("managed_leg_id")
                members = {leg.get("conId") for leg in contract.get("comboLegs", [])}
                if contract_id not in members or bundle.open_orders_snapshot:
                    return bundle
            if not evidence.get("order_ref") or not str(contract_id).isdigit() or int(contract_id) <= 0:
                return bundle
            scoped_fields = {"management_only": True, "managed_contract_id": int(contract_id)}
        else:
            return bundle
        portfolio = bundle.multi_sleeve_portfolio or {}
        eligibility = (portfolio.get("entry_eligibility") or {}).get(
            directive.capital_sleeve.value, {}
        )
        if scope is not None and projection.state is PhysicalCanaryState.REQUESTED:
            if (eligibility.get("status") != "PASS" or bundle.positions_snapshot
                    or bundle.open_orders_snapshot):
                return bundle
        if (
            not scoped_fields.get("management_only")
            and eligibility.get("status") == "BLOCK"
            and "FAMILY_SESSION_CLOSED" in (eligibility.get("reason_codes") or ())
        ):
            return bundle
        return bundle.model_copy(
            update={
                "physical_canary_directive": {
                    "schema": "PHYSICAL_CANARY_DIRECTIVE_V1",
                    **directive.model_dump(mode="json"),
                    "state": projection.state.value,
                    "purpose": "TECHNICAL_E2E_VALIDATION",
                    **scoped_fields,
                }
            }
        )

    def _record_physical_canary_terminal_result(
        self,
        result: dict[str, Any],
        *,
        bundle: TraderInputBundle,
    ) -> None:
        projection = self.physical_canary_store.active()
        if projection is None:
            return
        directive = bundle.physical_canary_directive or {}
        if (
            str(directive.get("canary_id") or "")
            != projection.directive.canary_id
            or str(directive.get("capital_sleeve") or "")
            != projection.directive.capital_sleeve.value
        ):
            return
        outcome = result.get("outcome") or {}
        decision = str(outcome.get("decision") or "")
        status = str(result.get("status") or "")
        reason_codes = [
            str(code)
            for code in (
                result.get("reason_codes")
                or outcome.get("reason_codes")
                or []
            )
        ]
        evidence = {
            "cycle_status": status,
            "decision": decision,
            "validation": str(outcome.get("validation") or ""),
            "reason_codes": reason_codes,
        }
        if (
            projection.state is PhysicalCanaryState.ACTIVE_MANAGEMENT
            and outcome.get("accepted") is True
            and str(outcome.get("validation") or "") == "PASS"
            and decision
            in {
                "MONITOR_POSITION",
                "REDUCE_POSITION",
                "CLOSE_POSITION",
                "MODIFY_ORDER",
                "CANCEL_ORDER",
            }
        ):
            self.physical_canary_store.append_transition(
                projection.directive.canary_id,
                PhysicalCanaryState.ACTIVE_MANAGEMENT,
                capital_sleeve=projection.directive.capital_sleeve,
                evidence={**evidence, "management_observed": True},
            )
            return
        if projection.state is not PhysicalCanaryState.REQUESTED:
            return
        if (
            decision == "PROPOSE_TRADE"
            and outcome.get("accepted") is True
            and str(outcome.get("validation") or "") == "PASS"
        ):
            proposal = outcome.get("proposal") or {}
            if (
                str(proposal.get("capital_sleeve") or "")
                != projection.directive.capital_sleeve.value
            ):
                next_state = PhysicalCanaryState.BLOCKED
                evidence["reason_codes"] = ["PHYSICAL_CANARY_SLEEVE_MISMATCH"]
            else:
                next_state = PhysicalCanaryState.ENTRY_SELECTED
        elif decision == "NO_TRADE" and outcome.get("accepted") is True:
            if "PHYSICAL_CANARY_WAITING_FOR_SESSION_OPEN" in reason_codes:
                return
            next_state = PhysicalCanaryState.MODEL_DECLINED
        elif status in {"BLOCK", "STATE_GATE_BLOCK", "EXECUTION_BLOCKED"} or (
            str(outcome.get("validation") or "") == "BLOCK"
        ):
            next_state = PhysicalCanaryState.BLOCKED
        else:
            return
        self.physical_canary_store.append_transition(
            projection.directive.canary_id,
            next_state,
            capital_sleeve=projection.directive.capital_sleeve,
            evidence=evidence,
        )
        if next_state is PhysicalCanaryState.BLOCKED and status == "PAPER_ENTRY_RETRY_BLOCKED":
            self.stop_event.set()

    def _handle_pause(self, result: dict[str, Any]) -> bool:
        outcome = result.get("outcome") or {}
        if str(outcome.get("decision") or "") != TraderDecision.PAUSE_FOR_REVIEW.value:
            return False
        self.kill_switch.set(
            "KILL_SWITCH_TRIGGERED",
            reason="Codex requested PAUSE_FOR_REVIEW",
            actor="codex",
        )
        _append_alert(
            self.db,
            "PAUSE_FOR_REVIEW",
            {
                "decision_cycle_id": (result.get("request") or {}).get(
                    "decision_cycle_id"
                ),
                "reason_codes": outcome.get("reason_codes", []),
            },
        )
        self.stop_event.set()
        return True

    def _terminal_event(self, reason: str) -> None:
        projected = AutonomousExperimentLedger(
            self.db, allocation=self.allocation
        ).project()
        _append_state_event(
            self.db,
            "EXPERIMENT_TERMINAL",
            {
                "reason": reason,
                "cash": str(projected.cash),
                "market_value": str(projected.market_value),
                "equity": str(projected.equity),
                "fees": str(projected.fees),
                "open_positions": [
                    {
                        "contract_id": item.contract_id,
                        "symbol": item.symbol,
                        "quantity": str(item.quantity),
                        "mark": str(item.mark),
                    }
                    for item in projected.positions
                ],
                "manual_close_required": bool(projected.positions),
            },
        )
        self.kill_switch.set(
            "KILL_SWITCH_TRIGGERED",
            reason=f"terminal experiment state: {reason}",
            actor="runtime",
        )

    @staticmethod
    def _needs_observation_only_refresh(result: dict[str, Any]) -> bool:
        execution = result.get("execution") or {}
        execution_order = execution.get("order") or {}
        if execution_order.get("fills", []) or []:
            return True
        order_management = str(execution_order.get("order_management") or "")
        if order_management not in {"CANCEL_ORDER", "MODIFY_ORDER"}:
            return False
        return bool(execution.get("success")) or str(execution.get("status") or "") in {
            "UNCERTAIN",
            "FILLED",
        }

    def _observation_only_follow_up(
        self, result: dict[str, Any]
    ) -> dict[str, Any] | None:
        if self.stop_event.is_set() or not self._needs_observation_only_refresh(result):
            return None
        return self._observation_refresh()

    def _observation_refresh(self) -> dict[str, Any]:
        """Refresh broker-derived state after a fill or order action.

        The trader is not invoked: a cycle that cannot execute must not ask the
        model for decisions it would silently discard. Rebuilding the bundle
        imports executions, refreshes marks, reconciles sleeves and finalizes
        reservations so the next executable cycle starts from current state.
        """

        _append_state_event(
            self.db,
            "AUTONOMOUS_OBSERVATION_REFRESH_STARTED",
            {"trigger": "POSITION_EVENT", "model_invoked": False},
        )
        auditor = self.runtime_auditor_gate.evaluate()
        if auditor.get("gate_status") != "PASS":
            return {
                "schema": "CODEX_IBKR_AUTONOMOUS_SERVICE_CYCLE_V2",
                "status": "STATE_GATE_BLOCK",
                "gate": "AUDITOR",
                "auditor": auditor,
                "model_invoked": False,
            }
        try:
            bundle = self._builder().build(trigger="POSITION_EVENT")
        except Exception as exc:
            _append_state_event(
                self.db,
                "AUTONOMOUS_OBSERVATION_REFRESH_FAILED",
                {"error_type": type(exc).__name__, "model_invoked": False},
            )
            raise
        reconciliation = dict(bundle.reconciliation_receipt or {})
        expired = bool((bundle.experiment_clock or {}).get("expired"))
        refresh = {
            "schema": "CODEX_IBKR_AUTONOMOUS_OBSERVATION_REFRESH_V1",
            "status": "EXPERIMENT_EXPIRED" if expired else "OBSERVATION_REFRESH",
            "model_invoked": False,
            "reconciliation_status": str(reconciliation.get("status") or "UNKNOWN"),
            "reason_codes": sorted(
                str(code) for code in reconciliation.get("reason_codes") or ()
            ),
            "kill_switch_state": str(bundle.kill_switch_state),
        }
        _append_state_event(
            self.db,
            "AUTONOMOUS_OBSERVATION_REFRESH_COMPLETED",
            {key: value for key, value in refresh.items() if key != "schema"},
        )
        return refresh

    def _run_cycle_with_lifecycle(
        self,
        trigger: str,
        *,
        allow_execution: bool | None = None,
    ) -> dict[str, Any]:
        _append_state_event(
            self.db,
            "AUTONOMOUS_CYCLE_STARTED",
            {"trigger": trigger},
        )
        try:
            self.provider.last_failure_code = None
            self.provider.last_failure_detail = None
            result = self._run_cycle(trigger, allow_execution=allow_execution)
        except Exception as exc:
            _append_state_event(
                self.db,
                "AUTONOMOUS_CYCLE_FAILED",
                {"trigger": trigger, "error_type": type(exc).__name__},
            )
            code = getattr(self.provider, "last_failure_code", None)
            if code in PERSISTENT_PROVIDER_FAILURES and (
                isinstance(exc, RecoverableProviderInvocationError)
                or _is_recoverable_provider_failure(exc, code)
            ):
                self._start_provider_cooldown(code)
            if not isinstance(exc, RecoverableProviderInvocationError) and (
                _is_recoverable_provider_failure(
                    exc, code, getattr(self.provider, "last_failure_detail", None)
                )
            ):
                if code != self._last_recoverable_provider_failure_code:
                    _append_alert(
                        self.db, "AUTONOMOUS_PROVIDER_FAILURE_OBSERVATION",
                        {"provider_failure_code": str(code),
                         "error_type": type(exc).__name__, "trigger": trigger},
                    )
                    self._last_recoverable_provider_failure_code = code
                raise RecoverableProviderInvocationError(str(exc)) from exc
            raise

        status = str(result.get("status") or "UNKNOWN")
        outcome = result.get("outcome") or {}
        decision = str(outcome.get("decision") or "UNKNOWN")
        request = result.get("request") or {}
        decision_cycle_id = str(request.get("decision_cycle_id") or "")
        gate = str(result.get("gate") or "")
        if gate == "AUDITOR":
            gate_evidence = result.get("auditor") or {}
        elif gate == "EXECUTION":
            gate_evidence = result.get("execution") or {}
        elif gate == "PAPER_ENTRY_RETRY":
            gate_evidence = {"gate_status": "BLOCK"}
        else:
            gate_evidence = result.get("auditor_gate") or {}
        gate_status = str(
            gate_evidence.get("gate_status")
            or (
                "BLOCK"
                if status
                in {
                    "STATE_GATE_BLOCK",
                    "EXECUTION_BLOCKED",
                    "EXECUTION_UNCERTAIN",
                }
                else "PASS"
            )
        )
        reason_codes = sorted(
            {
                str(code)
                for code in (
                    result.get("reason_codes")
                    or gate_evidence.get("reason_codes")
                    or []
                )
            }
        )
        _append_state_event(
            self.db,
            "AUTONOMOUS_CYCLE_COMPLETED",
            {
                "trigger": trigger,
                "status": status,
                "decision": decision,
                "decision_cycle_id": decision_cycle_id,
                "gate": gate,
                "gate_status": gate_status,
                "reason_codes": reason_codes,
            },
        )
        if status == "STATE_GATE_BLOCK":
            fingerprint = (gate, tuple(reason_codes))
            if fingerprint != self._last_recovery_gate_failure_fingerprint:
                _append_alert(
                    self.db,
                    "RECOVERY_GATE_FAILURE",
                    {
                        "trigger": trigger,
                        "gate": gate,
                        "gate_status": gate_status,
                        "reason_codes": reason_codes,
                    },
                )
                self._last_recovery_gate_failure_fingerprint = fingerprint
        else:
            self._last_recovery_gate_failure_fingerprint = None
        if (
            not self._running_event_emitted
            and status == "PASS"
            and decision in OPERATIONAL_DECISIONS
        ):
            actual_start = self._service_started_at_utc or datetime.now(timezone.utc)
            delay_seconds = max(
                0.0, (actual_start - self.clock.start_utc).total_seconds()
            )
            _append_state_event(
                self.db,
                "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING",
                {
                    "decision_cycle_id": decision_cycle_id,
                    "decision": decision,
                    "launch_attempt_id": self.launch_attempt_id or "",
                    "epoch_id": self.clock.epoch_id,
                    "definition_sha256": self.epoch_state.get("definition_sha256"),
                    "clock_event_sha256": self.clock.event_sha256,
                    "model": self.model,
                    "reasoning_effort": self.reasoning_effort,
                    "pid": os.getpid(),
                    "scheduled_start_utc": self.clock.start_utc,
                    "actual_service_start_utc": actual_start,
                    "delay_seconds": delay_seconds,
                },
            )
            self._running_event_emitted = True
        self._last_recoverable_provider_failure_code = None
        return result

    def run_once(self, trigger: str = "SCHEDULED_SCAN") -> dict[str, Any]:
        self._start_continuity_watchdog()
        try:
            result = self._run_cycle_with_lifecycle(trigger)
            self._handle_pause(result)
            follow_up = self._observation_only_follow_up(result)
            if follow_up is not None:
                result["observation_only_follow_up"] = follow_up
                if str(follow_up.get("status") or "") == "EXPERIMENT_EXPIRED":
                    self._terminal_event("CLOCK_EXPIRED")
                else:
                    self._handle_pause(follow_up)
            return result
        finally:
            self._stop_continuity_watchdog()

    def run_forever(self) -> None:
        self._start_continuity_watchdog()
        try:
            self._run_forever_loop()
        finally:
            self._stop_continuity_watchdog()

    def _session_orchestration_decision(
        self,
        has_open_positions: bool,
        *,
        evidence: Any = _SESSION_EVIDENCE_UNSET,
    ) -> SessionOrchestrationDecision | None:
        """Decide trading-session orchestration from authoritative calendar evidence.

        Returns None when no session evidence is wired, which preserves the
        pre-existing cycle behaviour exactly.
        """
        from datetime import datetime, timezone

        if evidence is _SESSION_EVIDENCE_UNSET:
            evidence = self._read_session_evidence()
        if not isinstance(evidence, dict):
            return None
        broker_time_raw = evidence.get("broker_time_utc")
        try:
            if isinstance(broker_time_raw, str):
                now_utc = datetime.fromisoformat(
                    broker_time_raw.replace("Z", "+00:00")
                ).astimezone(timezone.utc)
            else:
                now_utc = self.broker_now()
        except Exception:
            now_utc = self.broker_now()
        family_sessions = evidence.get("family_sessions")
        if isinstance(family_sessions, dict):
            raw_orders = evidence.get("open_orders")
            if raw_orders is None and evidence.get("has_open_orders"):
                raw_orders = ({"present": True},)
            return decide_multi_universe_orchestration(
                now_utc=now_utc,
                family_sessions=family_sessions,
                open_orders=raw_orders or (),
                positions=({"present": True},) if has_open_positions else (),
                continuity_deadlines=evidence.get("continuity_deadlines") or (),
            )
        return decide_session_orchestration(
            now_utc=now_utc,
            liquid_hours=str(evidence.get("liquid_hours") or ""),
            timezone_id=str(evidence.get("timezone_id") or ""),
            has_open_positions=has_open_positions,
            has_open_orders=bool(evidence.get("has_open_orders")),
        )

    def _read_session_evidence(self) -> dict[str, Any] | None:
        if self.session_evidence_reader is None:
            return None
        try:
            evidence = self.session_evidence_reader()
        except Exception:
            return None
        return evidence if isinstance(evidence, dict) else None

    def _closed_quarantined_obligation(
        self, evidence: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        store = self.contract_order_quarantine_store
        if store is None or not isinstance(evidence, dict):
            return None
        if str(evidence.get("session") or "").upper() not in {
            "AFTER_HOURS",
            "CLOSED",
        }:
            return None
        try:
            broker_time = datetime.fromisoformat(
                str(evidence["broker_time_utc"]).replace("Z", "+00:00")
            ).astimezone(timezone.utc)
        except (KeyError, TypeError, ValueError):
            return None
        for raw_deadline in evidence.get("continuity_deadlines") or ():
            try:
                deadline = datetime.fromisoformat(
                    str(raw_deadline).replace("Z", "+00:00")
                ).astimezone(timezone.utc)
            except (TypeError, ValueError):
                return None
            if deadline > broker_time:
                return None
        family_sessions = evidence.get("family_sessions")
        open_orders = evidence.get("open_orders")
        positions = evidence.get("positions")
        if (
            not isinstance(family_sessions, dict)
            or not isinstance(open_orders, list)
            or not isinstance(positions, list)
        ):
            return None
        if (
            not family_sessions
            and evidence.get("family_session_inventory_complete") is not True
        ):
            return None
        try:
            payload = store.load()
            if payload is None or payload.get("state") != "ACTIVE":
                return None
            order = payload["order"]
            quarantined_con_id = int(order["con_id"])
            store.verify_recovery_evidence(open_orders, positions)
        except Exception:
            return None

        matched_family = None
        for family_sha, family in family_sessions.items():
            if not isinstance(family, dict) or family.get("authenticated") is not True:
                return None
            session = str(family.get("session") or "UNKNOWN").upper()
            if family.get("tradable_now") is True or session != "CLOSED":
                return None
            if int(family.get("con_id", 0) or 0) == quarantined_con_id:
                if matched_family is not None:
                    return None
                matched_family = (str(family_sha), session)
        family_sha256 = (
            matched_family[0]
            if matched_family is not None
            else "UNAVAILABLE_QUARANTINED_FAMILY"
        )
        family_session = (
            matched_family[1] if matched_family is not None else "MONITOR_ONLY"
        )
        return {
            "payload": payload,
            "family_sha256": family_sha256,
            "family_session": family_session,
            "observed_at": broker_time,
        }

    def _enter_contract_quarantine_monitor_idle(
        self, classification: dict[str, Any]
    ) -> None:
        if self._contract_quarantine_monitor_idle:
            return
        order = classification["payload"]["order"]
        _append_state_event(
            self.db,
            "CONTRACT_QUARANTINE_MONITOR_IDLE",
            {
                "action": "CONTRACT_QUARANTINE_MONITOR_IDLE",
                "reason_codes": ["ONLY_CLOSED_QUARANTINED_OBLIGATION"],
                "con_id": int(order["con_id"]),
                "order_id": int(order["order_id"]),
                "perm_id": int(order["perm_id"]),
                "client_id": int(order["client_id"]),
                "order_ref": str(order["order_ref"]),
                "family_sha256": classification["family_sha256"],
                "family_session": classification["family_session"],
            },
        )
        self._contract_quarantine_monitor_idle = True

    def _enter_market_closed_idle(self, decision: SessionOrchestrationDecision) -> None:
        """Record the idle transition exactly once, not on every poll."""
        if self._last_orchestration_action is OrchestrationAction.MARKET_CLOSED_IDLE:
            return
        _append_state_event(self.db, "MARKET_CLOSED_IDLE", decision.as_event_payload())
        self._last_orchestration_action = OrchestrationAction.MARKET_CLOSED_IDLE

    def _wait_for_successor_supervision_binding(self) -> bool:
        phase = str(
            getattr(self.multi_universe_runtime_authority, "transition_phase", "")
        )
        if phase != "SUCCESSOR_COMMITTED":
            return False
        if not self._successor_supervision_pending_emitted:
            _append_state_event(
                self.db,
                "SUCCESSOR_SUPERVISION_PENDING",
                {"transition_phase": phase},
            )
            self._successor_supervision_pending_emitted = True
        self.sleep(
            min(
                self.position_interval_seconds,
                self.scan_interval_seconds,
            )
        )
        return True

    def _current_successor_transition_phase(self) -> str:
        row = self.db.execute(
            "SELECT phase FROM successor_transition_events "
            "ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        if row is None:
            raise AutonomousServiceError(
                "SUCCESSOR_TRANSITION_PHASE_REQUIRED",
                reason_codes=("SUCCESSOR_TRANSITION_PHASE_REQUIRED",),
            )
        return str(row[0])

    def _successor_phase_restart_required(self) -> bool:
        bound_phase = str(
            getattr(self.multi_universe_runtime_authority, "transition_phase", "")
        )
        if not bound_phase:
            return False
        current_phase = self._current_successor_transition_phase()
        if current_phase == bound_phase:
            return False
        _append_state_event(
            self.db,
            "SUCCESSOR_PHASE_RESTART_REQUIRED",
            {
                "bound_transition_phase": bound_phase,
                "current_transition_phase": current_phase,
            },
        )
        return True

    def _run_forever_loop(self) -> None:
        self._service_started_at_utc = datetime.now(timezone.utc)
        _append_state_event(
            self.db,
            "AUTONOMOUS_SERVICE_STARTED",
            {
                "launch_attempt_id": self.launch_attempt_id or "",
                "epoch_id": self.clock.epoch_id,
                "definition_sha256": self.epoch_state.get("definition_sha256"),
                "clock_event_sha256": self.clock.event_sha256,
                "model": self.model,
                "reasoning_effort": self.reasoning_effort,
                "pid": os.getpid(),
                "scheduled_start_utc": self.clock.start_utc,
                "actual_service_start_utc": self._service_started_at_utc,
                "delay_seconds": max(
                    0.0,
                    (
                        self._service_started_at_utc - self.clock.start_utc
                    ).total_seconds(),
                ),
            },
        )
        next_scan = self.monotonic()
        next_position = self.monotonic()
        while not self.stop_event.is_set():
            try:
                projected = AutonomousExperimentLedger(
                    self.db, allocation=self.allocation
                ).project()
                if not projected.valid:
                    raise AutonomousServiceError(
                        "experiment ledger invalid: " + ",".join(projected.reason_codes)
                    )
                if projected.equity <= 0:
                    self._terminal_event("EQUITY_DEPLETED")
                    return

                if self._successor_phase_restart_required():
                    return
                if self._wait_for_successor_supervision_binding():
                    continue

                now = self.monotonic()
                has_positions = bool(projected.positions)
                session_evidence = self._read_session_evidence()
                quarantine_idle = self._closed_quarantined_obligation(
                    session_evidence
                )
                if quarantine_idle is not None:
                    quarantine_reasons = self._observe_contract_order_quarantine(
                        open_orders=session_evidence["open_orders"],
                        positions=session_evidence["positions"],
                        observed_at=quarantine_idle["observed_at"],
                    )
                    if quarantine_reasons:
                        continue
                    self._enter_contract_quarantine_monitor_idle(quarantine_idle)
                    self.sleep(self.scan_interval_seconds)
                    continue
                self._contract_quarantine_monitor_idle = False
                orchestration = self._session_orchestration_decision(
                    has_positions,
                    evidence=session_evidence,
                )
                if orchestration is not None and not orchestration.should_run_cycle:
                    # Market is provably non-regular and no continuity
                    # obligation survives. Idle instead of asking the
                    # fail-closed market-data gate for an impossible quote.
                    self._enter_market_closed_idle(orchestration)
                    self.sleep(
                        min(
                            self.position_interval_seconds,
                            self.scan_interval_seconds,
                        )
                    )
                    continue
                if orchestration is not None:
                    self._last_orchestration_action = (
                        OrchestrationAction.RUN_AUTONOMOUS_CYCLE
                    )
                remaining = self._provider_cooldown_remaining()
                if remaining > 0:
                    result = self._provider_cooldown_observation()
                    if str(result.get("status") or "") == "EXPERIMENT_EXPIRED":
                        self._terminal_event("CLOCK_EXPIRED")
                        return
                    if self._handle_pause(result) or self.stop_event.is_set():
                        return
                    delay = min(remaining, self.position_interval_seconds, self.scan_interval_seconds)
                    if self.sleep is time.sleep:
                        self.stop_event.wait(delay)
                    else:
                        self.sleep(delay)
                    continue
                trigger = None
                if has_positions and now >= next_position:
                    trigger = "POSITION_EVENT"
                    next_position = now + self.position_interval_seconds
                elif now >= next_scan:
                    trigger = "SCHEDULED_SCAN"
                    next_scan = now + self.scan_interval_seconds

                if trigger is None:
                    waits = [max(0.0, next_scan - now)]
                    if has_positions:
                        waits.append(max(0.0, next_position - now))
                    self.sleep(min(waits))
                    continue

                result = self._run_cycle_with_lifecycle(trigger)
                status = str(result.get("status") or "")
                if status == "EXPERIMENT_NOT_STARTED":
                    self.sleep(
                        min(
                            self.position_interval_seconds,
                            self.scan_interval_seconds,
                        )
                    )
                    continue
                if status == "EXPERIMENT_EXPIRED":
                    self._terminal_event("CLOCK_EXPIRED")
                    return
                if self._handle_pause(result):
                    return
                if status == "STATE_GATE_BLOCK":
                    self.sleep(
                        min(
                            self.position_interval_seconds,
                            self.scan_interval_seconds,
                        )
                    )
                    continue

                follow_up = self._observation_only_follow_up(result)
                if follow_up is not None:
                    next_position = self.monotonic() + self.position_interval_seconds
                    if str(follow_up.get("status") or "") == "EXPERIMENT_EXPIRED":
                        self._terminal_event("CLOCK_EXPIRED")
                        return
                    if self._handle_pause(follow_up):
                        return
            except sqlite3.DatabaseError:
                _append_alert(
                    self.db,
                    "FATAL_DATABASE_ERROR",
                    {"message": "database integrity/runtime failure"},
                )
                raise
            except AutonomousServiceError as exc:
                _append_alert(
                    self.db,
                    "FATAL_AUTONOMOUS_STATE_ERROR",
                    {
                        "error_type": type(exc).__name__,
                        "message": str(exc)[:500],
                    },
                )
                raise
            except TransientBrokerStateBuildError as exc:
                _append_alert(
                    self.db,
                    "RECOVERABLE_RUNTIME_ERROR",
                    {
                        "error_type": type(exc).__name__,
                        "message": str(exc)[:500],
                    },
                )
                retry_delay = min(
                    self.position_interval_seconds,
                    self.scan_interval_seconds,
                )
                self.sleep(retry_delay)
                next_scan = self.monotonic()
                next_position = self.monotonic()
                continue
            except RecoverableProviderInvocationError as exc:
                _append_alert(
                    self.db,
                    "RECOVERABLE_RUNTIME_ERROR",
                    {
                        "error_type": type(exc).__name__,
                        "message": str(exc)[:500],
                    },
                )
                if self._provider_cooldown_remaining() > 0:
                    next_scan = self.monotonic()
                    next_position = self.monotonic()
                    continue
                retry_delay = min(
                    self.position_interval_seconds,
                    self.scan_interval_seconds,
                )
                self.sleep(retry_delay)
                next_scan = self.monotonic()
                next_position = self.monotonic()
                continue
            except TimeoutError as exc:
                _append_alert(
                    self.db,
                    "RECOVERABLE_RUNTIME_ERROR",
                    {
                        "error_type": type(exc).__name__,
                        "message": str(exc)[:500],
                    },
                )
                retry_delay = min(
                    self.position_interval_seconds,
                    self.scan_interval_seconds,
                )
                self.sleep(retry_delay)
                next_scan = self.monotonic()
                next_position = self.monotonic()
                continue
            except Exception as exc:
                _append_alert(
                    self.db,
                    "FATAL_RUNTIME_ERROR",
                    {
                        "error_type": type(exc).__name__,
                        "message": str(exc)[:500],
                    },
                )
                raise


def _parse_utc(value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("start time must include timezone")
    return parsed.astimezone(timezone.utc)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m ibkr_paper_30d.autonomous_service")
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("state/ibkr_paper_30d/autonomous.sqlite3"),
    )
    parser.add_argument("--start-utc")
    parser.add_argument("--allocation", default="500.00")
    parser.add_argument("--duration-days", type=int, default=30)
    parser.add_argument("--scan-seconds", type=float, default=300)
    parser.add_argument("--position-seconds", type=float, default=60)
    parser.add_argument("--model", default="gpt-5.6-sol")
    parser.add_argument("--reasoning-effort", default="max")
    parser.add_argument("--timeout-seconds", type=int, default=180)
    parser.add_argument("--options-level", type=int, default=4)
    parser.add_argument("--execute-paper", action="store_true")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--authorize-start", action="store_true")
    parser.add_argument("--revoke-start", action="store_true")
    parser.add_argument("--authorization-phrase")
    parser.add_argument(
        "--kill-switch",
        choices=("status", "clear", "trigger"),
    )
    parser.add_argument("--kill-reason", default="operator command")
    args = parser.parse_args(argv)

    with Database.open(args.db) as db:
        if args.kill_switch:
            store = KillSwitchStore(db)
            if args.kill_switch == "status":
                print(json.dumps({"kill_switch_state": store.current()}))
                return 0
            state = (
                "KILL_SWITCH_CLEAR"
                if args.kill_switch == "clear"
                else "KILL_SWITCH_TRIGGERED"
            )
            event_id = store.set(
                state,
                reason=args.kill_reason,
                actor="operator",
            )
            print(
                json.dumps(
                    {
                        "kill_switch_state": state,
                        "event_id": event_id,
                    },
                    sort_keys=True,
                )
            )
            return 0

        requested_start = _parse_utc(args.start_utc)
        if args.authorize_start or args.revoke_start:
            clock = ExperimentClockStore(db).initialize_or_load(
                requested_start_utc=requested_start,
                duration_days=args.duration_days,
                initial_allocation=Decimal(args.allocation),
            )
            auth_store = OwnerAuthorizationStore(db)
            if args.authorize_start:
                expected_phrase = "AUTHORIZE 30-DAY PAPER EXPERIMENT"
                if args.authorization_phrase != expected_phrase:
                    raise AutonomousServiceError(
                        "exact authorization phrase required: " + expected_phrase
                    )
                event_id = auth_store.set(
                    "AUTHORIZED",
                    clock_event_sha256=clock.event_sha256,
                    reason="explicit owner authorization for Day 1",
                    actor="owner",
                )
                print(
                    json.dumps(
                        {
                            "status": "AUTHORIZED",
                            "event_id": event_id,
                            "clock_event_sha256": clock.event_sha256,
                            "paper_execution_armed": False,
                        },
                        sort_keys=True,
                    )
                )
                return 0
            event_id = auth_store.set(
                "REVOKED",
                clock_event_sha256=clock.event_sha256,
                reason="explicit owner revocation",
                actor="owner",
            )
            print(
                json.dumps(
                    {
                        "status": "REVOKED",
                        "event_id": event_id,
                        "paper_execution_armed": False,
                    },
                    sort_keys=True,
                )
            )
            return 0

        service = AutonomousExperimentService(
            db,
            experiment_start_utc=requested_start,
            allocation=Decimal(args.allocation),
            duration_days=args.duration_days,
            scan_interval_seconds=args.scan_seconds,
            position_interval_seconds=args.position_seconds,
            model=args.model,
            reasoning_effort=args.reasoning_effort,
            timeout_seconds=args.timeout_seconds,
            options_level=args.options_level,
            execute_paper=args.execute_paper,
        )
        if not args.execute_paper:
            print(
                "WARNING: autonomous service is UNARMED; no paper orders will be transmitted.",
                file=sys.stderr,
            )
        if args.once:
            result = service.run_once()
            print(json.dumps(result, sort_keys=True, default=str))
            return 0
        service.run_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
