# Day1 screener protocol V3

V3 is a frozen offline experiment protocol built on PR #413 at `5dccfa3`. Its parent is the complete V2 protocol with digest `1a950ab3d6634c884a592321949578278d6f8aff9de34098fb0ed2faa74adaae`. V2 and its source manifest retain their original bytes. V3 has its own digest and seals the evaluator source.

## Study design

Freeze the input bundle, ranking, eligibility flags and assignment before the first arm starts. A receives no ranking. B receives the same context plus the advisory ranking. C provides a mechanical comparison on the common universe of direct instruments. V3 assigns at most one normalized USD 1,000 entry per arm and eligible sleeve. C takes the highest eligible direct entry in the frozen ranking for that sleeve. A/A remains a predefined diagnostic subset from the parent assignment. The existing scan and model budgets are shared design constraints. The production priority pass still covers at least 50 distinct regular instruments. The existing ranking covers up to 25 stocks and 15 ETFs.

The primary horizon is one hour. The evaluator reports net after modeled bid/ask and fees, proposal and timeout counts, price-compatible opportunities and seconds from the common input timestamp to the terminal event. A compatible price is an offline classification. Production broker feasibility requires separate evidence. The current evaluator can price the common direct-instrument universe. Unsupported options and combinations stay indeterminate.

A valid NO_TRADE, a timeout or a mechanical no-entry contributes zero to incremental entry P&L only when no new exposure is confirmed and existing exposure is absent or valued. A missing arm, missing quote or unvalued exposure stays in the eligible denominator and is indeterminate. The full-cohort mean and full-cohort paired difference stay null while any required economic result is unknown. The report exposes the known subtotal and known-pair mean with counts for diagnosis. Results are descriptive.

## Commands

```powershell
python -B -m trial.eligible_cycle_protocol --verify-protocol
python -B -m trial.eligible_cycle_protocol --check-day1 C:\AI_VAULT_IBKR\state\ibkr_paper_30d\autonomous.sqlite3
python -B -m trial.eligible_cycle_protocol --fixture D:\path\synthetic-fixture.json
python -B -m pytest -q tests/ibkr_paper_30d/screener_trial
```

Use the schema in `test_eligible_cycle_protocol_v3.py` for reproducible inputs. Each cycle carries its eligibility object and hash, and each arm carries the matching hash, start and terminal timestamps, and per-sleeve outcomes. Synthetic identity proves consistency of supplied evidence. It provides no authorization or proof of real market provenance.

The read-only check selects the most recent accepted Day1 result and its exact input bundle, verifies the bundle identity and evaluates the parent freshness and eligibility conditions. It returns `CAPTURE_ELIGIBLE` as a diagnostic. `live_enabled` remains false with either readiness result.

Before an actual pair, confirm a recent eligible bundle, current Day1 health, production-context parity for the deployed SHA, and trusted read-only market and provider transport with shared cache and enforced request caps. Bind and freeze the real eligibility log before invocation. Test exact-contract source-time and horizon prices by family before reporting economic evidence. Start with one A/B pair and record its effect on Day1 before any repetition. The offline CLI does not dispatch the pair.

## Guarded PAPER bid/ask diagnostic

Run `python -B -m trial.paper_bidask_probe --symbol BTC` for one eight-second sample. Supported diagnostics are SPY, BTC and ETH. The command pins the contract and endpoint, verifies the expected PAPER identity, guards outbound socket frames, reserves a dedicated client ID, limits message counts, and cancels the subscriptions. It saves evidence under the local protected backup folder. The diagnostic does not start the trial. Run one symbol at a time.

On December 10, 2026, SPY produced 100 qualifying raw callbacks in a guarded PAPER pre-close observation at 15:58 ET. The installed native ibapi client advertised a maximum of 157 and returned code 10285 on BTC and ETH. The standalone guarded diagnostic uses the already installed ib_insync client, which advertised 176. At 16:04 ET it obtained 100 qualifying callbacks over eight distinct source seconds for each PAXOS contract, with market data type 1. These are samples of upstream bid/ask time at one point, not exchange timestamps, executable orders or evidence of quote availability over strategy horizons. No account identifiers or raw samples are published with the repository.

The scoring CLI remains offline. Integration of trusted quote evidence at the intended entry and exit horizons, proof of production-context parity and a fresh accepted Day1 bundle are still gates for the first real shadow pair.
