# Day1 Learning Reliability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Deliver reliable, efficient, versioned learning while retaining the current aggressive PAPER prompt and mandate.

**Architecture:** Replay the authoritative ledgers into reliable evidence, enforce truthful process feedback, and evaluate one prospective incumbent/candidate trial per sleeve locally. Existing workspace tools and research events carry immutable definitions, receipts and resumption context.

**Tech Stack:** Python, SQLite, Pydantic, pytest, existing PowerShell 5.1 sync.

**Spec:** `docs/superpowers/specs/2026-12-01-day1-learning-reliability-design.md`

## Global Constraints

- Preserve `_prompt_payload` text and aggressive mandate; new learning data and optional structured fields may flow through existing context/schema surfaces.
- Preserve model, reasoning configuration, healthy observation/trading cadences, PAPER execution gates and approvals.
- No external packages, network/model/broker calls in validation.
- New learning events use `autonomous_research_events`; caches are disposable and never authority.
- Integrity/persistence errors propagate; analytical incompleteness clears every corresponding current-context view.
- Optional fields absent from historical proposals must remain absent in serialized hashes.

## Review Focus

1. Pending opening commissions followed by partial closing fills must not fabricate completed trades (Task 1).
2. Prior-version inventory and future fee corrections must not leak into prospective evaluation (Tasks 1, 3).
3. Restart, reused IDs and changed source data must not reset trial budgets or accept stale results (Task 3).
4. Successful but irrelevant evidence, unavailable sleeves and model-visible provenance filtering must not bypass feedback (Task 2).
5. Crashes/tampering during memory writes must preserve recoverability without accepting unregistered bytes; prompt/mandate remains intact (Task 4).

## Execution

Owner authorization already covers implementation of the prior proposal; retain its mandate clarification. Work in `/workspace/scratch/211e191348d4/AI_Vault_learning` on `codex/day1-learning-reliability`, based on `056fc920`. Two bounded independent workers implement evidence and policy; the coordinator implements evaluation/runtime and memory. File ownership prevents shared edits. One fresh whole-branch reviewer follows integration. This uses parallelism without a reviewer/model invocation on every small task.

### Task 1: Correct economic evidence and reporting

**Files:** `decision_diagnostics.py`, optional `economic_fills.py`, `experiment_ledger.py`, `measurement_segment.py`, `reporting.py`, `_quote` in `ibkr_research_tools.py`; corresponding tests under `tests/ibkr_paper_30d/`.

**Interfaces:** Extend `build_economic_learning_projection(db, *, as_of_utc=None)` with JSON-safe `actual.closed_trades`, stable IDs, opening/final fill sequence, opening/closing timestamps, proposal/version hashes, expectations and coverage. Keep existing aggregate fields. Quote data adds source/capture time without new calls.

- [x] Write regression tests for pending fees, same-order partial fills, repeated round trips, exact cited shadow contract, stale/early quotes and late fee reporting.
- [x] Run focused tests and record expected failures against the baseline.
- [x] Implement inventory, fee and shadow contracts from spec A; do not filter away cross-boundary inventory.
- [x] Run regret, risk-diagnostics, measurement-segment and experiment-ledger suites; expected all pass.
- [x] Commit this task's files and record results in the ledger.

### Task 2: Make feedback obligations verifiable

**Files:** `economic_feedback.py`, `research_telemetry.py`, `autonomous_state.py`; corresponding tests. Coordinator owns model declarations and provider-history wiring in `autonomous_research.py`.

**Interfaces:** Preserve `build_economic_feedback_policy` and `validate_economic_feedback_turn`. Add per-sleeve stagnation and structured methodology revision requirements through context/schema. Use pure evidence validators consistently on the host and provider repair paths.

- [x] Reproduce aliases split 3+3 losses, failed quote candidate count, other-sleeve progress masking stagnation, unrelated snapshot gap resolution and unchanged ADAPT artifact.
- [x] Observe RED, then implement canonical aggregation, qualified counts, per-sleeve policy and evidence matching.
- [x] Add optional `methodology_revision` with verifiable method artifact reference; absence remains valid unless adaptation is required.
- [x] Run feedback, telemetry, autonomous-state and affected research/provider tests; expected all pass.
- [x] Commit this task's files and record results.

### Task 3: Prospective evaluation, calibration and bounded compute

**Files:** new `learning_evaluation.py`, new `learning_contracts.py`, new `learning_cache.py`; `autonomous_runtime.py`, optional model fields in `autonomous_research.py`; new `test_learning_evaluation.py`, `test_learning_runtime.py`, `test_learning_cache.py`.

**Interfaces:** `build_learning_context(db, *, workspace, bundle, projection) -> dict`; `synchronize_learning_artifacts(db, *, workspace, as_of_utc) -> dict`; `cached_economic_projection(db, *, builder) -> dict`. Version/trial records are hash-verified events; no new canonical table. Optional proposal `method_version_sha256` is omitted when None.

- [x] Add tests for current-report clearing on analytical failure, immutable registrations, backdating, overlap, version binding and missing/unknown usage.
- [x] Observe RED; implement typed definitions/plans and idempotent durable registration with host time/source watermarks.
- [x] Add chronological paired evaluation/calibration tests, including early fills, late fees, unequal samples and no automatic promotion; observe RED then implement.
- [x] Add cache tests for repeat lookup, relevant late-fee invalidation, unrelated events, restart, corrupt cache and full replay equality; observe RED then implement.
- [x] Wire current context, bounded trial status/action and attempt/token budgets using PR #405 receipts. Exceeding a learning budget never interrupts operational safety or forces a trade.
- [x] Run new learning tests plus runtime/provider/economic suites; expected all pass.
- [x] Commit implementation and evidence.

### Task 4: Recoverable memory and persistent resumption

**Files:** `autonomy_workspace.py`, `autonomy_bootstrap.py` if needed; workspace tests; root `AGENTS.md`; `docs/superpowers/runbooks/2026-12-01-day1-learning-reliability.md`.

**Interfaces:** Existing `write_artifact`, `delete_artifact`, `read_artifact`, `summary` retain signatures. Add verified immutable historical content/recovery and relevant bounded summaries. Handoff links exact runtime schemas and trial examples.

- [x] Reproduce interrupted artifact update/delete and prior-hash loss with controlled failures; observe RED.
- [x] Implement content-addressed retention and registry-bound recovery; reject corruption/unregistered content and preserve legacy reads.
- [x] Add relevant memory selection without dropping authoritative facts or unresolved obligations; test older relevant artifact inclusion and bounded output.
- [x] Write the resumption instructions, skills reminders and Windows validation/sync runbook; a fresh reviewer must be able to resume from these files.
- [x] Verify unchanged prompt construction against base and preserved optional-field serialization.
- [x] Run workspace/bootstrap/new learning suites and commit.

### Task 5: Integration, review and publish

- [x] Run focused integrated tests, inspect failures and fix root causes with regressions.
- [x] Stage new runtime modules, regenerate and verify kernel manifest.
- [x] Run full IBKR suite; compare against six failures/seven collection errors previously observed on Linux and report exact remaining limitations.
- [x] Request one independent whole-branch review against the spec and Review Focus; reproduce/fix material findings.
- [x] Record exact commands, counts, SHA/tree/manifest and remaining local gates in runbook/handoff.
- [x] Publish a review branch/PR including consumption work using verified tree equality and compare-and-swap ref updates.
- [x] Verify remote final tree/branch and clean local working tree; report prepared vs actually deployed truthfully.

## Verification after material review fixes

The independent whole-branch review found 1 critical and 9 important issues. All were reproduced and addressed in one integrated pass, with bounded workers reused for independent evidence/policy domains. The design and runbook record the resulting rulings and limitations.

Final focused integration: **649 passed, 8 skipped, 1 deselected**, 7 warnings, 13.30s. Twenty-seven relevant test modules include the learning contracts/evaluation/cache/memory/runtime, economic evidence/feedback/telemetry/state, broker/reports, provider accounting, workspace, provenance and kernel closure. The sole deselection is the pre-existing Windows taskkill test, exercised again without exclusions by the full IBKR suite.

Existing `_prompt_payload` source matches base exactly: `998118e911fa5636df2142401d60b35b75f17bc6757604cf2683e6ea44055006`. Runtime context and optional schemas are deliberately extended; this does not claim an identical rendered input.

Regenerated kernel: 109 tracked files; verified content manifest `bb100ea468cb5541950fb5142c416d03a5f57b76f1220b7369ab182dca0392c8`.

Full-suite final after correcting the staged-sandbox compatibility fixture: **2919 passed, 177 skipped, 6 failed, 7 collection errors**, 8 warnings, 86.16s. Every remaining failure/error identifier equals the recorded baseline; no Windows controls were modified to make Linux pass. Additional sandbox/workspace compatibility: **36 passed, 7 skipped**.

Publication: draft PR #406 against `codex/day1-consumption-efficiency`; code commit `b37e65ac308d37b7c4f12d5354c3686b66018f68`, remote tree `e5c7e9dc9bd04a542fc420619a840668e824497b` equals local reviewed snapshot `ca300cbd50562bf4dfa6f305ca150be60d1cf5ce`. The remote branch was fetched and verified. A following closure commit only updates this plan and the runbook. Windows synchronization/validation/recertification remain deployment prerequisites, explicitly outside the observed cloud result; no service or order was started.
