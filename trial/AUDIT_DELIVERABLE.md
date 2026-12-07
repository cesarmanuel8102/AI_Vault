# Day1 Screener Shadow Trial — Audit Deliverable

> **Status:** Implementation complete and pushed. Live pair run pending Day1 health recovery.
> **Generated:** 2026-12-05 UTC by OpenCode agent `opus-trial`.
> **Language:** Spanish/English mixed to match project conventions.

---

## 1. Identification

| Item | Value |
|---|---|
| Repository | `https://github.com/cesarmanuel8102/AI_Vault.git` |
| Branch | `opus/day1-screener-trial` |
| Pull request URL | `https://github.com/cesarmanuel8102/AI_Vault/pull/new/opus/day1-screener-trial` |
| Local worktree | `D:\AI_VAULT_IBKR_WORKTREES\day1-screener-trial` |
| Base commit | `0c54190` on `codex/day1-paper-research-handshake` |
| Branch HEAD | `c2fa7bb` |
| Commits ahead of base | 11 |
| Author used for trial commits | `opus-trial <opus-trial@local>` |

---

## 2. What was built

A read-only shadow trial package under `ibkr_paper_30d/screener_trial/` plus documentation, frozen protocol, and tests. No modifications to Day1, scheduler, ledger, workspace, or order sending.

### 2.1 Source modules

| File | Purpose |
|---|---|
| `ibkr_paper_30d/screener_trial/probe_quotes.py` | Bounded TBT BidAsk probe; captures raw `time` from `Wrapper.tickByTickBidAsk` before ib_insync drops it. |
| `ibkr_paper_30d/screener_trial/health.py` | Read-only Day1 health monitor for stop criteria (failure-rate baseline, kill switch, disk). |
| `ibkr_paper_30d/screener_trial/protocol.py` | Frozen protocol builder + SHA256 loader that rejects tampering or screener drift. |
| `ibkr_paper_30d/screener_trial/shadow_toolbox.py` | Read-only wrapper over `AutonomyToolbox`; per-pair market cache; request ledger; blocks `placeOrder`/`whatIfOrder`; marks broker feasibility `NOT_EVALUATED`. |
| `ibkr_paper_30d/screener_trial/snapshot.py` | Read-only Day1 bundle source, eligibility check, consistent SQLite backup to D:, frozen context builder/applier. |
| `ibkr_paper_30d/screener_trial/screener.py` | Deterministic ranking (STK/ETF + continuous PAXOS) used by arms B and C. |
| `ibkr_paper_30d/screener_trial/mechanical.py` | Arm C: deterministic direct-instrument selector on the same ranking. |
| `ibkr_paper_30d/screener_trial/runner.py` | Pair orchestrator: A, B, optional A/A, C; shared cache; sequential execution; stop criteria. |
| `ibkr_paper_30d/screener_trial/evaluate.py` | Idempotent scoring/summary; horizon capture placeholder for post-read-only phase. |
| `ibkr_paper_30d/screener_trial/__main__.py` | CLI entry point. |

### 2.2 Tests

| File | Coverage |
|---|---|
| `tests/ibkr_paper_30d/screener_trial/test_trial_probe_quotes.py` | Raw TBT time capture, classification, max-ticks. |
| `tests/ibkr_paper_30d/screener_trial/test_trial_health.py` | Stop-criteria logic with temp SQLite. |
| `tests/ibkr_paper_30d/screener_trial/test_trial_protocol.py` | Hash stability, tamper rejection, screener drift detection. |
| `tests/ibkr_paper_30d/screener_trial/test_trial_shadow_toolbox.py` | Cache hit/miss/expiry/error handling; read-only guard; shadow validation; full validator with fake broker. |
| `tests/ibkr_paper_30d/screener_trial/test_trial_snapshot.py` | Ro DB open, bundle load, eligibility, consistent backup, frozen context hash, A vs B context diff. |
| `tests/ibkr_paper_30d/screener_trial/test_trial_screener.py` | Filters, scoring, top-N caps, ETF handling, DOGE exclusion. |
| `tests/ibkr_paper_30d/screener_trial/test_trial_runner.py` | End-to-end simulated A/B/C run; ceiling stop. |
| `tests/ibkr_paper_30d/screener_trial/test_trial_evaluate.py` | Scoring rows and idempotent summary hash. |

---

## 3. Hashes

| Artifact | SHA256 / identifier |
|---|---|
| Protocol v1 | `14881d8a693da397c6d02d7b647ef7d99f79a7e44eac1de4009eb34de2cd9d34` |
| Screener source (`screener.py`) | `0d4fd0c297f9b9cd216e8386a40dc92b4de38f194f2516744a96129f62a0cf4d` |
| Trial package HEAD | `c2fa7bb` |

---

## 4. Test results

```text
pytest tests/ibkr_paper_30d/screener_trial/ tests/ibkr_paper_30d/test_autonomous_research.py tests/ibkr_paper_30d/test_autonomy_toolbox.py tests/ibkr_paper_30d/test_broker_feasibility_runtime.py
186 passed, 5 warnings in 3.07s
```

Isolated trial package alone: **40 passed**.

---

## 5. Live probe results (2026-12-05, PAXOS only)

Ran from worktree `D:\AI_VAULT_IBKR_WORKTREES\day1-screener-trial`, clientId `19950`, `readonly=True`, account hash loaded from `C:\AI_VAULT_IBKR\Secrets\expected_paper_account_identity_v1.json`.

| Contract | conId | marketDataType | Ticks (20 s) | Raw seconds covered | receipt − raw (s) | Errors |
|---|---|---|---|---|---|---|
| BTC.USD PAXOS | 479624278 | 1 (live) | 367 | 21/21 | −0.028 … 1.679, median 0.830 | none |
| ETH.USD PAXOS | 495759171 | 1 (live) | 381 | 21/21 | −0.019 … 1.528, median 0.779 | none |

- Source-time status declared in protocol for CRYPTO: `UPSTREAM_TBT_1S` (upstream of local receipt, 1-second resolution, monotonic, per-contract).
- `RT_VOLUME` (tick 48) not received for PAXOS.
- IBKR requests consumed by probes: **18 of 800**.

Detailed probe evidence: `D:\AI_VAULT_IBKR_WORKTREES\trial_runs\probe-20261205\RESUMEN_SONDA_PAXOS.md` and `probe_crypto_*.jsonl`.

---

## 6. Day1 health during probe window

Health check baseline = 2 h before activity. During the IBKR-only probe window:

- 0 `TransientBrokerStateBuildError`.
- 1 `RecoverableProviderInvocationError` (model-provider timeout), matching the pre-existing pattern since 12:00Z.
- C: free ~2.85 GB (stop threshold 2 GB).

Day1 had not completed an accepted cycle since 05:40Z; therefore the first live A/B pair run was **not started**.

---

## 7. Budget ledger

File: `D:\AI_VAULT_IBKR_WORKTREES\trial_runs\budget.json`

| Activity | IBKR requests | Model invocations |
|---|---|---|
| probe_crypto_run1 | 6 | 0 |
| probe_crypto_run2 | 6 | 0 |
| probe_crypto_run3_long | 6 | 0 |
| **Total** | **18** | **0** |

Ceilings: 800 IBKR requests, 14 model invocations.

---

## 8. Design and planning documents

| File | Purpose |
|---|---|
| `docs/superpowers/specs/2026-12-05-day1-screener-shadow-trial-design.md` | Frozen design spec with owner decisions §12. |
| `docs/superpowers/plans/2026-12-05-day1-screener-shadow-trial.md` | Implementation plan (Tasks 1–9). |
| `trial/PROTOCOL_v1.json` | Frozen protocol with embedded hashes. |
| `trial/AUDIT_DELIVERABLE.md` | This file. |

---

## 9. Reproduction commands for auditors

```powershell
# 1. Clone / fetch
git clone https://github.com/cesarmanuel8102/AI_Vault.git
# or, if already cloned:
git fetch origin opus/day1-screener-trial
git checkout opus/day1-screener-trial

# 2. Run the trial package tests
python -m pytest -q -p no:cacheprovider tests/ibkr_paper_30d/screener_trial/

# 3. Verify the frozen protocol
python -c "from ibkr_paper_30d.screener_trial.protocol import load_protocol; load_protocol('trial/PROTOCOL_v1.json', screener_path='ibkr_paper_30d/screener_trial/screener.py')"

# 4. Run autonomy regression subset
python -m pytest -q -p no:cacheprovider tests/ibkr_paper_30d/test_autonomous_research.py tests/ibkr_paper_30d/test_autonomy_toolbox.py tests/ibkr_paper_30d/test_broker_feasibility_runtime.py

# 5. Inspect the commit list
git log --oneline codex/day1-paper-research-handshake..HEAD --reverse
```

---

## 10. What is intentionally NOT in this branch

- No calls to `placeOrder`, `cancelOrder`, or `whatIfOrder` in production mode.
- No writes to `C:\AI_VAULT_IBKR\state`, `autonomous.sqlite3`, ledger, or Day1 workspace.
- No `run_autonomous_cycle` usage; only `AutonomousResearchLoop.run`.
- No second permanent service; all trial outputs are under `D:\AI_VAULT_IBKR_WORKTREES\trial_runs\`.

Static audit: no `screener_trial` module imports `autonomous_execution`, `authoritative_broker_writer`, `broker_writer_capability`, `open_order_management`, `production_continuity_runtime`, or `canary_recovery_runtime`.

---

## 11. Pending operation

1. Day1 must complete accepted cycles and leave a fresh eligible `TraderInputBundle`.
2. C: free disk must remain above 2 GB.
3. Run one A/B pair sequentially, measure Day1 impact, then decide on expansion.
4. Monday 2026-12-07: run STK/OPT/BAG quote probes during regular session to update `family_source_time_status` from `PENDING_PROBE` to a verified label (protocol v1.1).

---

## 12. Audit checklist

- [x] Branch exists on remote and is trackable.
- [x] All changes committed; working tree clean.
- [x] Tests pass (186 total, 40 trial-specific).
- [x] Protocol frozen and hash-verified.
- [x] Read-only guards in place.
- [x] No order-transmission code in trial package.
- [x] Design and plan documents committed.
- [ ] Live pair run executed (pending Day1 recovery).
- [ ] STK/OPT/BAG probe completed (pending Monday session).
- [ ] Economic P&L measured (pending authorized broker feasibility).
