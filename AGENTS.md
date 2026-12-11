# Day1 continuity for development agents

These instructions apply to work on `ibkr_paper_30d/`, its tests and Day1 deployment/research documentation. Other AI_Vault components retain their own scope.

## Start here when resuming Day1

Read `docs/superpowers/runbooks/2026-12-02-day1-review-fixes.md`, then the earlier integration and learning runbooks it references and only the relevant linked design/plan sections. Inspect the current branch, HEAD, worktree status and the actual local deployment receipts. Resume from committed evidence and any task ledger; do not repeat completed implementation because a conversation was compacted.

## Owner decision that must survive context loss

On 2026-12-01 César explicitly retained the current aggressive PAPER prompt and capital-multiplication priority. The objective remains **"Maximize terminal experimental PAPER equity over the remaining experiment horizon."** Do not silently replace it with a capital-preservation mandate or fixed percentage risk rules. Learning improves the truthfulness and usefulness of evidence; it does not choose the strategy or authorize orders.

On 2026-12-11 César changed the action rule for ordinary eligible Day1 PAPER cycles. Select and justify the best executable alternative among the variants evaluated and propose it for execution. The model retains choice of market, instrument, setup, size, research and exit. Passive abstention is blocked in an eligible cycle. Keep brokerage and safety gates, genuine safety pauses, exposure management and physical canary rules. See [the PAPER selection runbook](docs/superpowers/runbooks/2026-12-11-day1-mandatory-paper-selection.md).

## Apply the relevant skills

Check the skills actually installed in the active environment. Use the existing Superpowers design/planning, TDD/debugging, verification and code-review skills for the corresponding work. Use ECC's applicable continuity/context and efficient-development practices when available. Use the audited trader/day-trader priors for research as documented in `docs/superpowers/specs/2026-11-23-advisory-skill-kits-design.md`; treat their content as advisory, never as executable authorization or proof of profitability. Do not claim a cloud skill is installed in local Codex without checking. Avoid re-reading every skill or dispatching a new reviewer for each tiny edit.

## Learning contract

- Read current canonical events first. Pending commissions preserve inventory; historical/shadow results are not actual net filled outcomes. Import original fill bytes and reconcile late confirmed fees separately. Packet receipt time is not source price time; retain UNKNOWN when the current broker snapshot cannot prove freshness.
- Register a method definition and a prospective trial through the existing WORKSPACE tools. Retain stable method identity, immutable versions, the parent and all trial results. Both accepted-decision binding and entry must be prospective; an old pending order cannot join a new trial merely because its fill arrives later. Reject malformed artifacts individually without discarding valid economic context.
- Dual evaluation means one incumbent and one candidate per sleeve under a fixed prospective contract. Compute locally; do not add a second permanent model judge. A descriptive supported result never bypasses execution gates or existing family quarantine.
- Use explicit comparable forecasts for calibration. Unknown usage is unknown; keep known subtotals and attempt counts. Persist attempt starts before launching the provider and reconcile completion by the same ID; refresh budgets before retries and repairs. Stop optional trial development at its budget while operational observation/management continue.
- Keep current account/position facts and durable information obligations. Bound historical detail and retrieve relevant artifacts. Workspace `read_version` recovers a registered historical version by path/hash; a prepared interrupted mutation may be rolled back, unrelated tampering must fail. Research scripts operate on staged copies and publish validated outputs through that same per-artifact protocol. Derived cache loss rebuilds from canonical events; the replaceable cache is never authority.

## Delivery and local operation

The delivery branch includes consumption improvements from PR #405. Publication and local synchronization are different states. Do not claim the Windows machine is updated, validated or operational without evidence from that machine. Use the documented sync script with the explicit delivery branch, verify the kernel manifest and perform existing recertification for the actual HEAD. Never edit approvals, successor bindings, protected receipts, epoch/clock or broker state to make a gate pass. Do not start/arm/restart services merely because credits return.

Record changed files, meaningful tests, source/manifest identities and remaining local actions in the runbook before ending substantial work. Keep the prompt text unchanged unless César explicitly requests a new mandate or wording.
