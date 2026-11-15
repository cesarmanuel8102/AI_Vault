# Minimal Economic Learning Design

## Intent

Make the autonomous PAPER experiment learn from its own economic decisions without prescribing strategies, forcing trades, changing risk authority, or adding another execution architecture.

## Goals

- Persist a compact, measurable hypothesis for each accepted trade proposal.
- Persist identifiable rejected alternatives as shadow observations only when real ex-ante evidence exists.
- Link actual sleeve-ledger fills and closed outcomes back to the originating decision when identity is available.
- Summarize results by the model's self-declared method family: sample size, net P&L, expectancy, win rate, payoff, costs, recency, and uncertainty.
- Expose the summary to later autonomous cycles and daily reporting as advisory evidence.
- Keep broker fills, shadow observations, and benchmarks explicitly separate.

## Non-goals

- No prescribed universe, strategy, timeframe, or trade quota.
- No automatic quarantine, promotion, sizing, threshold tuning, or authority change.
- No new broker calls, order routes, canary tiers, or LIVE capability.
- No fabricated counterfactual fills when exact identity, direction, or observable prices are missing.
- Benchmark gap is diagnostic regret, never actual P&L.

## Constraints

- PAPER-only boundary, writer identity, reconciliation, kill switch, and current risk gates remain unchanged.
- Reuse `autonomous_research_events`, `trader_results`, `experiment_order_registry`, and `sleeve_ledger_events`; do not add a second accounting ledger.
- Existing historical rows remain readable. New optional fields default to `UNCLASSIFIED`/`UNKNOWN` where old model output lacks them.
- All analytical failures fail open for decision and execution, while persistence/integrity failures remain structural.

## Approaches Considered

1. **New economic-learning database and policy engine.** Rejected: duplicates authoritative accounting and recreates the architecture burden we are trying to avoid.
2. **Prompt-only improvement.** Rejected: current objective-salience prompting already exists and cannot accumulate measured edge.
3. **Thin analytical projection over existing append-only evidence.** Selected: add compact hypothesis/shadow observations, derive executed outcomes from the authoritative sleeve ledger, and inject an advisory summary.

## Design

### Model-authored classification

Trade proposals and economic candidate assessments gain a backward-compatible `method_family` string. Candidates also gain an optional directional classification. The prompt asks Codex to use stable, descriptive family names and not rename a losing method merely to evade its history.

### Durable observations

After each accepted outcome, the analytical observer writes:

- `economic_hypothesis`: accepted `PROPOSE_TRADE` with method, thesis, horizon, invalidation, expected economics, sleeve, and proposal hash.
- `shadow_candidate_observation`: identifiable alternatives from economic accountability, preserving their quoted estimates and evidence references. It is explicitly non-authoritative and unfilled.
- Existing `regret_observation` remains the representation for a proposal rejected by host validation.

These use `autonomous_research_events`, preserving append-only behavior and avoiding a schema migration.

### Outcome projection

An `EconomicLearningProjection` reads existing records only. It maps proposal cycles to model fills through the existing order registry/order reference evidence and groups fully closed round trips by decision and method. Results use actual fill prices and commissions from `sleeve_ledger_events`. Ambiguous, partial, canary, or unmatched activity is excluded with reason counts rather than guessed.

Shadow outcomes remain separate and are scored only when an exact later observation can be matched without a broker request. Otherwise they remain pending.

### Advisory context and reporting

Before a cycle, the provider receives a compact per-family summary and shadow summary. It is evidence, not policy: the model retains freedom to use, reject, or challenge it. Reporting exposes actual P&L and costs separately from shadow/benchmark gaps.

## Acceptance

- Historical databases load without migration or reinterpretation.
- Every newly accepted proposal produces one idempotent hypothesis observation.
- Identifiable strongest alternatives produce separate non-fill shadow observations; `NO_CANDIDATE` fabricates none.
- Actual family metrics derive only from model fills, never canary fills or shadow prices.
- The summary cannot alter execution, risk, sizing, or authority.
- Focused tests and the complete `tests/ibkr_paper_30d` suite pass.
