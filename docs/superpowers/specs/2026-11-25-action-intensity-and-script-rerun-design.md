# Action Intensity and Research-Script Rerun Design

## Goal

Remove a proven research-loop failure and increase the autonomous trader's urgency to convert positive after-cost expectancy into controlled PAPER proposals, while preserving strategy freedom and every existing safety boundary.

## Proven defect

`tools/liquid_etf_intraday_analog_v2.py` completed successfully when invoked with three explicit non-file arguments followed by three `input_request_ids`. A later rerun supplied `arguments: []`; the host correctly appended the three input-file paths, so the script interpreted the second path as its cutoff time and failed. Subsequent cycles repeatedly reread the script instead of reliably reusing the successful argument contract.

The sandbox transport is correct. The model-facing contract is insufficiently explicit about stateless reruns and the failure response does not expose the exact explicit arguments and appended input IDs needed for repair.

## Design

1. Extend only the existing `RUN_RESEARCH_SCRIPT` manifest and failure diagnostic:
   - state that every invocation is stateless;
   - require every rerun to repeat all explicit non-file arguments;
   - clarify that `input_request_ids` append files and never replace explicit arguments;
   - return the exact explicit arguments and input IDs on script failure.
2. Extend only the existing autonomous mandate text:
   - treat incomplete certainty as a sizing consideration, not an automatic reason for zero exposure;
   - prefer a controlled proposal when current evidence supports positive after-cost expectancy and maximum loss, liquidity, exit, and broker feasibility are acceptable;
   - preserve `NO_TRADE` when no executable alternative has positive expectancy or uncertainty dominates the sized payoff;
   - define intensity as faster evidence-to-action conversion, never as manufactured activity, weaker evidence, larger loss, or bypassed controls.

## Non-goals

- No strategy, symbol, asset-class, trade-count, or exposure quota.
- No forced trade or host-selected candidate.
- No change to PAPER/LIVE isolation, writer authority, reconciliation, kill switch, sizing limits, broker feasibility, or idempotency.
- No new service, database, schema, or scheduler component.

## Verification

- Prompt regression tests pin controlled action under uncertainty and retain no-forced-trade guarantees.
- Toolbox tests pin stateless rerun guidance and failure diagnostics.
- Focused suites and the complete Day1 test suite must pass before deployment.
