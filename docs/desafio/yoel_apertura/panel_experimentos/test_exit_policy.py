"""Functional examples; these are not economic backtests."""
import unittest
from exit_policy import m5_exit_triggered, estimate_net_liquidation


class M5PolicyTests(unittest.TestCase):
    def test_control_preserves_loss_and_direction_boundaries(self):
        # Catches weakening the loss threshold or direction condition in control.
        cases = [
            (None, -.01, False), (-.25, -.01, True),
            (-.249999, -.01, False), (-.50, 0., False),
            (-.50, .01, False), (float('nan'), -.01, False),
        ]
        for move, direction, expected in cases:
            with self.subTest(move=move, direction=direction):
                self.assertEqual(m5_exit_triggered(move, direction), expected)

    def test_candidate_removes_direction_only_at_m5(self):
        # Catches accidentally changing M2/M15 or using a continuously active stop.
        cases = [(2, False), (5, True), (6, False), (15, False)]
        for minute, expected in cases:
            self.assertEqual(m5_exit_triggered(-.25, .01, minute, False), expected)
        self.assertFalse(m5_exit_triggered(-.24, -.01, 5, False))
        self.assertFalse(m5_exit_triggered(None, -.01, 5, False))


class NetEstimateTests(unittest.TestCase):
    def estimate(self, **changes):
        p = dict(entry_debit=1003.25, quantity=5, bid=2.30, multiplier=100,
                 depth=2, fee_for_sell=lambda q:max(1., .65*q),
                 slippage_for_sell=lambda q:.01)
        p.update(changes)
        return estimate_net_liquidation(**p)

    def test_frozen_depth_charges_each_hypothetical_block(self):
        # Five contracts at depth two require orders 2,2,1, fees 1.3+1.3+1.
        r = self.estimate()
        self.assertIsNotNone(r, 'net estimator not implemented')
        self.assertEqual(r['status'], 'AVAILABLE_ESTIMATE')
        self.assertEqual(r['estimated_order_count'], 3)
        self.assertAlmostEqual(r['estimated_exit_fees'], 3.6)
        self.assertAlmostEqual(r['estimated_slippage_cash'], 5.)
        self.assertAlmostEqual(r['estimated_remaining_cash'], 1141.4)
        self.assertAlmostEqual(r['estimated_net_profit'], 138.15)

    def test_gross_target_does_not_imply_net_target(self):
        r = self.estimate(entry_debit=402., quantity=2, bid=2.21, depth=2)
        self.assertIsNotNone(r, 'net estimator not implemented')
        self.assertGreaterEqual(2.21/2.-1., .10)
        self.assertAlmostEqual(r['estimated_remaining_cash'], 438.70)
        self.assertLess(r['estimated_net_return'], .10)

    def test_prior_realized_cash_and_remaining_contracts_are_not_double_counted(self):
        r = self.estimate(quantity=2, realized_exit_cash=700.)
        self.assertIsNotNone(r, 'net estimator not implemented')
        self.assertAlmostEqual(r['estimated_remaining_cash'], 456.7)
        self.assertAlmostEqual(r['estimated_total_exit_cash'], 1156.7)
        self.assertAlmostEqual(r['estimated_net_profit'], 153.45)

    def test_multiplier_is_supplied_not_hardcoded(self):
        r = self.estimate(entry_debit=10., quantity=5, multiplier=1)
        self.assertIsNotNone(r, 'net estimator not implemented')
        self.assertAlmostEqual(r['estimated_remaining_cash'], 7.85)

    def test_invalid_and_unknown_inputs_do_not_produce_an_exit_estimate(self):
        cases = [dict(depth=0), dict(depth=1.5), dict(quantity=0),
                 dict(quantity=2.5), dict(entry_debit=0), dict(bid=float('nan')),
                 dict(multiplier=0), dict(fee_for_sell=lambda q:None),
                 dict(fee_for_sell=lambda q:-1), dict(slippage_for_sell=lambda q:3.)]
        for case in cases:
            with self.subTest(case=case):
                r = self.estimate(**case)
                self.assertIsNotNone(r, 'net estimator not implemented')
                self.assertEqual(r['status'], 'UNAVAILABLE')
                self.assertIsNone(r['estimated_net_return'])

    def test_model_exception_is_not_silently_treated_as_zero_cost(self):
        def unavailable(q):
            raise RuntimeError('test provider missing')
        r = self.estimate(fee_for_sell=unavailable)
        self.assertIsNotNone(r, 'net estimator not implemented')
        self.assertEqual(r['status'], 'UNAVAILABLE')
        self.assertIsNone(r['estimated_net_return'])

    def test_arithmetic_overflow_cannot_become_a_profitable_target(self):
        r = self.estimate(bid=1e308)
        self.assertEqual(r['status'], 'UNAVAILABLE')
        self.assertIsNone(r['estimated_net_return'])


if __name__ == '__main__':
    unittest.main()
