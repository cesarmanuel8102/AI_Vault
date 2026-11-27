# Core Universe, Global Priors, and Fast Activation Design

## Intent

Improve the autonomous PAPER experiment's ability to find and execute positive-after-cost opportunities without prescribing a trading strategy or weakening any safety boundary. The agent must search a materially broader opportunity set, learn from all available research (including QuantConnect HIVE), prefer options when they are economically superior, and stop letting a valid candidate go stale while the model continues broad analysis.

## Goals

- Start discovery with a dynamic priority universe of at least 50 distinct instruments: the largest public companies by current market capitalization plus major liquid ETFs selected by AUM, volume, and executable spread. The model declares and sources the composition; the host does not hard-code a stale ticker list.
- Permit immediate expansion beyond the priority universe whenever expected information value justifies it.
- Prefer options, including defined-risk multi-leg structures, when the exact contract is liquid, executable, data-fresh, bounded-risk, affordable, and has better uncertainty-adjusted after-cost expectancy than the direct instrument.
- Treat option infeasibility as a reason to compare stocks, ETFs, futures, crypto, or other authorized instruments immediately, not as a sufficient reason for `NO_TRADE`.
- Present all research priors as advisory knowledge, including a compact, versioned HIVE evidence catalog containing positive, negative, inconclusive, and paper results.
- Require the model to use or create a repeatable global opportunity-selection method, demonstrate its validity once with chronological/cost-aware evidence when useful, reuse it when applicable, and explain any departure.
- Separate broad `DISCOVERY` from `FAST_ACTIVATION`. Once the model submits broker feasibility for an exact proposal, later model work is limited to finalizing or rejecting that candidate; broad discovery resumes in a later cycle.
- Record phase and timing evidence so quote/what-if/decision/order latency can be measured against 30-second STK/ETF/crypto, 45-second single-option, and 60-second BAG targets.

## Non-goals

- No fixed strategy, ticker list, signal, DTE, delta, trade quota, or minimum exposure.
- No claim that HIVE or any prior is a proven live edge.
- No weakening of PAPER-only identity, port 4001 prohibition, writer uniqueness, reconciliation, stale-data protection, capital boundaries, or kill switch.
- No silent host alteration of model-authored order intent.

## Chosen approach

Use a compact policy/prior payload consumed by the existing autonomous prompt and a minimal host phase marker on research requests. This reuses the current research loop, broker what-if validator, workspace, and continuity machinery. It is lower-risk than building a second executor or host-selected strategy, while still making the discovery-to-activation boundary enforceable and observable.

Alternatives rejected:

- A hard-coded top-50 ticker list becomes stale and confuses company market cap with ETF AUM.
- Forcing option trades would replace autonomy with a quota and can manufacture negative expectancy.
- A new parallel execution engine would duplicate writer/continuity authority and create unnecessary architecture.

## Policies

### Priority universe

The first complete discovery pass must examine at least 50 distinct instruments. Equity members are ranked from current market-cap evidence; ETF members are ranked separately by AUM, ADV, spread, and relevance. The model chooses the mix, records sources and as-of time, and may reuse a still-fresh persisted universe. Failure to find an opportunity in that pass triggers method review or expansion, not automatic trading.

### Options preference

For an eligible underlying, options are evaluated before a direct position when current chain and quote evidence can support the comparison. An option is feasible only when contract identity, expiration/strike/right, bid/ask, liquidity, multiplier, maximum loss, exit path, buying power, commission, and broker what-if are adequate. The model compares the option structure with the direct instrument after spread, fees, slippage, probability, payoff, and timing. Options are preferred only when that comparison is favorable.

### Global priors

The HIVE catalog is advisory and immutable within an invocation. Each entry includes status, evidence period, IS/OOS/stress/paper findings, sample limitations, cost assumptions, regime, source path, and SHA-256. Negative and inconclusive results remain visible. Current quotes and IBKR feasibility always outrank historical priors for execution.

### Selection method

`GLOBAL_OPPORTUNITY_SELECTION_V1` compares candidates on executable data quality, evidence/edge quality, after-cost expected value, downside/tail loss, capital efficiency, timing/freshness, and opportunity cost versus cash and other candidates. The model owns hypotheses and weights. It persists refinements and validation in its workspace and states why the method was not applicable when departing from it.

### Two-speed decision path

- `DISCOVERY`: broad scans, priors, history, news, option-chain work, ranking, and candidate preparation.
- `FAST_ACTIVATION`: begins when the model labels an exact `BROKER_FEASIBILITY` request for a complete proposal. Only exact-candidate quote/contract refresh, broker feasibility, and finalization are allowed. Broad scanner or unrelated-symbol work is deferred.
- A successful what-if is followed by an immediate final proposal or rejection. Activation uses a lower-latency reasoning profile while retaining the same model identity.
- Stale evidence continues to fail closed. Missing the latency target is recorded; it never authorizes chasing or silently repricing.

## Verification

- Prompt contract tests prove priority-universe, options-preference/fallback, HIVE prior, selection method, and timing targets are visible without creating broker authority.
- Model-contract tests prove research requests carry a phase and that fast activation can only start with exact broker feasibility.
- Loop tests prove broad research cannot resume after activation begins.
- Provider tests prove the same model uses a lower-latency reasoning effort only after host-observed activation.
- Existing PAPER/LIVE, continuity, authority, and full regression suites remain green.

