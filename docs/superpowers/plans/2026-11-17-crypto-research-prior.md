# Crypto Research Prior Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the autonomous model cost-aware crypto research evidence as an advisory prior without prescribing any strategy, instrument, timeframe, or trade.

**Architecture:** Extend only the provider's prompt payload with a structured, inert `research_priors` block and explanatory instruction text. No validator, execution path, broker interface, authority gate, or runtime service consumes the prior.

**Tech Stack:** Python 3.11, Pydantic prompt payloads, pytest.

**Spec:** `docs/superpowers/specs/2026-11-17-crypto-research-prior-design.md`

## Global Constraints

- The prior is advisory historical research, not current executable evidence.
- Model autonomy and `NO_TRADE` validity remain unchanged.
- No required strategy, instrument, universe, timeframe, signal, or trade.
- No changes to PAPER/LIVE boundaries, authority, reconciliation, risk, or broker execution.
- No new dependency, service, subscription, or retrieval infrastructure.

## Review Focus

- Wording that accidentally makes time-series momentum mandatory must be rejected by tests.
- Named assets or lookbacks must remain examples from evidence, not a coverage obligation.
- Historical literature must not be represented as broker feasibility or current edge.
- The model must be allowed to challenge, ignore, combine, or supersede the prior.
- Existing autonomy-charter tests must remain green.

---

### Task 1: Add the advisory crypto evidence prior

**Files:**
- Modify: `tests/ibkr_paper_30d/test_autonomy_charter.py`
- Modify: `ibkr_paper_30d/autonomous_research.py`
- Regenerate: `IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`

**Interfaces:**
- Consumes: `CodexAutonomousCLIProvider._prompt_payload(...) -> dict[str, Any]`
- Produces: `payload["research_priors"]["crypto_methods_evidence_2026_11_17"]`

- [ ] **Step 1: Write the failing tests**

Add tests asserting that the prior exists, is `ADVISORY_NON_BINDING`, identifies historical evidence rather than live edge, preserves model autonomy, requires no strategy/instrument/timeframe/trade, permits rejection or supersession, and is not consumed by the economic-accountability contract.

- [ ] **Step 2: Run the focused tests to verify RED**

Run: `python -m pytest tests/ibkr_paper_30d/test_autonomy_charter.py -q`

Expected: FAIL because `research_priors` is absent.

- [ ] **Step 3: Add the minimal prompt payload**

Modify `_prompt_payload` to add the structured prior and one instruction paragraph. Summarize the evidence hierarchy without turning example methods, horizons, or assets into requirements.

- [ ] **Step 4: Run focused tests to verify GREEN**

Run: `python -m pytest tests/ibkr_paper_30d/test_autonomy_charter.py -q`

Expected: PASS.

- [ ] **Step 5: Run the complete IBKR suite**

Regenerate the derived immutable-kernel manifest first because
`autonomous_research.py` is kernel-covered:

`python -m ibkr_paper_30d.kernel_manifest --repo-root . --output IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`

Run: `python -m pytest tests/ibkr_paper_30d -q`

Expected: PASS with zero failures.

- [ ] **Step 6: Inspect diff and verify no execution-path changes**

Run: `git diff --check` and `git diff -- ibkr_paper_30d/autonomous_research.py tests/ibkr_paper_30d/test_autonomy_charter.py`.

- [ ] **Step 7: Commit**

Commit only the spec, plan, prompt payload, and tests with message `feat(ibkr): add advisory crypto research prior`.

