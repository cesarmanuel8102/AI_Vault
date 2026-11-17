# Regular instrument-family physical canaries

## Goal

Extend the existing one-shot PAPER physical-canary directive so a regular-sleeve canary proves one exact instrument capability instead of silently substituting stock.

## Selected design

Add a backward-compatible `capability_target` to the existing directive. The prompt tells Codex the required structural family while leaving the underlying, expiry, strikes, economics, and timing to Codex. The host validates the proposal structure before any broker connection or write. Existing writer, authority, what-if, reconciliation, management, and flat-lineage paths remain unchanged.

Supported targets are `LEGACY_ANY`, `OPT_LONG`, `BAG_DEBIT_VERTICAL`, `BAG_CREDIT_VERTICAL`, and `BAG_FOUR_LEG_DEFINED_RISK`.

Only one directive may be active. Each canary must reach a terminal flat/no-fill state before another is requested. If the required session is closed, `NO_TRADE` with `PHYSICAL_CANARY_WAITING_FOR_SESSION_OPEN` leaves the directive pending rather than consuming it.

## Alternatives rejected

- Repeating the unconstrained canary cannot prove an option family because Codex may legitimately choose stock again.
- A separate campaign executor duplicates the trusted writer and continuity architecture.
- Prescribing symbols or strikes would reduce autonomy and could create stale economic assumptions.

## Safety invariants

- PAPER port 4002 only; LIVE 4001 remains prohibited.
- No new executor, writer, scheduler, or authority path.
- Capability mismatch blocks before broker connection.
- Multi-leg targets require bounded loss and exact leg cardinality/direction.
- Technical-canary costs remain separate from economic experiment P&L.

