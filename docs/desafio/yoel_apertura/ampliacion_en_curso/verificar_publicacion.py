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
    distributions = {}
    for run in json.loads((ROOT / "distribuciones.json").read_text(encoding="utf8")):
        for ticker, day, rate in run["distribuciones"]:
            assert (ticker, day) not in distributions
            distributions[ticker, day] = dollars(rate)
    for op in rows("operaciones.csv"):
        if not op["brazo"].startswith("baseamplia-"):
            assert op["elegido_0925"] == op["ticker"], op
        assert dollars(op["bruto"]) + dollars(op["dividendos"]) - dollars(op["comisiones"]) == dollars(op["neto"]), op
        fills[op["brazo"]].append(op)
    portfolios = rows("comparacion.csv")
    fill_cash = defaultdict(Decimal)
    fill_qty = defaultdict(Decimal)
    fill_fees = defaultdict(Decimal)
    dividend_cash = defaultdict(Decimal)
    accounted = set()
    for fill in rows("fills_qc.csv"):
        name = fill["cartera"]
        quantity = dollars(fill["cantidad"])
        fee = dollars(fill["comision"])
        if fill["motivo"] not in ("VENCIMIENTO", "ENTREGA_ACCIONES"):
            assert dollars(fill["ask_envio"]) >= dollars(fill["bid_envio"]) > 0
        multiplier = int(fill["multiplicador"])
        assert multiplier == (100 if fill["contrato"] == fill["opcion_origen"] else 1)
        if multiplier == 1 and fill["motivo"] in ("Margin Call", "SETTLEMENT"):
            ticker = fill["contrato"]
            date = fill["hora_et"][:10].replace("-", "")
            key = (name, fill["opcion_origen"], date)
            if (ticker, date) in distributions and key not in accounted:
                dividend_cash[name, fill["opcion_origen"]] += fill_qty[name, ticker] * distributions[ticker, date]
                accounted.add(key)
        fill_qty[name, fill["contrato"]] += quantity
        fill_cash[name] -= multiplier * quantity * dollars(fill["precio"]) + fee
        fill_fees[name] += fee
    assert all(quantity == 0 for quantity in fill_qty.values())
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
        assert fees == dollars(row["fees"])
        # LEAN displays aggregate fees rounded to two decimals.
        assert abs(fees + dollars(stats["Fees"])) <= Decimal("0.005")
        assert fill_fees[row["brazo"]] == fees
        for op in trades:
            assert dividend_cash[row["brazo"], op["contrato"]] == dollars(op["dividendos"])
        dividends = sum(dollars(op["dividendos"]) for op in trades)
        assert abs(fill_cash[row["brazo"]] + dividends - dollars(row["neto"])) <= Decimal("0.011")
        assert dollars(stats["Holdings"]) == dollars(stats["Unrealized"]) == 0
    print(f"{len(portfolios)} carteras y {sum(map(len, fills.values()))} operaciones conciliadas.")


if __name__ == "__main__":
    verify()
