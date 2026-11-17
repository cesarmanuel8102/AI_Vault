# Regular instrument-family physical-canary implementation plan

1. Add the backward-compatible capability-target enum and CLI propagation. Prove legacy event replay and request identity with tests.
2. Add target-specific prompt language and a deterministic pre-broker structural matcher. Prove mismatches make zero broker connections and valid structures pass this gate.
3. Preserve a requested directive while the target session is closed. Prove the next open-session cycle can consume it.
4. Run focused and complete `tests/ibkr_paper_30d` regression suites, commit, deploy through the existing production mechanism, recover the runtime, and arm only `OPT_LONG` for the next regular opening. Later targets are requested sequentially only after flat reconciliation.

