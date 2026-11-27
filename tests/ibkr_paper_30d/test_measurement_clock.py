from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor

import pytest

from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.experiment_control import ExperimentClock
from ibkr_paper_30d.experiment_control import ExperimentClockStore
from ibkr_paper_30d.experiment_epoch import EpochDefinition, ExperimentEpochStore
from ibkr_paper_30d.measurement_clock import (
    continue_measurement_horizon,
    MeasurementClockError,
    MeasurementClockStore,
    _renew_economic_authority_for_horizon,
)
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.successor_clock import BrokerTimeObservation


UTC = timezone.utc
START = datetime(2026, 10, 28, 12, 30, tzinfo=UTC)
BASE_CLOCK = ExperimentClock(
    experiment_id="ibkr-paper-30d",
    epoch_id="AUTONOMY_EPOCH_2",
    start_utc=datetime(2026, 9, 28, 18, 34, 8, tzinfo=UTC),
    end_utc=datetime(2026, 10, 28, 18, 34, 8, tzinfo=UTC),
    duration_days=30,
    initial_allocation=Decimal("500"),
    event_sha256="a" * 64,
)


def _observation(at: datetime = START) -> BrokerTimeObservation:
    return BrokerTimeObservation(
        server_time_utc=at,
        observed_at_utc=at + timedelta(seconds=1),
        authenticated=True,
        paper_session=True,
    )


def test_start_creates_append_only_30_day_measurement_clock(tmp_path) -> None:
    db_path = tmp_path / "clock.sqlite3"
    with Database.open(db_path) as db:
        clock = MeasurementClockStore(db).start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        row = db.execute(
            "SELECT payload_json,payload_sha256,event_sha256 FROM state_events "
            "WHERE event_type='EXPERIMENT_MEASUREMENT_CLOCK_STARTED'"
        ).fetchone()

    assert clock.start_utc == START
    assert clock.end_utc == START + timedelta(days=30)
    assert clock.event_sha256 == BASE_CLOCK.event_sha256
    assert row is not None
    import json

    payload = json.loads(str(row[0]))
    assert sha256_json(payload) == str(row[1])
    assert payload["base_clock_event_sha256"] == BASE_CLOCK.event_sha256
    assert len(str(row[2])) == 64


def test_start_is_idempotent_but_rejects_a_second_horizon(tmp_path) -> None:
    db_path = tmp_path / "clock.sqlite3"
    with Database.open(db_path) as db:
        store = MeasurementClockStore(db)
        first = store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        second = store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        assert second == first
        with pytest.raises(MeasurementClockError, match="MEASUREMENT_CLOCK_CONFLICT"):
            store.start(
                base_clock=BASE_CLOCK,
                observation=_observation(START + timedelta(minutes=1)),
                approved_git_head="b" * 40,
                actor_sid="S-1-5-21-owner",
                owner_authorized=True,
            )


def test_expired_horizon_can_start_one_append_only_continuation(tmp_path) -> None:
    db_path = tmp_path / "clock.sqlite3"
    continued_at = START + timedelta(days=30, seconds=5)
    with Database.open(db_path) as db:
        store = MeasurementClockStore(db)
        first = store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        second = store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(continued_at),
            approved_git_head="c" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
            continuation_reason="OWNER_CONTINUES_ECONOMIC_EXPERIMENT_AFTER_FIRST_HORIZON",
        )
        count = db.execute(
            "SELECT COUNT(*) FROM state_events "
            "WHERE event_type='EXPERIMENT_MEASUREMENT_CLOCK_STARTED'"
        ).fetchone()[0]
        payloads = [
            __import__("json").loads(str(row[0]))
            for row in db.execute(
                "SELECT payload_json FROM state_events "
                "WHERE event_type='EXPERIMENT_MEASUREMENT_CLOCK_STARTED' "
                "ORDER BY sequence"
            )
        ]

    assert count == 2
    assert first.end_utc < second.end_utc
    assert second.start_utc == continued_at
    assert second.end_utc == continued_at + timedelta(days=30)
    assert second.event_sha256 == BASE_CLOCK.event_sha256
    assert second.initial_allocation == BASE_CLOCK.initial_allocation
    assert payloads[0]["schema"] == "EXPERIMENT_MEASUREMENT_CLOCK_STARTED_V1"
    assert payloads[1]["schema"] == "EXPERIMENT_MEASUREMENT_CLOCK_STARTED_V2"
    assert payloads[1]["previous_measurement_payload_sha256"] == sha256_json(
        payloads[0]
    )
    assert payloads[1]["economic_state_policy"] == "CARRY_FORWARD_WITHOUT_RESET"


def test_exact_continuation_retry_is_idempotent(tmp_path) -> None:
    continued_at = START + timedelta(days=30, seconds=5)
    with Database.open(tmp_path / "clock.sqlite3") as db:
        store = MeasurementClockStore(db)
        store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        first = store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(continued_at),
            approved_git_head="c" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
            continuation_reason="OWNER_CONTINUATION",
        )
        second = store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(continued_at + timedelta(seconds=20)),
            approved_git_head="c" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
            continuation_reason="OWNER_CONTINUATION",
        )
        count = db.execute(
            "SELECT COUNT(*) FROM state_events WHERE event_type=?",
            ("EXPERIMENT_MEASUREMENT_CLOCK_STARTED",),
        ).fetchone()[0]

    assert second == first
    assert count == 2


def test_concurrent_exact_continuation_retries_append_once(tmp_path) -> None:
    db_path = tmp_path / "clock.sqlite3"
    continued_at = START + timedelta(days=30, seconds=5)
    with Database.open(db_path) as db:
        MeasurementClockStore(db).start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )

    def append() -> datetime:
        with Database.open(db_path) as db:
            return MeasurementClockStore(db).start(
                base_clock=BASE_CLOCK,
                observation=_observation(continued_at),
                approved_git_head="c" * 40,
                actor_sid="S-1-5-21-owner",
                owner_authorized=True,
                continuation_reason="OWNER_CONTINUATION",
            ).start_utc

    with ThreadPoolExecutor(max_workers=2) as executor:
        starts = list(executor.map(lambda _: append(), range(2)))

    with Database.open(db_path) as db:
        store = MeasurementClockStore(db)
        count = db.execute(
            "SELECT COUNT(*) FROM state_events WHERE event_type=?",
            ("EXPERIMENT_MEASUREMENT_CLOCK_STARTED",),
        ).fetchone()[0]
        payloads = store._payloads()

    assert starts == [continued_at, continued_at]
    assert count == 2
    assert len(payloads) == 2


def test_continuation_cannot_overlap_or_omit_reason(tmp_path) -> None:
    with Database.open(tmp_path / "clock.sqlite3") as db:
        store = MeasurementClockStore(db)
        store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        with pytest.raises(
            MeasurementClockError, match="MEASUREMENT_CLOCK_CONTINUATION_REASON_REQUIRED"
        ):
            store.start(
                base_clock=BASE_CLOCK,
                observation=_observation(START + timedelta(days=31)),
                approved_git_head="c" * 40,
                actor_sid="S-1-5-21-owner",
                owner_authorized=True,
            )
        with pytest.raises(
            MeasurementClockError, match="MEASUREMENT_CLOCK_CONTINUATION_OVERLAP"
        ):
            store.start(
                base_clock=BASE_CLOCK,
                observation=_observation(START + timedelta(days=1)),
                approved_git_head="c" * 40,
                actor_sid="S-1-5-21-owner",
                owner_authorized=True,
                continuation_reason="OWNER_CONTINUATION",
            )


def test_operational_continuation_uses_exact_head_and_authenticated_paper_time(
    tmp_path, monkeypatch
) -> None:
    repo_root = tmp_path / "repo"
    db_path = repo_root / "state" / "ibkr_paper_30d" / "autonomous.sqlite3"
    continued_at = START + timedelta(days=30, seconds=10)
    with Database.open(db_path) as db:
        MeasurementClockStore(db).start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
    identity_path = repo_root / "Secrets" / "expected_paper_account_identity_v1.json"
    identity_path.parent.mkdir(parents=True)
    identity_path.write_text(
        '{"schema":"EXPECTED_PAPER_ACCOUNT_IDENTITY_V1","account_sha256":"'
        + "d" * 64
        + '"}',
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "ibkr_paper_30d.measurement_clock._git_head",
        lambda _: "c" * 40,
    )
    monkeypatch.setattr(
        "ibkr_paper_30d.successor_epoch.current_epoch_definition",
        lambda db: type(
            "Epoch",
            (),
            {"epoch_id": "AUTONOMY_EPOCH_2", "definition_sha256": "e" * 64},
        )(),
    )
    monkeypatch.setattr(
        "ibkr_paper_30d.successor_epoch._validated_authorization_payload",
        lambda db, epoch_id, definition_sha256: {
            "actor_sid": "S-1-5-21-owner",
            "authorization_state": "AUTHORIZED",
        },
    )
    monkeypatch.setattr(
        "ibkr_paper_30d.successor_clock.clock_for_epoch",
        lambda db, epoch_id: BASE_CLOCK,
    )
    monkeypatch.setattr(
        "ibkr_paper_30d.measurement_clock._current_windows_sid",
        lambda: "S-1-5-21-owner",
    )
    renewed: list[dict[str, object]] = []
    monkeypatch.setattr(
        "ibkr_paper_30d.measurement_clock._renew_economic_authority_for_horizon",
        lambda db, payload: renewed.append(payload) or "f" * 64,
        raising=False,
    )

    receipt = continue_measurement_horizon(
        repo_root=repo_root,
        approved_git_head="c" * 40,
        actor_sid="S-1-5-21-owner",
        continuation_reason="OWNER_CONTINUES_AUTONOMOUS_ECONOMIC_EXPERIMENT",
        expected_account_hash="d" * 64,
        owner_authorized=True,
        broker_time_reader=lambda: continued_at.isoformat(),
        observed_at_factory=lambda: continued_at + timedelta(seconds=1),
    )

    assert receipt["status"] == "MEASUREMENT_HORIZON_CONTINUED"
    assert receipt["schema"] == "EXPERIMENT_MEASUREMENT_CLOCK_STARTED_V2"
    assert receipt["approved_git_head"] == "c" * 40
    assert receipt["start_utc"] == "2026-11-27T12:30:10Z"
    assert receipt["end_utc"] == "2026-12-27T12:30:10Z"
    assert receipt["economic_state_policy"] == "CARRY_FORWARD_WITHOUT_RESET"
    assert receipt["economic_authorization_sha256"] == "f" * 64
    assert len(renewed) == 1
    assert all(
        renewed[0][key] == receipt[key]
        for key in (
            "schema",
            "experiment_id",
            "epoch_id",
            "start_utc",
            "end_utc",
            "approved_git_head",
            "continuation_reason",
        )
    )


def test_partial_overlap_economic_authority_renews_from_prior_expiry(
    tmp_path,
) -> None:
    from ibkr_paper_30d.continuity_schema import install_continuity_schema_v3
    from ibkr_paper_30d.multi_universe_authority import MultiUniverseAuthorityStore
    from ibkr_paper_30d.multi_universe_models import (
        CapitalSleeve,
        OwnerEconomicRiskAuthorization,
        SleeveAuthorityDefinition,
        TransitionTarget,
    )
    from ibkr_paper_30d.multi_universe_schema import install_multi_universe_schema_v4
    from ibkr_paper_30d.successor_schema import install_successor_schema_v2

    horizon_start = START + timedelta(days=30)
    prior_expiry = horizon_start + timedelta(days=1)
    horizon_end = horizon_start + timedelta(days=30)
    regular = SleeveAuthorityDefinition(
        sleeve=CapitalSleeve.REGULAR_SLEEVE,
        authorized_principal_usd=Decimal("10000"),
        opening_equity_usd=Decimal("9993.98"),
        opening_pnl_usd=Decimal("-6.02"),
        source_state_sha256="1" * 64,
    )
    continuous = SleeveAuthorityDefinition(
        sleeve=CapitalSleeve.CONTINUOUS_SLEEVE,
        authorized_principal_usd=Decimal("10000"),
        opening_equity_usd=Decimal("10000"),
        opening_pnl_usd=Decimal("0"),
        source_state_sha256="2" * 64,
    )
    economic = OwnerEconomicRiskAuthorization(
        authorization_id="owner-capital-10k",
        owner_id="S-1-5-21-owner",
        policy_version="AGGRESSIVE_CAPITAL_BOUNDARY_V1",
        regular_allocation_usd=Decimal("10000"),
        extended_allocation_usd=Decimal("10000"),
        maximum_liability_ratio=Decimal("1.00"),
        daily_loss_limit_usd="DISABLED",
        drawdown_limit_usd="DISABLED",
        successor_definition_sha256="3" * 64,
        issued_at_utc=START,
        expires_at_utc=prior_expiry,
    )
    target = TransitionTarget(
        transition_id="transition",
        predecessor_epoch_id="AUTONOMY_EPOCH_1",
        successor_epoch_id="AUTONOMY_EPOCH_2",
        successor_definition_sha256="3" * 64,
        owner_authorization_sha256="4" * 64,
        approved_git_head="5" * 40,
        account_identity_sha256="6" * 64,
        clock_authority_sha256="7" * 64,
        regular_sleeve_authority_sha256=regular.sha256,
        continuous_sleeve_authority_sha256=continuous.sha256,
        economic_risk_authorization_sha256=economic.sha256,
        certified_family_set_sha256="8" * 64,
        canary_authorization_sha256="9" * 64,
        writer_binding_sha256="a" * 64,
    )
    payload = {
        "schema": "EXPERIMENT_MEASUREMENT_CLOCK_STARTED_V2",
        "experiment_id": "ibkr-paper-30d",
        "epoch_id": "AUTONOMY_EPOCH_2",
        "start_utc": horizon_start.isoformat().replace("+00:00", "Z"),
        "end_utc": horizon_end.isoformat().replace("+00:00", "Z"),
        "approved_git_head": "b" * 40,
        "continuation_reason": "OWNER_CONTINUATION",
    }
    with Database.open(tmp_path / "renew-overlap.sqlite3") as db:
        install_successor_schema_v2(db)
        install_continuity_schema_v3(db)
        install_multi_universe_schema_v4(db)
        store = MultiUniverseAuthorityStore(db)
        store.bind(
            target=target,
            sleeve_authorities=(regular, continuous),
            economic_authorization=economic,
        )
        first = _renew_economic_authority_for_horizon(db, payload)
        retry = _renew_economic_authority_for_horizon(db, payload)
        renewed = store.economic_authorization()
        count = db.execute(
            "SELECT COUNT(*) FROM owner_economic_risk_authorization_events"
        ).fetchone()[0]

    assert renewed is not None
    assert renewed.issued_at_utc == horizon_start
    assert renewed.expires_at_utc == horizon_end
    assert renewed.regular_allocation_usd == Decimal("10000")
    assert renewed.extended_allocation_usd == Decimal("10000")
    assert first == retry == renewed.sha256
    assert count == 2


def test_operational_continuation_rejects_wrong_deployed_head(
    tmp_path, monkeypatch
) -> None:
    repo_root = tmp_path / "repo"
    db_path = repo_root / "state" / "ibkr_paper_30d" / "autonomous.sqlite3"
    with Database.open(db_path):
        pass
    monkeypatch.setattr(
        "ibkr_paper_30d.measurement_clock._git_head",
        lambda _: "a" * 40,
    )

    with pytest.raises(
        MeasurementClockError, match="MEASUREMENT_CLOCK_DEPLOYED_HEAD_MISMATCH"
    ):
        continue_measurement_horizon(
            repo_root=repo_root,
            approved_git_head="c" * 40,
            actor_sid="S-1-5-21-owner",
            continuation_reason="OWNER_CONTINUATION",
            expected_account_hash="d" * 64,
            owner_authorized=True,
            broker_time_reader=lambda: START.isoformat(),
        )


def test_operational_continuation_rejects_unbound_account_or_owner(
    tmp_path, monkeypatch
) -> None:
    repo_root = tmp_path / "repo"
    db_path = repo_root / "state" / "ibkr_paper_30d" / "autonomous.sqlite3"
    with Database.open(db_path):
        pass
    identity_path = repo_root / "Secrets" / "expected_paper_account_identity_v1.json"
    identity_path.parent.mkdir(parents=True)
    identity_path.write_text(
        '{"schema":"EXPECTED_PAPER_ACCOUNT_IDENTITY_V1","account_sha256":"'
        + "d" * 64
        + '"}',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "ibkr_paper_30d.measurement_clock._git_head", lambda _: "c" * 40
    )
    monkeypatch.setattr(
        "ibkr_paper_30d.measurement_clock._current_windows_sid",
        lambda: "S-1-5-21-owner",
    )

    with pytest.raises(
        MeasurementClockError, match="MEASUREMENT_CLOCK_ACCOUNT_IDENTITY_MISMATCH"
    ):
        continue_measurement_horizon(
            repo_root=repo_root,
            approved_git_head="c" * 40,
            actor_sid="S-1-5-21-owner",
            continuation_reason="OWNER_CONTINUATION",
            expected_account_hash="f" * 64,
            owner_authorized=True,
            broker_time_reader=lambda: START.isoformat(),
        )

    with pytest.raises(
        MeasurementClockError, match="MEASUREMENT_CLOCK_OWNER_SID_MISMATCH"
    ):
        continue_measurement_horizon(
            repo_root=repo_root,
            approved_git_head="c" * 40,
            actor_sid="S-1-5-21-other",
            continuation_reason="OWNER_CONTINUATION",
            expected_account_hash="d" * 64,
            owner_authorized=True,
            broker_time_reader=lambda: START.isoformat(),
        )


@pytest.mark.parametrize(
    ("authenticated", "paper_session", "authorized", "code"),
    [
        (False, True, True, "BROKER_SESSION_NOT_AUTHENTICATED"),
        (True, False, True, "BROKER_SESSION_NOT_PAPER"),
        (True, True, False, "MEASUREMENT_CLOCK_OWNER_AUTHORIZATION_REQUIRED"),
    ],
)
def test_start_fails_closed_without_paper_time_and_owner_authority(
    tmp_path, authenticated, paper_session, authorized, code
) -> None:
    observation = BrokerTimeObservation(
        server_time_utc=START,
        observed_at_utc=START,
        authenticated=authenticated,
        paper_session=paper_session,
    )
    with Database.open(tmp_path / "clock.sqlite3") as db:
        with pytest.raises(MeasurementClockError, match=code):
            MeasurementClockStore(db).start(
                base_clock=BASE_CLOCK,
                observation=observation,
                approved_git_head="b" * 40,
                actor_sid="S-1-5-21-owner",
                owner_authorized=authorized,
            )


def test_effective_clock_preserves_authority_hash(tmp_path) -> None:
    with Database.open(tmp_path / "clock.sqlite3") as db:
        store = MeasurementClockStore(db)
        store.start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        effective = store.effective(BASE_CLOCK)

    assert effective.start_utc == START
    assert effective.end_utc == START + timedelta(days=30)
    assert effective.event_sha256 == BASE_CLOCK.event_sha256
    assert effective.initial_allocation == Decimal("500")


def test_epoch_clock_store_returns_effective_measurement_horizon(
    tmp_path, monkeypatch
) -> None:
    with Database.open(tmp_path / "clock.sqlite3") as db:
        MeasurementClockStore(db).start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        monkeypatch.setattr(
            "ibkr_paper_30d.successor_clock.clock_for_epoch",
            lambda db, epoch_id, experiment_id: BASE_CLOCK,
        )
        effective = ExperimentClockStore(db).clock_for_epoch("AUTONOMY_EPOCH_2")

    assert effective.start_utc == START
    assert effective.end_utc == START + timedelta(days=30)
    assert effective.event_sha256 == BASE_CLOCK.event_sha256


def test_epoch_projection_reports_measurement_horizon(tmp_path, monkeypatch) -> None:
    with Database.open(tmp_path / "clock.sqlite3") as db:
        MeasurementClockStore(db).start(
            base_clock=BASE_CLOCK,
            observation=_observation(),
            approved_git_head="b" * 40,
            actor_sid="S-1-5-21-owner",
            owner_authorized=True,
        )
        epoch = EpochDefinition(
            epoch_id="AUTONOMY_EPOCH_2",
            status="ACTIVE",
            start_utc=BASE_CLOCK.start_utc,
            end_utc=BASE_CLOCK.end_utc,
            duration_days=30,
            initial_allocation=Decimal("500"),
            baseline_state_event_count=0,
            baseline_cycle_count=0,
            baseline_ledger_event_count=0,
            previous_state_event_sha256=None,
            definition_sha256="c" * 64,
            activation_receipt_sha256="d" * 64,
        )
        store = ExperimentEpochStore(db)
        monkeypatch.setattr(store, "current", lambda: epoch)
        monkeypatch.setattr(
            "ibkr_paper_30d.successor_clock.clock_for_epoch",
            lambda db, epoch_id, experiment_id: BASE_CLOCK,
        )
        projection = store.projection(START + timedelta(days=1))

    assert projection["start_utc"] == "2026-10-28T12:30:00Z"
    assert projection["end_utc"] == "2026-11-27T12:30:00Z"
    assert projection["remaining_days"] == 29
