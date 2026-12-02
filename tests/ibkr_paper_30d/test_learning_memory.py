from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace, WorkspaceViolation


def test_previous_artifact_content_survives_update_and_delete(tmp_path):
    workspace = AutonomyWorkspace(tmp_path / "ws")
    old = workspace.write_artifact("memory/method.md", "first rule")
    workspace.write_artifact("memory/method.md", "second rule")
    workspace.delete_artifact("memory/method.md")
    restarted = AutonomyWorkspace(tmp_path / "ws")
    assert restarted.read_artifact_version("memory/method.md", old["sha256"])["content"] == "first rule"
    with pytest.raises(WorkspaceViolation):
        restarted.read_artifact_version("memory/other.md", old["sha256"])


@pytest.mark.parametrize("operation", ["update", "delete", "create"])
def test_interrupted_memory_mutation_rolls_back_only_prepared_operation(tmp_path, monkeypatch, operation):
    workspace = AutonomyWorkspace(tmp_path / "ws")
    if operation != "create":
        workspace.write_artifact("memory/method.md", "previous")
    append = workspace._append_registry
    def interrupt(event):
        if event["event_type"] in {"ARTIFACT_WRITTEN", "ARTIFACT_DELETED"}:
            raise OSError("simulated interruption after content mutation")
        return append(event)
    monkeypatch.setattr(workspace, "_append_registry", interrupt)
    with pytest.raises(OSError):
        if operation == "delete":
            workspace.delete_artifact("memory/method.md")
        else:
            workspace.write_artifact("memory/method.md", "new bytes")
    restarted = AutonomyWorkspace(tmp_path / "ws")
    if operation == "create":
        assert restarted.list_artifacts() == []
        assert not (restarted.paths.root / "memory/method.md").exists()
    else:
        assert restarted.read_artifact("memory/method.md")["content"] == "previous"


def test_unprepared_tampering_is_not_silently_repaired(tmp_path):
    workspace = AutonomyWorkspace(tmp_path / "ws")
    workspace.write_artifact("memory/method.md", "valid")
    (workspace.paths.root / "memory/method.md").write_text("tampered")
    with pytest.raises(WorkspaceViolation, match="mismatch"):
        AutonomyWorkspace(tmp_path / "ws").read_artifact("memory/method.md")


def test_memory_selection_retains_old_relevant_method_and_is_bounded(tmp_path):
    workspace = AutonomyWorkspace(tmp_path / "ws")
    workspace.write_artifact("memory/spy-breakout.md", "Use the frozen definition to evaluate the next window.")
    for index in range(45):
        workspace.write_artifact(f"research/unrelated-{index}.json", "{}")
    selected = workspace.relevant_summary(terms=["SPY", "breakout"], max_artifacts=4)
    assert len(selected["relevant_artifacts"]) <= 4
    assert selected["relevant_artifacts"][0]["path"] == "memory/spy-breakout.md"
    assert selected["selection_basis"] == "PATH_TERMS_AND_LEARNING_ARTIFACTS_THEN_RECENCY"


def test_model_can_read_registered_previous_version_through_workspace_tool(tmp_path):
    from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox
    from test_autonomy_workspace import BaseStub, request
    from ibkr_paper_30d.autonomous_research import ResearchTool
    workspace = AutonomyWorkspace(tmp_path / "ws")
    old = workspace.write_artifact("memory/method.md", "first")
    workspace.write_artifact("memory/method.md", "second")
    toolbox = AutonomyToolbox(BaseStub(), workspace)
    result = toolbox._workspace(request(ResearchTool.WORKSPACE,
        {"operation": "read_version", "path": "memory/method.md", "sha256": old["sha256"]}), [])
    assert result.success is True
    assert result.data["content"] == "first"


class ScriptMutationSandbox:
    def __init__(self, effect):
        self.effect = effect

    def run(self, *, workspace_root, **kwargs):
        return self.effect(workspace_root)


def change(path, content, operation="CREATED"):
    return {"path": path, "operation": operation, "kind": "file",
            "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)}


def test_script_interruption_cannot_change_committed_memory(tmp_path):
    def effect(root):
        (root / "memory/rule.md").write_text("uncommitted")
        raise OSError("sandbox interrupted")
    workspace = AutonomyWorkspace(tmp_path / "ws", sandbox=ScriptMutationSandbox(effect))
    workspace.write_artifact("tools/test.py", "print('fixture')")
    workspace.write_artifact("memory/rule.md", "committed")
    with pytest.raises(OSError, match="interrupted"):
        workspace.run_script("tools/test.py")
    restarted = AutonomyWorkspace(tmp_path / "ws")
    assert restarted.read_artifact("memory/rule.md")["content"] == "committed"


def test_successful_script_publishes_versioned_text_and_exact_binary_bytes(tmp_path):
    raw = b"\x00\xff\x80binary\r\n"
    def effect(root):
        (root / "memory/new.md").write_bytes(b"remember")
        (root / "datasets/raw.bin").write_bytes(raw)
        (root / "memory/old.md").unlink()
        return {"status": "COMPLETED", "returncode": 0, "generated_artifacts": [
            change("memory/new.md", b"remember"), change("datasets/raw.bin", raw),
            {"path": "memory/old.md", "operation": "DELETED"}]}
    workspace = AutonomyWorkspace(tmp_path / "ws", sandbox=ScriptMutationSandbox(effect))
    workspace.write_artifact("tools/test.py", "print('fixture')")
    old = workspace.write_artifact("memory/old.md", "previous")
    workspace.run_script("tools/test.py")
    restarted = AutonomyWorkspace(tmp_path / "ws")
    digest = hashlib.sha256(b"remember").hexdigest()
    assert restarted.read_artifact_version("memory/new.md", digest)["content"] == "remember"
    assert (restarted.paths.root / "datasets/raw.bin").read_bytes() == raw
    assert restarted.read_artifact_version("memory/old.md", old["sha256"])["content"] == "previous"


def test_failed_script_discards_uncommitted_output_even_with_a_receipt(tmp_path):
    def effect(root):
        (root / "memory/rule.md").write_bytes(b"partial")
        return {"status": "FAILED", "returncode": 1,
                "generated_artifacts": [change("memory/rule.md", b"partial", "MODIFIED")]}
    workspace = AutonomyWorkspace(tmp_path / "ws", sandbox=ScriptMutationSandbox(effect))
    workspace.write_artifact("tools/test.py", "print('fixture')")
    workspace.write_artifact("memory/rule.md", "committed")
    run = workspace.run_script("tools/test.py")
    assert run["status"] == "FAILED"
    assert workspace.read_artifact("memory/rule.md")["content"] == "committed"
