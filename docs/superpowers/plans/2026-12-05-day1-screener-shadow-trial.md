# Day1 Screener Shadow Trial — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A no-order shadow runner that compares the Day1 agent without (A) and with (B) a frozen advisory screener, plus a deterministic mechanical reference (C) and an A/A repeat, on identical Day1 snapshots.

**Architecture:** New package `ibkr_paper_30d/screener_trial/`. It reuses `AutonomousResearchLoop`, `CodexAutonomousCLIProvider`, `AutonomyToolbox` and `IBKRResearchToolbox.validate_proposal`. It never calls `run_autonomous_cycle`, never receives a `database` or `executor`, and wraps the toolbox with read-only guards and a per-pair market cache. Day1's bundle is read `mode=ro`. Production context is rebuilt once per batch on a consistent SQLite backup in D: and frozen with a hash.

**Tech Stack:** Python 3.11, ib_insync 0.9.86, sqlite3, pytest.

**Spec:** `docs/superpowers/specs/2026-12-05-day1-screener-shadow-trial-design.md` (+ owner decisions 2026-12-05, §12 of the spec).

## Global Constraints

- No order transmission. No `placeOrder`, no `whatIfOrder` in this pilot (owner Q1): broker margin/commission feasibility = `NOT_EVALUATED`.
- IBKR: host `127.0.0.1`, port `4002`, `readonly=True`, clientIds `19950–19959` only.
- Never write to `C:\AI_VAULT_IBKR\state`, Day1's DB, ledger, memory or workspace. Live DB opened only with URI `mode=ro`.
- All trial outputs, TEMP/TMP, workspace copies and DB backups under `D:\AI_VAULT_IBKR_WORKTREES\trial_runs\`.
- Model invocation: `gpt-5.6-sol`, effort `max`, `max_rounds=4`, `≤8` requests/round, `timeout_seconds=600`, identical across arms.
- Ceilings (not targets): 14 model invocations, 800 IBKR requests (counting probe, qualifications, screener, verification, ex-post reads). HISTORICAL_BARS ≤ 20 per 10 min.
- Stop on: Day1 provider/broker-state failure rate above its trailing-24h rate during the trial window, Day1 kill switch triggered, pacing error (162/420) on trial clientIds, C: free < 2 GB, any ceiling reached.
- Primary P&L requires a live (`marketDataType=1`) bid/ask with a verifiable source timestamp at entry and at each horizon; bar closes are sensitivity only (INFERENCE).
- C uses the same cost model, evidence standard and normalized notional as A/B; A/B-vs-C compared only on the common direct-instrument universe.
- Screener coverage recorded as partial: 25 STK + 15 ETF quoted vs owner mandate (≥50 high-cap + ETFs).

## Review Focus

1. Pairs where Day1 acted on the same bundle → must be excluded from economics (test in Task 7).
2. A cached error/timeout must never be replayed to the other arm (test in Task 3).
3. A proposal whose limit is incompatible with the verification bid/ask → "no fill", net 0, counted (test in Task 8).
4. Quote with `marketDataType != 1` or missing source time → never "executable" (test in Task 8).
5. Context freeze must disable `learning_budget_refresher` so the prompt cannot drift with wall clock (test in Task 5).

---

### Task 1: Quote-timestamp probe

**Files:** Create `ibkr_paper_30d/screener_trial/probe_quotes.py`; Test `tests/ibkr_paper_30d/screener_trial/test_probe_quotes.py`.

**Interfaces:** Produces `run_probe(ib, specs: list[ProbeSpec], *, seconds: float, clock) -> list[dict]` and CLI `python -m ibkr_paper_30d.screener_trial.probe_quotes --out <jsonl> --families crypto|stk|opt|bag|all`.

- [ ] Test: with a fake IB whose wrapper emits `tickByTickBidAsk(reqId, time=1765000000, …)`, the record contains `raw_callback_time_epoch=1765000000`, `wrapper_stored_time` (ib_insync `lastTime`), `local_receipt_utc`, `market_data_type`, contract `conId/localSymbol`, bid/ask/sizes, errors list, and `classification` ∈ {`TICKS_RECEIVED`,`SESSION_CLOSED`,`NO_PERMISSION`,`CHANNEL_UNAVAILABLE`,`NO_TICKS_IN_SAMPLE`}.
- [ ] Test: error 354 → `NO_PERMISSION`; 10167/marketDataType 3 → not live; no ticks → `NO_TICKS_IN_SAMPLE`.
- [ ] Implement: wrap `ib.wrapper.tickByTickBidAsk` on the probe instance only to capture the raw `time`; subscribe `reqMarketDataType(1)`, `reqMktData` (generic ticks `233` for RT_VOLUME), `reqTickByTickData(…,"BidAsk")` one contract at a time; cancel after `seconds`. Field named `raw_callback_time_epoch`, never "exchange time".
- [ ] Run tests; commit.

### Task 2: Frozen protocol

**Files:** Create `ibkr_paper_30d/screener_trial/protocol.py`, `trial/PROTOCOL_v1.json` (generated); Test `test_protocol.py`.

**Interfaces:** `load_protocol(path) -> Protocol` (frozen pydantic), `protocol_sha256(p) -> str`, `screener_sha256() -> str` (sha256 of `screener.py` source + params).

- [ ] Test: hash stable across loads; any field change changes hash; loader rejects a file whose embedded `screener_sha256` ≠ current screener source hash.
- [ ] Implement with the spec values: universes (§5.1), filters (price ≥ 5, spread ≤ 15 bp STK / 20 bp CRYPTO), score, tie-breaks, top 10 for B, top 3 for C, normalized notional = 1,000 USD per entry, horizons [1h, 4h, 24h, declared], commission schedules, executable standard (§6), sensitivity tolerance (receipt ≤ 2 s, age ≤ 5 s), salts `run_salt`, `aa_salt`, A/A modulus 3, cache window 25 min, comparability threshold 20 min, ceilings, stop criteria, coverage note.
- [ ] Commit.

### Task 3: Read-only shadow toolbox

**Files:** Create `ibkr_paper_30d/screener_trial/shadow_toolbox.py`; Test `test_shadow_toolbox.py`.

**Interfaces:** `ShadowToolbox(inner: AutonomyToolbox, cache: PairMarketCache, ledger: RequestLedger, arm: str)` exposing `manifest, execute, execute_with_history, validate_proposal, validate_position_action, validate_open_order_action, workspace_summary, workspace`; `PairMarketCache(window_seconds, clock)`; `RequestLedger.record(...)`, `.real_calls()`; `ReadOnlyIBGuard(ib)` raising `TransmissionBlocked` on `placeOrder/cancelOrder/whatIfOrder`.

- [ ] Tests: cacheable tools hit on identical normalized args within window (`HIT`), miss after window (`MISS_WINDOW_CLOSED`); errors/timeouts not cached (second arm calls again, two real calls recorded); WORKSPACE/RUN_RESEARCH_SCRIPT/QUANTCONNECT never cached; BROKER_FEASIBILITY tool returns `{"success": False, "error": "BROKER_FEASIBILITY_NOT_EVALUATED_READ_ONLY_TRIAL"}` without touching IB; `ReadOnlyIBGuard.placeOrder/whatIfOrder` raise; static test: no module in `screener_trial` imports `autonomous_execution`, `authoritative_broker_writer`, `broker_writer_capability`, `open_order_management`, `production_continuity_runtime`.
- [ ] Implement; commit.

### Task 4: Shadow validation (structural + continuity, feasibility NOT_EVALUATED)

**Files:** in `shadow_toolbox.py`; Test `test_shadow_validation.py`.

**Interfaces:** `ShadowToolbox.validate_proposal(proposal, bundle) -> ProposalValidation` calls the real `IBKRResearchToolbox.validate_proposal(proposal, bundle, ib=NotEvaluatedBroker())`; if the call reached the broker step, returns `passed=True`, `reason_codes=("BROKER_FEASIBILITY_NOT_EVALUATED",)`, `broker_evidence={"broker_feasibility": "NOT_EVALUATED", "structural": "PASS"}`; otherwise returns the real failure. Records `structural_pass` in the ledger. Same pattern for position/open-order actions.

- [ ] Test (end-to-end, real validator, FakeIB what-if from `test_broker_feasibility_runtime.WhatIfOnlyBroker`): NVDA proposal passes the full validator and `AutonomousResearchLoop` continuity checks with advisory ranking `[SPY]` and with `[]` — through the runner entry point of Task 7.
- [ ] Test: same proposal without continuity plan when `authority_contract_required` → `CONTINUITY_PLAN_REQUIRED`; with understated max loss → `DECLARED_MAX_LOSS_UNDERSTATES_STRUCTURE`; with FakeIB warning text → `BROKER_FEASIBILITY_WARNING_BLOCK` (full validator).
- [ ] Test: validator-readable `workspace_context` keys = {`economic_feedback_policy`}; mutating `advisory_candidate_screen` never changes any validation result (5 proposals).
- [ ] Implement; commit.

### Task 5: Snapshot source and frozen production context

**Files:** Create `ibkr_paper_30d/screener_trial/snapshot.py`, `context_freeze.py`; Tests `test_snapshot.py`, `test_context_freeze.py`.

**Interfaces:** `latest_day1_bundle(live_db_path) -> tuple[TraderInputBundle, dict]` (mode=ro; returns bundle + `{decision_cycle_id, bundle_utc, result_decision, accepted}`); `pair_eligibility(bundle, now_utc, max_age_s=900) -> (bool, reasons)`; `day1_acted_on(live_db_path, cycle_id) -> bool`; `consistent_backup(live_db_path, dest) -> dict` (single-step `backup(pages=-1)` from a `mode=ro` connection; records duration, bytes, C: free before/after); `freeze_context(backup_db, bundle, workspace_copy, toolbox) -> FrozenContext{context, bootstrap, learning_method_definitions, sha256}`; `apply_frozen_context(provider, frozen, advisory=None)` sets `workspace_context` (+ `advisory_candidate_screen` only if given), installs bootstrap, sets `learning_method_definitions`, and sets `learning_budget_refresher=None`.

- [ ] Tests on temp DBs: ro open cannot write (raises); eligibility reasons; acted-on detection; freeze hash stable for same inputs and includes `economic_feedback_policy`; `apply_frozen_context` A vs B differ only by the advisory key; refresher disabled.
- [ ] Implement; commit.

### Task 6: Screener v1 and arm C

**Files:** Create `screener.py`, `mechanical.py`; Tests `test_screener.py`, `test_mechanical.py`.

**Interfaces:** `build_ranking(toolbox, protocol, sleeve_eligible: dict, cutoff_utc) -> Ranking{entries[], inputs[], coverage, sha256}`; `mechanical_entries(ranking, protocol) -> list[CandidateEntry]`.

- [ ] Tests with fake toolbox: filters, score = ret − spread, tie-breaks, top-10/top-3, inputs carry capture time + hash, request count ≤ 60, coverage note `PARTIAL_25_STK_15_ETF_OF_MANDATE_50_PLUS_ETFS`.
- [ ] Implement; commit.

### Task 7: Pair runner

**Files:** Create `runner.py`, `__main__.py`; Test `test_runner_smoke.py`.

**Interfaces:** `run_pair(cfg, *, provider_factory, ib_factory, live_db_path, out_dir, clock) -> PairRecord`; CLI `python -m ibkr_paper_30d.screener_trial run-pair|probe|capture-horizons|summarize|status`.

- [ ] Smoke test (all four arms simulated: `SequenceProvider`, fake IB): A/B order = parity of `sha256(run_salt||cycle_id)`; A/A when `sha256(aa_salt||cycle_id) mod 3 == 0`; A and B receive same bundle sha and request (except invocation_id); per-arm workspace copies; JSONL per arm with monotonic phase timings (acquisition, deliberation, validation), verification quote, budget counters; no file written outside `out_dir` (path monitor); excluded-economics flag when Day1 acted on bundle; stop when a ceiling is reached.
- [ ] Implement; commit.

### Task 8: Horizon capture, evaluation, summary

**Files:** Create `evaluate.py`; Test `test_evaluate.py`.

**Interfaces:** `capture_due_horizons(run_dir, toolbox, now)` (idempotent; live quote with source-time check at 1h/4h/24h/declared); `score(run_dir, protocol) -> rows`; `summarize(run_dir) -> (table, sha256)`.

- [ ] Tests: executable standard (live type 1 + verifiable source time + limit compatible + ≤5 s); limit incompatible → NO_FILL net 0; missing source time → `PENDING_SOURCE_TIME` with receipt-based sensitivity labelled INFERENCE; bar-close only as `SENSITIVITY_BAR_CLOSE`; commissions per schedule; normalized notional; C vs A/B on common universe only; discordant pairs; session-clustered bootstrap; summary regenerated byte-identical from JSONL.
- [ ] Implement; commit.

### Task 9: Operation (no code)

- [ ] Run probe (crypto now; stk/opt/bag at Monday open). Record results.
- [ ] Smoke run with simulated arms; regenerate summary twice; compare hashes.
- [ ] When Day1 has an accepted cycle and a fresh eligible bundle: backup → freeze → one pair A/B. Check Day1 impact (stop criteria) before any second pair.
- [ ] Report: SHA/branch, protocol hash, tests, logs, comparison table, measured vs pending, cost of extension.
