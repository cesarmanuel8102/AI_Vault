"""Conciliación local de las operaciones simuladas con los totales de LEAN."""
import csv
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


runs = json.loads((ROOT / "corridas_qc.json").read_text(encoding="utf-8"))
assert runs["control"]["parameterSet"] == runs["dinamico"]["parameterSet"]
for field in ("backtestStart", "backtestEnd"):
    assert runs["control"][field] == runs["dinamico"][field]

books = {}
operations = rows("operaciones.csv")
for summary in rows("comparacion.csv"):
    arm = summary["brazo"]
    run = runs[{"ETF": "control", "Dinamico": "dinamico"}[arm]]
    trades = [t for t in operations if t["arm"] == arm]
    book = {}
    for t in trades:
        key = t["contract"], t["entry"]
        assert key not in book
        assert t["contract"].split()[-1][:6] == t["date"].replace("-", "")[2:]
        assert t["entry"][:10] == t["exit"][:10] == t["date"]
        book[key] = Decimal(t["gross"]) - Decimal(t["fees"])
        assert book[key] == Decimal(t["net"])
    net = sum(book.values())
    assert net == Decimal(summary["neto_USD"])
    assert net == Decimal(run["statistics"]["End Equity"]) - Decimal(run["statistics"]["Start Equity"])
    assert len(book) == int(summary["operaciones"]) == int(run["runtimeStatistics"]["Closed"])
    assert sum(p > 0 for p in book.values()) == int(summary["ganadoras_netas"])
    assert min(book.values()) == Decimal(summary["peor_USD"])
    assert summary["id_QC"] == run["backtestId"]
    assert run["runtimeStatistics"]["Holdings"] == "$0.00"
    books[arm] = book
    print(arm, len(book), net, min(book.values()))

a, b = books["ETF"], books["Dinamico"]
assert a.keys() <= b.keys()
extra = b.keys() - a.keys()
common_delta = sum(b[k] - a[k] for k in a)
extra_net = sum(b[k] for k in extra)
assert extra_net + common_delta == sum(b.values()) - sum(a.values())
print("Adicionales:", len(extra), "Neto adicional:", extra_net, "Cambio en comunes:", common_delta)
