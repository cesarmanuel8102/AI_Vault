# Advisory Trading Skill Kits Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Install three reviewed skill kits safely and expose their selected trading knowledge as an observable, non-binding prior in Day1.

**Architecture:** Keep all third-party executable content in isolated Codex homes. Add only source-pinned, inert knowledge to the canonical prompt, record optional model attribution as an append-only research event, and derive a read-only pre/post comparison from existing canonical tables.

**Tech Stack:** PowerShell, Codex native plugins, Python 3.11, Pydantic, SQLite, pytest.

**Spec:** `docs/superpowers/specs/2026-11-23-advisory-skill-kits-design.md`

## Global Constraints

- PAPER-only and LIVE prohibition remain unchanged.
- No broker MCP, broker skill, credentials, orders, positions, or authority changes.
- Third-party knowledge is advisory and non-binding.
- Existing tables are reused; no schema migration or second accounting ledger.
- Missing attribution or comparison evidence fails open and is reported, not fabricated.
- The user's active `~/.codex` configuration and skills remain untouched.

## Review Focus

- A prior must never become a strategy, instrument, timeframe, or trade requirement.
- Attribution omission must never reject an otherwise valid turn.
- Baseline and post-prior cycles must not overlap.
- Model narrative must not substitute for system-generated research telemetry.
- Equity deltas must be labeled mark-to-market and never represented as realized P&L.

---

### Task 1: Install and verify isolated skill kits

**Files:**
- Create outside repo: `C:\AI_VAULT\skill-kit-evaluation-20261120\codex-home`
- Create outside repo: `C:\AI_VAULT\skill-kit-evaluation-20261120\codex-home-day`
- Create: `docs/evidence/2026-11-23-advisory-skill-kits-install.json`

**Interfaces:**
- Consumes: official source checkouts pinned by commit.
- Produces: immutable installation receipt and isolated inventories.

- [x] Install ECC natively in the isolated `codex-home`; do not trust hooks or invoke MCP.
- [x] Install trader-skill without `trader-broker` in `codex-home`.
- [x] Install day-trader-skill without `trader-broker` in `codex-home-day`.
- [x] Verify source hashes, inventories, absence of broker skills, and no behavioral active-home drift.
- [x] Record the evidence receipt and commit.

### Task 2: Add the source-pinned advisory prior

**Files:**
- Create: `ibkr_paper_30d/advisory_skill_priors.py`
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Modify: `tests/ibkr_paper_30d/test_autonomy_charter.py`

**Interfaces:**
- Produces: `trading_skill_kits_prior() -> dict[str, Any]`.
- Consumed by: `CodexAutonomousCLIProvider._prompt_payload`.

- [x] Write failing tests for provenance, advisory authority, limitations, and preserved autonomy.
- [x] Run focused tests and confirm RED.
- [x] Add the minimal prior and prompt instruction.
- [x] Run focused tests and confirm GREEN.
- [x] Commit.

### Task 3: Persist non-blocking model attribution

**Files:**
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Modify: `tests/ibkr_paper_30d/test_autonomous_research.py`
- Modify: `tests/ibkr_paper_30d/test_autonomous_runtime.py`

**Interfaces:**
- Produces: optional `AdvisoryPriorAttribution` on final turns.
- Persists: `research_prior_attribution` events, including `UNDECLARED`.

- [x] Write failing tests proving declared and undeclared attribution are observable.
- [x] Run focused tests and confirm RED.
- [x] Implement bounded attribution and event emission without validation gates.
- [x] Run focused tests and confirm GREEN.
- [x] Commit.

### Task 4: Add pre/post comparison reporting

**Files:**
- Modify: `ibkr_paper_30d/decision_diagnostics.py`
- Modify: `ibkr_paper_30d/autonomous_runtime.py`
- Modify: `ibkr_paper_30d/reporting.py`
- Modify: `tests/ibkr_paper_30d/test_regret_runtime_wiring.py`
- Modify: `tests/ibkr_paper_30d/test_multi_universe_reporting.py`

**Interfaces:**
- Produces: `build_advisory_prior_comparison(db) -> dict[str, Any]`.
- Consumed by: runtime workspace context and reporting.

- [x] Write failing tests for non-overlapping equal-cycle windows, decision mix, telemetry, and sleeve equity deltas.
- [x] Run focused tests and confirm RED.
- [x] Implement the read-only projection and inject it as advisory context.
- [x] Run focused tests and confirm GREEN.
- [x] Commit.

### Task 5: Verify, review, and prepare deployment

**Files:**
- Regenerate: `IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`

- [x] Regenerate the kernel manifest.
- [x] Run focused tests and complete `tests/ibkr_paper_30d` suite.
- [x] Run `git diff --check` and inspect the complete diff.
- [x] Perform a fresh whole-branch review and fix Critical/Important findings with RED→GREEN tests.
- [x] Commit the verified integration and prepare the canonical deployment without changing broker state.

