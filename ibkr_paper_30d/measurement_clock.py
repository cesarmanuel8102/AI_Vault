"""Owner-authorized economic horizon layered over immutable epoch authority."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from .canonical import sha256_json
from .experiment_control import ExperimentClock
from .persistence import Database
from .repositories import EventRepository
from .successor_clock import (
    BrokerTimeObservation,
    SuccessorClockError,
    validate_broker_time_observation,
)


SCHEMA = "EXPERIMENT_MEASUREMENT_CLOCK_STARTED_V1"
CONTINUATION_SCHEMA = "EXPERIMENT_MEASUREMENT_CLOCK_STARTED_V2"
EVENT_TYPE = "EXPERIMENT_MEASUREMENT_CLOCK_STARTED"
EXPERIMENT_ID = "ibkr-paper-30d"
_GIT_HEAD = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class MeasurementClockError(RuntimeError):
    pass


def _renew_economic_authority_for_horizon(
    db: Database, payload: dict[str, Any]
) -> str:
    """Bind the unchanged economic policy to the appended measurement horizon."""

    from .multi_universe_authority import (
        MultiUniverseAuthorityError,
        MultiUniverseAuthorityStore,
    )

    store = MultiUniverseAuthorityStore(db)
    current = store.economic_authorization()
    if current is None:
        raise MeasurementClockError("MEASUREMENT_CLOCK_ECONOMIC_AUTHORITY_MISSING")
    start = _parse(payload.get("start_utc"))
    end = _parse(payload.get("end_utc"))
    amendment_id = "measurement-horizon-" + sha256_json(payload)[:24]
    if (
        current.authorization_id == amendment_id
        and current.expires_at_utc == end
        and start <= current.issued_at_utc < end
    ):
        return current.sha256
    if current.issued_at_utc <= start and current.expires_at_utc >= end:
        return current.sha256
    renewed = current.model_copy(
        update={
            "authorization_id": amendment_id,
            "issued_at_utc": max(start, current.expires_at_utc),
            "expires_at_utc": end,
        }
    )
    try:
        with db.transaction():
            receipt = store.renew_economic_horizon_in_transaction(
                amendment_id=amendment_id,
                economic_authorization=renewed,
            )
    except MultiUniverseAuthorityError as exc:
        raise MeasurementClockError(
            "MEASUREMENT_CLOCK_ECONOMIC_AUTHORITY_RENEWAL_FAILED"
        ) from exc
    return receipt.economic_risk_authorization_sha256


def _git_head(repo_root: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise MeasurementClockError("MEASUREMENT_CLOCK_GIT_HEAD_UNAVAILABLE") from exc
    head = completed.stdout.strip().lower()
    if not _GIT_HEAD.fullmatch(head):
        raise MeasurementClockError("MEASUREMENT_CLOCK_GIT_HEAD_INVALID")
    return head


def _current_windows_sid() -> str:
    try:
        completed = subprocess.run(
            ["whoami", "/user", "/fo", "csv", "/nh"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise MeasurementClockError("MEASUREMENT_CLOCK_OWNER_SID_UNAVAILABLE") from exc
    match = re.search(r"S-\d(?:-\d+)+", completed.stdout, re.IGNORECASE)
    if match is None:
        raise MeasurementClockError("MEASUREMENT_CLOCK_OWNER_SID_UNAVAILABLE")
    return match.group(0)


def _format(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse(value: object) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise MeasurementClockError("MEASUREMENT_CLOCK_TIMESTAMP_INVALID") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise MeasurementClockError("MEASUREMENT_CLOCK_TIMESTAMP_INVALID")
    return parsed.astimezone(timezone.utc)


class MeasurementClockStore:
    def __init__(self, db: Database, experiment_id: str = EXPERIMENT_ID) -> None:
        self.db = db
        self.experiment_id = experiment_id

    def _payloads(self) -> list[dict[str, Any]]:
        rows = self.db.execute(
            "SELECT payload_json,payload_sha256 FROM state_events "
            "WHERE event_type=? ORDER BY sequence",
            (EVENT_TYPE,),
        ).fetchall()
        payloads: list[dict[str, Any]] = []
        for index, row in enumerate(rows):
            try:
                payload = json.loads(str(row[0]))
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise MeasurementClockError("MEASUREMENT_CLOCK_CORRUPT") from exc
            expected_schema = SCHEMA if index == 0 else CONTINUATION_SCHEMA
            if (
                not isinstance(payload, dict)
                or payload.get("schema") != expected_schema
                or sha256_json(payload) != str(row[1])
            ):
                raise MeasurementClockError("MEASUREMENT_CLOCK_HASH_MISMATCH")
            if index > 0:
                previous = payloads[-1]
                if (
                    payload.get("previous_measurement_payload_sha256")
                    != sha256_json(previous)
                    or payload.get("prior_end_utc") != previous.get("end_utc")
                    or not str(payload.get("continuation_reason") or "").strip()
                ):
                    raise MeasurementClockError("MEASUREMENT_CLOCK_CHAIN_INVALID")
            payloads.append(payload)
        return payloads

    def _payload(self) -> dict[str, Any] | None:
        payloads = self._payloads()
        return payloads[-1] if payloads else None

    def load(self, base_clock: ExperimentClock) -> ExperimentClock | None:
        payload = self._payload()
        if payload is None:
            return None
        if (
            payload.get("schema") not in {SCHEMA, CONTINUATION_SCHEMA}
            or payload.get("experiment_id") != self.experiment_id
            or payload.get("epoch_id") != base_clock.epoch_id
            or payload.get("base_clock_event_sha256") != base_clock.event_sha256
            or int(payload.get("duration_days", 0)) != 30
            or payload.get("owner_authorized") is not True
            or payload.get("paper_session") is not True
            or payload.get("broker_time_authenticated") is not True
        ):
            raise MeasurementClockError("MEASUREMENT_CLOCK_BINDING_MISMATCH")
        start = _parse(payload.get("start_utc"))
        end = _parse(payload.get("end_utc"))
        if end - start != timedelta(days=30):
            raise MeasurementClockError("MEASUREMENT_CLOCK_DURATION_INVALID")
        return replace(base_clock, start_utc=start, end_utc=end, duration_days=30)

    def present(self) -> bool:
        return self._payload() is not None

    def effective(self, base_clock: ExperimentClock) -> ExperimentClock:
        return self.load(base_clock) or base_clock

    def start(
        self,
        *,
        base_clock: ExperimentClock,
        observation: BrokerTimeObservation,
        approved_git_head: str,
        actor_sid: str,
        owner_authorized: bool,
        continuation_reason: str | None = None,
    ) -> ExperimentClock:
        if owner_authorized is not True:
            raise MeasurementClockError(
                "MEASUREMENT_CLOCK_OWNER_AUTHORIZATION_REQUIRED"
            )
        if not actor_sid.strip():
            raise MeasurementClockError("MEASUREMENT_CLOCK_OWNER_INVALID")
        if not _GIT_HEAD.fullmatch(approved_git_head):
            raise MeasurementClockError("MEASUREMENT_CLOCK_GIT_HEAD_INVALID")
        if (
            base_clock.experiment_id != self.experiment_id
            or not base_clock.epoch_id
            or not re.fullmatch(r"[0-9a-f]{64}", base_clock.event_sha256)
        ):
            raise MeasurementClockError("MEASUREMENT_CLOCK_BASE_AUTHORITY_INVALID")
        try:
            start = validate_broker_time_observation(
                self.db, observation, require_prior=False
            )
        except SuccessorClockError as exc:
            raise MeasurementClockError(str(exc)) from exc
        initial_payload = {
            "schema": SCHEMA,
            "experiment_id": self.experiment_id,
            "epoch_id": base_clock.epoch_id,
            "base_clock_event_sha256": base_clock.event_sha256,
            "start_utc": _format(start),
            "end_utc": _format(start + timedelta(days=30)),
            "duration_days": 30,
            "initial_allocation": str(base_clock.initial_allocation),
            "approved_git_head": approved_git_head,
            "actor_sid": actor_sid,
            "owner_authorized": True,
            "start_authority": "BROKER_SERVER_TIME",
            "broker_time_authenticated": observation.authenticated,
            "paper_session": observation.paper_session,
            "observed_at_utc": _format(observation.observed_at_utc),
            "economic_state_policy": "CARRY_FORWARD_WITHOUT_RESET",
        }
        with self.db.transaction():
            existing = self._payload()
            append_payload: dict[str, Any] | None
            if existing is not None:
                if existing == initial_payload or (
                    existing.get("schema") == CONTINUATION_SCHEMA
                    and existing.get("approved_git_head") == approved_git_head
                    and existing.get("continuation_reason") == continuation_reason
                    and existing.get("actor_sid") == actor_sid
                ):
                    append_payload = None
                else:
                    prior_end = _parse(existing.get("end_utc"))
                    if start < prior_end:
                        if continuation_reason:
                            raise MeasurementClockError(
                                "MEASUREMENT_CLOCK_CONTINUATION_OVERLAP"
                            )
                        raise MeasurementClockError("MEASUREMENT_CLOCK_CONFLICT")
                    if not str(continuation_reason or "").strip():
                        raise MeasurementClockError(
                            "MEASUREMENT_CLOCK_CONTINUATION_REASON_REQUIRED"
                        )
                    append_payload = {
                        **initial_payload,
                        "schema": CONTINUATION_SCHEMA,
                        "previous_measurement_payload_sha256": sha256_json(existing),
                        "prior_end_utc": existing["end_utc"],
                        "continuation_reason": str(continuation_reason),
                    }
            else:
                if continuation_reason is not None:
                    raise MeasurementClockError(
                        "MEASUREMENT_CLOCK_CONTINUATION_WITHOUT_PRIOR"
                    )
                append_payload = initial_payload
            if append_payload is not None:
                EventRepository(self.db).append(EVENT_TYPE, append_payload)
        loaded = self.load(base_clock)
        if loaded is None:
            raise MeasurementClockError("MEASUREMENT_CLOCK_PERSISTENCE_FAILED")
        return loaded


def continue_measurement_horizon(
    *,
    repo_root: Path,
    approved_git_head: str,
    actor_sid: str,
    continuation_reason: str,
    expected_account_hash: str,
    owner_authorized: bool,
    broker_time_reader: Callable[[], str] | None = None,
    observed_at_factory: Callable[[], datetime] | None = None,
) -> dict[str, Any]:
    """Append one owner-authorized horizon using authenticated PAPER time.

    The existing economic ledger is deliberately preserved.  This operation
    only appends a new measurement horizon after the previous one has expired.
    """

    root = Path(repo_root).resolve()
    approved_head = approved_git_head.strip().lower()
    account_hash = expected_account_hash.strip().lower()
    if owner_authorized is not True:
        raise MeasurementClockError(
            "MEASUREMENT_CLOCK_OWNER_AUTHORIZATION_REQUIRED"
        )
    if not _GIT_HEAD.fullmatch(approved_head):
        raise MeasurementClockError("MEASUREMENT_CLOCK_GIT_HEAD_INVALID")
    if not _SHA256.fullmatch(account_hash):
        raise MeasurementClockError("MEASUREMENT_CLOCK_ACCOUNT_HASH_INVALID")
    if _git_head(root) != approved_head:
        raise MeasurementClockError("MEASUREMENT_CLOCK_DEPLOYED_HEAD_MISMATCH")
    db_path = root / "state" / "ibkr_paper_30d" / "autonomous.sqlite3"
    if not db_path.is_file():
        raise MeasurementClockError("MEASUREMENT_CLOCK_DATABASE_MISSING")
    from .ibkr_readonly_session import ExpectedPaperIdentityStore

    identity_path = root / "Secrets" / "expected_paper_account_identity_v1.json"
    try:
        persisted_account_hash = ExpectedPaperIdentityStore(identity_path).load_hash()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise MeasurementClockError(
            "MEASUREMENT_CLOCK_PERSISTED_ACCOUNT_IDENTITY_INVALID"
        ) from exc
    if persisted_account_hash != account_hash:
        raise MeasurementClockError("MEASUREMENT_CLOCK_ACCOUNT_IDENTITY_MISMATCH")
    if _current_windows_sid().casefold() != actor_sid.strip().casefold():
        raise MeasurementClockError("MEASUREMENT_CLOCK_OWNER_SID_MISMATCH")

    with Database.open(db_path) as db:
        from .successor_clock import clock_for_epoch
        from .successor_epoch import (
            _validated_authorization_payload,
            current_epoch_definition,
        )

        current = current_epoch_definition(db)
        if current is None:
            raise MeasurementClockError("MEASUREMENT_CLOCK_ACTIVE_EPOCH_MISSING")
        persisted_authority = _validated_authorization_payload(
            db,
            epoch_id=current.epoch_id,
            definition_sha256=current.definition_sha256,
        )
        if (
            str(persisted_authority.get("actor_sid") or "").casefold()
            != actor_sid.strip().casefold()
            or persisted_authority.get("authorization_state") != "AUTHORIZED"
        ):
            raise MeasurementClockError(
                "MEASUREMENT_CLOCK_PERSISTED_OWNER_AUTHORITY_MISMATCH"
            )
        base_clock = clock_for_epoch(db, current.epoch_id)
        if db.connection.in_transaction:
            raise MeasurementClockError("MEASUREMENT_CLOCK_BROKER_QUERY_IN_TRANSACTION")

        if broker_time_reader is None:
            from .ibkr_research_tools import IBKRResearchToolbox

            toolbox = IBKRResearchToolbox(
                host="127.0.0.1",
                port=4002,
                client_id_min=19897,
                client_id_max=19897,
                timeout_seconds=12.0,
                expected_account_hash=account_hash,
                persistent_session=False,
            )
            broker_time_reader = toolbox.broker_server_time_utc

        server_time = broker_time_reader()
        observed_at = (
            observed_at_factory()
            if observed_at_factory is not None
            else datetime.now(timezone.utc)
        )
        observation = BrokerTimeObservation(
            server_time_utc=server_time,
            observed_at_utc=observed_at,
            authenticated=True,
            paper_session=True,
        )
        store = MeasurementClockStore(db)
        effective = store.start(
            base_clock=base_clock,
            observation=observation,
            approved_git_head=approved_head,
            actor_sid=actor_sid,
            owner_authorized=True,
            continuation_reason=continuation_reason,
        )
        payload = store._payload()
        if payload is None or payload.get("schema") != CONTINUATION_SCHEMA:
            raise MeasurementClockError("MEASUREMENT_CLOCK_CONTINUATION_NOT_PERSISTED")
        economic_authorization_sha256 = _renew_economic_authority_for_horizon(
            db, payload
        )
        return {
            "status": "MEASUREMENT_HORIZON_CONTINUED",
            **payload,
            "measurement_payload_sha256": sha256_json(payload),
            "economic_authorization_sha256": economic_authorization_sha256,
            "effective_start_utc": _format(effective.start_utc),
            "effective_end_utc": _format(effective.end_utc),
        }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ibkr_paper_30d.measurement_clock"
    )
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--approved-head", required=True)
    parser.add_argument("--actor-sid", required=True)
    parser.add_argument("--continuation-reason", required=True)
    parser.add_argument("--expected-account-hash", required=True)
    parser.add_argument("--owner-authorized", action="store_true")
    args = parser.parse_args(argv)
    receipt = continue_measurement_horizon(
        repo_root=args.repo_root,
        approved_git_head=args.approved_head,
        actor_sid=args.actor_sid,
        continuation_reason=args.continuation_reason,
        expected_account_hash=args.expected_account_hash,
        owner_authorized=args.owner_authorized,
    )
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
