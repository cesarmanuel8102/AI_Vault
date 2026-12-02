from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace, WorkspaceViolation
from ibkr_paper_30d.broker_writer_capability import describe


class RecordingSandbox:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.scripts: list[bytes] = []

    def run(
        self,
        *,
        workspace_root: Path,
        script_relative: str,
        arguments: tuple[str, ...],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        self.scripts.append((workspace_root / script_relative).read_bytes())
        self.calls.append(
            {
                "workspace_root": workspace_root,
                "script_relative": script_relative,
                "arguments": arguments,
                "timeout_seconds": timeout_seconds,
            }
        )
        return {
            "schema": "RESEARCH_SANDBOX_RUN_V1",
            "status": "COMPLETED",
            "returncode": 0,
            "elapsed_ms": 1,
            "stdout": "sandboxed\n",
            "stderr": "",
            "resource_usage": {},
            "generated_artifacts": [],
            "failure_reason": None,
        }


def test_workspace_delegates_script_execution_to_sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sandbox = RecordingSandbox()
    workspace = AutonomyWorkspace(tmp_path / "workspace", sandbox=sandbox)
    workspace.write_artifact("tools/probe.py", "print('sandboxed')\n")

    def owner_context_execution_forbidden(*_: Any, **__: Any) -> Any:
        raise AssertionError("Owner-context subprocess execution is forbidden")

    monkeypatch.setattr(subprocess, "run", owner_context_execution_forbidden)
    result = workspace.run_script(
        "tools/probe.py",
        arguments=["alpha", "beta"],
        timeout_seconds=12,
    )

    assert result["status"] == "COMPLETED"
    assert result["stdout"] == "sandboxed\n"
    assert len(sandbox.calls) == 1
    staged_root = sandbox.calls[0]["workspace_root"]
    assert staged_root != workspace.paths.root.resolve()
    assert staged_root.parent == workspace.paths.root.resolve()
    assert not staged_root.exists()
    assert sandbox.scripts == [b"print('sandboxed')\n"]
    assert workspace.read_artifact("tools/probe.py")["content"] == "print('sandboxed')\n"
    assert sandbox.calls == [
        {
            "workspace_root": staged_root,
            "script_relative": "tools/probe.py",
            "arguments": ("alpha", "beta"),
            "timeout_seconds": 12.0,
        }
    ]


def test_workspace_has_no_owner_context_execution_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = AutonomyWorkspace(tmp_path / "workspace")
    workspace.write_artifact("tools/probe.py", "print('unsafe')\n")

    def owner_context_execution_forbidden(*_: Any, **__: Any) -> Any:
        raise AssertionError("Owner-context subprocess execution attempted")

    monkeypatch.setattr(subprocess, "run", owner_context_execution_forbidden)

    with pytest.raises(WorkspaceViolation, match="secure research sandbox unavailable"):
        workspace.run_script("tools/probe.py")


def test_sandbox_receipt_never_carries_broker_write_authority(tmp_path: Path) -> None:
    sandbox = RecordingSandbox()
    workspace = AutonomyWorkspace(tmp_path / "workspace", sandbox=sandbox)
    workspace.write_artifact("tools/probe.py", "print('ok')\n")

    result = workspace.run_script("tools/probe.py")

    serialized = str(result).lower()
    for forbidden in (
        "placeorder",
        "cancelorder",
        "reqglobalcancel",
        "order_authority",
        "authorize",
    ):
        assert forbidden not in serialized


def test_continuity_launch_cannot_install_schema_and_uses_explicit_factories() -> None:
    source = Path("ibkr_paper_30d/day1_launch.py").read_text(encoding="utf-8")
    assert "install_continuity_schema_v3" not in source
    for factory in (
        "broker_write_coordinator_factory=create_broker_write_coordinator",
        "model_executor_factory=create_model_executor",
        "critical_alert_reporter_factory=create_critical_alert_reporter",
        "authoritative_writer_factory=create_authoritative_writer",
        "continuity_watchdog_factory=create_continuity_watchdog",
    ):
        assert factory in source


def test_broker_writer_capability_harness_is_connection_free_by_default() -> None:
    receipt = describe()
    assert receipt["default_mode"] == "DESCRIBE_ONLY"
    assert receipt["connections_performed"] == 0
    assert receipt["writes_performed"] == 0
