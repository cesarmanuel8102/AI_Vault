# Day1: corrections after independent review

## Resume here

Cesar authorized these corrections after the independent review of PR #408. Delivery branch: `codex/day1-review-fixes`, based on `a922db03d49cd6678ba9789c9db777637e954ad1`. This branch retains the Windows and learning lineages already merged there. The final delivery SHA and CI results belong to this branch's correction PR; use the exact reviewed SHA, not a moving ref alone.

Spec: `docs/superpowers/specs/2026-12-02-day1-review-fixes-design.md`.
Plan: `docs/superpowers/plans/2026-12-02-day1-review-fixes.md`.
Previous local integration: `docs/superpowers/runbooks/2026-12-02-day1-local-learning-integration.md`.

## Behavior being corrected

- Mixed provider contract errors must remain recoverable after bounded repairs; invalid decisions must never be accepted as a recovery shortcut. The next valid cycle can proceed.
- Derived research must carry verified current-cycle input scope so a valid calculation can support MODELED. Script stdout does not grant scope or executable authority.
- Information acquisition attempts must be pertinent to the declared need. Listing an empty folder or citing another sleeve's closure is insufficient.
- Sync PASS must describe the actual canonical checkout after advance. Hidden Git index state is rejected and the canonical code is checked against the approved candidate.
- A backup must be a different physical file, use an escaped read-only SQLite URI, and preserve persistent counters as well as application rows.

## Prompt and operating authority

This correction keeps the a922db0 `_prompt_payload` source unchanged; baseline SHA256: `fe3a39aa74f5b9a16fba2bc7612cbaa91b64db313f1552abb33d9ffb2f4cbb4f`. The aggressive PAPER objective and `gpt-5.6-sol` / `max` defaults remain. The earlier integration's clarification that execution-cost context alone does not prove a currently executable market remains in place. No second model, fixed risk percentage or permanent extra critique call is introduced.

Publication, Windows synchronization, runtime-release authorization, product recertification and starting a cycle are separate states. This cloud delivery does not claim to have observed the owner's local filesystem or protected receipts. Do not start/arm/restart services simply because credits are available.

## Windows adoption checklist for local Codex

1. Read this runbook and the latest correction PR. Inspect the actual canonical HEAD, tracked/untracked/ignored state, active processes and the `CodexIBKRMarketDataGate` task. Preserve the existing pilot/supervisor pause. Do not discard local changes or reset state.
2. Fetch `codex/day1-review-fixes` and require its remote HEAD to equal the exact delivery SHA. Require the current canonical HEAD to be an ancestor. If Windows has new commits, integrate those in an isolated checkout first; do not reset or force the canonical checkout.
3. Materialize the target version of `SYNC_LOCAL_CODEX_IBKR.ps1` into a temporary directory using the exact Git blob bytes. Windows PowerShell 5.1 redirection can change encoding; use a byte-preserving Git/Python extraction. The sync script checks its executing blob against the target, so invoking the old checkout's script is insufficient.
4. Make a fresh, consistent SQLite backup while writers remain paused, using SQLite's backup API. Produce a fresh `DAY1_SQLITE_CONSISTENT_BACKUP_V2` manifest for the exact canonical database and actual distinct backup file. The manifest's logical identities must use the verifier shipped in this correction, including `sqlite_sequence`; do not reuse the older logical digest algorithm. Require the script's independent comparison and integrity check to pass.
5. Run the materialized script from elevated Windows PowerShell 5.1, supplying `-RepoRoot 'C:\AI_VAULT_IBKR'`, `-Branch 'codex/day1-review-fixes'`, `-ExpectedHead` with the exact reviewed 40-character SHA, and `-StateBackupManifest` with the fresh manifest path. Do not use `-SkipTests` or `-TestMode` for deployment.
6. Verify the protected canonical `C:\ProgramData\CodexIBKR\local_repository_sync_receipt.json`: V3/PASS, exact local/remote/expected HEAD, canonical root and provenance, matching material/inventories, successful validation, and receipt ACL evidence. Preserve the raw test log/XML and backup manifest locally.
7. Through the existing authorized runtime-release procedure, validate/record the release for the new exact SHA and current adapter. A release for a922db0 does not automatically authorize a later correction. Do not modify approvals, original successor definitions, signatures, epoch or clock to force agreement.
8. Prepare the inherited launch task for the new release **while it remains disabled**. Export its current XML first. Preserve principal, credentials, triggers, settings, task name/path and transition-authority path. Verify its existing action selects the successor launcher `RUN_IBKR_MULTI_UNIVERSE_SERVICE.ps1`; require one unambiguous `-ApprovedHead` binding and update that binding to the authorized final SHA. Re-read the task and confirm it is still disabled and otherwise unchanged. If it still points at a retired predecessor launcher, report `PREPARED_BLOCKED_LEGACY_LAUNCH_BINDING`. A task-only replacement must first be defined from the actual existing successor authority and preserve its identity; changing only the hash is insufficient. Do not run `tools/prepare_supervision_pilot.py prepare` or `refresh` as a launcher-rebinding shortcut: those commands prepare transition/authority artifacts, not merely a task action.
9. Run the successor launcher with the actual root, final approved HEAD, existing transition authority, actual Python executable and `-ValidateOnly`. This proves argument/root/head binding only; it does not perform the full runtime preflight or product recertification. Separately retain the current runtime-release and required active-recertification evidence. A disabled task deliberately cannot pass an enabled-scheduler launch gate yet.
10. Report `PREPARED_PAUSED` only when code, sync receipt, release and disabled launcher binding all agree. Starting/enabling the service and any subsequent trading require the existing separate operating authorization. No epoch/clock restart is needed merely to adopt this code.

Do not use `FINALIZE_IBKR_PREREQUISITES.ps1 -Stage Activate` to repair this successor binding: that branch of the finalizer selects the legacy market-data launcher and original epoch activation. Do not rewrite the historical owner/successor receipt to the new code SHA. Use the current effective runtime-release mechanism while preserving the original successor identity.

## Evidence the next agent must return

- Final canonical Git HEAD and tracked status, with any unexpected index flags or local commits reported.
- Protected V3 sync receipt and its ACL evidence, with consistent backup identities and canonical verification.
- Full Windows test results for that exact code; distinguish skipped cases, especially elevated/non-elevated auditor and WSL2 cases.
- Effective runtime-release HEAD and current adapter validation through the existing mechanism.
- Exported task arguments and enabled/disabled state before/after; successor authority path preserved.
- Explicit distinction between `PREPARED_PAUSED`, recertified and actually running. Credit availability alone proves none of these.

## Validation record

The previous independent review baseline passed 575 focused tests with 8 skips and one Windows-specific deselection. The correction was developed from failing regressions and received an independent whole-diff review. That review found four additional evidence cases and one unsafe legacy-task instruction; all were addressed in the final correction pass. Tests preserve valid artifact-only script outputs and matching failed acquisitions while rejecting unsupported upgrades.

| Verification before publication | Observed result |
| --- | --- |
| Provider/service modules | 182 passed, 1 Windows skip, 1 Windows-only deselection |
| Economic evidence and tool/workspace modules after review corrections | 197 passed, 7 WSL2/platform skips |
| Portable production sync/SQLite verifier | 10 passed; 20 additional native PowerShell cases require Windows |
| Final full Linux Day1 suite, no test exclusions | 2985 passed, 197 skipped, 6 Windows-dependent failures, 6 Windows import/collection errors, 79.39 seconds pytest time |
| Prompt source | Identical to a922db0, SHA256 shown above |
| Kernel manifest | PASS, 109 files, identity `66c09784f74dce0aff5b8b8b40989fc4ef6b0a679564772da939c7708cb04336` |

The six Linux failures are the existing tests for direct Windows `taskkill` fallback; QuantConnect's `SystemRoot` environment; three Windows-drive/WSL sandbox paths; and `cmd /c mklink` runtime symlink rejection. Their test-function source is unchanged from a922db0. The six collection errors import `win32api` through day1_launch: test_canary_launch_authority, test_capital_amendment, test_day1_launch, test_production_continuity_runtime, test_recertification_launch_binding and test_session_evidence. This is not a claim of a fully passing Windows suite.

An initial tools.prepare_supervision_pilot import error came from the isolated review checkout's sparse paths. The tool is already tracked in the baseline; adding tools to this worktree's sparse inclusion made both existing helper tests pass. No missing-file fix or operational tool change was made.

Full Linux command: `python -m pytest tests/ibkr_paper_30d -q --continue-on-collection-errors -o asyncio_default_fixture_loop_scope=function --disable-warnings --tb=short`. New regressions use temporary state and simulated external boundaries; no live model process or broker order was required.

The new `.github/workflows/day1-review-validation.yml` runs the full suite with Windows PowerShell 5.1, retains JUnit/logs and exact source SHA, and independently verifies kernel/runtime material. CI evidence and publication status are recorded on the correction PR after pushing its immutable source commit. The workflow uses a clean hosted Windows runner; a passing run still does not establish the owner's protected receipt, local ACL, scheduler binding or runtime authorization. Those remain the local adoption checklist above.

## Follow-up for stale execution-lock recovery

Branch `codex/day1-lock-observer` follows `fa6db936adb27f7abb319545fd5ec4d871a6ba30`. Windows can omit the command line of a live process from the psutil snapshot. The observer now returns an ambiguous result when a potential launcher lacks a readable command line or the process image still cannot be identified. If psutil also omits the name, the observer checks the Windows Terminal Services process list for the image name. A known unrelated image such as Secure System can be excluded. A visible Day1 launcher still blocks recovery as an active competing authority.

The Windows regression uses a temporary SQLite database and a unique native mutex with simulated process metadata. Three cases reproduced unsafe acquisition before the fix. The test also covers a visible competing launch and verifies successful acquisition after a confirmed dead owner with no competing authority. The focused Windows run passed all 200 tests across execution-lock, launcher, supervision, kernel and provenance modules. The full local Windows Day1 suite passed 3,498 tests with zero failures, errors or skips. Local JUnit reports are at `E:/AI_VAULT_IBKR_BACKUPS/day1-lock-observer-focused-windows.xml` and `E:/AI_VAULT_IBKR_BACKUPS/day1-lock-observer-windows.xml`. The regenerated manifest covers 109 files and has SHA256 `810d0f7b21e11379f944bb7a031cadf00500c4e24be577475cce481812da64e9`.

The workstation rehearsal used the real process observer and copied only the canonical lock record into a disposable database. It recovered generation 319 and acquired generation 320 with `STALE_OWNER_RECOVERED`, `ACQUIRED` and inspection reason `RECORDED_PROCESS_DEAD`. Canonical generation 319 remained intact, and the rehearsal conferred no order authority. Local evidence is in `E:/AI_VAULT_IBKR_BACKUPS/day1-lock-observer-native-rehearsal.json`.

Before reactivation, use the adoption checklist for the final corrected SHA. Verify the bound release, sync receipt and disabled launcher for that SHA. At the next authorized start, inspect the actual lock and its journal. Require the expected stale generation and reason, the new owner PID and generation, a fresh heartbeat and one writer. Retain the records for both events. An ambiguous scan remains a blocking condition. Canonical recovery evidence comes from that authorized start.

## Follow-up for cycle startup latency

The sleeve streak query used to load all historical joined input bundles before applying its stopping conditions. On the verified Windows backup containing 5,262 final outcomes, the buffered query exceeded a 12-second measurement limit. The streaming implementation ran the same streak calculation on that backup in 0.016 seconds. It preserves newest-first ordering, the existing hash checks, and each sleeve's completion conditions. It makes no database schema or policy changes.

The Windows regression uses SQLite's progress handler to expose eager loading deterministically. The focused state, learning and kernel tests passed 97 cases. Operational adoption requires the same exact-commit sync and release checks described above. Confirm a completed cycle and a terminal provider outcome after launch before reporting agent readiness.

## Follow-up for replay of historical commission reports

The historical execution reader could serialize an empty commission report as zero. A legacy zero adjustment without validated USD commission provenance now leaves the previous positive fee in effect. The original events remain intact and their recorded arithmetic is checked separately from the applied cash delta. An authenticated zero correction and a zero confirmation for a previously missing fee retain their own behavior. Existing fresh reconciliation and sleeve fee conflict checks remain in force.

The Windows regression reproduced the positive-to-zero legacy conflict in both the ledger projection and the sleeve import. In a verified December 2 rehearsal copy, the two SOL fills retained their USD 1.75 fees, the import returned no reasons, and the sleeve event count remained 5,847. Focused Windows validation passed 101 tests with zero failures or skips. The latency fix is an ancestor of this revision.

## Follow-up for regular multileg canaries

On December 3 the debit-vertical cycle resolved exact legs, then reached its last model turn without leg quotes or the broker what-if. It cited a successful stock scanner as an attempt to obtain that exact order evidence and reported a failure code absent from the tool results. The host correctly blocked the decision. Subsequent cycles spent most of their remaining time on semantic repairs, with no order sent. The evidence repair instructions previously described successful references only, although a matching failed acquisition can also substantiate a gap.

The technical BAG directive now sequences option-chain discovery, quotes that qualify the exact legs, the full-order what-if, and the final decision. The repair instructions distinguish proof of a claim from a recorded acquisition attempt and require failure codes from the cited source. The ordinary economic objective, writer, eligibility, evidence checks, time budgets and risk limits remain unchanged.

### Replay of rejected no-action decisions

The November 29 7:04 p.m. ET decision passed the previous economic validator and fails the current one because a passing sleeve eligibility snapshot was cited as an acquisition of market evidence. That rejection remains required. A separate December 3 6:08 p.m. ET cycle cited the combined market snapshot for the regular closure, put correctly scoped news context alongside direct historical retrieval, and paraphrased a durable gap in a way that dropped its original acquisition requirements.

The no-action response now uses the host's own same-sleeve closure receipt, carries forward a paraphrased open gap's original requirements, and keeps recorded news or cost context out of the acquisition list when direct matching retrieval exists. The result still goes through the full validator. Replay of the December 3 6:08 p.m. ET response passed with its recorded input, research transcript and durable obligations. The December 3 5:13 p.m. ET response still failed because no matching acquisition was attempted for a different open gap. No trade decision, broker check or order authority is altered.

Resume via the exact-HEAD Windows sync and runtime release. Reconcile PAPER before stopping or resuming the writer. A stale `REQUESTED` directive can be superseded only after confirming there was no broker transmission or exposure. Append a terminal event and a new directive bound to the released SHA, retaining the prior history. Verify the next broker-bound event and terminal outcome before requesting another capability.

### Session routing and final response repair

The first cycle on `a0a70a5` reached its final response and emitted `REQUIRES_AGENT` actions without their required interim dispositions, plus out-of-range or empty plan values. The ensuing repair received about 30 seconds and timed out. After the regular session closed, the still-pending regular directive could also constrain an otherwise eligible continuous-sleeve proposal because the service always attached the physical target to the input bundle.

When the target sleeve has a host-confirmed `FAMILY_SESSION_CLOSED` block, the service now leaves the directive pending outside the trading context. The same directive reappears when the session opens. The prompt lists the existing required plan states and structural constraints, and semantic repairs use the existing medium reasoning profile without native search. Initial discovery, model configuration, deadlines, validation and broker order authority keep their existing behavior. A credit vertical uses the existing positive-limit `SELL` BAG path. Validate the isolated closure and reopening, then verify an actual regular-session canary before treating the paper lifecycle as proven.

### December 4 research connection and learning review

Day1 repeatedly recorded `EXECUTIONS_FAILED:TimeoutError:tool_failed` before invoking the model while an independent PAPER session could read executions. With the research client's default `ib_insync` initialization, the Gateway did not complete the implicit completed-order request. The read-only startup skips that implicit order warm-up. The broker adapter still explicitly queries executions and all open orders, requires the same PAPER account identity and rejects failed snapshots. An explicit writer client retains its existing initialization. The changed research adapter returned authenticated server time and complete executions, open orders and positions from PAPER 4002 without submitting orders.

The workspace's PAXOS cross-asset method describes entry at the next four-hour close, while its evaluator used the signal close. A separate exploratory replay used exact UTC intervals and next-close entry with a 0.5% round-trip cost. Of 1,940 common historical observations, 850 lacked at least one required lookback. It produced three training trades, zero validation trades and one test trade with a net return of −2.78%. The sample does not support deploying this hypothesis. It also does not constitute a prospective trial registered by the agent.
