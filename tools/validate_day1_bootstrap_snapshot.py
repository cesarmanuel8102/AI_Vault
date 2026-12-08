"""Read-only candidate bootstrap proof on an existing independent SQLite snapshot.

This is an offline diagnostic. It never constructs or invokes a model provider,
broker client, executor, or production workspace, and never emits raw bundle
contents. No database copy is created. The raw builder output is used only for
a byte/equality comparison; it is not sent to any provider.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sqlite3
import stat
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider
from ibkr_paper_30d.autonomous_runtime import build_request
from ibkr_paper_30d.autonomy_bootstrap import AutonomyBootstrapBuilder, MAX_BOOTSTRAP_BYTES
from ibkr_paper_30d.canonical import canonical_bytes, sha256_json
from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.trader_invocation import TraderInputBundle


def _check_path(path: Path) -> None:
    for item in (path.absolute(), *path.absolute().parents):
        if item.is_symlink() or (
            item.exists() and getattr(item.stat(follow_symlinks=False), "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024)
        ):
            raise ValueError("SNAPSHOT_LINK_OR_REPARSE_POINT")


def _snapshot_material(root: Path) -> tuple[Path, tuple[Path, ...]]:
    _check_path(root)
    root = root.resolve(strict=True)
    for protected in (Path(r"C:\AI_VAULT_IBKR").resolve(),
                      Path(r"C:\ProgramData\CodexIBKR").resolve()):
        if root == protected or protected in root.parents or root in protected.parents:
            raise ValueError("OPERATIONAL_PATH_FORBIDDEN")
    source = root / "context.sqlite3"
    _check_path(source)
    if not source.is_file() or source.stat().st_nlink != 1:
        raise ValueError("INDEPENDENT_CONTEXT_COPY_REQUIRED")
    wal, shm, journal = (Path(str(source) + suffix) for suffix in ("-wal", "-shm", "-journal"))
    for item in (wal, shm, journal):
        _check_path(item)
        if item.exists() and (not item.is_file() or item.stat().st_nlink != 1):
            raise ValueError("SNAPSHOT_SIDECAR_NOT_INDEPENDENT")
    # A nonempty WAL or any rollback journal can contain relevant pages.
    # This tool never checkpoints, repairs, deletes or ignores those files.
    if journal.exists() or (wal.exists() and wal.stat().st_size != 0):
        raise ValueError("SNAPSHOT_HAS_SIDECAR")
    if wal.exists() or shm.exists():
        if (os.name != "nt" or not (wal.exists() and shm.exists())
                or shm.stat().st_size < 32768 or shm.stat().st_size % 32768):
            raise ValueError("SNAPSHOT_HAS_SIDECAR")
        # Only the checkpointed-main-file case can proceed, under the actual
        # Windows write/delete exclusion acquired below.
        return source, (source, wal, shm)
    return source, (source,)


@contextmanager
def _stable_snapshot(root: Path):
    source, files = _snapshot_material(root)
    with ExitStack() as stack:
        if os.name == "nt":
            import pywintypes
            import win32con
            import win32file
            # Mandatory Windows share modes (not advisory locking): any
            # existing writable/delete handle or writable mapping conflicts.
            # OPEN_EXISTING never creates, truncates or replaces a file.
            for path in files:
                try:
                    handle = win32file.CreateFile(
                        str(path), win32con.GENERIC_READ, win32con.FILE_SHARE_READ,
                        None, win32con.OPEN_EXISTING,
                        0x00200000, None,  # Win32 FILE_FLAG_OPEN_REPARSE_POINT
                    )
                except pywintypes.error as exc:
                    raise ValueError("SNAPSHOT_WRITE_EXCLUSION_UNAVAILABLE") from exc
                stack.callback(handle.Close)
                info = win32file.GetFileInformationByHandle(handle)
                # BY_HANDLE_FILE_INFORMATION: attributes and link count.
                if info[0] & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024) or info[7] != 1:
                    raise ValueError("SNAPSHOT_FILE_HANDLE_NOT_INDEPENDENT")
            mode = "WINDOWS_WRITE_DELETE_DENIED_IMMUTABLE_READ"
        else:
            # Residual sidecars have already been rejected on this platform.
            # The existing independent closed-copy contract is unchanged.
            mode = "CLOSED_COPY_IMMUTABLE_READ"
        # Recheck *after* acquiring every handle; never assume the initial
        # directory observations remained valid while acquiring them.
        if _snapshot_material(root) != (source, files):
            raise ValueError("SNAPSHOT_FILESET_CHANGED")
        def evidence():
            return {p.name: {"size_bytes": p.stat().st_size,
                             "sha256": _digest(p)} for p in files}
        before = evidence()
        if len(files) == 3 and before[files[1].name]["size_bytes"] != 0:
            raise ValueError("SNAPSHOT_HAS_SIDECAR")
        yield source, before, mode
        if _snapshot_material(root) != (source, files) or evidence() != before:
            raise ValueError("SNAPSHOT_CHANGED_DURING_VALIDATION")

def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _size(value):
    return len(canonical_bytes(value))


def _resolve(root, pointer):
    if not isinstance(pointer, str) or not pointer.startswith("#/"):
        raise ValueError("INVALID_REFERENCE_POINTER")
    for part in pointer[2:].split("/"):
        root = root[part]
    return root


def _expand_bootstrap(bootstrap, full_bundle, locations):
    expanded = copy.deepcopy(bootstrap)
    binding = expanded.pop("bundle_reference_binding", None)
    if not isinstance(binding, dict) or binding.get("bundle_sha256") != sha256_json(full_bundle):
        raise ValueError("BOOTSTRAP_BINDING_MISMATCH")
    if set(binding["values"]) != set(locations):
        raise ValueError("BOOTSTRAP_REFERENCE_REGISTRY_MISMATCH")
    allowed = {
        "#/first_process_bootstrap/current_state/subledger": "experiment_subledger_snapshot",
        "#/first_process_bootstrap/current_state/multi_sleeve_authority/portfolio": "multi_sleeve_portfolio",
        "#/first_process_bootstrap/current_state/multi_sleeve_authority/contract_ownership": "contract_ownership_snapshot",
        "#/first_process_bootstrap/current_state/multi_sleeve_authority/product_capabilities": "product_capability_snapshot",
    }
    for location in locations:
        if location not in allowed:
            raise ValueError("UNEXPECTED_BOOTSTRAP_REFERENCE")
        parts = location.split("/")[2:]
        parent = expanded
        for part in parts[:-1]:
            parent = parent[part]
        field = allowed[location]
        ref = parent[parts[-1]]
        if ref != {"$ref": "#/bundle/" + field}:
            raise ValueError("BOOTSTRAP_REFERENCE_TARGET_MISMATCH")
        if sha256_json(full_bundle[field]) != binding["values"][location]:
            raise ValueError("BOOTSTRAP_REFERENCE_HASH_MISMATCH")
        parent[parts[-1]] = copy.deepcopy(full_bundle[field])
    return expanded


def _fixed(value):
    result = copy.deepcopy(value)
    for key, data in result["continuity"].items():
        if isinstance(data, list):
            result["continuity"][key] = []
    return result


def validate_snapshot(snapshot_root: Path, *, expected_db_sha256: str, expected_bundle_sha256: str):
    with _stable_snapshot(Path(snapshot_root)) as (source, files_before, mode):
        before = files_before[source.name]["sha256"]
        if before != expected_db_sha256.lower():
            raise ValueError("SNAPSHOT_FILE_HASH_MISMATCH")
        result = _validate_immutable_snapshot(source, before, expected_bundle_sha256)
    # The context manager has closed the SQLite reader, verified all bytes
    # again, and released the share-mode guards before a PASS is returned.
    result["snapshot_access"] = {
        "mode": mode,
        "wal_bytes": files_before.get(source.name + "-wal", {}).get("size_bytes"),
        "files": files_before,
        "files_unchanged": True,
    }
    return result


def _validate_immutable_snapshot(source, before, expected_bundle_sha256):
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro&immutable=1", uri=True)) as con:
        con.execute("PRAGMA query_only=ON")
        con.execute("BEGIN")
        row = con.execute(
            "SELECT decision_cycle_id,payload_json,payload_sha256 FROM trader_input_bundles "
            "WHERE payload_sha256=?", (expected_bundle_sha256.lower(),)
        ).fetchone()
        if row is None:
            raise ValueError("EXPECTED_BUNDLE_NOT_FOUND")
        bundle = TraderInputBundle.model_validate_json(row[1])
        full_bundle = bundle.model_dump(mode="json")
        if bundle.sha256 != row[2] or bundle.decision_cycle_id != row[0]:
            raise ValueError("SNAPSHOT_BUNDLE_HASH_MISMATCH")
        manifest = IBKRResearchToolbox.manifest(None)
        toolbox = SimpleNamespace(workspace=None, manifest=lambda: manifest)
        db = Database(con)
        class RawDiagnosticBuilder(AutonomyBootstrapBuilder):
            @staticmethod
            def _fit(payload):
                return payload

        # Capture the exact pre-fit input without introducing a new bootstrap
        # implementation. The original raw data is never used as a live prompt.
        with patch("ibkr_paper_30d.autonomy_bootstrap.compact_bootstrap_bundle_duplicates",
                   side_effect=lambda value, _bundle: value):
            raw = RawDiagnosticBuilder(db).build(bundle=bundle, toolbox=toolbox, execute_paper=False)
        if _size(_fixed(raw)) <= MAX_BOOTSTRAP_BYTES:
            raise ValueError("EXPECTED_FIXED_FIELD_OVERFLOW_NOT_REPRODUCED")
        compact = AutonomyBootstrapBuilder(db).build(bundle=bundle, toolbox=toolbox, execute_paper=False)
        if _size(compact) > MAX_BOOTSTRAP_BYTES:
            raise ValueError("BOOTSTRAP_LIMIT_EXCEEDED")
        request = build_request(bundle, model="gpt-5.6-sol", reasoning_effort="max",
                                experiment_id="offline-bootstrap-snapshot",
                                timeout_seconds=180, trigger="OFFLINE_BOOTSTRAP_VALIDATION")
        prompt_results = []
        for deduplicate in (False, True):
            payload = CodexAutonomousCLIProvider._prompt_payload(
                request, bundle, [], manifest, first_process_bootstrap=compact,
                deduplicate_context=deduplicate)
            if payload["bundle"] != full_bundle:
                raise ValueError("PROMPT_BUNDLE_NOT_PRESERVED")
            registry = payload.get("model_context_references") or {}
            locations = [loc for loc in registry.get("reference_locations", [])
                         if loc.startswith("#/first_process_bootstrap/")]
            if _expand_bootstrap(payload["first_process_bootstrap"], full_bundle, locations) != raw:
                raise ValueError("BOOTSTRAP_EXACT_EXPANSION_MISMATCH")
            if payload["mandate"]["objective"] != "Maximize terminal experimental PAPER equity over the remaining experiment horizon.":
                raise ValueError("MANDATE_CHANGED")
            if compact["permissions"]["order_authority"] != "DISABLED":
                raise ValueError("OFFLINE_ORDER_AUTHORITY_INVALID")
            if payload["prompt_context_compaction"]["final_bytes"] != _size(payload):
                raise ValueError("PROMPT_SIZE_RECEIPT_MISMATCH")
            prompt_results.append({"deduplicate": deduplicate, "rendered_prompt_bytes": _size(payload),
                                   "bootstrap_references": len(locations),
                                   "exact_expansion": True, "bundle_preserved": True,
                                   "compaction_omissions": payload["prompt_context_compaction"]["omitted_payloads"]})
        result = {
            "schema": "DAY1_BOOTSTRAP_OFFLINE_SNAPSHOT_PROOF_V1",
            "status": "PASS",
            "scope": "FIXED_FIELDS_AND_DB_CONTINUITY_NO_WORKSPACE_OR_FULL_ECONOMIC_CONTEXT",
            "bundle_sha256": bundle.sha256,
            "database_sha256": before,
            "limit_bytes": MAX_BOOTSTRAP_BYTES,
            "raw_fixed_bytes": _size(_fixed(raw)),
            "compact_fixed_bytes": _size(_fixed(compact)),
            "raw_bootstrap_bytes": _size(raw),
            "compact_bootstrap_bytes": _size(compact),
            "bootstrap_bytes_saved": _size(raw)-_size(compact),
            "retained_history_counts": {key: len(value) for key, value in raw["continuity"].items()
                                        if isinstance(value, list)},
            "prompt_results": prompt_results,
            "actual_model_calls": 0, "actual_broker_calls": 0,
            "order_authority": "DISABLED",
        }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-root", required=True, type=Path)
    parser.add_argument("--expected-db-sha256", required=True)
    parser.add_argument("--expected-bundle-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        result = validate_snapshot(args.snapshot_root, expected_db_sha256=args.expected_db_sha256,
                                   expected_bundle_sha256=args.expected_bundle_sha256)
    except (ValueError, OSError, RuntimeError, sqlite3.Error) as exc:
        # A failed diagnostic still emits a machine-readable blocker. Do not
        # dump arbitrary exception text (it can contain local data).
        reason = str(exc)
        print(json.dumps({
            "schema": "DAY1_BOOTSTRAP_OFFLINE_SNAPSHOT_PROOF_V1",
            "status": "BLOCK",
            "reason_code": reason if re.fullmatch(r"[A-Z0-9_]+", reason) else "SNAPSHOT_VALIDATION_FAILED",
            "error_type": type(exc).__name__,
            "actual_model_calls": 0, "actual_broker_calls": 0,
        }, sort_keys=True, indent=2))
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
