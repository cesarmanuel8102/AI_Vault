"""Exercise the generated algorithms at a simulated LEAN boundary.

No LEAN backtest, market data precision or economic performance is claimed.
"""
import ast
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest

from build_exit_variants import build, transform_source, SOURCE_DIR
from exit_policy import estimate_net_liquidation, m5_exit_triggered


class Symbol(str):
    @property
    def value(self):
        return str(self)


def extract_methods(code, core_code):
    """Compile actual algorithm methods without loading the unavailable engine."""
    original = next(n for n in ast.parse(code).body if isinstance(n, ast.ClassDef))
    needed = {'_early_exit', '_manage_positions', '_panel_target_reached', '_close'}
    cls = ast.ClassDef(name='TestAlgorithm', bases=[], keywords=[],
                      body=[n for n in original.body if isinstance(n, ast.FunctionDef) and n.name in needed],
                      decorator_list=[])
    module = ast.fix_missing_locations(ast.Module(body=[cls], type_ignores=[]))
    env = dict(json=json, m5_exit_triggered=m5_exit_triggered,
               estimate_net_liquidation=estimate_net_liquidation,
               MarketOrder=lambda symbol,quantity,time:NS(symbol=symbol,quantity=quantity),
               OrderFeeParameters=lambda security,order:NS(security=security,order=order),
               OrderStatus=NS(FILLED='filled'), timedelta=timedelta)
    exec(compile(core_code, '<original zero_dte_core>', 'exec'), env)
    exec(compile(module, '<generated algorithm methods>', 'exec'), env)
    return env['TestAlgorithm']


class VariantBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = build(self.root)

    def load_algorithms(self):
        candidate = self.root/'common'/'main.py'
        self.assertTrue(candidate.is_file(), 'generated algorithm not implemented')
        core=(self.root/'common'/'zero_dte_core.py').read_text()
        return extract_methods((SOURCE_DIR/'main.py').read_text(),core), extract_methods(candidate.read_text(),core)

    def test_mutated_baseline_is_rejected_before_generation(self):
        with self.assertRaises(ValueError):
            transform_source((SOURCE_DIR/'main.py').read_bytes()+b'\n# unregistered change\n')

    def test_artifacts_include_exact_original_and_compile_independently(self):
        self.assertTrue((self.root/'original'/'main.py').is_file(), 'baseline copy missing')
        self.assertEqual((self.root/'original'/'main.py').read_bytes(), (SOURCE_DIR/'main.py').read_bytes())
        for package in ('original', 'common'):
            for name in ('main.py', 'first_rebound_core.py', 'zero_dte_core.py'):
                p = self.root/package/name
                self.assertTrue(p.is_file(), name)
                compile(p.read_bytes(), str(p), 'exec')

    def test_each_candidate_changes_exactly_one_parameter(self):
        self.assertIn('runs', self.manifest, 'experiment matrix missing')
        runs = {r['experiment_id']:r for r in self.manifest['runs']}
        control = runs['EXIT-CTRL']['parameters']
        for name, key in [('PER-01','m5_requires_underlying_adverse'), ('CAP-01','tp_basis')]:
            actual = {k for k in control if control[k] != runs[name]['parameters'][k]}
            self.assertEqual(actual, {key})
        self.assertEqual(control['target_delta'], '0.70')
        self.assertEqual(control['take_profit'], '0.10')
        self.assertEqual(control['allocation'], '0.1')
        self.assertEqual(control['failure_min_pnl'], '-0.40')

    def ready(self, cls, bid=2., minute=5, underlying=99., policy='gross_bid', adverse=True):
        a = cls()
        a.time = datetime(2026,12,21,10,35)
        a.utc_time = a.time.replace(tzinfo=timezone.utc)
        a.tp_basis = policy
        a.m5_requires_underlying_adverse = adverse
        p = dict(contract=Symbol('OPT'), underlying='QQQ', closing=False, quantity=5,
                 entry_time=a.time-timedelta(minutes=minute), entry_date=a.time.date(),
                 entry_price=2., underlying_entry=100., direction=1,
                 failure_checked=False, entry_cash_debit=1003.25, realized_exit_cash=0.)
        a.positions={'QQQ':p}
        option = NS(bid_price=bid, symbol_properties=NS(contract_multiplier=100),
                    fee_model=NS(get_order_fee=lambda p:NS(value=NS(amount=max(1.,.65*abs(p.order.quantity)),currency='USD'))),
                    slippage_model=NS(get_slippage_approximation=lambda sec,order:.01))
        a.securities={'OPT':option, 'QQQ':NS(price=underlying)}
        a.take_profit=.10
        a.failure_minutes=15
        a.failure_min_pnl=-.4
        a.failure_underlying_adverse=True
        a.early_minutes=(5,)
        a.max_hold_minutes=0
        a.logs=[]
        a.log=a.logs.append
        a._trace_position=lambda *args:None
        a._depth=lambda symbol:(NS(bid=NS(close=bid)), 2)
        a.actions=[]
        a._close=lambda ticker,reason:a.actions.append((ticker,reason))
        return a

    def test_instrumented_control_matches_original_decisions(self):
        original, instrumented=self.load_algorithms()
        cases=[(2.25,5,99.), (1.50,5,99.), (1.50,5,101.),
               (1.50,5.5,99.), (1.19,15,99.), (1.19,15,101.), (2.,30,100.)]
        for bid,minute,underlying in cases:
            with self.subTest(bid=bid, minute=minute, underlying=underlying):
                old=self.ready(original,bid,minute,underlying)
                new=self.ready(instrumented,bid,minute,underlying)
                old._manage_positions();new._manage_positions()
                self.assertEqual(new.actions,old.actions)
                self.assertEqual(new.positions,old.positions)

    def test_per_changes_m5_only_without_catchup(self):
        _, cls=self.load_algorithms()
        candidate=self.ready(cls,bid=1.50,minute=5,underlying=101.,adverse=False)
        candidate._manage_positions()
        self.assertEqual(candidate.actions,[('QQQ','FAILURE_EXIT')])
        late=self.ready(cls,bid=1.50,minute=5.5,underlying=101.,adverse=False)
        late._manage_positions()
        self.assertEqual(late.actions,[])
        m15=self.ready(cls,bid=1.19,minute=15,underlying=101.,adverse=False)
        m15._manage_positions()
        self.assertEqual(m15.actions,[])

    def test_cap_retains_position_when_costs_put_net_below_target(self):
        _, cls=self.load_algorithms()
        control=self.ready(cls,bid=2.21,underlying=101.)
        candidate=self.ready(cls,bid=2.21,underlying=101.,policy='net_liquidation_estimate')
        control._manage_positions();candidate._manage_positions()
        self.assertEqual(control.actions,[('QQQ','TARGET')])
        self.assertEqual(candidate.actions,[])
        candidate.securities['OPT'].bid_price=2.30
        candidate._depth=lambda symbol:(NS(bid=NS(close=2.30)),2)
        candidate._manage_positions()
        self.assertEqual(candidate.actions,[('QQQ','TARGET')])

    def test_unknown_quote_does_not_turn_into_an_estimated_net_exit(self):
        _, cls=self.load_algorithms()
        a=self.ready(cls,bid=2.50,minute=6,policy='net_liquidation_estimate')
        a._depth=lambda symbol:(None,0)
        a._manage_positions()
        self.assertEqual(a.actions,[])

    def test_close_preserves_blocks_and_records_actual_cash_not_estimated_profit(self):
        old_cls,new_cls=self.load_algorithms()
        results=[]
        for cls in (old_cls,new_cls):
            a=self.ready(cls)
            del a._close
            a.positions['QQQ']['contract']=NS(value='OPT')
            a.is_market_open=lambda symbol:True
            a.portfolio=NS(cash=9000.)
            a.sell_orders=a.partial_exits=a.closed=a.target_exits=a.failure_exits=a.time_exits=0
            a.remove_security=lambda symbol:None
            a._consume=lambda *args:None
            a._depth=lambda symbol:(None,2)
            sales=iter([(2,2.29,1.3),(2,2.19,1.3),(1,2.09,1.)])
            def sell(symbol,quantity,tag):
                expected,price,fee=next(sales)
                self.assertEqual(quantity,-expected)
                a.portfolio.cash+=expected*price*100-fee
                return NS(status='filled',quantity_filled=quantity,average_fill_price=price,order_id=a.sell_orders+1)
            a.market_order=sell
            for _ in range(3):
                a._close('QQQ','TARGET')
                a.time+=timedelta(minutes=1)
            results.append((a.portfolio.cash,a.positions,a.sell_orders,a.closed,a.target_exits))
            if cls is new_cls:
                records=[json.loads(x.split('|',1)[1]) for x in a.logs if x.startswith('PANELEXIT|')]
                self.assertEqual(len(records),3)
                self.assertAlmostEqual(records[-1]['realized_exit_cash'],1101.4)
                self.assertLess(records[-1]['realized_net_return'],.10)
        self.assertEqual(results[0],results[1])


if __name__=='__main__':
    unittest.main()
