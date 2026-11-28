# Information Quality and Acquisition Gate Design

## Intent

Prevent either autonomous sleeve from treating a narrow, stale, or incomplete
investigation as sufficient evidence for a global `NO_TRADE`.  Preserve model
autonomy over methods and instruments while making the scope and quality of
every economic conclusion explicit, and turn missing information into an
observable acquisition obligation rather than a convenient rejection reason.

## Owner direction

The Owner requires one common standard for `REGULAR_SLEEVE` and
`CONTINUOUS_SLEEVE`:

- evidence must be adequate for the scope of the conclusion;
- rejecting one method must not be represented as rejecting the global
  opportunity set;
- missing decision-relevant information must be sought when obtainable;
- when it cannot be obtained, the system must state exactly what is missing,
  why it matters, how it was sought, and what would provide it;
- no rule may force a trade or prescribe the strategy the model must choose.

## Selected approach

Extend the existing host-enforced economic-feedback policy with a structured
information-quality and acquisition contract.  Prompt-only enforcement is
insufficient because the model can overstate the scope of its own research.
Hard-coded strategies are rejected because they would replace autonomous
judgment.  The host will validate process evidence while the model retains
economic judgment.

## Decision scope

Every sleeve assessment declares exactly one scope:

- `GLOBAL_OPPORTUNITY_SET`: sufficient evidence to compare cash with the
  relevant currently available opportunity set.
- `METHOD_FAMILY_ONLY`: sufficient evidence to accept or reject only the named
  method families.
- `INCOMPLETE_SEARCH`: evidence is not yet sufficient for an economic
  conclusion beyond safe temporary inaction.
- `SESSION_UNAVAILABLE`: the sleeve cannot obtain executable evidence because
  its authenticated market session is closed.

The host rejects a claim such as `CASH_BASELINE_DOMINATES` when its declared
scope is narrower than `GLOBAL_OPPORTUNITY_SET`.

## Structured information quality

Each sleeve records:

- instrument families actually examined;
- materially distinct method families actually examined;
- symbols or contracts actually examined;
- primary or executable sources used;
- evidence timestamps and expiry;
- whether after-cost economics are modeled or executable;
- sample sizes and chronological train/validation/test separation when used;
- the strongest alternatives and their evidence references;
- an explicit quality verdict and the limitations that prevent a broader
  conclusion.

Model claims do not prove acquisition.  Evidence references must resolve to
successful, current research results in the cycle history or to authenticated
bundle evidence.  The host checks this provenance.

## Information-gap acquisition contract

Every decision-relevant gap is classified as one of:

- `OBTAINABLE_NOW`: an available host research tool or authenticated source can
  provide it during the current cycle.
- `TEMPORARILY_UNAVAILABLE`: the source or session is unavailable now but has a
  concrete retry trigger or time.
- `OWNER_OR_PROVIDER_REQUIRED`: the experiment lacks a source, entitlement,
  dataset, capability, or credential that only the Owner or an external
  provider can supply.
- `NOT_ECONOMIC_TO_ACQUIRE`: obtaining it would cost more time, money, or signal
  decay than its expected decision value.

For each gap the model supplies:

- exact field or dataset required;
- instrument, universe, timeframe, history depth, resolution, and freshness;
- why it can change the economic decision;
- source or provider expected to supply it;
- acquisition attempts already made, with research request/result references;
- observed failure code rather than a narrative paraphrase;
- acceptable alternative sources attempted;
- next retry trigger;
- consequence if the gap remains unresolved.

`OBTAINABLE_NOW` cannot appear in a final turn unless the cycle history proves
that the model attempted acquisition or explains quantitatively why the
remaining latency would invalidate the decision.  `NOT_ECONOMIC_TO_ACQUIRE`
requires an explicit value-of-information rationale plus quantified acquisition
cost and maximum decision value; the acquisition cost must be greater.

Every method-family conclusion cites at least one host-observed evidence ref.
An `EXECUTABLE` conclusion additionally requires a successful quote, broker
feasibility result, or authenticated execution-economics evidence. Duplicate
request IDs are ambiguous and cannot support evidence or acquisition.

Durable gaps close only through an explicit `InformationGapResolution` carrying
the stable `gap_id`, a resolution summary, and successful current-cycle evidence
refs. Omission, a renamed method, or an unrelated new source cannot clear a gap.
Management and risk-reduction cycles neither enforce nor erase these obligations.

## Sleeve-specific minimums

### Regular sleeve

When authenticated regular entry eligibility is open, a global `NO_TRADE`
requires:

- the sourced priority pass over at least 50 high-cap companies and liquid
  ETFs;
- deep examination of the strongest bounded subset;
- options preferred when feasible, with comparison against direct instruments;
- executable quote and after-cost feasibility evidence for any candidate close
  enough to matter;
- at least two materially distinct method families unless current host evidence
  proves only one is applicable.

When the session is closed, the assessment is `SESSION_UNAVAILABLE`, never a
global economic rejection.  It must name the opening/session trigger and the
specific chain, quote, or feasibility evidence to collect when eligibility
returns.

### Continuous sleeve

A global `NO_TRADE` requires:

- examination of the authenticated continuous universe that is currently
  available;
- at least two materially distinct, predeclared, cost-aware method families;
- current signal state and evidence freshness;
- executable economics for a candidate that survives historical and current
  signal screening;
- explicit treatment of modeled versus observed costs.

Negative evidence for one family produces `METHOD_FAMILY_ONLY` and a durable
obligation to examine a materially different family.  It cannot establish that
cash dominates globally.

## Persistent follow-up

The host projects unresolved gaps and prior methodology obligations into the
next cycle.  A model cannot satisfy `ADAPT` by repeating the same family under a
new label or by restating the same missing data.  The next accepted cycle must
show one of:

- successful acquisition of the requested evidence;
- a documented acquisition attempt with an authoritative failure code;
- a materially different method or source;
- a transition to `TEMPORARILY_UNAVAILABLE` or
  `OWNER_OR_PROVIDER_REQUIRED` with a precise actionable requirement;
- a valid economic value-of-information reason not to continue acquisition.

Repeated unresolved gaps are aggregated into an Owner-facing report.  The
report is informational unless Owner or provider action is actually required;
it does not automatically pause trading in the other sleeve.

## Failure behavior

- Never fabricate evidence to pass the gate.
- Never force an order because information is incomplete.
- Position management, cancellation, closing, and risk reduction remain exempt.
- A final `NO_TRADE` may remain safe and terminal while its research conclusion
  is explicitly `INCOMPLETE_SEARCH`; it does not count as proof that cash is
  globally superior.
- Repetition of the same incomplete conclusion without an acquisition attempt
  or material method change is rejected by bounded semantic repair.
- Closed sleeves do not block an available sleeve.

## Observability

Persist and report per sleeve:

- decision scope and quality verdict;
- coverage by instrument and method family;
- gaps and acquisition status;
- attempted tools/sources and failure codes;
- required Owner/provider inputs;
- repeated-gap count;
- the first cycle in which a gap appeared and the latest retry;
- whether the gap prevented a trade, prevented only global comparison, or had
  no material impact.

This makes it possible to supply missing datasets, entitlements, sources, or
capabilities without guessing what the agent needs.

## Non-goals

- No trade quota or forced exposure.
- No prescribed strategy, symbol, timeframe, or signal.
- No weakening of PAPER/LIVE separation, writer identity, reconciliation,
  kill switch, capital boundaries, or order safety.
- No claim that broad coverage alone creates positive expectancy.
- No automatic request for credentials or paid data.

## Acceptance

- Both sleeves use the same quality and gap schema.
- A method-only study cannot support a global cash-dominance claim.
- An obtainable gap without an attempted acquisition is rejected.
- A tool/source failure is retained with exact provenance and becomes an
  actionable next-cycle or Owner/provider requirement.
- Repeated `ADAPT` text without a material method/source change is rejected.
- A closed regular sleeve produces a precise deferred acquisition plan while a
  continuous sleeve remains independently operable.
- Management and risk-reducing actions remain valid.
- Focused and complete Day1 tests preserve all execution-safety boundaries.
