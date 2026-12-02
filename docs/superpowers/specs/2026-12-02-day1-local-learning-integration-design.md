# Day1 Local Learning Integration Design

**Date:** 2026-12-02  
**Status:** Accepted for implementation by the Owner  
**Scope:** Code integration, Windows validation, publication, and safe local synchronization only. No runtime start, arming, restart, or order submission.

## Goal

Combine the Windows-only reliability history ending at `e8cefc7613cdfb31bb05742a6263e7c058d8a87c` with the consumption and learning delivery ending at `11dcdcfc20923d2a712176d144c017207ef2ec5a`. The resulting commit must descend from both heads, preserve the canonical operational state, and be consumable by the next independently authorized Day1 cycle.

## Non-negotiable behavior

- Preserve the effective Windows decision prompt, its model configuration, and the mandate: `Maximize terminal experimental PAPER equity over the remaining experiment horizon.`
- Do not add fixed risk percentages, a preservation-first replacement objective, or a second permanent decision model.
- Preserve deterministic local learning, recoverable memory, economic evidence, dual prospective evaluation, bounded optional work, and the ten Windows reliability behaviors.
- Keep PAPER/LIVE separation, single-writer authority, reconciliation, protected receipts, epochs, clocks, signatures, and approvals intact.
- Treat trading skills as research advice only; they do not confer broker authority.

## Integration approach

Use an isolated worktree and branch `codex/day1-local-learning-integration`, based on the GitHub delivery head. Merge the local backup branch without rewriting either history. Resolve conflicts by composing behavior rather than selecting whole files. Add regression tests when a conflict resolution creates a new combination of behaviors.

The effective prompt will be identified before the merge and hashed from its source. The integrated prompt will be checked for the exact economic mandate, the Windows model defaults, and the Windows evidence-acquisition contract. Any delivery-side learning context must be inserted without weakening or replacing that prompt.

## Safe synchronization design

The canonical checkout may contain thousands of valid untracked and ignored operational artifacts. A truthful sync preflight therefore distinguishes:

1. tracked modifications, which remain blocking;
2. untracked or ignored paths that collide with the target tree, including case-folded, file/directory, symlink, junction, or reparse-point conflicts, which remain blocking;
3. preserved non-colliding operational paths, which are inventoried and retained and do not falsely make the repository "clean".

The synchronizer must not use global Git exclusions, `git clean`, a broad stash, or a misleading clean-tree receipt. Existing source, provenance, hash, collision, ACL, manifest, and test controls remain in force. Current ACLs for `C:\ProgramData\CodexIBKR` are captured before any script can rewrite them.

## Backups and consistency

Before canonical synchronization:

- publish or bundle the local code reference and verify it;
- inventory untracked and ignored state;
- create and verify a consistent SQLite backup through the repository's supported mechanism;
- record HEAD and status before and after the backup and abort/re-evaluate on drift;
- preserve databases, WAL/SHM files, receipts, permissions, documents, memory, and launch evidence in place.

## Verification

Validation is bound to one final SHA:

- targeted tests for both histories and every conflict resolution;
- the six required Windows regressions;
- complete `tests/ibkr_paper_30d` suite;
- regenerated kernel manifest and provenance checks;
- independent code review of the integrated diff;
- Windows PowerShell 5.1 validation of any synchronizer change;
- ancestry proof for both source heads;
- canonical HEAD, tracked cleanliness, operational-state preservation, ACL effect, and truthful sync receipt.

Publication, Windows validation, canonical synchronization, and operational recertification are separate outcomes. Missing protected authorization may block recertification but must not be disguised or manually repaired.

