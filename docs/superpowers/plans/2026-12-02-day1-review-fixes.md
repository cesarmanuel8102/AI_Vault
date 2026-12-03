# Day1 Review Fixes Implementation Plan

> **For agentic workers:** Use Superpowers systematic debugging, TDD, parallel dispatch for independent file ownership, and verification before completion. Execute the already-authorized correction plan without a new approval pause.

**Goal:** Correct the reproduced review defects and publish a verifiable successor to PR #408 for local adoption.

**Architecture:** Preserve the existing provider, evidence and sync contracts; repair their boundary mismatches. Independent domains use disjoint file ownership and share only the final integrated test run. All Git commits, manifest regeneration and delivery documentation are coordinated by the root agent.

**Tech Stack:** Python, pytest, SQLite, Git, PowerShell 5.1.

**Spec:** `docs/superpowers/specs/2026-12-02-day1-review-fixes-design.md`.

## Global Constraints

- Base a922db03d49cd6678ba9789c9db777637e954ad1; branch `codex/day1-review-fixes`.
- Keep `_prompt_payload` and defaults unchanged from this base.
- Never start/arm/restart services or mutate broker/approval/epoch/clock state.
- No real model or broker invocation in regression tests.
- Do not claim Windows execution from Linux results.
- Root owns Git mutations, manifest, AGENTS and final runbook. Workers may edit only their assigned files and must record RED/GREEN results.

## Review Focus

- Combined malformed contracts must recover without accepting invalid decisions or retrying indefinitely (Task 1).
- Derived evidence cannot inherit scope from failed, mixed, stale or model-forged inputs (Task 2).
- Legitimate acquisition failures stay usable while unrelated workspace/other-sleeve evidence is rejected (Task 2).
- Hidden index changes and file aliases cannot earn a canonical sync/backup PASS (Task 3).
- Preparing a new launch binding must preserve original epoch, paused state and protected authorities (Task 4).

### Task 1: Recover combined provider contract errors

**Files:** `ibkr_paper_30d/autonomous_research.py`, `ibkr_paper_30d/autonomous_service.py`, `tests/ibkr_paper_30d/test_autonomous_codex_provider.py`, `tests/ibkr_paper_30d/test_autonomous_service.py`.
**Interfaces:** Preserve provider failure metadata and bounded repair count; service consumes that metadata to classify only verified recoverable failures.

- [x] Add a regression exercising real provider output validation and the service recovery path for simultaneous failures; show RED.
- [x] Repair the metadata/exception contract minimally; test single/combined errors, subsequent recovery and unrelated fatal exceptions.
- [x] Run both affected modules; record results and root-review the diff.

### Task 2: Preserve derived evidence and require acquisition relevance

**Files:** `ibkr_paper_30d/autonomy_toolbox.py`, `ibkr_paper_30d/research_telemetry.py`, `ibkr_paper_30d/economic_feedback.py`, associated evidence/workspace/telemetry tests. Do not edit Task 1 files.
**Interfaces:** Current-cycle research inputs and their host-verified scope produce bounded derived scope in the tool result; public economic validation consumes it without trusting stdout. Matching information gaps remain separate from resolution.

- [x] Add failing end-to-end script-result MODELED regression and negative scope cases.
- [x] Propagate authenticated input scope with existing result envelopes; preserve unknown when no unique verified scope exists.
- [x] Add failing public-validator regressions for empty workspace listing and wrong-sleeve gate evidence; maintain matching positive cases.
- [x] Correct relevance checks and run affected economic-feedback, toolbox/workspace and telemetry tests. Record RED/GREEN.

### Task 3: Verify canonical sync and independent backups

**Files:** `SYNC_LOCAL_CODEX_IBKR.ps1`, `tests/ibkr_paper_30d/test_local_sync_script.py`, a narrowly scoped portable verifier test module if needed.
**Interfaces:** Preserve existing parameters and V3 receipt compatibility. Approved target material is validated again against canonical files before PASS. SQLite verifier is the same production implementation exercised by portable tests.

- [x] Regress index flags with unchanged target blobs, canonical provenance failure and rollback without false PASS.
- [x] Reject hidden-index state and repeat approved-source verification in the canonical checkout; distinguish candidate/canonical evidence in receipt.
- [x] Regress source hardlinks, URI `#`/`%`, and sqlite_sequence mismatch using actual embedded verifier; implement minimal read-only fixes.
- [x] Run portable verification and supported sync tests. Add Windows cases without pretending Linux skipped cases ran. Record results.

### Task 4: Integrate, review and prepare local adoption

**Files:** kernel manifest; AGENTS pointer; final runbook; existing launcher/preparation tooling only if a concrete missing capability requires it.
**Interfaces:** Final source SHA is consumed through existing sync/release/launch authorities. No runtime state is changed here.

- [x] Inspect existing launcher binding tools and write a precise paused-state preparation procedure; add a narrow helper only if necessary and behavior-test it.
- [x] Verify prompt source unchanged, regenerate manifest, run integrated regressions and full suite with explicit platform outcomes.
- [x] Request independent whole-diff review and resolve material findings with regressions.
- [ ] Commit/publish to a new delivery branch and draft PR; verify remote source identity. Run available Windows CI and capture evidence.
- [ ] Update final runbook with verification and exact remaining local actions; deliver an honest readiness result.

## Progress and rulings

- Baseline: 575 passed, 8 skipped, 1 deselected on the exact a922db0 checkout; kernel 109 files and runtime material 121 files PASS. Review repro scripts are outside the repo under `/workspace/scratch/211e191348d4/day1_review_evidence/` and `day1_sync_integrity_repro.py`.
- Ruling: The user has already authorized these corrections and the prior delivery/synchronization work. Proceed with implementation and publication of a new isolated branch; do not merge or start the experiment.
- Ruling: Preserve current a922 prompt wording and its more precise executable-evidence requirement. Restoring a weaker claim would undermine the reviewed evidence correction; no new prompt text is required to fix the reproduced bugs.
- Pre-flight: Task 1 failure handling and Task 2 evidence validation share runtime behavior, so integrate through both provider/service and public-validator tests. Task 3 has disjoint files. Task 4 waits for all code changes before manifest/provenance verification and publication.

- Task 1 complete in working tree: RED 2 failed/2 passed, GREEN 182 passed/1 Windows skip/1 Windows deselection. Real service/provider/SQLite regression demonstrates three rejected attempts followed by a valid persisted NO_TRADE.
- Task 3 complete in working tree: RED 9 failed/1 passed; portable GREEN 10 passed, 20 native PowerShell cases await Windows. Candidate and canonical both run the real verifier.
- Initial full Linux run: 2972 passed, 197 skipped, six known Windows-dependent failures and six win32api collection errors. An additional missing tools import was caused by this isolated sparse checkout, not missing Git content; adding its tracked tools path produced 2 passing helper tests.
- Final review fix pass in progress: reject evidence upgrades through NO_DATA inputs and empty script outputs, match named script acquisition paths, retain pertinent failed workspace attempts. Corrected the runbook legacy-task fallback to PREPARED_BLOCKED_LEGACY_LAUNCH_BINDING; transition/authority generation is not task-only rebinding.

- Task 2 and review correction pass complete: initial RED 7 failed/8 controls passed; four review gaps RED 5 failed/5 controls passed; malformed path RED 1 failed/5 controls passed. Final six-module scope: 197 passed, 7 platform skips. Controls cover actual artifact-only computation, NO_DATA/INCONCLUSIVE/empty parents, matching failed workspace reads and unrelated script paths.
- Final review: no additional material findings in provider recovery, canonical sync/rollback, SQLite verifier or Windows workflow. The four evidenced Python findings were fixed with regressions; root corrected the legacy-task runbook fallback. No execution authority or original successor identity changed.

- Final Linux suite on corrected code: 2985 passed, 197 skipped, 6 native-Windows failures, 6 win32api collection errors. All six failing test functions are byte-identical to baseline. Kernel109 PASS identity66c09784f74dce0aff5b8b8b40989fc4ef6b0a679564772da939c7708cb04336; prompt unchanged.
- Ruling: Publish an isolated draft correction PR to obtain the required Windows validation; Linux cannot run native Win32/PowerShell tests. This does not mark native validation or local adoption complete. Exact source/CI status is bound in the PR after publication, so do not infer an unfinished implementation merely from the external delivery checkbox above.
