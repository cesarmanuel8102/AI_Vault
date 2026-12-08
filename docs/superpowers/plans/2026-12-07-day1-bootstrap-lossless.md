# Fixed bootstrap overflow — candidate only

Base: operational source reported as 0c5419011dda6b599e3c864b6b937bae41af01b1 (codex/day1-paper-research-handshake). No production deployment or trial merge.

1. Reproduce 32 KiB fixed-field overflow using an oversized synthetic V4 bundle and test the exact stored quota alert through the existing classifier.
2. Only when the bootstrap would exceed its cap, replace exact duplicate fixed fields with host-scoped JSON pointers to the full bundle plus hash-bound reference metadata. Keep the existing cap, mandate, authority, historical fields and all unique data. Validate bindings at serialization even when optional deduplication is off. Reject tampered or stale references; refresh an undelivered compact bootstrap when its input bundle changes.
3. Regenerate candidate kernel manifest only (no owner approval or operational recertification), run offline regressions and publish a draft PR. The trial V2 source manifest and protocol stay unchanged.
4. Local validation must reuse the existing private SQLite copy; measure actual compact bootstrap and rendered prompt bytes, ensure exact expansion and no model or IBKR calls. Do not declare effective live context, provider recovery or auditor identity verified.
