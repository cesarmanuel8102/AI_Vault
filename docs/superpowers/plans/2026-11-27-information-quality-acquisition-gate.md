# Information Quality and Acquisition Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Require both autonomous sleeves to prove the scope and provenance of their research, actively seek decision-relevant missing information, and carry unresolved information needs forward without forcing a trade or prescribing a strategy.

**Architecture:** Extend the existing Pydantic economic-accountability record and `economic_feedback.py` host policy instead of adding a parallel subsystem. Validate current-cycle evidence against the existing research transcript, project validated unresolved gaps through the existing durable process observation, and reuse the bounded semantic-repair loop. Persist only additive JSON fields already stored in `final_outcome`; add no database migration, broker path, scheduler, or authority.

**Tech Stack:** Python 3.11, Pydantic v2, SQLite event records already present, pytest, immutable-kernel manifest tooling.

**Spec:** `docs/superpowers/specs/2026-11-27-information-quality-acquisition-gate-design.md`

## Global Constraints

- PAPER only; never connect to LIVE port 4001.
- Do not send, modify, cancel, or force an order while implementing or testing.
- Apply one information-quality schema to `REGULAR_SLEEVE` and `CONTINUOUS_SLEEVE` while preserving independent availability.
- Do not prescribe a strategy, symbol, instrument, timeframe, signal, trade quota, or minimum exposure.
- Missing information never forces a trade and never blocks management, cancellation, closing, or risk reduction.
- Preserve writer identity, reconciliation, kill switch, capital boundaries, idempotency, and all existing execution gates.
- Use existing `final_outcome`, transcript, process observation, and workspace context; no database migration, second ledger, daemon, or external credential request.

## Review Focus

- A model must not satisfy provenance by citing a nonexistent, future, or failed result as successful evidence; Task 2 tests exact request-result resolution.
- An `OBTAINABLE_NOW` gap must not survive a final turn without a current-cycle acquisition attempt; Task 2 tests both success and authoritative failure.
- A closed regular session must produce a precise deferred acquisition plan without blocking continuous research; Tasks 1 and 3 test sleeve-local behavior.
- Repeating the same gap or renaming the same method must not satisfy the next-cycle obligation; Task 3 tests canonical method identity and repeated-gap counts.
- Legacy or malformed durable events must degrade to no prior obligation rather than fabricate one or stop the runtime; Task 3 tests hash/schema fail-safe behavior.

---

### Task 1: Structured quality and information-gap contract

**Files:**
- Modify: `ibkr_paper_30d/autonomous_research.py:788-865`
- Modify: `tests/ibkr_paper_30d/test_economic_feedback.py`
- Modify: `tests/ibkr_paper_30d/test_autonomous_research.py`

**Interfaces:**
- Produces: `InformationGapAcquisition(BaseModel)` with `gap_id`, `classification`, `required_information`, `instrument_scope`, `timeframe`, `history_depth`, `resolution`, `freshness_requirement`, `decision_impact`, `expected_source`, `acquisition_attempt_refs`, `observed_failure_codes`, `alternative_sources_attempted`, `retry_trigger`, `unresolved_consequence`, optional `value_of_information_rationale`, and quantified value-of-information cost/value fields when economically deprioritized.
- Produces: `InformationGapResolution(BaseModel)` with stable `gap_id`, a resolution summary, and successful host evidence refs; this is the only omission-safe way to clear a durable gap.
- Produces: `MethodFamilyResearchAssessment(BaseModel)` with `method_family`, `conclusion`, `evidence_refs`, and `after_cost_evidence` so method breadth is evidence-backed rather than a free-text list.
- Extends: `SleeveEconomicAccountability` with `decision_scope`, `quality_verdict`, structured `cash_baseline_assessment`, examined instrument/symbol collections, `method_family_assessments`, source collections, `after_cost_evidence`, `sample_size_summary`, `quality_limitations`, and `information_gaps`.
- Preserves: `EconomicDecisionAccountability` requires both sleeves exactly once.

- [ ] **Step 1: Write failing schema tests**

  Add tests proving: all four gap classifications validate; naive datetimes remain forbidden; `NOT_ECONOMIC_TO_ACQUIRE` requires `value_of_information_rationale`; `SESSION_UNAVAILABLE` requires a nonempty retry trigger and at least one exact missing-data gap; and both sleeves accept the same schema.

- [ ] **Step 2: Run the schema tests and verify RED**

  Run: `python -m pytest tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_autonomous_research.py -q`

  Expected: FAIL because `InformationGapAcquisition` and the new accountability fields do not exist.

- [ ] **Step 3: Implement the minimal Pydantic contract**

  Use exact literals:
  `GLOBAL_OPPORTUNITY_SET | METHOD_FAMILY_ONLY | INCOMPLETE_SEARCH | SESSION_UNAVAILABLE`,
  `SUFFICIENT | LIMITED | INSUFFICIENT`,
  `DOMINATES | NOT_DOMINANT | UNRESOLVED | NOT_APPLICABLE`,
  `NONE | MODELED | EXECUTABLE`, and
  `OBTAINABLE_NOW | TEMPORARILY_UNAVAILABLE | OWNER_OR_PROVIDER_REQUIRED | NOT_ECONOMIC_TO_ACQUIRE`.
  Keep `extra="forbid"`, frozen models, timezone validation, and existing candidate-fabrication checks. Give additive quality fields conservative legacy defaults (`INCOMPLETE_SEARCH`, `INSUFFICIENT`, `UNRESOLVED`, empty collections, and `NONE`) so old fixtures and stored JSON remain readable; the active host policy, not Pydantic parsing, decides whether a new final turn is sufficient.

- [ ] **Step 4: Extend the prompt/output contract**

  In `_prompt_payload`, state that missing information must be acquired or emitted as the exact structured requirement; distinguish a method-family rejection from a global cash comparison; require the regular closed-session deferred plan and continuous independent assessment; do not add a strategy or trade mandate.

- [ ] **Step 5: Run focused tests and verify GREEN**

  Run: `python -m pytest tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_autonomous_research.py tests/ibkr_paper_30d/test_global_opportunity_policy.py -q`

  Expected: PASS.

- [ ] **Step 6: Commit**

  Commit: `feat(ibkr): model information quality and acquisition gaps`

### Task 2: Current-cycle provenance and acquisition enforcement

**Files:**
- Modify: `ibkr_paper_30d/economic_feedback.py`
- Modify: `ibkr_paper_30d/autonomous_research.py:1425-1470,2789-2826,3200-3215`
- Modify: `tests/ibkr_paper_30d/test_economic_feedback.py`
- Modify: `tests/ibkr_paper_30d/test_autonomous_codex_provider.py`
- Modify: `tests/ibkr_paper_30d/test_autonomous_research.py`

**Interfaces:**
- Extends: `validate_economic_feedback_turn(turn, policy, *, history: Sequence[Mapping[str, Any]] = (), bundle: TraderInputBundle | None = None) -> str | None`.
- Consumes: current-cycle `research_result` transcript entries keyed by `ResearchResult.request_id`.
- Consumes: a closed allowlist of authenticated bundle refs (`bundle:positions_snapshot`, `bundle:open_orders_snapshot`, `bundle:market_data_snapshot`, `bundle:experiment_subledger_snapshot`, `bundle:broker_account_snapshot`, `bundle:risk_snapshot`, and `bundle:multi_sleeve_portfolio.execution_economics`).
- Produces exact errors: `INFORMATION_QUALITY_EVIDENCE_REF_INVALID:<sleeve>:<ref>`, `INFORMATION_GAP_ACQUISITION_REQUIRED:<sleeve>:<gap_id>`, and `INFORMATION_SCOPE_GLOBAL_UNSUPPORTED:<sleeve>`.

- [ ] **Step 1: Write failing provenance tests**

  Add tests proving: candidate and method-family evidence refs resolve only to successful current-cycle results or an allowed authenticated bundle ref; acquisition-attempt refs may resolve to successful or failed results; a failed result requires its exact `ResearchResult.error` in `observed_failure_codes`; and an unknown ref is rejected.

- [ ] **Step 2: Write failing scope and acquisition tests**

  Add tests proving: structured `cash_baseline_assessment=DOMINATES` cannot accompany a scope narrower than `GLOBAL_OPPORTUNITY_SET`; regular global assessment requires at least 50 distinct host-observed symbols and two materially distinct evidence-backed method families while open; continuous global assessment requires two materially distinct cost-aware evidence-backed method families; and final `OBTAINABLE_NOW` without a current attempt is rejected.

- [ ] **Step 3: Run focused tests and verify RED**

  Run: `python -m pytest tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_autonomous_codex_provider.py tests/ibkr_paper_30d/test_autonomous_research.py -q`

  Expected: FAIL on the new exact reason codes.

- [ ] **Step 4: Implement transcript-backed validation**

  Build a local request-result index and host telemetry summary from `history`; do not trust model-declared refs or symbol counts. Resolve only the explicit bundle-ref allowlist against the supplied authenticated `TraderInputBundle`. Apply quality validation only to final `NO_TRADE` and new `PROPOSE_TRADE`; preserve the existing exemption for position/open-order management and risk reduction. Canonicalize method identities using the existing `_canonical_method_identity` helper.

- [ ] **Step 5: Wire identical validation into both paths**

  Pass visible history into the Codex semantic-repair validation and the generic `AutonomousResearchLoop`. Preserve bounded repair and final-only fourth-turn behavior.

- [ ] **Step 6: Run focused tests and verify GREEN**

  Run: `python -m pytest tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_autonomous_codex_provider.py tests/ibkr_paper_30d/test_autonomous_research.py -q`

  Expected: PASS.

- [ ] **Step 7: Commit**

  Commit: `feat(ibkr): enforce research provenance and gap acquisition`

### Task 3: Durable cross-cycle follow-up without new storage

**Files:**
- Modify: `ibkr_paper_30d/autonomous_state.py:1333-1538`
- Modify: `ibkr_paper_30d/economic_feedback.py`
- Modify: `tests/ibkr_paper_30d/test_autonomous_state.py`
- Modify: `tests/ibkr_paper_30d/test_economic_feedback.py`
- Modify: `tests/ibkr_paper_30d/test_regret_runtime_wiring.py`

**Interfaces:**
- Produces: `autonomous_process_observation["information_quality_obligations"]` with one sleeve-local projection containing unresolved gap IDs, classification, exact requirement, expected source, retry trigger, repeated count, first/latest cycle IDs, prior method identities, and impact.
- Extends: `build_economic_feedback_policy(projection, process_observation) -> dict[str, Any]` to expose validated `prior_information_obligations` in workspace context.
- Produces exact error: `INFORMATION_GAP_FOLLOWUP_REQUIRED:<sleeve>:<gap_id>`.

- [ ] **Step 1: Write failing durable-projection tests**

  Persist accepted `final_outcome` events containing accountability JSON and assert that `_process_observation` projects unresolved gaps independently by sleeve, counts repeated gap IDs, and retains first/latest cycle IDs. Add malformed payload, hash mismatch, rejected outcome, and legacy no-field cases that yield no fabricated obligation.

- [ ] **Step 2: Write failing follow-up tests**

  Assert that a prior gap remains present until an explicit evidence-backed resolution; a current acquisition attempt, authoritative transition, or quantified value-of-information decision may satisfy the current follow-up while leaving the obligation visible. Assert that omission, a different method/source, relabeling `BREAKOUT_V1` as `BREAKOUT_V2`, and management-only cycles cannot clear it. Assert that a closed regular obligation never blocks a valid continuous assessment.

- [ ] **Step 3: Run focused tests and verify RED**

  Run: `python -m pytest tests/ibkr_paper_30d/test_autonomous_state.py tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_regret_runtime_wiring.py -q`

  Expected: FAIL because the durable obligation projection is absent.

- [ ] **Step 4: Implement additive durable projection and policy injection**

  Read only hash-verified accepted `final_outcome` JSON already in `autonomous_research_events`; add no table or migration. Carry obligations through the existing bundle process observation and existing workspace policy. Keep policy inactive when the process observation schema/source is invalid.

- [ ] **Step 5: Run focused tests and verify GREEN**

  Run: `python -m pytest tests/ibkr_paper_30d/test_autonomous_state.py tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_regret_runtime_wiring.py -q`

  Expected: PASS.

- [ ] **Step 6: Commit**

  Commit: `feat(ibkr): carry information obligations across cycles`

### Task 4: End-to-end observability, compatibility, and safety regression

**Files:**
- Modify: `ibkr_paper_30d/autonomous_runtime.py:320-360` only if policy-context wiring needs additive fields.
- Modify: `tests/ibkr_paper_30d/test_autonomous_runtime.py`
- Modify: `tests/ibkr_paper_30d/test_regret_runtime_wiring.py`
- Modify: `IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json` through the repository generator.
- Verify: `ibkr_paper_30d/kernel_manifest.py`

**Interfaces:**
- Consumes: Tasks 1-3 models, validator, process projection, and workspace policy.
- Produces: final outcome and process-observation JSON sufficient to report what information is missing, why it matters, what was attempted, the exact failure code, and what the Owner/provider must supply.

- [ ] **Step 1: Write failing end-to-end tests**

  Cover: an obtainable gap repaired within bounded semantic repair; a provider-required gap accepted with exact actionable requirement; regular `SESSION_UNAVAILABLE` plus valid continuous assessment; management action with incomplete research remaining valid; no broker execution invoked by the information gate; and legacy accountability JSON compatibility where appropriate.

- [ ] **Step 2: Run end-to-end tests and verify RED**

  Run: `python -m pytest tests/ibkr_paper_30d/test_autonomous_runtime.py tests/ibkr_paper_30d/test_regret_runtime_wiring.py tests/ibkr_paper_30d/test_autonomous_codex_provider.py -q`

  Expected: FAIL on missing integrated observability or repair behavior.

- [ ] **Step 3: Complete minimal runtime wiring**

  Reuse `workspace_context["economic_feedback_policy"]`, `_final_outcome_payload`, and existing event persistence. Do not introduce external calls, broker writes, or a second reporting pipeline.

- [ ] **Step 4: Run focused integration tests and verify GREEN**

  Run: `python -m pytest tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_autonomous_research.py tests/ibkr_paper_30d/test_autonomous_codex_provider.py tests/ibkr_paper_30d/test_autonomous_state.py tests/ibkr_paper_30d/test_autonomous_runtime.py tests/ibkr_paper_30d/test_regret_runtime_wiring.py tests/ibkr_paper_30d/test_global_opportunity_policy.py -q`

  Expected: PASS.

- [ ] **Step 5: Regenerate and verify the immutable kernel manifest**

  Run: `python -m ibkr_paper_30d.kernel_manifest --repo-root . --output IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`

  Run: `python -m pytest tests/ibkr_paper_30d/test_kernel_manifest_closure.py tests/ibkr_paper_30d/test_autonomous_architecture_contract.py -q`

  Expected: PASS.

- [ ] **Step 6: Run the complete Day1 suite**

  Run: `python -m pytest tests/ibkr_paper_30d -q`

  Expected: PASS with no broker or scheduler mutation.

- [ ] **Step 7: Verify the diff and safety boundaries**

  Run: `git diff --check`

  Run: `git status --short`

  Confirm: no changes under canonical production state/receipts/databases, no LIVE endpoint, no scheduler change, and no user-owned `tmp/` modification.

- [ ] **Step 8: Commit and request one whole-branch review**

  Commit: `feat(ibkr): enforce information quality acquisition gate`

