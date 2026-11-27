# Host-Enforced Economic Feedback Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enforce evidence-backed methodology adaptation and losing-family quarantine while preserving autonomous trade selection and all safety boundaries.

**Architecture:** Add one pure policy module that projects obligations from the existing economic-learning projection and process observation, then validates final model turns. Inject that policy into the existing workspace context and reuse the current semantic-repair loop; add no storage or broker path.

**Tech Stack:** Python 3, Pydantic models already in the repository, pytest.

**Spec:** `docs/superpowers/specs/2026-11-27-host-enforced-economic-feedback-design.md`

## Global Constraints

- PAPER only; never connect to LIVE port 4001.
- No strategy, symbol, instrument, timeframe, trade, exposure, or sizing mandate.
- Only authoritative closed model fills may quarantine a method family.
- Management and risk-reducing actions must remain available.
- No database migration, second ledger, broker request, or authority change.

## Review Focus

- Missing or malformed projections must yield an inactive policy, not a false quarantine.
- Sleeve identity must prevent evidence from one sleeve blocking the other.
- Adaptation enforcement must ignore `CLOSED`, `BLOCKED`, and `UNAVAILABLE` sleeves.
- Quarantine must affect new proposals only, never management or exits.
- Provider semantic repair and generic-provider loop validation must agree.

---

### Task 1: Pure economic feedback policy

**Files:**
- Create: `ibkr_paper_30d/economic_feedback.py`
- Create: `tests/ibkr_paper_30d/test_economic_feedback.py`

**Interfaces:**
- Produces: `build_economic_feedback_policy(projection, process_observation) -> dict[str, Any]`.
- Produces: `validate_economic_feedback_turn(turn, policy) -> str | None`.

- [ ] Write failing tests for the six-cycle adaptation threshold, availability filtering, five-trade negative-expectancy quarantine, sleeve isolation, nonnegative/small-sample/shadow exclusions, and management-action exemption.
- [ ] Run the focused tests and confirm they fail because the module is absent.
- [ ] Implement the two pure functions with the exact thresholds and evidence classes in the spec.
- [ ] Run the focused tests and confirm they pass.
- [ ] Commit the task.

### Task 2: Runtime and provider enforcement

**Files:**
- Modify: `ibkr_paper_30d/autonomous_runtime.py`
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Modify: `tests/ibkr_paper_30d/test_regret_runtime_wiring.py`
- Modify: `tests/ibkr_paper_30d/test_autonomous_research.py`
- Modify: `ibkr_paper_30d/kernel_manifest.py` or generated manifest artifact as required by repository tooling.

**Interfaces:**
- Consumes: policy builder and validator from Task 1.
- Produces: `workspace_context["economic_feedback_policy"]` and identical host validation in semantic repair and the generic loop.

- [ ] Write failing runtime tests proving context injection, bounded semantic repair, generic-loop blocking, and inactive fail-open behavior.
- [ ] Run the focused tests and confirm the intended failures.
- [ ] Inject the policy from existing projection and bundle process observation.
- [ ] Validate final turns in both the Codex provider repair path and generic research loop without altering trade selection.
- [ ] Run focused tests, regenerate/verify the kernel manifest, then run the complete Day1 test suite.
- [ ] Commit and perform one independent whole-branch review.

