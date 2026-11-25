# Action Intensity and Research-Script Rerun Implementation Plan

1. Add RED tests for stateless `RUN_RESEARCH_SCRIPT` reruns and exact failure diagnostics.
2. Add RED mandate tests for controlled action bias under positive after-cost expectancy, uncertainty-sensitive sizing, and unchanged safety/autonomy.
3. Implement the smallest manifest, diagnostic, and prompt changes required to make those tests GREEN.
4. Run focused tests, the complete `tests/ibkr_paper_30d` suite, and repository/kernel integrity checks required by this project.
5. Commit in the isolated worktree, deploy through the existing PAPER production path, restart only the canonical PAPER runtime, and verify accepted post-deployment cycles without forcing an order.
