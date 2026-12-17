from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import ModuleType, SimpleNamespace
import sys

import pytest

from ibkr_paper_30d.autonomous_research import ResearchRequest, ResearchTool
from ibkr_paper_30d.multi_universe_models import CapitalSleeve
from ibkr_paper_30d.ibkr_research_tools import (
    IBKRResearchToolbox,
    PositionExecutionContractError,
    capability_evidence_from_broker_checks,
    resolve_position_execution_contract,
)
from ibkr_paper_30d.ibkr_readonly import expected_identity_hash


def test_quote_preserves_transport_time_without_fabricating_source_price_time(monkeypatch):
    stamp = datetime(2026, 11, 15, 15, tzinfo=timezone.utc)
    ticker = SimpleNamespace(bid=500, ask=501, last=500.5, close=499, volume=100,
                             impliedVolatility=None, modelGreeks=None, time=stamp,
                             marketDataType=1, marketPrice=lambda: 500.5, rtTime=stamp,
                             tickByTicks=[SimpleNamespace(time=stamp, price=500.5)])
    class QuoteOnlyBroker:
        def reqMktData(self, contract, snapshot):
            return ticker
        def sleep(self, duration):
            pass
        def disconnect(self):
            pass
    subject = IBKRResearchToolbox(expected_account_hash=expected_identity_hash("DU1234567"))
    monkeypatch.setattr(subject, "_connect", lambda: QuoteOnlyBroker())
    monkeypatch.setattr(subject, "_qualify", lambda broker, args: trade().contract)
    result = subject._quote({"symbol": "SPY"})
    assert "quote_time_utc" not in result
    assert result["transport_received_at_utc"] == "2026-11-15T15:00:00Z"
    assert result["source_price_time_status"] == "UNKNOWN"
    assert result["price_time_evidence"] == []
    assert result["market_data_type"] == 1
    assert datetime.fromisoformat(result["captured_at_utc"].replace("Z", "+00:00")).tzinfo is not None


@pytest.mark.parametrize("nested", [True, False])
def test_option_chain_resolves_the_exact_nested_or_flat_underlying(monkeypatch, nested):
    class Broker:
        def qualifyContracts(self, contract):
            assert (contract.symbol, contract.conId, contract.secType) == ("NVDA", 4815747, "STK")
            return [contract]

        def reqSecDefOptParams(self, symbol, exchange, sec_type, con_id):
            assert (symbol, exchange, sec_type, con_id) == ("NVDA", "", "STK", 4815747)
            return [SimpleNamespace(exchange="SMART", underlyingConId=con_id,
                                    tradingClass="NVDA", multiplier="100",
                                    expirations={"20270115"}, strikes={175, 180})]

        def disconnect(self):
            pass

    toolbox = IBKRResearchToolbox(expected_account_hash=expected_identity_hash("DU1234567"))
    monkeypatch.setattr(toolbox, "_connect", Broker)
    underlying = {"symbol": "NVDA", "con_id": 4815747, "sec_type": "STK", "exchange": "SMART", "currency": "USD"}
    request = ResearchRequest(request_id="nvda-chain", tool=ResearchTool.OPTION_CHAIN, purpose="Inspect option chain",
                              arguments={"underlying": underlying} if nested else underlying)
    result = toolbox.execute(request, SimpleNamespace())
    assert result.success is True
    assert result.data["underlying"]["conId"] == 4815747
    assert result.data["chains"][0]["expirations"] == ["20270115"]


@pytest.mark.parametrize("arguments", [
    {"symbol": "MU", "underlying": {"symbol": "NVDA"}},
    {"underlying": "NVDA"},
    {"underlying": {}},
])
def test_option_chain_rejects_missing_or_conflicting_underlying_before_broker(monkeypatch, arguments):
    toolbox = IBKRResearchToolbox(expected_account_hash=expected_identity_hash("DU1234567"))
    monkeypatch.setattr(toolbox, "_connect", lambda: pytest.fail("Malformed underlying must not reach the broker"))
    request = ResearchRequest(request_id="bad-chain", tool=ResearchTool.OPTION_CHAIN, purpose="Reject invalid chain", arguments=arguments)
    result = toolbox.execute(request, SimpleNamespace())
    assert result.success is False and result.error == "ValueError:tool_failed"


def test_market_scanner_honors_priority_filters_and_model_argument_names(monkeypatch):
    class FakeScannerSubscription:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)

    fake_module = ModuleType("ib_insync")
    fake_module.ScannerSubscription = FakeScannerSubscription
    monkeypatch.setitem(sys.modules, "ib_insync", fake_module)

    class FakeScannerIB:
        def __init__(self):
            self.subscription = None
            self.disconnected = False

        def reqScannerData(self, subscription):
            self.subscription = subscription
            return []

        def disconnect(self):
            self.disconnected = True

    broker = FakeScannerIB()
    subject = IBKRResearchToolbox(
        expected_account_hash=expected_identity_hash("DU1234567")
    )
    subject._connect = lambda: broker

    result = subject._market_scanner(
        {
            "instrument": "STK",
            "location_code": "STK.US.MAJOR",
            "scan_code": "MOST_ACTIVE",
            "number_of_rows": 42,
            "price_above": 10,
            "volume_above": 500_000,
            "market_cap_above": 100_000,
            "average_option_volume_above": 1_000,
            "stock_type_filter": "CORP",
        }
    )

    assert result["success"] is True
    assert broker.subscription.numberOfRows == 42
    assert broker.subscription.abovePrice == 10
    assert broker.subscription.aboveVolume == 500_000
    assert broker.subscription.marketCapAbove == 100_000
    assert broker.subscription.averageOptionVolumeAbove == 1_000
    assert broker.subscription.stockTypeFilter == "CORP"
    assert broker.disconnected is True


def trade():
    return SimpleNamespace(
        contract=SimpleNamespace(
            conId=756733,
            symbol="SPY",
            localSymbol="SPY",
            secType="STK",
            exchange="SMART",
            currency="USD",
            lastTradeDateOrContractMonth="",
            strike=0,
            right="",
            multiplier="1",
        ),
        order=SimpleNamespace(
            orderRef="codex-ibkr-paper-30d-a-cycle",
            orderId=41,
            permId=9001,
            clientId=19761,
            account="DU1234567",
            action="BUY",
            orderType="LMT",
            totalQuantity=2,
            lmtPrice=10,
            auxPrice=0,
            tif="DAY",
            outsideRth=False,
        ),
        orderStatus=SimpleNamespace(status="Submitted", filled=0, remaining=2),
    )


class FakeIB:
    def __init__(self):
        self.disconnected = False
        self.req_all_open_orders_calls = 0

    def reqAllOpenOrders(self):
        self.req_all_open_orders_calls += 1
        return [trade()]

    def disconnect(self):
        self.disconnected = True


class FakeExecutionsIB:
    def __init__(self, *, commission: float, currency: str):
        self.disconnected = False
        execution = SimpleNamespace(
            execId="execution-1",
            side="SLD",
            orderRef="codex-ibkr-paper-30d-p-test",
            permId=11,
            orderId=12,
            clientId=19761,
            acctNumber="DU1234567",
            time="2026-10-20T15:01:59Z",
            cumQty=4,
            avgPrice=118.25,
            shares=4,
            price=118.25,
        )
        self.fill = SimpleNamespace(
            execution=execution,
            contract=trade().contract,
            commissionReport=SimpleNamespace(
                execId="execution-1",
                commission=commission,
                currency=currency,
            ),
        )

    def reqExecutions(self, _):
        return [self.fill]

    def disconnect(self):
        self.disconnected = True


@pytest.mark.parametrize(
    "commission,currency,expected",
    ((0.0, "", None), (1.0097558, "USD", "1.0097558")),
)
def test_execution_commission_requires_complete_matching_usd_report(
    commission, currency, expected
):
    subject = IBKRResearchToolbox(
        expected_account_hash=expected_identity_hash("DU1234567")
    )
    broker = FakeExecutionsIB(commission=commission, currency=currency)
    subject._connect = lambda: broker

    result = subject._executions({})

    assert result["executions"][0]["commission"] == expected
    assert broker.disconnected is True


class FakeAccountSummaryIB:
    def __init__(self):
        self.disconnected = False

    def accountValues(self):
        return [
            SimpleNamespace(tag="TotalCashValue", currency="BASE", value="999999"),
            SimpleNamespace(tag="TotalCashValue", currency="USD", value="1000000"),
            SimpleNamespace(tag="TotalCashValue", currency="EUR", value="125.50"),
            SimpleNamespace(
                tag="$LEDGER-CashBalance", currency="USD", value="1000500.31"
            ),
            SimpleNamespace(tag="$LEDGER-CashBalance", currency="EUR", value="125.50"),
            SimpleNamespace(tag="BuyingPower", currency="USD", value="9999999"),
        ]

    def accountSummary(self):
        pytest.fail("cash reconciliation must use connection-synchronized account values")

    def reqCurrentTime(self):
        return datetime(2026, 10, 9, 18, 0, tzinfo=timezone.utc)

    def disconnect(self):
        self.disconnected = True


class FakeHistoricalIB:
    def __init__(self):
        self.requests = []
        self.disconnected = False

    def qualifyContracts(self, contract):
        contract.conId = contract.conId or 479624278
        contract.localSymbol = contract.localSymbol or contract.symbol
        return [contract]

    def reqHistoricalData(self, contract, **kwargs):
        self.requests.append((contract, kwargs))
        if kwargs["whatToShow"] != "AGGTRADES":
            return []
        return [
            SimpleNamespace(
                date="2026-10-11 19:00:00",
                open=84000,
                high=84100,
                low=83900,
                close=84050,
                volume=1.25,
                average=84025,
                barCount=8,
            )
        ]

    def disconnect(self):
        self.disconnected = True


class FakePersistentSessionIB:
    def __init__(self, *, fail_clock: bool = False):
        self.connected = False
        self.disconnected = False
        self.connect_calls = 0
        self.clock_calls = 0
        self.fail_clock = fail_clock
        self.readonly = None

    def connect(self, host, port, *, clientId, timeout, readonly=False):
        self.connect_calls += 1
        self.readonly = readonly
        self.connected = True

    def isConnected(self):
        return self.connected

    def managedAccounts(self):
        return ["DU1234567"]

    def reqCurrentTime(self):
        self.clock_calls += 1
        if self.fail_clock:
            raise TimeoutError("simulated transport timeout")
        return datetime(2026, 10, 15, 18, 0, tzinfo=timezone.utc)

    def reqExecutions(self, execution_filter):
        if not self.readonly:
            raise TimeoutError("execution synchronization did not finish")
        return []

    def disconnect(self):
        self.disconnected = True
        self.connected = False


def test_persistent_research_session_reuses_one_authenticated_connection():
    subject = IBKRResearchToolbox(
        expected_account_hash=expected_identity_hash("DU1234567"),
        persistent_session=True,
    )
    created = []

    def factory():
        session = FakePersistentSessionIB()
        created.append(session)
        return session

    subject._new_ib = factory

    assert subject.broker_server_time_utc() == "2026-10-15T18:00:00Z"
    assert subject.broker_server_time_utc() == "2026-10-15T18:00:00Z"

    assert len(created) == 1
    assert created[0].connect_calls == 1
    assert created[0].clock_calls == 2
    assert created[0].disconnected is False


def test_persistent_research_session_reconnects_after_transport_timeout():
    subject = IBKRResearchToolbox(
        expected_account_hash=expected_identity_hash("DU1234567"),
        persistent_session=True,
    )
    created = []

    def factory():
        session = FakePersistentSessionIB(fail_clock=not created)
        created.append(session)
        return session

    subject._new_ib = factory

    with pytest.raises(TimeoutError, match="simulated transport timeout"):
        subject.broker_server_time_utc()

    assert created[0].disconnected is True
    assert subject.broker_server_time_utc() == "2026-10-15T18:00:00Z"
    assert len(created) == 2
    assert created[1].disconnected is False


def test_research_execution_snapshot_uses_readonly_startup():
    subject = IBKRResearchToolbox(
        expected_account_hash=expected_identity_hash("DU1234567"),
        persistent_session=True,
    )
    subject._new_ib = FakePersistentSessionIB

    assert subject._executions({}) == {"success": True, "executions": []}


def test_explicit_writer_client_bypasses_persistent_research_session():
    subject = IBKRResearchToolbox(
        expected_account_hash=expected_identity_hash("DU1234567"),
        persistent_session=True,
    )
    created = []

    def factory():
        session = FakePersistentSessionIB()
        created.append(session)
        return session

    subject._new_ib = factory

    research = subject._connect()
    research.disconnect()
    writer = subject._connect(client_id=19761)
    writer.disconnect()

    assert len(created) == 2
    assert created[0].disconnected is False
    assert created[1].disconnected is True
    assert created[1].readonly is False


def test_open_orders_are_global_canonical_snapshots():
    subject = IBKRResearchToolbox(expected_account_hash="unused")
    fake = FakeIB()
    subject._connect = lambda: fake

    result = subject._open_orders({})

    value = result["open_orders"][0]
    assert result["success"] is True
    assert value["permId"] == 9001
    assert value["clientId"] == 19761
    assert value["contract"]["conId"] == 756733
    assert len(value["state_sha256"]) == 64
    assert fake.req_all_open_orders_calls == 1
    assert fake.disconnected is True


def test_account_reconciliation_snapshot_reads_raw_usd_cash_without_fx_translation():
    subject = IBKRResearchToolbox(expected_account_hash="a" * 64)
    fake = FakeAccountSummaryIB()
    subject._connect = lambda: fake

    snapshot = subject.account_reconciliation_snapshot()

    assert snapshot["paper_only"] is True
    assert snapshot["account_identity_sha256"] == "a" * 64
    assert snapshot["currency_balances"] == [
        {"currency": "USD", "amount": "1000500.31"},
    ]
    assert snapshot["cash_balance_basis"] == "IBKR_LEDGER_CASH_BALANCE_USD_V1"
    assert len(snapshot["broker_snapshot_sha256"]) == 64
    assert fake.disconnected is True


def test_account_reconciliation_snapshot_resynchronizes_missing_ledger_cash_once():
    subject = IBKRResearchToolbox(expected_account_hash="a" * 64)

    class DelayedLedgerIB(FakeAccountSummaryIB):
        def __init__(self):
            super().__init__()
            self.refresh_calls = []

        def accountValues(self):
            if not self.refresh_calls:
                return [
                    SimpleNamespace(
                        tag="TotalCashValue", currency="USD", value="1000000"
                    )
                ]
            return super().accountValues()

        def managedAccounts(self):
            return ["DU1234567"]

        def reqAccountUpdates(self, account):
            self.refresh_calls.append(account)

    fake = DelayedLedgerIB()
    subject._connect = lambda: fake

    snapshot = subject.account_reconciliation_snapshot()

    assert snapshot["currency_balances"] == [
        {"currency": "USD", "amount": "1000500.31"},
    ]
    assert fake.refresh_calls == ["DU1234567"]
    assert fake.disconnected is True


def test_account_reconciliation_snapshot_reuses_authenticated_broker_time():
    subject = IBKRResearchToolbox(expected_account_hash="a" * 64)
    fake = FakeAccountSummaryIB()
    fake.reqCurrentTime = lambda: pytest.fail(
        "cash reconciliation must not request a second broker clock"
    )
    subject._connect = lambda: fake

    snapshot = subject.account_reconciliation_snapshot(
        observed_at_utc="2026-10-16T04:28:12Z"
    )

    assert snapshot["observed_at_utc"] == "2026-10-16T04:28:12Z"
    assert snapshot["currency_balances"] == [
        {"currency": "USD", "amount": "1000500.31"},
    ]
    assert fake.disconnected is True


def test_account_state_does_not_request_slow_account_summary():
    subject = IBKRResearchToolbox(expected_account_hash="a" * 64)
    fake = FakeAccountSummaryIB()
    subject._connect = lambda: fake

    result = subject._account_state({})

    assert result["success"] is True
    assert result["server_time_utc"] == "2026-10-09T18:00:00Z"
    assert fake.disconnected is True


def test_account_reconciliation_snapshot_requires_raw_usd_cash():
    subject = IBKRResearchToolbox(expected_account_hash="a" * 64)
    fake = FakeAccountSummaryIB()
    fake.accountValues = lambda: [
        SimpleNamespace(tag="TotalCashValue", currency="USD", value="1000000"),
    ]
    subject._connect = lambda: fake

    with pytest.raises(ValueError, match="BROKER_RAW_USD_CASH_BALANCE_REQUIRED"):
        subject.account_reconciliation_snapshot()

    assert fake.disconnected is True


def test_host_clock_query_does_not_request_account_summary():
    subject = IBKRResearchToolbox(expected_account_hash="unused")
    fake = FakeAccountSummaryIB()
    fake.accountSummary = lambda: pytest.fail("clock query must not fetch account balances")
    subject._connect = lambda: fake
    assert subject.broker_server_time_utc() == "2026-10-09T18:00:00Z"
    assert fake.disconnected


def test_contract_builder_accepts_canonical_nested_contract_arguments():
    subject = IBKRResearchToolbox(expected_account_hash="unused")

    contract = subject._contract_from_spec(
        {
            "contract": {
                "conId": 395194484,
                "symbol": "XP",
                "secType": "STK",
                "exchange": "SMART",
                "currency": "USD",
            },
            "wait_seconds": 2,
        }
    )

    assert contract.conId == 395194484
    assert contract.symbol == "XP"
    assert contract.secType == "STK"
    assert contract.exchange == "SMART"
    assert contract.currency == "USD"


def test_contract_builder_accepts_model_security_type_alias():
    subject = IBKRResearchToolbox(expected_account_hash="unused")

    contract = subject._contract_from_spec(
        {
            "symbol": "BTC",
            "security_type": "CRYPTO",
            "exchange": "PAXOS",
            "currency": "USD",
        }
    )

    assert contract.symbol == "BTC"
    assert contract.secType == "CRYPTO"
    assert contract.exchange == "PAXOS"
    assert contract.currency == "USD"


@pytest.mark.parametrize("key", ["conId", "con_id", "contract_id"])
def test_contract_id_only_does_not_invent_stock_routing(key):
    contract = IBKRResearchToolbox._contract_from_spec({key: 495759171})
    assert contract.conId == 495759171
    assert contract.secType == ""
    assert contract.exchange == ""
    assert contract.currency == ""


def test_contract_id_preserves_explicit_crypto_routing():
    contract = IBKRResearchToolbox._contract_from_spec(
        {"contract_id": 495759171, "sec_type": "CRYPTO", "exchange": "PAXOS", "currency": "USD"}
    )
    assert (contract.secType, contract.exchange, contract.currency) == ("CRYPTO", "PAXOS", "USD")


def test_contract_builder_rejects_conflicting_nested_and_flat_identity():
    subject = IBKRResearchToolbox(expected_account_hash="unused")

    with pytest.raises(ValueError, match="CONTRACT_ARGUMENT_IDENTITY_CONFLICT"):
        subject._contract_from_spec(
            {
                "symbol": "SPY",
                "contract": {
                    "conId": 395194484,
                    "symbol": "XP",
                    "secType": "STK",
                },
            }
        )


def test_contract_builder_rejects_conflicting_aliases_within_one_level():
    subject = IBKRResearchToolbox(expected_account_hash="unused")

    with pytest.raises(ValueError, match="CONTRACT_ARGUMENT_IDENTITY_CONFLICT"):
        subject._contract_from_spec(
            {
                "conId": 111,
                "contract_id": 222,
                "contract": {
                    "conId": 111,
                    "symbol": "XP",
                    "secType": "STK",
                },
            }
        )


def test_crypto_historical_trades_is_normalized_to_aggregate_trades():
    subject = IBKRResearchToolbox(expected_account_hash="unused")
    fake = FakeHistoricalIB()
    subject._connect = lambda: fake

    result = subject._historical_bars(
        {
            "symbol": "BTC",
            "security_type": "CRYPTO",
            "exchange": "PAXOS",
            "currency": "USD",
            "duration": "1 D",
            "bar_size": "5 mins",
            "what_to_show": "TRADES",
            "use_rth": False,
        }
    )

    assert result["success"] is True
    assert result["whatToShow"] == "AGGTRADES"
    assert len(result["bars"]) == 1
    assert [item[1]["whatToShow"] for item in fake.requests] == ["AGGTRADES"]
    assert fake.disconnected is True


def test_empty_historical_response_is_explicitly_unavailable():
    subject = IBKRResearchToolbox(expected_account_hash="unused")
    fake = FakeHistoricalIB()
    fake.reqHistoricalData = lambda contract, **kwargs: []
    subject._connect = lambda: fake

    result = subject._historical_bars(
        {
            "symbol": "MES",
            "security_type": "FUT",
            "exchange": "CME",
            "currency": "USD",
            "expiry": "202612",
            "what_to_show": "TRADES",
        }
    )

    assert result["success"] is False
    assert result["error"] == "HISTORICAL_BARS_EMPTY"
    assert result["error_code"] == "HISTORICAL_BARS_EMPTY"
    assert result["bars"] == []
    assert fake.disconnected is True


def test_position_execution_contract_fails_closed_when_qualification_is_absent():
    contract = SimpleNamespace(
        conId=7884,
        symbol="HAE",
        secType="STK",
        exchange="NYSE",
        primaryExchange="",
    )
    broker = SimpleNamespace(qualifyContracts=lambda resolved: [])

    with pytest.raises(
        PositionExecutionContractError,
        match="POSITION_ACTION_CONTRACT_QUALIFICATION_NOT_FOUND",
    ):
        resolve_position_execution_contract(broker, contract)


def test_position_execution_contract_fails_closed_on_identity_change():
    contract = SimpleNamespace(
        conId=7884,
        symbol="HAE",
        secType="STK",
        exchange="NYSE",
        primaryExchange="",
    )

    def qualify(resolved):
        resolved.conId = 9999
        return [resolved]

    broker = SimpleNamespace(qualifyContracts=qualify)

    with pytest.raises(
        PositionExecutionContractError,
        match="POSITION_ACTION_CONTRACT_IDENTITY_MISMATCH",
    ):
        resolve_position_execution_contract(broker, contract)


def test_position_execution_contract_qualifies_crypto_when_venue_is_omitted():
    contract = SimpleNamespace(
        conId=766137558,
        symbol="SOL",
        localSymbol="SOL.USD",
        secType="CRYPTO",
        exchange="",
        primaryExchange="",
        currency="USD",
    )
    observed = {}
    resolved = SimpleNamespace(
        conId=766137558,
        symbol="SOL",
        localSymbol="SOL.USD",
        secType="CRYPTO",
        exchange="PAXOS",
        primaryExchange="",
        currency="USD",
    )

    def qualify(probe):
        observed.update(vars(probe))
        return [resolved]

    actual = resolve_position_execution_contract(
        SimpleNamespace(qualifyContracts=qualify), contract
    )

    assert observed["conId"] == 766137558
    assert not observed.get("symbol")
    assert not observed.get("secType")
    assert not observed.get("exchange")
    assert actual is resolved


def test_toolbox_normalizes_connection_subclass_error_category(monkeypatch):
    subject = IBKRResearchToolbox(expected_account_hash="unused")
    monkeypatch.setattr(
        subject,
        "_positions",
        lambda _args: (_ for _ in ()).throw(ConnectionRefusedError("offline")),
    )
    request = ResearchRequest(
        request_id="connection-category",
        tool=ResearchTool.POSITIONS,
        arguments={},
        purpose="classify broker transport failure",
    )

    result = subject.execute(request, SimpleNamespace())

    assert result.success is False
    assert result.error == "ConnectionError:tool_failed"


def test_broker_checks_remain_descriptive_until_every_execution_fact_is_proven():
    now = datetime(2026, 10, 9, 18, 0, tzinfo=timezone.utc)
    evidence = capability_evidence_from_broker_checks(
        candidate={"symbol": "MODEL_CHOSEN", "secType": "FUT"},
        paper_account_sha256="a" * 64,
        contract_qualified=True,
        permissions_verified=True,
        market_data_verified=True,
        order_semantics_verified=True,
        quantity_semantics_verified=True,
        bounded_economics_verified=False,
        paper_limitations=("PAPER_SIMULATION_ONLY",),
        observed_at_utc=now,
        expires_at_utc=now + timedelta(hours=1),
    )
    assert evidence.research_visible is True
    assert evidence.execution_ready is False


def test_v4_equity_selection_is_bound_to_the_declared_sleeve():
    subject = IBKRResearchToolbox(expected_account_hash="unused")
    bundle = SimpleNamespace(
        multi_sleeve_v4_active=True,
        experiment_subledger_snapshot={"equity": "9999.00"},
        multi_sleeve_portfolio={
            "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
            "sleeves": {
                "regular": {"equity_usd": "475.00"},
                "extended": {"equity_usd": "321.50"},
            },
        },
    )

    assert subject._capital_equity(bundle, CapitalSleeve.REGULAR_SLEEVE) == Decimal(
        "475.00"
    )
    assert subject._capital_equity(bundle, CapitalSleeve.EXTENDED_SLEEVE) == Decimal(
        "321.50"
    )


def test_v4_equity_selection_fails_closed_without_a_sleeve_binding():
    subject = IBKRResearchToolbox(expected_account_hash="unused")
    bundle = SimpleNamespace(
        multi_sleeve_v4_active=True,
        experiment_subledger_snapshot={"equity": "9999.00"},
        multi_sleeve_portfolio={
            "schema": "MULTI_SLEEVE_PORTFOLIO_V4",
            "sleeves": {
                "regular": {"equity_usd": "475.00"},
                "extended": {"equity_usd": "321.50"},
            },
        },
    )

    with pytest.raises(ValueError, match="V4_SLEEVE_BINDING_REQUIRED"):
        subject._capital_equity(bundle, None)

@pytest.mark.parametrize("other_order", [False, True])
def test_execution_fee_from_session_cache_requires_same_fill(other_order):
    from copy import deepcopy
    broker = FakeExecutionsIB(commission=0, currency="")
    cached = deepcopy(broker.fill)
    if other_order:
        cached.execution.orderId += 1
    cached.commissionReport.currency = "USD"
    cached.commissionReport.commission = 0.6051
    broker.fills = lambda: [cached]
    subject = IBKRResearchToolbox(expected_account_hash=expected_identity_hash("DU1234567"))
    subject._connect = lambda: broker
    result = subject._executions({})
    assert result["executions"][0]["commission"] == (None if other_order else "0.6051")
