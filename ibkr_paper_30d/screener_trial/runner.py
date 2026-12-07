"""Offline-only pair runner. No live broker/model construction is reachable.

The trusted test API accepts injected fixtures. The CLI exposes only protocol
verification and result summarization; an unreviewed live path fails closed.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import shutil
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from ib_insync import IB
from ibkr_paper_30d.autonomous_research import AutonomousResearchLoop, CodexAutonomousCLIProvider
from ibkr_paper_30d.autonomous_runtime import build_request
from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox
from ibkr_paper_30d.screener_trial.budget import BudgetLedger
from ibkr_paper_30d.screener_trial.health import day1_health, fresh_accepted_cycle, stop_reasons
from ibkr_paper_30d.screener_trial.mechanical import mechanical_entries
from ibkr_paper_30d.screener_trial.protocol import PROTOCOL_V2, ProtocolMismatch, load_protocol, protocol_sha256
from ibkr_paper_30d.screener_trial.screener import build_ranking, json_safe, material_sha256
from ibkr_paper_30d.screener_trial.shadow_toolbox import PairMarketCache, RequestLedger, ShadowToolbox
from ibkr_paper_30d.screener_trial.snapshot import (
    apply_frozen_context, consistent_backup, day1_acted_on, freeze_context,
    latest_day1_bundle, pair_eligibility, _workspace_sha256,
)


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class PairConfig:
    protocol: dict[str, Any]
    run_id: str
    workspace_source: Path
    out_root: Path
    max_bundle_age_s: float = 900.0
    model: str = "gpt-5.6-sol"
    reasoning_effort: str = "max"
    experiment_id: str = "day1-screener-shadow-trial"
    timeout_seconds: int = 600
    # A common parent is a simulation campaign, with a durable shared ledger.
    # Use a separate parent for an independent campaign.


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _arm_order(cycle_id: str, protocol: dict[str, Any]) -> list[str]:
    salt = protocol["pairing"]["run_salt"]
    return ["A", "B"] if int(_sha256(f"{salt}:{cycle_id}"), 16) % 2 == 0 else ["B", "A"]


def _include_aa(cycle_id: str, protocol: dict[str, Any]) -> bool:
    salt = protocol["pairing"]["aa_salt"]
    return int(_sha256(f"{salt}:{cycle_id}"), 16) % int(protocol["pairing"]["aa_modulus"]) == 0


def _safe_output(path: Path, source: Path, live_db: Path) -> None:
    for part in (path.absolute(), *path.absolute().parents):
        if part.is_symlink() or (part.exists() and getattr(part.stat(follow_symlinks=False), "st_file_attributes", 0) & 1024):
            raise ValueError("TRIAL_OUTPUT_LINK")
    target = path.resolve()
    for protected in (source.resolve(), live_db.resolve(),
                      Path(r"C:\AI_VAULT_IBKR").resolve(), Path(r"C:\ProgramData\CodexIBKR").resolve()):
        if target == protected or protected in target.parents or target in protected.parents:
            raise ValueError("TRIAL_OUTPUT_OVERLAPS_PROTECTED_PATH")
    if path.exists():
        raise FileExistsError("TRIAL_RUN_OUTPUT_ALREADY_EXISTS")


def _copy_workspace(src: Path, dst: Path) -> None:
    if dst.exists() or not src.is_dir():
        raise ValueError("TRIAL_WORKSPACE_COPY_REQUIRES_FRESH_DESTINATION_AND_SOURCE")
    before = _workspace_sha256(src)
    shutil.copytree(src, dst)
    if _workspace_sha256(src) != before or _workspace_sha256(dst) != before:
        raise ValueError("TRIAL_WORKSPACE_CHANGED_DURING_COPY")


def sleeve_eligibility(bundle: Any) -> dict[str, bool]:
    if getattr(bundle, "multi_sleeve_v4_active", False):
        entries = (bundle.multi_sleeve_portfolio or {}).get("entry_eligibility") or {}
        return {name: entries.get(key, {}).get("status") == "PASS" for name, key in
                (("regular", "REGULAR_SLEEVE"), ("continuous", "CONTINUOUS_SLEEVE"))}
    return {"regular": bundle.market_session_state == "REGULAR" and bundle.market_context_available,
            "continuous": False}


class _BudgetedProvider:
    def __init__(self, provider, budget, run_id, arm, check):
        self.inner, self.budget, self.run_id, self.arm, self.check = provider, budget, run_id, arm, check

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def next_turn(self, *args, **kwargs):
        self.check()
        aid = self.budget.reserve("simulated_model_turn", self.run_id, self.arm)
        try:
            result = self.inner.next_turn(*args, **kwargs)
        except BaseException:
            self.budget.complete(aid, status="FAILED")
            raise
        self.budget.complete(aid, status="COMPLETED")
        self.check()
        return result


class _BudgetedToolbox:
    def __init__(self, inner, budget, run_id, arm, check):
        self.inner, self.budget, self.run_id, self.arm, self.check = inner, budget, run_id, arm, check

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def execute_with_history(self, request, bundle, history):
        self.check()
        aid = self.budget.reserve("simulated_tool_call", self.run_id, self.arm, tool=request.tool.value)
        try:
            result = self.inner.execute_with_history(request, bundle, history)
        except BaseException:
            self.budget.complete(aid, status="FAILED")
            raise
        self.budget.complete(aid, status="COMPLETED" if result.success else "FAILED")
        self.check()
        return result

    def execute(self, request, bundle):
        return self.execute_with_history(request, bundle, [])


def run_pair(
    cfg: PairConfig, *, provider_factory: Callable[[str], Any], ib_factory: Callable[[], Any],
    toolbox_factory: Callable[[str, Path], Any] | None = None,
    live_db_path: str | Path, clock: Callable[[], datetime] | None = None,
    context_builder: Callable[..., dict] | None = None,
) -> dict[str, Any]:
    # This public Python function is a trusted fixture/test seam, not an
    # authorization boundary for arbitrary third-party Python callables.
    if toolbox_factory is None:
        raise RuntimeError("LIVE_TRIAL_DISABLED_OFFLINE_VALIDATION_ONLY")
    now = clock or (lambda: datetime.now(timezone.utc))
    _safe_output(cfg.out_root, cfg.workspace_source, Path(live_db_path))
    cfg.out_root.mkdir(parents=True, exist_ok=False)
    start = now()
    record = {"schema": "TRIAL_PAIR_RECORD_V2", "mode": "INSTRUMENTATION_ONLY",
              "run_id": cfg.run_id, "started_utc": start.isoformat(), "finished_utc": None,
              "protocol_sha256": protocol_sha256(cfg.protocol), "health": None, "stop_reasons": [],
              "bundle_meta": {}, "bundle_eligibility": [], "day1_acted_on_bundle": None,
              "arms_planned": [], "arms_run": [], "arms": {}, "ranking": None,
              "budget": {"real_model_invocations": 0, "real_ibkr_requests": 0},
              "economic_comparable": False, "notes": ["Synthetic fixture execution; no economic conclusion."]}
    # New run directories are immutable identities; checkpoint each phase.
    def save():
        temp = cfg.out_root / ("pair_record." + str(uuid4()) + ".tmp")
        with temp.open("x", encoding="utf-8") as f:
            json.dump(json_safe(record), f, sort_keys=True, indent=1, default=str, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        temp.replace(cfg.out_root / "pair_record.json")

    drive = str(Path(live_db_path).resolve().anchor)
    budget_path = cfg.out_root.parent / "trial_simulation_budget.sqlite3"
    if budget_path.resolve() in {Path(live_db_path).resolve(), cfg.workspace_source.resolve()} or cfg.workspace_source.resolve() in budget_path.resolve().parents:
        raise ValueError("TRIAL_BUDGET_OVERLAPS_PROTECTED_PATH")
    for protected in (Path(r"C:\AI_VAULT_IBKR").resolve(), Path(r"C:\ProgramData\CodexIBKR").resolve()):
        if protected in budget_path.resolve().parents:
            raise ValueError("TRIAL_BUDGET_OVERLAPS_PROTECTED_PATH")
    budget = BudgetLedger(budget_path, cfg.protocol["ceilings"])
    ledger = RequestLedger()
    cache = PairMarketCache(cfg.protocol["pairing"]["cache_window_s"])

    def check_health():
        health = day1_health(live_db_path, since=start, drive=drive, now_utc=now())
        record["health"] = health
        reasons = stop_reasons(health)
        if not fresh_accepted_cycle(health, now(), max_age_s=cfg.max_bundle_age_s):
            reasons.append("DAY1_NO_RECENT_ACCEPTED_CYCLE")
        if reasons:
            raise RuntimeError(";".join(reasons))

    def fake_ib():
        raw = ib_factory()
        if isinstance(raw, IB):
            raise RuntimeError("REAL_IB_INSTANCE_FORBIDDEN_IN_OFFLINE_TRIAL")
        return raw

    def make_toolbox(arm, ws):
        inner = toolbox_factory(arm, ws)
        if isinstance(inner, IBKRResearchToolbox) or isinstance(getattr(inner, "base", None), IBKRResearchToolbox):
            raise RuntimeError("REAL_RESEARCH_ADAPTER_FORBIDDEN_IN_OFFLINE_TRIAL")
        counted = _BudgetedToolbox(inner, budget, cfg.run_id, arm, check_health)
        return ShadowToolbox(counted, cache=cache, ledger=ledger, arm=arm, ib_provider=fake_ib)

    save()
    try:
        check_health()
        backup_path = cfg.out_root / "context.sqlite3"
        record["context_backup"] = consistent_backup(live_db_path, backup_path, drive=drive)
        bundle, meta = latest_day1_bundle(backup_path)
        record["bundle_meta"] = meta
        ok, reasons = pair_eligibility(bundle, now(), max_age_s=cfg.max_bundle_age_s)
        record["bundle_eligibility"] = reasons
        if not ok:
            raise RuntimeError("BUNDLE_INELIGIBLE:" + ",".join(reasons))
        record["day1_acted_on_bundle"] = day1_acted_on(live_db_path, bundle.decision_cycle_id)
        frozen_ws = cfg.out_root / "_frozen_workspace"
        _copy_workspace(cfg.workspace_source, frozen_ws)
        initial_ws_hash = _workspace_sha256(frozen_ws)
        screener_ws = cfg.out_root / "_screener" / "workspace"
        screener_ws.parent.mkdir()
        _copy_workspace(frozen_ws, screener_ws)
        screen = make_toolbox("SCREENER", screener_ws)
        # Snapshot time is the replay cut-off, not a fabricated live source time.
        frozen = freeze_context(backup_path, bundle, frozen_ws, screen, builder=context_builder)
        record["context_builder"] = "INJECTED" if context_builder is not None else "REDUCED_INSTRUMENTATION_ONLY"
        if _workspace_sha256(frozen_ws) != initial_ws_hash:
            raise RuntimeError("FROZEN_WORKSPACE_CHANGED")
        record["context_sha256"] = frozen.sha256
        ranking = build_ranking(screen, cfg.protocol, sleeve_eligibility(bundle),
                                cutoff_utc=now(), bundle=bundle)
        record["ranking"] = {"sha256": ranking.sha256, "coverage": ranking.coverage,
                             "cutoff_utc": ranking.cutoff_utc.isoformat(), "inputs": ranking.inputs,
                             "entries": ranking.entries, "entry_count": len(ranking.entries)}
        arms = _arm_order(bundle.decision_cycle_id, cfg.protocol)
        if _include_aa(bundle.decision_cycle_id, cfg.protocol):
            arms.insert(arms.index("A")+1, "AA")
        record["arms_planned"] = arms + ["C"]
        save()
        request = build_request(bundle, model=cfg.model, reasoning_effort=cfg.reasoning_effort,
                                experiment_id=cfg.experiment_id, timeout_seconds=cfg.timeout_seconds,
                                trigger="TRIAL_SHADOW_PAIR")
        starts = {}
        for arm in arms:
            check_health()
            arm_dir = cfg.out_root / arm
            arm_dir.mkdir()
            ws = arm_dir / "workspace"
            _copy_workspace(frozen_ws, ws)
            if _workspace_sha256(ws) != initial_ws_hash:
                raise RuntimeError("ARM_WORKSPACE_MISMATCH")
            provider = provider_factory(arm)
            if isinstance(provider, CodexAutonomousCLIProvider) or getattr(provider, "is_real_codex_provider", False):
                raise RuntimeError("REAL_PROVIDER_FORBIDDEN_IN_OFFLINE_TRIAL")
            advisory = None
            if arm == "B":
                n = cfg.protocol["screener"]["top_n_advisory"]
                advisory = [e for sleeve in ("regular","continuous")
                            for e in [v for v in ranking.entries if v["sleeve"] == sleeve][:n]]
            apply_frozen_context(provider, frozen, advisory=advisory)
            starts[arm] = now()
            record["arms"][arm] = {"arm": arm, "status": "STARTED", "started_utc": starts[arm].isoformat(),
                                   "bundle_sha256": bundle.sha256, "context_sha256": frozen.sha256,
                                   "workspace_sha256": initial_ws_hash,
                                   "context": copy.deepcopy(provider.workspace_context)}
            record["arms_run"].append(arm)
            save()
            arm_request = request.model_copy(update={"invocation_id": "shadow-" + str(uuid4())})
            wrapped = _BudgetedProvider(provider, budget, cfg.run_id, arm, check_health)
            toolbox = make_toolbox(arm, ws)
            t0 = time.monotonic()
            try:
                outcome = AutonomousResearchLoop(wrapped, toolbox,
                    max_rounds=cfg.protocol["model"]["max_rounds"],
                    max_requests_per_round=cfg.protocol["model"]["max_requests_per_round"]).run(arm_request, bundle)
                payload = outcome.model_dump(mode="json")
                # The production loop discards blocked proposals. Preserve the
                # original intent from the final model turn, not a fake acceptance.
                intent = next((event["payload"].get("proposal") for event in reversed(payload.get("transcript", []))
                               if event.get("type") == "model_turn" and event.get("payload", {}).get("proposal")), None)
                record["arms"][arm].update(status="COMPLETED", outcome=payload,
                    proposed_intent=intent, verification_quote={"classification": "NOT_CAPTURED_OFFLINE"},
                    invocation_id=arm_request.invocation_id)
            except Exception as exc:
                record["arms"][arm].update(status="FAILED", error=type(exc).__name__)
                raise
            finally:
                record["arms"][arm].update(finished_utc=_utc(), duration_s=round(time.monotonic()-t0, 3))
                save()
        record["arms_run"].append("C")
        record["arms"]["C"] = {"arm": "C", "status": "COMPLETED", "bundle_sha256": bundle.sha256,
                               "mechanical_entries": mechanical_entries(ranking.entries, cfg.protocol),
                               "model_invocations": 0, "ranking_sha256": ranking.sha256}
        if "A" in starts and "B" in starts:
            gap = abs((starts["A"]-starts["B"]).total_seconds())
            record["start_gap_s"] = gap
            if gap > cfg.protocol["pairing"]["non_comparable_start_gap_s"]:
                record["notes"].append("NON_COMPARABLE_START_GAP")
        check_health()
        record["day1_acted_on_bundle"] = day1_acted_on(live_db_path, bundle.decision_cycle_id)
    except Exception as exc:
        record["stop_reasons"].append(str(exc)[:400])
    finally:
        record["budget"]["simulated"] = budget.counts(cfg.run_id)
        record["budget"]["simulation_campaign_totals"] = budget.counts()
        record["budget"]["simulation_ledger"] = str(budget.path)
        record["budget"]["research_tool_executions"] = ledger.real_calls()
        record["request_ledger"] = ledger.events
        record["finished_utc"] = _utc()
        save()
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--summarize")
    parser.add_argument("--inspect-context", action="store_true")
    # Keep old flags parseable, but refuse the former live route.
    parser.add_argument("--live-db")
    parser.add_argument("--out")
    parser.add_argument("--workspace-source")
    parser.add_argument("--run-id")
    args = parser.parse_args(argv)
    protocol = load_protocol(args.protocol, screener_path=Path(__file__).with_name("screener.py"))
    if protocol["schema"] != PROTOCOL_V2:
        raise ProtocolMismatch("V2 protocol required for offline CLI")
    if args.verify_only:
        print(json.dumps({"protocol_sha256": protocol["protocol_sha256"], "live_enabled": False}))
        return 0
    if args.inspect_context:
        if not (args.live_db and args.workspace_source and args.out):
            parser.error("--inspect-context requires --live-db, --workspace-source and --out")
        from .context import reconstruct_context
        root, source, db_path = Path(args.out), Path(args.workspace_source), Path(args.live_db)
        _safe_output(root, source, db_path)
        root.mkdir(parents=True, exist_ok=False)
        drive = str(db_path.resolve().anchor)
        backup = root/"context.sqlite3"
        backup_meta = consistent_backup(db_path, backup, drive=drive)
        bundle, bundle_meta = latest_day1_bundle(backup)
        workspace = root/"workspace"
        _copy_workspace(source, workspace)
        # The actual IBKR manifest is static; call the class method without
        # constructing a broker adapter. Tool metadata is not claimed to be
        # identical to the effective live provider prompt.
        manifest = IBKRResearchToolbox.manifest(None)
        reconstructed = reconstruct_context(backup,bundle,workspace,isolated_root=root,manifest=manifest)
        info = {"mode":reconstructed["context_classification"],"bundle":bundle_meta,
                "backup":backup_meta,"context_sha256":material_sha256(reconstructed),
                "workspace_sha256":_workspace_sha256(workspace),
                "context_keys":sorted(reconstructed["context"]),
                "order_authority":reconstructed["bootstrap"]["permissions"]["order_authority"],
                "model_calls":0,"broker_calls":0,"protocol_sha256":protocol["protocol_sha256"]}
        (root/"context_receipt.json").write_text(json.dumps(info,indent=2),encoding="utf-8")
        print(json.dumps(info,indent=2))
        return 0
    if args.summarize:
        from .evaluate import summarize
        report, digest = summarize(args.summarize, protocol)
        print(json.dumps({"summary": report, "sha256": digest}, default=str))
        return 0
    raise SystemExit("LIVE_TRIAL_DISABLED_OFFLINE_VALIDATION_ONLY")


if __name__ == "__main__":
    sys.exit(main())
