"""Auditoría de Q. Uso: python Q.py resultado  (Python 3.10+, NumPy)."""

import argparse
import csv
from collections import Counter
from pathlib import Path

import numpy as np


PAIRS = (("V14-E", "Q"), ("A", "QA"), ("AP", "QAP"))
MONTHS = [f"{y}-{m:02d}" for y in range(2024, 2027) for m in range(1, 13)]


def load(folder, sample):
    arms = {name: {} for pair in PAIRS for name in pair}
    with (folder / f"detalle_{sample}.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["metodo"] not in arms:
                continue
            arm = arms[r["metodo"]]
            day = r["dia"]
            if day in arm or day[:7] not in MONTHS or r["muestra"] != sample:
                raise ValueError(f"Fecha duplicada o muestra inválida: {sample} {day}")
            if sample == "ex" and r["ticker"] == "NVDA":
                raise ValueError("NVDA en muestra excluida")
            for key in ("trade", "S", "entrada", "fin"):
                r[key] = int(r[key])
            for key in ("neto", "estres"):
                r[key] = float(r[key])
            if not r["trade"] and (r["neto"] or r["estres"]):
                raise ValueError(f"Resultado sin operación: {day}")
            arm[day] = r
    days = sorted(arms["V14-E"])
    if not days or any(set(days) != arm.keys() for arm in arms.values()):
        raise ValueError("Oportunidades desalineadas")
    return arms, days


def metrics(rows):
    values = [r["neto"] for r in rows if r["trade"]]
    path = np.cumsum([0, *values])
    dd = min(path - np.maximum.accumulate(path))
    return (len(values), sum(x > 0 for x in values), sum(values),
            min(values, default=0), sum(r["estres"] for r in rows), float(dd))


def bootstrap(delta, days, weights):
    monthly = np.zeros((36, 2))
    for day, row in zip(days, delta):
        monthly[MONTHS.index(day[:7])] += row
    draws = weights @ monthly
    return np.quantile(draws, [0.025, 0.975, 0.05 / 60], axis=0)


def compare(arms, days, base, test, weights):
    before = [arms[base][d] for d in days]
    after = [arms[test][d] for d in days]
    veto = []
    same = ("i", "ticker", "tipo", "S")
    execution = ("entrada", "fin", "neto", "estres")
    for a, b in zip(before, after):
        if any(a[k] != b[k] for k in same) or b["trade"] > a["trade"]:
            raise ValueError(f"Pareja inválida: {a['dia']}")
        if a["trade"] == b["trade"]:
            if any(a[k] != b[k] for k in execution):
                raise ValueError(f"Ejecución distinta: {a['dia']}")
        elif a["S"]:
            raise ValueError("Q alteró la selección inicial")
        else:
            veto.append(a)

    print(f"\n{test} frente a {base}  (n, ganan, neto, peor, estrés, drawdown)")
    for side in ("total", "call", "put"):
        def subset(rows):
            return [r for r in rows if side == "total" or r["tipo"] == side]

        old, new, cut = map(subset, (before, after, veto))
        gains = [r["neto"] for r in cut if r["neto"] > 0]
        losses = [r["neto"] for r in cut if r["neto"] < 0]
        print(side, metrics(old), "->", metrics(new),
              "delta neto/estrés", -sum(r["neto"] for r in cut),
              -sum(r["estres"] for r in cut),
              "vetos", len(cut), "ganadoras", len(gains), sum(gains),
              "perdedoras", len(losses), sum(losses))

    delta = np.array([[b[k] - a[k] for k in ("neto", "estres")]
                      for a, b in zip(before, after)])
    print("Sin mejor día incremental (por coste)", delta.sum(0) - delta.max(0))
    print("Aporte anual", {y: delta[[d.startswith(y) for d in days]].sum(0).tolist()
                             for y in ("2024", "2025", "2026")})
    lo, hi, limit = bootstrap(delta, days, weights)
    print("IC mensual 95% (neto, estrés)", lo, hi)
    if base == "V14-E":
        print("Límites inferiores Bonferroni (60)", limit)
    by_ticker = Counter()
    for r in veto:
        by_ticker[r["ticker"]] -= r["neto"]
    print("Aporte por símbolo", dict(sorted(by_ticker.items())))
    print("Ganadoras rechazadas (día, lado, símbolo, neto)",
          [(r["dia"], r["tipo"], r["ticker"], r["neto"])
           for r in veto if r["neto"] > 0])
    print("Rescates retenidos", metrics([r for r in after if not r["S"]]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resultado", type=Path)
    args = parser.parse_args()
    weights = np.random.default_rng(152912).multinomial(
        36, [1 / 36] * 36, size=50_000
    ).astype(float)
    for sample in ("all", "ex"):
        arms, days = load(args.resultado, sample)
        print("\nMuestra", sample, len(days), "oportunidades")
        for base, test in PAIRS:
            compare(arms, days, base, test, weights)
        # Referencia registrada para la cartera conjunta, sin atribuirla solo a Q.
        diff = np.array([[arms["QAP"][d][k] - arms["V14-E"][d][k]
                          for k in ("neto", "estres")] for d in days])
        print("QAP vs V14-E: delta, límites Bonferroni",
              diff.sum(0), bootstrap(diff, days, weights)[2])


if __name__ == "__main__":
    main()
