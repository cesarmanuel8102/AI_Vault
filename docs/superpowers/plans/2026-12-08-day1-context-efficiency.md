# Day1 context efficiency — implementation plan

**Base:** validated candidate b71127a9476510828b178424cb88b2ffd52fc5d9. This is a separate candidate, not a deployed release and not a modification of the frozen V2 screener.

**Goal:** measure the actual first-turn prompt from the preserved private snapshot and workspace; remove exact redundant host data without changing the economic objective, the immutable bundle, or evidence semantics. No provider process or broker connection is authorized. No operational state, protected authorization, epoch, clock, or position/order writes.

## Tasks
1. RED: add regressions for redundant method definitions, report coverage and shadow family list; prove canonical expansion and unchanged host inputs. Check that the actual recorded process retry refresh cannot reinterpret a stale method definition through a reference. Keep unknown/unregistered literal refs untouched.
2. GREEN: extend the existing allowlisted reference pairs; when retry refresh changes a referenced source, restore the prior target value and unregister only that reference. Do not deduplicate inside the immutable bundle or mutable research history. Preserve current prompt mandate, safety gates and compaction rules.
3. Extract the existing runtime workspace-context assembly into a shared helper; default behavior still uses the cache and existing learning synchronization. Offline audit injects an uncached projection builder and uses a read-only SQLite connection to the existing isolated snapshot. A required DB write must block, not be silently suppressed or simulated. Use only a verified private workspace; do not recover pending mutations in place.
4. Build a size-only diagnostic with both actual serializer modes, exact expansion, whole prompt byte receipts, top-level/bundle/workspace sizes and historical decision sizes. Record pre-fit and fitted sizes separately, omissions, and statuses; never export prompts or raw account/workspace content. Distinguish first-turn reconstruction from actual live context and QC/market/broker evidence.
5. Verify targeted native Windows tests, kernel and runtime provenance; schedule the project's full Day1 Windows suite for the final candidate. Report any pending result rather than claiming success. The original PR 410 remains offline-only; later screener changes need a new frozen protocol and separate review.

Local acceptance: reuse the existing 4.78GB D: private snapshot, no new copy; verify exact DB/bundle hashes and unchanged DB/WAL/SHM/workspace file bytes. No arbitrary truncation or limit increase. If read-only context assembly requires learning writes, record the blocker for a separately isolated rehearsal. No operational activation.
