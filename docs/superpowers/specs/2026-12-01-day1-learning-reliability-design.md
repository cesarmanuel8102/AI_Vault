# Day1: reliable evidence and bounded learning

## Owner decision and scope

César approved the complete learning review on 2026-12-01 and explicitly retained the current aggressive PAPER mandate: maximize terminal experimental equity and seek capital multiplication. Preserve the existing prompt construction and mandate verbatim. Do not substitute a capital-preservation objective, introduce fixed percentage risk limits, select strategies for the model, require trading, or change broker/single-writer/continuity authority.

Build on `056fc920b05ba73c2af8afa8d3cb1ee1619af521`, including the consumption work in PR #405. This is an authorized implementation and publication on a review branch, not authorization to start a service, trade, merge, fabricate deployment receipts or recertify a live checkout remotely.

## Selected approach

The review offered (1) evidence repairs alone and (2) evidence repairs plus versioned, bounded evaluation. The owner chose the complete proposal. Implement deterministic Python/SQLite learning around the existing model. “Duality” means one incumbent and one candidate per sleeve evaluated under a prospective, frozen contract, not two permanent LLM judges. Retain all trials, including rejected and inconclusive trials.

## Constraints

- Preserve `_prompt_payload` text and aggressive mandate; new learning data and optional structured fields may flow through existing context/schema surfaces.
- Preserve model, reasoning configuration, healthy observation/trading cadences, PAPER execution gates and approvals.
- No external packages, network/model/broker calls in validation; Python, SQLite, existing Pydantic and PowerShell 5.1 remain sufficient.
- Existing append-only ledgers are authoritative. New learning events use `autonomous_research_events`; derived caches are disposable and never execution authority.
- Integrity/persistence errors propagate. Ordinary analytical incompleteness becomes explicit unavailable/pending state, with no previous-cycle report masquerading as current.
- Existing historical schemas remain readable; new optional proposal fields must be omitted when absent to preserve historical proposal hashes.
- No profitability claim from PAPER, no statistical claim from five trades, and no invented tokens, costs, timestamps, outcomes or credit savings.

## A. Reliable evidence

Reconstruct inventory from every valid model fill, including fills whose commission is pending. Track known, pending and conflicting costs separately. A result becomes an actual scored round trip only after quantity returns to zero and every effective commission is known. Same-order, same-proposal partial fills accumulate at weighted cost; ambiguous independent accumulations remain excluded. Cross-cycle exits retain the opening hypothesis. Build inventory before filtering reporting scopes.

Expose individual JSON-safe `actual.closed_trades` with stable trade ID, proposal hash, method version hash when present, family, sleeve, contract identity, opening/closing time and fill sequence, quantity, gross P&L, fees, net P&L and original expectations. Include coverage and open/pending counts. Optional `as_of_utc` excludes evidence recorded after that cutoff, including late fees; default is current replay.

Resolve shadow entry only through cited request ID and exact instrument identity. Store market/capture times, market-data type, source hash and versioned scoring horizon. Unknown/ambiguous identity or horizon remains pending. Score only a subsequent same-contract quote in the declared observation window; never count a repeated/stale quote or an arbitrary later cycle as maturity. Shadow gross movement remains distinct from executable/net realized outcomes. Add timestamps from the already acquired IBKR ticker without another broker request.

Review ruling: the installed client stamps ticker.time with local packet arrival, so that timestamp is transport evidence only. A source time must be explicitly paired with the observed price before shadow V3 or executable-quote classification uses it. Ordinary snapshots retain UNKNOWN source time; no extra broker request is introduced. BAG identity includes canonical legs and serialized expiry.

Unify effective-commission interpretation for actual-fill reporting, risk diagnostics and measurement segments. Separate per-fill economics from the timing of cash adjustments. Expose pending coverage and reconciliation differences; do not hide differences by netting unrelated books.

## B. Verifiable discipline

Aggregate trivial family aliases before applying the existing five-closed-negative-expectancy quarantine. Preserve those thresholds and position-management exceptions. Qualified candidates must be supported by successful usable evidence; scanner mentions and failed requests remain search activity, not candidate progress. Derive stagnation independently for each sleeve, with compatibility for historical telemetry.

Information gaps require evidence relevant to the recorded need, scope and freshness. An owner/provider-required label requires an actual failed acquisition. Empty unrelated snapshots cannot close a quote/chain/history gap. EXECUTABLE requires finite positive uncrossed prices, identifiable matching instrument and current live evidence (or a valid feasibility result), not just a successful tool flag.

ADAPT needs a structured `methodology_revision` referencing a successfully read/written workspace artifact. Validate the artifact hash, method identity/version, parent and changed decision definition. The host can verify that rules changed, not that prose is insightful. Do not require a trade or choose the change. Deliver host provenance consistently to both validation passes while the existing model-visible-history filter preserves the prompt boundary.

## C. Versioned, prospective evaluation

Use existing WORKSPACE write/read operations and model-authored JSON artifacts under `experiments/learning/`. Context supplies schemas and required-field examples; there is no new LLM invocation or external service.

`DAY1_METHOD_DEFINITION_V1` records method_id, positive integer version, optional parent_version_sha256, capital_sleeve, method_family, thesis, instrument_scope, holding_horizon_seconds, entry_rule, exit_rule, invalidation_rule, cost assumptions and evidence refs. Canonical document SHA is the method version ID. Non-identity rule content determines whether an adaptation is materially different in a mechanically verifiable sense. Same stable method ID follows a version chain; aliases do not erase performance history.

`DAY1_LEARNING_TRIAL_V1` identifies trial_id, sleeve, incumbent/candidate definition hashes, hypothesis, prospective start/end, minimum observations per arm, required net expectancy improvement, maximum provider attempts and maximum known input/output tokens. Registration binds definition content, source watermarks, scope and time before eligible outcomes. Reject edits/reuse of an existing ID, overlapping active trials in a sleeve, backdated trials, invalid definitions and malformed/nonfinite values. Identity binds the full canonical plan. Repeated identical plans are idempotent. No minimum sample count is presented as proof of profitability.

Each accepted hypothesis explicitly referencing a registered method version is bound to that version and a trial if eligible. Legacy hypotheses remain historical context, never retroactively assigned to a new trial. Count only closed actual cycles opened after registration and within the trial's interval; retain unmatched, pending and cross-boundary inventory for coverage. At evaluation end freeze outcomes using evidence known by the endpoint, so future fee adjustments cannot retroactively select a winner. Compare both arms under the same contract; unequal samples and unobserved counterfactuals remain visible. Result labels: PENDING, INSUFFICIENT_EVIDENCE, CANDIDATE_SUPPORTED or CANDIDATE_NOT_SUPPORTED. This is descriptive prospective evidence, not causal proof or automatic execution authority. Existing family quarantine is not bypassed by a new version or supported trial.

Calibrate explicit ex-ante expected net value and probability of profit against attributable actual results when the definition of the forecast matches; use Brier scores only for explicit probabilities, never generic confidence. Track forecast error, fees and holding duration only where comparable source values exist. Keep chronological train/evaluate boundaries and all variants visible. No online parameter tuning on the same evaluation sample.

## D. Efficiency and durable context

Cache deterministic learning projections by relevant append-only source watermarks and calculation version. Rebuild after relevant fill, fee, registry, hypothesis or shadow changes; unrelated provider/research chatter should not trigger economic replay. Full reconstruction is the reference; cache loss must be harmless and restart must be supported. Verify cached payload hash and scope; never rely on stale provider context after errors.

Budget the optional learning work, not position management or market safety. Sum all associated provider attempts, keeping unavailable usage explicit. Attempt limits work even when tokens are unavailable. Budget exhaustion/maturity/missing evidence produces stop/wait instructions for that trial; it does not stop observation, execution management or unrelated economically justified research. Register/evaluate locally only when relevant evidence changes. Bounded context includes current trial contracts, status, prerequisites and relevant memories; all current authoritative account facts and durable obligations remain present.

Retain prior workspace artifact versions by content hash before replacing/deleting them and use an atomic recoverable write protocol. A crash must leave a recoverable previous or committed version, not an irretrievable old hash. Recovery only restores content explicitly bound by the verified registry, never accepts tampered content.

Persist an `AGENTS.md` Day1 scope entry and a concise handoff/runbook containing the owner's mandate choice, skills reminders, exact source/validation state, resumption procedure, and Windows sync/recertification requirements. Runtime learning context is reconstructed from verified events, not from conversational memory. Do not falsely claim a new global skill is installed.

## Material review decisions

- Import initial fill content immutably and reconcile confirmed fees separately, including confirmed zero.
- Malformed learning documents are rejected per artifact. Terminal rejection hashes leave the scanning queue; missing dependencies can retry after new artifacts.
- Prospective eligibility requires the acceptance sequence/time and a verified invocation-to-bundle hash/scope as well as a new opening fill. Legacy unbound acceptance is not trial evidence.
- History gaps validate actual bar dates, resolution, requested count and every required evidence component. Sleeve progress and EXECUTABLE scope derive from authenticated host product families; unknown attribution cannot inherit an aggregate stagnation streak.
- Append an attempt-start receipt before the provider process launches and reconcile its completion by the same ID. An unmatched start counts with unknown usage after restart. Refresh optional-trial budgets before every process, including retries/repairs, without blocking operational calls.
- Store only one replaceable economic projection in a disposable cache table. Ordinary NO_TRADE decisions and unrelated sleeve events do not invalidate economic replay; retain the full accepted-decision watermark separately for trial registration.
- Run research scripts against staged registered content within the existing OS sandbox. Validate the delta before publication, retain exact binary bytes, and publish through recoverable per-artifact mutations. A completed earlier artifact can remain committed if a later publication is interrupted; this is not whole-script transactional atomicity.

## Verification and delivery

First reproduce each defect with focused offline tests, then implement. Tests must cover pending fees, partial fills, ambiguous/stale shadows, late costs, alias aggregation, per-sleeve stagnation, semantically wrong gap evidence, fake ADAPT, stale reports, chronological leakage, plan mutation, duplicate trials, unknown usage, restart/cache invalidation, artifact crash recovery and immutable mandate behavior. Run the relevant integrated suite and the existing full IBKR suite, report known Windows-only baseline failures separately.

One independent final review checks the complete branch. Publish a reviewable PR and a single branch including PR #405. Regenerate the repository kernel manifest from tracked code. Local activation still requires Windows validation, correct checkout/HEAD, existing recertification and valid protected receipts; do not counterfeit these prerequisites.
