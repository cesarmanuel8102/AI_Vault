from __future__ import annotations

import json
import hashlib
from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess

import pytest

from ibkr_paper_30d.kernel_manifest import (
    DYNAMIC_ROOT_ROLES,
    POWERSHELL_ROOT_ROLES,
    PYTHON_ROOT_ROLES,
    build_kernel_manifest,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
SYNC_SCRIPT = REPO_ROOT / "SYNC_LOCAL_CODEX_IBKR.ps1"
pytestmark = pytest.mark.skipif(
    os.name != "nt" or not shutil.which("powershell.exe"),
    reason="requires Windows PowerShell 5.1",
)
REQUIRED_FILES = (
    "CODEX_HANDOFF_AUTONOMOUS_IBKR_V1.md",
    "CODEX_IBKR_AUTONOMOUS_RESEARCH_V1.md",
    "IBKR_PREREQUISITE_FINALIZATION_RUNBOOK.md",
    "FINALIZE_IBKR_PREREQUISITES.ps1",
    "RUN_IBKR_MARKET_DATA_GATE.ps1",
    "ibkr_paper_30d/autonomous_research.py",
    "ibkr_paper_30d/ibkr_research_tools.py",
    "ibkr_paper_30d/autonomous_execution.py",
    "ibkr_paper_30d/autonomous_runtime.py",
    "ibkr_paper_30d/autonomous_state.py",
    "ibkr_paper_30d/autonomous_service.py",
    "ibkr_paper_30d/experiment_ledger.py",
    "EXTERNAL_AUDIT_REMEDIATION_V1.md",
    "ibkr_paper_30d/runtime_integrity.py",
    "ibkr_paper_30d/experiment_control.py",
    "ibkr_paper_30d/prerequisite_tools.py",
    "IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json",
)


def _environment() -> dict[str, str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_CONFIG_")
    }
    environment["AI_VAULT_LOCAL_SYNC_TEST_MODE"] = "1"
    return environment


def _run(arguments: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        arguments,
        cwd=cwd,
        env=_environment(),
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )


def _git(repo: Path, *arguments: str) -> str:
    completed = _run(["git", *arguments], cwd=repo)
    assert completed.returncode == 0, completed.stdout
    return completed.stdout.strip()


def _write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def _sqlite_logical_identity(path: Path) -> str:
    digest = hashlib.sha256()

    def feed(value: object) -> None:
        if value is None:
            data = b"n"
        elif isinstance(value, bytes):
            data = b"b" + value
        elif isinstance(value, int):
            data = b"i" + str(value).encode("ascii")
        elif isinstance(value, float):
            data = b"f" + struct.pack(">d", value)
        else:
            data = b"s" + str(value).encode("utf-8", "surrogatepass")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)

    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro&immutable=1", uri=True)) as connection:
        schema = connection.execute(
            "SELECT type,name,tbl_name,COALESCE(sql,'') "
            "FROM sqlite_schema ORDER BY type,name"
        ).fetchall()
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_schema WHERE type='table' "
                "AND (name = 'sqlite_sequence' OR name NOT GLOB 'sqlite_*') ORDER BY name"
            )
        ]
        feed(json.dumps(schema, separators=(",", ":"), default=str))
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            feed(table)
            cursor = connection.execute(f"SELECT rowid,* FROM {quoted} ORDER BY rowid")
            count = 0
            for row in cursor:
                for value in row:
                    feed(value)
                count += 1
            feed(count)
    return digest.hexdigest()


@pytest.fixture()
def sync_repository(tmp_path: Path) -> dict[str, Path | str]:
    origin = tmp_path / "origin.git"
    seed = tmp_path / "seed"
    canonical = tmp_path / "canonical"
    receipts = tmp_path / "receipts"
    assert _run(["git", "init", "--bare", str(origin)]).returncode == 0
    assert _run(["git", "init", "-b", "main", str(seed)]).returncode == 0
    _git(seed, "config", "user.email", "day1-sync-test@example.invalid")
    _git(seed, "config", "user.name", "Day1 Sync Test")
    _git(seed, "config", "core.autocrlf", "false")
    _write(seed / ".gitignore", "ignored/\n")
    shutil.copyfile(SYNC_SCRIPT, seed / SYNC_SCRIPT.name)
    for relative in (
        *REQUIRED_FILES, *PYTHON_ROOT_ROLES, *DYNAMIC_ROOT_ROLES, *POWERSHELL_ROOT_ROLES
    ):
        path = seed / relative
        if not path.exists():
            _write(path, f"# fixture:{relative}\n")
    for name in ("__init__.py", "canonical.py", "kernel_manifest.py", "runtime_provenance.py"):
        relative = Path("ibkr_paper_30d") / name
        shutil.copyfile(REPO_ROOT / relative, seed / relative)
    _write(seed / "tracked.txt", "base\n")
    _git(seed, "add", ".")
    manifest_path = seed / "IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json"
    _write(manifest_path, json.dumps(build_kernel_manifest(seed)) + "\n")
    _git(seed, "add", manifest_path.name)
    _git(seed, "commit", "-m", "base")
    base = _git(seed, "rev-parse", "HEAD")
    _git(seed, "remote", "add", "origin", str(origin))
    _git(seed, "push", "-u", "origin", "main")
    _git(origin, "symbolic-ref", "HEAD", "refs/heads/main")
    assert _run([
        "git", "clone", "-c", "core.autocrlf=false", str(origin), str(canonical)
    ]).returncode == 0

    _git(seed, "switch", "-c", "integration")
    _write(seed / "tracked.txt", "target\n")
    _git(seed, "add", "tracked.txt")
    _git(seed, "commit", "-m", "target")
    target = _git(seed, "rev-parse", "HEAD")
    _git(seed, "push", "-u", "origin", "integration")
    return {
        "origin": origin,
        "seed": seed,
        "canonical": canonical,
        "receipts": receipts,
        "base": base,
        "target": target,
    }


def _sync(
    fixture: dict[str, Path | str],
    *,
    expected: str | None = None,
    skip_tests: bool = True,
    fail_after_checkout: bool = False,
    fail_after_receipt: bool = False,
    fail_receipt_invalidation: bool = False,
    backup_manifest: Path | None = None,
):
    arguments = [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SYNC_SCRIPT),
            "-RepoRoot",
            str(fixture["canonical"]),
            "-Branch",
            "integration",
            "-ExpectedHead",
            expected or str(fixture["target"]),
            "-ReceiptRoot",
            str(fixture["receipts"]),
            "-TestMode",
        ]
    if skip_tests:
        arguments.append("-SkipTests")
    if fail_after_checkout:
        arguments.append("-TestFailAfterCheckout")
    if fail_after_receipt:
        arguments.append("-TestFailAfterReceipt")
    if fail_receipt_invalidation:
        arguments.append("-TestFailReceiptInvalidation")
    if backup_manifest is not None:
        arguments.extend(
            [
                "-StateBackupManifest",
                str(backup_manifest),
                "-RequireBackupEvidenceInTestMode",
            ]
        )
    return _run(arguments)


def _backup_manifest(
    fixture: dict[str, Path | str],
    *,
    backup_is_source: bool = False,
    backup_filename: str = "autonomous-backup.sqlite3",
    created_at_utc: str = "2000-01-01T00:00:00Z",
    wal: bool = False,
) -> Path:
    canonical = fixture["canonical"]
    assert isinstance(canonical, Path)
    source = canonical / "state" / "ibkr_paper_30d" / "autonomous.sqlite3"
    source.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(source)) as connection, connection:
        if wal:
            assert connection.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
        connection.execute(
            "CREATE TABLE evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, value TEXT NOT NULL)"
        )
        connection.execute("INSERT INTO evidence(value) VALUES ('preserve')")
    backup = source if backup_is_source else canonical.parent / backup_filename
    if not backup_is_source:
        shutil.copyfile(source, backup)
    backup_sha256 = hashlib.sha256(backup.read_bytes()).hexdigest()
    source_identity = _sqlite_logical_identity(source)
    backup_identity = _sqlite_logical_identity(backup)
    manifest = canonical.parent / "backup-manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "schema": "DAY1_SQLITE_CONSISTENT_BACKUP_V2",
                "created_at_utc": created_at_utc,
                "source": str(source),
                "source_size": source.stat().st_size,
                "source_identity_sha256": source_identity,
                "backup": str(backup),
                "backup_size": backup.stat().st_size,
                "backup_sha256": backup_sha256,
                "backup_identity_sha256": backup_identity,
                "integrity_check": "ok",
            }
        ),
        encoding="utf-8",
    )
    return manifest


def test_sync_preflight_allows_unrelated_untracked_and_ignored_operational_files(
    sync_repository,
):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    untracked = canonical / "state" / "ibkr_paper_30d" / "autonomous.sqlite3"
    ignored = canonical / "ignored" / "runtime.bin"
    _write(untracked, "state-bytes")
    _write(ignored, "ignored-bytes")

    completed = _sync(sync_repository)

    assert completed.returncode == 0, completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == sync_repository["target"]
    assert untracked.read_text(encoding="utf-8") == "state-bytes"
    assert ignored.read_text(encoding="utf-8") == "ignored-bytes"
    receipt = json.loads(
        (Path(sync_repository["receipts"]) / "local_repository_sync_receipt.json").read_text(
            encoding="utf-8-sig"
        )
    )
    assert receipt["schema"] == "AI_VAULT_LOCAL_SYNC_RECEIPT_V3"
    assert receipt["tracked_tree_clean_after"] is True
    assert receipt["worktree_has_untracked"] is True
    assert receipt["untracked_count_before"] == 1
    assert receipt["untracked_count_after"] == 1
    assert receipt["untracked_inventory_sha256_before"] == receipt[
        "untracked_inventory_sha256_after"
    ]
    assert receipt["ignored_count_before"] == 1
    assert receipt["ignored_count_after"] == 1
    assert receipt["ignored_inventory_sha256_before"] == receipt[
        "ignored_inventory_sha256_after"
    ]
    assert receipt["sqlite_material_count_before"] == 1
    assert receipt["sqlite_material_count_after"] == 1
    assert receipt["sqlite_material_metadata_sha256_before"] == receipt[
        "sqlite_material_metadata_sha256_after"
    ]
    assert receipt["collision_count"] == 0
    assert receipt["runtime_provenance"]["approved_commit"] == sync_repository["target"]
    assert Path(receipt["runtime_provenance"]["verified_repo_root"]).resolve() == canonical.resolve()
    assert Path(receipt["kernel_manifest_verification"]["verified_repo_root"]).resolve() == canonical.resolve()
    assert receipt["runtime_provenance"]["material_sha256"] == receipt[
        "candidate_runtime_provenance"
    ]["material_sha256"]
    assert receipt["kernel_manifest_verification"]["actual_sha256"] == receipt[
        "candidate_kernel_manifest_verification"
    ]["actual_sha256"]
    assert receipt["candidate_kernel_manifest_verification"]["verified_repo_root"] == receipt[
        "candidate_runtime_provenance"
    ]["verified_repo_root"]
    assert receipt["candidate_runtime_provenance"]["verified_repo_root"] != str(canonical)


@pytest.mark.parametrize("flag", ["--assume-unchanged", "--skip-worktree"])
def test_sync_rejects_hidden_runtime_edit_before_advancing(sync_repository, flag):
    canonical = Path(sync_repository["canonical"])
    seed = Path(sync_repository["seed"])
    relative = "ibkr_paper_30d/autonomous_research.py"
    assert _git(seed, "rev-parse", f"{sync_repository['base']}:{relative}") == _git(
        seed, "rev-parse", f"{sync_repository['target']}:{relative}"
    )
    _git(canonical, "update-index", flag, relative)
    _write(canonical / relative, "# unapproved local edit\n")
    assert _git(canonical, "status", "--porcelain=v1", "--untracked-files=no") == ""

    completed = _sync(sync_repository)

    assert completed.returncode != 0
    assert "LOCAL_SYNC_BLOCKED_HIDDEN_INDEX_STATE" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == sync_repository["base"]
    assert (canonical / relative).read_text(encoding="utf-8") == "# unapproved local edit\n"
    assert not (Path(sync_repository["receipts"]) / "local_repository_sync_receipt.json").exists()


def test_sync_rolls_back_when_canonical_runtime_has_an_unapproved_source(sync_repository):
    canonical = Path(sync_repository["canonical"])
    receipts = Path(sync_repository["receipts"])
    unexpected = canonical / "ibkr_paper_30d" / "unapproved_local.py"
    _write(unexpected, "# preserved local source\n")
    assert _git(canonical, "status", "--porcelain=v1", "--untracked-files=no") == ""

    completed = _sync(sync_repository)

    assert completed.returncode != 0
    assert "LOCAL_SYNC_ROLLED_BACK_AFTER_FAILURE" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == sync_repository["base"]
    assert unexpected.read_text(encoding="utf-8") == "# preserved local source\n"
    assert not (receipts / "local_repository_sync_receipt.json").exists()
    failure, = receipts.glob("local_repository_sync_incomplete-*.json")
    evidence = json.loads(failure.read_text(encoding="utf-8-sig"))
    assert evidence["status"] == "ROLLED_BACK"
    assert "unapproved runtime source: ibkr_paper_30d/unapproved_local.py" in evidence["failure"]


@pytest.mark.parametrize("staged", [False, True])
def test_sync_blocks_tracked_changes_before_ref_mutation(sync_repository, staged):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")
    _write(canonical / "tracked.txt", "dirty\n")
    if staged:
        _git(canonical, "add", "tracked.txt")

    completed = _sync(sync_repository)

    assert completed.returncode != 0
    assert "LOCAL_SYNC_BLOCKED_TRACKED_TREE" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original


def test_sync_blocks_divergent_canonical_and_target_before_switch(sync_repository):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    _git(canonical, "config", "user.email", "day1-sync-test@example.invalid")
    _git(canonical, "config", "user.name", "Day1 Sync Test")
    _write(canonical / "tracked.txt", "canonical-divergence\n")
    _git(canonical, "add", "tracked.txt")
    _git(canonical, "commit", "-m", "canonical divergence")
    original = _git(canonical, "rev-parse", "HEAD")

    completed = _sync(sync_repository)

    assert completed.returncode != 0
    compact_output = "".join(completed.stdout.split())
    assert "LOCAL_SYNC_BLOCKED_NON_FAST_FORWARD" in compact_output
    assert f"CURRENT={original}" in compact_output
    assert f"TARGET={sync_repository['target']}" in compact_output
    assert f"MERGE_BASE={sync_repository['base']}" in compact_output
    assert _git(canonical, "rev-parse", "HEAD") == original


def test_sync_blocks_ignored_target_collision(sync_repository):
    seed = sync_repository["seed"]
    canonical = sync_repository["canonical"]
    assert isinstance(seed, Path) and isinstance(canonical, Path)
    collision = canonical / "ignored" / "collision.txt"
    _write(collision, "preserve-me\n")
    _write(seed / "ignored" / "collision.txt", "target-data\n")
    _git(seed, "add", "-f", "ignored/collision.txt")
    _git(seed, "commit", "-m", "tracked collision")
    target = _git(seed, "rev-parse", "HEAD")
    _git(seed, "push", "origin", "integration")

    completed = _sync(sync_repository, expected=target)

    assert completed.returncode != 0
    assert "LOCAL_SYNC_BLOCKED_PATH_COLLISION" in completed.stdout
    assert "ignored/collision.txt" in completed.stdout
    assert collision.read_text(encoding="utf-8") == "preserve-me\n"
    assert _git(canonical, "rev-parse", "HEAD") == sync_repository["base"]


def test_sync_requires_remote_tip_to_equal_expected_head(sync_repository):
    completed = _sync(sync_repository, expected=str(sync_repository["base"]))

    assert completed.returncode != 0
    assert "LOCAL_SYNC_BLOCKED_REMOTE_HEAD_MISMATCH" in completed.stdout


def test_sync_validation_failure_does_not_advance_canonical_checkout(sync_repository):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")

    completed = _sync(sync_repository, skip_tests=False)

    assert completed.returncode != 0
    assert "LOCAL_VALIDATION_FAILED" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original
    assert not (Path(sync_repository["receipts"]) / "local_repository_sync_receipt.json").exists()


def test_sync_rolls_back_safe_post_checkout_failure(sync_repository):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")

    completed = _sync(sync_repository, fail_after_checkout=True)

    assert completed.returncode != 0
    assert "LOCAL_SYNC_ROLLED_BACK_AFTER_FAILURE" in completed.stdout
    assert "TEST_INJECTED_POST_CHECKOUT_FAILURE" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original
    failures = list(Path(sync_repository["receipts"]).glob("local_repository_sync_incomplete-*.json"))
    assert len(failures) == 1
    assert json.loads(failures[0].read_text(encoding="utf-8-sig"))["status"] == "ROLLED_BACK"


def test_sync_invalidates_pass_receipts_when_post_receipt_failure_rolls_back(
    sync_repository,
):
    canonical = sync_repository["canonical"]
    receipts = Path(sync_repository["receipts"])
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")

    completed = _sync(sync_repository, fail_after_receipt=True)

    assert completed.returncode != 0
    assert "LOCAL_SYNC_ROLLED_BACK_AFTER_FAILURE" in completed.stdout
    assert "TEST_INJECTED_POST_RECEIPT_FAILURE" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original
    assert not (receipts / "local_repository_sync_receipt.json").exists()
    assert len(list(receipts.glob("*.json.invalidated-*"))) == 2
    failures = list(receipts.glob("local_repository_sync_incomplete-*.json"))
    assert len(failures) == 1
    assert json.loads(failures[0].read_text(encoding="utf-8-sig"))["status"] == "ROLLED_BACK"


def test_receipt_invalidation_failure_cannot_prevent_rollback(sync_repository):
    canonical = sync_repository["canonical"]
    receipts = Path(sync_repository["receipts"])
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")

    completed = _sync(
        sync_repository,
        fail_after_receipt=True,
        fail_receipt_invalidation=True,
    )

    assert completed.returncode != 0
    assert "LOCAL_SYNC_ROLLED_BACK_AFTER_FAILURE" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original
    assert not (receipts / "local_repository_sync_receipt.json").exists()
    failures = list(receipts.glob("local_repository_sync_incomplete-*.json"))
    assert len(failures) == 1
    evidence = json.loads(failures[0].read_text(encoding="utf-8-sig"))
    assert evidence["status"] == "ROLLED_BACK"
    assert any(
        "TEST_INJECTED_RECEIPT_INVALIDATION_FAILURE" in reason
        for reason in evidence["receipt_invalidation_errors"]
    )
    for receipt_path in receipts.glob("*.json"):
        payload = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
        assert payload.get("status") != "PASS"


def test_sync_rejects_backup_manifest_that_points_to_canonical_database(
    sync_repository,
):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")
    manifest = _backup_manifest(
        sync_repository,
        backup_is_source=True,
        created_at_utc=datetime.now(timezone.utc).isoformat(),
    )

    completed = _sync(sync_repository, backup_manifest=manifest)

    assert completed.returncode != 0
    assert "CONSISTENT_STATE_BACKUP_VERIFICATION_FAILED" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original


def test_sync_rejects_backup_manifest_whose_backup_is_a_hardlink(sync_repository):
    canonical = Path(sync_repository["canonical"])
    manifest = _backup_manifest(
        sync_repository,
        created_at_utc=datetime.now(timezone.utc).isoformat(),
    )
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    backup = Path(payload["backup"])
    backup.unlink()
    os.link(payload["source"], backup)

    completed = _sync(sync_repository, backup_manifest=manifest)

    assert completed.returncode != 0
    assert "SQLITE_BACKUP_ALIASES_SOURCE" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == sync_repository["base"]
    assert not (Path(sync_repository["receipts"]) / "local_repository_sync_receipt.json").exists()


def test_sync_rejects_stale_backup_manifest(sync_repository):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")
    manifest = _backup_manifest(sync_repository)

    completed = _sync(sync_repository, backup_manifest=manifest)

    assert completed.returncode != 0
    assert "CONSISTENT_STATE_BACKUP_VERIFICATION_FAILED" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original


@pytest.mark.parametrize("wal", [False, True], ids=["rollback-journal", "wal"])
def test_sync_accepts_fresh_independently_verified_backup(sync_repository, wal):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    manifest = _backup_manifest(
        sync_repository,
        backup_filename="autonomous-backup#state%23.sqlite3",
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        wal=wal,
    )

    completed = _sync(sync_repository, backup_manifest=manifest)

    assert completed.returncode == 0, completed.stdout
    receipt = json.loads(
        (Path(sync_repository["receipts"]) / "local_repository_sync_receipt.json").read_text(
            encoding="utf-8-sig"
        )
    )
    assert receipt["consistent_state_backup"]["integrity_check"] == "ok"
    assert receipt["consistent_state_backup"]["source_identity_sha256"] == receipt[
        "consistent_state_backup"
    ]["backup_identity_sha256"]


def test_sync_rejects_backup_with_different_table_content(sync_repository):
    canonical = sync_repository["canonical"]
    assert isinstance(canonical, Path)
    original = _git(canonical, "rev-parse", "HEAD")
    manifest_path = _backup_manifest(
        sync_repository,
        created_at_utc=datetime.now(timezone.utc).isoformat(),
    )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    backup = Path(manifest["backup"])
    connection = sqlite3.connect(backup)
    try:
        connection.execute("UPDATE evidence SET value='different'")
        connection.commit()
    finally:
        connection.close()
    manifest["backup_size"] = backup.stat().st_size
    manifest["backup_sha256"] = hashlib.sha256(backup.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    completed = _sync(sync_repository, backup_manifest=manifest_path)

    assert completed.returncode != 0
    assert "CONSISTENT_STATE_BACKUP_IDENTITY_MISMATCH" in completed.stdout
    assert _git(canonical, "rev-parse", "HEAD") == original


def test_sync_script_parses_under_windows_powershell_51():
    escaped_script = str(SYNC_SCRIPT).replace("'", "''")
    command = (
        "$errors=$null; [void][System.Management.Automation.Language.Parser]::"
        f"ParseFile('{escaped_script}',[ref]$null,[ref]$errors); "
        "if($errors.Count){$errors | ForEach-Object {$_.ToString()}; exit 1}"
    )
    completed = _run(["powershell.exe", "-NoProfile", "-Command", command])

    assert completed.returncode == 0, completed.stdout
