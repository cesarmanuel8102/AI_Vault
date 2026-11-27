# Option Capability E2E Canaries Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add calendar-spread targeting to the existing physical canary mechanism, verify all representative targets offline, deploy the audited HEAD, and run the targets sequentially with real IBKR PAPER orders.

**Architecture:** Reuse `PhysicalCanaryStore`, the existing capability-target prompt, and writer-side capability validation. Add only the missing calendar topology. Operational sequencing is manual and durable: request one target, wait for terminal flat reconciliation, then request the next.

**Tech Stack:** Python, Pydantic, pytest, SQLite event stores, IBKR PAPER TWS API.

**Spec:** `docs/superpowers/specs/2026-11-27-option-capability-e2e-canaries-design.md`

## Global Constraints

- PAPER 4002 only; never connect to LIVE 4001.
- One canary active at a time; no next request before terminal flat reconciliation.
- Use normal authority, what-if, writer, continuity, management, and closing paths.
- Preserve autonomous economic decisions and separate technical costs.

## Review Focus

- Calendar legs with equal expiries must be rejected.
- Calendar legs with different strikes or rights must be rejected.
- A capability mismatch must block before broker transmission.
- A pending/open canary must prevent the next canary request.
- A filled canary must not be declared complete before broker-reconciled flat state.

---

### Task 1: Calendar capability target

**Files:**
- Modify: `ibkr_paper_30d/physical_canary.py`
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Modify: `ibkr_paper_30d/autonomous_execution.py`
- Test: `tests/ibkr_paper_30d/test_autonomous_execution.py`
- Test: `tests/ibkr_paper_30d/test_autonomous_research.py`

- [x] Write failing tests for `BAG_CALENDAR` prompt propagation and structural matching.
- [x] Run the focused tests and verify RED.
- [x] Add the enum, prompt instruction, and host-side matcher.
- [x] Run the focused tests and verify GREEN.
- [x] Regenerate the immutable kernel manifest.

### Task 2: Offline regression and publication

**Files:**
- Modify: `IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`

- [x] Run physical-canary, execution, research, and manifest verification tests.
- [x] Confirm zero tracked credential patterns and clean diff checks.
- [ ] Commit and push `codex/day1-fast-activation`.

### Task 3: PAPER deployment and sequential E2E validation

**Files:** No source changes expected; canonical runtime receipts remain outside Git.

- [ ] Verify 4002 listening and 4001 absent.
- [ ] Deploy the exact audited HEAD and renew HEAD-bound PAPER authority through the established elevated workflow.
- [ ] Request targets sequentially: `OPT_LONG`, `BAG_DEBIT_VERTICAL`, `BAG_CREDIT_VERTICAL`, `BAG_CALENDAR`, `BAG_FOUR_LEG_DEFINED_RISK`.
- [ ] For each target, wait for terminal state and flat broker reconciliation before proceeding.
- [ ] Report identities, order/client/perm IDs, statuses, fills, fees, technical P&L, management decisions, final positions, alerts, and any exact blocker.
