from __future__ import annotations

from contextlib import closing
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sqlite3
import subprocess
import sys

import pytest

from test_local_sync_script import SYNC_SCRIPT, _git, sync_repository


def _embedded_code(variable: str) -> str:
    script = SYNC_SCRIPT.read_text(encoding="utf-8")
    return re.search(rf"\${variable} = @'\n(.*?)\n'@", script, re.DOTALL)[1]


@pytest.fixture
def backup_verifier(tmp_path):
    script = tmp_path / "verify_backup.py"
    script.write_text(_embedded_code("Code"), encoding="utf-8")
    return script


def _verify_backup(verifier, source, backup, result):
    return subprocess.run(
        [sys.executable, str(verifier), str(source), str(backup), str(result)],
        capture_output=True,
        text=True,
        check=False,
    )


def _create_database(path, table="autonomous_ledger_events", value="approved"):
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            f"CREATE TABLE {table}(sequence INTEGER PRIMARY KEY AUTOINCREMENT, value TEXT)"
        )
        connection.execute(f"INSERT INTO {table}(value) VALUES (?)", (value,))


def test_backup_verifier_rejects_canonical_database_hardlink(tmp_path, backup_verifier):
    source = tmp_path / "canonical.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    result = tmp_path / "result.json"
    _create_database(source)
    os.link(source, backup)

    completed = _verify_backup(backup_verifier, source, backup, result)

    assert completed.returncode != 0
    assert "SQLITE_BACKUP_ALIASES_SOURCE" in completed.stderr
    assert not result.exists()


def test_backup_verifier_fails_closed_when_file_identity_is_unavailable(
    tmp_path, backup_verifier, monkeypatch
):
    source = tmp_path / "canonical.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    result = tmp_path / "result.json"
    _create_database(source)
    shutil.copyfile(source, backup)

    def unavailable(*_args):
        raise OSError("file identity unavailable")

    monkeypatch.setattr(Path, "samefile", unavailable)
    monkeypatch.setattr(sys, "argv", [str(backup_verifier), str(source), str(backup), str(result)])

    with pytest.raises(OSError, match="file identity unavailable"):
        runpy.run_path(str(backup_verifier), run_name="__main__")
    assert not result.exists()


@pytest.mark.parametrize(
    ("backup_name", "decoy_name"),
    [("backup#state.sqlite3", "backup"), ("backup%23state.sqlite3", "backup#state.sqlite3")],
    ids=["URI-fragment", "URI-percent-escape"],
)
def test_backup_verifier_reads_requested_path_with_uri_reserved_character(
    tmp_path, backup_verifier, backup_name, decoy_name
):
    source = tmp_path / "source.sqlite3"
    backup = tmp_path / backup_name
    result = tmp_path / "result.json"
    _create_database(source)
    _create_database(backup, value="different")
    shutil.copyfile(source, tmp_path / decoy_name)

    completed = _verify_backup(backup_verifier, source, backup, result)

    assert completed.returncode == 0, completed.stderr
    identity = json.loads(result.read_text(encoding="utf-8"))
    assert identity["backup_integrity_check"] == "ok"
    assert identity["backup_identity_sha256"] != identity["source_identity_sha256"]


@pytest.mark.parametrize(
    ("table", "change"),
    [
        (
            "autonomous_ledger_events",
            "UPDATE sqlite_sequence SET seq=1000 WHERE name='autonomous_ledger_events'",
        ),
        ("sqliteData", "UPDATE sqliteData SET value='different'"),
    ],
    ids=["sqlite_sequence", "application-table-with-sqlite-prefix"],
)
def test_backup_identity_changes_with_persistent_data(tmp_path, backup_verifier, table, change):
    source = tmp_path / "source.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    result = tmp_path / "result.json"
    _create_database(source, table=table)
    shutil.copyfile(source, backup)
    with closing(sqlite3.connect(backup)) as connection, connection:
        connection.execute(change)

    completed = _verify_backup(backup_verifier, source, backup, result)

    assert completed.returncode == 0, completed.stderr
    identity = json.loads(result.read_text(encoding="utf-8"))
    assert identity["backup_integrity_check"] == "ok"
    assert identity["backup_identity_sha256"] != identity["source_identity_sha256"]


def test_backup_verifier_matches_independent_copies_at_reserved_paths(tmp_path, backup_verifier):
    source = tmp_path / "canonical#state%.sqlite3"
    backup = tmp_path / "backup%23#state.sqlite3"
    result = tmp_path / "result.json"
    _create_database(source)
    shutil.copyfile(source, backup)
    original = source.read_bytes()

    completed = _verify_backup(backup_verifier, source, backup, result)

    assert completed.returncode == 0, completed.stderr
    identity = json.loads(result.read_text(encoding="utf-8"))
    assert identity["backup_integrity_check"] == "ok"
    assert identity["backup_identity_sha256"] == identity["source_identity_sha256"]
    assert source.read_bytes() == backup.read_bytes() == original


def _verify_provenance(candidate, head, canonical):
    return subprocess.run(
        [sys.executable, "-B", "-c", _embedded_code("VerificationCode"), head, str(canonical)],
        cwd=candidate,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "relative",
    [
        "ibkr_paper_30d/autonomous_research.py",
        "RUN_IBKR_MARKET_DATA_GATE.ps1",
        "IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json",
    ],
    ids=["runtime", "kernel", "manifest"],
)
def test_provenance_verifier_checks_canonical_bytes_when_git_status_is_clean(
    tmp_path, sync_repository, relative
):
    seed = Path(sync_repository["seed"])
    canonical = Path(sync_repository["canonical"])
    candidate = tmp_path / "candidate"
    head = str(sync_repository["target"])
    _git(seed, "worktree", "add", "--detach", str(candidate), head)
    _git(canonical, "fetch", "origin")
    _git(canonical, "checkout", "--detach", head)
    matching = _verify_provenance(candidate, head, canonical)
    assert matching.returncode == 0, matching.stderr
    report = json.loads(matching.stdout)
    assert report["kernel"]["verified"] is True
    assert report["runtime"]["gate_status"] == "PASS"

    target = canonical / relative
    _git(canonical, "update-index", "--assume-unchanged", relative)
    target.write_bytes(target.read_bytes() + b"\n")
    assert target.read_bytes() != (candidate / relative).read_bytes()
    assert _git(canonical, "status", "--porcelain=v1", "--untracked-files=no") == ""

    completed = _verify_provenance(candidate, head, canonical)

    assert completed.returncode != 0, completed.stdout
    assert report["kernel"]["verified_repo_root"] == str(canonical.resolve())
    assert report["runtime"]["verified_repo_root"] == str(canonical.resolve())
