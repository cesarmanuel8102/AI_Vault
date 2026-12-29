"""Comprueba la entrega pública sin conexiones. Ejecutar con Python 3.11."""
import csv
from collections import defaultdict
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def digest(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()

def read(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")

def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))

if not __debug__:
    raise SystemExit("Ejecutar sin -O")

files = {}
for line in read("SHA256.txt").splitlines():
    expected, name = line.split("  ", 1)
    assert name not in files and digest(name) == expected, name
    files[name] = expected
inv = rows("INVENTARIO.csv")
assert len(set(r["fuente"] for r in inv)) == len(inv) == 780
for r in inv:
    if r["publicado"]:
        assert r["publicado"] in files, r["fuente"]
    if r["tratamiento"] == "original":
        assert files[r["publicado"]] == r["sha256_fuente"], r["fuente"]
for v in range(4,16):
    for name in ("PROTOCOLO.md","resultado/INFORME.md"):
        assert f"V{v:02}/{name}" in files
qc = rows("QC.csv")
assert len(set(r["backtest"] for r in qc)) == len(qc) == 18
total_orders = 0
for r in qc:
    folder = r["version"] + "/"
    stem = folder + r["brazo"]
    identity = json.loads(read(stem+".id.json"))
    q = json.loads(read(stem+".qc.json"))
    for obj in (identity, q):
        assert str(obj["projectId"]) == r["proyecto"] and obj["backtestId"] == r["backtest"], stem
    assert r["url"] == "https://www.quantconnect.com/project/"+r["proyecto"]+"/"+r["backtest"]
    assert q["status"] == "Completed." and q["completed"], stem
    assert identity["protocol"].lower() == digest(folder+"PROTOCOLO.md"), stem
    assert identity["sha256"].lower() == digest(stem+".py"), stem
    for module, h in identity["modules"].items():
        assert digest(folder+module) == h.lower(), (stem,module)
    stats = q["statistics"]
    records = rows(stem+".ciclos.csv")
    n = sum(int(x["ordenes"]) for x in records)
    assert n == int(stats["Total Orders"]), stem
    assert all(float(x["bruto"])-float(x["comision"]) == float(x["neto"]) for x in records), stem
    assert sum(float(x["comision"]) for x in records) == n, stem
    assert sum(float(x["neto"]) for x in records) == float(stats["End Equity"])-10000, stem
    total_orders += n

base = "V15/resultado/"
detail = defaultdict(list)
for u in ("all","ex"):
    seen = set()
    for r in rows(base+"detalle_"+u+".csv"):
        assert r["muestra"] == u and (u == "all" or r["ticker"] != "NVDA")
        key = r["metodo"],r["dia"]
        assert key not in seen, key
        seen.add(key)
        if int(r["trade"]):
            detail[u,r["metodo"]].append(r)
summary = rows(base+"resumen.csv")
assert len(detail) == len(summary) == 52
for r in summary:
    key = r["muestra"],r["metodo"]
    trades = detail[key]
    pnl = [float(x["neto"]) for x in trades]
    wins = sum(v>0 for v in pnl)
    assert len(pnl) == int(r["op"]) and wins == int(r["gana"]), key
    assert abs(wins/len(pnl)-float(r["acierto"])) < 1e-8, key
    assert (sum(pnl),min(pnl),sum(float(t["estres"]) for t in trades)) == tuple(float(r[k]) for k in ("neto","peor","estres")), key
for version,method in (("V14","V14-E"),("V15","RQAP")):
    native = rows(f"{version}/{version}.ciclos.csv")
    assert sorted((r["contrato"],float(r["neto"])) for r in native) == sorted((r["contrato"],float(r["neto"])) for r in detail["all",method]), method

print("OK",len(files),"huellas,",len(inv),"fuentes, 12 versiones, 18 corridas QC,",total_orders,"órdenes simuladas,",len(summary),"carteras de V15")

