"""Functional cases; these tests do not estimate trading profit."""
import copy
from datetime import datetime, timedelta
import unittest

from selection_policy import (
    SCHEMA, ordered_prefix, make_day_record, load_rank_rows, selected_record,
    entry_spread_decision, assert_top1_parity,
)


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 18, 9, 25)
        self.rows = [["AAA", "sid-A", .2], ["BBB", "sid-B", .2]]

    def payload(self):
        record = make_day_record("20261218", self.now, [self.rows, []])
        return {"schema": SCHEMA, "family": "cap", "timezone": "America/New_York",
                "rank_limit": 2, "days": {"20261218": record}}

    def test_sorted_ties_and_unclean_leader_preserve_original_winner(self):
        scored = [(-.2, "BBB"), (-.3, "BAD"), (-.2, "AAA")]
        flags = {"AAA": True, "BBB": True, "BAD": False}
        ids = {n: "sid-" + n for _, n in scored}
        actual = ordered_prefix(scored, ids.keys(), ids, flags.__getitem__, 2)
        self.assertEqual([r[0] for r in actual], ["AAA", "BBB"])
        original = next(n for _, n in sorted(scored) if flags[n])
        self.assertEqual(actual[0][0], original)

    def test_rank_zero_scores_nonfinite_and_duplicates_fail(self):
        for scored in [[(float("nan"), "A")], [(-1, "A"), (-2, "A")], [(1, "A")]]:
            with self.assertRaises(ValueError):
                ordered_prefix(scored, {"A"}, {"A": "sid"}, lambda n: True, 2)

    def test_k1_matches_frozen_legacy(self):
        legacy = {"20261218": [self.rows[0], ["", "", 0]]}
        modern = self.payload()
        assert_top1_parity(modern["days"], legacy)
        old, _ = load_rank_rows(legacy, "20261218", "20261218", 0, 1)
        new, _ = load_rank_rows(modern, "20261218", "20261218", 0, 1)
        self.assertEqual(old, new)
        modern["days"]["20261218"]["families"][0][0][0] = "DIFFERENT"
        with self.assertRaises(ValueError):
            assert_top1_parity(modern["days"], legacy)

    def test_legacy_cannot_supply_second_rank(self):
        with self.assertRaises(ValueError):
            load_rank_rows({"20261218": [self.rows[0], ["", "", 0]]},
                           "20261218", "20261218", 0, 2)

    def test_causal_cutoff_and_actual_decision(self):
        with self.assertRaises(ValueError):
            make_day_record("20261218", self.now + timedelta(minutes=1), [self.rows, []])
        p = self.payload()
        p["days"]["20261218"]["max_input_end"] = "2026-12-18T09:26:00"
        with self.assertRaises(ValueError):
            load_rank_rows(p, "20261218", "20261218", 0, 1)
        with self.assertRaises(ValueError):
            selected_record(self.rows, "AAA", "sid-A", self.now, self.now-timedelta(seconds=1))

    def test_second_rank_is_independent_candidate_not_fallback(self):
        rows, _ = load_rank_rows(self.payload(), "20261218", "20261218", 0, 1)
        selected = rows["20261218"]
        self.assertIsNone(selected_record(selected, "BBB", "sid-B", self.now, self.now))
        rows, _ = load_rank_rows(self.payload(), "20261218", "20261218", 0, 2)
        self.assertEqual(selected_record(rows["20261218"], "BBB", "sid-B", self.now, self.now)[0], "BBB")
        with self.assertRaises(ValueError):
            selected_record(selected, "AAA", "different-sid", self.now, self.now)

    def test_unknown_schema_unsorted_and_wrong_family_rejected(self):
        for kind in ("schema", "order", "family"):
            p = copy.deepcopy(self.payload())
            if kind == "schema": p["schema"] = "v999"
            if kind == "order": p["days"]["20261218"]["families"][0].reverse()
            if kind == "family": p["family"] = "etf"
            with self.assertRaises(ValueError):
                load_rank_rows(p, "20261218", "20261218", 0, 1)


class LiquidityTests(unittest.TestCase):
    def setUp(self): self.now = datetime(2026, 12, 18, 10, 30)

    def quote(self, **changes):
        fields = dict(bid=9., ask=10., quote_time=self.now, decision_time=self.now,
                      is_fill_forward=False, bid_size=2, ask_size=5, limit=.10)
        fields.update(changes)
        return entry_spread_decision(**fields)

    def test_threshold_is_spread_over_ask_and_boundary_inclusive(self):
        self.assertTrue(self.quote()["allowed"])
        self.assertFalse(self.quote(bid=8.99)["allowed"])
        self.assertEqual(self.quote()["spread_pct"], .10)

    def test_disabled_preserves_control_even_if_quote_invalid(self):
        self.assertTrue(self.quote(limit=None, bid=float("nan"), quote_time=None)["allowed"])

    def test_future_stale_ff_zero_depth_crossed_nan_rejected(self):
        changes = [dict(quote_time=self.now+timedelta(minutes=1)),
                   dict(quote_time=self.now-timedelta(minutes=1)),
                   dict(is_fill_forward=True), dict(bid_size=0), dict(ask_size=0),
                   dict(bid=11), dict(bid=float("nan")), dict(ask=float("inf"))]
        for change in changes:
            self.assertFalse(self.quote(**change)["allowed"], change)

    def test_no_zero_negative_or_unbounded_threshold(self):
        for limit in (0, -.1, 1.1, float("nan")):
            with self.assertRaises(ValueError): self.quote(limit=limit)


if __name__ == "__main__": unittest.main()
