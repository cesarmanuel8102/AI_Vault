# Dual-sleeve physical PAPER canary

## One-directive qualification run

For a separately authorized, bounded invocation of the Day1 launcher, pass
`DAY1_PHYSICAL_CANARY_ID` in that process environment only. Use the exact
existing directive ID for the approved checkout. Ensure that the normal
supervisor is paused and will not relaunch the pilot. The variable grants
no order authority. Withdraw it when ending the bounded invocation.

The scoped run requires V4 and ACTIVE authority. A new entry requires a flat
snapshot and eligible target sleeve. After broker binding, only management of
the bound contract on that sleeve is eligible. When the directive reaches a
terminal or ambiguous state the scoped service stops. Inspect the durable
directive, order references, entry and exit fills, final broker snapshot,
execution lock and scheduler pause before recording the E2E result.

This runbook validates the normal autonomous writer path. It never authorizes
LIVE port 4001, a second writer, a prescribed symbol, or a fabricated economic
signal.

## Invariants

- IB Gateway must be PAPER-only on `127.0.0.1:4002`.
- The deployed Git HEAD must equal `--approved-head` exactly.
- Existing execution lock, watchdog, kill switch, reconciliation, market data,
  quote, what-if, ownership, risk, operator-control, and final writer authority
  gates remain binding.
- Codex chooses the smallest practical liquid contract and quantity. `NO_TRADE`
  is terminal when Codex identifies an exact safety or feasibility blocker.
- Technical-canary fees and P&L are attributed separately from strategy P&L.
- Run `REGULAR_SLEEVE` first. Request `CONTINUOUS_SLEEVE` only after the regular
  projection is `FLAT_RECONCILED`. Pass its exact ID as `--regular-canary-id` on
  the continuous request. It must be the most recently requested regular canary
  and must belong to the currently approved commit. Earlier directives stay in
  the ledger. For a scoped entry the fast activation target is measured, while
  the overall invocation deadline and the writer's fresh quote and what-if
  checks remain binding.

## Request

```powershell
python -m ibkr_paper_30d.cli request-physical-canary `
  --database <canonical-database> `
  --sleeve REGULAR_SLEEVE `
  --canary-id regular-e2e-<timestamp> `
  --approved-head <40-character-head> `
  --owner-authorization-sha256 <64-character-authorization-hash>
```

The command appends one durable directive and makes zero broker calls.

## Inspect

```powershell
python -m ibkr_paper_30d.cli inspect-physical-canary `
  --database <canonical-database> `
  --canary-id <canary-id>
```

The inspection command is database-only. It reports projection, broker identity,
registry events, fills, and evidence without connecting to IBKR.

## Terminal handling

- `FLAT_RECONCILED`: broker order absent, position zero, and balanced fill
  history; the next sleeve may be requested.
- `TERMINAL_NO_FILL`: no exposure was created; stop and report.
- `MODEL_DECLINED` or `BLOCKED`: stop and report exact reason codes.
- `UNCERTAIN`: stop immediately. Do not retry, replace, cancel, or submit the
  other sleeve until reconciliation resolves the identity and exposure.
- `BROKER_BOUND` or `ACTIVE_MANAGEMENT`: allow ordinary autonomous cycles to
  manage the order/position; do not impose a time exit.

Never infer flatness merely because an order or position is missing from one
snapshot. Flatness requires reconciled order, position, and execution evidence.

## Exact-probe finalization

On December 14 the regular canary probed one PFE share with a redundant stock leg.
The PAPER what-if normalized this to a direct stock order. The discovery and broker
digests differed and the final turn timed out before an order was submitted.
For a matching PAPER what-if the final comparison now accepts the equivalent direct
representation only when the route, terms and verified digest agree. The scoped
model selects or declines the exact proposal by reference and supplies its economic
assessment and continuity terms. Live evidence, current learning context and the latest
previous decision remain in the terminal turn; older decisions have immutable receipts.
A successful offline replay validates transport only. Qualification requires new
broker fills for entry and exit, a flat reconciliation, and the paused final state.

## Learning evidence before the entry probe

A flat, requested technical canary checks the active learning policy during
discovery. Where adaptation is required, the model must obtain a verifiable
changed method for each available sleeve covered by the policy before requesting
fast activation. Use the workspace operations while discovery is open. A new
method may start with a prospective baseline. A versioned change must link to
its verified parent and change a decision rule. The final assessment still
requires a matching artifact and a validation plan.

For a one-shot qualification, repeated identical learning failures with the same
eligibility stop the flat request with a recorded block. Inspect its reason and
the provider attempts before starting another qualification. An existing order
or position takes precedence so its management and reconciliation can continue.
Verify a successful round trip with broker executions for both sides, matched
order references and net quantity zero. A blocked request with zero exposure
does not establish a round trip.

## Qualifying scope and citations after a successful entry probe

Use the per-sleeve assessment contract to identify the scope each sleeve can
substantiate and the observed references it can cite. A feasibility result for a
single contract supports that candidate. A global comparison needs evidence
across the opportunity set. Check required learning revisions for each affected
sleeve even when the physical entry probe targets only one.

When diagnosing a deadline failure, replay the recorded input and probe with the
remaining wall-clock budget at the original trigger. Record provider latency,
terminal decision, learning checks and rejection codes. Keep this evidence
separate from PAPER entry and exit fills and the final broker reconciliation.
