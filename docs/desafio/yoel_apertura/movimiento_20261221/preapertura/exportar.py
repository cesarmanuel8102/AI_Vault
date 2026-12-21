"""Guarda solo los resÃƒÂºmenes calculados dentro de QC."""
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parent


def write_csv(name, records):
    cols = list(dict.fromkeys(k for row in records for k in row))
    with (ROOT/name).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(records)


def main():
    source = json.loads((ROOT/"ids.json").read_text())
    ids = json.loads((ROOT/"analitica"/"ids.json").read_text())
    result = json.loads((ROOT/"analitica"/"resultado_qc.json").read_text())
    assert result["backtestId"] == ids["backtestId"] and result["completed"] and result["progress"] == 1
    assert not result.get("error") and not result["totalPerformance"]["closedTrades"]
    stats = result["runtimeStatistics"]
    initial = json.loads((ROOT/"analitica"/"resultado_inicial.json").read_text())["runtimeStatistics"]
    assert int(stats["Sessions exported"]) == 454 and int(stats["Symbol sessions"]) == 25424
    terms = ["apertura_abs_pb","apertura_exc_pb","apertura_firmado","apertura_neto_pb",
             "espera_abs_pb","espera_exc_pb","espera_firmado","espera_neto_pb","adelanto_pb"]
    assert stats["Archivo QC"] == "41378025/preapertura-v1/listas_por_fecha_ticker.csv"
    global_rows, annual, coverage, cross = [], [], [], []
    for group, total in [("ETF",2724), ("TOP50",22700)]:
        for arm in ["graf","conf","pre"]:
            def read(tag):
                pool = initial if tag in ("cobertura","cruce1030") else stats
                return json.loads(pool[f"Ensayo {group} {arm} {tag}"])
            counts = read("cobertura")
            assert sum(counts.values()) == total
            assert read("elegidos")[0][0] + read("resto")[0][0] == counts[""]
            for reason, n in counts.items():
                coverage.append(dict(grupo=group, lista=arm, estado=reason or "elegible", n=n))
            for subset in ["elegidos","resto","diferencial"]:
                values, counts_by_term = read(subset)
                if subset == "diferencial":
                    row = dict(zip(terms,values,strict=True))
                    row.update(zip(["dias_"+t for t in terms],counts_by_term,strict=True))
                else:
                    row = dict(zip(["n","dias"]+terms,values,strict=True))
                    row.update(zip(["n_"+t for t in terms],counts_by_term,strict=True))
                    extra = json.loads(stats[f"Ruptura y PnL {group} {arm}"])[subset]
                    row.update(zip(["sostiene","revierte","sin_cruce","sin_dato"],extra[:4],strict=True))
                    row["supera"]=row["sostiene"]+row["revierte"]
                    assert row["supera"]==row["sostiene"]+row["revierte"]
                    assert row["supera"]+row["sin_cruce"]+row["sin_dato"]==row["n"]
                    row.update(zip(["apertura_pnl_usd","espera_pnl_usd","comun_pnl_usd"],extra[4:],strict=True))
                global_rows.append(dict(grupo=group, lista=arm, conjunto=subset, **row))
            for year in ["2025","2026"]:
                for etiqueta,vals in zip(["resto","elegidos","diferencial"],read(year),strict=True):
                    data = dict(zip(terms[:4]+["adelanto_pb"],vals,strict=True))
                    annual.append(dict(grupo=group, lista=arm, periodo=year, conjunto=etiqueta, **data))
            row=read("cruce1030")
            assert row["elegidos"] == read("elegidos")[0][0]
            for hot in ["0","1"]:
                n, pb, nq, pnl = row[hot]
                cross.append(dict(grupo=group, lista=arm, elegido_0925=row["elegidos"],
                                  observado_1030=row["observados"], hot_1030=hot, n=n,
                                  firmado_1030_pb=pb, n_cotizacion=nq, pnl_medio_1030_usd=pnl))
    write_csv("resumen_global.csv",global_rows)
    write_csv("resumen_anual.csv",annual)
    write_csv("cobertura.csv",coverage)
    write_csv("cruce_1030.csv",cross)
    manifest = {k:stats[k] for k in ["Archivo QC",
                                      "Sessions exported","Symbol sessions"]}
    (ROOT/"archivos_qc.json").write_text(json.dumps(dict(fuente=source, analitica=ids, **manifest),indent=2),encoding="utf8")
    print(manifest)
    for r in global_rows:
        if r["conjunto"]=="diferencial":
            print(*(r.get(k) for k in ["grupo","lista","apertura_abs_pb","apertura_exc_pb","apertura_firmado",
                                       "apertura_neto_pb","dias_apertura_firmado"]))


if __name__ == "__main__":
    main()

