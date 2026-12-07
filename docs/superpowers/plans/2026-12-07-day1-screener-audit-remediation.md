# Day1 screener audit remediation — offline development
Base: 18259d19dd88fcb9c40c938428b74a7c84af0253. Branch: chatgpt/day1-screener-trial-audit-remediation.
Scope: trial only; no canonical checkout changes, order operations, paid provider invocations, or broker sessions. Preserve V1 and its evidence; a corrected protocol needs a new version.
1. Reproduce audit defects with deterministic regression tests (score units, cache, actual scanner shape, health, CLI hash, snapshot identity).
2. Correct ranking and record full input identity/quality; maintain historical provenance, per-sleeve eligibility and bounded tool requests.
3. Make the trial fail closed at live entrypoints; implement isolated deterministic simulation, budget reservation/receipts, verified snapshot and one frozen context, exact-contract quote scoring. Do not imply that offline adapters prove live isolation.
4. Keep incompletely supported families and missing evidence indeterminate. Compare paired horizon values, not fabricated actual fills. Document every remaining live requirement.
5. Execute the offline suite via Windows CI and preserve exact SHA evidence. Publish draft PR against original trial. Local diagnostic and worktree synchronization are separate; Kimi may execute them without starting Day1.
