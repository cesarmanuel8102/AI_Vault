# Host-Enforced Economic Feedback Design

## Intent

Convert the experiment's existing economic-learning evidence into a minimal,
host-enforced learning discipline without prescribing a strategy, symbol,
instrument, timeframe, trade, or position size.

## Owner decision

On 2026-11-27 the Owner explicitly authorized changing the prior advisory-only
feedback design.  This authorization is limited to process learning.  It does
not authorize weakening PAPER/LIVE separation, writer identity, reconciliation,
kill-switch, capital, market-data, or execution-safety controls.

## Selected approach

Build a pure policy projection from evidence already present in the input:

- An available sleeve must declare `ADAPT` and a concrete methodology change
  after six consecutive system-observed cycles with no generated candidate.
- A method family is quarantined for new entries in its sleeve only after at
  least five fully closed, authoritative model trades and negative after-cost
  expectancy.  Shadow outcomes, canary fills, open positions, unmatched fills,
  and advisory priors cannot trigger quarantine.
- A quarantined family cannot be reused for a new proposal under the same
  normalized identity; punctuation and trivial version/revision/variant suffixes
  do not create a new identity.  The model remains free to create a
  materially different family, research another opportunity, manage or close
  existing exposure, or choose `NO_TRADE` with the required adaptation.

The policy is supplied to the model and independently validated by the host.
Invalid final output receives the existing bounded semantic-repair opportunity.

## Non-goals

- No trade quota, forced order, minimum exposure, or candidate rotation.
- No promotion or forced sizing of profitable families.
- No enforcement from small samples, shadow evidence, backtests, priors, or
  model-authored expected value.
- No blocking of position management, order cancellation, or risk-reducing
  actions.
- No new database, ledger, broker call, execution route, or authority tier.

## Failure behavior

Missing or unavailable analytical evidence produces an inactive policy and does
not block a decision.  Tampered authoritative evidence retains the existing
fail-closed integrity behavior.  Policy validation errors are explicit and
bounded; they never silently transform a decision or fabricate a trade.

## Observability

Expose a versioned `economic_feedback_policy` in the model workspace context,
including thresholds, active adaptation obligations, quarantined families,
evidence basis, and an explicit statement that the host enforces process but
does not select trades.  Keep the existing economic-learning report unchanged
so advisory evidence and enforced consequences remain distinguishable.

## Acceptance

- Six no-candidate cycles require `ADAPT` only for sleeves declared `AVAILABLE`.
- Closed or blocked sleeves are not forced to claim an adaptation.
- Five or more closed model trades with negative expectancy quarantine only the
  matching sleeve and method family for new proposals.
- Four losses, zero expectancy, profitable families, shadow evidence, and
  unavailable projections do not quarantine.
- Existing management and closing actions remain valid.
- The focused tests and complete `tests/ibkr_paper_30d` suite pass.

