# Day1 Consumption Efficiency Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Delivery:** Published in draft PR [#405](https://github.com/cesarmanuel8102/AI_Vault/pull/405) on `codex/day1-consumption-efficiency`. Code and independent review are complete; Windows synchronization, full target-host validation and existing recertification remain pending.

**Goal:** Reduce redundant Day1 provider work and expose actual consumption without reducing model capability or host safeguards.

**Architecture:** A small provider-consumption module owns sanitized receipts, error classification and exact model-context references. The existing provider records every attempt, the runtime persists receipts, and the service schedules persistent-failure cooldowns while preserving observation and continuity supervision.

**Tech Stack:** Existing Python, pytest, SQLite and PowerShell 5.1; no new production dependency.

**Spec:** `docs/superpowers/specs/2026-12-01-day1-consumption-efficiency-design.md`

## Global Constraints

- Preserve `gpt-5.6-sol`, current reasoning-by-phase, research limits, healthy cadences, PAPER boundaries and single-writer controls.
- Preserve financial evidence, model provenance, frozen bundle hashes and existing acceptance/rejection contracts.
- No live model or broker calls in validation; use injected process runners and broker fixtures.
- No new production dependencies; Windows handoff remains compatible with PowerShell 5.1.
- Do not start trading, edit owner authorization, reset the experiment, or bypass approved-HEAD/kernel/recertification checks.
- Do not overwrite a dirty local checkout or force-push a shared branch.

## Review Focus

- Failed/repaired CLI attempts must not disappear or be counted twice; absent or malformed usage must stay unknown.
- Prompt references must resolve after compaction and retain all report qualifiers and immutable original hashes.
- Error classification must not treat model/tool text or transient throttling as a persistent provider condition.
- A restarted service must preserve an unexpired cooldown without starving broker observation or watchdog supervision.
- A synced Git SHA is not local deployment authorization; manifest and successor recertification checks must remain effective.

---

### Task 1: Attempt accounting and durable receipts

**Files:** Create `ibkr_paper_30d/provider_consumption.py`; modify `autonomous_research.py`, `autonomous_runtime.py`, `day1_launch.py`; create `tests/ibkr_paper_30d/test_provider_consumption.py`; extend provider/runtime tests.

**Interfaces:** `extract_usage(output: str | bytes | None) -> dict`; `persist_provider_attempt(db, receipt: dict) -> None`; provider `attempt_observer`, `last_attempt_receipts`, and a recorded process boundary shared by ordinary/canary turns. Receipts carry unique attempt ID, invocation/cycle ID, round, semantic/process attempt, actual serialized payload bytes, phase, effective effort/search, duration, exit/error/validation outcome and nullable token counters.

- [x] Write usage tests with literal counts (input 100, cached 60, output 10), missing/malformed fields and multiple completed turns; run and observe failure for the missing implementation.
- [x] Implement conservative JSONL usage extraction without counting reasoning twice or equating missing data to zero; rerun tests, expecting PASS.
- [x] Write injected-runner tests for two transient failures then success, semantic rejection then correction, timeout with partial JSONL, and canary instrumentation; observe failures for missing receipts.
- [x] Implement recording around the actual process boundary, flushing pending receipts on retries and public method exit; persist sanitized receipts before evidence is discarded.
- [x] Verify persistence even when the cycle raises, observer cleanup, no consumption events in model history, and no raw secret/model text in receipts; expect PASS.
- [x] Run the provider/runtime regression tests, inspect results, then commit this task.

### Task 2: Lossless prompt representation and bounded repairs

**Files:** Modify `provider_consumption.py`, `autonomous_research.py`; extend `test_provider_consumption.py`, `test_autonomous_codex_provider.py`.

**Interfaces:** `deduplicate_model_context(payload: dict) -> dict`; existing `_fit_provider_prompt` remains the size/old-history policy. Provider comparison flag `deduplicate_context: bool = True`. References use explicit in-prompt JSON pointers; original payload is never mutated.

- [x] Write tests that expand generated references and recover the exact original economic/continuity data, including qualifiers and distinct nonduplicate fields, and assert a smaller serialized payload on a representative duplicate fixture; observe failures.
- [x] Implement only exact duplicate references, preserve full host inputs/hashes, and leave tiny/nonduplicate values unchanged; expect PASS.
- [x] Write a real-validator fixture with both continuity and economic errors, requiring both in the first repair and a corrected valid result; observe failure before changing validator ordering.
- [x] Collect independent errors together without relaxing final validation; keep the existing single-error behavior compatible; expect PASS.
- [x] Write a final assembled repair payload boundary test requiring explicit failure before the oversized process call; observe failure, then apply the existing fit policy after repair assembly in both provider paths; expect PASS.
- [x] Run prompt, provider, fast-activation, economic-feedback and runtime regressions; inspect results, then commit this task.

### Task 3: Persistent-failure cooldown and delivery

**Files:** Modify `provider_consumption.py`, `autonomous_research.py`, `autonomous_service.py`; extend consumption/provider/service tests; update `IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`; add `docs/superpowers/runbooks/2026-12-01-day1-consumption-efficiency.md`.

**Interfaces:** `classify_provider_failure(stdout, stderr, returncode) -> str | None`; persistent failure codes are explicit exhaustion/auth/configuration codes. Service records epoch-scoped `AUTONOMOUS_PROVIDER_COOLDOWN` with UTC expiry and resumes at expiry. Default cooldown is 900 seconds. Existing recoverable error policy handles unknown/transient failures.

- [x] Write table-driven classification tests for provider error events, known CLI authentication/quota diagnostics, transient rate limits and misleading model/tool content; observe failures.
- [x] Implement conservative classification and skip internal retries only for classified persistent failures; verify existing transient retry behavior still passes.
- [x] Write service tests for pause, continued observation, stop responsiveness, expiry recovery, restart restoration and invalid hash/other-epoch rejection; observe failures.
- [x] Implement durable cooldown without changing healthy scheduling or stopping the independent watchdog; verify PASS.
- [x] Run the full IBKR suite with output captured; diagnose concrete failures and record any environmental limitations.
- [x] Stage the new module, regenerate and verify the existing kernel manifest, and document exact branch/SHA synchronization and local authorization constraints.
- [x] Commit tested changes; run independent whole-branch review, fix Important/Critical findings with RED/GREEN tests, and rerun the relevant complete suite.
- [x] Publish the delivery branch and reviewable PR using existing user authorization. Verify remote files/HEAD. If no Windows execution surface is available, deliver the exact sync procedure and state local sync remains pending.
