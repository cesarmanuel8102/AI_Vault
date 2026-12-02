# Day1 Local Learning Integration

**Date:** 2026-12-02  
**Branch:** `codex/day1-local-learning-integration`  
**Pull request:** <https://github.com/cesarmanuel8102/AI_Vault/pull/408>  
**Scope:** integration, Windows validation, publication and safe local synchronization. No runtime start, arming, restart or order submission.

## Outcome boundaries

This delivery combines the Windows reliability head `e8cefc7613cdfb31bb05742a6263e7c058d8a87c` with the GitHub learning/consumption head `11dcdcfc20923d2a712176d144c017207ef2ec5a`. Merge commit `2ab0a99e8702ee8c24799a20a94413758a0237d9` has both histories as ancestors. The reviewed code commit is `f74a53dd887e6b0b08333b465de0551091d40435`; the final documentation/synchronization SHA is recorded by the PR ref and the local sync receipt because a commit cannot contain its own hash.

The outcomes remain distinct:

- **Integration published:** branch and PR exist; neither source branch was rewritten or merged automatically.
- **Windows validation:** focal regressions, required Windows cases, complete Day1 suite, kernel verification and independent review are recorded below.
- **Local synchronization:** authoritative only when `C:\ProgramData\CodexIBKR\local_repository_sync_receipt.json` reports `PASS` for the exact final SHA.
- **Preparation to resume:** code readiness is not runtime authority. No service was started or armed by this work.

## Source and ancestry evidence

- Merge base of the source heads: `2ab93554c3b7b223795b86802e2ab8ad79615c58`.
- Pre-integration divergence: 10 Windows-only commits and 4 delivery-only commits.
- `git merge-base --is-ancestor e8cefc7 <integrated-head>`: exit 0.
- `git merge-base --is-ancestor 11dcdcf <integrated-head>`: exit 0.
- Local backup branch `backup/day1-before-learning-e8cefc7` was published without rewriting it.
- Verified Git bundle: `state/ibkr_paper_30d/reports/day1-local-learning-integration/backup-day1-before-learning-e8cefc7-20261202T153826Z.bundle`; SHA-256 `d6b71f021995f1c82133bcf37040b9b89f9a43039e9be50212debfd463bb4bfd`; `git bundle verify` passed.

## Windows reliability matrix

| Commit | Preserved behavior | Principal files | Regression evidence |
|---|---|---|---|
| `c98c524` | Invalid information-evidence output is repaired without discarding valid economic context. | `autonomous_research.py`, `autonomous_service.py`, `economic_feedback.py` | autonomous research/service and economic-feedback tests |
| `da66717` | Supplementary decision evidence is accepted without converting it into execution authority. | `autonomous_research.py`, `economic_feedback.py` | economic-feedback tests |
| `4bb260d` | After-cost evidence contract distinguishes estimates from current executable proof. | `autonomous_research.py` | autonomous-research prompt/contract tests |
| `1acbd0d` | Unsupported evidence claims downgrade safely while the service remains recoverable. | `autonomous_research.py`, `economic_feedback.py` | provider and economic-feedback tests |
| `d949b36` | Invalid evidence is retained as a host-visible block rather than silently accepted. | `autonomous_research.py` | provider tests; composed repair path supersedes duplicate persistence |
| `c7e1882` | Bundle-backed information gaps must be supported by the correct bundle evidence. | `economic_feedback.py` | gap-validation tests |
| `7ea031d` | Model-visible research references resolve to current-cycle canonical results. | `autonomous_research.py`, `economic_feedback.py` | evidence-reference tests, including prefixed references |
| `4d4f033` | Research acquisition outcomes are validated as success, failure or no data. | `economic_feedback.py` | acquisition-outcome tests |
| `4a66eda` | Workspace registry queries are scoped and bounded; historical versions remain recoverable. | `autonomy_toolbox.py` | autonomy-workspace tests |
| `e8cefc7` | A stale evidence reference receives one bounded provenance repair rather than an unbounded loop. | `autonomous_research.py` | provider/autonomous-research repair tests |

## Conflict decisions

The merge composes both sides instead of selecting entire files:

- consumption attempt accounting and cooldowns wrap, rather than replace, the Windows evidence-repair path;
- current-cycle canonical evidence references are retained in the learning context and prospective trial records;
- invalid output remains recoverable, but unsupported economic claims are removed before a `NO_TRADE` decision can be accepted;
- modeled evidence must match the declared sleeve and symbol, while executable claims still require current quote/feasibility evidence;
- workspace listing remains scoped/capped and `read_version` remains available for durable recovery;
- optional learning work is budgeted, while operational observation and position management continue;
- dual prospective evaluation remains local and deterministic; no second permanent model judge was introduced.

## Prompt and model preservation

The effective mandate remains exactly:

> Maximize terminal experimental PAPER equity over the remaining experiment horizon.

It is present in `ibkr_paper_30d/autonomous_research.py`. Runtime/service/launch defaults remain `gpt-5.6-sol` with configured reasoning effort `max`. The prompt is not byte-identical to the earlier Windows source because the evidence contract was intentionally clarified: execution economics are cost context, not proof of a current executable market. This is a truthfulness hardening, not a preservation-first replacement objective, fixed risk percentage, strategy prescription or second model.

## Validation evidence

Environment:

- Windows 10 Home, build 26300.
- Python 3.11.9.
- Windows PowerShell 5.1.26100.10068.
- PowerShell 7.6.9.

Completed focal validation:

- economic/provider/research integration: 216 passed, 0 failed, 0 skipped;
- synchronizer regression suite: 15 passed, 0 failed, 0 skipped;
- six explicitly required Windows regressions: 6 passed, 0 failed, 0 skipped;
- complete `tests/ibkr_paper_30d` at code SHA `f74a53dd887e6b0b08333b465de0551091d40435`: 3,442 passed, 0 failed, 0 skipped in 1,119.61 seconds;
- PowerShell 5.1 parser: exit 0;
- `git diff --check`: exit 0;
- independent final review: PASS, no material findings.

The complete Day1 suite JUnit is stored outside Git at `state/ibkr_paper_30d/reports/day1-local-learning-integration/pytest-full-f74a53dd887e.xml`; SHA-256 `0068ad0e85638fc9b0b6bed1b1f1362fd0bb4c81ab33f66d2bf2ed9362302079`. The final local synchronization runs the same complete suite again against the exact final published SHA and records its command, exit code and output in the protected sync receipt.

The production provenance verifier was also exercised through Windows PowerShell 5.1. The original native invocation stripped Python string quotes and failed with `NameError`. The corrected invocation passes the verification source losslessly, and the same Windows preflight returned kernel verification and runtime-source provenance PASS.

The first elevated synchronization of `b90d388` reached receipt ACL preflight after the full suite and provenance checks, then stopped on a PowerShell 5.1 constructor binding error. The canonical checkout stayed at `e8cefc7`, and the supervisor's enabled state was restored. The corrected ACL helper passed a direct PowerShell 5.1 test that applied and renamed a temporary receipt, preserving protected permissions and explicit rules for SYSTEM, Administrators and the invoking account.

The elevated `f9026fc` attempt subsequently passed ACL preflight and rolled back when preservation validation saw the SQLite reader's own WAL coordination metadata change. A Windows regression reproduced that rollback with a disposable WAL database. The preservation baseline is now taken after the independent backup verifier closes its SQLite connection, and the same before/after inventories remain mandatory for the canonical checkout. The WAL case and four related backup and rollback cases passed after the fix.

## Kernel and runtime provenance

- Generated by `python -m ibkr_paper_30d.kernel_manifest --repo-root . --output IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`.
- Kernel file count: 109.
- Kernel identity: `a09a1f1d0487cd77e04f260aed8f7d460af2e00772af117e2df3e234bd4185a3`.
- `verify_kernel_manifest`: `verified=true`.
- The synchronizer independently verifies the target kernel and approved runtime material in an isolated worktree before advancing the canonical checkout. Runtime provenance in the receipt is code provenance only; it does not grant operational authority.

## Operational-state preservation

Before synchronization the canonical checkout was detached at `e8cefc7`, tracked-clean, with 2,564 nonignored untracked paths, 6,000 ignored paths and no reparse points. Inventory hashes were:

- untracked: `63a52507cabd8cb04ff42dd14ab61ece80b07341bdd311622ee340153db32360`;
- ignored: `62c4f074609c7e56cdf9f3e85a158f54803a6441f6dfa3e65d49e2ae375f331d`.

No `git clean`, global exclusion, global stash or database replacement is permitted. `SYNC_LOCAL_CODEX_IBKR.ps1` now:

- blocks tracked changes and target collisions, including ignored/case/directory/reparse collisions;
- validates the exact remote head, approved origin and executing-script provenance;
- validates target tests, kernel and runtime provenance in an isolated worktree before checkout;
- requires a fresh, non-self-referential SQLite backup V2 and independently compares schema plus all table content inside read-only transactions;
- hashes all non-SQLite operational files recursively and compares metadata for every SQLite/DB/WAL/SHM family file;
- publishes precommit receipts as `PENDING_CANONICAL_COMMIT`, publishes the canonical `PASS` receipt last, and cannot leave a false `PASS` after rollback;
- records before/after inventories, hashes, ACL evidence, validation output and backup identity in receipt schema V3.

The runtime supervisor writes health evidence every five minutes even when the trading runtime is absent. For the final consistent backup/synchronization only, its task may be paused and restored to its exact prior enabled state; this does not start or arm trading.

## SQLite backup evidence

An initial backup was structurally valid but became stale while the supervisor wrote new evidence, so it was rejected. The authoritative backup used for synchronization must be created after the temporary supervisor pause and must have equal source/backup content identities, `PRAGMA integrity_check=ok`, a verified SHA-256 and age no greater than four hours. Its final path, sizes, identities and hash are embedded in the protected sync receipt; databases and sensitive operational artifacts remain outside Git.

## Permissions and receipt

The synchronizer captures whether `C:\ProgramData\CodexIBKR` existed, its SDDL before/after, a protected ACL probe, each receipt SDDL and a separate ACL-evidence artifact. ACL application preserves Administrators, SYSTEM and the invoking owner. The authoritative method/result is the V3 receipt named above; a `PASS` claim is invalid without the canonical receipt for the exact final SHA.

## Recertification and resumption boundary

The database was observed in phase `ACTIVE` with `effective_approved_git_head=e8cefc7` before synchronization. Updating code does not update that protected authorization. This task does not manually edit `effective_approved_git_head`, epoch, clock, signatures, approvals or receipts and does not start/arm/restart the service. If the existing authorized recertification mechanism does not already cover the final SHA, the exact remaining blocker is a new owner-authorized runtime-release/epoch binding for that SHA; all independent code, test, backup and sync stages remain valid.

## Resume procedure

1. Read this runbook and inspect PR #408 plus the protected V3 sync receipt.
2. Confirm the canonical HEAD, tracked status, kernel identity and receipt SHA agree.
3. Confirm the runtime-release/epoch binding authorizes that exact HEAD; do not edit protected state to force agreement.
4. Only under separate authority, let the next cycle consume the integrated learning context. Do not infer start/arm/order authority from this integration.
