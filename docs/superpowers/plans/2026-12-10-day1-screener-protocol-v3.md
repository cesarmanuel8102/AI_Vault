# Day1 screener protocol V3 implementation plan

Start from PR #413 at `5dccfa3`. Verify the V2 protocol and its complete source manifest through the existing loader. Add a sibling protocol and offline evaluator. Keep the frozen V2 tree and all its historical records byte-identical.

1. Write regression fixtures for pre-invocation eligibility, scoreable proposals, paired timeouts, confirmed-zero entry exposure, missing quotes and incomplete arms. Prove the cases fail before the evaluator exists.
2. Freeze V3 with the exact V2 protocol identity, standalone evaluator digest, common notional and budgets, per-sleeve eligible denominator and required evidence. Reuse V2's synthetic quote, limit, fee and horizon scoring. A, B and the mechanical comparison each receive one normalized entry slot per eligible sleeve. A/A is a diagnostic subset from the frozen assignment.
3. Score every registered eligible slot, retaining incomplete arms as indeterminate. Record known net, verified zeros, unknown count, executable opportunities and time to terminal decision. Publish net per eligible cycle and paired economic deltas for a complete cohort. Expose known-case values with their denominators as diagnostics. Keep the regular 50-instrument coverage visible, separate from the V2 ranking shortlist.
4. Add an offline CLI and a reproducible synthetic demonstration. Verify tamper rejection, fixed cohort and V2 byte parity. Keep live transport outside this phase. Actual A/B requires a fresh eligible Day1 bundle, trusted provenance and a guarded read-only adapter.
