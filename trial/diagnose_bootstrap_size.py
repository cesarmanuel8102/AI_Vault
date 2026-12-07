"""Fixed-field bootstrap size diagnostic. Outside the frozen V2 trial.

Use only an existing private --inspect-context snapshot. No model/provider,
broker adapter, workspace access, schema migration or operational write.
The diagnostic invokes the original production builder with optional workspace
history omitted. A reference-size estimate is NOT a replacement bootstrap
and is never passed to the production serializer.
"""
from __future__ import annotations

import argparse
import copy
import json
import sqlite3
import stat
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from ibkr_paper_30d.autonomy_bootstrap import AutonomyBootstrapBuilder, MAX_BOOTSTRAP_BYTES
from ibkr_paper_30d.canonical import canonical_bytes
from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.screener_trial.protocol import PROTOCOL_V2, load_protocol
from ibkr_paper_30d.trader_invocation import TraderInputBundle


_OPTIONAL = (
    "recent_workspace_artifacts", "hypotheses", "unresolved_questions",
    "recent_accepted_decisions", "reviews", "pending_reports",
)
_DUPLICATES = (
    (("current_state", "subledger"), "experiment_subledger_snapshot"),
    (("current_state", "multi_sleeve_authority", "portfolio"), "multi_sleeve_portfolio"),
    (("current_state", "multi_sleeve_authority", "contract_ownership"), "contract_ownership_snapshot"),
    (("current_state", "multi_sleeve_authority", "product_capabilities"), "product_capability_snapshot"),
)
_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024)


def _size(value: Any) -> int:
    return len(canonical_bytes(value))


def _fixed_only(payload: dict[str, Any]) -> dict[str, Any]:
    fixed = copy.deepcopy(payload)
    for key in _OPTIONAL:
        if not isinstance(fixed["continuity"][key], list):
            raise ValueError("BOOTSTRAP_CONTINUITY_SHAPE_CHANGED")
        fixed["continuity"][key] = []
    return fixed


def _field_sizes(fixed: dict[str, Any]) -> list[dict[str, Any]]:
    # Static paths only: do not emit arbitrary keys from operational data.
    fields = [(key, value) for key, value in fixed.items()]
    state = fixed["current_state"]
    for key in ("subledger", "multi_sleeve_authority", "risk_policy"):
        if key in state:
            fields.append(("current_state."+key, state[key]))
    multi = state.get("multi_sleeve_authority")
    if isinstance(multi, dict):
        for key in ("portfolio", "contract_ownership", "product_capabilities"):
            if key in multi:
                fields.append(("current_state.multi_sleeve_authority."+key, multi[key]))
    return sorted(
        [{"path": path, "json_value_bytes": _size(value)} for path, value in fields],
        key=lambda row: (-row["json_value_bytes"], row["path"]),
    )


def _reference_estimate(fixed: dict[str, Any], bundle: TraderInputBundle) -> dict[str, Any]:
    # The real _prompt_payload retains bundle.model_dump(mode="json").
    # Measure exact duplicates; never actually install these hypothetical refs.
    estimated = copy.deepcopy(fixed)
    material = bundle.model_dump(mode="json")
    duplicates = []
    for path, key in _DUPLICATES:
        parent = estimated
        try:
            for part in path[:-1]:
                parent = parent[part]
            value = parent[path[-1]]
        except (TypeError, KeyError):
            continue
        if not isinstance(value, (dict,list)) or key not in material:
            continue
        if canonical_bytes(value) != canonical_bytes(material[key]):
            continue
        ref = {"$ref":"#/bundle/"+key}
        if _size(ref) >= _size(value):
            continue
        duplicates.append({"bootstrap_path":".".join(path), "bundle_field":key,
                           "value_bytes":_size(value), "reference_value_bytes":_size(ref)})
        parent[path[-1]] = ref
    return {
        "status":"ESTIMATE_ONLY_NOT_SERIALIZER_SUPPORTED",
        "exact_duplicates":duplicates,
        "fixed_bytes_if_referenced":_size(estimated),
        "estimated_fixed_bytes_saved":_size(fixed)-_size(estimated),
    }


def diagnose_bootstrap(db: Database, bundle: TraderInputBundle, manifest: list[dict]) -> dict[str, Any]:
    report: dict[str, Any] = {}
    class SizeProbe(AutonomyBootstrapBuilder):
        def _fit(self, payload):
            fixed = _fixed_only(payload)
            report.update(
                schema="TRIAL_BOOTSTRAP_SIZE_DIAGNOSTIC_V1",
                scope="FIXED_FIELDS_ONLY_WORKSPACE_HISTORY_OMITTED",
                bundle_sha256=bundle.sha256,
                bootstrap_limit_bytes=MAX_BOOTSTRAP_BYTES,
                before_fit_without_workspace_bytes=_size(payload),
                fixed_only_bytes=_size(fixed),
                excess_fixed_bytes=max(0,_size(fixed)-MAX_BOOTSTRAP_BYTES),
                fixed_field_sizes=_field_sizes(fixed),
                reference_estimate=_reference_estimate(fixed,bundle),
                model_calls=0, broker_calls=0,
            )
            try:
                fitted = AutonomyBootstrapBuilder._fit(payload)
            except ValueError as exc:
                if str(exc)!="bootstrap fixed fields exceed byte limit":
                    raise
                report.update(status="BLOCKED_FIXED_FIELDS", after_production_fit_bytes=_size(payload))
                raise
            report.update(status="FIT_WITHOUT_WORKSPACE_HISTORY", after_production_fit_bytes=_size(fitted))
            return fitted

    # Workspace history is removable in the real fitter, so omitting it cannot
    # explain away an overflow of the irreducible fields. DB history and the
    # same static IBKR manifest used by the failed context inspector are retained.
    toolbox=SimpleNamespace(workspace=None, manifest=lambda:manifest)
    try:
        SizeProbe(db).build(bundle=bundle,toolbox=toolbox,execute_paper=False)
    except ValueError as exc:
        if str(exc)!="bootstrap fixed fields exceed byte limit" or report.get("status")!="BLOCKED_FIXED_FIELDS":
            raise
    return report


def _check_path(path: Path) -> None:
    for part in (path.absolute(), *path.absolute().parents):
        if part.is_symlink() or (part.exists() and getattr(part.stat(follow_symlinks=False),
                                                          "st_file_attributes",0)&_REPARSE):
            raise ValueError("SNAPSHOT_LINK_OR_REPARSE_POINT")


def inspect_snapshot(snapshot_root: Path) -> dict[str, Any]:
    root=Path(snapshot_root).absolute()
    _check_path(root)
    root=root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("SNAPSHOT_DIRECTORY_REQUIRED")
    for protected in (Path(r"C:\AI_VAULT_IBKR").resolve(),Path(r"C:\ProgramData\CodexIBKR").resolve()):
        if root==protected or protected in root.parents or root in protected.parents:
            raise ValueError("OPERATIONAL_PATH_FORBIDDEN")
    source=root/"context.sqlite3"
    for path in (source,*(Path(str(source)+suffix) for suffix in ("-wal","-shm","-journal"))):
        _check_path(path)
        if path.exists() and (not path.is_file() or path.stat().st_nlink!=1):
            raise ValueError("SNAPSHOT_FILE_NOT_INDEPENDENT")
    if not source.is_file():
        raise FileNotFoundError("EXISTING_CONTEXT_COPY_REQUIRED")
    with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True,timeout=5)) as con:
        con.execute("PRAGMA query_only=ON")
        con.execute("BEGIN")
        row=con.execute(
            "SELECT decision_cycle_id,payload_json,payload_sha256 FROM trader_input_bundles "
            "ORDER BY created_at_utc DESC LIMIT 1").fetchone()
        if row is None:
            raise LookupError("NO_SNAPSHOT_BUNDLE")
        bundle=TraderInputBundle.model_validate_json(row[1])
        if bundle.sha256!=row[2] or bundle.decision_cycle_id!=row[0]:
            raise ValueError("DAY1_BUNDLE_IDENTITY_MISMATCH")
        # Avoid Database.open: it creates/migrates tables.
        return diagnose_bootstrap(Database(con),bundle,IBKRResearchToolbox.manifest(None))


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-root",required=True,type=Path)
    args=parser.parse_args(argv)
    root=Path(__file__).resolve().parents[1]
    protocol=load_protocol(root/"trial"/"PROTOCOL_v2.json",
                           screener_path=root/"ibkr_paper_30d"/"screener_trial"/"screener.py")
    if protocol["schema"]!=PROTOCOL_V2 or protocol["live_enabled"] is not False:
        raise ValueError("OFFLINE_V2_REQUIRED")
    report=inspect_snapshot(args.snapshot_root)
    report["protocol_sha256"]=protocol["protocol_sha256"]
    print(json.dumps(report,sort_keys=True,indent=2))
    return 2 if report["status"]=="BLOCKED_FIXED_FIELDS" else 0


if __name__=="__main__":
    raise SystemExit(main())
