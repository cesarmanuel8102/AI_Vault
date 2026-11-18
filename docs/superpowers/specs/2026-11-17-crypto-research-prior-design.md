# Crypto Research Prior Design

## Intent

Expose the evidence hierarchy summarized in the owner's 2026-11-17 crypto
methodology report to the autonomous decision maker as non-authoritative prior
knowledge. The model remains the sole selector of markets, instruments,
methods, horizons, evidence, and actions.

## Goals

- Make the strongest and weakest empirical crypto method families visible to
  the model when allocating research attention.
- Preserve the distinction between historical research evidence and current,
  broker-executable evidence.
- Require no strategy, universe, timeframe, signal, position, or trade.
- Preserve every existing PAPER, authority, reconciliation, risk, and
  idempotency boundary unchanged.

## Non-goals and anti-goals

- Do not prescribe time-series momentum, Donchian channels, carry, or any
  other strategy.
- Do not require the model to examine or trade any named cryptoasset.
- Do not turn literature findings into broker feasibility or current market
  evidence.
- Do not add retrieval infrastructure, data subscriptions, runtime services,
  trading gates, or execution logic.

## Approaches considered

1. Add a structured `research_priors` prompt block. Selected because it is
   minimal, auditable, testable, and visible in every decision cycle.
2. Store the report only in the persistent model workspace. Rejected because
   it may be overlooked and would not reliably establish the intended evidence
   hierarchy.
3. Build dynamic literature retrieval. Rejected as unnecessary architecture
   and an additional source of runtime failure.

## Design

`CodexAutonomousCLIProvider._prompt_payload` will include a structured crypto
research prior with these properties:

- `authority` identifies it as advisory, non-binding historical research.
- `model_autonomy_preserved` is true.
- `requires_strategy`, `requires_instrument`, `requires_timeframe`, and
  `requires_trade` are false.
- Findings summarize stronger evidence for cost-aware long-only time-series
  momentum/trend at slower horizons; weaker evidence for cross-sectional
  momentum and taker intraday mean reversion after costs; conditional carry
  evidence that requires actual instrument and broker feasibility; and the
  absence of permission to infer live edge from historical literature.
- The instruction tells the model to weigh, challenge, ignore, combine, or
  supersede the prior using current evidence and its own judgment.

No host validation, proposal schema, authority decision, or broker path will
consume this prior.

## Verification

Tests will fail before implementation and then prove that:

- the prior is present and explicitly advisory;
- it cannot require a strategy, instrument, timeframe, or trade;
- the model may reject or supersede it;
- existing autonomy and `NO_TRADE` protections remain intact.

