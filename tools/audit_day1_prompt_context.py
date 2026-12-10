"""Size-only audit of a reconstructed Day1 first turn; no actual model/broker.

Use the existing independent, hash-bound context.sqlite3 and workspace copy.
The real runtime context builder is used with an uncached pure projection and
an immutable SQLite connection. A new learning write or unfinished workspace
mutation blocks the audit. This is not a reconstruction of a past exact live
invocation: current research history and live QC/broker permissions are absent.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ibkr_paper_30d.autonomous_research import (
    CodexAutonomousCLIProvider, MAX_PROVIDER_PROMPT_BYTES, _fit_provider_prompt,
)
from ibkr_paper_30d.autonomous_runtime import build_request, build_provider_workspace_context
from ibkr_paper_30d.autonomy_bootstrap import AutonomyBootstrapBuilder
from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox
from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace, WorkspacePaths
from ibkr_paper_30d.canonical import canonical_bytes, sha256_json
from ibkr_paper_30d.decision_diagnostics import build_economic_learning_projection
from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.provider_consumption import deduplicate_model_context
from ibkr_paper_30d.trader_invocation import TraderInputBundle
from tools.validate_day1_bootstrap_snapshot import _stable_snapshot, _check_path, _digest


def _size(value):
    return len(canonical_bytes(value))


class FrozenAuditWorkspace(AutonomyWorkspace):
    """Read the existing verified workspace registry without recovery writes."""
    def __init__(self, root):
        self.paths = WorkspacePaths(root=root)
        self.sandbox = None

    def _recover_mutations(self):
        pending = set()
        for record in self._registry_events():
            event = record.get("event") or {}
            kind, identity = event.get("event_type"), event.get("transaction_id")
            if kind == "ARTIFACT_MUTATION_PREPARED":
                if not isinstance(identity,str) or identity in pending:
                    raise ValueError("WORKSPACE_MUTATION_IDENTITY_INVALID")
                pending.add(identity)
            elif kind in {"ARTIFACT_WRITTEN","ARTIFACT_DELETED","ARTIFACT_MUTATION_ABORTED"}:
                pending.discard(identity)
        if pending:
            raise ValueError("WORKSPACE_REQUIRES_MUTATION_RECOVERY")


def _workspace_material(root: Path):
    _check_path(root)
    if not root.is_dir():
        raise ValueError("PRIVATE_WORKSPACE_REQUIRED")
    rows = []
    def fail(exc):
        raise exc
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=fail):
        base = Path(directory)
        _check_path(base)
        for name in sorted(dirs):
            path = base/name
            _check_path(path)
            if not path.is_dir():
                raise ValueError("WORKSPACE_DIRECTORY_INVALID")
            rows.append([path.relative_to(root).as_posix(),"directory"])
        for name in sorted(files):
            path = base/name
            _check_path(path)
            if not path.is_file() or path.stat().st_nlink != 1:
                raise ValueError("WORKSPACE_FILE_NOT_INDEPENDENT")
            rows.append([path.relative_to(root).as_posix(),path.stat().st_size,_digest(path)])
    return sorted(rows)


def _resolve(value, pointer):
    if not isinstance(pointer,str) or not pointer.startswith("#/"):
        raise ValueError("PROMPT_REFERENCE_POINTER_INVALID")
    for part in pointer[2:].split("/"):
        value=value[part.replace("~1","/").replace("~0","~")]
    return value


def _expand_registered(payload):
    result=copy.deepcopy(payload)
    registry=result.pop("model_context_references",None)
    if registry is None:
        return result
    if registry.get("schema")!="CODEX_MODEL_CONTEXT_REFERENCES_V1":
        raise ValueError("PROMPT_REFERENCE_SCHEMA_INVALID")
    locations=registry["reference_locations"]
    if (not isinstance(locations,list) or any(not isinstance(x,str) or not x.startswith("#/") for x in locations)
            or len(set(locations))!=len(locations)):
        raise ValueError("PROMPT_REFERENCE_REGISTRY_INVALID")
    for location in locations:
        if any(location!=other and location.startswith(other+"/") for other in locations):
            raise ValueError("PROMPT_REFERENCE_TARGET_OVERLAP")
        ref=_resolve(payload,location)
        if not isinstance(ref,dict) or set(ref)!={"$ref"}:
            raise ValueError("PROMPT_REFERENCE_TARGET_INVALID")
        pointer=ref["$ref"]
        if any(pointer==other or pointer.startswith(other+"/") or other.startswith(pointer+"/")
               for other in locations):
            raise ValueError("PROMPT_REFERENCE_CHAIN_UNSUPPORTED")
        value=_resolve(payload,pointer)
        if not isinstance(value,(dict,list)):
            raise ValueError("PROMPT_REFERENCE_SOURCE_INVALID")
        parent,key=location.rsplit("/",1)
        container=result if parent=="#" else _resolve(result,parent)
        container[key.replace("~1","/").replace("~0","~")]=copy.deepcopy(value)
    return result


def _field_sizes(value):
    return sorted([{"field":key,"json_value_bytes":_size(item)} for key,item in value.items()],
                  key=lambda row:(-row["json_value_bytes"],row["field"]))


def _fit_measurement(payload,bundle):
    try:
        fitted=_fit_provider_prompt(payload)
    except RuntimeError as exc:
        if not str(exc).startswith("AUTONOMOUS_PROMPT_FIXED_CONTEXT_TOO_LARGE:"):
            raise
        return {"status":"FIXED_CONTEXT_TOO_LARGE","rendered_bytes":None,
                "omitted_payloads":None,"bundle_preserved":False}
    receipt=fitted["prompt_context_compaction"]
    if receipt["final_bytes"]!=_size(fitted):
        raise ValueError("PROMPT_SIZE_RECEIPT_MISMATCH")
    return {"status":"FIT","rendered_bytes":_size(fitted),
            "omitted_payloads":receipt["omitted_payloads"],
            "bundle_preserved":fitted["bundle"]==bundle.model_dump(mode="json"),
            "reference_count":len((fitted.get("model_context_references") or {}).get("reference_locations",[]))}


def profile_prompt(bundle,request,manifest,context,bootstrap):
    # Capture the real serializer's pre-fit input without changing the
    # production API. Only the final pure fitter is bypassed for this
    # measurement; the same fitter is then applied to both captured forms.
    with patch("ibkr_paper_30d.autonomous_research._fit_provider_prompt",side_effect=lambda value:value):
        raw=CodexAutonomousCLIProvider._prompt_payload(request,bundle,[],manifest,
            workspace_context=context,first_process_bootstrap=bootstrap,deduplicate_context=False)
        compact=CodexAutonomousCLIProvider._prompt_payload(request,bundle,[],manifest,
            workspace_context=context,first_process_bootstrap=bootstrap,deduplicate_context=True)
        with patch("ibkr_paper_30d.autonomous_research.deduplicate_model_context",
                   side_effect=lambda value:deduplicate_model_context(value,additional_learning_references=False)):
            legacy=CodexAutonomousCLIProvider._prompt_payload(request,bundle,[],manifest,
                workspace_context=context,first_process_bootstrap=bootstrap,deduplicate_context=True)
    if raw["bundle"]!=bundle.model_dump(mode="json") or compact["bundle"]!=raw["bundle"] or legacy["bundle"]!=raw["bundle"]:
        raise ValueError("PROMPT_BUNDLE_CHANGED_BEFORE_FIT")
    expanded=canonical_bytes(_expand_registered(raw))
    if expanded!=canonical_bytes(_expand_registered(compact)) or expanded!=canonical_bytes(_expand_registered(legacy)):
        raise ValueError("PROMPT_REFERENCE_EXPANSION_NOT_LOSSLESS")
    if raw["mandate"]["objective"]!="Maximize terminal experimental PAPER equity over the remaining experiment horizon.":
        raise ValueError("MANDATE_CHANGED")
    original,optimized=_fit_measurement(raw,bundle),_fit_measurement(compact,bundle)
    prior=_fit_measurement(legacy,bundle)
    valid=(optimized["status"]=="FIT" and optimized["omitted_payloads"]==0
           and optimized["bundle_preserved"])
    # Report only structural paths and byte counts; never raw prompt values.
    registry=compact.get("model_context_references") or {}
    baseline=set((legacy.get("model_context_references") or {}).get("reference_locations",[]))
    additional=[]
    for loc in registry.get("reference_locations",[]):
        if loc in baseline:
            continue
        value=_resolve(raw,loc)
        additional.append({"target":loc,"source":_resolve(compact,loc)["$ref"],
                           "original_value_bytes":_size(value),
                           "reference_value_bytes":_size(_resolve(compact,loc))})
    return {
        "status":"PASS" if valid else "BLOCK",
        "reason_code":None if valid else "FULL_CONTEXT_DOES_NOT_FIT_WITHOUT_OMISSIONS",
        "limit_bytes":MAX_PROVIDER_PROMPT_BYTES,
        "lossless_before_fit":True,
        "without_dedup_prefit_bytes":_size(raw),
        "with_dedup_prefit_bytes":_size(compact),
        "prefit_bytes_saved":_size(raw)-_size(compact),
        "without_dedup":original,"with_dedup":optimized,
        "prior_dedup_prefit_bytes":_size(legacy),
        "new_reference_savings_bytes":_size(legacy)-_size(compact),
        "prior_dedup":prior,
        "additional_references":additional,
        "top_level_fields":_field_sizes(raw),
        "bundle_fields":_field_sizes(raw["bundle"]),
        "workspace_fields":_field_sizes(raw.get("workspace_context") or {}),
        "prior_decision_value_bytes":[_size(v) for v in raw["bundle"].get("relevant_previous_immutable_decisions",[])],
        "byte_basis":"CANONICAL_JSON_VALUE_BYTES_EXCLUDE_FIELD_KEYS_AND_SEPARATORS; NOT_TOKENS",
    }


def audit_snapshot(snapshot_root: Path, *, expected_db_sha256: str, expected_bundle_sha256: str):
    with _stable_snapshot(Path(snapshot_root)) as (source,files_before,mode):
        if files_before[source.name]["sha256"]!=expected_db_sha256.lower():
            raise ValueError("SNAPSHOT_FILE_HASH_MISMATCH")
        root=source.parent/"workspace"
        workspace_before=_workspace_material(root)
        workspace=FrozenAuditWorkspace(root)
        # The actual AutonomyToolbox manifest and workspace summary, with
        # no broker adapter instantiated and no optional QC executable.
        base=SimpleNamespace(manifest=lambda:IBKRResearchToolbox.manifest(None))
        toolbox=AutonomyToolbox(base,workspace,quantconnect=SimpleNamespace())
        manifest=toolbox.manifest()
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro&immutable=1",uri=True)) as con:
            con.execute("PRAGMA query_only=ON")
            con.execute("BEGIN")
            row=con.execute("SELECT decision_cycle_id,payload_json,payload_sha256 FROM trader_input_bundles WHERE payload_sha256=?",
                            (expected_bundle_sha256.lower(),)).fetchone()
            if row is None:
                raise ValueError("EXPECTED_BUNDLE_NOT_FOUND")
            bundle=TraderInputBundle.model_validate_json(row[1])
            if bundle.sha256!=row[2] or bundle.decision_cycle_id!=row[0]:
                raise ValueError("SNAPSHOT_BUNDLE_HASH_MISMATCH")
            db=Database(con)
            provider=SimpleNamespace(workspace_context={})
            try:
                bootstrap=AutonomyBootstrapBuilder(db).build(bundle=bundle,toolbox=toolbox,execute_paper=False)
                context=build_provider_workspace_context(bundle,database=db,provider=provider,toolbox=toolbox,
                            projection_loader=build_economic_learning_projection)
            except sqlite3.OperationalError as exc:
                if "readonly" in str(exc).lower() or "read-only" in str(exc).lower():
                    raise ValueError("CONTEXT_REQUIRES_MUTABLE_REHEARSAL") from exc
                raise
            context_status={key:(context.get(key) or {}).get("status") for key in
                            ("economic_learning","learning_evaluation","advisory_prior_comparison")}
            if (context_status["economic_learning"]!="ADVISORY_OBSERVATION_ONLY"
                    or context_status["learning_evaluation"]!="AVAILABLE"
                    or context_status["advisory_prior_comparison"] in (None,"UNAVAILABLE")):
                raise ValueError("RECONSTRUCTED_CONTEXT_UNAVAILABLE")
            request=build_request(bundle,model="gpt-5.6-sol",reasoning_effort="max",
                        experiment_id="offline-context-audit",timeout_seconds=180,trigger="OFFLINE_CONTEXT_AUDIT")
            prompt=profile_prompt(bundle,request,manifest,context,bootstrap)
        if _workspace_material(root)!=workspace_before:
            raise ValueError("WORKSPACE_CHANGED_DURING_AUDIT")
        report={
            "schema":"DAY1_PROMPT_CONTEXT_AUDIT_V1",
            "status":prompt["status"],
            "scope":"OFFLINE_FIRST_TURN_WITH_PRIVATE_WORKSPACE_AND_DB_CONTEXT",
            "bundle_sha256":bundle.sha256,"database_sha256":files_before[source.name]["sha256"],
            "workspace":{"material_sha256":sha256_json(workspace_before),
                         "entry_count":len(workspace_before),"files_unchanged":True},
            "context_status":context_status,"bootstrap_bytes":_size(bootstrap),
            "prompt":prompt,"order_authority":"DISABLED",
            "actual_model_calls":0,"actual_broker_calls":0,
            "limitations":["NO_ACTUAL_LIVE_PROMPT_PARITY","NO_CURRENT_BROKER_OR_QC_CERTIFICATION",
                           "NO_NEW_LEARNING_WRITES","NO_IN_CYCLE_RESEARCH_HISTORY","NO_TOKEN_OR_CREDIT_MEASUREMENT"],
        }
    report["snapshot_access"]={"mode":mode,"files":files_before,"files_unchanged":True}
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-root",required=True,type=Path)
    parser.add_argument("--expected-db-sha256",required=True)
    parser.add_argument("--expected-bundle-sha256",required=True)
    args=parser.parse_args(argv)
    try:
        report=audit_snapshot(args.snapshot_root,expected_db_sha256=args.expected_db_sha256,
                              expected_bundle_sha256=args.expected_bundle_sha256)
    except (ValueError,OSError,RuntimeError,sqlite3.Error,KeyError,TypeError) as exc:
        reason=str(exc)
        report={"schema":"DAY1_PROMPT_CONTEXT_AUDIT_V1","status":"BLOCK",
                "reason_code":reason if re.fullmatch(r"[A-Z0-9_]+",reason) else "CONTEXT_AUDIT_FAILED",
                "error_type":type(exc).__name__,"actual_model_calls":0,"actual_broker_calls":0}
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0 if report["status"]=="PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
