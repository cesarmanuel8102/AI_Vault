# Option Capability E2E Canaries Design

## Intent

Validate representative regular-session option execution topologies with actual IBKR PAPER orders so the experiment can distinguish an unavailable execution path from an economically justified `NO_TRADE`.

## Constraints

- PAPER `127.0.0.1:4002` only; LIVE `4001` remains forbidden.
- One technical canary active at a time. The next starts only after the prior canary is terminal and broker-reconciled flat.
- Canaries use the smallest practical liquid defined-risk structure and the normal proposal, what-if, authority, writer, reconciliation, management, and closing paths.
- Technical canary P&L and fees are not autonomous economic performance.
- A closed session, missing identity, stale quote, excessive spread, insufficient buying power, or ambiguous broker state blocks safely and leaves evidence.
- No canary forces an economically represented strategy signal. ETF mean reversion and other strategy hypotheses are researched in shadow first and may place a normal PAPER order only after passing the ordinary economic gates.

## Representative Physical Coverage

1. Single long option (`OPT_LONG`).
2. Debit vertical (`BAG_DEBIT_VERTICAL`).
3. Credit vertical (`BAG_CREDIT_VERTICAL`).
4. Calendar spread with same underlying/right/strike and different expiries (`BAG_CALENDAR`).
5. Four-leg defined-risk BAG, such as an iron condor (`BAG_FOUR_LEG_DEFINED_RISK`).

Each completed canary must show exact leg identity, fresh executable quotes, what-if economics, `ISSUED_PRE_SEND`, `BROKER_BOUND`, broker-visible reconciliation, a terminal fill/no-fill state, at least one accepted management observation after a fill, and final flat reconciliation.

## Approaches

- Exhaust every named strategy with forced trades: rejected because it confuses technical validation with edge and can manufacture losses.
- Research-only coverage: rejected because it does not prove the broker write and lifecycle paths.
- Representative physical topology canaries plus autonomous shadow strategy research: selected because it proves execution without prescribing the agent's economic method.

## Success

All five topologies have terminal, unambiguous receipts. Filled canaries return broker-reconciled flat without duplicate orders. Unfilled or blocked canaries preserve an exact, actionable reason. ETF mean reversion remains eligible for a normal autonomous trade but is not counted as technically validated by an artificial order.
