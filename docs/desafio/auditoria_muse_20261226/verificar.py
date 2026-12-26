"""Public reconciliation. Python 3.10+, standard library, no network or credentials."""
import csv
import hashlib
from decimal import Decimal
from pathlib import Path

BASE = Path(__file__).resolve().parent


def table(name):
    with (BASE / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, label):
    if not condition:
        raise ValueError(label)


def total(rows, field):
    return sum(Decimal(x[field]) for x in rows)


def main():
    for line in (BASE / "SHA256.txt").read_text(encoding="utf8").splitlines():
        digest, name = line.split("  ", 1)
        require(hashlib.sha256((BASE / name).read_bytes()).hexdigest() == digest, name)
    inv = table("inventario")
    qc = table("qc")
    require(len({r["path"] for r in inv}) == len(inv) == 393, "inventory")
    require(len(qc) == 113 and len({r["projectId"] for r in qc}) == 12, "QC")
    print("393 files, 113 listings, 12 QC projects")
    runs = table("matrix_corridas")
    events = table("matrix_fills")
    ids = {r["backtestId"] for r in qc if r["projectId"] == "41609854"}
    require(len({r["id"] for r in runs}) == len(runs) == 16, "runs")
    require(len(events) == 48, "episodes")
    for r in runs:
        sub = [e for e in events if e["bloque"] == r["bloque"]]
        require(r["id"] in ids, "unknown run")
        require(len(sub) == int(r["ejecutadas"]), "count")
        require(total(sub, "neto_QC") == Decimal(r["neto_QC"]), "net")
        require(total(sub, "cashflow_bruto") - total(sub, "neto_QC") == Decimal(r["fees_abs"]), "fees")
        require(total(sub, "doble_solo_comision") == Decimal(r["neto_duplicando_solo_fees"]), "fees x2")
    for length, label in [(5, "quarterly"), (6, "monthly")]:
        sub = [r for r in runs if len(r["bloque"]) == length]
        require(total(sub, "sesiones") == 252, "sessions")
        print(label, "episodes", total(sub, "ejecutadas"), "net USD", total(sub, "neto_QC"),
              "fees x2 USD", total(sub, "neto_duplicando_solo_fees"))
    v = table("vwap_estado")
    require(len(v) == 8 and all(x["senales"] == "None" for x in v), "VWAP")
    print("VWAP", total(v, "validas"), "/", total(v, "esperadas"), "bars")
    print("OK")


if __name__ == "__main__":
    main()
