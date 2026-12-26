#!/usr/bin/env python3
"""Prueba seca sintética de salvaguardas (sin Gateway, sin órdenes).
Corre con el venv ibapi o cualquier python con ibapi importable:
  venv/bin/python test_ejecutor_salvaguardas.py
"""
import os, sys, types
# Stub ibapi si no está: solo se prueban funciones puras.
try:
    import ibapi  # noqa
except ImportError:
    for name in ["ibapi", "ibapi.connection", "ibapi.client", "ibapi.contract",
                 "ibapi.order", "ibapi.wrapper"]:
        sys.modules[name] = types.ModuleType(name)
    sys.modules["ibapi.connection"].Connection = type("C", (), {})
    sys.modules["ibapi.client"].EClient = type("EClient", (), {"__init__": lambda s, w: None})
    sys.modules["ibapi.contract"].Contract = type("Contract", (), {})
    sys.modules["ibapi.order"].Order = type("Order", (), {})
    sys.modules["ibapi.wrapper"].EWrapper = type("EWrapper", (), {})
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ejecutor_paper_85_15 as ej

fallos = []
def check(nombre, cond):
    print(("OK  " if cond else "FALLO ") + nombre)
    if not cond: fallos.append(nombre)

OBJ = {"SPY": 1000, "GLD": 0, "CASH_REMUNERADO": 8000, "BTC": 0}
PRE = {"SPY": 500.0, "GLD": 200.0, "BIL": 91.0}
POS = [{"symbol": "GLD", "secType": "STK", "position": 3, "avgCost": 190}]

# 1. Salida objetivo 0: GLD con posición y objetivo 0 => SELL 3.
ordenes, prob = ej.construir_plan(OBJ, POS, PRE)
gld = [o for o in ordenes if o["symbol"] == "GLD"]
check("salida objetivo0 vende todo", not prob and gld and gld[0]["accion"] == "SELL" and gld[0]["qty_tramo"] == 3)

# 2. SIN_PRECIO necesario bloquea todo (problema global).
ordenes, prob = ej.construir_plan(OBJ, POS, {"SPY": None, "GLD": 200.0, "BIL": 91.0})
check("sin precio bloquea todo", any("SIN_PRECIO" in p for p in prob))

# 3. Sin precio innecesario (objetivo 0, sin posición) no bloquea.
ordenes, prob = ej.construir_plan(OBJ, [], {"SPY": 500.0, "BIL": 91.0})
check("sin precio innecesario ok", not prob)

# 4. Máx por orden al límite: nocional tramo <= 2000 siempre.
ordenes, prob = ej.construir_plan({"CASH_REMUNERADO": 10000, "BTC": 0}, [], {"BIL": 91.0})
check("tramos <=2000 al limite", all(o["nocional_orden_usd"] <= 2000 for o in ordenes if o.get("qty_tramo")))

# 5. Frescura: fecha distinta bloquea; ejecutar sin fecha esperada bloquea.
led = {"posicion_objetivo_vigente": {"fecha_senal": "2026-11-30", "nocional_usd": OBJ}}
check("frescura distinta bloquea", bool(ej.validar_objetivo(led, "2026-12-31", True)))
check("ejecutar sin fecha bloquea", bool(ej.validar_objetivo(led, None, True)))
check("frescura exacta ok", not ej.validar_objetivo(led, "2026-11-30", True))

# 6. BTC>0 bloquea todo.
led_btc = {"posicion_objetivo_vigente": {"fecha_senal": "2026-12-31",
           "nocional_usd": {"BTC": 1500, "CASH_REMUNERADO": 8500}}}
check("BTC>0 bloquea", bool(ej.validar_objetivo(led_btc, "2026-12-31", True)))

# 7. Ajenas por secType y corto preexistente bloquean; errores bloquean.
class App: pass
def app_base():
    a = App(); a.accounts = ["DU0000000"]; a._pending = set(); a.errors = []
    a.positions = []; a.open_orders = []; a.next_id = 1; return a
a = app_base(); a.positions = [{"symbol": "SPY", "secType": "OPT", "position": 1}]
check("opcion SPY ajena bloquea", bool(ej.verificar_fail_closed(a)))
a = app_base(); a.positions = [{"symbol": "SPY", "secType": "STK", "position": -2}]
check("corto preexistente bloquea", bool(ej.verificar_fail_closed(a)))
a = app_base(); a.errors = [[1, 200, "sin datos"]]
check("errores lectura bloquean", bool(ej.verificar_fail_closed(a)))
a = app_base(); a.next_id = None
check("next_id invalido bloquea al ejecutar", bool(ej.verificar_fail_closed(a, exigir_next_id=True)))
a = app_base()
check("app limpia ok", not ej.verificar_fail_closed(a, exigir_next_id=True))

print(f"\n{'TODO OK' if not fallos else 'FALLOS: ' + str(fallos)}")
sys.exit(1 if fallos else 0)
