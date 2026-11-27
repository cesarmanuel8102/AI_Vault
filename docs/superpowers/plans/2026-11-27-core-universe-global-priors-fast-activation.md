# Core Universe, Global Priors, and Fast Activation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the PAPER agent search a broad priority universe, use all priors including HIVE, prefer feasible options, and convert exact candidates to orders before evidence goes stale.

**Architecture:** Add focused policy and prior modules, inject them into the existing prompt, and add a research-request phase marker enforced by the existing autonomous loop. Reuse the sole writer, IBKR what-if, reconciliation, workspace, and continuity paths.

**Tech Stack:** Python 3, Pydantic, pytest, existing IBKR PAPER runtime.

**Spec:** `docs/superpowers/specs/2026-11-27-core-universe-global-priors-fast-activation-design.md`

## Global Constraints

- PAPER 4002 only; LIVE 4001 remains prohibited.
- No fixed strategy, ticker list, signal, trade quota, or weakening of safety gates.
- Options are preferred only when economically superior and feasible; fallback instruments remain mandatory comparisons.
- HIVE and other priors are advisory, not current executable evidence.
- Production behavior is implemented test-first and deployment occurs only after regression verification.

## Review Focus

- A fast request for a non-feasibility tool must not start activation.
- After activation, a scanner or unrelated broad request must fail closed without sending an order.
- HIVE source files missing on another host must not break the runtime because the runtime payload is self-contained.
- Option preference must not force an unaffordable or illiquid contract and must preserve fallback comparison.
- Lower-latency reasoning must not change model identity or apply during discovery.

---

### Task 1: Advisory opportunity policy and HIVE catalog

**Files:**
- Create: `ibkr_paper_30d/global_opportunity_policy.py`
- Create: `ibkr_paper_30d/hive_research_prior.py`
- Test: `tests/ibkr_paper_30d/test_global_opportunity_policy.py`

**Interfaces:**
- Produces: `global_opportunity_policy() -> dict[str, Any]`, `hive_research_prior() -> dict[str, Any]`.

- [ ] Write tests for the 50-instrument priority pass, dynamic sourcing, options-first feasibility/fallback, selection method, self-contained HIVE statuses, and non-authority.
- [ ] Run the tests and observe failure because the modules do not exist.
- [ ] Implement the two bounded payload builders.
- [ ] Run the focused tests and commit.

### Task 2: Prompt integration

**Files:**
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Modify: `tests/ibkr_paper_30d/test_autonomy_charter.py`
- Test: `tests/ibkr_paper_30d/test_global_opportunity_policy.py`

**Interfaces:**
- Consumes: Task 1 payload builders.
- Produces: prompt fields `global_opportunity_policy`, `research_priors.quantconnect_hive`, and two-speed instructions.

- [ ] Add failing prompt tests proving the new policy is visible, advisory priors cannot grant authority, and the previous no-universe assumptions are replaced only by a priority search obligation.
- [ ] Run the tests and observe the expected missing-field failures.
- [ ] Inject the policy/catalog and update mandate language without altering execution authority.
- [ ] Run focused charter/provider tests and commit.

### Task 3: Enforced fast-activation phase

**Files:**
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Test: `tests/ibkr_paper_30d/test_fast_activation.py`

**Interfaces:**
- Produces: `ResearchPhase`, `ResearchRequest.phase`, `decision_phase_from_history(history)`, and loop enforcement.

- [ ] Add failing tests for default discovery, exact feasibility activation, forbidden broad research after activation, timing targets, and medium reasoning only during activation.
- [ ] Run tests and confirm behavioral failures.
- [ ] Implement the minimal phase classifier, prompt context, provider reasoning selection, timing history, and loop fail-closed rule.
- [ ] Run focused tests and commit.

### Task 4: Regression, deployment, and PAPER restart

**Files:**
- Regenerate only existing kernel/launch artifacts required by repository tooling.
- No direct database edits.

**Interfaces:**
- Consumes: tested Tasks 1-3.
- Produces: approved deploy commit and successor PAPER launch evidence.

- [ ] Run focused suites, then `pytest tests/ibkr_paper_30d -q` and repository verification tools.
- [ ] Obtain a fresh whole-branch code review and fix Critical/Important findings test-first.
- [ ] Deploy through the repository's established owner-authorized successor/launch path; never connect to 4001.
- [ ] Verify PAPER 4002, process/lock/watchdog, accepted cycles, phase/timing evidence, and any broker lifecycle without forcing a trade.

