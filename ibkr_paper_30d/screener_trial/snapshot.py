r"""Read-only Day1 snapshot source and frozen production-context builder.

All access to the live database uses URI ``mode=ro``. Writes happen only to
trial outputs in ``D:\AI_VAULT_IBKR_WORKTREES\trial_runs\``.
"""
from __future__ import annotations

import hashlib
import copy
import json
import shutil
import sqlite3
import time as _time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ibkr_paper_30d.trader_invocation import TraderInputBundle


def open_live_ro(path: str | Path) -> sqlite3.Connection:
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=10)
    con.execute("pragma query_only=ON")
    return con


def latest_day1_bundle(live_db: str | Path) -> tuple[TraderInputBundle, dict[str, Any]]:
    con = open_live_ro(live_db)
    try:
        row = con.execute(
            "select bundle_id, decision_cycle_id, payload_json, payload_sha256, created_at_utc "
            "from trader_input_bundles order by created_at_utc desc limit 1"
        ).fetchone()
    finally:
        con.close()
    if row is None:
        raise LookupError("no trader_input_bundles row in live database")
    bundle = TraderInputBundle.model_validate_json(row[2])
    if bundle.sha256 != row[3] or bundle.decision_cycle_id != row[1]:
        raise ValueError("DAY1_BUNDLE_IDENTITY_MISMATCH")
    return bundle, {
        "bundle_id": row[0],
        "decision_cycle_id": row[1],
        "bundle_sha256": row[3],
        "bundle_created_at_utc": row[4],
    }


def pair_eligibility(bundle: TraderInputBundle, now_utc: datetime, *, max_age_s: float = 900) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    try:
        created = datetime.fromisoformat(bundle.utc_timestamp)
        if created.tzinfo is None or now_utc.tzinfo is None:
            raise ValueError("timezone required")
        age_s = (now_utc - created).total_seconds()
        if age_s < 0:
            reasons.append("BUNDLE_FROM_FUTURE")
        elif age_s > max_age_s:
            reasons.append("BUNDLE_TOO_OLD")
    except (TypeError, ValueError):
        reasons.append("BUNDLE_TIMESTAMP_INVALID")
    if bundle.reconciliation_receipt.get("status") != "PASS":
        reasons.append("RECONCILIATION_NOT_PASS")
    if bundle.kill_switch_state != "KILL_SWITCH_CLEAR":
        reasons.append("KILL_SWITCH_NOT_CLEAR")
    if not bundle.market_context_available:
        reasons.append("MARKET_CONTEXT_NOT_AVAILABLE")
    if getattr(bundle, "multi_sleeve_v4_active", False):
        entries = (bundle.multi_sleeve_portfolio or {}).get("entry_eligibility") or {}
        if not any(entries.get(name, {}).get("status") == "PASS"
                   for name in ("REGULAR_SLEEVE", "CONTINUOUS_SLEEVE")):
            reasons.append("NO_ELIGIBLE_SLEEVE")
    return (len(reasons) == 0), reasons


def day1_acted_on(live_db: str | Path, decision_cycle_id: str) -> bool:
    con = open_live_ro(live_db)
    try:
        rows = con.execute(
            "select payload_json from trader_results where decision_cycle_id=? and accepted=1",
            (decision_cycle_id,),
        ).fetchall()
    finally:
        con.close()
    for (raw,) in rows:
        try:
            if json.loads(raw).get("decision") not in {"NO_TRADE", "MONITOR_POSITION"}:
                return True
        except (AttributeError, TypeError, ValueError):
            return True
    return False


def consistent_backup(live_db: str | Path, dest: str | Path, *, drive: str = "C:\\") -> dict[str, Any]:
    src_path = Path(live_db)
    dst_path = Path(dest)
    # Never open an existing destination for writing, even if it is an alias.
    for part in (dst_path.absolute(), *dst_path.absolute().parents):
        if part.is_symlink() or (part.exists() and getattr(part.stat(follow_symlinks=False), "st_file_attributes", 0) & 1024):
            raise ValueError("TRIAL_DESTINATION_LINK_OR_REPARSE_POINT")
    if dst_path.resolve() == src_path.resolve() or dst_path.exists():
        raise ValueError("TRIAL_BACKUP_DESTINATION_EXISTS_OR_ALIASES_SOURCE")
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with dst_path.open("xb"):
        pass
    c_free_before = round(shutil.disk_usage(drive).free / 1e9, 2)
    started = _time.monotonic()
    src = open_live_ro(src_path)
    try:
        dst = sqlite3.connect(str(dst_path), timeout=10)
        try:
            with dst:
                src.backup(dst, pages=-1)
            if dst.execute("pragma integrity_check").fetchall() != [("ok",)]:
                raise ValueError("TRIAL_BACKUP_INTEGRITY_FAILED")
            dst.execute("pragma query_only=ON")
        finally:
            dst.close()
    finally:
        src.close()
    duration_s = round(_time.monotonic() - started, 2)
    return {
        "source": str(src_path.resolve()),
        "destination": str(dst_path.resolve()),
        "bytes": dst_path.stat().st_size,
        "duration_s": duration_s,
        "c_free_gb_before": c_free_before,
        "c_free_gb_after": round(shutil.disk_usage(drive).free / 1e9, 2),
    }


@dataclass(frozen=True)
class FrozenContext:
    bundle_sha256: str
    workspace_sha256: str
    context: dict[str, Any]
    bootstrap: dict[str, Any] | None
    learning_method_definitions: dict[str, Any]
    sha256: str
    meta: dict[str, Any]


def _canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _freeze_hash(bundle_sha256: str, context: dict[str, Any], bootstrap: dict[str, Any] | None,
                 learning_method_definitions: dict[str, Any]) -> str:
    h = hashlib.sha256(bundle_sha256.encode("utf-8"))
    h.update(_canonical_bytes(context))
    h.update(_canonical_bytes(bootstrap))
    h.update(_canonical_bytes(learning_method_definitions))
    return h.hexdigest()


def freeze_context(
    backup_db: str | Path,
    bundle: TraderInputBundle,
    workspace_copy: Path,
    toolbox: Any,
    *,
    builder: Callable[[str, TraderInputBundle, Any], dict[str, Any]] | None = None,
) -> FrozenContext:
    """Build a frozen copy of the production prompt context from a consistent backup.

    ``builder`` is the production context builder. It receives ``(backup_db_path,
    bundle, toolbox)`` and must return a dict with at least ``economic_feedback_policy``,
    ``bootstrap`` and ``learning_method_definitions``. If not supplied, a lightweight
    default builder is used and the caller is expected to label the run as a
    instrumentation-only run (per owner Q3).
    """
    if builder is None:
        def _default_builder(_db: str, _bundle: TraderInputBundle, _toolbox: Any) -> dict[str, Any]:
            return {
                "context": {"economic_feedback_policy": {"status": "DEFAULT_BUILDER", "reason": "no production builder provided"}},
                "bootstrap": None,
                "learning_method_definitions": {},
            }

        builder = _default_builder

    result = builder(str(backup_db), bundle, toolbox)
    if isinstance(result.get("context"), dict):
        context = dict(result["context"])
        bootstrap = result.get("bootstrap")
        learning_method_definitions = result.get("learning_method_definitions") or {}
    else:
        context = dict(result)
        bootstrap = context.pop("bootstrap", None)
        learning_method_definitions = context.pop("learning_method_definitions", context.pop("method_definitions", {}))

    # Capture the workspace state hash from the copy, not the live workspace.
    workspace_sha256 = _workspace_sha256(workspace_copy)
    sha256 = _freeze_hash(bundle.sha256, context, bootstrap, learning_method_definitions)
    sha256 = hashlib.sha256((sha256 + workspace_sha256).encode("utf-8")).hexdigest()

    return FrozenContext(
        bundle_sha256=bundle.sha256,
        workspace_sha256=workspace_sha256,
        context=context,
        bootstrap=bootstrap,
        learning_method_definitions=learning_method_definitions,
        sha256=sha256,
        meta={"workspace_copy": str(workspace_copy.resolve()), "builder_keys": sorted(result.keys())},
    )


def _workspace_sha256(path: Path) -> str:
    h = hashlib.sha256()
    if path.exists():
        for parent in (path.absolute(), *path.absolute().parents):
            if parent.is_symlink() or (parent.exists() and getattr(parent.stat(follow_symlinks=False), "st_file_attributes", 0) & 1024):
                raise ValueError("TRIAL_WORKSPACE_LINK")
        for p in sorted(path.rglob("*")):
            if p.is_symlink() or getattr(p.stat(follow_symlinks=False), "st_file_attributes", 0) & 1024:
                raise ValueError("TRIAL_WORKSPACE_LINK")
            if p.is_file():
                relative = p.relative_to(path).as_posix().encode("utf-8")
                content = p.read_bytes()
                h.update(len(relative).to_bytes(8, "big") + relative)
                h.update(len(content).to_bytes(8, "big") + hashlib.sha256(content).digest())
    return h.hexdigest()


def apply_frozen_context(provider: Any, frozen: FrozenContext, *, advisory: list[dict[str, Any]] | None = None) -> None:
    context = copy.deepcopy(frozen.context)
    context.pop("advisory_candidate_screen", None)
    if advisory is not None:
        context["advisory_candidate_screen"] = copy.deepcopy(advisory)
    provider.workspace_context = context
    provider.first_process_bootstrap = copy.deepcopy(frozen.bootstrap)
    provider.learning_method_definitions = copy.deepcopy(frozen.learning_method_definitions)
    provider.learning_budget_refresher = None
