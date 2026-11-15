# Minimal Economic Learning Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist and project model-authored economic hypotheses and shadow candidates so later Day1 cycles can learn from actual after-cost outcomes without changing trading authority.

**Architecture:** Extend the existing economic-accountability and regret-observation surfaces. Store observations in `autonomous_research_events`, derive actual results solely from authoritative model-fill sleeve-ledger events, and inject a compact advisory projection into the existing workspace context.

**Tech Stack:** Python 3, Pydantic v2, SQLite, pytest.

**Spec:** `docs/superpowers/specs/2026-11-15-minimal-economic-learning-design.md`

## Global Constraints

- No broker calls or changes to risk, sizing, authorization, reconciliation, canaries, scheduler, or LIVE/PAPER boundaries.
- No database migration; reuse append-only canonical evidence.
- Actual fills, shadow observations, and benchmarks remain separate.
- Old payloads without the new classifications remain valid.
- Analytical projection is advisory and fail-open; persistence and hash integrity remain fail-closed.

## Review Focus

- Historical proposals without `method_family` must project as `UNCLASSIFIED`, not fail.
- Technical canary fills must never enter model expectancy.
- Partial/unmatched fills must be reported as excluded, never guessed into closed P&L.
- Duplicate cycle observation attempts must be idempotent.
- A `NO_TRADE` with no identifiable candidate must not create a shadow candidate.

---

### Task 1: Backward-compatible economic classification

**Files:**
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Test: `tests/ibkr_paper_30d/test_autonomous_research.py`
- Test: `tests/ibkr_paper_30d/test_autonomous_codex_provider.py`

**Interfaces:**
- Produces: `AutonomousTradeProposal.method_family: str`; `EconomicCandidateAssessment.method_family: str`; `EconomicCandidateAssessment.direction: str`.

- [ ] Write failing tests proving legacy payloads default to `UNCLASSIFIED`/`UNKNOWN` and prompt instructions require stable self-declared method names.
- [ ] Run focused tests and confirm the expected failures.
- [ ] Add the three backward-compatible fields and prompt contract.
- [ ] Run focused tests and confirm they pass.
- [ ] Commit.

### Task 2: Durable hypothesis and shadow observations

**Files:**
- Modify: `ibkr_paper_30d/decision_diagnostics.py`
- Modify: `ibkr_paper_30d/autonomous_runtime.py`
- Test: `tests/ibkr_paper_30d/test_decision_diagnostics.py`
- Test: `tests/ibkr_paper_30d/test_autonomous_runtime.py`

**Interfaces:**
- Produces: `extract_economic_learning_observations(outcome, decision_cycle_id) -> list[dict[str, Any]]`.
- Produces: `persist_economic_learning_observation(db, observation) -> str`.

- [ ] Write failing tests for one accepted proposal hypothesis, identifiable rejected candidates, no fabricated candidate, and idempotent persistence.
- [ ] Run focused tests and confirm the expected failures.
- [ ] Implement pure extraction using proposal/economic-accountability data and append observations to `autonomous_research_events`.
- [ ] Wire persistence after the durable trader result without affecting execution flow.
- [ ] Run focused tests and confirm they pass.
- [ ] Commit.

### Task 3: Actual after-cost family projection

**Files:**
- Modify: `ibkr_paper_30d/decision_diagnostics.py`
- Test: `tests/ibkr_paper_30d/test_decision_diagnostics.py`

**Interfaces:**
- Produces: `build_economic_learning_projection(db) -> dict[str, Any]` with separate `actual`, `shadow`, and `exclusions` sections.

- [ ] Write failing tests for a closed profitable model round trip, losing round trip, commission deduction, canary exclusion, unmatched/partial exclusion, and legacy `UNCLASSIFIED` family.
- [ ] Run focused tests and confirm the expected failures.
- [ ] Implement read-only joins/projection over economic observations, order registry, and `MODEL_FILL_IMPORTED` sleeve events.
- [ ] Keep confidence descriptive (`sample_size`, range/uncertainty note); add no automatic policy conclusion.
- [ ] Run focused tests and confirm they pass.
- [ ] Commit.

### Task 4: Advisory cycle context and report

**Files:**
- Modify: `ibkr_paper_30d/autonomous_runtime.py`
- Modify: `ibkr_paper_30d/reporting.py`
- Test: `tests/ibkr_paper_30d/test_autonomous_runtime.py`
- Test: `tests/ibkr_paper_30d/test_reporting.py`

**Interfaces:**
- Produces: `build_economic_learning_report(projection) -> dict[str, Any]`.
- Consumes: `build_economic_learning_projection(db)` from Task 3.

- [ ] Write failing tests showing the projection is injected as advisory workspace context and the report separates actual P&L from shadow outcomes.
- [ ] Run focused tests and confirm the expected failures.
- [ ] Merge the compact projection into provider workspace context on every cycle; catch analytical projection errors without changing decisions.
- [ ] Add the deterministic report builder with P&L, costs, utilization availability, method metrics, shadow status, and explicit non-authoritative labels.
- [ ] Run focused tests and confirm they pass.
- [ ] Commit.

### Task 5: Regression and integrity verification

**Files:**
- Modify only if tests reveal a defect in the scoped implementation.

- [ ] Run all new focused tests.
- [ ] Run `python -m pytest tests/ibkr_paper_30d -q`.
- [ ] Run repository status/diff checks and confirm no canonical state, receipts, scheduler files, or broker configuration changed.
- [ ] Review the requirements against the spec and record any honest limitation.
- [ ] Commit final documentation adjustments, if any.
