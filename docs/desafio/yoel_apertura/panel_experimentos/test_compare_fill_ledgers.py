import csv
import shutil
import tempfile
import unittest
from pathlib import Path

try:
    import compare_fill_ledgers as parity
except ImportError:
    parity = None

SOURCE = Path(__file__).resolve().parents[1] / "ampliacion_en_curso" / "fills_qc.csv"
FIELDS = "cartera,contrato,orden,hora_et,bid_envio,ask_envio,motivo,cantidad,precio,comision,multiplicador,opcion_origen".split(",")


class FillParityTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(parity, "Missing strict canonical ledger comparator")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def rows(self):
        entry = dict(zip(FIELDS, ["test", "QQQ OPT", "1", "2026-12-21T10:31:00-05:00",
            "1.00", "1.10", "ENTRY", "1", "1.11", "0.65", "100", "QQQ OPT"]))
        close = {**entry, "orden": "2", "hora_et": "2026-12-21T10:40:00-05:00",
                 "motivo": "TARGET", "cantidad": "-1", "precio": "1.20",
                 "bid_envio": "1.20", "ask_envio": "1.30"}
        return [entry, close]

    def write(self, name, rows):
        path = self.root / name
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def compare(self, left, right, **kwargs):
        return parity.compare_ledgers(self.write("base.csv", left), "test",
                                      self.write("replica.csv", right), "test", **kwargs)

    def test_actual_copy_is_self_check_not_new_qc_replication(self):
        replica = self.root / "copy.csv"
        shutil.copyfile(SOURCE, replica)
        portfolio = "baseamplia-cap-20260101-20261218"
        result = parity.compare_ledgers(SOURCE, portfolio, replica, portfolio,
                                        expected_count=338, expected_entries=143)
        self.assertTrue(result["matches"])
        self.assertEqual(result["status"], "SELF_CHECK")
        self.assertFalse(result["economic_replication_verified"])

    def test_compensating_fee_drift_fails_despite_unchanged_total(self):
        left, right = self.rows(), self.rows()
        right[0]["comision"], right[1]["comision"] = "0.75", "0.55"
        result = self.compare(left, right)
        self.assertFalse(result["matches"])
        self.assertFalse(result["event_multiset_equal"])

    def test_equivalent_timezone_and_different_order_ids_match(self):
        left, right = self.rows(), self.rows()
        for row, timestamp in zip(right, ("2026-12-21T15:31:00Z", "2026-12-21T15:40:00+00:00")):
            row["hora_et"], row["orden"] = timestamp, "replica-" + row["orden"]
        result = self.compare(left, right)
        self.assertTrue(result["matches"])
        self.assertEqual(result["status"], "EVENTS_MATCH_ORIGIN_UNVERIFIED")
        self.assertNotEqual(result["baseline"]["order_ids"], result["replica"]["order_ids"])

    def test_missing_physical_delivery_fails(self):
        left = self.rows()
        delivery = {**left[0], "contrato": "QQQ", "orden": "3", "multiplicador": "1",
                    "motivo": "ENTREGA_ACCIONES", "cantidad": "100", "precio": "100",
                    "bid_envio": "", "ask_envio": "", "comision": "0"}
        result = self.compare(left + [delivery], left)
        self.assertFalse(result["matches"])
        self.assertEqual(result["baseline"]["rows"], 3)
        self.assertEqual(result["replica"]["rows"], 2)

    def test_duplicate_multiplicity_and_equal_time_sequence_are_preserved(self):
        rows = self.rows()
        self.assertFalse(self.compare(rows + [rows[0]], rows)["matches"])
        rows[1]["hora_et"] = rows[0]["hora_et"]
        result = self.compare(rows, list(reversed(rows)))
        self.assertTrue(result["event_multiset_equal"])
        self.assertFalse(result["sequence_per_contract_equal"])
        self.assertFalse(result["matches"])

    def test_invalid_numeric_missing_fields_naive_time_and_empty_are_rejected(self):
        for changes in ({"comision": "NaN"}, {"comision": ""}, {"multiplicador": ""},
                        {"multiplicador": "1"}, {"hora_et": "2026-12-21T15:31:00"}):
            with self.subTest(changes=changes):
                rows = self.rows()
                rows[0].update(changes)
                with self.assertRaises(ValueError):
                    self.compare(rows, self.rows())
        with self.assertRaises(ValueError):
            self.compare([], [], expected_entries=143)


if __name__ == "__main__":
    unittest.main()
