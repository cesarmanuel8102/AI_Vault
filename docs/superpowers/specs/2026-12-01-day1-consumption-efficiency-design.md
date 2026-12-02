# Day1 consumption efficiency

## Intent and authorization

Cesar authorized implementing the four-part consumption proposal from the preceding code review and preparing or performing repository synchronization. He subsequently requested the usual skills methodology. This document records that accepted scope; it does not authorize trading, restart the service, purchase credits, or replace local deployment receipts.

Base: `codex/day1-fast-activation`, `2ab93554c3b7b223795b86802e2ab8ad79615c58`.

## Approach

Implement the accepted information-preserving approach: attempt accounting, exact context deduplication, combined independent validation feedback, and a cooldown for explicit persistent provider failures. Lowering model capability, reducing research coverage, or lengthening healthy trading cadences is outside this delivery. A phase-specific shortened prompt is deferred because it removes information and requires a separate model-quality evaluation.

The existing Python provider, SQLite event storage, service scheduler, kernel manifest and PowerShell 5.1 synchronization workflow remain the integration surfaces. Native sequential implementation with TDD and one independent whole-branch review is selected to keep development overhead bounded. A separate read-only review covers Windows synchronization.

## Requirements

1. Record every actual CLI attempt, including process failures, semantic repairs and timeouts, before its evidence is discarded. Store invocation/cycle/turn identifiers, phase, effective model configuration, sizes, duration, process/validation outcome and reported usage. Missing usage is unknown, never zero; bytes are not tokens; no guessed dollars or plan percentages. Do not persist raw prompts, raw model text, credentials, or tool output in the consumption receipt.
2. Persist attempt receipts to `autonomous_research_events`, including attempts in cycles that never produce an accepted result. Accounting must not enter the model research history or economic evidence. The ordinary and canary provider paths both receive the instrumentation.
3. Build a separate model-visible representation containing references only for exact duplicated structures. Preserve the original bundle, its hashes, economic projection, report qualifiers and host validation. References must point to retained values in the same prompt. Keep small values inline if a reference plus its explanation would make the request larger. Keep an opt-out on the provider for comparison/rollback. No summarization or truncation of current financial evidence is introduced.
4. After structural validation, collect independent continuity and economic-accountability errors into one repair. Retain the existing validators, maximum repair count, deadlines, model attestation and host final acceptance gates.
5. Measure and enforce the existing 700,000-byte limit on the final provider payload, including semantic repair. If bounded historical compaction cannot make the request fit, fail explicitly before invoking Codex; never trim the current state or the invalid response arbitrarily.
6. Classify only explicit process/protocol errors for exhausted usage, authentication and invalid configuration. A transient rate limit or unknown failure retains existing bounded retry behavior. Never classify text inside model/tool responses as an authoritative provider error.
7. Explicit persistent errors skip the short internal retries and put service model invocations into a 15-minute cooldown. Existing observation refresh, service stop checks, capital checks and independent continuity watchdog remain active. The service probes again only after the cooldown, allowing recovery when credits/auth/configuration become available. Preserve the cooldown across service restart using hash-verified, epoch-scoped service events. This is backoff, not a promise of reserving shared account credits or detecting a reset without a request.

## Global constraints

- Preserve `gpt-5.6-sol`, current reasoning-by-phase, research limits, healthy cadences, PAPER boundaries and single-writer controls.
- Preserve financial evidence, model provenance, frozen bundle hashes and existing acceptance/rejection contracts.
- No live model or broker calls in validation; use injected process runners and broker fixtures.
- No new production dependencies; Windows handoff remains compatible with PowerShell 5.1.
- Do not start trading, edit owner authorization, reset the experiment, or bypass approved-HEAD/kernel/recertification checks.
- Do not overwrite a dirty local checkout or force-push a shared branch.

## Validation and delivery

Use failing tests first for usage completeness, multi-attempt accounting, persistence on failure, exact reference expansion, final-payload bounds, combined repairs, conservative failure classification and cooldown with continuing observation/restart. Run the repository's IBKR regression command (`python -m pytest -q tests/ibkr_paper_30d`), regenerate the kernel manifest with the new module tracked, and perform independent code review before publishing the delivery branch.

Record Windows-only test skips and pre-existing/environment failures accurately. Offline tests establish information and control preservation, not unchanged model trading performance or a measured account-level saving. Publish the branch/commit and a runbook with exact sync and verification instructions. Direct Windows synchronization is possible only if an authorized reachable Windows execution surface exists; otherwise report it as pending, without fabricating a local receipt.
