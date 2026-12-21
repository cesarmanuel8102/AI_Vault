"""Conciliación del corte publicado, solo con la biblioteca estándar."""
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def leer(nombre):
    with (ROOT / nombre).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def usd(cadena):
    return Decimal(cadena.replace("$", "").replace(",", ""))

runs = {fila["id"]: fila for fila in leer("corridas_qc.csv")}
assert len(runs) == len(leer("corridas_qc.csv")) == 62
posiciones = defaultdict(dict)
for fila in leer("posiciones_qc.csv"):
    clave = fila["contrato"], fila["entrada_utc"]
    libro = posiciones[fila["id"]]
    assert clave not in libro and fila["id"] in runs
    assert usd(fila["neto"]) == usd(fila["pnl_bruto"]) - usd(fila["comisiones"])
    libro[clave] = fila

controles = {r["window"]: r["qc_base"] for r in leer("doble_reloj/comparacion.csv")}
totales = defaultdict(lambda: [Decimal(0), 0, 0, Decimal("Infinity")])
for r in leer("controles_2_5/comparacion.csv"):
    if r["control"] != "base":
        continue
    base = controles[r["periodo"]]
    brazo = r["qc"]
    a, b = posiciones[base], posiciones[brazo]
    assert a.keys() == b.keys() and len(a) == int(r["n"])
    assert all(usd(a[k]["precio_entrada"]) == usd(b[k]["precio_entrada"]) for k in a)
    for ident, grupo in [(base, a), (brazo, b)]:
        assert abs(sum(usd(t["neto"]) for t in grupo.values()) - usd(runs[ident]["neto"])) <= Decimal(".02")
    perdidas = sum(usd(a[k]["neto"]) > 0 >= usd(b[k]["neto"]) for k in a)
    assert perdidas == int(r["ganadoras_perdidas"])
    assert min(usd(t["neto"]) for t in b.values()) == usd(r["peor"])
    assert usd(r["anade"]) == usd(runs[brazo]["neto"]) - usd(runs[base]["neto"])
    s = totales[r["arm"]]
    s[0] += usd(r["anade"])
    s[1] += len(a)
    s[2] += perdidas
    s[3] = min(s[3], usd(r["peor"]))
for arm, diferencia, perdidas in [("m2", "-2086.83", 3), ("m5", "4723.10", 1), ("m2m5", "-2205.06", 4)]:
    assert totales[arm] == [Decimal(diferencia), 61, perdidas, Decimal("-7506.135")]
    print(arm, *totales[arm])
print(f"{len(runs)} corridas; {sum(map(len, posiciones.values()))} registros de posiciones; comparación final verificada.")
