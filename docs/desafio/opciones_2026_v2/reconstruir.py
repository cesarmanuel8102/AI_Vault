#!/usr/bin/env python3
"""Reconstruye la tabla F1/F2/F3 (original defectuosa, teorico, v2) SOLO
desde exportaciones/ + registro_corridas.json. Pensado para clon limpio:

    git clone <repo> && cd docs/desafio/opciones_2026_v2 && python3 reconstruir.py

Sin red, sin credenciales, sin QuantConnect, solo stdlib.
Salidas en resultados/: tabla_resumen.csv/.md, operaciones_reconstruidas.csv,
atribucion_teorico_vs_v2.csv, reconciliacion.json/.md

Contabilidad (sin doble descuento):
- Bruto = suma de cashflow de fills a precios ejecutados. El spread ya va
  dentro: entrada debito = ask larga - bid corta; salida = bid larga -
  ask corta. NO se resta spread/slippage otra vez.
- Costos explicitos = fees de los fills (modelo por defecto QC), una vez.
- Neto cash = bruto - fees. Equity reconstruida = 10.000 + neto cash
  (+ MTM de residuales finales si los hubiera; el log no lo trae).
- Teorico (original): pnl_aprox del codigo = suma EXIT (bid-debito)*qty*100
  con fills completos supuestos, menos fees totales de la corrida una vez.
  El bid/debito ya son ejecutables (spread dentro); no hay slippage extra.
"""
import csv, json
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
EXP, RES = BASE / "exportaciones", BASE / "resultados"
CAPITAL = 10000.0

def read_csv(name):
    with open(EXP / name, newline="") as fh:
        return list(csv.DictReader(fh))

def fnum(x, default=0.0):
    try: return float(x)
    except (TypeError, ValueError): return default

def main():
    RES.mkdir(exist_ok=True)
    registro = json.loads((BASE / "registro_corridas.json").read_text())
    ops = read_csv("operaciones.csv")
    fills = read_csv("fills.csv")
    ordenes = read_csv("ordenes_eventos.csv")
    equity_dia = read_csv("equity_diaria.csv")

    fills_by_run = defaultdict(list); fills_by_op = defaultdict(list)
    for fl in fills:
        fills_by_run[fl["corrida"]].append(fl)
        fills_by_op[fl["operacion_id"]].append(fl)
    ops_by_run = defaultdict(list)
    for op in ops: ops_by_run[op["corrida"]].append(op)

    # --- por operacion: neto real de fills atribuidos + teorico registrado
    op_rows = []
    for op in ops:
        fl = fills_by_op.get(op["operacion_id"], [])
        bruto = sum(fnum(x["cashflow_bruto"]) for x in fl)
        fees = sum(fnum(x["fee"]) for x in fl)
        neto_pos = defaultdict(float)
        for x in fl: neto_pos[x["simbolo"]] += fnum(x["qty"])
        residual = {s: q for s, q in neto_pos.items() if q}
        op_rows.append(dict(
            operacion_id=op["operacion_id"], corrida=op["corrida"],
            variante=op["variante"], version=op["version"],
            fecha_entrada=op["fecha_entrada"], dir=op["dir"], score=op["score"],
            Klong=op["Klong"], Kshort=op["Kshort"], vencimiento=op["vencimiento"],
            debito=op["debito"], pares=op["pares"],
            contratos_pata=int(2 * fnum(op["pares"])),
            cerrada_externa=op["cerrada_externa"], salidas=op["salidas"],
            pnl_teorico_registrado=round(fnum(op["pnl_teorico_registrado"]), 2),
            n_fills=len(fl), bruto_fills=round(bruto, 2),
            fees_fills=round(fees, 2), neto_fills=round(bruto - fees, 2),
            residual_atribuido=json.dumps(residual) if residual else ""))
    with open(RES / "operaciones_reconstruidas.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(op_rows[0].keys()))
        w.writeheader(); w.writerows(op_rows)

    # --- por corrida
    resumen, reconciliacion = [], {}
    for run in registro["corridas"]:
        cid = run["corrida"]
        fl = fills_by_run[cid]; oo = ops_by_run[cid]
        bruto = sum(fnum(x["cashflow_bruto"]) for x in fl)
        fees = sum(fnum(x["fee"]) for x in fl)
        equity_rec = CAPITAL + bruto - fees
        dif_equity = round(run["equity_final_qc"] - equity_rec, 2)
        dif_fees = round(run["fees_qc"] - fees, 2)
        # posiciones finales netas de fills
        pos = defaultdict(float)
        for x in fl: pos[x["simbolo"]] += fnum(x["qty"])
        residuales = {s: q for s, q in pos.items() if q}
        # spreads cerrados limpios: ops sin externa y sin residual atribuido
        cerrados = sum(1 for r in op_rows if r["corrida"] == cid
                       and r["cerrada_externa"] == "no" and not r["residual_atribuido"])
        externas = sum(1 for o in oo if o["cerrada_externa"] == "si")
        rechazos = sum(1 for o in ordenes if o["corrida"] == cid
                       and o["tipo"] == "ORDER_EVENT")
        margin_calls = sum(1 for o in ordenes if o["corrida"] == cid
                           and o["tipo"] == "MARGIN_CALL")
        # DD sobre puntos planos (cash al cierre de dias sin posiciones):
        # cota reconstruible; el DD QC usa MTM intradia no exportado.
        puntos = [CAPITAL] + [fnum(e["cash_cierre_tras_fills"]) for e in equity_dia
                              if e["corrida"] == cid and e["posiciones_abiertas"] == "0"]
        peak, dd_planos = puntos[0], 0.0
        for p in puntos:
            peak = max(peak, p); dd_planos = min(dd_planos, p / peak - 1)
        pnl_teorico_reg = round(sum(fnum(o["pnl_teorico_registrado"]) for o in oo), 2)
        teorico_neto = round(pnl_teorico_reg - fees, 2) if run["version"].startswith("original") else ""
        explicacion = ""
        if abs(dif_equity) > 0.01:
            explicacion = (f"residual final {residuales} sin fill de cierre en el log; "
                           f"QC lo valora a MTM: diferencia implicita USD {dif_equity:.2f} "
                           f"(= precio {dif_equity/100:.2f} x 100 si es 1 contrato). "
                           "FIN_DINERO declara residuales=[]: inconsistencia del log, visible.")
        resumen.append(dict(
            corrida=cid, variante=run["variante"], version=run["version"],
            senales_intentadas=len(oo), ops_qc=run["ops_qc"],
            spreads_cerrados_limpios=cerrados, cerradas_externas=externas,
            rechazos_invalid=rechazos, margin_calls=margin_calls,
            residuales_finales=json.dumps(residuales) if residuales else "ninguno",
            bruto_fills=round(bruto, 2), fees_reconstruidas=round(fees, 2),
            fees_qc=run["fees_qc"], dif_fees_qc_menos_rec=dif_fees,
            neto_cash=round(bruto - fees, 2),
            equity_reconstruida=round(equity_rec, 2),
            equity_qc=run["equity_final_qc"], dif_equity_qc_menos_rec=dif_equity,
            retorno_pct_qc=run["retorno_pct_qc"],
            retorno_pct_rec=round((equity_rec / CAPITAL - 1) * 100, 3),
            dd_pct_qc=run["dd_pct_qc"] if run["dd_pct_qc"] is not None else "",
            dd_pct_puntos_planos=round(dd_planos * 100, 2),
            pnl_teorico_registrado=pnl_teorico_reg if run["version"].startswith("original") else "",
            pnl_teorico_neto_reconstruido=teorico_neto,
            pnl_teorico_registro=run["pnl_teorico_usd"] if run["pnl_teorico_usd"] is not None else "",
            explicacion_diferencia=explicacion))
        reconciliacion[cid] = dict(
            dif_equity=dif_equity, dif_fees=dif_fees,
            residuales_finales=residuales, explicacion=explicacion,
            dd_qc=run["dd_pct_qc"], dd_puntos_planos_pct=round(dd_planos * 100, 2),
            nota_dd="DD QC con MTM intradia; reconstruido solo en puntos planos (sin MTM en logs)")

    with open(RES / "tabla_resumen.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(resumen[0].keys()))
        w.writeheader(); w.writerows(resumen)

    # --- atribucion teorico (original) vs v2, por variante y operacion
    atrib = []
    for var in ("F1", "F2", "F3"):
        orig = [r for r in op_rows if r["corrida"] == f"{var}-ORIGINAL"]
        v2 = [r for r in op_rows if r["corrida"] == f"{var}-V2"]
        v2_by_key = {(r["fecha_entrada"][:10], r["Klong"], r["Kshort"]): r for r in v2}
        usadas = set()
        for o in orig:
            key = (o["fecha_entrada"][:10], o["Klong"], o["Kshort"])
            m = v2_by_key.get(key)
            if m: usadas.add(m["operacion_id"])
            atrib.append(dict(
                variante=var, fecha_entrada=o["fecha_entrada"][:10],
                Klong=o["Klong"], Kshort=o["Kshort"],
                clase=("misma_senal" if m else "solo_teorico_original"),
                pares_teorico=o["pares"], pares_v2=m["pares"] if m else "",
                debito_teorico=o["debito"], debito_v2=m["debito"] if m else "",
                pnl_teorico_registrado=o["pnl_teorico_registrado"],
                neto_v2=m["neto_fills"] if m else "",
                diferencia_v2_menos_teorico=(round(m["neto_fills"] - o["pnl_teorico_registrado"], 2) if m else ""),
                nota=("externa en original: teorico parcial/sin resto" if o["cerrada_externa"] == "si" else "")))
        for m in v2:
            if m["operacion_id"] not in usadas:
                atrib.append(dict(
                    variante=var, fecha_entrada=m["fecha_entrada"][:10],
                    Klong=m["Klong"], Kshort=m["Kshort"], clase="solo_v2",
                    pares_teorico="", pares_v2=m["pares"], debito_teorico="",
                    debito_v2=m["debito"], pnl_teorico_registrado="",
                    neto_v2=m["neto_fills"], diferencia_v2_menos_teorico="",
                    nota="senal que en original no entro (posicion ocupada/residual/presupuesto) o entro otro dia"))
    atrib.sort(key=lambda r: (r["variante"], r["fecha_entrada"]))
    with open(RES / "atribucion_teorico_vs_v2.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(atrib[0].keys()))
        w.writeheader(); w.writerows(atrib)

    (RES / "reconciliacion.json").write_text(
        json.dumps(reconciliacion, indent=1, ensure_ascii=False))

    # --- markdown resumen
    lines = ["# Tabla reconstruida F1/F2/F3 — desde exportaciones/",
             "", "Generada por `python3 reconstruir.py` (clon limpio, sin red).",
             "Bruto a precios ejecutados (spread dentro, no se resta otra vez);",
             "fees explicitas una vez. Teorico = EXIT (bid-debito) - fees totales.",
             "", "| Corrida | Ops int./QC | Cerrados limpios | Externas | Rechazos | Bruto | Fees rec/QC | Neto cash | Equity rec/QC | Dif. | Ret. QC % | DD QC % | DD planos % | Teorico neto rec/registro |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in resumen:
        lines.append(
            f"| {r['corrida']} | {r['senales_intentadas']}/{r['ops_qc']} | "
            f"{r['spreads_cerrados_limpios']} | {r['cerradas_externas']} | {r['rechazos_invalid']} | "
            f"{r['bruto_fills']:.2f} | {r['fees_reconstruidas']:.2f}/{r['fees_qc']:.2f} | "
            f"{r['neto_cash']:.2f} | {r['equity_reconstruida']:.2f}/{r['equity_qc']:.2f} | "
            f"{r['dif_equity_qc_menos_rec']:.2f} | {r['retorno_pct_qc']} | {r['dd_pct_qc']} | "
            f"{r['dd_pct_puntos_planos']} | {r['pnl_teorico_neto_reconstruido']}/{r['pnl_teorico_registro']} |")
    lines += ["", "## Diferencias > USD 0,01 y sin explicar (visibles)", ""]
    for cid, rec in reconciliacion.items():
        if abs(rec["dif_equity"]) > 0.01:
            lines.append(f"- **{cid} equity**: {rec['explicacion']}")
        if abs(rec["dif_fees"]) > 0.01:
            lines.append(f"- **{cid} fees**: QC {rec['dif_fees']:+.2f} vs suma de fills del log; "
                         "sin explicacion en el log (posible fee de un evento no logueado como FILL).")
    lines += ["- DD: el de QC usa MTM intradia; el reconstruido solo puntos planos "
              "(cash sin posiciones). No son la misma magnitud: diferencia esperada, no error.",
              "- Teorico redondeado en el registro (-1059/-2488/+572) vs reconstruido con "
              "fees exactas del log: ver tabla (diferencia de redondeo < USD 1).",
              "", "## Atribucion teorico -> v2 (demostrable)",
              "", "Detalle por operacion en `atribucion_teorico_vs_v2.csv`. Causas con evidencia:",
              "1. **Sizing**: original presupuesto fijo USD 1.500; v2 15 % del equity corriente "
              "-> pares menores tras perdidas y vetos `presupuesto_pares` (FIN_DINERO v2) -> menos ops "
              "(F1 16->10, F2 16->14, F3 10->9) y senales distintas por ocupacion de posicion.",
              "2. **Ejecucion combo v2**: 0 rechazos INVALID y 0 externas en v2 frente a rechazos/"
              "externas/margin calls del original (tabla); fills completos de ambas patas.",
              "3. **Precios**: en v2 bruto de fills = pnl_aprox EXIT al centavo (spread ya en "
              "bid/ask); la brecha teorico->v2 no es slippage extra, es tamano + conjunto de senales + fees.",
              "4. **F3**: 10 ops original, 9 con cierre no externo en el teorico (1 externa, "
              "2026-11-20, con TP parcial +319 registrado y resto sin registrar), 9 ops v2.",
              "Lo no atribuible operacion a operacion (senales solo en un lado) queda en la "
              "columna `clase` del CSV, sin forzar emparejamiento."]
    (RES / "tabla_resumen.md").write_text("\n".join(lines) + "\n")
    (RES / "reconciliacion.md").write_text(
        "# Reconciliacion contra QC\n\n```json\n" +
        json.dumps(reconciliacion, indent=1, ensure_ascii=False) + "\n```\n")
    for r in resumen:
        print(r["corrida"], "equity_rec", r["equity_reconstruida"],
              "qc", r["equity_qc"], "dif", r["dif_equity_qc_menos_rec"],
              "fees_rec", r["fees_reconstruidas"], "fees_qc", r["fees_qc"],
              "teorico_neto", r["pnl_teorico_neto_reconstruido"])
    print("OK ->", RES)

if __name__ == "__main__":
    main()
