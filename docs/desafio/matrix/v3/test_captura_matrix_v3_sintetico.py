#!/usr/bin/env python3
"""Test sintetico Matrix V3: seleccion, guardas, denominador."""
import os, sys, tempfile
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from captura_matrix_v3 import elegir_corta, evaluar_guardas, sellar, ya_registrado

HOY = date(2026, 12, 28)
def c(dte, strike, delta, bid=1.0, ask=1.1):
    return {"expiry": HOY + timedelta(days=dte), "strike": strike,
            "delta": delta, "bid": bid, "ask": ask}

# seguro: banda delta -0.16..-0.10 DTE 14-21
cs = [c(17, 560, -0.13), c(17, 580, -0.25), c(30, 560, -0.13),
      c(17, 555, -0.11)]
assert elegir_corta(cs, "seguro", HOY)["strike"] == 560
# term: banda -0.45..-0.35 DTE 7-14
cs = [c(10, 590, -0.40), c(10, 560, -0.13), c(35, 590, -0.40)]
assert elegir_corta(cs, "term", HOY)["strike"] == 590
# sin griegas -> None, nunca delta inventado
assert elegir_corta([c(17, 560, None)], "seguro", HOY) is None

# guardas seguro: credito cruzado 1.00-0.30=0.70 >= 8% de 5; horq 0.20 <= 0.35
ok, mot, flujo, horq = evaluar_guardas("seguro", [(-1, 1.0, 1.1, 560), (1, 0.2, 0.3, 555)])
assert ok and abs(flujo - 0.70) < 1e-9
ok, mot, _, _ = evaluar_guardas("seguro", [(-1, 0.35, 0.45, 560), (1, 0.2, 0.3, 555)])
assert not ok and mot == "credito_bajo"
ok, mot, _, _ = evaluar_guardas("seguro", [(-1, 1.0, 1.6, 560), (1, 0.2, 0.3, 555)])
assert not ok and mot == "horquilla_alta"
# guardas term: debito 2.00-1.00=1.00 <= 3; horq 0.20 <= 0.50
ok, mot, flujo, _ = evaluar_guardas("term", [(-1, 1.0, 1.1, 590), (1, 1.9, 2.0, 590)])
assert ok and abs(flujo + 1.00) < 1e-9
ok, mot, _, _ = evaluar_guardas("term", [(-1, 1.0, 1.1, 590), (1, 4.9, 5.0, 590)])
assert not ok and mot == "debito_fuera"
ok, mot, _, _ = evaluar_guardas("term", [(-1, 0, 1.1, 590), (1, 1.9, 2.0, 590)])
assert not ok and mot == "sin_nbbo"

# denominador append-only anti-duplicado
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "reg.jsonl")
    r = {"fecha": "2026-12-28", "ruta": "seguro", "estado": "capture_failure"}
    assert sellar(r, p) and not sellar(r, p)
    assert ya_registrado("2026-12-28", "seguro", p)
    assert not ya_registrado("2026-12-28", "term", p)
print("OK sintetico Matrix V3: 11/11")
