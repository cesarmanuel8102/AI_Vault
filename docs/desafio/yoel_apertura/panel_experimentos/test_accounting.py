"""Tests of cash accounting, exercise preservation, and conditional cost sensitivity."""
import copy
import csv
import json
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

try:
    import accounting
except ImportError:
    accounting = None

SOURCE = Path(__file__).resolve().parents[1] / "ampliacion_en_curso"


def load_rows(name):
    with (SOURCE / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(accounting, "Missing mixed-asset accounting implementation")

    def sample(self, **updates):
        row = dict(cartera="test", contrato="QQQ option", orden="1",
                   hora_et="2026-12-21T10:31:00-05:00", bid_envio="1.00",
                   ask_envio="1.10", motivo="ENTRY", cantidad="2",
                   precio="1.11", comision="1.30", multiplicador="100",
                   opcion_origen="QQQ option")
        row.update(updates)
        return row

    def test_option_cash_and_quote_attribution(self):
        # Regresses double-counted fees, multiplier errors, and spread sign errors.
        fill = accounting.fill_attribution(self.sample())
        self.assertEqual(fill["gross_cashflow"], D("-222"))
        self.assertEqual(fill["net_cashflow"], D("-223.30"))
        self.assertEqual(fill["midpoint_cashflow"], D("-210"))
        self.assertEqual(fill["spread_cost"], D("10"))
        self.assertEqual(fill["additional_execution_cost"], D("2"))

    def test_stock_liquidation_uses_one_not_one_hundred(self):
        fill = accounting.fill_attribution(self.sample(contrato="QQQ", cantidad="-100",
            multiplicador="1", bid_envio="102", ask_envio="102.20", precio="102",
            comision="1", motivo="SETTLEMENT"))
        self.assertEqual(fill["net_cashflow"], D("10199"))
        self.assertEqual(fill["spread_cost"], D("10"))
        self.assertEqual(fill["additional_execution_cost"], D("0"))

    def test_exercise_delivery_preserves_flow_without_invented_quotes(self):
        fill = accounting.fill_attribution(self.sample(contrato="QQQ", cantidad="100",
            multiplicador="1", bid_envio="", ask_envio="", precio="100",
            comision="0", motivo="ENTREGA_ACCIONES"))
        self.assertEqual(fill["gross_cashflow"], D("-10000"))
        self.assertIsNone(fill["spread_cost"])
        self.assertIsNone(fill["additional_execution_cost"])
        self.assertIsNone(fill["midpoint_cashflow"])
        self.assertEqual(accounting.stressed_cashflow(fill, D("1.50")), D("-10000"))

    def test_missing_quote_on_market_fill_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "quote"):
            accounting.fill_attribution(self.sample(bid_envio="", ask_envio=""))

    def test_crossed_quote_and_wrong_multiplier_are_rejected(self):
        for changes in ({"bid_envio": "1.20"}, {"multiplicador": "1"},
                        {"precio": "NaN"}, {"cantidad": "0"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                accounting.fill_attribution(self.sample(**changes))

    def test_stress_is_cash_overlay_with_fees_and_fill_preserved(self):
        fill = accounting.fill_attribution(self.sample())
        self.assertEqual(accounting.stressed_cashflow(fill, D("0.75")), D("-220.80"))
        self.assertEqual(accounting.stressed_cashflow(fill, D("1")), D("-223.30"))
        self.assertEqual(accounting.stressed_cashflow(fill, D("1.50")), D("-228.30"))
        self.assertEqual(fill["price"], D("1.11"))
        self.assertEqual(fill["fee"], D("1.30"))
        with self.assertRaises(ValueError):
            accounting.stressed_cashflow(fill, D("-1"))

    def test_published_eight_portfolios_and_all_exercise_flows_reconcile(self):
        result = accounting.reconcile(SOURCE)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["source_commit"], "8bd3474df8bedb62048de0ca12ddc55a54c5e508")
        self.assertEqual(result["counts"], dict(portfolios=8, operations=164, fills=400,
            quoted_fills=392, unquoted_events=8, option_events=392, stock_events=8))
        portfolio = next(x for x in result["portfolios"]
                         if x["name"] == "baseamplia-cap-20260101-20261218")
        self.assertEqual(portfolio["known_spread_cost"], D("94430.50"))
        self.assertEqual(portfolio["midpoint_plus_frozen_events"], D("1127.50"))
        self.assertEqual(portfolio["additional_execution_cost"], D("3736.92"))
        self.assertEqual(portfolio["actual_fees"], D("1894.10"))
        self.assertEqual(portfolio["actual_net"], D("-98934.02"))
        self.assertEqual(portfolio["entry_spread_above_10pct"], 127)
        self.assertEqual(portfolio["unquoted_event_gross_cashflow"], D("79900"))
        self.assertEqual(portfolio["unknown_quote_event_count"], 7)
        self.assertEqual(len(result["operations"]), 164)

    def raw(self):
        return (load_rows("comparacion.csv"), load_rows("operaciones.csv"),
                load_rows("fills_qc.csv"),
                json.loads((SOURCE / "corridas_nativas.json").read_text(encoding="utf-8-sig")))

    def test_missing_stock_cover_is_rejected_even_when_option_closed(self):
        comparisons, operations, fills, runs = self.raw()
        fills = [f for f in fills if not (f["contrato"] == "DXCM" and f["motivo"] == "SETTLEMENT")]
        with self.assertRaisesRegex(ValueError, "inventory"):
            accounting.reconcile_rows(comparisons, operations, fills, runs)

    def test_duplicate_execution_is_rejected(self):
        comparisons, operations, fills, runs = self.raw()
        fills.append(copy.deepcopy(fills[0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            accounting.reconcile_rows(comparisons, operations, fills, runs)

    def test_operation_mismatch_cannot_hide_inside_matching_portfolio_total(self):
        comparisons, operations, fills, runs = self.raw()
        # Two opposite corruptions leave portfolio sums and gross-fee identities intact.
        for index, delta in ((0, D("1")), (1, D("-1"))):
            for key in ("bruto", "neto"):
                operations[index][key] = str(D(operations[index][key]) + delta)
        with self.assertRaisesRegex(ValueError, "operation"):
            accounting.reconcile_rows(comparisons, operations, fills, runs)

    def test_modified_input_does_not_retain_remote_commit_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in accounting.SOURCE_HASHES:
                (root / name).write_bytes((SOURCE / name).read_bytes())
            path = root / "comparacion.csv"
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
            result = accounting.reconcile(root)
            self.assertIsNone(result["source_commit"])
            self.assertFalse(result["source_bytes_match_pinned_commit"])


if __name__ == "__main__":
    unittest.main()
