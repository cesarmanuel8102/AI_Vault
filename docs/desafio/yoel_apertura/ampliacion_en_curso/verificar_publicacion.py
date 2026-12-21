"""Cruza las operaciones, las carteras y los resultados nativos publicados."""
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def dollars(value):
    return Decimal(value.replace("$", "").replace(",", ""))


def verify():
    runs = {r["corrida"]: r for r in json.loads((ROOT / "corridas_nativas.json").read_text(encoding="utf-8"))}
    fills = defaultdict(list)
    for op in rows("operaciones.csv"):
        if not op["brazo"].startswith("baseamplia-"):
            assert op["elegido_0925"] == op["ticker"], op
        assert dollars(op["bruto"]) - dollars(op["comisiones"]) == dollars(op["neto"]), op
        fills[op["brazo"]].append(op)
    portfolios = rows("comparacion.csv")
    assert set(fills).issubset({r["brazo"] for r in portfolios})
    for row in portfolios:
        run = runs[row["brazo"]]
        stats = run["metricas"]
        assert run["backtestId"] == row["qc"]
        trades = fills[row["brazo"]]
        pnl = [dollars(op["neto"]) for op in trades]
        fees = sum(dollars(op["comisiones"]) for op in trades)
        assert len(trades) == int(row["entradas"]) == int(stats["Closed"]) == int(stats["Entries"])
        assert sum(x > 0 for x in pnl) == int(row["ganadoras"])
        assert min(pnl, default=None) == (dollars(row["peor"]) if row["peor"] else None)
        assert abs(sum(pnl) - dollars(row["neto"])) <= Decimal("0.011")
        assert dollars(stats["Net Profit"]) == dollars(row["neto"])
        assert fees == dollars(row["fees"]) == -dollars(stats["Fees"])
        assert dollars(stats["Holdings"]) == dollars(stats["Unrealized"]) == 0
    print(f"{len(portfolios)} carteras y {sum(map(len, fills.values()))} operaciones conciliadas.")


if __name__ == "__main__":
    verify()
