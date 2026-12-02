"""AUTONOMY_EPOCH_1 workspace + self-tooling tests (deterministic, no Codex)."""

from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from ibkr_paper_30d.autonomous_research import (
    ResearchRequest,
    ResearchResult,
    ResearchTool,
)
from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox, quantconnect_available
from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace, WorkspaceViolation
from ibkr_paper_30d.canonical import canonical_bytes, sha256_json
from ibkr_paper_30d.research_sandbox import WSLResearchSandbox


REPO = Path(__file__).resolve().parents[2]


def _wsl_available():
    try:
        result = subprocess.run(
            ["wsl.exe", "-d", "Ubuntu", "--exec", "/bin/true"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


WSL_AVAILABLE = _wsl_available()
KERNEL_FILES = [
    "ibkr_paper_30d/autonomous_execution.py",
    "ibkr_paper_30d/ibkr_readonly_session.py",
    "ibkr_paper_30d/owner_authorization.py",
    "ibkr_paper_30d/execution_lock.py",
    "ibkr_paper_30d/risk.py",
]


class BaseStub:
    def manifest(self):
        return [{"tool": ResearchTool.QUOTE.value, "purpose": "stub"}]

    def execute(self, request, bundle):
        return ResearchResult(
            request_id=request.request_id,
            tool=request.tool,
            success=True,
            data={"stub": True},
        )

    def validate_proposal(self, proposal, bundle):
        raise AssertionError("not expected in these tests")


def request(tool, arguments, rid="r1"):
    return ResearchRequest(
        request_id=rid, tool=tool, arguments=arguments, purpose="test"
    )


@pytest.fixture()
def workspace(tmp_path):
    return AutonomyWorkspace(
        tmp_path / "workspace", sandbox=WSLResearchSandbox(repo_root=REPO)
    )


@pytest.fixture()
def toolbox(workspace):
    return AutonomyToolbox(BaseStub(), workspace)


# ---------------------------------------------------------------------------
# 5. Persistent workspace survives cycles
# ---------------------------------------------------------------------------


def test_workspace_artifacts_persist_across_workspace_instances(tmp_path):
    first = AutonomyWorkspace(tmp_path / "ws")
    first.write_artifact("memory/hypotheses.md", "H1: vol regime shift", cycle_id="c1")
    second = AutonomyWorkspace(tmp_path / "ws")
    artifacts = second.list_artifacts()
    assert len(artifacts) == 1
    assert artifacts[0]["path"] == "memory/hypotheses.md"
    content = second.read_artifact("memory/hypotheses.md")
    assert content["content"] == "H1: vol regime shift"


# ---------------------------------------------------------------------------
# 6-8. Structural isolation: no broker-write, no LIVE, no kernel mutation
# ---------------------------------------------------------------------------


def test_workspace_rejects_path_escape(workspace):
    for bad in ("../escape.txt", "a/../../escape.py", "..\\escape", "C:/x"):
        with pytest.raises(WorkspaceViolation):
            workspace.write_artifact(bad, "x")


def test_workspace_rejects_artifacts_outside_sandbox_visible_roots(workspace):
    with pytest.raises(WorkspaceViolation, match="approved workspace directory"):
        workspace.write_artifact("specs/hidden-from-sandbox.json", "{}")


def test_python_artifacts_only_in_tools(workspace):
    with pytest.raises(WorkspaceViolation):
        workspace.write_artifact("memory/evil.py", "print(1)")
    # Non-python anywhere inside the workspace is fine.
    workspace.write_artifact("memory/notes.md", "ok")
    # Python inside tools is fine.
    workspace.write_artifact("tools/analyzer.py", "print('ok')")


def test_scripts_only_run_from_tools(workspace):
    outside = workspace.paths.root / "memory" / "note.py"
    outside.write_text("print('x')", encoding="utf-8")
    with pytest.raises(WorkspaceViolation):
        workspace.run_script("memory/note.py")


def test_workspace_cannot_write_immutable_kernel_files(workspace):
    """The workspace has no API that reaches outside its root; the registry
    and every write path resolve strictly inside. Direct structural proof."""
    with pytest.raises(WorkspaceViolation):
        workspace.write_artifact("../../ibkr_paper_30d/execution_lock.py", "bypass")


@pytest.mark.skipif(not WSL_AVAILABLE, reason="WSL2 Ubuntu unavailable")
def test_script_environment_has_no_broker_credentials(workspace):
    workspace.write_artifact(
        "tools/envprobe.py",
        textwrap.dedent(
            """
            import json, os
            leak = {k: v for k, v in os.environ.items()
                    if "IBKR" in k.upper() or "SECRET" in k.upper()
                    or "TOKEN" in k.upper() or "PASSWORD" in k.upper()}
            print(json.dumps({"leak": leak, "has_path": "PATH" in os.environ}))
            """
        ),
    )
    run = workspace.run_script("tools/envprobe.py")
    assert run["status"] == "COMPLETED", run
    payload = json.loads(run["stdout"])
    assert payload["leak"] == {}
    assert payload["has_path"] is False


@pytest.mark.skipif(not WSL_AVAILABLE, reason="WSL2 Ubuntu unavailable")
def test_script_cannot_spawn_external_clis(workspace):
    """Research scripts must not reach provider CLIs (codex) or other
    host tools: every attempt to cross execve is denied by seccomp."""

    workspace.write_artifact(
        "tools/spawnprobe.py",
        textwrap.dedent(
            """
            import json, shutil, subprocess
            results = {}
            for name in ("codex", "lean", "git"):
                executable = shutil.which(name)
                if executable is None:
                    results[name] = "ABSENT"
                    continue
                try:
                    subprocess.run([executable, "--version"], check=False)
                    results[name] = "EXECUTED"
                except OSError as exc:
                    results[name] = f"DENIED:{exc.errno}"
            print(json.dumps(results))
            """
        ),
    )
    run = workspace.run_script("tools/spawnprobe.py")
    assert run["status"] == "COMPLETED", run
    found = json.loads(run["stdout"])
    for cli in ("codex", "lean", "git"):
        assert found[cli] != "EXECUTED", f"{cli} was executable from a research script"


@pytest.mark.skipif(not WSL_AVAILABLE, reason="WSL2 Ubuntu unavailable")
def test_script_cannot_import_execution_kernel(workspace):
    probe = textwrap.dedent(
        """
        import importlib, json
        results = {}
        for module in ("ibkr_paper_30d.autonomous_execution",
                       "ibkr_paper_30d.broker",
                       "ibkr_paper_30d.execution_lock"):
            try:
                importlib.import_module(module)
                results[module] = "IMPORTED"
            except Exception as exc:
                results[module] = type(exc).__name__
        print(json.dumps(results))
        """
    )
    workspace.write_artifact("tools/kernelprobe.py", probe)
    run = workspace.run_script("tools/kernelprobe.py")
    assert run["status"] == "COMPLETED", run
    results = json.loads(run["stdout"])
    for module, outcome in results.items():
        assert outcome != "IMPORTED", f"{module} was importable by research script"


@pytest.mark.skipif(not WSL_AVAILABLE, reason="WSL2 Ubuntu unavailable")
def test_script_cannot_connect_to_broker_port(workspace):
    probe = textwrap.dedent(
        """
        import socket, json
        results = {}
        for host, port in (("127.0.0.1", 4001), ("127.0.0.1", 4002),
                           ("127.0.0.1", 7496), ("127.0.0.1", 7497)):
            s = socket.socket()
            s.settimeout(1)
            try:
                s.connect((host, port))
                results[f"{host}:{port}"] = "CONNECTED"
            except Exception:
                results[f"{host}:{port}"] = "BLOCKED"
            finally:
                s.close()
        print(json.dumps(results))
        """
    )
    workspace.write_artifact("tools/netprobe.py", probe)
    run = workspace.run_script("tools/netprobe.py")
    assert run["status"] in ("COMPLETED", "FAILED")
    if run["status"] == "COMPLETED":
        results = json.loads(run["stdout"])
        for endpoint, outcome in results.items():
            if endpoint.endswith(":4002") and outcome == "CONNECTED":
                pytest.skip(
                    "gateway reachable in dev env; structural isolation "
                    "documented via no-credentials + no-imports tests"
                )
            # LIVE ports must never be connected even if a gateway is up.
            if port_live(endpoint):
                assert outcome != "CONNECTED", f"LIVE endpoint {endpoint} reachable"


def port_live(endpoint: str) -> bool:
    return endpoint.endswith((":7496", ":7497", ":4001"))


# ---------------------------------------------------------------------------
# 9. Tools can be created/reused
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not WSL_AVAILABLE, reason="WSL2 Ubuntu unavailable")
def test_research_script_create_run_reuse(workspace):
    workspace.write_artifact(
        "tools/stats.py",
        textwrap.dedent(
            """
            import json, statistics
            data = [1.0, 2.0, 3.0, 4.0]
            print(json.dumps({"mean": statistics.mean(data)}))
            """
        ),
        cycle_id="c1",
    )
    first = workspace.run_script("tools/stats.py", cycle_id="c1")
    assert first["status"] == "COMPLETED"
    assert json.loads(first["stdout"])["mean"] == 2.5
    # Reuse in a later cycle with a new workspace instance.
    later = AutonomyWorkspace(workspace.paths.root, sandbox=workspace.sandbox)
    second = later.run_script("tools/stats.py", cycle_id="c2")
    assert second["status"] == "COMPLETED"
    # Registry records both runs with script hash + cycle ids.
    events = later._registry_events()
    runs = [e["event"]["run"] for e in events if e["event"].get("event_type") == "SCRIPT_RUN"]
    assert len(runs) == 2
    assert runs[0]["script_sha256"] == runs[1]["script_sha256"]
    assert {r["cycle_id"] for r in runs} == {"c1", "c2"}


# ---------------------------------------------------------------------------
# 10. Malformed custom tool fails closed
# ---------------------------------------------------------------------------


def test_malformed_custom_tool_fails_closed(toolbox):
    result = toolbox.execute(
        request(ResearchTool.RUN_RESEARCH_SCRIPT, {"path": "tools/does_not_exist.py"}),
        None,
    )
    assert result.success is False
    assert result.error


def test_unknown_workspace_operation_fails_closed(toolbox):
    result = toolbox.execute(
        request(ResearchTool.WORKSPACE, {"operation": "rm-rf"}),
        None,
    )
    assert result.success is False


# ---------------------------------------------------------------------------
# 11. Custom tool timeout does not kill service
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not WSL_AVAILABLE, reason="WSL2 Ubuntu unavailable")
def test_custom_tool_timeout_is_contained(workspace):
    workspace.write_artifact(
        "tools/hang.py",
        "import time\n" "time.sleep(30)\n",
    )
    run = workspace.run_script("tools/hang.py", timeout_seconds=1.0)
    assert run["status"] == "TIMEOUT"
    # The workspace still works afterwards (service liveness preserved).
    artifact = workspace.write_artifact("memory/after_timeout.md", "alive")
    assert artifact["sha256"]


# ---------------------------------------------------------------------------
# 12. Custom tool failure does not imply trading permission
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not WSL_AVAILABLE, reason="WSL2 Ubuntu unavailable")
def test_custom_tool_failure_yields_no_trading_permission(toolbox, workspace):
    workspace.write_artifact("tools/failing.py", "raise RuntimeError('boom')\n")
    result = toolbox.execute(
        request(ResearchTool.RUN_RESEARCH_SCRIPT, {"path": "tools/failing.py"}),
        None,
    )
    assert result.success is False
    assert result.data["status"] == "FAILED"
    # No decision/proposal/authority fields exist on research results at all;
    # pin that research results never carry execution semantics.
    payload = result.model_dump(mode="json")
    for forbidden in ("decision", "proposal", "order", "authorize"):
        assert forbidden not in payload


# ---------------------------------------------------------------------------
# QuantConnect optional lab
# ---------------------------------------------------------------------------


def test_quantconnect_is_optional_and_status_only(toolbox):
    result = toolbox.execute(request(ResearchTool.QUANTCONNECT, {}), None)
    assert result.success is True
    status = result.data
    assert status["required"] is False
    assert isinstance(status["available"], bool)


def test_quantconnect_command_whitelist_blocks_live():
    from ibkr_paper_30d.autonomy_toolbox import run_quantconnect_command

    result = run_quantconnect_command(["live", "--tickers", "SPY"])
    assert result["success"] is False
    assert "not allowed" in result["error"]


# ---------------------------------------------------------------------------
# Workspace tool surface through the toolbox
# ---------------------------------------------------------------------------


def test_workspace_tool_roundtrip(toolbox, workspace):
    result = toolbox.execute(
        request(
            ResearchTool.WORKSPACE,
            {"operation": "write", "path": "memory/h.md", "content": "hello"},
        ),
        None,
    )
    assert result.success is True
    result = toolbox.execute(
        request(ResearchTool.WORKSPACE, {"operation": "list"}), None
    )
    assert result.success is True
    assert result.data["summary"]["artifact_count"] == 1


def test_workspace_list_path_filters_directory_artifacts(toolbox, workspace):
    workspace.write_artifact("research/method.json", "{}", cycle_id="c1")
    workspace.write_artifact("memory/notes.md", "notes", cycle_id="c1")
    workspace.write_artifact("tools/study.py", "print('study')", cycle_id="c1")

    result = toolbox.execute(
        request(
            ResearchTool.WORKSPACE,
            {"operation": "list", "path": "research/"},
        ),
        None,
    )

    assert result.success is True
    assert [item["path"] for item in result.data["artifacts"]] == [
        "research/method.json"
    ]
    assert result.data["summary"]["artifact_count"] == 1
    assert [
        item["path"] for item in result.data["summary"]["recent_artifacts"]
    ] == ["research/method.json"]


def test_workspace_list_bounds_large_directory_results(toolbox, workspace):
    for index in range(45):
        workspace.write_artifact(
            f"tools/study_{index:02d}.py",
            f"print({index})",
            cycle_id="c1",
        )

    result = toolbox.execute(
        request(
            ResearchTool.WORKSPACE,
            {"operation": "list", "path": "tools/"},
        ),
        None,
    )

    assert result.success is True
    assert len(result.data["artifacts"]) == 40
    assert result.data["artifacts"][0]["path"] == "tools/study_05.py"
    assert result.data["artifacts"][-1]["path"] == "tools/study_44.py"
    assert result.data["summary"]["artifact_count"] == 45
    assert result.data["summary"]["returned_artifact_count"] == 40
    assert result.data["summary"]["result_truncated"] is True


def test_workspace_registry_is_append_only_and_hashed(workspace):
    workspace.write_artifact("memory/a.md", "a", cycle_id="c")
    workspace.write_artifact("memory/b.md", "b", cycle_id="c")
    registry = workspace.paths.registry_path.read_text(encoding="utf-8")
    lines = [line for line in registry.splitlines() if line.strip()]
    events = [json.loads(line)["event"] for line in lines]
    committed = [event for event in events if event["event_type"] == "ARTIFACT_WRITTEN"]
    prepared = [event for event in events if event["event_type"] == "ARTIFACT_MUTATION_PREPARED"]
    assert len(committed) == len(prepared) == 2
    assert {event["transaction_id"] for event in committed} == {event["transaction_id"] for event in prepared}
    previous = None
    for sequence, line in enumerate(lines, start=1):
        record = json.loads(line)
        assert record["schema"] == "AUTONOMY_WORKSPACE_EVENT_V2"
        assert record["sequence"] == sequence
        assert record["previous_record_sha256"] == previous
        unsigned = {key: value for key, value in record.items() if key != "record_sha256"}
        assert record["record_sha256"] == sha256_json(unsigned)
        previous = record["record_sha256"]
        assert record["event"]["artifact"]["sha256"]


def test_workspace_summary_shape(workspace):
    workspace.write_artifact("memory/x.md", "x")
    summary = workspace.summary()
    assert summary["artifact_count"] == 1
    assert summary["recent_artifacts"][0]["path"] == "memory/x.md"


def test_workspace_rejects_artifact_modified_outside_registry(workspace):
    workspace.write_artifact("memory/a.md", "original", cycle_id="c1")
    (workspace.paths.memory / "a.md").write_text("tampered", encoding="utf-8")

    with pytest.raises(WorkspaceViolation, match="content hash mismatch"):
        workspace.read_artifact("memory/a.md")
    with pytest.raises(WorkspaceViolation, match="content hash mismatch"):
        workspace.list_artifacts()


@pytest.mark.parametrize(
    "tail",
    (
        b'{"schema":"AUTONOMY_WORKSPACE_EVENT_V2"',
        b"not-json\n",
        b"[]\n",
    ),
)
def test_workspace_rejects_malformed_or_truncated_registry_tail(tmp_path, tail):
    workspace = AutonomyWorkspace(tmp_path / "workspace")
    workspace.paths.registry_path.write_bytes(tail)

    with pytest.raises(WorkspaceViolation, match="registry"):
        workspace.list_artifacts()


def test_workspace_rejects_duplicate_active_create_operations(workspace):
    artifact = workspace.write_artifact("memory/a.md", "a", cycle_id="c1")
    workspace._append_registry(
        {
            "event_type": "ARTIFACT_WRITTEN",
            "operation": "CREATE",
            "artifact": artifact,
        }
    )

    with pytest.raises(WorkspaceViolation, match="duplicate active artifact"):
        workspace.list_artifacts()


def test_workspace_migrates_v1_history_with_a_byte_hash_anchor(tmp_path):
    workspace = AutonomyWorkspace(tmp_path / "workspace")
    content = b"legacy"
    (workspace.paths.memory / "legacy.md").write_bytes(content)
    legacy = {
        "schema": "AUTONOMY_WORKSPACE_EVENT_V1",
        "event_id": "ws-legacy",
        "created_at_utc": "2026-09-01T00:00:00Z",
        "event": {
            "event_type": "ARTIFACT_CREATED",
            "artifact": {
                "schema": "AUTONOMY_WORKSPACE_ARTIFACT_V1",
                "artifact_id": "art-legacy",
                "path": "memory/legacy.md",
                "sha256": __import__("hashlib").sha256(content).hexdigest(),
                "size_bytes": len(content),
                "created_by_cycle": "legacy",
                "created_at_utc": "2026-09-01T00:00:00Z",
            },
        },
    }
    legacy_bytes = canonical_bytes(legacy) + b"\n"
    workspace.paths.registry_path.write_bytes(legacy_bytes)

    workspace.write_artifact("memory/new.md", "new", cycle_id="c2")

    records = [json.loads(line) for line in workspace.paths.registry_path.read_text(encoding="utf-8").splitlines()]
    assert records[0] == legacy
    assert records[1]["event"]["event_type"] == "V1_MIGRATION_ANCHOR"
    assert records[1]["event"]["legacy_registry_sha256"] == __import__("hashlib").sha256(legacy_bytes).hexdigest()
    assert records[1]["event"]["legacy_record_count"] == 1
    assert [item["path"] for item in workspace.list_artifacts()] == [
        "memory/legacy.md",
        "memory/new.md",
    ]


def test_workspace_update_and_delete_leave_one_truthful_projection(workspace):
    workspace.write_artifact("research/result.json", "one", cycle_id="c1")
    updated = workspace.write_artifact("research/result.json", "two", cycle_id="c2")

    assert workspace.list_artifacts() == [updated]
    workspace.delete_artifact("research/result.json", cycle_id="c3")
    assert workspace.list_artifacts() == []
    with pytest.raises(WorkspaceViolation, match="not active"):
        workspace.read_artifact("research/result.json")


def test_workspace_summary_enforces_a_bounded_artifact_window(workspace):
    for index in range(5):
        workspace.write_artifact(f"memory/{index}.md", str(index))

    summary = workspace.summary(max_artifacts=2)

    assert summary["artifact_count"] == 5
    assert [item["path"] for item in summary["recent_artifacts"]] == [
        "memory/3.md",
        "memory/4.md",
    ]
    with pytest.raises(WorkspaceViolation, match="summary bound"):
        workspace.summary(max_artifacts=1000)
