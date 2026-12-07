"""Reconstruct production-derived evidence on a private SQLite/workspace copy.

This is a diagnostic, not proof that the effective live CLI prompt is identical.
No provider, network, broker adapter or executable workspace backend is created.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from ibkr_paper_30d.autonomy_bootstrap import AutonomyBootstrapBuilder
from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace
from ibkr_paper_30d.learning_cache import cached_economic_projection, model_evidence_projection
from ibkr_paper_30d.learning_evaluation import build_learning_context, learning_state
from ibkr_paper_30d.decision_diagnostics import build_advisory_prior_comparison, build_economic_learning_projection
from ibkr_paper_30d.economic_feedback import build_economic_feedback_policy
from ibkr_paper_30d.reporting import build_advisory_prior_report, build_economic_learning_report
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.screener_trial.snapshot import _workspace_sha256


def reconstruct_context(backup_db, bundle, workspace_copy, *, isolated_root, manifest):
    root = Path(isolated_root).resolve(strict=True)
    db_path = Path(backup_db)
    ws_path = Path(workspace_copy)
    # The caller must create an exclusive output directory and a consistent copy.
    # Reject aliases, operational paths, and existing linked files in the copy.
    for path in (db_path, ws_path):
        if root not in path.resolve(strict=True).parents:
            raise ValueError("CONTEXT_NOT_INSIDE_ISOLATED_ROOT")
        for p in (path.absolute(), *path.absolute().parents):
            if p.is_symlink() or (p.exists() and getattr(p.stat(follow_symlinks=False),"st_file_attributes",0)&1024):
                raise ValueError("CONTEXT_PATH_LINK")
    for protected in (Path(r"C:\AI_VAULT_IBKR").resolve(), Path(r"C:\ProgramData\CodexIBKR").resolve()):
        if root == protected or protected in root.parents:
            raise ValueError("CONTEXT_OPERATIONAL_ROOT")
    if db_path.stat().st_nlink != 1 or not ws_path.is_dir():
        raise ValueError("CONTEXT_COPY_REQUIRED")
    _workspace_sha256(ws_path)
    if any(p.is_file() and p.stat().st_nlink != 1 for p in ws_path.rglob("*")):
        raise ValueError("CONTEXT_WORKSPACE_HARDLINK")
    # No optional executable tools. QuantConnect status is explicitly unavailable.
    ws = AutonomyWorkspace(ws_path)
    toolbox = SimpleNamespace(workspace=ws, manifest=lambda: list(manifest))
    with Database.open(db_path) as db:
        bootstrap = AutonomyBootstrapBuilder(db).build(bundle=bundle,toolbox=toolbox,execute_paper=False)
        projection = cached_economic_projection(db,builder=build_economic_learning_projection)
        evaluation = build_learning_context(db,workspace=ws,bundle=bundle,projection=projection)
        feedback = build_economic_feedback_policy(projection,(bundle.benchmark_state or {}).get("autonomous_process_observation"))
        feedback["method_definitions"] = evaluation["method_definitions"]
        priors = build_advisory_prior_comparison(db)
        return {"context":{**ws.summary(),"economic_learning":model_evidence_projection(projection),
                           "economic_learning_report":build_economic_learning_report(projection),
                           "learning_evaluation":evaluation,"economic_feedback_policy":feedback,
                           "advisory_prior_comparison":priors,"advisory_prior_report":build_advisory_prior_report(priors)},
                "bootstrap":bootstrap,
                "learning_method_definitions":{k:v["definition"] for k,v in learning_state(db)["definitions"].items()},
                "context_classification":"RECONSTRUCTED_OFFLINE_NOT_EFFECTIVE_LIVE_PROMPT"}
