# Day1 screener trial — independent audit remediation, 2026-12-07

## Status and scope

OFFLINE_VALIDATED; LIVE_TRIAL_NOT_AUTHORIZED_AND_NOT_IMPLEMENTED_TO_COMPLETION. 
The reviewed source was `18259d19dd88fcb9c40c938428b74a7c84af0253` on `opus/day1-screener-trial` (12 commits ahead of its original base `0c5419011dda6b599e3c864b6b937bae41af01b1`). The remediation is on `chatgpt/day1-screener-trial-audit-remediation`. No merge, canonical Windows checkout change, scheduler action, order, actual IBKR probe, or paid Codex invocation is included. The Day1 production modules and mandate remain unchanged. Do not deploy this branch as a Day1 runtime release.

This stage intentionally blocks the original live CLI and probe path. The Python pair runner is a trusted offline fixture seam, not a security sandbox for arbitrary untrusted Python. Actual wire-level IBKR mediation, source certification, live quote capture, effective live prompt parity and live campaign budget reconciliation must still be completed and verified before a real pair is authorized.

## Frozen protocol

- V1 preserved unchanged: `14881d8a693da397c6d02d7b647ef7d99f79a7e44eac1de4009eb34de2cd9d34`.
- V2: `1a950ab3d6634c884a592321949578278d6f8aff9de34098fb0ed2faa74adaae`.
- Screener SHA256: `c4bda8be3eec30a21ed133fe225223caa390de89160aceb0616ac708b8123514`.
- V2 verifies 29 exact Git source-blob identities (all trial Python files and selected direct production dependencies), as well as the protocol SHA256 and screener SHA256. It is not a signature or a complete transitive dependency/environment attestation.
- V2 is explicitly offline only. The older V1 source hash is historical and is not expected to match the corrected screener.

## Findings and remediation

| Finding | Change | Status |
|---|---|---|
| Incorrect isolation of actual IBKR/provider adapters | Removed original live runner construction; CLI verifies protocol and permits only offline verification, context reconstruction and summary. Explicit actual-IB/provider checks in fixture routes; guard rejects order, cancel, what-if, raw client send and connect surfaces. | Offline route verified; production read-only transport and independent live integration remain pending. |
| Budget incorrectly counted whole arms | New SQLite reserve-before-call ledger, charges interrupted/failed attempts, cumulative across fixture runs under the same parent, limits simulated turns/tools/history/screener, distinguishes simulated from real. Provider receipt hooks defined but real categories disabled. | Simulation verified; actual wire calls/paid token receipts and historical 18 requests not reconciled. |
| Reduced context mislabeled as production | Single consistent DB backup and workspace snapshot; per-arm isolated copies; distinct invocation IDs; production-derived reconstruction through real economic, learning, advisory, workspace and bootstrap builders, on a private copy only. | Fixture and private context diagnostic verified. Effective live context and tool/permission parity still unverified. |
| Ranking unit and scanner schema bugs | Percentage points: return_pct minus spread_bps/100; actual nested scanner contract payload; caps before quote requests; positive finite uncrossed prices; live-type flag and receipt age; exact contract; independent sleeve eligibility; completed UTC hourly crypto bar; ranked input/result hashes retained. | Offline tests pass. Live scanner shapes, UTC source times, and explicit crypto symbol inventory need local certification. |
| Cache clock constant / mutable state reused | Monotonic clock; absolute pair window; deep-copied results; mutable account state and failures not cached. | Offline verified. |
| Protocol bypass | CLI verifies V2 and all selected source identities before execution. | Verified. |
| Generic instrument quote reconstructed from symbol | Offline scorer requires matching conId, symbol, type, exchange and currency; synthetic source timestamp and horizon freshness; OPT/BAG remain indeterminate. | Direct instrument synthetic verification implemented; real exact-contract capture pending. |
| PnL placeholder | Deterministic hypothetical bid/ask gross and estimated commission/net; NO_FILL vs INDETERMINATE; frozen synthetic horizon envelopes; paired differences and clustered bootstrap; common direct-instrument universe only. | Synthetic scorer tested for A/B/C; not actual fills, not full live scoring or option/multileg evaluation. |
| Health baseline / one-time checks | 2-hour default, fail-closed health/kill-switch handling, current accepted cycle, fresh bundle, repeat checks at fixture tool/turn boundaries; snapshot hash check and consistent backup. | Offline verified; local health, disk/pacing baseline and wire error circuit remain pending. |
| Incomplete run record | Checkpoints of pair record, fsync and replace, distinct invocation IDs, original blocked intent, arm status, partial failure retention, request ledger, start gap and action flags. | Offline tested. Cross-process tamper-evident capture and live paired attribution not certified. |

## Reproduction

In an isolated worktree with Python dependencies installed and Git line endings preserved:

```powershell
python -m pytest -q -p no:cacheprovider tests/ibkr_paper_30d/screener_trial/ tests/ibkr_paper_30d/test_autonomous_research.py tests/ibkr_paper_30d/test_autonomy_toolbox.py tests/ibkr_paper_30d/test_broker_feasibility_runtime.py
python -m ibkr_paper_30d.screener_trial --protocol trial/PROTOCOL_v2.json --verify-only
```

Windows CI on code/protocol commit `9bfd3e2c0860f79518aa303fe5934fe8e6c2cd47`: **211 passed, 0 failed, 4 warnings**. Protocol verification returned live_enabled=false and the V2 SHA above. [Run 47933242933](https://github.com/cesarmanuel8102/AI_Vault/actions/runs/47933242933); uploaded JUnit + exact HEAD artifact ID 16111360263. Subsequent documentation and prompt-serializer test commits are subject to their own CI status. Earlier negative regression evidence: runs 47930829855 and 47931133472. A source manifest mismatch must block local inspection.

## Demonstrated synthetic calculations

A direct LONG with synthetic bid/ask entry 99/100 and exit 102/103 after one hour, normalized USD 1,000, gives quantity 10, gross USD 20, estimated total commissions USD 2, net USD 18. The same fixture is exercised for A, B and C. A limit below the ask yields hypothetical NO_FILL; missing, stale, wrongly identified, delayed or unverified quote yields INDETERMINATE (no imputed zero). The A/B cluster-bootstrap test uses paired synthetic differences, not observations of trading performance. The test suite also exercises the actual AutonomousResearchLoop with injected fake model/toolbox and a blocked proposal.

## Local evidence still required

Reported December 5 probe: 18 IBKR requests, 0 model invocations and 748 BTC/ETH TBT ticks are historical owner-provided evidence; raw files and budget.json were not accessible remotely. Preserve them unchanged. No live A/B has been performed by this remediation; no PnL improvement or paid-credit savings are established. Last accepted cycle, current canonical HEAD/approved release, pilot/supervisor, lock, provider timeout, C:/D:/E: disk, and local Ollama inventory remain local read-only diagnostics. Use LOCAL_SYNC_AND_READONLY_DIAGNOSTICS.md; do not fix Day1 from this experimental branch.

## Remaining release gates

Before any live use: independent review of guarded IBKR transport and actual wire reservation/pacing, durable receipt instrumentation connected to real provider attempts, reconciliation of historical trial budget, verified real per-contract source-time and horizon capture, effective production-context/permission parity, exact approved Windows runtime and healthy recent accepted Day1 cycle, then explicit owner authorization. V2 itself does not authorize that use. Freeze a new protocol and bind the new code before live trials. Never replace the target model with Kimi/Ollama in a claimed gpt-5.6-sol comparison.
