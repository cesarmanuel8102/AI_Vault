# Advisory Trading Skill Kits Design

## Intent

Use the reviewed ECC, trader-skill, and day-trader-skill kits to improve the
experiment's research discipline and breadth without granting them broker
authority, prescribing a trading strategy, or allowing a global Codex install
to alter the canonical PAPER runtime implicitly.

## Goals

- Install and verify all three official kits in isolated Codex homes outside the
  production repository.
- Exclude both broker skills, all broker MCP setup, credentials, and LIVE paths.
- Preserve upstream skill names without overwriting the seven conflicts by
  placing day-trader-skill in its own isolated Codex home.
- Convert selected, source-pinned trading knowledge into a compact advisory
  prior that the autonomous model may use, challenge, ignore, combine, or
  supersede.
- Record whether the model considered, applied, or rejected the prior without
  making attribution a decision or execution gate.
- Compare pre-prior and post-prior behavior using accepted cycles, decisions,
  system-generated research telemetry, and authoritative per-sleeve equity
  snapshots.

## Non-goals

- No broker connector, broker MCP, API key, credential, order, or position
  change.
- No change to PAPER/LIVE boundaries, writer identity, reconciliation, risk,
  canary authority, or execution eligibility.
- No claim that a third-party skill is a validated trading edge.
- No forced symbol, strategy, instrument, timeframe, research request, or trade.
- No direct loading of user-level Codex skills by the canonical runtime, which
  intentionally runs with `--ignore-user-config`.

## Approaches

1. **Load global skills directly in the runtime.** Rejected because it defeats
   the runtime's configuration isolation and makes behavior depend on mutable
   user state.
2. **Copy third-party skill repositories into the execution kernel.** Rejected
   because it expands the trusted surface and imports broker-oriented guidance.
3. **Install in isolated homes and curate an inert prior.** Selected. It keeps
   provenance and evaluation reproducible while the model remains the sole
   decision maker.

## Design

### Isolated installation

- ECC is installed through its official native Codex marketplace path using the
  audited local checkout and the Codex App's compatible CLI.
- `trader-skill` is installed in `codex-home`, excluding `trader-broker`.
- `day-trader-skill` is installed unmodified in `codex-home-day`, excluding
  `trader-broker`. Separate homes resolve all seven name conflicts without
  overwriting or modifying upstream content.
- ECC hooks remain untrusted and its Chrome DevTools MCP is not invoked.

### Advisory prior

The prompt receives `research_priors.trading_skill_kits_2026_11_23` with exact
source commits, evidence limitations, and selected method lessons. The prior is
historical/process knowledge only. Current executable quotes, costs, liquidity,
permissions, and broker feasibility remain authoritative.

### Attribution

Final model turns may return a bounded `advisory_prior_attribution` containing
considered, applied, and rejected prior identifiers plus a short impact
summary. The host writes an observation every final cycle; omission becomes
`UNDECLARED`, never a block.

### Comparison

A read-only projection compares the post-prior cycles with the same number of
most recent accepted baseline cycles when available. It reports decision mix,
proposal rate, actual system-generated research requests and symbols examined,
and first-to-last mark-to-market equity change by sleeve. Missing evidence is
reported as unavailable and never fabricated.

## Acceptance

- Official repositories and pinned commits are recorded and hash-verifiable.
- Both broker skills are absent from installed skill inventories.
- No files in the user's active `~/.codex` change.
- The prior is advisory and cannot require a strategy, instrument, timeframe,
  risk level, or trade.
- Every final cycle produces an attribution observation without affecting
  acceptance or execution.
- The comparison cleanly separates baseline and post-prior observations and
  labels equity changes as mark-to-market, not realized P&L.
- Focused tests and the complete `tests/ibkr_paper_30d` suite pass.

