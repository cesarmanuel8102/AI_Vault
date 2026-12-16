# Day1 PAPER writer safety controls on Windows

The December 16 regular qualification selected one share of T. The writer blocked before submission with FRESH_SAFETY_CHECK_FAILED:ProgrammingError. The main service owned the SQLite connection used by the bound safety callbacks. Broker reconciliation at 15:11:30 UTC showed zero executions, positions and open orders. The operator closed the unsubmitted directive through its append-only store.

The writer now passes its own database handle to fresh safety and immediate operator checks. Both read the current kill switch and owner authority. Successor authorization verification and watchdog alert persistence also use that handle. The model prompt, strategy, asset selection and PAPER boundary retain their existing configuration.

The regression test_writer_thread_reads_fresh_service_controls_from_its_own_connection exercises the actual AuthoritativeBrokerWriter command queue with an isolated SQLite file and fake gateway. It verifies permission, then commits revocation and a triggered kill switch on the service connection and verifies both checks on the writer. For operational results, consult the protected day1-writer-sqlite-20261216-ops directory on D: and require matching before/after broker executions and a FLAT_RECONCILED receipt per sleeve.

## Writer broker clock

A PAPER read-only probe reproduced a timeout when the writer thread used the persistent research session created on the service thread. The same worker received a valid IBKR UTC timestamp with its own authenticated session. During execution the clock now comes from the exact PAPER session handling that request. A timeout or missing or naive timestamp blocks the operation. The service keeps its existing research clock for service-thread checks. The authoritative writer regression covers both thread ownership and failure handling. Windows evidence for this change is in the protected day1-writer-time-20261216-ops directory on D:.
