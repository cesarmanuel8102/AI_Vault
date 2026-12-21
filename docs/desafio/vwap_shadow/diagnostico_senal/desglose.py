"""Describe la posición ETF larga, antes del devengo residual de BIL."""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean


def paired_interval(events, controls):
    days = defaultdict(list)
    for event in events:
        control = controls.get(event["control_id"])
        if control and event["retorno_pb"] is not None and control["retorno_pb"] is not None:
            days[event["E"][:10]].append(event["retorno_pb"] - control["retorno_pb"])
    if not days:
        return {"n": 0}
    blocks = list(days.values())
    rng = random.Random(20261220)
    means = sorted(mean(v for block in rng.choices(blocks, k=len(blocks)) for v in block)
                   for _ in range(10000))
    return dict(n=sum(map(len, blocks)), dias=len(blocks),
                media_pb=mean(v for block in blocks for v in block),
                IC90_descriptivo_pb=[means[499], means[9499]],
                unidad_remuestreo="día del evento; resultados de los controles enlazados")


def summary(path):
    rows = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s]
    events = [r for r in rows if r["tipo"] == "VWAP" and r["periodo"] == "diagnostico_2026"]
    controls = {r["id"]: r for r in rows if r["tipo"] == "CONTROL" and r["periodo"] == "diagnostico_2026"}
    out = {}
    for x in (1, 2):
        measured = [c for r in events if r["d"] == 1 for c in (r["costes"] or []) if c["x"] == x]
        totals = {k: sum(c[k] for c in measured) for k in ("pnl_mid", "spread", "comisiones")}
        subtotal = totals["pnl_mid"] - totals["spread"] - totals["comisiones"]
        out[x] = dict(n=len(measured), **totals, subtotal_sin_bil=subtotal if measured else None,
                      media_usd_sin_bil=subtotal/len(measured) if measured else None)
    return dict(eventos=len(events), largos_ETF_proxy=out, pares=paired_interval(events, controls),
                pnl_integro_etf=None, pnl_integro_vertical=None, pnl_integro_bil=None)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("registros", type=Path)
    print(json.dumps(summary(p.parse_args().registros), indent=2, ensure_ascii=False, allow_nan=False))
