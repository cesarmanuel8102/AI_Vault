# Tests DETERMINISTAS (mocks locales, sin QC y sin logs) de la salida
# parcial tp_+50%_mitad en sinlockout2026 original vs v2.
# No miden la estrategia: fijan el comportamiento del codigo tal cual esta.
# Ejecutar:  python3 -m unittest test_salidas_parciales -v
#            (desde este directorio; SINLOCKOUT_QC_LAB puede apuntar a qc_lab)
import importlib.util
import os
import pathlib
import sys
import types
import unittest
from datetime import date, datetime
from types import SimpleNamespace

HERE = pathlib.Path(__file__).resolve().parent
QC_LAB = pathlib.Path(os.environ["SINLOCKOUT_QC_LAB"]) if os.environ.get(
    "SINLOCKOUT_QC_LAB") else None
NOW = datetime(2026, 6, 1, 10, 31)  # lejos de TRADE_END y del vencimiento


def _load(name, filename, stub_algorithm_imports=False):
    if stub_algorithm_imports:
        # El original hace `from AlgorithmImports import *` sin guard.
        stub = types.ModuleType("AlgorithmImports")

        class QCAlgorithm:
            pass

        class Resolution:
            MINUTE = "minute"
            DAILY = "daily"

        class OptionRight:
            CALL = "call"
            PUT = "put"

        class SecurityType:
            OPTION = "option"
            EQUITY = "equity"

        class OrderStatus:
            FILLED = "filled"
            INVALID = "invalid"
            CANCELED = "canceled"

        stub.QCAlgorithm = QCAlgorithm
        stub.Resolution = Resolution
        stub.OptionRight = OptionRight
        stub.SecurityType = SecurityType
        stub.OrderStatus = OrderStatus
        stub.__all__ = ["QCAlgorithm", "Resolution", "OptionRight",
                        "SecurityType", "OrderStatus"]
        sys.modules["AlgorithmImports"] = stub
    else:
        # La v2 tiene guard try/except con stubs propios (incluye Leg);
        # sin el stub anterior en sys.modules usa los suyos.
        sys.modules.pop("AlgorithmImports", None)
    candidates = [QC_LAB / filename] if QC_LAB else [
        HERE / "codigo" / "original" / filename,
        HERE / "codigo" / "v2" / filename]
    path = next(p for p in candidates if p.exists())
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ORIG = _load("sinlockout2026_f1", "sinlockout2026_f1_spy_vertical_qc.py",
             stub_algorithm_imports=True)
V2 = _load("sinlockout2026_v2_f1", "sinlockout2026_v2_f1_spy_vertical_qc.py")


class Holding:
    def __init__(self, symbol, quantity=0, type="equity"):
        self.symbol, self.quantity, self.type = symbol, quantity, type


class Portfolio(dict):
    total_portfolio_value = 10000.0

    def __getitem__(self, sym):
        if sym not in self:
            super().__setitem__(sym, Holding(sym))
        return super().__getitem__(sym)


def make_algo(mod, behavior="fill"):
    """behavior: fill | long_no_fill (solo llena la pata corta al salir)."""
    a = mod.DineroSinLockout2026()
    a.portfolio = Portfolio()
    a.und, a.opt = "SPY", "OPT"
    a.pos = None
    a.n_ops = a.n_rechazos_combo = a.n_parciales = 0
    a.salidas, a.pnl_aprox = {}, 0.0
    a.logs, a.orders, a.combos = [], [], []
    a.debug = a.logs.append
    a.behavior = behavior

    def market_order(sym, qty):
        a.orders.append((sym, qty))
        if a.behavior == "long_no_fill" and sym == "L" and qty < 0:
            return  # INVALID/sin fill en la larga; la corta si llena
        a.portfolio[sym].quantity += qty

    def combo_market_order(legs, quantity):
        a.combos.append(([(leg.symbol, leg.quantity) for leg in legs],
                         quantity))
        for leg in legs:
            delta = leg.quantity * quantity
            if a.behavior == "long_no_fill" and leg.symbol == "L":
                continue  # solo llena una pata: la corta
            a.portfolio[leg.symbol].quantity += delta
        return []

    a.market_order = market_order
    a.combo_market_order = combo_market_order
    return a


def con_posicion(a, qty):
    """qty unidades = qty contratos por pata (L larga, S corta)."""
    a.portfolio["L"].quantity, a.portfolio["L"].type = qty, "option"
    a.portfolio["S"].quantity, a.portfolio["S"].type = -qty, "option"
    a.pos = dict(sym="L", sym_short="S", qty=qty, debito=2.0, dir=1,
                 expiry=date(2026, 6, 12), max_bid=2.0, tp_hecho=False,
                 fecha=date(2026, 6, 1), score=2,
                 residual_long=0, residual_short=0)
    return a


def data_bid_3():
    # bid del spread = bid larga - ask corta = 3.2 - 0.2 = 3.0 = 1.5*debito
    chain = [SimpleNamespace(symbol="L", bid_price=3.2, ask_price=3.3),
             SimpleNamespace(symbol="S", bid_price=0.1, ask_price=0.2)]
    return SimpleNamespace(option_chains={"OPT": chain})


def cantidades(a):
    return a.portfolio["L"].quantity, a.portfolio["S"].quantity


class TestQty1PrimerObjetivo(unittest.TestCase):
    """DETERMINISTA, no observado en logs: 1 unidad = 1 contrato/pata."""

    def test_original_redondea_a_cero_mantiene_y_consume_tp(self):
        a = con_posicion(make_algo(ORIG), 1)
        a._gestionar(data_bid_3(), NOW)
        # mitad = 1 // 2 = 0: envia ordenes de cantidad cero por pata
        self.assertEqual(a.orders, [("L", 0), ("S", 0)])
        # mantiene la unidad intacta, sin pata residual creada
        self.assertEqual(cantidades(a), (1, -1))
        self.assertEqual(a.pos["qty"], 1)
        # pero marca tp_hecho y cuenta una salida que no cerro nada:
        # el primer objetivo queda consumido (pasa a trailing/+100)
        self.assertTrue(a.pos["tp_hecho"])
        self.assertEqual(a.salidas, {"tp_+50%_mitad": 1})
        self.assertEqual(a.pnl_aprox, 0.0)

    def test_v2_cierra_la_unidad_completa(self):
        a = con_posicion(make_algo(V2), 1)
        a._gestionar(data_bid_3(), NOW)
        # mitad = max(1, 1 // 2) = 1: combo quantity=-1, cierra el 100%
        self.assertEqual(a.combos, [([("L", 1), ("S", -1)], -1)])
        self.assertEqual(cantidades(a), (0, 0))
        self.assertIsNone(a.pos)  # no queda resto para trailing/+100
        self.assertEqual(a.salidas, {"tp_+50%_mitad": 1})
        self.assertAlmostEqual(a.pnl_aprox, 100.0)


class TestQty2PrimerObjetivo(unittest.TestCase):
    """2 unidades: cierra 1, conserva la otra (caso real en logs)."""

    def test_original_cierra_1_conserva_1(self):
        a = con_posicion(make_algo(ORIG), 2)
        a._gestionar(data_bid_3(), NOW)
        self.assertEqual(a.orders, [("L", -1), ("S", 1)])
        self.assertEqual(cantidades(a), (1, -1))
        self.assertEqual(a.pos["qty"], 1)
        self.assertTrue(a.pos["tp_hecho"])

    def test_v2_cierra_1_conserva_1(self):
        a = con_posicion(make_algo(V2), 2)
        a._gestionar(data_bid_3(), NOW)
        self.assertEqual(a.combos, [([("L", 1), ("S", -1)], -1)])
        self.assertEqual(cantidades(a), (1, -1))
        self.assertEqual(a.pos["qty"], 1)
        self.assertTrue(a.pos["tp_hecho"])
        self.assertTrue(any("EXIT_VERIFICADA" in x and "quedan=1" in x
                            for x in a.logs))

    def test_qty3_ambas_cierran_1_conservan_2(self):
        for mod in (ORIG, V2):
            a = con_posicion(make_algo(mod), 3)
            a._gestionar(data_bid_3(), NOW)
            self.assertEqual(cantidades(a), (2, -2), mod.VARIANT)
            self.assertEqual(a.pos["qty"], 2, mod.VARIANT)


class TestSoloUnaPataFill(unittest.TestCase):
    """Fill de una sola pata en la salida parcial: exposicion pendiente
    visible (portfolio != posicion interna emparejada), nunca plana
    declarada a ciegas en v2; en el original queda oculta en pos."""

    def test_original_residual_larga_oculta_en_pos(self):
        a = con_posicion(make_algo(ORIG, "long_no_fill"), 2)
        del a.pos["residual_long"], a.pos["residual_short"]  # pos v1 real
        a._gestionar(data_bid_3(), NOW)
        # pidio cerrar 1; la larga no lleno (INVALID), la corta si (+1)
        self.assertEqual(a.orders, [("L", -1), ("S", 1)])
        self.assertEqual(cantidades(a), (2, -1))
        # exposicion pendiente: 1 spread emparejado + 1 larga residual
        paired = min(a.portfolio["L"].quantity, -a.portfolio["S"].quantity)
        residual_long = a.portfolio["L"].quantity - paired
        self.assertEqual((paired, residual_long), (1, 1))
        # el estado interno no lo registra: qty baja a 1, tp marcado,
        # salida y pnl contados como si hubiera cerrado limpio
        self.assertEqual(a.pos["qty"], 1)
        self.assertNotIn("residual_long", a.pos)  # sin residual visible
        self.assertTrue(a.pos["tp_hecho"])
        self.assertEqual(a.salidas, {"tp_+50%_mitad": 1})
        self.assertAlmostEqual(a.pnl_aprox, 100.0)

    def test_v2_residual_visible_y_no_cuenta_salida(self):
        a = con_posicion(make_algo(V2, "long_no_fill"), 2)
        a._gestionar(data_bid_3(), NOW)
        self.assertEqual(a.combos, [([("L", 1), ("S", -1)], -1)])
        self.assertEqual(cantidades(a), (2, -1))
        # visible en estado y log; cerrados=0: ni salida ni pnl ni tp
        self.assertEqual(a.pos["qty"], 1)
        self.assertEqual(a.pos["residual_long"], 1)
        self.assertEqual(a.pos["residual_short"], 0)
        self.assertFalse(a.pos["tp_hecho"])
        self.assertEqual(a.salidas, {})
        self.assertEqual(a.pnl_aprox, 0.0)
        self.assertEqual(a.n_parciales, 1)
        self.assertTrue(any("EXIT_PARCIAL_DESPAREJADA" in x
                            for x in a.logs))

    def test_v2_tras_aplanar_residual_reintenta_tp_sobre_qty1(self):
        # Consecuencia: aplanado el exceso, queda qty=1 con tp_hecho
        # todavia False; si el bid sigue >= +50%, el mismo _gestionar
        # siguiente cierra tambien esa ultima unidad como "mitad".
        a = con_posicion(make_algo(V2, "long_no_fill"), 2)
        a._gestionar(data_bid_3(), NOW)
        a.behavior = "fill"
        a._gestionar(data_bid_3(), NOW)
        self.assertEqual(cantidades(a), (0, 0))
        self.assertIsNone(a.pos)
        self.assertEqual(a.salidas, {"tp_+50%_mitad": 1})


if __name__ == "__main__":
    unittest.main(verbosity=2)
