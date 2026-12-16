from datetime import datetime, timezone


from ibkr_paper_30d.autonomous_state import AutonomousStateBuilder
from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
from ibkr_paper_30d.persistence import Database
from ibkr_paper_30d.physical_canary import (
    PhysicalCanaryCapabilityTarget,
    PhysicalCanaryDirective,
    PhysicalCanaryState as State,
    PhysicalCanaryStore,
)
from ibkr_paper_30d.open_order_management import EXPERIMENT_ORDER_PREFIX
import json


def bind_order(db, ref, contract, action, order_id):
    payload = dict(
        schema="EXPERIMENT_ORDER_REGISTRY_V3",
        lifecycle_event="BROKER_BOUND",
        order_ref=ref,
        execution_client_id=19761,
        client_order_id=order_id,
        perm_id=10000 + order_id,
        ibkr_order_id=order_id,
        contract_id=contract["conId"],
        contract=contract,
        action=action,
        quantity="1",
        account="DU1234567",
    )
    db.execute(
        "INSERT INTO experiment_order_registry(registry_id,order_ref,client_order_id,"
        "perm_id,ibkr_order_id,contract_id,action,quantity,payload_json,payload_sha256,created_at_utc)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (
            ref,
            ref,
            order_id,
            10000 + order_id,
            order_id,
            contract["conId"],
            action,
            "1",
            json.dumps(payload),
            sha256_json(payload),
            "2026-12-16T15:05:00Z",
        ),
    )


def accepted_exit(db, con_id, side):
    cycle = "cycle-" + str(con_id).zfill(12)
    ref = EXPERIMENT_ORDER_PREFIX + "-p-" + cycle[-12:]
    when = "2026-12-16T15:04:00Z"
    db.execute(
        "INSERT INTO trader_input_bundles VALUES(?,?,?,?,?)",
        (cycle, cycle, "{}", sha256_json([cycle, "bundle"]), when),
    )
    db.execute(
        "INSERT INTO trader_invocations VALUES(?,?,?,?,?,?)",
        (cycle, cycle, cycle, "{}", sha256_json([cycle, "invocation"]), when),
    )
    result = dict(
        accepted=True,
        decision="CLOSE_POSITION",
        validation="PASS",
        position_action=dict(contract_id=con_id, capital_sleeve="REGULAR_SLEEVE"),
    )
    db.execute(
        "INSERT INTO trader_results VALUES(?,?,?,?,?,?,?,?)",
        (cycle, cycle, cycle, 1, cycle, json.dumps(result), sha256_json(result), when),
    )
    bind_order(db, ref, {"conId": con_id, "secType": "OPT"}, side, con_id)
    return ref


def execution(ref, con_id, action, order_id):
    return dict(
        orderRef=ref,
        contract={"secType": "OPT", "conId": con_id},
        side=action,
        quantity="1",
        execution_id_hash=sha256_json([ref, con_id]),
        orderId=order_id,
        permId=10000 + order_id,
        clientId=19761,
        account="DU1234567",
    )


def test_sold_vertical_tracks_short_first_then_partial_exit_then_flat(tmp_path):
    with Database.open(tmp_path / "bag.sqlite3") as db:
        store = PhysicalCanaryStore(db)
        d = PhysicalCanaryDirective(
            canary_id="credit",
            approved_head="a" * 40,
            owner_authorization_sha256="b" * 64,
            capital_sleeve=CapitalSleeve.REGULAR_SLEEVE,
            requested_at_utc=datetime(2026, 12, 16, 15, tzinfo=timezone.utc),
            capability_target=PhysicalCanaryCapabilityTarget.BAG_CREDIT_VERTICAL,
        )
        store.request(d)
        ref = EXPERIMENT_ORDER_PREFIX + "-a-000000000001"
        contract = {
            "conId": 28812380,
            "secType": "BAG",
            "comboLegs": [
                dict(conId=101, action="BUY", ratio=1, exchange="SMART"),
                dict(conId=102, action="SELL", ratio=1, exchange="SMART"),
            ],
        }
        bind_order(db, ref, contract, "SELL", 11)
        for state in (State.ENTRY_SELECTED, State.ISSUED_PRE_SEND, State.BROKER_BOUND):
            store.append_transition(
                d.canary_id,
                state,
                capital_sleeve=d.capital_sleeve,
                evidence={"order_ref": ref, "contract": contract},
            )
        builder = object.__new__(AutonomousStateBuilder)
        builder.db = db
        builder._latest_executions = [
            execution(ref, 101, "SELL", 11),
            execution(ref, 102, "BUY", 11),
        ]

        def observe(short, long, *, working=False):
            positions = [
                {"contract_id": c, "quantity": str(n)}
                for c, n in ((101, short), (102, long))
                if n
            ]
            builder._reconcile_physical_canary_lifecycle(
                open_orders=[{"orderRef": ref}] if working else [],
                positions=positions,
                broker_positions=[
                    {"contract": {"conId": p["contract_id"]}, "position": p["quantity"]}
                    for p in positions
                ],
            )
            return store.projection("credit").state

        assert observe(-1, 1) == State.ACTIVE_MANAGEMENT
        assert builder._registered_fill(builder._latest_executions[0])
        assert builder._registered_fill(builder._latest_executions[1])
        assert store.latest_evidence("credit")["managed_leg_id"] == 101
        cover = accepted_exit(db, 101, "BUY")
        builder._latest_executions.append(execution(cover, 101, "BUY", 101))
        assert observe(0, 1) == State.ACTIVE_MANAGEMENT
        assert store.latest_evidence("credit")["managed_leg_id"] == 102
        close = accepted_exit(db, 102, "SELL")
        builder._latest_executions.append(execution(close, 102, "SELL", 102))
        assert observe(0, 0, working=True) == State.ACTIVE_MANAGEMENT
        # A duplicated callback with the same execution identity counts once.
        builder._latest_executions.append(dict(builder._latest_executions[-1]))
        assert observe(0, 0) == State.FLAT_RECONCILED
        ev = store.latest_evidence("credit")
        assert ev["fill_count"] == 4
        assert ev["leg_net_quantities"] == {"101": "0", "102": "0"}
