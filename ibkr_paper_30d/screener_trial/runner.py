"""Pair-level shadow runner for the Day1 screener trial (Task 7).

Orchestrates arms A, B, C and optional A/A on the same Day1 bundle snapshot with
a shared per-pair market-data cache. Never writes to Day1's database, ledger or
workspace; all outputs go under the configured trial output directory.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sys
import time as _time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from ibkr_paper_30d.autonomous_research import AutonomousResearchLoop, CodexAutonomousCLIProvider
from ibkr_paper_30d.autonomous_runtime import build_request
from ibkr_paper_30d.autonomy_workspace import AutonomyWorkspace
from ibkr_paper_30d.screener_trial.health import day1_health, stop_reasons
from ibkr_paper_30d.screener_trial.mechanical import mechanical_entries
from ibkr_paper_30d.screener_trial.probe_quotes import run_probe, ProbeSpec
from ibkr_paper_30d.screener_trial.protocol import build_protocol, protocol_sha256
from ibkr_paper_30d.screener_trial.screener import build_ranking
from ibkr_paper_30d.screener_trial.shadow_toolbox import (
    PairMarketCache,
    ReadOnlyIBGuard,
    RequestLedger,
    ShadowToolbox,
)
from ibkr_paper_30d.screener_trial.snapshot import (
    apply_frozen_context,
    consistent_backup,
    day1_acted_on,
    freeze_context,
    latest_day1_bundle,
    pair_eligibility,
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


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _arm_order(cycle_id: str, protocol: dict[str, Any]) -> list[str]:
    salt = protocol["pairing"]["run_salt"]
    digest = _sha256(f"{salt}:{cycle_id}")
    order = ["A", "B"] if int(digest, 16) % 2 == 0 else ["B", "A"]
    return order


def _include_aa(cycle_id: str, protocol: dict[str, Any]) -> bool:
    salt = protocol["pairing"]["aa_salt"]
    return int(_sha256(f"{salt}:{cycle_id}"), 16) % int(protocol["pairing"]["aa_modulus"]) == 0


def _copy_workspace(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    if src.exists():
        shutil.copytree(src, dst)
    else:
        dst.mkdir(parents=True, exist_ok=True)


def _make_inner_toolbox(ib_factory: Callable[[], Any], arm_workspace: Path) -> Any:
    """Default production inner toolbox. Tests override via toolbox_factory."""
    from ibkr_paper_30d.autonomy_toolbox import AutonomyToolbox
    from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox

    workspace = AutonomyWorkspace(arm_workspace)
    base = IBKRResearchToolbox(persistent_session=False)
    return AutonomyToolbox(base, workspace)


def _capture_verification_quote(ib: Any, proposal: Any, protocol: dict[str, Any]) -> dict[str, Any]:
    """Live executable-side quote for the exact contract, with source-time evidence."""
    spec = ProbeSpec(
        family="UNKNOWN", label=str(getattr(proposal, "symbol", "")),
        contract={
            "symbol": getattr(proposal, "symbol", ""),
            "secType": getattr(proposal, "sec_type", "STK"),
            "exchange": "SMART",
            "currency": "USD",
        },
        session_expected_open=True,
    )
    records = run_probe(ib, [spec], seconds=2.0, max_ticks=20)
    return records[0] if records else {"classification": "NO_PROBE_RECORD"}


def run_pair(
    cfg: PairConfig,
    *,
    provider_factory: Callable[[str], Any],
    ib_factory: Callable[[], Any],
    toolbox_factory: Callable[[str, Path], Any] | None = None,
    live_db_path: str | Path,
    clock: Callable[[], datetime] | None = None,
) -> dict[str, Any]:
    started_utc = _utc()
    now = clock() if clock is not None else datetime.now(timezone.utc)
    cfg.out_root.mkdir(parents=True, exist_ok=True)

    # 1. Health and bundle
    health_window_start = now - timedelta(hours=2)
    health = day1_health(live_db_path, since=health_window_start)
    stop = stop_reasons(health)

    bundle: Any | None = None
    bundle_meta: dict[str, Any] = {}
    eligibility: list[str] = []
    acted_on = False
    if not stop:
        bundle, bundle_meta = latest_day1_bundle(live_db_path)
        ok, eligibility = pair_eligibility(bundle, now, max_age_s=cfg.max_bundle_age_s)
        if not ok:
            stop.append(f"BUNDLE_INELIGIBLE:{','.join(eligibility)}")
        else:
            acted_on = day1_acted_on(live_db_path, bundle.decision_cycle_id)

    record = {
        "schema": "TRIAL_PAIR_RECORD_V1",
        "run_id": cfg.run_id,
        "started_utc": started_utc,
        "finished_utc": None,
        "protocol_sha256": cfg.protocol.get("protocol_sha256") or protocol_sha256(cfg.protocol),
        "health": health,
        "stop_reasons": stop,
        "bundle_meta": bundle_meta,
        "bundle_eligibility": eligibility,
        "day1_acted_on_bundle": acted_on,
        "arms_run": [],
        "arms": {},
        "budget": {"model_invocations": 0, "ibkr_requests": 0},
        "ranking": None,
        "notes": [],
    }

    if bundle is None or stop:
        record["finished_utc"] = _utc()
        return record

    # 2. Consistent context backup (destination may be reused by production builders)
    backup_path = cfg.out_root / "context.sqlite3"
    backup_info = consistent_backup(live_db_path, backup_path)
    record["context_backup"] = backup_info

    # 3. Shared per-pair cache and ledger
    cache_window = int(cfg.protocol["pairing"]["cache_window_s"])
    cache = PairMarketCache(window_seconds=cache_window)
    ledger = RequestLedger()

    # 4. Screener ranking (used by B and C)
    cutoff_utc = datetime.now(timezone.utc)
    sleeve_eligible: dict[str, bool] = {"regular": bundle.market_session_state == "REGULAR",
                                        "continuous": bundle.market_session_state != "REGULAR"}
    if not sleeve_eligible["regular"] and not sleeve_eligible["continuous"]:
        sleeve_eligible["regular"] = True

    screener_workspace = cfg.out_root / "_screener" / "workspace"
    _copy_workspace(cfg.workspace_source, screener_workspace)
    screener_inner = (toolbox_factory or _make_inner_toolbox)("SCREENER", screener_workspace) if toolbox_factory else _make_inner_toolbox(ib_factory, screener_workspace)
    screener_toolbox = ShadowToolbox(
        screener_inner, cache=cache, ledger=ledger, arm="SCREENER",
        ib_provider=lambda: ReadOnlyIBGuard(ib_factory()),
    )
    ranking = build_ranking(
        screener_toolbox, cfg.protocol, sleeve_eligible,
        cutoff_utc=cutoff_utc, bundle=bundle.model_dump(mode="json"),
    )
    record["ranking"] = {
        "sha256": ranking.sha256,
        "coverage": ranking.coverage,
        "entry_count": len(ranking.entries),
        "top_symbols": [e["symbol"] for e in ranking.entries[:5]],
    }

    # 5. Arm order and optional A/A
    arms = _arm_order(bundle.decision_cycle_id, cfg.protocol)
    if _include_aa(bundle.decision_cycle_id, cfg.protocol):
        # Insert A/A right after A
        idx = arms.index("A") + 1
        arms.insert(idx, "AA")
    record["arms_run"] = arms

    # 6. Run model arms sequentially
    request = build_request(
        bundle,
        model=cfg.model,
        reasoning_effort=cfg.reasoning_effort,
        experiment_id=cfg.experiment_id,
        timeout_seconds=cfg.timeout_seconds,
        trigger="TRIAL_SHADOW_PAIR",
    )

    ceilings = cfg.protocol["ceilings"]
    for arm in arms:
        if record["budget"]["model_invocations"] >= ceilings["model_invocations"]:
            record["stop_reasons"].append("CEILING_REACHED:model_invocations")
            break
        arm_dir = cfg.out_root / arm
        arm_workspace = arm_dir / "workspace"
        _copy_workspace(cfg.workspace_source, arm_workspace)

        inner = (toolbox_factory or _make_inner_toolbox)(arm, arm_workspace) if toolbox_factory else _make_inner_toolbox(ib_factory, arm_workspace)
        arm_toolbox = ShadowToolbox(
            inner, cache=cache, ledger=ledger, arm=arm,
            ib_provider=lambda: ReadOnlyIBGuard(ib_factory()),
        )

        frozen = freeze_context(
            backup_path, bundle, arm_workspace, arm_toolbox,
            builder=None,  # default builder; production builder wired by caller
        )
        provider = provider_factory(arm)
        apply_frozen_context(
            provider, frozen,
            advisory=(ranking.entries[:cfg.protocol["screener"]["top_n_advisory"]] if arm == "B" else None),
        )
        applied_context = copy.deepcopy(getattr(provider, "workspace_context", None) or {})

        loop = AutonomousResearchLoop(provider, arm_toolbox, max_rounds=cfg.protocol["model"]["max_rounds"],
                                      max_requests_per_round=cfg.protocol["model"]["max_requests_per_round"])

        t0 = _time.monotonic()
        outcome = loop.run(request, bundle)
        duration_s = round(_time.monotonic() - t0, 3)

        verification_quote: dict[str, Any] = {"classification": "NO_PROPOSAL"}
        if outcome.proposal is not None:
            verification_quote = _capture_verification_quote(ib_factory(), outcome.proposal, cfg.protocol)

        record["budget"]["model_invocations"] += 1
        record["arms"][arm] = {
            "arm": arm,
            "bundle_sha256": bundle.sha256,
            "context_sha256": frozen.sha256,
            "started_after_utc": _utc(),
            "duration_s": duration_s,
            "outcome": outcome.model_dump(mode="json"),
            "verification_quote": verification_quote,
            "workspace_sha256": frozen.workspace_sha256,
            "context": applied_context,
        }

    # 7. Mechanical reference (arm C) — no model invocation
    mech = mechanical_entries(ranking.entries, cfg.protocol)
    record["arms_run"] = arms + ["C"]
    record["arms"]["C"] = {
        "arm": "C",
        "bundle_sha256": bundle.sha256,
        "ranking_sha256": ranking.sha256,
        "mechanical_entries": mech,
        "model_invocations": 0,
    }

    record["budget"]["ibkr_requests"] = ledger.real_calls()
    record["finished_utc"] = _utc()

    # 8. Persist per-pair record
    (cfg.out_root / "pair_record.json").write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-db", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--workspace-source", required=True)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args(argv)

    protocol = json.loads(Path(args.protocol).read_text(encoding="utf-8"))
    cfg = PairConfig(
        protocol=protocol,
        run_id=args.run_id,
        workspace_source=Path(args.workspace_source),
        out_root=Path(args.out),
    )

    def provider_factory(arm: str) -> Any:
        return CodexAutonomousCLIProvider(deduplicate_context=True)

    def ib_factory() -> Any:
        from ibkr_paper_30d.ibkr_research_tools import IBKRResearchToolbox
        toolbox = IBKRResearchToolbox(persistent_session=False)
        return toolbox._connect_authenticated(client_id=protocol["ibkr"]["client_ids"][0], readonly=True)

    record = run_pair(cfg, provider_factory=provider_factory, ib_factory=ib_factory,
                      live_db_path=args.live_db)
    print(json.dumps({"finished_utc": record["finished_utc"], "stop_reasons": record["stop_reasons"],
                        "budget": record["budget"], "arms_run": record["arms_run"]}, indent=1))
    return 0 if not record["stop_reasons"] else 1


if __name__ == "__main__":
    sys.exit(main())
