#!/usr/bin/env python3
"""Parsea los logs QC descargados (6 corridas F1/F2/F3 original+v2) a
exportaciones/ en CSV/JSON. Solo procedencia: reconstruir.py NO necesita
los logs, trabaja desde exportaciones/ (clon limpio).

Uso: python3 exportar_logs.py <dir_logs>   # p.ej. ~/workspace/browser_downloads/sess-2279982331
Sin credenciales ni datos de cuenta: los logs solo contienen salida del
algoritmo propio y eventos de orden de la corrida.
"""
import csv, json, re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "exportaciones"

# corrida -> (variante, version, backtest_id_prefijo)
RUNS = {
    "b4c0efb6": ("F1", "original"), "79d4c824": ("F2", "original"),
    "05e45eaa": ("F3", "original"), "c99aad53": ("F1", "v2"),
    "2147c532": ("F2", "v2"), "8832699f": ("F3", "v2"),
}
TS = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (.*)$")
FILL = re.compile(r"^FILL \S+ \S+ (SPY|IWM)(\s+\d{6}[CP]\d{8})? qty=(-?[\d.]+) px=([\d.]+) fee=([\d.]+)(.*)$")
KV = re.compile(r"(\w+)=([^\s]+)")

def occ(ticker, exp, right, strike):
    y, m, d = exp.split("-")
    return f"{ticker}{y[2:]}{m}{d}{right}{int(round(float(strike)*1000)):08d}"

def parse_file(path):
    lines = path.read_text(errors="replace").splitlines()
    bt = None
    for L in lines:
        m = re.search(r"Launching analysis for ([0-9a-f]{32})", L)
        if m: bt = m.group(1)
    if not bt or bt[:8] not in RUNS:
        raise SystemExit(f"Log no reconocido: {path}")
    variante, version = RUNS[bt[:8]]
    run = f"{variante}-{version.upper()}"
    eventos, senales, fills, ordenes, operaciones = [], [], [], [], []
    op_seq = 0; current = None; ops_by_symbol = {}
    cash = 10000.0; fees_acum = 0.0; posiciones = {}
    pos_rows, equity_dia = [], {}
    for seq, L in enumerate(lines, 1):
        m = TS.match(L)
        if not m: continue
        ts, rest = m.group(1), m.group(2)
        tipo = rest.split(" ", 1)[0]
        ev = dict(corrida=run, variante=variante, version=version,
                  backtest_id=bt, seq=seq, timestamp=ts, tipo=tipo,
                  operacion_id="", simbolo="", qty="", px="", fee="",
                  motivo="", detalle=rest)
        # --- ENTRY: crea operacion; los fills de entrada la preceden en el
        # log con el mismo timestamp y se reasignan abajo por simbolo.
        if tipo == "ENTRY":
            kv = dict(KV.findall(rest))
            op_seq += 1
            oid = f"{run}-{op_seq:02d}"
            ticker = "IWM" if variante == "F2" else "SPY"
            right = "C" if kv["dir"] == "1" else "P"
            sym_long = occ(ticker, kv["exp"], right, kv["Klong"])
            sym_short = occ(ticker, kv["exp"], right, kv["Kshort"])
            current = oid
            op = dict(operacion_id=oid, corrida=run, variante=variante,
                      version=version, fecha_entrada=ts, dir=kv["dir"],
                      score=kv["score"], spot=kv["spot"], Klong=kv["Klong"],
                      Kshort=kv["Kshort"], vencimiento=kv["exp"],
                      debito=kv["debito"], ancho=kv["ancho"],
                      pares=kv["pares"], paired=kv.get("paired", ""),
                      equity_entrada=kv.get("equity", ""),
                      presupuesto=kv.get("presupuesto", ""),
                      spread_larga=kv.get("spread_larga", ""),
                      spread_corta=kv.get("spread_corta", ""),
                      bb_w=kv.get("bb_w", ""), bb_med=kv.get("bb_med", ""),
                      simbolo_larga=sym_long, simbolo_corta=sym_short,
                      salidas="", cerrada_externa="no",
                      pnl_teorico_registrado=0.0)
            operaciones.append(op)
            ops_by_symbol[sym_long] = oid; ops_by_symbol[sym_short] = oid
            senales.append({k: op[k] for k in
                            ("operacion_id","corrida","variante","version",
                             "fecha_entrada","dir","score","spot","Klong",
                             "Kshort","vencimiento","debito","ancho","pares",
                             "paired","equity_entrada","presupuesto",
                             "spread_larga","spread_corta","bb_w","bb_med")})
            ev["operacion_id"] = oid
            # reasigna fills de entrada (mismo ts, aun sin operacion)
            for f in fills:
                if not f["operacion_id"] and f["timestamp"] == ts:
                    f["operacion_id"] = oid; f["atribucion"] = "entrada"
            for e in eventos:
                if not e["operacion_id"] and e["timestamp"] == ts and e["tipo"] in ("FILL","ENTRY_OK"):
                    e["operacion_id"] = oid
        elif tipo == "FILL":
            fm = FILL.match(rest)
            if not fm: raise SystemExit(f"FILL no parseado {path}:{seq}: {L}")
            und, occpart, qty, px, fee, cola = fm.groups()
            qty, px, fee = float(qty), float(px), float(fee)
            es_opcion = bool(occpart)
            simbolo = und + (occpart.strip() if occpart else "")
            mult = 100 if es_opcion else 1
            cashflow = -qty * px * mult
            cash += cashflow - fee; fees_acum += fee
            posiciones[simbolo] = posiciones.get(simbolo, 0) + qty
            qcc = "QCC" in cola
            if qcc and es_opcion and px == 0: clase = "vencimiento_sin_valor"
            elif qcc and not es_opcion: clase = "asignacion_ejercicio_subyacente"
            elif qcc: clase = "qcc_opcion"
            elif es_opcion: clase = "opcion"
            else: clase = "subyacente"
            oid = ops_by_symbol.get(simbolo, "")
            atrib = "simbolo_pata" if oid else ""
            if not oid and not es_opcion:
                oid = current or ""; atrib = "heuristica_subyacente_ultima_op"
            ev.update(operacion_id=oid, simbolo=simbolo, qty=qty, px=px, fee=fee)
            fills.append(dict(corrida=run, variante=variante, version=version,
                              seq=seq, timestamp=ts, operacion_id=oid,
                              atribucion=atrib, simbolo=simbolo,
                              subyacente=und, es_opcion="si" if es_opcion else "no",
                              clase=clase, qty=qty, px=px, fee=fee,
                              cashflow_bruto=round(cashflow, 2),
                              cash_tras_fill=round(cash, 2)))
            pos_rows.append(dict(corrida=run, timestamp=ts, seq=seq,
                                 simbolo=simbolo, cantidad=posiciones[simbolo],
                                 cash_tras_fill=round(cash, 2),
                                 fees_acumuladas=round(fees_acum, 2)))
            equity_dia[ts[:10]] = dict(corrida=run, fecha=ts[:10],
                                       cash_cierre_tras_fills=round(cash, 2),
                                       fees_acumuladas=round(fees_acum, 2),
                                       posiciones_abiertas=sum(1 for v in posiciones.values() if v),
                                       equity_qc_conocida="",
                                       nota="cash sin MTM: el log no trae equity diaria marcada")
        elif tipo in ("EXIT", "EXIT_INTENTO"):
            kv = dict(KV.findall(rest))
            ev.update(operacion_id=current or "", motivo=kv.get("motivo",""),
                      qty=kv.get("qty",""))
            op = next((o for o in operaciones if o["operacion_id"] == current), None)
            if op is not None:
                op["salidas"] = (op["salidas"] + ";" if op["salidas"] else "") + \
                    f"{ts} {kv.get('motivo','')} qty={kv.get('qty','')} bid={kv.get('bid','')}"
                if tipo == "EXIT" and kv.get("bid") not in (None, "None"):  # pnl_aprox original
                    op["pnl_teorico_registrado"] = round(
                        op["pnl_teorico_registrado"] +
                        (float(kv["bid"]) - float(kv["debito"])) * float(kv["qty"]) * 100, 2)
            ordenes.append(dict(corrida=run, seq=seq, timestamp=ts, tipo=tipo,
                                operacion_id=current or "", simbolo="",
                                estado="intento", motivo=kv.get("motivo",""),
                                detalle=rest))
        elif tipo in ("EXIT_VERIFICADA","ENTRY_OK","ENTRY_RECHAZADA","ENTRY_PARCIAL",
                      "EXIT_RECHAZADA","EXIT_PARCIAL_DESPAREJADA",
                      "RESIDUAL_DESPAREJADO","RESIDUAL_APLANADO",
                      "RESIDUAL_OPCION_CLEANUP","ASSIGNMENT_CLEANUP",
                      "POS_CERRADA_EXTERNA","POS_CERRADA_EXTERNA_VERIFICADA"):
            ev["operacion_id"] = current or ""
            if tipo.startswith("POS_CERRADA"):
                op = next((o for o in operaciones if o["operacion_id"] == current), None)
                if op is not None: op["cerrada_externa"] = "si"
            ordenes.append(dict(corrida=run, seq=seq, timestamp=ts, tipo=tipo,
                                operacion_id=current or "", simbolo="",
                                estado=tipo.lower(), motivo="", detalle=rest))
        elif tipo == "ORDER_EVENT":
            sm = re.search(r"ORDER_EVENT \S+ \S+ (\S+(?:\s+\d{6}[CP]\d{8})?) status=(\w+)", rest)
            simbolo = sm.group(1).replace(" ", "") if sm else ""
            ev.update(operacion_id=ops_by_symbol.get(simbolo, current or ""),
                      simbolo=simbolo, motivo=sm.group(2) if sm else "")
            ordenes.append(dict(corrida=run, seq=seq, timestamp=ts, tipo=tipo,
                                operacion_id=ev["operacion_id"], simbolo=simbolo,
                                estado=(sm.group(2) if sm else ""), motivo="rechazo_margen",
                                detalle=rest))
        elif tipo == "Order":  # Order Error: duplica el ORDER_EVENT INVALID
            ev.update(operacion_id=current or "", motivo="order_error_duplicado")
            ordenes.append(dict(corrida=run, seq=seq, timestamp=ts, tipo="ORDER_ERROR",
                                operacion_id=current or "", simbolo="",
                                estado="error", motivo="duplica_order_event_invalid",
                                detalle=rest))
        elif re.match(r"\d{2}/\d{2}/\d{4}", tipo):  # Executed MarginCallOrder
            ev.update(operacion_id=current or "", tipo="MARGIN_CALL",
                      motivo="margin_call")
            ordenes.append(dict(corrida=run, seq=seq, timestamp=ts, tipo="MARGIN_CALL",
                                operacion_id=current or "", simbolo="",
                                estado="ejecutada_por_margen", motivo="",
                                detalle=rest + " [no sumar: su fill ya va como FILL]"))
        elif tipo == "FIN_DINERO":
            kv = dict(KV.findall(rest))
            if equity_dia:
                last = sorted(equity_dia)[-1]
                equity_dia[last]["equity_qc_conocida"] = kv.get("equity", "")
        eventos.append(ev)
    return dict(eventos=eventos, senales=senales, fills=fills,
                ordenes=ordenes, operaciones=operaciones,
                posiciones=pos_rows, equity=list(equity_dia.values()))

def write_csv(name, rows):
    if not rows: return
    with open(OUT / name, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    OUT.mkdir(exist_ok=True)
    agg = {}
    for p in sorted(Path(sys.argv[1]).glob("*.txt")):
        r = parse_file(p)
        for k, v in r.items(): agg.setdefault(k, []).extend(v)
        print(p.name, {k: len(v) for k, v in r.items()})
    write_csv("eventos.csv", agg["eventos"])
    write_csv("senales.csv", agg["senales"])
    write_csv("fills.csv", agg["fills"])
    write_csv("ordenes_eventos.csv", agg["ordenes"])
    write_csv("operaciones.csv", agg["operaciones"])
    write_csv("posiciones.csv", agg["posiciones"])
    write_csv("equity_diaria.csv", agg["equity"])
    (OUT / "eventos.json").write_text(json.dumps(agg["eventos"], indent=1, ensure_ascii=False))
    (OUT / "operaciones.json").write_text(json.dumps(agg["operaciones"], indent=1, ensure_ascii=False))
    print("OK ->", OUT)

if __name__ == "__main__":
    main()
