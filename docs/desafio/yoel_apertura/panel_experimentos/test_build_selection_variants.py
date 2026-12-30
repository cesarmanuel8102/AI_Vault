"""Integration of generated algorithm methods with deterministic local doubles.

These tests exercise the modified branches but do not emulate the LEAN engine.
"""
import ast
import copy
import hashlib
from datetime import datetime, timedelta
import json
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest

import selection_policy
from build_selection_variants import build_rank, build_topk, build_liquidity, source, RANK_BLOB, TRADES_BLOB

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parent / "ampliacion_en_curso"


def method_node(code, name):
    cls = next(x for x in ast.parse(code).body if isinstance(x, ast.ClassDef))
    return next(x for x in cls.body if isinstance(x, ast.FunctionDef) and x.name == name)


def method(code, name, **scope):
    ns = {"timedelta": timedelta, "json": json, **vars(selection_policy), **scope}
    node = method_node(code, name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), "generated-method", "exec"), ns)
    return ns[name]


class Symbol:
    def __init__(self, name, sid="sid-A"):
        self.value, self.id = name, sid


class GenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rank = source(SOURCES / "rank_tramo.py", RANK_BLOB)
        cls.original = source(SOURCES / "trades_tramo.py", TRADES_BLOB)
        cls.selection, _ = build_topk(cls.original)
        cls.liquidity, _ = build_liquidity(cls.original)

    def test_changed_source_bytes_fail_before_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "rank.py"
            p.write_text(self.rank + "# changed\n")
            with self.assertRaises(ValueError): source(p, RANK_BLOB)

    def test_anchor_mismatch_fails(self):
        with self.assertRaises(ValueError):
            build_liquidity(self.original.replace("quote,depth=self._depth(contract)", "quote,depth=other(contract)"))

    def test_unchanged_exit_cost_signal_methods(self):
        for generated in (self.selection, self.liquidity):
            for name in ("_on_hourly", "_manage_positions", "_early_exit", "_depth",
                         "_consume", "_size_for_budget", "_settled", "_close", "_close_all"):
                self.assertEqual(ast.dump(method_node(generated, name)),
                                 ast.dump(method_node(self.original, name)), name)

    def test_all_cap_keeps_membership_and_full_signal_logic(self):
        original_path = HERE / "generated" / "selection" / "original_all_cap" / "main.py"
        candidate_path = HERE / "generated" / "selection" / "liquidity_all_cap" / "main.py"
        original, candidate = original_path.read_text(), candidate_path.read_text()
        for name in ("_on_hourly", "_subscribe_contracts", "_manage_positions", "_early_exit",
                     "_size_for_budget", "_settled", "_close"):
            self.assertEqual(ast.dump(method_node(candidate, name)), ast.dump(method_node(original, name)))
        self.assertIn('self.arm="todos"', candidate)
        self.assertIn('self.members[day].get(str(context["underlying"].id))==ticker', candidate)

    def test_prepared_comparisons_each_change_one_parameter(self):
        cases = json.loads((HERE / "generated" / "selection" / "cases.json").read_text())
        self.assertEqual(cases["pairs"][0]["window"], "baseamplia-cap-20260101-20261218")
        self.assertEqual(cases["pairs"][0]["incumbent_reference"]["metricas"]["Entries"], "143")
        for pair in cases["pairs"]:
            changed = {k for k in pair["control"] if pair["control"][k] != pair["candidate"][k]}
            self.assertEqual(changed, {pair["changed_parameter"]})

    def test_rank_query_and_score_formula_unchanged(self):
        generated, mutations = build_rank(self.rank)
        self.assertEqual(ast.dump(method_node(generated, "query")), ast.dump(method_node(self.rank, "query")))
        formula = 'score=abs(gap)*min(rv,3)*(.75 if gap*gaps["SPY"]<0 else 1)'
        self.assertIn(formula, generated)
        self.assertIn('assert_top1_parity(self.ranked_days,self.rank_reference)', generated)
        self.assertLess(generated.index('assert_top1_parity(self.ranked_days,self.rank_reference)'),
                        generated.index('self.object_store.save(key,encoded)'))
        self.assertEqual(len(mutations), 7)

    def test_hashes_exact_consumed_object_without_second_read(self):
        raw = '{"20261218": ["A", "B"]}\r\n'
        calls, logs = [], []
        def read(key): calls.append(key); return raw
        h = NS(object_store=NS(read=read), log=logs.append)
        reader = method(self.liquidity, "_panel_read", hashlib=hashlib)
        self.assertEqual(reader(h, "one/input.json"), raw)
        self.assertEqual(calls, ["one/input.json"])
        evidence = json.loads(logs[0].split("|", 1)[1])
        self.assertEqual(evidence, {"key": "one/input.json", "sha256": hashlib.sha256(raw.encode()).hexdigest()})

    def subscribe_harness(self, ticker="AAA", sid="sid-A", k=1):
        now = datetime(2026, 12, 18, 10, 30)
        under = Symbol(ticker, sid)
        key = (ticker, 1, 20)
        ranks = [["AAA", "sid-A", 1.]] + ([["BBB", "sid-B", .9]] if k == 2 else [])
        h = NS(time=now, pending_signals={ticker: {"underlying": under, "direction": 1, "regime_key": key}},
               securities={under: NS(price=100)}, is_market_open=lambda x: True,
               picks={"20261218": "AAA"}, pickids={"20261218": "sid-A"}, arm="elegido",
               ranked_picks={"20261218": ranks}, rank_cutoffs={"20261218": now.replace(hour=9,minute=25)},
               id_skips=0, last_attempt={key: {"status": "NO_FILL"}}, no_expiry_skips=0,
               target_dte=0, option_chain_provider=NS(get_option_contract_list=lambda *x: []))
        return h

    def test_k1_subscription_matches_original_no_fallback_no_identity_change(self):
        env = {"OptionRight": NS(CALL="C", PUT="P"), "select_expiry": lambda *args: None}
        original = method(self.original, "_subscribe_contracts", **env)
        generated = method(self.selection, "_subscribe_contracts", **env)
        for ticker, sid in (("AAA", "sid-A"), ("AAA", "wrong-sid"), ("BBB", "sid-B")):
            a, b = self.subscribe_harness(ticker, sid), self.subscribe_harness(ticker, sid)
            original(a); generated(b)
            for field in ("id_skips", "no_expiry_skips", "last_attempt"):
                self.assertEqual(getattr(a, field), getattr(b, field), (ticker, sid, field))
            self.assertEqual(list(a.pending_signals), list(b.pending_signals))

    def test_k2_changes_membership_only_and_reaches_second_candidate(self):
        generated = method(self.selection, "_subscribe_contracts", OptionRight=NS(CALL="C", PUT="P"),
                           select_expiry=lambda *args: None)
        h = self.subscribe_harness("BBB", "sid-B", 2)
        generated(h)
        self.assertEqual(h.no_expiry_skips, 1)  # Checked BBB's own chain, no fabricated contract.
        self.assertEqual(h.last_attempt[("BBB", 1, 20)]["status"], "NO_0DTE")

    def entry_harness(self, threshold=None, bid=8., quote_time=None):
        now = datetime(2026, 12, 18, 10, 30)
        contract = Symbol("AAA option")
        key = ("AAA", 1, 20)
        quote = NS(bid=NS(close=bid), ask=NS(close=10.), end_time=quote_time or now,
                   is_fill_forward=False, last_bid_size=10, last_ask_size=10)
        calls = []
        def size(*args): calls.append(("size", args[1:])); return 0, 5
        def remove(contracts): calls.append(("remove", [c.value for c in contracts]))
        h = NS(time=now, pending_contracts={"AAA": {"contracts": [contract], "regime_key": key,
               "subscribed": now-timedelta(minutes=1)}}, target_delta=.7,
               economics_gate=False, portfolio=NS(cash=100000., total_portfolio_value=100000.),
               allocation=.1, _depth=lambda x: (quote, 10), _size_for_budget=size,
               _remove_candidates=remove, quote_skips=0, depth_skips=0, liquidity_skips=0,
               max_entry_spread_pct=threshold, last_attempt={key: {"status": "NO_FILL"}},
               log=lambda x: calls.append(("log", x)),
               market_order=lambda *a, **kw: self.fail("No order expected in rejection case"))
        data = NS(option_chains={"chain": [NS(symbol=contract, greeks=NS(delta=.7), bid_price=bid, ask_price=10.)]})
        return h, data, calls

    def test_disabled_liquidity_control_preserves_original_sizing_and_cleanup(self):
        env = {"select_contract_by_delta": lambda candidates, target: candidates[0]}
        original = method(self.original, "_enter_ready_contracts", **env)
        generated = method(self.liquidity, "_enter_ready_contracts", **env)
        a, da, ca = self.entry_harness()
        b, db, cb = self.entry_harness()
        original(a, da); generated(b, db)
        self.assertEqual(ca, cb)
        self.assertEqual(a.quote_skips, b.quote_skips)
        self.assertEqual(a.pending_contracts, b.pending_contracts)

    def test_spread_rejection_drops_signal_without_trying_another_contract(self):
        generated = method(self.liquidity, "_enter_ready_contracts",
                           select_contract_by_delta=lambda candidates, target: candidates[0])
        h, data, calls = self.entry_harness(.10)
        generated(h, data)
        self.assertEqual(h.liquidity_skips, 1)
        self.assertEqual(h.pending_contracts, {})
        self.assertEqual(h.last_attempt[("AAA", 1, 20)]["status"], "LIQUIDITY_REJECT")
        self.assertFalse(any(item[0] == "size" for item in calls))
        self.assertEqual(sum(item[0] == "remove" for item in calls), 1)


if __name__ == "__main__": unittest.main()
