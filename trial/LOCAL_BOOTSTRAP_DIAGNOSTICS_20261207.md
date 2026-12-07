# Follow-up to the local V2 integration report (2026-12-07)

Kimi reported a synchronized worktree at 34ce711db79f581773fea8fc1da45a2d548383c8. Its test suite and CI both reported 213 passed, 1 failed. The original CI job 147028948460 shows the exact failing byte metadata: 40869 versus 40928. No original production source or V2 protocol change is needed for the small-fixture test. Validate each actual canonical byte receipt, require zero omissions/compaction, and compare the full payload after removing only the advisory key and the derived final_bytes field. Keep this assertion for both dedup modes. This does not establish parity for a large operational bundle.

## Bootstrap blocker

The local --inspect-context failure is new evidence: the existing production AutonomyBootstrapBuilder raises "bootstrap fixed fields exceed byte limit" after exhausting the removable continuity lists. Its fixed current_state includes full subledger, portfolio, ownership and capability data, some of which may be exact duplicates of data already in the model bundle. Which fields caused the Windows overflow, and their sizes, remain unknown. Do not truncate authoritative facts, silently skip bootstrap, raise the 32 KiB limit arbitrarily, or change the operational prompt/release.

The new diagnostic is outside the frozen V2 execution package. It uses the real unchanged builder and same static manifest as the original offline inspector, but deliberately omits removable workspace history. It opens the already-created private context.sqlite3 in mode=ro/query_only, checks the bundle identity, and reports only static field names, byte counts, bundle hash, exact duplicate sizes and a hypothetical reference-size estimate. No provider or broker is constructed. An overflow with workspace omitted proves that optional workspace history alone cannot fix the fixed-field problem. A fit does not prove the complete live prompt fits.

Run from the synchronized experimental checkout (same Python environment; no production install). Locate the **existing** D-drive output directory from the failed --inspect-context invocation. It must contain its private context.sqlite3, not the canonical autonomous.sqlite3. Do not repeat the large copy merely for this diagnostic.

```powershell
python -m ibkr_paper_30d.screener_trial --protocol trial/PROTOCOL_v2.json --verify-only
python -m trial.diagnose_bootstrap_size --snapshot-root '<existing-private-D-drive-context-directory>'
```

Exit 2 means the expected fixed-field overflow was reproduced, with a diagnostic JSON on stdout. Exit 0 means the reduced-history bootstrap fits, not that Day1 or the real trial is ready. Other exceptions are errors to report, not reasons to retry with relaxed checks. Keep the snapshot local. Share only the JSON diagnostics, test results and sanitized operational evidence.

The reference estimate is explicitly NOT supported by the current production serializer. It only establishes whether a possible exact-reference design deserves a separate, reviewed production patch. Any such change needs a new source/version identity and local recertification, not a rewritten V2 hash.

## Operational follow-up (read only)

The local report identifies a running Day1 approved at 0c5419011dda6b599e3c864b6b937bae41af01b1, no accepted cycles after 2026-12-05T05:40:55.775322Z, and numerous provider and broker-state errors. Historical IN_FLIGHT event counts are not simultaneous processes; reconcile starts/ends by identity. An old launch/latest.json OWNER_ACTION_REQUIRED is not the current lock receipt. Use current receipts, scheduler status and process identity; inspect locally stored provider failure_code, error_type, return_code and duration, and existing sanitized diagnostics. Do not call Codex to diagnose missing credits. Do not start/stop tasks, alter locks, or modify orders during this follow-up; if a controlled pause is needed, report current positions/orders evidence and use a separately authorized existing owner procedure.

The 18 historical probe requests are preserved as recorded tool counts; the original probe's accounting is not yet an audited count of every broker request. No new IBKR activity. V2 remains offline-only; no live A/B or economic result.
