"""Offline tests; synthetic boundary data are not trading or market evidence."""
import json
import math
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace as NS

try:
    import capture_ibkr as collector
except ImportError:
    collector = None


class FakeIB:
    def __init__(self, fail_quotes=False):
        self.client = NS(serverVersion=lambda: 176)
        self.connected = self.disconnected = False
        self.cancelled = []
        self.fail_quotes = fail_quotes

    def connect(self, host, port, **kwargs):
        if kwargs.get("readonly") is not True:
            raise AssertionError("Collector must request readonly connection")
        self.connected = True

    def qualifyContracts(self, contract):
        contract.conId = 320227571
        return [contract]

    def reqHistoricalData(self, contract, **kwargs):
        return [NS(date=datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc),
                   open=100, high=101, low=99, close=100.5, volume=100, average=100, barCount=4)]

    def reqMarketDataType(self, kind):
        pass

    def reqMktData(self, contract):
        if self.fail_quotes:
            raise RuntimeError("synthetic quote failure")
        return NS(contract=contract, bid=1.0, ask=1.1, bidSize=10, askSize=11,
                  time=datetime(2026, 12, 21, 15, tzinfo=timezone.utc), marketDataType=1)

    def sleep(self, seconds):
        pass

    def cancelMktData(self, contract):
        self.cancelled.append(contract)

    def disconnect(self):
        self.disconnected = True


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(collector, "Missing bounded IBKR collector")

    def config(self, root):
        return {"symbols": ["QQQ"], "host": "127.0.0.1", "port": 4002,
                "client_id": 19863, "warmup": False, "quote_seconds": 1,
                "max_seconds": 120, "market_data_type": 1, "output": Path(root) / "capture",
                "contracts": [{"secType": "OPT", "symbol": "QQQ", "exchange": "SMART",
                               "currency": "USD", "lastTradeDateOrContractMonth": "20261221",
                               "strike": 675, "right": "C"}]}

    def test_nan_and_infinite_values_become_json_null(self):
        self.assertEqual(collector.clean({"bid": math.nan, "ask": math.inf, "size": 0}),
                         {"bid": None, "ask": None, "size": 0})
        self.assertEqual(collector.clean({"volume": Decimal("NaN"), "size": Decimal("100")}),
                         {"volume": None, "size": 100})

    def test_duplicate_bars_are_flagged_and_preserved(self):
        bar = NS(date=datetime(2026, 12, 21, 15, tzinfo=timezone.utc),
                 open=100, high=101, low=99, close=100, volume=math.nan, average=100, barCount=1)
        rows, issues = collector.normalize_bars([bar, bar], "QQQ", "1 min", "now")
        self.assertEqual(len(rows), 2)
        self.assertIn("duplicate_timestamp", issues)
        self.assertEqual(rows[0]["timestamp_utc"], "2026-12-21T15:00:00+00:00")
        self.assertIsNone(rows[0]["volume"])
        self.assertEqual(rows[-1]["forming_status"], "UNKNOWN")

    def test_naive_bar_timestamp_is_not_assigned_a_timezone(self):
        bar = NS(date=datetime(2026, 12, 21, 15), open=1, high=1, low=1, close=1,
                 volume=1, average=1, barCount=1)
        rows, issues = collector.normalize_bars([bar], "QQQ", "1 min", "now")
        self.assertIsNone(rows[0]["timestamp_utc"])
        self.assertIn("timestamp_without_timezone", issues)

    def test_quote_time_does_not_become_exchange_freshness(self):
        quote = collector.normalize_quote(NS(bid=1, ask=1.1, bidSize=2, askSize=3,
            marketDataType=3, time=datetime(2026, 12, 21, 15, tzinfo=timezone.utc)),
            {"symbol": "QQQ"}, "2026-12-21T15:00:05+00:00")
        self.assertEqual(quote["market_data_type_observed"], 3)
        self.assertEqual(quote["exchange_freshness"], "UNKNOWN")
        self.assertIsNone(quote["exchange_timestamp"])
        self.assertNotEqual(quote["ticker_time_raw"], quote["received_at_utc"])

    def test_resource_limits_and_contract_duplicates_are_rejected(self):
        for update in ({"symbols": ["QQQ"] * 7}, {"quote_seconds": 61},
                       {"max_seconds": 1801}, {"port": 0}, {"client_id": -1}):
            with self.subTest(update=update), tempfile.TemporaryDirectory() as root:
                config = self.config(root)
                config.update(update)
                with self.assertRaises(ValueError):
                    collector.validate_config(config)
        with tempfile.TemporaryDirectory() as root:
            config = self.config(root)
            config["contracts"] *= 2
            with self.assertRaisesRegex(ValueError, "duplicate"):
                collector.validate_config(config)

    def test_capture_writes_manifest_and_always_cleans_up_on_quote_error(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeIB(fail_quotes=True)
            config = self.config(root)
            result = collector.capture(config, factory=lambda: (fake, lambda **kw: NS(**kw)))
            self.assertEqual(result["status"], "PARTIAL")
            self.assertTrue(fake.disconnected)
            self.assertEqual(len(fake.cancelled), 1)
            self.assertEqual(result["historical_rows"], 1)
            self.assertEqual(result["quote_snapshots"], 0)
            manifest = json.loads((config["output"] / "manifest.json").read_text())
            self.assertTrue(manifest["errors"])
            self.assertTrue(manifest["files_sha256"])

    def test_existing_output_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as root:
            config = self.config(root)
            config["output"].mkdir()
            sentinel = config["output"] / "preserve.txt"
            sentinel.write_text("keep")
            fake = FakeIB()
            with self.assertRaises(FileExistsError):
                collector.capture(config, factory=lambda: (fake, lambda **kw: NS(**kw)))
            self.assertEqual(sentinel.read_text(), "keep")
            self.assertFalse(fake.connected)

    def test_successful_synthetic_capture_does_not_claim_final_bars(self):
        with tempfile.TemporaryDirectory() as root:
            fake = FakeIB()
            config = self.config(root)
            result = collector.capture(config, factory=lambda: (fake, lambda **kw: NS(**kw)))
            self.assertEqual(result["status"], "CAPTURED")
            self.assertEqual(result["quote_snapshots"], 1)
            self.assertTrue(fake.disconnected)
            self.assertEqual(result["bar_finality"], "UNKNOWN")

    def test_ib_error_event_marks_partial_capture(self):
        class Event:
            def __iadd__(self, callback):
                self.callback = callback
                return self
        with tempfile.TemporaryDirectory() as root:
            fake = FakeIB()
            fake.errorEvent = Event()
            fake.reqMarketDataType = lambda kind: fake.errorEvent.callback(17, 354, "synthetic permission error")
            result = collector.capture(self.config(root), factory=lambda: (fake, lambda **kw: NS(**kw)))
            self.assertEqual(result["status"], "PARTIAL")
            self.assertEqual(result["ib_events"][0]["code"], 354)
            self.assertTrue(fake.disconnected)


if __name__ == "__main__":
    unittest.main()
