from __future__ import annotations

import json
import inspect
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
import ibkr_paper_30d.autonomous_service as service_module
from ibkr_paper_30d.autonomous_research import (
    CodexAutonomousCLIProvider,
    ProviderOutputContractError,
)
from ibkr_paper_30d.autonomous_service import (
    AutonomousExperimentService,
    AutonomousServiceError,
    RecoverableProviderInvocationError,
    _is_recoverable_provider_failure,
)
from ibkr_paper_30d.autonomous_state import AutonomousStateBuildError
from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox
from ibkr_paper_30d.continuity_schema import install_continuity_schema_v3
from ibkr_paper_30d.continuity_watchdog import ContinuityWatchdog
from ibkr_paper_30d.contract_order_quarantine import ContractOrderQuarantineStore
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.physical_canary import (
    PhysicalCanaryDirective,
    PhysicalCanaryState,
)
from ibkr_paper_30d.experiment_control import (
    ExperimentClockStore,
    KillSwitchStore,
    OwnerAuthorizationStore,
)
from ibkr_paper_30d.research_sandbox import WSLResearchSandbox
from ibkr_paper_30d.successor_clock import BrokerTimeObservation, clock_for_epoch
from ibkr_paper_30d.successor_schema import install_successor_schema_v2
from ibkr_paper_30d.successor_epoch import (
    BrokerTransitionEvidence,
    commit_successor_transition,
)
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from successor_test_support import (
    ACCOUNT_HASH,
    OWNER_SID,
    SUCCESSOR_START,
    build_authorized_successor,
)


@dataclass
class FakeProjected:
    equity: Decimal = Decimal("500.00")
    positions: tuple = ()
    valid: bool = True
    reason_codes: tuple = ()


class FakeLedger:
    positions = ()

    def __init__(self, db, allocation):
        self.db = db
        self.allocation = allocation

    def project(self):
        return FakeProjected(positions=self.positions)


class Clock:
    def __init__(self):
        self.value = 0.0
        self.sleeps = []

    def monotonic(self):
        return self.value

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.value += seconds


class StubToolbox:
    pass


class StubProvider:
    pass


class StubExecutor:
    pass


class RecordingService(AutonomousExperimentService):
    def __init__(self, *args, stop_after=2, results=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.triggers = []
        self.refreshes = 0
        self.stop_after = stop_after
        self.results = list(results or [])

    def _observation_refresh(self):
        self.refreshes += 1
        return {"status": "OBSERVATION_REFRESH", "model_invoked": False}

    def _run_cycle(self, trigger, *, allow_execution=None):
        self.triggers.append((trigger, allow_execution))
        if len(self.triggers) >= self.stop_after:
            self.stop()
        if self.results:
            return self.results.pop(0)
        return {
            "schema": "TEST",
            "outcome": {"decision": "NO_TRADE"},
            "execution": None,
        }


def make_service(db, clock, *, stop_after=2, results=None, reuse_clock=False):
    return RecordingService(
        db,
        experiment_start_utc=None if reuse_clock else datetime.now(timezone.utc),
        allocation=Decimal("500.00"),
        scan_interval_seconds=300,
        position_interval_seconds=60,
        execute_paper=False,
        toolbox=StubToolbox(),
        provider=StubProvider(),
        executor=StubExecutor(),
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        stop_after=stop_after,
        results=results,
    )


def test_persistent_provider_failure_cools_down_with_observation_and_recovers(tmp_path, monkeypatch):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    monkeypatch.setattr(FakeLedger, "positions", ("open-position",))
    clock = Clock()
    with Database.open(tmp_path / "cooldown.sqlite3") as db:
        subject = make_service(db, clock)
        calls = []

        def cycle(trigger, *, allow_execution=None):
            calls.append(clock.monotonic())
            if len(calls) == 1:
                subject.provider.last_failure_code = "PROVIDER_USAGE_EXHAUSTED"
                raise RuntimeError("AUTONOMOUS_CODEX_PROVIDER_FAILED")
            subject.stop()
            return {"status": "PASS", "outcome": {"decision": "NO_TRADE"}}

        subject._run_cycle = cycle
        subject.run_forever()
        assert calls == [0.0, 900.0]
        assert subject.refreshes == 15
        assert max(clock.sleeps) <= 60.0
        assert "AUTONOMOUS_PROVIDER_COOLDOWN" in state_event_types(db)
        assert "AUTONOMOUS_PROVIDER_COOLDOWN_EXPIRED" in state_event_types(db)


def test_provider_cooldown_remains_interruptible_and_keeps_watchdog_active(tmp_path, monkeypatch):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    monkeypatch.setattr(FakeLedger, "positions", ("open-position",))
    clock = Clock()
    with Database.open(tmp_path / "cooldown-stop.sqlite3") as db:
        subject = make_service(db, clock)
        watchdog_events = []
        subject.continuity_watchdog = SimpleNamespace(
            start=lambda: watchdog_events.append("start"),
            stop=lambda *args, **kwargs: watchdog_events.append("stop"),
        )
        calls = []

        def cycle(trigger, *, allow_execution=None):
            calls.append(trigger)
            subject.provider.last_failure_code = "PROVIDER_AUTH_REQUIRED"
            raise RuntimeError("AUTONOMOUS_CODEX_PROVIDER_FAILED")

        def refresh():
            assert watchdog_events == ["start"]
            subject.stop()
            return {"status": "OBSERVATION_REFRESH", "model_invoked": False}

        subject._run_cycle = cycle
        subject._observation_refresh = refresh
        subject.run_forever()
        assert len(calls) == 1
        assert watchdog_events == ["start", "stop"]
        assert not clock.sleeps


def test_provider_cooldown_is_restored_after_restart_with_remaining_duration(tmp_path, monkeypatch):
    wall = Clock()
    start = datetime(2026, 12, 1, 18, tzinfo=timezone.utc)

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return start + timedelta(seconds=wall.value)

    monkeypatch.setattr(service_module, "datetime", FixedDateTime)
    with Database.open(tmp_path / "cooldown-restart.sqlite3") as db:
        first = make_service(db, Clock())
        first._start_provider_cooldown("PROVIDER_USAGE_EXHAUSTED")
        wall.value = 120
        restarted = make_service(db, Clock(), reuse_clock=True)
        assert restarted._provider_cooldown_remaining() == 780.0


def test_provider_cooldown_ignores_a_different_epoch(tmp_path):
    with Database.open(tmp_path / "cooldown-epoch.sqlite3") as db:
        subject = make_service(db, Clock())
        service_module._append_state_event(db, "AUTONOMOUS_PROVIDER_COOLDOWN", {
            "epoch_id": "another-epoch", "clock_event_sha256": subject.clock.event_sha256,
            "failure_code": "PROVIDER_USAGE_EXHAUSTED",
            "resume_after_utc": (datetime.now(timezone.utc) + timedelta(seconds=900)).isoformat(),
        })
        restarted = make_service(db, Clock(), reuse_clock=True)
        assert restarted._provider_cooldown_remaining() == 0


def test_provider_cooldown_rejects_a_corrupt_event(tmp_path):
    with Database.open(tmp_path / "cooldown-corrupt.sqlite3") as db:
        subject = make_service(db, Clock())
        payload = json.dumps({"epoch_id": subject.clock.epoch_id,
            "clock_event_sha256": subject.clock.event_sha256,
            "failure_code": "PROVIDER_USAGE_EXHAUSTED", "resume_after_utc": "2099-01-01T00:00:00Z"})
        db.execute("INSERT INTO state_events(event_id,event_type,payload_json,payload_sha256,"
                   "event_sha256,created_at_utc) VALUES(?,?,?,?,?,?)",
                   ("corrupt", "AUTONOMOUS_PROVIDER_COOLDOWN", payload, "0" * 64,
                    "1" * 64, datetime.now(timezone.utc).isoformat()))
        with pytest.raises(AutonomousServiceError, match="PROVIDER_COOLDOWN_EVENT_INVALID"):
            make_service(db, Clock(), reuse_clock=True)


def test_service_wires_the_os_enforced_research_sandbox_by_default(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    clock = Clock()
    with Database.open(tmp_path / "service.sqlite3") as db:
        subject = make_service(db, clock)

    assert isinstance(subject.workspace.sandbox, WSLResearchSandbox)
    assert subject.epoch_state["state"] == "PRE_EPOCH_HISTORY"
    assert subject.epoch_state["activation_required"] is True


def test_no_positions_scans_every_five_minutes(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "service.sqlite3") as db:
        subject = make_service(db, clock, stop_after=2)
        subject.run_forever()

    assert subject.triggers == [("SCHEDULED_SCAN", None), ("SCHEDULED_SCAN", None)]
    assert clock.sleeps == [300.0]


def test_open_position_adds_one_minute_monitoring_without_replacing_scan(
    tmp_path, monkeypatch
):
    FakeLedger.positions = (object(),)
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "service.sqlite3") as db:
        subject = make_service(db, clock, stop_after=3)
        subject.run_forever()

    assert subject.triggers == [
        ("POSITION_EVENT", None),
        ("SCHEDULED_SCAN", None),
        ("POSITION_EVENT", None),
    ]
    assert clock.sleeps == [60.0]


def test_fill_causes_immediate_position_event_reassessment(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    results = [
        {
            "schema": "TEST",
            "execution": {"order": {"fills": [{"execution_id_hash": "x"}]}},
        },
        {"schema": "TEST", "execution": None},
    ]
    with Database.open(tmp_path / "service.sqlite3") as db:
        subject = make_service(db, clock, stop_after=2, results=results)
        subject.run_forever()

    assert subject.triggers == [
        ("SCHEDULED_SCAN", None),
        ("SCHEDULED_SCAN", None),
    ]
    assert subject.refreshes == 1
    assert all(allow is not False for _, allow in subject.triggers)


def test_successful_order_management_triggers_one_observation_only_refresh(
    tmp_path, monkeypatch
):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    results = [
        {
            "status": "PASS",
            "outcome": {"decision": "CANCEL_ORDER"},
            "execution": {
                "success": True,
                "order": {"order_management": "CANCEL_ORDER", "fills": []},
            },
        },
        {"status": "PASS", "outcome": {"decision": "NO_TRADE"}},
    ]
    with Database.open(tmp_path / "service.sqlite3") as db:
        service = make_service(db, clock, stop_after=2, results=results)
        service.run_forever()

    assert service.triggers == [
        ("SCHEDULED_SCAN", None),
        ("SCHEDULED_SCAN", None),
    ]
    assert service.refreshes == 1


def test_uncertain_order_management_triggers_one_observation_only_refresh(
    tmp_path, monkeypatch
):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    results = [
        {
            "status": "PASS",
            "outcome": {"decision": "MODIFY_ORDER"},
            "execution": {
                "success": False,
                "status": "UNCERTAIN",
                "order": {"order_management": "MODIFY_ORDER", "fills": []},
            },
        },
        {"status": "PASS", "outcome": {"decision": "NO_TRADE"}},
    ]
    with Database.open(tmp_path / "service.sqlite3") as db:
        service = make_service(db, clock, stop_after=2, results=results)
        service.run_forever()

    assert service.triggers == [
        ("SCHEDULED_SCAN", None),
        ("SCHEDULED_SCAN", None),
    ]
    assert service.refreshes == 1


def test_filled_during_cancel_triggers_one_observation_only_refresh(
    tmp_path, monkeypatch
):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    results = [
        {
            "status": "PASS",
            "outcome": {"decision": "CANCEL_ORDER"},
            "execution": {
                "success": False,
                "status": "FILLED",
                "reason_codes": ["ORDER_FILLED_DURING_CANCELLATION"],
                "order": {"order_management": "CANCEL_ORDER", "fills": []},
            },
        },
        {"status": "PASS", "outcome": {"decision": "NO_TRADE"}},
    ]
    with Database.open(tmp_path / "service.sqlite3") as db:
        service = make_service(db, clock, stop_after=2, results=results)
        service.run_forever()

    assert service.triggers == [
        ("SCHEDULED_SCAN", None),
        ("SCHEDULED_SCAN", None),
    ]
    assert service.refreshes == 1


@pytest.mark.parametrize(
    "execution",
    [
        {
            "success": True,
            "status": "MODIFIED",
            "order": {"order_management": "MODIFY_ORDER", "fills": []},
        },
        {
            "success": False,
            "status": "UNCERTAIN",
            "order": {"order_management": "MODIFY_ORDER", "fills": []},
        },
        {
            "success": False,
            "status": "FILLED",
            "reason_codes": ["ORDER_FILLED_DURING_CANCELLATION"],
            "order": {"order_management": "CANCEL_ORDER", "fills": []},
        },
    ],
)
def test_run_once_order_management_includes_observation_only_refresh(
    tmp_path, execution
):
    clock = Clock()
    results = [
        {
            "status": "PASS",
            "outcome": {"decision": execution["order"]["order_management"]},
            "execution": execution,
        },
    ]
    with Database.open(tmp_path / "service.sqlite3") as db:
        service = make_service(db, clock, stop_after=3, results=results)
        result = service.run_once()

    assert service.triggers == [("SCHEDULED_SCAN", None)]
    assert service.refreshes == 1
    assert result["observation_only_follow_up"] == {
        "status": "OBSERVATION_REFRESH",
        "model_invoked": False,
    }


def test_observation_refresh_rebuilds_state_without_invoking_the_model(tmp_path):
    clock = Clock()
    builds = []

    class Builder:
        def build(self, *, trigger, **_):
            builds.append(trigger)
            return SimpleNamespace(
                reconciliation_receipt={"status": "PASS", "reason_codes": []},
                experiment_clock={"expired": False},
                kill_switch_state="KILL_SWITCH_CLEAR",
            )

    class ExplodingProvider:
        def __getattr__(self, name):
            raise AssertionError(f"provider must not be used: {name}")

    with Database.open(tmp_path / "service.sqlite3") as db:
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            sleep=clock.sleep,
            monotonic=clock.monotonic,
        )
        service.runtime_auditor_gate = SimpleNamespace(evaluate=lambda: {"gate_status": "PASS"})
        service._builder = lambda: Builder()
        service.provider = ExplodingProvider()
        result = service._observation_refresh()
        completed = latest_state_event(db, "AUTONOMOUS_OBSERVATION_REFRESH_COMPLETED")

    assert builds == ["POSITION_EVENT"]
    assert result["status"] == "OBSERVATION_REFRESH"
    assert result["model_invoked"] is False
    assert result["reconciliation_status"] == "PASS"
    assert completed["model_invoked"] is False


def test_observation_refresh_respects_auditor_gate(tmp_path):
    clock = Clock()
    with Database.open(tmp_path / "service.sqlite3") as db:
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            sleep=clock.sleep,
            monotonic=clock.monotonic,
        )
        service.runtime_auditor_gate = SimpleNamespace(
            evaluate=lambda: {"gate_status": "BLOCK", "reason_codes": ["RECEIPT_STALE"]}
        )
        service._builder = lambda: (_ for _ in ()).throw(AssertionError("no build"))
        result = service._observation_refresh()

    assert result["status"] == "STATE_GATE_BLOCK"
    assert result["gate"] == "AUDITOR"


def test_service_never_invokes_the_trader_with_execution_disabled() -> None:
    import inspect

    source = inspect.getsource(service_module)

    assert "allow_execution=False" not in source


class FakeContinuityWatchdog:
    def __init__(self, *, healthy=True):
        self.healthy = healthy
        self.started = threading.Event()
        self.stops = []

    def start(self):
        self.started.set()

    def stop(self, timeout_seconds):
        self.stops.append(timeout_seconds)
        return type("Shutdown", (), {"stopped": True, "timed_out": False})()

    def is_healthy(self, broker_time_utc):
        return self.healthy


def test_run_once_watchdog_progresses_while_provider_cycle_is_blocked(tmp_path):
    path = tmp_path / "blocked-provider.sqlite3"
    with Database.open(path) as setup_db:
        install_successor_schema_v2(setup_db)
        install_continuity_schema_v3(setup_db)

    provider_entered = threading.Event()
    provider_release = threading.Event()
    command_executed = threading.Event()
    commands = []

    class ReadOnlyBroker:
        read_only = True
        client_id = 19762

        def disconnect(self):
            pass

    class WriterCommandInterface:
        def submit(self, command):
            commands.append(command)
            command_executed.set()

    def poll_once(db, broker, coordinator):
        if not commands:
            coordinator.submit(
                {
                    "command_type": "CANCEL",
                    "order_ref": "order-78",
                    "order_id": 78,
                    "perm_id": 225256222,
                }
            )

    watchdog = ContinuityWatchdog(
        db_factory=lambda: Database.open(path),
        broker_factory=ReadOnlyBroker,
        poll_once=poll_once,
        coordinator=WriterCommandInterface(),
        broker_time_reader=lambda broker: datetime.now(timezone.utc),
        poll_interval_seconds=0.01,
        heartbeat_max_age_seconds=1,
    )
    with Database.open(path) as db:
        service = RecordingService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            continuity_watchdog=watchdog,
        )

        def blocked_cycle(trigger, *, allow_execution=None):
            provider_entered.set()
            provider_release.wait(2)
            return {"status": "PASS", "outcome": {"decision": "NO_TRADE"}}

        service._run_cycle = blocked_cycle
        observer_result = {}

        def observe_parallel_progress():
            observer_result["provider_entered"] = provider_entered.wait(2)
            observer_result["command_executed"] = command_executed.wait(2)
            provider_release.set()

        observer = threading.Thread(target=observe_parallel_progress)
        observer.start()
        service.run_once()
        observer.join(2)

    assert observer_result == {
        "provider_entered": True,
        "command_executed": True,
    }
    assert commands == [
        {
            "command_type": "CANCEL",
            "order_ref": "order-78",
            "order_id": 78,
            "perm_id": 225256222,
        }
    ]


@pytest.mark.parametrize("recovering", [False, True])
def test_watchdog_health_blocks_only_new_exposure_and_alerts_transitions(tmp_path, recovering):
    watchdog = FakeContinuityWatchdog(healthy=False)
    watchdog.is_temporarily_unavailable = lambda: recovering
    critical_alert_reporter = Mock()
    with Database.open(tmp_path / "watchdog-health.sqlite3") as db:
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
            broker_now=lambda: datetime.now(timezone.utc),
            continuity_watchdog=watchdog,
            critical_alert_reporter=critical_alert_reporter,
        )
        service._watchdog_started = True

        first = service._fresh_execution_safety("NEW_TRADE")
        second = service._fresh_execution_safety("NEW_TRADE")
        management = service._fresh_execution_safety("POSITION_MANAGEMENT")
        watchdog.healthy = True
        recovered = service._fresh_execution_safety("NEW_TRADE")
        alerts = db.execute(
            "SELECT event_type FROM alerts WHERE event_type LIKE "
            "'CONTINUITY_WATCHDOG_HEALTH_%' ORDER BY created_at_utc"
        ).fetchall()

    assert "CONTINUITY_WATCHDOG_UNHEALTHY" in first
    assert "CONTINUITY_WATCHDOG_UNHEALTHY" in second
    assert "CONTINUITY_WATCHDOG_UNHEALTHY" not in management
    assert "CONTINUITY_WATCHDOG_UNHEALTHY" not in recovered
    assert [row[0] for row in alerts] == [
        "CONTINUITY_WATCHDOG_HEALTH_FAILURE",
        "CONTINUITY_WATCHDOG_HEALTH_RECOVERED",
    ]
    if recovering:
        critical_alert_reporter.assert_not_called()
    else:
        critical_alert_reporter.assert_called_once_with("CONTINUITY_WATCHDOG_STALE")


@pytest.mark.parametrize("error", [TimeoutError, ConnectionError])
def test_host_broker_clock_outage_is_recoverable_without_local_time_fallback(tmp_path, error):
    from ibkr_paper_30d.autonomous_state import TransientBrokerStateBuildError
    clock = Clock()
    with Database.open(tmp_path / "broker-clock-timeout.sqlite3") as db:
        service = make_service(db, clock)
        service.toolbox.broker_server_time_utc = Mock(side_effect=error("network unavailable"))
        with pytest.raises(TransientBrokerStateBuildError, match="BROKER_TIME_UNAVAILABLE_FRESH"):
            service._read_broker_time()


def test_host_broker_clock_identity_error_is_not_recoverable(tmp_path):
    with Database.open(tmp_path / "broker-clock-identity.sqlite3") as db:
        service = make_service(db, Clock())
        service.toolbox.broker_server_time_utc = Mock(side_effect=PermissionError("identity mismatch"))
        with pytest.raises(PermissionError, match="identity mismatch"):
            service._read_broker_time()


def test_run_once_stops_watchdog_when_cycle_raises(tmp_path):
    watchdog = FakeContinuityWatchdog()
    with Database.open(tmp_path / "watchdog-finally.sqlite3") as db:
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            continuity_watchdog=watchdog,
        )
        service._run_cycle = Mock(side_effect=RuntimeError("provider blocked"))

        with pytest.raises(RuntimeError, match="provider blocked"):
            service.run_once()

    assert watchdog.started.is_set()
    assert watchdog.stops == [5.0]


class PassGate:
    def evaluate(self, *args, **kwargs):
        return {"gate_status": "PASS", "reason_codes": []}


class ArmedExecutor:
    armed = True
    is_coordinated_model_executor = True


class DirectShapedExecutor:
    armed = True


class ProductionBrokerToolbox:
    def manifest(self):
        return []

    def _account_state(self, _arguments):
        return {
            "server_time_utc": "2026-09-28T14:43:04Z",
            "net_liquidation": "DO_NOT_LEAK",
        }


class BlockGate:
    def __init__(self, code):
        self.code = code

    def evaluate(self, *args, **kwargs):
        return {"gate_status": "BLOCK", "reason_codes": [self.code]}


def _authorized_production_topology(
    db, *, market_gate=None, auditor_gate=None, initialize_controls=True
):
    start = datetime(2026, 9, 28, 13, 30, tzinfo=timezone.utc)
    clock = ExperimentClockStore(db).initialize_or_load(
        requested_start_utc=start,
        duration_days=30,
        initial_allocation=Decimal("500.00"),
    )
    if initialize_controls:
        KillSwitchStore(db).set("KILL_SWITCH_CLEAR", reason="test", actor="test")
        OwnerAuthorizationStore(db).set(
            "AUTHORIZED",
            clock_event_sha256=clock.event_sha256,
            reason="owner authorized test",
            actor="owner",
        )
    return AutonomousExperimentService(
        db,
        experiment_start_utc=start,
        execute_paper=True,
        toolbox=AutonomyToolbox(ProductionBrokerToolbox(), None),
        provider=StubProvider(),
        executor=ArmedExecutor(),
        runtime_market_gate=market_gate or PassGate(),
        runtime_auditor_gate=auditor_gate or PassGate(),
    )


def _physical_canary_bundle() -> TraderInputBundle:
    return TraderInputBundle(
        decision_cycle_id="physical-canary-cycle",
        utc_timestamp="2026-11-13T18:00:00Z",
        market_session_state="REGULAR",
        reconciliation_receipt={"status": "PASS"},
        experiment_subledger_snapshot={"equity": "10000"},
        broker_account_snapshot={"buying_power": "10000"},
        positions_snapshot=[],
        open_orders_snapshot=[],
        risk_snapshot={"policy": "AGGRESSIVE_CAPITAL_BOUNDARY_V1"},
        kill_switch_state="KILL_SWITCH_CLEAR",
        market_data_snapshot={"gate_status": "PASS"},
        candidate_screen_results=[],
        relevant_previous_immutable_decisions=[],
        process_policy_version="AUTONOMOUS_RESEARCH_V1",
        execution_realism_version="PAPER_V1",
        benchmark_state={},
    )


def _request_regular_physical_canary(service) -> PhysicalCanaryDirective:
    directive = PhysicalCanaryDirective(
        canary_id="regular-physical-1",
        capital_sleeve=CapitalSleeve.REGULAR_SLEEVE,
        owner_authorization_sha256="a" * 64,
        requested_at_utc=datetime(2026, 11, 13, 18, 0, tzinfo=timezone.utc),
        approved_head="b" * 40,
    )
    service.physical_canary_store.request(directive)
    return directive


def test_physical_canary_directive_survives_service_restart(tmp_path):
    with Database.open(tmp_path / "physical-canary-restart.sqlite3") as db:
        first = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(first)

        restarted = _authorized_production_topology(
            db, initialize_controls=False
        )
        bundle = restarted._with_physical_canary_directive(
            _physical_canary_bundle()
        )

    assert bundle.physical_canary_directive["canary_id"] == directive.canary_id
    assert bundle.physical_canary_directive["capital_sleeve"] == "REGULAR_SLEEVE"
    assert bundle.physical_canary_directive["state"] == "REQUESTED"


@pytest.mark.parametrize("final_state", ["REQUESTED", "BROKER_BOUND", "ACTIVE_MANAGEMENT", "FLAT_RECONCILED", "UNCERTAIN"])
def test_scoped_physical_canary_enforces_lifecycle(tmp_path, final_state):
    with Database.open(tmp_path / "one-canary.sqlite3") as db:
        service = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(service)
        service.physical_canary_scope = (directive.canary_id, directive.approved_head)
        path = ["ENTRY_SELECTED", "ISSUED_PRE_SEND", "BROKER_BOUND", "ACTIVE_MANAGEMENT", "FLAT_RECONCILED"]
        if final_state == "UNCERTAIN":
            path = ["UNCERTAIN"]
        if final_state != "REQUESTED":
            for name in path:
                service.physical_canary_store.append_transition(
                    directive.canary_id, PhysicalCanaryState(name), capital_sleeve=directive.capital_sleeve,
                    evidence={"contract": {"conId": 123}, "order_ref": "test-order"},
                )
                if name == final_state:
                    break
        bundle = _physical_canary_bundle().model_copy(update={"multi_sleeve_portfolio": {
            "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
            "entry_eligibility": {"REGULAR_SLEEVE": {"status": "PASS"}},
        }})
        visible = service._with_physical_canary_directive(bundle)
        if final_state in {"REQUESTED", "BROKER_BOUND", "ACTIVE_MANAGEMENT"}:
            assert visible.physical_canary_directive["state"] == final_state
            assert visible.physical_canary_directive["capital_sleeve"] == "REGULAR_SLEEVE"
            assert visible.physical_canary_directive["management_only"] is (final_state != "REQUESTED")
        else:
            service._builder = Mock(return_value=Mock(build=Mock(return_value=bundle)))
            result = service._run_cycle("QUALIFICATION")
            assert result["reason_codes"] == ["PHYSICAL_CANARY_SCOPE_" + final_state]
            assert service.stop_event.is_set()


def test_scoped_canary_stops_with_other_sleeve_open_and_target_closed(tmp_path):
    with Database.open(tmp_path / "closed-canary.sqlite3") as db:
        service = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(service)
        service.physical_canary_scope = (directive.canary_id, directive.approved_head)
        value = _physical_canary_bundle().model_copy(update={"multi_sleeve_portfolio": {
            "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
            "entry_eligibility": {
                "REGULAR_SLEEVE": {"status": "BLOCK", "reason_codes": ["FAMILY_SESSION_CLOSED"]},
                "CONTINUOUS_SLEEVE": {"status": "PASS"},
            },
        }})
        service._builder = Mock(return_value=Mock(build=Mock(return_value=value)))
        result = service._run_cycle("QUALIFICATION")
        assert result["reason_codes"] == ["PHYSICAL_CANARY_SCOPE_FLAT_ELIGIBLE_ENTRY_REQUIRED"]
        assert service.stop_event.is_set()


@pytest.fixture
def scoped_paper_retry(tmp_path):
    from test_autonomous_research import _mandatory_selection_bundle

    clock = Clock()
    snapshot = [_mandatory_selection_bundle()]
    with Database.open(tmp_path / "qualification-retry.sqlite3") as db:
        subject = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(subject)
        subject.physical_canary_scope = (directive.canary_id, directive.approved_head)
        subject.multi_universe_runtime_authority = SimpleNamespace(transition_phase="ACTIVE")
        subject.monotonic = clock.monotonic
        subject._builder = lambda: SimpleNamespace(build=lambda **kwargs: snapshot[0])
        yield subject, directive, snapshot, clock


@pytest.mark.parametrize("failure_code, reason, prefix", [
    ("ECONOMIC_ACCOUNTABILITY_INVALID", "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED", ""),
    ("CONTINUITY_OUTPUT_INVALID", "ECONOMIC_FEEDBACK_ADAPTATION_ARTIFACT_NOT_VERIFIED",
     "CONTINUITY_PLAN_REQUIRED; "),
])
@pytest.mark.parametrize("change", ["elapsed", "target_family", "other_sleeve", "position", "open_order"])
def test_scoped_paper_terminates_unchanged_failure_or_continues_when_state_changes(
    monkeypatch, scoped_paper_retry, failure_code, reason, prefix, change,
):
    subject, directive, snapshot, clock = scoped_paper_retry
    detail = prefix + reason
    calls = []

    def run_cycle(bundle, *, provider, **kwargs):
        calls.append(bundle.physical_canary_directive)
        if not bundle.physical_canary_directive["management_only"]:
            provider.last_failure_code = failure_code
            provider.last_failure_detail = detail
            raise ProviderOutputContractError(detail)
        decision = "CLOSE_POSITION" if bundle.positions_snapshot else "CANCEL_ORDER"
        return {"outcome": {"accepted": True, "validation": "PASS", "decision": decision}}

    monkeypatch.setattr(service_module, "run_autonomous_cycle", run_cycle)

    def cycle():
        return subject._run_cycle_with_lifecycle("QUALIFICATION")

    for _ in range(2):
        with pytest.raises(RecoverableProviderInvocationError, match=reason):
            cycle()
    if change == "elapsed":
        clock.value += 2 * service_module.PROVIDER_COOLDOWN_SECONDS
        snapshot[0] = snapshot[0].model_copy(update={"decision_cycle_id": "fresh-cycle-same-eligibility"})
        blocked = cycle()
        assert len(calls) == 2
        assert blocked["status"] == "PAPER_ENTRY_RETRY_BLOCKED"
        assert blocked["model_invoked"] is False
        assert blocked["blocking_reason_code"] == reason
        assert blocked["retry_after_seconds"] is None
        projection = subject.physical_canary_store.projection(directive.canary_id)
        assert projection.state is PhysicalCanaryState.BLOCKED
        assert subject.physical_canary_store.active() is None
        assert subject.stop_event.is_set()
        evidence = subject.physical_canary_store.latest_evidence(directive.canary_id)
        assert evidence["reason_codes"] == ["PAPER_ENTRY_RETRY_BLOCKED", reason]
        return
    if change in {"target_family", "other_sleeve"}:
        portfolio = snapshot[0].multi_sleeve_portfolio
        entries = portfolio["entry_eligibility"]
        if change == "target_family":
            sleeve = directive.capital_sleeve.value
            changed = {**entries[sleeve], "eligible_family_sha256": ["b" * 64]}
        else:
            sleeve = CapitalSleeve.CONTINUOUS_SLEEVE.value
            changed = {**entries[sleeve], "status": "BLOCK"}
        snapshot[0] = snapshot[0].model_copy(update={
            "multi_sleeve_portfolio": {**portfolio, "entry_eligibility": {**entries, sleeve: changed}},
        })
        with pytest.raises(RecoverableProviderInvocationError, match=reason):
            cycle()
    else:
        for state in (PhysicalCanaryState.ENTRY_SELECTED, PhysicalCanaryState.ISSUED_PRE_SEND,
                      PhysicalCanaryState.BROKER_BOUND):
            subject.physical_canary_store.append_transition(
                directive.canary_id, state, capital_sleeve=directive.capital_sleeve,
                evidence={"contract": {"conId": 123}, "order_ref": "test-order"},
            )
        key = "positions_snapshot" if change == "position" else "open_orders_snapshot"
        snapshot[0] = snapshot[0].model_copy(update={key: [{"contract_id": 123}]})
        expected = "CLOSE_POSITION" if change == "position" else "CANCEL_ORDER"
        assert cycle()["outcome"]["decision"] == expected
        assert calls[-1]["management_only"] is True
    assert len(calls) == 3
    assert not subject.stop_event.is_set()


def test_scoped_paper_run_forever_exits_after_persisting_repeated_learning_block(
    monkeypatch, scoped_paper_retry,
):
    subject, directive, _, clock = scoped_paper_retry
    calls = []
    reason = "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED"
    watchdog = FakeContinuityWatchdog()
    subject.continuity_watchdog = watchdog
    subject._current_successor_transition_phase = lambda: "ACTIVE"
    monkeypatch.setattr(FakeLedger, "positions", ())
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)

    def run_cycle(bundle, *, provider, **kwargs):
        calls.append(bundle)
        assert len(calls) <= 2
        provider.last_failure_code = "ECONOMIC_ACCOUNTABILITY_INVALID"
        provider.last_failure_detail = reason
        raise ProviderOutputContractError(reason)

    def sleep(seconds):
        assert len(clock.sleeps) < 2, "Qualification kept checking after the repeated failure"
        clock.sleep(seconds)

    monkeypatch.setattr(service_module, "run_autonomous_cycle", run_cycle)
    subject.sleep = sleep
    subject.run_forever()

    assert len(calls) == 2
    assert subject.stop_event.is_set()
    assert watchdog.started.is_set()
    assert watchdog.stops == [5.0]
    result = subject.physical_canary_store.projection(directive.canary_id)
    assert result.state is PhysicalCanaryState.BLOCKED
    evidence = subject.physical_canary_store.latest_evidence(directive.canary_id)
    assert evidence["reason_codes"] == ["PAPER_ENTRY_RETRY_BLOCKED", reason]
    assert state_event_types(subject.db).count("PHYSICAL_CANARY_BLOCKED") == 1


@pytest.mark.parametrize("first, second", [
    ("ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED", "ECONOMIC_FEEDBACK_ADAPTATION_ARTIFACT_NOT_VERIFIED"),
    ("CANARY_ADAPTATION_BEFORE_FAST_ACTIVATION_REQUIRED:REGULAR_SLEEVE",
     "CANARY_ADAPTATION_BEFORE_FAST_ACTIVATION_REQUIRED:CONTINUOUS_SLEEVE"),
])
def test_scoped_paper_does_not_merge_different_learning_failures(
    monkeypatch, scoped_paper_retry, first, second,
):
    subject, _, _, _ = scoped_paper_retry
    reasons = iter((first, second, second))

    def run_cycle(bundle, *, provider, **kwargs):
        reason = next(reasons)
        provider.last_failure_code = "ECONOMIC_ACCOUNTABILITY_INVALID"
        provider.last_failure_detail = reason
        raise ProviderOutputContractError(reason)

    monkeypatch.setattr(service_module, "run_autonomous_cycle", run_cycle)
    for reason in (first, second, second):
        with pytest.raises(RecoverableProviderInvocationError, match=reason):
            subject._run_cycle_with_lifecycle("QUALIFICATION")
    result = subject._run_cycle_with_lifecycle("QUALIFICATION")
    assert result["status"] == "PAPER_ENTRY_RETRY_BLOCKED"
    assert result["blocking_reason_code"] == second


def test_closed_regular_canary_does_not_restrict_continuous_sleeve(tmp_path):
    with Database.open(tmp_path / "physical-canary-session.sqlite3") as db:
        service = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(service)
        closed = _physical_canary_bundle().model_copy(update={
            "multi_sleeve_portfolio": {"entry_eligibility": {
                "REGULAR_SLEEVE": {"status": "BLOCK", "reason_codes": ["FAMILY_SESSION_CLOSED"]},
                "CONTINUOUS_SLEEVE": {"status": "PASS", "reason_codes": []},
            }},
        })
        visible = service._with_physical_canary_directive(closed)
        assert visible is closed
        assert visible.physical_canary_directive is None
        assert service.physical_canary_store.active().state is PhysicalCanaryState.REQUESTED

        opened = closed.model_copy(update={"multi_sleeve_portfolio": {
            "entry_eligibility": {
                "REGULAR_SLEEVE": {"status": "PASS", "reason_codes": []},
                "CONTINUOUS_SLEEVE": {"status": "PASS", "reason_codes": []},
            },
        }})
        visible = service._with_physical_canary_directive(opened)
        assert visible.physical_canary_directive["canary_id"] == directive.canary_id


@pytest.mark.parametrize(
    ("result", "expected_state"),
    [
        (
            {
                "status": "PASS",
                "outcome": {
                    "accepted": True,
                    "validation": "PASS",
                    "decision": "PROPOSE_TRADE",
                    "proposal": {"capital_sleeve": "REGULAR_SLEEVE"},
                    "reason_codes": [],
                },
            },
            PhysicalCanaryState.ENTRY_SELECTED,
        ),
        (
            {
                "status": "PASS",
                "outcome": {
                    "accepted": True,
                    "validation": "PASS",
                    "decision": "NO_TRADE",
                    "reason_codes": ["NO_LIQUID_FEASIBLE_CONTRACT"],
                },
            },
            PhysicalCanaryState.MODEL_DECLINED,
        ),
        (
            {
                "status": "EXECUTION_BLOCKED",
                "reason_codes": ["BROKER_WHAT_IF_FAILED"],
                "outcome": {
                    "accepted": False,
                    "validation": "BLOCK",
                    "decision": "PROPOSE_TRADE",
                },
            },
            PhysicalCanaryState.BLOCKED,
        ),
    ],
)
def test_physical_canary_terminal_model_result_is_durable(
    tmp_path, result, expected_state
):
    with Database.open(tmp_path / f"physical-canary-{expected_state.value}.sqlite3") as db:
        service = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(service)
        bundle = service._with_physical_canary_directive(
            _physical_canary_bundle()
        )

        service._record_physical_canary_terminal_result(result, bundle=bundle)

        projection = service.physical_canary_store.projection(directive.canary_id)

    assert projection is not None
    assert projection.state is expected_state


def test_physical_canary_waiting_for_session_open_remains_requested(tmp_path):
    with Database.open(tmp_path / "physical-canary-waiting.sqlite3") as db:
        service = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(service)
        bundle = service._with_physical_canary_directive(_physical_canary_bundle())
        result = {
            "status": "PASS",
            "outcome": {
                "accepted": True,
                "validation": "PASS",
                "decision": "NO_TRADE",
                "reason_codes": ["PHYSICAL_CANARY_WAITING_FOR_SESSION_OPEN"],
            },
        }

        service._record_physical_canary_terminal_result(result, bundle=bundle)
        projection = service.physical_canary_store.projection(directive.canary_id)

    assert projection is not None
    assert projection.state is PhysicalCanaryState.REQUESTED


def test_physical_canary_ignores_result_from_bundle_without_directive(tmp_path):
    with Database.open(tmp_path / "physical-canary-request-race.sqlite3") as db:
        service = _authorized_production_topology(db)
        directive = _request_regular_physical_canary(service)
        result = {
            "status": "PASS",
            "outcome": {
                "accepted": True,
                "validation": "PASS",
                "decision": "NO_TRADE",
                "reason_codes": [],
            },
        }

        service._record_physical_canary_terminal_result(
            result, bundle=_physical_canary_bundle()
        )

        projection = service.physical_canary_store.projection(
            directive.canary_id
        )

    assert projection is not None
    assert projection.state is PhysicalCanaryState.REQUESTED


@pytest.mark.parametrize(
    ("phase", "expected_method", "decision"),
    [
        ("SUPERVISION_BOUND", "discover", "CANDIDATE_READY"),
        ("CANARY_EXCLUSIVE", "execute", "CANARY_EXECUTED"),
    ],
)
def test_supervision_canary_phases_route_to_dedicated_orchestrator(
    tmp_path, phase, expected_method, decision
):
    calls = []

    class Pilot:
        def discover(self, bundle):
            calls.append(("discover", bundle))
            return {"status": "PASS", "decision": decision, "reason_codes": []}

        def execute(self, bundle):
            calls.append(("execute", bundle))
            return {"status": "PASS", "decision": decision, "reason_codes": []}

    class Bundle:
        experiment_clock = {"not_started": False, "expired": False}
        reconciliation_receipt = {"status": "PASS"}
        kill_switch_state = "KILL_SWITCH_CLEAR"

        def model_dump(self, mode="json"):
            return {"decision_cycle_id": "canary-cycle"}

    with Database.open(tmp_path / f"{phase}.sqlite3") as db:
        service = _authorized_production_topology(db)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase=phase
        )
        service.canary_pilot_orchestrator = Pilot()
        service._builder = lambda: SimpleNamespace(build=lambda trigger: Bundle())

        result = service._run_cycle("SCHEDULED_SCAN")

    assert calls[0][0] == expected_method
    assert result["status"] == "PASS"
    assert result["outcome"]["decision"] == decision


def test_supervision_routes_open_regular_session_to_day1_while_canary_waits(
    tmp_path, monkeypatch
):
    calls = []

    class Pilot:
        def discover(self, bundle):
            raise AssertionError("canary discovery must yield to an open Day1 session")

        def execute(self, bundle):
            raise AssertionError("canary execution is not authorized in supervision")

    class Bundle:
        experiment_clock = {"not_started": False, "expired": False}
        reconciliation_receipt = {"status": "PASS"}
        kill_switch_state = "KILL_SWITCH_CLEAR"
        market_data_snapshot = {"gate_status": "PASS"}
        multi_sleeve_portfolio = {
            "entry_eligibility": {
                "REGULAR_SLEEVE": {"status": "PASS", "reason_codes": []},
                "CONTINUOUS_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["SUCCESSOR_NOT_ACTIVE"],
                },
            },
            "management_eligibility": {},
        }

        def model_dump(self, mode="json"):
            return {"decision_cycle_id": "regular-cycle"}

    def run_regular(bundle, **kwargs):
        calls.append((bundle, kwargs))
        return {
            "status": "PASS",
            "outcome": {"validation": "PASS", "decision": "NO_TRADE"},
            "execution": None,
        }

    with Database.open(tmp_path / "regular-during-supervision.sqlite3") as db:
        service = _authorized_production_topology(db)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase="SUPERVISION_BOUND",
            new_regular_entries_allowed=True,
        )
        service.canary_pilot_orchestrator = Pilot()
        service._builder = lambda: SimpleNamespace(build=lambda trigger: Bundle())
        monkeypatch.setattr(service_module, "run_autonomous_cycle", run_regular)

        result = service._run_cycle("SCHEDULED_SCAN")

    assert len(calls) == 1
    assert result["status"] == "PASS"
    assert result["outcome"]["decision"] == "NO_TRADE"


def test_canary_exclusive_routes_open_regular_session_to_day1(tmp_path, monkeypatch):
    calls = []

    class Pilot:
        def discover(self, bundle):
            raise AssertionError("canary discovery must wait for the regular session")

        def execute(self, bundle):
            raise AssertionError("canary execution must wait for the regular session")

    class Bundle:
        experiment_clock = {"not_started": False, "expired": False}
        reconciliation_receipt = {"status": "PASS"}
        kill_switch_state = "KILL_SWITCH_CLEAR"
        market_data_snapshot = {"gate_status": "PASS"}
        multi_sleeve_portfolio = {
            "entry_eligibility": {
                "REGULAR_SLEEVE": {"status": "PASS", "reason_codes": []},
                "CONTINUOUS_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["CANARY_EXCLUSIVE"],
                },
            },
            "management_eligibility": {},
        }

        def model_dump(self, mode="json"):
            return {"decision_cycle_id": "regular-canary-exclusive-cycle"}

    def run_regular(bundle, **kwargs):
        calls.append((bundle, kwargs))
        return {
            "status": "PASS",
            "outcome": {"validation": "PASS", "decision": "NO_TRADE"},
            "execution": None,
        }

    with Database.open(tmp_path / "regular-during-canary.sqlite3") as db:
        service = _authorized_production_topology(db)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase="CANARY_EXCLUSIVE",
            new_regular_entries_allowed=True,
        )
        service.canary_pilot_orchestrator = Pilot()
        service._builder = lambda: SimpleNamespace(build=lambda trigger: Bundle())
        monkeypatch.setattr(service_module, "run_autonomous_cycle", run_regular)

        result = service._run_cycle("SCHEDULED_SCAN")

    assert len(calls) == 1
    assert result["status"] == "PASS"
    assert result["outcome"]["decision"] == "NO_TRADE"


@pytest.mark.parametrize("executor", [None, DirectShapedExecutor()])
def test_paper_service_rejects_missing_or_noncoordinated_executor(tmp_path, executor):
    with Database.open(tmp_path / "executor-contract.sqlite3") as db:
        with pytest.raises(
            AutonomousServiceError, match="COORDINATED_MODEL_EXECUTOR_REQUIRED"
        ):
            AutonomousExperimentService(
                db,
                experiment_start_utc=datetime(2026, 9, 28, 13, 30, tzinfo=timezone.utc),
                execute_paper=True,
                toolbox=StubToolbox(),
                provider=StubProvider(),
                executor=executor,
            )


def test_observation_service_allows_no_executor(tmp_path):
    with Database.open(tmp_path / "observation.sqlite3") as db:
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime(2026, 9, 28, 13, 30, tzinfo=timezone.utc),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=None,
        )

    assert service.executor is None


def test_production_shaped_toolbox_supplies_authoritative_broker_time(tmp_path):
    with Database.open(tmp_path / "production-toolbox.sqlite3") as db:
        service = _authorized_production_topology(db)

        assert service._read_broker_time() == datetime(
            2026, 9, 28, 14, 43, 4, tzinfo=timezone.utc
        )
        reasons = service._fresh_execution_safety("NEW_TRADE")

    assert not any(
        reason.startswith("BROKER_TIME_UNAVAILABLE_FRESH") for reason in reasons
    )
    assert "EXPERIMENT_NOT_STARTED_FRESH" not in reasons
    assert "EXPERIMENT_EXPIRED_FRESH" not in reasons


@pytest.mark.parametrize(
    ("market_gate", "auditor_gate", "expected"),
    [
        (BlockGate("NO_MARKET"), PassGate(), "MARKET_DATA_GATE_BLOCK_FRESH"),
        (PassGate(), BlockGate("NO_AUDITOR"), "AUDITOR_GATE_BLOCK_FRESH"),
    ],
)
def test_production_shaped_toolbox_does_not_bypass_runtime_gates(
    tmp_path, market_gate, auditor_gate, expected
):
    with Database.open(tmp_path / f"{expected}.sqlite3") as db:
        with pytest.raises(AutonomousServiceError) as caught:
            _authorized_production_topology(
                db,
                market_gate=market_gate,
                auditor_gate=auditor_gate,
            )

    assert expected in getattr(caught.value, "reason_codes", ())


def test_paper_execution_requires_explicit_clock_bound_owner_authorization(tmp_path):
    start = datetime(2026, 9, 20, 13, 30, tzinfo=timezone.utc)
    with Database.open(tmp_path / "armed.sqlite3") as db:
        KillSwitchStore(db).set(
            "KILL_SWITCH_CLEAR",
            reason="test precondition",
            actor="test",
        )
        try:
            AutonomousExperimentService(
                db,
                experiment_start_utc=start,
                execute_paper=True,
                toolbox=StubToolbox(),
                provider=StubProvider(),
                executor=ArmedExecutor(),
                runtime_market_gate=PassGate(),
                runtime_auditor_gate=PassGate(),
                broker_now=lambda: datetime(2026, 9, 21, 13, 30, tzinfo=timezone.utc),
            )
        except AutonomousServiceError as exc:
            assert "explicit owner authorization" in str(exc)
        else:
            raise AssertionError("armed service accepted missing owner authorization")

        clock = ExperimentClockStore(db).load()
        assert clock is not None
        OwnerAuthorizationStore(db).set(
            "AUTHORIZED",
            clock_event_sha256=clock.event_sha256,
            reason="owner authorized test",
            actor="owner",
        )
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=start,
            execute_paper=True,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=ArmedExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
            broker_now=lambda: datetime(2026, 9, 21, 13, 30, tzinfo=timezone.utc),
        )
        assert service.execute_paper is True


def test_fresh_safety_fails_closed_when_broker_time_unavailable(tmp_path):
    start = datetime(2026, 9, 20, 13, 30, tzinfo=timezone.utc)
    with Database.open(tmp_path / "broker-time.sqlite3") as db:
        subject = AutonomousExperimentService(
            db,
            experiment_start_utc=start,
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
            broker_now=lambda: (_ for _ in ()).throw(RuntimeError("clock unavailable")),
        )
        reasons = subject._fresh_execution_safety("NEW_TRADE")
        assert any(
            reason.startswith("BROKER_TIME_UNAVAILABLE_FRESH") for reason in reasons
        )
        assert "EXPERIMENT_NOT_STARTED_FRESH" in reasons
        assert "EXPERIMENT_EXPIRED_FRESH" in reasons


def test_default_runtime_auditor_uses_broker_time_authority(tmp_path):
    fixed = datetime(2026, 9, 21, 13, 30, tzinfo=timezone.utc)
    start = datetime(2026, 9, 20, 13, 30, tzinfo=timezone.utc)
    with Database.open(tmp_path / "broker-auditor-time.sqlite3") as db:
        subject = AutonomousExperimentService(
            db,
            experiment_start_utc=start,
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            broker_now=lambda: fixed,
        )
        assert subject.runtime_auditor_gate.now_utc() == fixed


class FailingProvider:
    last_failure_code = "RETURN_CODE_1"
    last_failure_detail = "schema path: semantic validation failed"


def test_exhausted_economic_accountability_repair_is_recoverable():
    message = (
        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:REGULAR_SLEEVE:"
        "bundle.multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE"
    )

    assert _is_recoverable_provider_failure(
        ProviderOutputContractError(message), "ECONOMIC_ACCOUNTABILITY_INVALID", message
    ) is True
    assert _is_recoverable_provider_failure(
        sqlite3.DatabaseError("structural persistence failure"),
        "ECONOMIC_ACCOUNTABILITY_INVALID",
        message,
    ) is False


def test_unrelated_runtime_error_with_matching_contract_metadata_is_fatal():
    detail = "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH; ECONOMIC_ACCOUNTABILITY_REQUIRED"

    assert _is_recoverable_provider_failure(
        RuntimeError(detail), "CONTINUITY_OUTPUT_INVALID", detail,
    ) is False
    assert _is_recoverable_provider_failure(
        ProviderOutputContractError(detail), "CONTINUITY_OUTPUT_INVALID", "different detail",
    ) is False


class _ReadyBundle:
    experiment_clock = {"not_started": False, "expired": False}
    reconciliation_receipt = {"status": "PASS"}
    kill_switch_state = "KILL_SWITCH_CLEAR"
    market_data_snapshot = {"gate_status": "PASS"}

    def model_dump(self, mode=None):
        return {
            "experiment_clock": self.experiment_clock,
            "reconciliation_receipt": self.reconciliation_receipt,
            "kill_switch_state": self.kill_switch_state,
            "market_data_snapshot": self.market_data_snapshot,
        }


class _ReadyBuilder:
    def build(self, trigger):
        return _ReadyBundle()


class _ContinuousReadyBundle(_ReadyBundle):
    utc_timestamp = "2026-10-24T21:37:00Z"
    open_orders_snapshot = (
        {
            "orderId": 964,
            "permId": 1166274319,
            "clientId": 19761,
            "orderRef": "codex-ibkr-paper-30d-p-6ea0925b6b3a",
            "conId": 766137558,
            "symbol": "SOL",
            "action": "SELL",
            "totalQuantity": "4.5",
            "status": "PendingCancel",
            "filled": "0",
            "remaining": "4.5",
        },
    )
    positions_snapshot = (
        {"conId": 766137558, "symbol": "SOL", "position": "4.5"},
    )
    benchmark_state = {}
    market_data_snapshot = {
        "gate_status": "BLOCK",
        "reason_codes": ["REGULAR_MARKET_CLOSED"],
    }
    multi_sleeve_portfolio = {
        "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
        "entry_eligibility": {
            "REGULAR_SLEEVE": {"status": "BLOCK"},
            "CONTINUOUS_SLEEVE": {
                "status": "PASS",
                "eligible_family_sha256": ["f" * 64],
            },
        },
        "management_eligibility": {},
    }
    multi_sleeve_v4_active = True

    def model_dump(self, mode=None):
        return {
            **super().model_dump(mode=mode),
            "multi_sleeve_portfolio": self.multi_sleeve_portfolio,
            "benchmark_state": self.benchmark_state,
        }

    def model_copy(self, *, update):
        copied = _ContinuousReadyBundle()
        copied.benchmark_state = update["benchmark_state"]
        return copied


class _ContinuousReadyBuilder:
    def build(self, trigger):
        return _ContinuousReadyBundle()


def test_regular_market_gate_block_does_not_hide_eligible_continuous_family(
    tmp_path, monkeypatch
) -> None:
    observed = []
    cycle_bundles = []

    class ExactSolQuarantine:
        def observe(self, **kwargs):
            observed.append(kwargs)
            return SimpleNamespace(status="ACTIVE", reason_codes=(), artifact_sha256="a" * 64)

        def load(self):
            return {
                "schema": "CONTRACT_ORDER_QUARANTINE_V1",
                "state": "ACTIVE",
                "artifact_sha256": "a" * 64,
                "order": {
                    "con_id": 766137558,
                    "order_ref": "codex-ibkr-paper-30d-p-6ea0925b6b3a",
                    "status": "PendingCancel",
                },
            }

    with Database.open(tmp_path / "continuous-open.sqlite3") as db:
        subject = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
            contract_order_quarantine_store=ExactSolQuarantine(),
        )
        monkeypatch.setattr(subject, "_builder", lambda: _ContinuousReadyBuilder())

        def run_cycle(bundle, *args, **kwargs):
            cycle_bundles.append(bundle)
            return {
                "status": "PASS",
                "outcome": {"validation": "PASS", "decision": "NO_TRADE"},
            }

        monkeypatch.setattr(
            service_module,
            "run_autonomous_cycle",
            run_cycle,
        )

        result = subject._run_cycle("SCHEDULED_SCAN")

    assert result["status"] == "PASS"
    assert result.get("gate") not in {
        "CONTRACT_ORDER_QUARANTINE",
        "MARKET_DATA_GATE_BLOCK",
    }
    assert len(observed) == 1
    assert len(cycle_bundles) == 1
    context = cycle_bundles[0].benchmark_state["contract_order_quarantine"]
    assert context["scope"] == "EXACT_CONTRACT_AND_ORDER_ONLY"
    assert context["quarantined_contract_id"] == 766137558
    assert context["global_entry_block"] is False


def test_provider_failure_is_observed_without_claiming_policy_attribution(
    tmp_path, monkeypatch
):
    with Database.open(tmp_path / "provider-failure.sqlite3") as db:
        subject = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=FailingProvider(),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
        )
        monkeypatch.setattr(subject, "_builder", lambda: _ReadyBuilder())

        def fail_cycle(*args, **kwargs):
            subject.provider.last_failure_code = "RETURN_CODE_1"
            subject.provider.last_failure_detail = (
                "schema path: semantic validation failed"
            )
            raise RuntimeError("AUTONOMOUS_CODEX_PROVIDER_FAILED")

        monkeypatch.setattr(service_module, "run_autonomous_cycle", fail_cycle)

        with pytest.raises(
            service_module.RecoverableProviderInvocationError,
            match="AUTONOMOUS_CODEX_PROVIDER_FAILED",
        ):
            subject._run_cycle("SCHEDULED_SCAN")

        row = db.execute(
            "SELECT payload_json FROM alerts WHERE event_type='AUTONOMOUS_PROVIDER_FAILURE_OBSERVATION'"
        ).fetchone()
        assert row is not None
        assert '"provider_failure_code":"RETURN_CODE_1"' in row[0]
        assert (
            '"provider_failure_detail":"schema path: semantic validation failed"'
            in row[0]
        )
        assert '"provider_policy_attribution":"UNDETERMINED"' in row[0]


def test_fresh_provider_code_cannot_reclassify_structural_persistence_error(
    tmp_path, monkeypatch
):
    with Database.open(tmp_path / "provider-then-database-error.sqlite3") as db:
        subject = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=FailingProvider(),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
        )
        monkeypatch.setattr(subject, "_builder", lambda: _ReadyBuilder())

        def fail_after_provider_signal(*args, **kwargs):
            subject.provider.last_failure_code = "RETURN_CODE_1"
            raise sqlite3.DatabaseError("structural persistence failure")

        monkeypatch.setattr(
            service_module,
            "run_autonomous_cycle",
            fail_after_provider_signal,
        )

        with pytest.raises(
            sqlite3.DatabaseError,
            match="structural persistence failure",
        ):
            subject._run_cycle("SCHEDULED_SCAN")


def test_execution_block_is_not_reported_as_pass(tmp_path, monkeypatch):
    with Database.open(tmp_path / "execution-block.sqlite3") as db:
        subject = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
        )
        monkeypatch.setattr(subject, "_builder", lambda: _ReadyBuilder())
        monkeypatch.setattr(
            service_module,
            "run_autonomous_cycle",
            lambda *args, **kwargs: {
                "outcome": {
                    "validation": "PASS",
                    "decision": "MODIFY_ORDER",
                },
                "execution": {
                    "success": False,
                    "status": "BLOCKED",
                    "reason_codes": ["OPEN_ORDER_CONTRACT_IDENTITY_MISMATCH"],
                    "order": {},
                },
            },
        )

        result = subject._run_cycle_with_lifecycle("SCHEDULED_SCAN")
        completed = latest_state_event(db, "AUTONOMOUS_CYCLE_COMPLETED")

    assert result["status"] == "EXECUTION_BLOCKED"
    assert result["gate"] == "EXECUTION"
    assert result["reason_codes"] == ["OPEN_ORDER_CONTRACT_IDENTITY_MISMATCH"]
    assert completed["status"] == "EXECUTION_BLOCKED"
    assert completed["gate"] == "EXECUTION"
    assert completed["gate_status"] == "BLOCK"
    assert completed["reason_codes"] == ["OPEN_ORDER_CONTRACT_IDENTITY_MISMATCH"]


def test_service_passes_provider_lifecycle_and_bound_broker_time_to_runtime(
    tmp_path, monkeypatch
):
    captured = {}
    provider_lifecycle = object()
    with Database.open(tmp_path / "provider-lifecycle.sqlite3") as db:
        subject = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
            broker_now=lambda: datetime(2026, 10, 1, 14, tzinfo=timezone.utc),
            provider_lifecycle=provider_lifecycle,
            provider_account_identity_sha256="a" * 64,
        )
        monkeypatch.setattr(subject, "_builder", lambda: _ReadyBuilder())

        def record(*args, **kwargs):
            captured.update(kwargs)
            return {
                "status": "PASS",
                "outcome": {"validation": "PASS", "decision": "NO_TRADE"},
                "execution": None,
            }

        monkeypatch.setattr(service_module, "run_autonomous_cycle", record)
        subject._run_cycle("SCHEDULED_SCAN")

    evidence = captured["broker_time_reader"]()
    assert captured["provider_lifecycle"] is provider_lifecycle
    assert evidence.authenticated is True
    assert evidence.account_identity_sha256 == "a" * 64


def state_event_types(db):
    return [
        str(row[0])
        for row in db.execute(
            "SELECT event_type FROM state_events ORDER BY sequence"
        ).fetchall()
    ]


def latest_state_event(db, event_type):
    row = db.execute(
        "SELECT payload_json FROM state_events WHERE event_type=? "
        "ORDER BY sequence DESC LIMIT 1",
        (event_type,),
    ).fetchone()
    assert row is not None
    return json.loads(str(row[0]))


def test_gate_block_completion_is_observable_and_alert_is_transition_deduplicated(
    tmp_path,
):
    clock = Clock()
    block_a = {
        "status": "STATE_GATE_BLOCK",
        "gate": "AUDITOR",
        "auditor": {
            "gate_status": "BLOCK",
            "reason_codes": ["PAPER_IDENTITY_RECEIPT_MISMATCH"],
        },
    }
    block_b = {
        "status": "STATE_GATE_BLOCK",
        "gate": "AUDITOR",
        "auditor": {
            "gate_status": "BLOCK",
            "reason_codes": ["PAPER_ENVIRONMENT_MISMATCH"],
        },
    }
    passed = {
        "status": "PASS",
        "outcome": {"decision": "NO_TRADE"},
        "auditor_gate": {"gate_status": "PASS", "reason_codes": []},
    }
    with Database.open(tmp_path / "gate-observability.sqlite3") as db:
        service = make_service(
            db,
            clock,
            stop_after=10,
            results=[block_a, block_a, block_b, passed, block_b],
        )

        for _ in range(5):
            service._run_cycle_with_lifecycle("SCHEDULED_SCAN")

        completions = [
            json.loads(str(row[0]))
            for row in db.execute(
                "SELECT payload_json FROM state_events "
                "WHERE event_type='AUTONOMOUS_CYCLE_COMPLETED' ORDER BY sequence"
            ).fetchall()
        ]
        alerts = [
            json.loads(str(row[0]))
            for row in db.execute(
                "SELECT payload_json FROM alerts "
                "WHERE event_type='RECOVERY_GATE_FAILURE' ORDER BY created_at_utc"
            ).fetchall()
        ]

    assert completions[0]["gate"] == "AUDITOR"
    assert completions[0]["gate_status"] == "BLOCK"
    assert completions[0]["reason_codes"] == ["PAPER_IDENTITY_RECEIPT_MISMATCH"]
    assert completions[3]["gate_status"] == "PASS"
    assert completions[3]["reason_codes"] == []
    assert len(alerts) == 3
    assert [item["reason_codes"] for item in alerts] == [
        ["PAPER_IDENTITY_RECEIPT_MISMATCH"],
        ["PAPER_ENVIRONMENT_MISMATCH"],
        ["PAPER_ENVIRONMENT_MISMATCH"],
    ]


def test_run_forever_records_first_operational_cycle_lifecycle(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    result = {
        "status": "PASS",
        "outcome": {"decision": "NO_TRADE"},
        "request": {"decision_cycle_id": "cycle-1"},
        "execution": None,
    }
    with Database.open(tmp_path / "lifecycle.sqlite3") as db:
        service = make_service(db, clock, stop_after=1, results=[result])
        service.launch_attempt_id = "11111111-1111-4111-8111-111111111111"

        service.run_forever()

        event_types = state_event_types(db)
        running = latest_state_event(db, "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING")
    assert "AUTONOMOUS_SERVICE_STARTED" in event_types
    assert "AUTONOMOUS_CYCLE_STARTED" in event_types
    assert "AUTONOMOUS_CYCLE_COMPLETED" in event_types
    assert running["decision"] == "NO_TRADE"
    assert running["decision_cycle_id"] == "cycle-1"
    assert running["launch_attempt_id"] == service.launch_attempt_id


def test_successor_service_events_bind_exact_epoch_definition_and_clock(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "successor-service.sqlite3"
    receipt_path = tmp_path / "owner-successor-v2.json"
    definition, receipt = build_authorized_successor(db_path, receipt_path)
    collected_at = SUCCESSOR_START + timedelta(seconds=1)
    evidence = BrokerTransitionEvidence(
        account_identity_sha256=ACCOUNT_HASH,
        collected_at_utc=collected_at,
        observation=BrokerTimeObservation(
            server_time_utc=SUCCESSOR_START,
            observed_at_utc=collected_at,
            authenticated=True,
            paper_session=True,
        ),
        positions_count=0,
        open_orders_count=0,
        broker_write_count=0,
    )
    result_payload = {
        "status": "PASS",
        "outcome": {"decision": "NO_TRADE"},
        "request": {"decision_cycle_id": "cycle-successor"},
        "execution": None,
    }
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)

    with Database.open(db_path) as db:
        transition = commit_successor_transition(
            db=db,
            launch_attempt_id="launch-successor-service",
            target_successor_epoch_id=str(definition["epoch_id"]),
            target_successor_definition_sha256=str(definition["definition_sha256"]),
            expected_account_identity_sha256=ACCOUNT_HASH,
            expected_owner_sid=OWNER_SID,
            owner_authorization_receipt=receipt,
            execution_lock_verifier=lambda: True,
            broker_evidence_collector=lambda: evidence,
            now_utc=lambda: SUCCESSOR_START + timedelta(seconds=2),
        )
        successor_clock = clock_for_epoch(db, str(definition["epoch_id"]))
        service = RecordingService(
            db,
            experiment_start_utc=successor_clock.start_utc,
            experiment_clock=successor_clock,
            successor_owner_authorization_receipt=receipt,
            successor_owner_sid=OWNER_SID,
            allocation=Decimal("500.00"),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            stop_after=1,
            results=[result_payload],
        )
        service.launch_attempt_id = "launch-successor-service"

        builder = service._builder()
        assert builder.experiment_clock.event_sha256 == transition.clock_event_sha256
        assert builder.experiment_clock.epoch_id == definition["epoch_id"]

        service.run_forever()

        started = latest_state_event(db, "AUTONOMOUS_SERVICE_STARTED")
        running = latest_state_event(db, "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING")

    expected = {
        "epoch_id": definition["epoch_id"],
        "definition_sha256": definition["definition_sha256"],
        "clock_event_sha256": transition.clock_event_sha256,
    }
    assert {key: started[key] for key in expected} == expected
    assert {key: running[key] for key in expected} == expected


@pytest.mark.parametrize("status", ["UNKNOWN", "PARTIAL", "RECOVERING", "BLOCK"])
def test_nonoperational_status_never_declares_running(tmp_path, monkeypatch, status):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    result = {
        "status": status,
        "outcome": {"decision": "NO_TRADE"},
        "request": {"decision_cycle_id": "cycle-1"},
        "execution": None,
    }
    with Database.open(tmp_path / f"nonoperational-{status}.sqlite3") as db:
        service = make_service(db, clock, stop_after=1, results=[result])
        service.run_forever()
        assert "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING" not in state_event_types(db)


def test_cycle_exception_records_sanitized_failure_and_reraises(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "failed-cycle.sqlite3") as db:
        service = make_service(db, clock, stop_after=2)
        service._run_cycle = Mock(side_effect=RuntimeError("secret-token-value"))
        service.sleep = lambda _: service.stop()

        with pytest.raises(RuntimeError, match="secret-token-value"):
            service.run_forever()

        failure = latest_state_event(db, "AUTONOMOUS_CYCLE_FAILED")
        assert failure["error_type"] == "RuntimeError"
        assert "secret-token-value" not in json.dumps(failure)
        assert "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING" not in state_event_types(db)


def test_provider_failure_is_retried_without_terminating_service(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "provider-retry.sqlite3") as db:
        service = make_service(db, clock, stop_after=2)
        service.provider = FailingProvider()
        calls = []

        def cycle(_trigger, *, allow_execution=None):
            calls.append(allow_execution)
            if len(calls) == 1:
                raise service_module.RecoverableProviderInvocationError(
                    "AUTONOMOUS_CODEX_PROVIDER_FAILED"
                )
            service.stop()
            return {
                "status": "PASS",
                "outcome": {"decision": "NO_TRADE"},
                "request": {"decision_cycle_id": "cycle-recovered"},
                "execution": None,
            }

        service._run_cycle = cycle

        service.run_forever()

        assert calls == [None, None]
        assert clock.sleeps == [60.0]
        assert "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING" in state_event_types(db)


def test_provider_timeout_is_retried_without_terminating_service(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "provider-timeout-retry.sqlite3") as db:
        service = make_service(db, clock, stop_after=2)
        calls = []

        def cycle(_trigger, *, allow_execution=None):
            calls.append(allow_execution)
            if len(calls) == 1:
                raise TimeoutError("autonomous research invocation timed out")
            service.stop()
            return {
                "status": "PASS",
                "outcome": {"decision": "NO_TRADE"},
                "request": {"decision_cycle_id": "cycle-timeout-recovered"},
                "execution": None,
            }

        service._run_cycle = cycle

        service.run_forever()

        alerts = [
            json.loads(str(row[0]))
            for row in db.execute(
                "SELECT payload_json FROM alerts "
                "WHERE event_type='RECOVERABLE_RUNTIME_ERROR'"
            ).fetchall()
        ]

        assert calls == [None, None]
        assert clock.sleeps == [60.0]
        assert alerts[-1]["error_type"] == "TimeoutError"
        assert "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING" in state_event_types(db)


def test_transient_broker_state_failure_is_retried_without_terminating_service(
    tmp_path, monkeypatch
):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "broker-state-retry.sqlite3") as db:
        service = make_service(db, clock, stop_after=2)
        calls = []

        def cycle(_trigger, *, allow_execution=None):
            calls.append(allow_execution)
            if len(calls) == 1:
                raise service_module.TransientBrokerStateBuildError(
                    "POSITIONS_FAILED:TimeoutError:tool_failed"
                )
            service.stop()
            return {
                "status": "PASS",
                "outcome": {"decision": "NO_TRADE"},
                "request": {"decision_cycle_id": "cycle-broker-recovered"},
                "execution": None,
            }

        service._run_cycle = cycle

        service.run_forever()

        alerts = [
            json.loads(str(row[0]))
            for row in db.execute(
                "SELECT payload_json FROM alerts "
                "WHERE event_type='RECOVERABLE_RUNTIME_ERROR'"
            ).fetchall()
        ]
        event_types = state_event_types(db)

    assert calls == [None, None]
    assert clock.sleeps == [60.0]
    assert alerts[-1]["error_type"] == "TransientBrokerStateBuildError"
    assert "AUTONOMOUS_PAPER_EXPERIMENT_RUNNING" in event_types


def test_non_transient_state_build_failure_still_terminates_service(
    tmp_path, monkeypatch
):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "broker-state-fatal.sqlite3") as db:
        service = make_service(db, clock, stop_after=2)
        service._run_cycle = Mock(
            side_effect=AutonomousStateBuildError("SUCCESSOR_CLOCK_BINDING_MISMATCH")
        )

        with pytest.raises(
            AutonomousStateBuildError,
            match="SUCCESSOR_CLOCK_BINDING_MISMATCH",
        ):
            service.run_forever()


def test_stale_provider_failure_code_cannot_make_structural_error_recoverable(
    tmp_path, monkeypatch
):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "stale-provider-code.sqlite3") as db:
        service = make_service(db, clock, stop_after=2)
        service.provider = FailingProvider()
        service._run_cycle = Mock(
            side_effect=AutonomousStateBuildError("SUCCESSOR_CLOCK_BINDING_MISMATCH")
        )
        service.sleep = Mock(side_effect=AssertionError("unexpected retry"))

        with pytest.raises(
            AutonomousStateBuildError,
            match="SUCCESSOR_CLOCK_BINDING_MISMATCH",
        ):
            service.run_forever()

    service.sleep.assert_not_called()


def test_transient_failure_does_not_hide_alert_persistence_error(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "alert-persistence.sqlite3") as db:
        service = make_service(db, clock, stop_after=2)
        service._run_cycle = Mock(
            side_effect=service_module.TransientBrokerStateBuildError(
                "POSITIONS_FAILED:TimeoutError:tool_failed"
            )
        )

        def fail_alert(*_args, **_kwargs):
            raise sqlite3.DatabaseError("alert write failed")

        monkeypatch.setattr(service_module, "_append_alert", fail_alert)

        with pytest.raises(sqlite3.DatabaseError, match="alert write failed"):
            service.run_forever()

    assert clock.sleeps == []


def test_model_substitution_fails_first_cycle_before_executor(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()

    class ExecutorTripwire:
        def __init__(self):
            self.calls = []

        def execute(self, *args, **kwargs):
            self.calls.append("execute")
            raise AssertionError("executor reached")

        def execute_position_action(self, *args, **kwargs):
            self.calls.append("execute_position_action")
            raise AssertionError("executor reached")

        def execute_open_order_action(self, *args, **kwargs):
            self.calls.append("execute_open_order_action")
            raise AssertionError("executor reached")

    executor = ExecutorTripwire()
    with Database.open(tmp_path / "model-substitution.sqlite3") as db:
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=executor,
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
            sleep=clock.sleep,
            monotonic=clock.monotonic,
        )
        monkeypatch.setattr(service, "_builder", lambda: _ReadyBuilder())

        def reject_substitution(*args, **kwargs):
            raise ValueError("MODEL_ATTESTATION_MISMATCH:secret-model-value")

        monkeypatch.setattr(service_module, "run_autonomous_cycle", reject_substitution)

        with pytest.raises(ValueError, match="MODEL_ATTESTATION_MISMATCH"):
            service.run_forever()

        failure = latest_state_event(db, "AUTONOMOUS_CYCLE_FAILED")
        assert failure["error_type"] == "ValueError"
        assert "secret-model-value" not in json.dumps(failure)
        assert executor.calls == []


# ---------------------------------------------------------------------------
# Post-market orchestration (2026-10-02 remediation)
# ---------------------------------------------------------------------------

_REGULAR_DAY_LIQUID_HOURS = "20261002:0930-20261002:1600"
_CLOSED_DAY_LIQUID_HOURS = "20261004:CLOSED"


def test_service_uses_family_sessions_without_idling_an_open_extended_market():
    service = object.__new__(AutonomousExperimentService)
    service.session_evidence_reader = lambda: {
        "broker_time_utc": "2026-10-09T20:05:00Z",
        "family_sessions": {
            "regular": {"authenticated": True, "session": "CLOSED"},
            "extended": {"authenticated": True, "session": "REGULAR"},
        },
        "open_orders": [],
        "continuity_deadlines": [],
    }
    service.broker_now = Mock(side_effect=AssertionError("unexpected broker read"))

    decision = service._session_orchestration_decision(False)

    assert decision is not None
    assert decision.should_run_cycle is True
    service.broker_now.assert_not_called()


def test_successor_service_never_invokes_legacy_three_window_collector():
    source = inspect.getsource(AutonomousExperimentService)
    assert "market_observation_collector" not in source
    assert "FORCE_FRESH" not in source


def test_v4_service_can_arm_with_legacy_regular_market_gate_closed(
    tmp_path, monkeypatch
):
    gate_calls = []

    class ClosedRegularGate:
        def evaluate(self, *_args, **_kwargs):
            gate_calls.append("evaluate")
            raise AssertionError("legacy regular market gate must not run for V4 arm")

    class ArmedExecutor:
        armed = True
        is_coordinated_model_executor = True

    authority = SimpleNamespace(
        schema="MULTI_UNIVERSE_RUNTIME_AUTHORITY_V1",
        transition_phase="SUPERVISION_BOUND",
        entry_authority_mode="FROZEN",
        writer_start_allowed=True,
        management_actions_allowed=True,
        new_regular_entries_allowed=False,
        new_continuous_entries_allowed=False,
        legacy_predecessor_allowed=False,
    )
    monkeypatch.setattr(
        AutonomousExperimentService,
        "_owner_authorization_is_current",
        lambda self: True,
    )
    with Database.open(tmp_path / "v4-supervision.sqlite3") as db:
        KillSwitchStore(db).set(
            "KILL_SWITCH_CLEAR", reason="test successor supervision startup"
        )
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            execute_paper=True,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=ArmedExecutor(),
            runtime_market_gate=ClosedRegularGate(),
            runtime_auditor_gate=PassGate(),
            broker_now=lambda: datetime.now(timezone.utc),
            multi_universe_runtime_authority=authority,
        )

    assert service.multi_universe_runtime_authority is authority
    assert gate_calls == []


class _IdleStoppingClock(Clock):
    """Stops the service after a bounded number of idle sleeps."""

    def __init__(self, stop_after_sleeps=4):
        super().__init__()
        self.service = None
        self.stop_after_sleeps = stop_after_sleeps

    def sleep(self, seconds):
        super().sleep(seconds)
        if self.service is not None and len(self.sleeps) >= self.stop_after_sleeps:
            self.service.stop()


def _idle_events(db):
    return [
        row[0]
        for row in db.execute(
            "SELECT event_type FROM state_events WHERE event_type=?",
            ("MARKET_CLOSED_IDLE",),
        ).fetchall()
    ]


def test_successor_committed_waits_without_building_v4_cycles(tmp_path, monkeypatch):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = _IdleStoppingClock(stop_after_sleeps=3)
    with Database.open(tmp_path / "successor-committed.sqlite3") as db:
        service = make_service(db, clock)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase="SUCCESSOR_COMMITTED"
        )
        service._current_successor_transition_phase = lambda: "SUCCESSOR_COMMITTED"
        clock.service = service

        service.run_forever()

        pending_events = db.execute(
            "SELECT COUNT(*) FROM state_events WHERE event_type=?",
            ("SUCCESSOR_SUPERVISION_PENDING",),
        ).fetchone()[0]

    assert service.triggers == []
    assert len(clock.sleeps) == 3
    assert pending_events == 1


def test_successor_service_exits_cleanly_when_transition_phase_advances(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "successor-phase-advance.sqlite3") as db:
        service = make_service(db, clock)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase="SUCCESSOR_COMMITTED"
        )
        service._current_successor_transition_phase = lambda: "SUPERVISION_BOUND"

        service.run_forever()

        restart_events = db.execute(
            "SELECT COUNT(*) FROM state_events WHERE event_type=?",
            ("SUCCESSOR_PHASE_RESTART_REQUIRED",),
        ).fetchone()[0]

    assert service.triggers == []
    assert clock.sleeps == []
    assert restart_events == 1


def _closed_session_service(db, clock, *, positions=(), open_orders=False):
    service = RecordingService(
        db,
        experiment_start_utc=datetime.now(timezone.utc),
        allocation=Decimal("500.00"),
        scan_interval_seconds=300,
        position_interval_seconds=60,
        execute_paper=False,
        toolbox=StubToolbox(),
        provider=StubProvider(),
        executor=StubExecutor(),
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        stop_after=2,
        broker_now=lambda: datetime(2026, 10, 2, 21, 0, tzinfo=timezone.utc),
        session_evidence_reader=lambda: {
            "liquid_hours": _REGULAR_DAY_LIQUID_HOURS,
            "timezone_id": "US/Eastern",
            "has_open_orders": open_orders,
        },
    )
    clock.service = service
    return service


def _quarantined_sol_order():
    return {
        "orderId": 964,
        "permId": 1166274319,
        "clientId": 19761,
        "orderRef": "codex-ibkr-paper-30d-p-6ea0925b6b3a",
        "contract": {"conId": 766137558, "symbol": "SOL"},
        "action": "SELL",
        "totalQuantity": "4.5",
        "status": "PendingCancel",
        "filled": "0",
        "remaining": "4.5",
    }


def _closed_quarantine_evidence():
    return {
        "broker_time_utc": "2026-10-24T21:37:00Z",
        "session": "AFTER_HOURS",
        "family_sessions": {
            "paxos-family": {
                "authenticated": True,
                "tradable_now": False,
                "session": "CLOSED",
                "con_id": 766137558,
            }
        },
        "has_open_orders": True,
        "open_orders": [_quarantined_sol_order()],
        "positions": [
            {"contract": {"conId": 766137558, "symbol": "SOL"}, "position": "4.5"},
            {"contract": {"conId": 1001, "symbol": "PBR"}, "position": "1"},
            {"contract": {"conId": 1002, "symbol": "SLB"}, "position": "9"},
        ],
        "continuity_deadlines": [],
    }


def _quarantine_idle_service(db, clock, store, evidence):
    service = RecordingService(
        db,
        experiment_start_utc=datetime.now(timezone.utc),
        allocation=Decimal("500.00"),
        scan_interval_seconds=300,
        position_interval_seconds=60,
        execute_paper=False,
        toolbox=StubToolbox(),
        provider=StubProvider(),
        executor=StubExecutor(),
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        stop_after=2,
        session_evidence_reader=lambda: evidence,
        contract_order_quarantine_store=store,
        broker_now=lambda: datetime(2026, 10, 24, 21, 37, tzinfo=timezone.utc),
    )
    clock.service = service
    return service


def _active_sol_quarantine(tmp_path):
    store = ContractOrderQuarantineStore(tmp_path / "quarantine.json")
    store.activate(
        account_identity_sha256="a" * 64,
        approved_head="b" * 40,
        order=_quarantined_sol_order(),
        position_quantity="4.5",
        authorized_at_utc=datetime(2026, 10, 24, 21, 30, tzinfo=timezone.utc),
    )
    return store


def test_closed_session_flat_idles_without_running_trader_cycles(tmp_path, monkeypatch):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = _IdleStoppingClock()
    with Database.open(tmp_path / "idle.sqlite3") as db:
        service = _closed_session_service(db, clock)
        service.run_forever()
        idle = _idle_events(db)

    assert service.triggers == []
    assert len(idle) == 1


def test_closed_session_idle_does_not_create_repeated_records(tmp_path, monkeypatch):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = _IdleStoppingClock(stop_after_sleeps=12)
    with Database.open(tmp_path / "idle-storm.sqlite3") as db:
        service = _closed_session_service(db, clock)
        service.run_forever()
        idle = _idle_events(db)
        alerts = db.execute(
            "SELECT COUNT(*) FROM alerts WHERE event_type LIKE '%MARKET_DATA%'"
        ).fetchone()[0]

    assert len(clock.sleeps) >= 12
    assert len(idle) == 1
    assert alerts == 0


def test_closed_session_with_open_order_still_runs_continuity_cycle(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = _IdleStoppingClock()
    with Database.open(tmp_path / "idle-order.sqlite3") as db:
        service = _closed_session_service(db, clock, open_orders=True)
        service.run_forever()

    assert service.triggers != []


def test_closed_session_with_open_position_still_runs_continuity_cycle(
    tmp_path, monkeypatch
):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    clock = _IdleStoppingClock()
    with Database.open(tmp_path / "idle-position.sqlite3") as db:
        service = _closed_session_service(db, clock)
        service.run_forever()

    assert service.triggers != []


def test_closed_quarantined_only_obligation_idles_at_scan_cadence(
    tmp_path, monkeypatch
):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    clock = _IdleStoppingClock(stop_after_sleeps=3)
    store = _active_sol_quarantine(tmp_path)
    with Database.open(tmp_path / "quarantine-idle.sqlite3") as db:
        service = _quarantine_idle_service(
            db, clock, store, _closed_quarantine_evidence()
        )
        service.run_forever()
        events = db.execute(
            "SELECT payload_json FROM state_events WHERE event_type=?",
            ("CONTRACT_QUARANTINE_MONITOR_IDLE",),
        ).fetchall()

    assert service.triggers == []
    assert clock.sleeps == [300, 300, 300]
    assert len(events) == 1
    payload = json.loads(events[0][0])
    assert payload["con_id"] == 766137558
    assert payload["order_id"] == 964
    assert payload["perm_id"] == 1166274319
    assert payload["family_session"] == "CLOSED"
    assert "gate_status" not in payload
    assert "order_authority" not in payload
    assert store.load()["last_observed_at_utc"] == "2026-10-24T21:37:00Z"


def test_closed_quarantine_idles_when_its_entry_certification_has_expired(
    tmp_path, monkeypatch
):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    evidence = _closed_quarantine_evidence()
    evidence["family_sessions"] = {
        "other-certified-family": {
            "authenticated": True,
            "tradable_now": False,
            "session": "CLOSED",
            "con_id": 123,
        }
    }
    clock = _IdleStoppingClock(stop_after_sleeps=1)
    with Database.open(tmp_path / "expired-quarantine-family.sqlite3") as db:
        service = _quarantine_idle_service(
            db, clock, _active_sol_quarantine(tmp_path), evidence
        )
        service.run_forever()
        event = db.execute(
            "SELECT payload_json FROM state_events WHERE event_type=?",
            ("CONTRACT_QUARANTINE_MONITOR_IDLE",),
        ).fetchone()

    assert service.triggers == []
    assert event is not None
    assert json.loads(event[0])["family_session"] == "MONITOR_ONLY"


def test_closed_quarantine_idles_with_authenticated_empty_family_inventory(
    tmp_path, monkeypatch
):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    evidence = _closed_quarantine_evidence()
    evidence["family_sessions"] = {}
    evidence["family_session_inventory_complete"] = True
    clock = _IdleStoppingClock(stop_after_sleeps=1)
    with Database.open(tmp_path / "complete-empty-family-inventory.sqlite3") as db:
        service = _quarantine_idle_service(
            db, clock, _active_sol_quarantine(tmp_path), evidence
        )
        service.run_forever()

    assert service.triggers == []


def test_active_continuity_deadline_prevents_quarantine_idle(tmp_path, monkeypatch):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    evidence = _closed_quarantine_evidence()
    evidence["continuity_deadlines"] = ["2026-10-25T03:00:00Z"]
    clock = _IdleStoppingClock()
    with Database.open(tmp_path / "continuity-deadline.sqlite3") as db:
        service = _quarantine_idle_service(
            db, clock, _active_sol_quarantine(tmp_path), evidence
        )
        service.run_forever()

    assert service.triggers != []


def test_expired_continuity_deadline_does_not_prevent_quarantine_idle(
    tmp_path, monkeypatch
):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    evidence = _closed_quarantine_evidence()
    evidence["continuity_deadlines"] = ["2026-10-23T04:15:00Z"]
    clock = _IdleStoppingClock(stop_after_sleeps=1)
    with Database.open(tmp_path / "expired-continuity-deadline.sqlite3") as db:
        service = _quarantine_idle_service(
            db, clock, _active_sol_quarantine(tmp_path), evidence
        )
        service.run_forever()

    assert service.triggers == []


@pytest.mark.parametrize(
    "mutation",
    ["UNRELATED_FAMILY_OPEN", "UNRELATED_OPEN_ORDER", "REGULAR_SESSION_OPEN"],
)
def test_quarantine_idle_never_suppresses_actionable_work(
    tmp_path, monkeypatch, mutation
):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    evidence = _closed_quarantine_evidence()
    if mutation == "UNRELATED_FAMILY_OPEN":
        evidence["family_sessions"]["other-family"] = {
            "authenticated": True,
            "tradable_now": True,
            "session": "REGULAR",
            "con_id": 123,
        }
    elif mutation == "UNRELATED_OPEN_ORDER":
        evidence["open_orders"].append(
            {
                **_quarantined_sol_order(),
                "orderId": 965,
                "permId": 1166274320,
                "orderRef": "codex-ibkr-paper-30d-a-unrelated",
                "contract": {"conId": 123, "symbol": "ETH"},
            }
        )
    else:
        evidence["session"] = "REGULAR"
    clock = _IdleStoppingClock()
    with Database.open(tmp_path / f"actionable-{mutation}.sqlite3") as db:
        service = _quarantine_idle_service(
            db, clock, _active_sol_quarantine(tmp_path), evidence
        )
        service.run_forever()

    assert service.triggers != []


@pytest.mark.parametrize(
    "mutation",
    [
        "MISSING_FAMILY",
        "UNAUTHENTICATED_FAMILY",
        "INVALID_BROKER_TIME",
        "MALFORMED_QUARANTINE",
    ],
)
def test_quarantine_idle_requires_complete_authenticated_session_evidence(
    tmp_path, monkeypatch, mutation
):
    class PositionLedger(FakeLedger):
        positions = ("OPEN",)

    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", PositionLedger)
    evidence = _closed_quarantine_evidence()
    if mutation == "MISSING_FAMILY":
        evidence["family_sessions"] = {}
    elif mutation == "UNAUTHENTICATED_FAMILY":
        evidence["family_sessions"]["paxos-family"]["authenticated"] = False
    elif mutation == "INVALID_BROKER_TIME":
        evidence["broker_time_utc"] = "not-a-timestamp"
    clock = _IdleStoppingClock()
    store = _active_sol_quarantine(tmp_path)
    if mutation == "MALFORMED_QUARANTINE":
        store.path.write_text("{}", encoding="utf-8")
    with Database.open(tmp_path / f"uncertain-{mutation}.sqlite3") as db:
        service = _quarantine_idle_service(
            db, clock, store, evidence
        )
        service.run_forever()

    assert service.triggers != []


def test_service_without_session_evidence_preserves_existing_behaviour(
    tmp_path, monkeypatch
):
    """No calendar evidence must not change the baseline cycle behaviour."""
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    with Database.open(tmp_path / "no-evidence.sqlite3") as db:
        service = make_service(db, clock)
        service.run_forever()
        idle = _idle_events(db)

    assert service.triggers == [("SCHEDULED_SCAN", None), ("SCHEDULED_SCAN", None)]
    assert idle == []


def test_market_closed_idle_event_carries_no_gate_or_authority_fields(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = _IdleStoppingClock()
    with Database.open(tmp_path / "idle-payload.sqlite3") as db:
        service = _closed_session_service(db, clock)
        service.run_forever()
        payload = json.loads(
            db.execute(
                "SELECT payload_json FROM state_events WHERE event_type=?",
                ("MARKET_CLOSED_IDLE",),
            ).fetchone()[0]
        )

    assert payload["action"] == "MARKET_CLOSED_IDLE"
    assert payload["market_session"] == "AFTER_HOURS"
    for forbidden in ("gate_status", "receipt_sha256", "order_authority", "authorized"):
        assert forbidden not in payload


def test_orchestration_uses_broker_time_from_evidence_not_second_connection(
    tmp_path, monkeypatch
):
    """When session evidence carries broker_time_utc, the orchestration
    decision must reuse it and must NOT open a second broker connection."""
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = _IdleStoppingClock()

    broker_now_calls = []

    def capture_broker_now():
        broker_now_calls.append("called")
        return datetime(2026, 10, 2, 21, 0, tzinfo=timezone.utc)

    with Database.open(tmp_path / "single-conn.sqlite3") as db:
        service = RecordingService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            scan_interval_seconds=300,
            position_interval_seconds=60,
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            sleep=clock.sleep,
            monotonic=clock.monotonic,
            stop_after=2,
            broker_now=capture_broker_now,
            session_evidence_reader=lambda: {
                "broker_time_utc": "2026-10-02T21:00:00Z",
                "liquid_hours": _REGULAR_DAY_LIQUID_HOURS,
                "timezone_id": "US/Eastern",
                "has_open_orders": False,
            },
        )
        clock.service = service
        service.run_forever()
        idle = _idle_events(db)

    assert len(idle) == 1
    assert (
        len(broker_now_calls) == 0
    ), "broker_now must not be called when evidence has broker_time_utc"


def test_invalid_jsonl_failure_is_recoverable():
    exc = RuntimeError("CODEX_PROVIDER_INVALID_JSONL:invalid_jsonl")
    assert _is_recoverable_provider_failure(exc, "CODEX_PROVIDER_INVALID_JSONL") is True


def test_incomplete_owner_attestation_protocol_is_recoverable():
    exc = RuntimeError(
        "AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED:actual_model_missing"
    )
    assert (
        _is_recoverable_provider_failure(
            exc, "ATTESTATION_PROTOCOL_INCOMPLETE"
        )
        is True
    )


def test_model_substitution_failure_is_not_recoverable():
    exc = RuntimeError("AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED:gpt-5.5-codex")
    assert _is_recoverable_provider_failure(exc, "MODEL_ATTESTATION_FAILED") is False


def _alert_count(db, event_type):
    return db.execute(
        "SELECT COUNT(*) FROM alerts WHERE event_type = ?", (event_type,)
    ).fetchone()[0]


def _make_failing_run_autonomous_cycle(failure_count_ref, stop_after_ref, service_ref):
    def run_autonomous_cycle(bundle, *, provider, **kwargs):
        stop_after_ref[0] += 1
        if stop_after_ref[0] >= stop_after_ref[1]:
            service_ref[0].stop()
        if failure_count_ref[0] > 0:
            failure_count_ref[0] -= 1
            provider.last_failure_code = "CODEX_PROVIDER_INVALID_JSONL"
            raise RuntimeError("CODEX_PROVIDER_INVALID_JSONL:invalid_jsonl")
        return {
            "status": "PASS",
            "outcome": {"validation": "PASS", "decision": "NO_TRADE"},
            "execution": None,
        }

    return run_autonomous_cycle


def _make_passing_bundle():
    class Bundle:
        experiment_clock = {"not_started": False, "expired": False}
        reconciliation_receipt = {"status": "PASS"}
        kill_switch_state = "KILL_SWITCH_CLEAR"
        market_data_snapshot = {"gate_status": "PASS"}
        multi_sleeve_portfolio = {
            "entry_eligibility": {
                "REGULAR_SLEEVE": {"status": "BLOCK", "reason_codes": []},
                "CONTINUOUS_SLEEVE": {"status": "BLOCK", "reason_codes": []},
            },
            "management_eligibility": {},
            "account_observation": {"open_order_count": 0, "positions": []},
        }

        def model_dump(self, mode="json"):
            return {"decision_cycle_id": "recoverable-cycle"}

    return Bundle


def test_run_forever_survives_recoverable_provider_failure(tmp_path, monkeypatch):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    failure_count = [1]
    cycle_counter = [0, 4]
    service_ref = [None]

    monkeypatch.setattr(
        service_module,
        "run_autonomous_cycle",
        _make_failing_run_autonomous_cycle(failure_count, cycle_counter, service_ref),
    )

    with Database.open(tmp_path / "recoverable.sqlite3") as db:
        service = _authorized_production_topology(db)
        service._builder = lambda: SimpleNamespace(
            build=lambda trigger: _make_passing_bundle()
        )
        service_ref[0] = service
        service.sleep = clock.sleep
        service.monotonic = clock.monotonic
        service.run_forever()

        completed = db.execute(
            "SELECT COUNT(*) FROM state_events WHERE event_type = 'AUTONOMOUS_CYCLE_COMPLETED'"
        ).fetchone()[0]

    assert completed == 3
    assert failure_count[0] == 0


def test_run_forever_recovers_after_both_output_contracts_are_rejected(
    tmp_path, monkeypatch, continuity_plan_factory
):
    from test_autonomous_codex_provider import _consumption_response
    from test_economic_feedback import _accountability, _v4_bundle

    monkeypatch.setenv("IBKR_AUTONOMY_WORKSPACE_ROOT", str(tmp_path / "workspace"))
    malformed_cycle = _v4_bundle().model_copy(update={
        "decision_cycle_id": "cycle-malformed",
        "open_orders_snapshot": [{
            "orderRef": "order-78", "orderId": 78, "permId": 225256222, "clientId": 17,
        }],
    })
    valid_cycle = malformed_cycle.model_copy(update={"decision_cycle_id": "cycle-valid"})
    bundles = iter((malformed_cycle, valid_cycle))
    clock = Clock()

    def runner(command, **kwargs):
        request = json.loads(kwargs["input"])["request"]
        response = _consumption_response(command)
        output = Path(command[command.index("--output-last-message") + 1])
        raw = json.loads(output.read_text(encoding="utf-8"))
        if request["decision_cycle_id"] == "cycle-malformed":
            raw["continuity_plan"] = continuity_plan_factory(
                decision_cycle_id=request["decision_cycle_id"],
                invocation_id=request["invocation_id"],
                input_bundle_sha256=request["input_bundle_sha256"],
                created_by_model=request["actual_model"],
                model_attestation_sha256="f" * 64,
            ).model_dump(mode="json")
        else:
            raw["economic_accountability"] = _accountability().model_dump(mode="json")
            service.stop()
        output.write_text(json.dumps(raw), encoding="utf-8")
        return response

    with Database.open(tmp_path / "combined-provider-contracts.sqlite3") as db:
        service = AutonomousExperimentService(
            db,
            experiment_start_utc=datetime(2026, 11, 27, tzinfo=timezone.utc),
            execute_paper=False,
            toolbox=SimpleNamespace(manifest=lambda: []),
            provider=CodexAutonomousCLIProvider(runner=runner, codex_executable="offline-codex"),
            executor=StubExecutor(),
            runtime_market_gate=PassGate(),
            runtime_auditor_gate=PassGate(),
            sleep=clock.sleep,
            monotonic=clock.monotonic,
        )
        builder = SimpleNamespace(build=lambda trigger: next(bundles))
        monkeypatch.setattr(service, "_builder", lambda: builder)

        service.run_forever()

        attempts = [tuple(row) for row in db.execute(
            "SELECT decision_cycle_id, json_extract(payload_json, '$.outcome') "
            "FROM autonomous_research_events WHERE event_type='provider_attempt' ORDER BY sequence"
        )]
        assert attempts == [("cycle-malformed", "REJECTED")] * 3 + [("cycle-valid", "VALIDATED")]
        decisions = [tuple(row) for row in db.execute(
            "SELECT decision_cycle_id, accepted, json_extract(payload_json, '$.decision') "
            "FROM trader_results"
        )]
        assert decisions == [("cycle-valid", 1, "NO_TRADE")]
        failure = json.loads(db.execute(
            "SELECT payload_json FROM alerts WHERE event_type='AUTONOMOUS_PROVIDER_FAILURE_OBSERVATION'"
        ).fetchone()[0])
        assert failure["provider_failure_code"] == "CONTINUITY_OUTPUT_INVALID"
        assert failure["provider_failure_detail"] == (
            "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH; ECONOMIC_ACCOUNTABILITY_REQUIRED"
        )
        assert _alert_count(db, "RECOVERABLE_RUNTIME_ERROR") == 1
        assert _alert_count(db, "FATAL_RUNTIME_ERROR") == 0


def test_run_forever_deduplicates_recoverable_provider_failure_alerts(
    tmp_path, monkeypatch
):
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    failure_count = [2]
    cycle_counter = [0, 4]
    service_ref = [None]

    monkeypatch.setattr(
        service_module,
        "run_autonomous_cycle",
        _make_failing_run_autonomous_cycle(failure_count, cycle_counter, service_ref),
    )

    with Database.open(tmp_path / "dedupe.sqlite3") as db:
        service = _authorized_production_topology(db)
        service._builder = lambda: SimpleNamespace(
            build=lambda trigger: _make_passing_bundle()
        )
        service_ref[0] = service
        service.sleep = clock.sleep
        service.monotonic = clock.monotonic
        service.run_forever()

        assert cycle_counter[0] == 4
        assert _alert_count(db, "AUTONOMOUS_PROVIDER_FAILURE_OBSERVATION") == 1
        assert failure_count[0] == 0


@pytest.mark.parametrize("regular_enabled", [False, True])
@pytest.mark.parametrize("regular_management", [False, True])
@pytest.mark.parametrize("phase", ["CANARY_EXCLUSIVE", "ACTIVE"])
def test_canary_exclusive_fair_scheduling_allows_canary_after_regular_cycles(
    tmp_path, monkeypatch, regular_enabled, regular_management, phase
):
    calls = []

    class Pilot:
        def recertification_required(self):
            return True

        def discover(self, bundle):
            calls.append("discover")
            return {"status": "PASS", "decision": "NO_CANDIDATE", "reason_codes": []}

        def execute(self, bundle):
            calls.append("execute")
            return {
                "status": "PASS",
                "decision": "CANARY_EXECUTED",
                "reason_codes": [],
            }

        def refresh_read_only(self, bundle):
            calls.append("refresh_read_only")
            return {
                "status": "PASS",
                "decision": "CERTIFICATION_REFRESHED_READ_ONLY",
                "reason_codes": [],
            }

    class Bundle:
        experiment_clock = {"not_started": False, "expired": False}
        reconciliation_receipt = {"status": "PASS"}
        kill_switch_state = "KILL_SWITCH_CLEAR"
        market_data_snapshot = {"gate_status": "PASS"}
        multi_sleeve_portfolio = {
            "entry_eligibility": {
                "REGULAR_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["SUCCESSOR_NOT_ACTIVE"],
                },
                "CONTINUOUS_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["CANARY_EXCLUSIVE"],
                },
            },
            "management_eligibility": {
                "123": {
                    "status": "PASS",
                    "capital_sleeve": "REGULAR_SLEEVE",
                    "reason_codes": [],
                },
            },
            "account_observation": {"open_order_count": 0, "positions": []},
        }

        def model_dump(self, mode="json"):
            return {"decision_cycle_id": "fair-cycle"}

    if regular_enabled:
        Bundle.multi_sleeve_portfolio["entry_eligibility"]["REGULAR_SLEEVE"] = {"status": "PASS", "reason_codes": []}
    if not regular_management:
        Bundle.multi_sleeve_portfolio["management_eligibility"] = {}

    def run_regular(bundle, **kwargs):
        return {
            "status": "PASS",
            "outcome": {
                "validation": "PASS",
                "decision": "MONITOR_POSITION",
            },
            "execution": None,
        }

    monkeypatch.setattr(service_module, "run_autonomous_cycle", run_regular)

    with Database.open(tmp_path / "fair.sqlite3") as db:
        service = _authorized_production_topology(db)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase=phase
        )
        service.canary_pilot_orchestrator = Pilot()
        service._builder = lambda: SimpleNamespace(build=lambda trigger: Bundle())
        service.canary_fair_cycle_limit = 3

        for _ in range(3 if regular_enabled or regular_management else 0):
            result = service._run_cycle("SCHEDULED_SCAN")
            assert result["outcome"]["decision"] == "MONITOR_POSITION"
            assert "canary" not in result

        result = service._run_cycle("SCHEDULED_SCAN")
        expected = (
            "CERTIFICATION_REFRESHED_READ_ONLY"
            if phase == "ACTIVE"
            else "CANARY_EXECUTED"
        )
        assert result["outcome"]["decision"] == expected
        assert calls == ["refresh_read_only" if phase == "ACTIVE" else "execute"]


def test_canary_exclusive_open_regular_order_defers_canary(tmp_path, monkeypatch):
    calls = []

    class Pilot:
        def discover(self, bundle):
            calls.append("discover")
            return {"status": "PASS", "decision": "NO_CANDIDATE", "reason_codes": []}

        def execute(self, bundle):
            calls.append("execute")
            return {
                "status": "PASS",
                "decision": "CANARY_EXECUTED",
                "reason_codes": [],
            }

    class Bundle:
        experiment_clock = {"not_started": False, "expired": False}
        reconciliation_receipt = {"status": "PASS"}
        kill_switch_state = "KILL_SWITCH_CLEAR"
        market_data_snapshot = {"gate_status": "PASS"}
        multi_sleeve_portfolio = {
            "entry_eligibility": {
                "REGULAR_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["SUCCESSOR_NOT_ACTIVE"],
                },
                "CONTINUOUS_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["CANARY_EXCLUSIVE"],
                },
            },
            "management_eligibility": {
                "123": {
                    "status": "PASS",
                    "capital_sleeve": "REGULAR_SLEEVE",
                    "reason_codes": [],
                },
            },
            "account_observation": {"open_order_count": 1, "positions": []},
        }

        def model_dump(self, mode="json"):
            return {"decision_cycle_id": "urgent-cycle"}

    def run_regular(bundle, **kwargs):
        return {
            "status": "PASS",
            "outcome": {"validation": "PASS", "decision": "MONITOR_POSITION"},
            "execution": None,
        }

    monkeypatch.setattr(service_module, "run_autonomous_cycle", run_regular)

    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase="CANARY_EXCLUSIVE"
        )
        service.canary_pilot_orchestrator = Pilot()
        service._builder = lambda: SimpleNamespace(build=lambda trigger: Bundle())
        service.canary_fair_cycle_limit = 3
        service._regular_cycles_since_canary = 10

        for _ in range(2):
            result = service._run_cycle("SCHEDULED_SCAN")
            assert result["outcome"]["decision"] == "MONITOR_POSITION"
        assert calls == []

        Bundle.multi_sleeve_portfolio["account_observation"]["open_order_count"] = 0
        result = service._run_cycle("SCHEDULED_SCAN")
        assert result["outcome"]["decision"] == "CANARY_EXECUTED"


def test_canary_exclusive_reconstructs_deferred_cycle_count(tmp_path):
    with Database.open(tmp_path / "reconstruct.sqlite3") as db:
        for i in range(5):
            db.execute(
                "INSERT INTO state_events(event_id, event_type, payload_json, payload_sha256, event_sha256, created_at_utc) "
                "VALUES(?, ?, ?, ?, ?, datetime('now'))",
                (
                    str(uuid4()),
                    "AUTONOMOUS_CYCLE_COMPLETED",
                    json.dumps({"gate": "EXECUTION", "status": "PASS", "seq": i}),
                    "a" * 64,
                    f"b{i:062d}",
                ),
            )
        db.commit()
        service = _authorized_production_topology(db)
        assert service._regular_cycles_since_canary == 5


def test_dual_sleeve_active_runs_canary_and_regular(tmp_path, monkeypatch):
    calls = []

    class Pilot:
        def discover(self, bundle):
            calls.append("discover")
            return {"status": "PASS", "decision": "CANDIDATE_READY", "reason_codes": []}

        def execute(self, bundle):
            calls.append("execute")
            return {
                "status": "PASS",
                "decision": "CANARY_EXECUTED",
                "reason_codes": [],
            }

    class Bundle:
        experiment_clock = {"not_started": False, "expired": False}
        reconciliation_receipt = {"status": "PASS"}
        kill_switch_state = "KILL_SWITCH_CLEAR"
        market_data_snapshot = {"gate_status": "PASS"}
        multi_sleeve_portfolio = {
            "paper_selection_policy": "REQUIRE_BEST_EXECUTABLE_PAPER_V1",
            "entry_eligibility": {
                "REGULAR_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["SUCCESSOR_NOT_ACTIVE"],
                },
                "CONTINUOUS_SLEEVE": {
                    "status": "BLOCK",
                    "reason_codes": ["CANARY_EXCLUSIVE"],
                },
            },
            "management_eligibility": {
                "123": {
                    "status": "PASS",
                    "capital_sleeve": "REGULAR_SLEEVE",
                    "reason_codes": [],
                },
            },
            "account_observation": {"open_order_count": 0, "positions": []},
        }

        def model_copy(self, *, update):
            copied = Bundle()
            copied.__dict__.update(update)
            return copied

        def model_dump(self, mode="json"):
            return {"decision_cycle_id": "dual-cycle"}

    def run_regular(bundle, **kwargs):
        assert "paper_selection_policy" not in bundle.multi_sleeve_portfolio
        return {
            "status": "PASS",
            "outcome": {"validation": "PASS", "decision": "MONITOR_POSITION"},
            "execution": None,
        }

    monkeypatch.setattr(service_module, "run_autonomous_cycle", run_regular)

    with Database.open(tmp_path / "dual.sqlite3") as db:
        service = _authorized_production_topology(db)
        service.multi_universe_runtime_authority = SimpleNamespace(
            transition_phase="DUAL_SLEEVE_ACTIVE"
        )
        service.canary_pilot_orchestrator = Pilot()
        service._builder = lambda: SimpleNamespace(build=lambda trigger: Bundle())

        result = service._run_cycle("SCHEDULED_SCAN")
        assert "canary" in result
        assert result["outcome"]["decision"] == "MONITOR_POSITION"
        assert calls == ["execute"]


def test_orchestration_falls_back_to_broker_now_when_evidence_lacks_time(
    tmp_path, monkeypatch
):
    """Legacy evidence without broker_time_utc must safely fall back."""
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = _IdleStoppingClock()

    broker_now_calls = []

    def capture_broker_now():
        broker_now_calls.append("called")
        return datetime(2026, 10, 2, 21, 0, tzinfo=timezone.utc)

    with Database.open(tmp_path / "fallback.sqlite3") as db:
        service = RecordingService(
            db,
            experiment_start_utc=datetime.now(timezone.utc),
            allocation=Decimal("500.00"),
            scan_interval_seconds=300,
            position_interval_seconds=60,
            execute_paper=False,
            toolbox=StubToolbox(),
            provider=StubProvider(),
            executor=StubExecutor(),
            sleep=clock.sleep,
            monotonic=clock.monotonic,
            stop_after=2,
            broker_now=capture_broker_now,
            session_evidence_reader=lambda: {
                "liquid_hours": _REGULAR_DAY_LIQUID_HOURS,
                "timezone_id": "US/Eastern",
                "has_open_orders": False,
            },
        )
        clock.service = service
        service.run_forever()
        idle = _idle_events(db)

    assert len(idle) == 1
    assert len(broker_now_calls) >= 1


def _make_bundle(
    *,
    open_orders=None,
    positions=None,
    active_plans=None,
    contract_sleeves=None,
    reconciliation_status="PASS",
    order_state_uncertain=False,
):
    return SimpleNamespace(
        reconciliation_receipt={"status": reconciliation_status},
        multi_sleeve_portfolio={
            "account_observation": {
                "open_order_count": len(open_orders or []),
                "open_orders": open_orders or [],
                "positions": positions or [],
                "order_state_uncertain": order_state_uncertain,
            }
        },
        contract_ownership_snapshot={
            "contract_sleeves": contract_sleeves or {}
        },
        continuity_context={"active_plans": active_plans or []},
    )


def test_regular_urgent_obligation_true_for_regular_open_order(tmp_path):
    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        bundle = _make_bundle(
            open_orders=[{"contract": {"conId": 123}, "order_ref": "r1"}],
            contract_sleeves={"123": "REGULAR_SLEEVE"},
        )
        assert service._regular_urgent_obligation(bundle) is True


def test_regular_urgent_obligation_false_for_continuous_open_order(tmp_path):
    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        bundle = _make_bundle(
            open_orders=[{"contract": {"conId": 123}, "order_ref": "c1"}],
            contract_sleeves={"123": "CONTINUOUS_SLEEVE"},
        )
        assert service._regular_urgent_obligation(bundle) is False


def test_regular_urgent_obligation_true_for_unknown_sleeve_open_order(tmp_path):
    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        bundle = _make_bundle(
            open_orders=[{"contract": {"conId": 123}, "order_ref": "u1"}],
            contract_sleeves={},
        )
        assert service._regular_urgent_obligation(bundle) is True


def test_regular_urgent_obligation_true_for_active_regular_continuity_plan(
    tmp_path,
):
    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        bundle = _make_bundle(
            active_plans=[{"plan": {"capital_sleeve": "REGULAR_SLEEVE"}}],
        )
        assert service._regular_urgent_obligation(bundle) is True


def test_regular_urgent_obligation_false_for_active_continuous_continuity_plan(
    tmp_path,
):
    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        bundle = _make_bundle(
            active_plans=[{"plan": {"capital_sleeve": "CONTINUOUS_SLEEVE"}}],
        )
        assert service._regular_urgent_obligation(bundle) is False


def test_regular_urgent_obligation_true_when_reconciliation_not_pass(tmp_path):
    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        bundle = _make_bundle(reconciliation_status="PENDING")
        assert service._regular_urgent_obligation(bundle) is True


def test_regular_urgent_obligation_true_when_order_state_uncertain(tmp_path):
    with Database.open(tmp_path / "urgent.sqlite3") as db:
        service = _authorized_production_topology(db)
        bundle = _make_bundle(order_state_uncertain=True)
        assert service._regular_urgent_obligation(bundle) is True


def test_run_forever_recovers_from_multi_cycle_invalid_jsonl_without_orders(
    tmp_path, monkeypatch
):
    """A burst of invalid_jsonl errors must be retried and not emit orders.

    Once the provider returns a valid NO_TRADE cycle the service continues.
    """
    FakeLedger.positions = ()
    monkeypatch.setattr(service_module, "AutonomousExperimentLedger", FakeLedger)
    clock = Clock()
    failure_count = [2]
    cycle_counter = [0, 4]
    service_ref = [None]

    def run_cycle(bundle, *, provider, **kwargs):
        cycle_counter[0] += 1
        if failure_count[0] > 0:
            failure_count[0] -= 1
            provider.last_failure_code = "CODEX_PROVIDER_INVALID_JSONL"
            raise RuntimeError("CODEX_PROVIDER_INVALID_JSONL:invalid_jsonl")
        if cycle_counter[0] >= cycle_counter[1]:
            service_ref[0].stop()
        return {
            "status": "PASS",
            "outcome": {"validation": "PASS", "decision": "NO_TRADE"},
            "execution": None,
        }

    monkeypatch.setattr(service_module, "run_autonomous_cycle", run_cycle)

    with Database.open(tmp_path / "invalid-jsonl-recovery.sqlite3") as db:
        service = _authorized_production_topology(db)
        service._builder = lambda: SimpleNamespace(
            build=lambda trigger: _make_passing_bundle()
        )
        service_ref[0] = service
        service.sleep = clock.sleep
        service.monotonic = clock.monotonic
        service.run_forever()
        completed = db.execute(
            "SELECT COUNT(*) FROM state_events WHERE event_type = 'AUTONOMOUS_CYCLE_COMPLETED'"
        ).fetchone()[0]
        submitted = db.execute(
            "SELECT COUNT(*) FROM state_events WHERE event_type = 'ORDER_SUBMITTED'"
        ).fetchone()[0]
        alerts = db.execute(
            "SELECT COUNT(*) FROM alerts WHERE event_type = 'AUTONOMOUS_PROVIDER_FAILURE_OBSERVATION'"
        ).fetchone()[0]

    assert completed == 2
    assert submitted == 0
    assert alerts == 1
    assert failure_count[0] == 0


@pytest.mark.parametrize("initial_sleeve", ["REGULAR_SLEEVE", "CONTINUOUS_SLEEVE"])
@pytest.mark.parametrize("change", ["time", "eligibility", "position", "open_order"])
def test_repeated_paper_entry_block_limits_calls_and_leaves_management_available(
    tmp_path, monkeypatch, initial_sleeve, change,
):
    from test_autonomous_research import _mandatory_selection_bundle

    value = _mandatory_selection_bundle()
    entries = value.multi_sleeve_portfolio["entry_eligibility"]
    scoped = {
        key: row if key == initial_sleeve else {**row, "status": "BLOCK"}
        for key, row in entries.items()
    }
    snapshot = [value.model_copy(update={
        "multi_sleeve_portfolio": {**value.multi_sleeve_portfolio, "entry_eligibility": scoped},
    })]
    calls = []

    def fail_once_per_cycle(bundle, **kwargs):
        calls.append(bundle)
        return {"outcome": {
            "validation": "BLOCK", "decision": "NO_TRADE",
            "reason_codes": ["FAST_ACTIVATION_DEADLINE_EXCEEDED"],
        }}

    monkeypatch.setattr(service_module, "run_autonomous_cycle", fail_once_per_cycle)
    clock = Clock()
    with Database.open(tmp_path / "entry-retry.sqlite3") as db:
        subject = make_service(db, clock)
        subject.runtime_auditor_gate = PassGate()
        subject._builder = lambda: SimpleNamespace(build=lambda **kwargs: snapshot[0])
        subject._with_physical_canary_directive = lambda bundle: bundle

        def cycle(trigger="SCHEDULED_SCAN", *, allow_execution=None):
            return AutonomousExperimentService._run_cycle(subject, trigger, allow_execution=allow_execution)

        cycle()
        cycle()
        subject._run_cycle = cycle
        deferred = subject._run_cycle_with_lifecycle("SCHEDULED_SCAN")
        assert len(calls) == 2
        completed = db.execute(
            "select payload_json from state_events where event_type = 'AUTONOMOUS_CYCLE_COMPLETED'"
        ).fetchone()[0]
        assert json.loads(completed)["gate_status"] == "BLOCK"
        assert deferred["status"] == "PAPER_ENTRY_RETRY_DEFERRED"
        assert deferred["blocking_reason_code"] == "FAST_ACTIVATION_DEADLINE_EXCEEDED"
        if change == "time":
            clock.value += service_module.PROVIDER_COOLDOWN_SECONDS
        elif change == "eligibility":
            snapshot[0] = value
        elif change == "position":
            snapshot[0] = snapshot[0].model_copy(update={"positions_snapshot": [{"symbol": "SPY"}]})
        else:
            snapshot[0] = snapshot[0].model_copy(update={"open_orders_snapshot": [{"order_ref": "existing"}]})

        cycle()
        assert len(calls) == 3
