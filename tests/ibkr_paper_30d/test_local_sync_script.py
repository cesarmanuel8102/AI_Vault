from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
SYNC_SCRIPT = REPO_ROOT / "SYNC_LOCAL_CODEX_IBKR.ps1"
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
    path.write_text(value, encoding="utf-8")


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
    _write(seed / ".gitignore", "ignored/\n")
    shutil.copyfile(SYNC_SCRIPT, seed / SYNC_SCRIPT.name)
    for relative in REQUIRED_FILES:
        path = seed / relative
        if not path.exists():
            _write(path, f"fixture:{relative}\n")
    _write(seed / "tracked.txt", "base\n")
    _git(seed, "add", ".")
    _git(seed, "commit", "-m", "base")
    base = _git(seed, "rev-parse", "HEAD")
    _git(seed, "remote", "add", "origin", str(origin))
    _git(seed, "push", "-u", "origin", "main")
    _git(origin, "symbolic-ref", "HEAD", "refs/heads/main")
    assert _run(["git", "clone", str(origin), str(canonical)]).returncode == 0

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


def _sync(fixture: dict[str, Path | str], *, expected: str | None = None):
    return _run(
        [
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
            "-SkipTests",
            "-TestMode",
        ]
    )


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
    assert receipt["schema"] == "AI_VAULT_LOCAL_SYNC_RECEIPT_V2"
    assert receipt["tracked_tree_clean_after"] is True
    assert receipt["worktree_has_untracked"] is True
    assert receipt["untracked_count"] == 1
    assert receipt["ignored_count"] == 1
    assert receipt["collision_count"] == 0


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


def test_sync_script_parses_under_windows_powershell_51():
    escaped_script = str(SYNC_SCRIPT).replace("'", "''")
    command = (
        "$errors=$null; [void][System.Management.Automation.Language.Parser]::"
        f"ParseFile('{escaped_script}',[ref]$null,[ref]$errors); "
        "if($errors.Count){$errors | ForEach-Object {$_.ToString()}; exit 1}"
    )
    completed = _run(["powershell.exe", "-NoProfile", "-Command", command])

    assert completed.returncode == 0, completed.stdout
