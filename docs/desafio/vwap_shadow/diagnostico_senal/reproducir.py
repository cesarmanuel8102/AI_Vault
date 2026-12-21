"""Replay del diagnóstico 2026 con barras reales Massive sin ajustar (CSV mensual)."""
import argparse
import calendar
import csv
import hashlib
import json
import os
import tempfile
import time
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from math import floor
from pathlib import Path
from statistics import mean
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import exchange_calendars as xc

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "codigo"))
from senales import Barra, Controles, ET, MIN, PASO, Sesion, costes_nbbo


def descargar(etf, datos_dir):
    """Completar meses ausentes desde el endpoint oficial. Conservar los CSV existentes."""
    token = os.environ.get("MASSIVE_API_KEY")
    if not token:
        raise ValueError("falta MASSIVE_API_KEY")
    for mes in range(1, 13):
        ruta = datos_dir / f"{etf}{mes:02}.csv"
        if ruta.exists():
            continue
        ultimo = 19 if mes == 12 else calendar.monthrange(2026, mes)[1]
        prefijo = f"2026-{mes:02}-"
        url = (f"https://api.massive.com/v2/aggs/ticker/{etf}/range/5/minute/"
               f"{prefijo}01/{prefijo}{ultimo}?adjusted=false&sort=asc&limit=50000")
        req = Request(url, headers={"Authorization": f"Bearer {token}"})
        for intento in range(5):
            try:
                with urlopen(req, timeout=45) as respuesta:
                    contenido = json.load(respuesta)
                break
            except HTTPError as exc:
                if exc.code != 429 or intento == 4:
                    raise
                time.sleep(60)
        if (contenido.get("ticker") != etf or contenido.get("adjusted") is not False
                or contenido.get("next_url") or not contenido.get("results")):
            raise ValueError(f"respuesta incompleta o inesperada para {ruta.name}")
        with tempfile.NamedTemporaryFile(dir=datos_dir, delete=False) as tmp:
            temporal = Path(tmp.name)
        try:
            with temporal.open("w", encoding="ascii", newline="") as f:
                escritor = csv.writer(f, lineterminator="\n")
                escritor.writerow(("t","o","h","l","c","v"))
                for fila in contenido["results"]:
                    t = datetime.fromtimestamp(fila["t"]/1000, timezone.utc).astimezone(ET)
                    if (9,30) <= (t.hour,t.minute) < (16,0):
                        escritor.writerow([fila[k] for k in ("t","o","h","l","c","v")])
            temporal.replace(ruta)
        finally:
            temporal.unlink(missing_ok=True)


def cargar(etf, datos_dir):
    barras = defaultdict(dict)
    fuentes = {}
    for mes in range(1, 13):
        ruta = datos_dir / f"{etf}{mes:02}.csv"
        if not ruta.is_file():
            continue
        fuentes[ruta.name] = hashlib.sha256(ruta.read_bytes()).hexdigest()
        with ruta.open(encoding="utf8", newline="") as f:
            for fila in csv.DictReader(f):
                t = datetime.fromtimestamp(int(fila["t"])/1000, timezone.utc).astimezone(ET)
                if t.year != 2026 or t.month != mes:
                    raise ValueError(f"{ruta.name}: fecha inesperada {t}")
                dia = barras[t.date()]
                if t in dia:
                    dia[t] = None  # Slot ambiguo, no elegir una revisión.
                else:
                    dia[t] = Barra(t, *(float(fila[k]) if fila[k] else None
                                        for k in ("o", "h", "l", "c", "v")))
    return barras, fuentes


def medir(r, barras):
    e = datetime.fromisoformat(r["E"])
    ini, fin = (barras.get(t) for t in (e, e+60*MIN))
    res = dict(metodo="bar_proxy", etf_estado="capture_failure",
               retorno_pb=None, costes=None, bil_estado="capture_failure")
    if r["tipo"] == "VWAP":
        res["vertical_estado"] = "capture_failure"
    if not (ini and fin) or ini.error() or fin.error():
        return res
    d = r["d"]
    res.update(apertura_E=ini.o, apertura_salida=fin.o,
               retorno_pb=d*(fin.o/ini.o-1)*10000)
    if d == -1:
        res["etf_estado"] = "borrow_unverified"
        return res
    def cotizacion(mid):
        return [(mid*(1-.0001), mid*(1+.0001))]
    inicio, final = cotizacion(ini.o), cotizacion(fin.o)
    cantidad = floor(10000/inicio[0][1])
    res["costes"] = costes_nbbo(inicio, final, cantidad, d)
    res["etf_estado"] = "bar_proxy_sin_yield"
    return res


def jsonl(nombre, filas):
    with nombre.open("w", encoding="utf8", newline="\n") as f:
        for fila in filas:
            f.write(json.dumps(fila, ensure_ascii=False, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--datos', type=Path, required=True)
    parser.add_argument('--descargar', action='store_true', help='obtener los meses ausentes de Massive')
    args = parser.parse_args()
    if not args.datos.is_dir():
        parser.error('se requiere el directorio privado con los CSV mensuales')
    calendario = xc.get_calendar("XNYS").schedule.loc["2026-01-01":"2026-12-19"]
    sesiones, registros, fuentes = [], [], {}
    cobertura = {}
    for etf in ("SPY", "IWM"):
        if args.descargar:
            descargar(etf, args.datos)
        datos, manifiesto = cargar(etf, args.datos)
        fuentes.update(manifiesto)
        fifo = Controles(etf)
        eventos = {}
        for fecha, horario in calendario.iterrows():
            dia = fecha.date()
            fifo.abrir(dia)
            cierre = horario["close"].to_pydatetime().astimezone(ET)
            motor = Sesion(etf, dia, cierre.time())
            t = motor.siguiente
            slots = datos.get(dia, {})
            esperadas = int((cierre-t)/PASO)
            conteos = Counter()
            incidencias = []
            validas = 0
            del_dia = []
            rejilla = {t+j*PASO for j in range(esperadas)}
            extras = {marca for marca in slots if t <= marca < cierre} - rejilla
            for t in sorted(rejilla | extras):
                if t in extras:
                    incidencias.append([t.isoformat(), "fuera_de_rejilla"])
                    motor.fallo("fuera_de_rejilla", t)
                    continue
                barra = slots.get(t)
                error = (barra.error() if barra else
                         "barra_duplicada" if t in slots else "barra_ausente")
                if error:
                    incidencias.append([t.isoformat(), error])
                    motor.fallo(error)
                else:
                    validas += 1
                    for r in motor.ingerir(barra, observado=t+PASO):
                        enlace = fifo.registrar(r)
                        conteos[r["tipo"]] += 1
                        if r["tipo"] == "VWAP":
                            r["control_id"] = None
                            eventos[r["id"]] = r
                        if r["tipo"] == "CONTROL":
                            r["event_id"] = enlace
                            if enlace:
                                eventos[enlace]["control_id"] = r["id"]
                        del_dia.append(r)
            motor.finalizar()
            for r in del_dia:
                if r["tipo"] in ("VWAP", "CONTROL"):
                    r.update(medir(r, slots))
            registros.extend(del_dia)
            sesiones.append(dict(etf=etf, dia=dia.isoformat(), cierre=cierre.isoformat(),
                                 esperadas=esperadas, validas=validas, prefijo=len(motor.puntos),
                                 incidencias=incidencias, estados=motor.conteos, registros=conteos))
        for r in eventos.values():
            r["emparejamiento"] = "asignado" if r["control_id"] else "control_missing"
        ss = [s for s in sesiones if s["etf"] == etf]
        cobertura[etf] = dict(sesiones=len(ss), completas=sum(not s["incidencias"] for s in ss),
                              esperadas=sum(s["esperadas"] for s in ss),
                              validas=sum(s["validas"] for s in ss))
    for r in registros:
        r["periodo"] = "diagnostico_2026"
    jsonl(args.datos / "sesiones.jsonl", sesiones)
    jsonl(args.datos / "registros.jsonl", registros)
    eventos = [r for r in registros if r["tipo"] == "VWAP"]
    controles = {r["id"]: r for r in registros if r["tipo"] == "CONTROL"}
    pares = [(r["retorno_pb"], controles[r["control_id"]]["retorno_pb"])
             for r in eventos if r["control_id"]]
    diferencias = [ev-ctrl for ev, ctrl in pares if ev is not None and ctrl is not None]
    retornos = [r["retorno_pb"] for r in eventos if r["retorno_pb"] is not None]
    resumen = dict(periodo="diagnostico_2026", calendario=f"XNYS exchange_calendars {xc.__version__}",
                   eventos_medibles=len(retornos), retorno_medio_pb=mean(retornos) if retornos else None,
                   eventos_sin_rv60=sum(r["rv60"] is None for r in eventos),
                   candidatos_sin_rv60=sum(r["rv60"] is None for r in controles.values()),
                   fraccion_emparejada=len(pares)/len(eventos) if eventos else None,
                   control_missing=len(eventos)-len(pares),
                   cobertura=cobertura, registros=Counter(r["tipo"] for r in registros),
                   eventos_por_etf=Counter(r["etf"] for r in eventos),
                   dias_con_evento=len({r["E"][:10] for r in eventos}),
                   emparejados=len(pares), pares_medibles=len(diferencias),
                   diferencia_media_pb=mean(diferencias) if diferencias else None,
                   estado_etf_eventos=Counter(r["etf_estado"] for r in eventos),
                   sha256_csv=fuentes)
    (AQUI / "resumen.json").write_text(json.dumps(resumen, indent=2)+"\n", encoding="utf8")
    print(json.dumps({k:v for k,v in resumen.items() if k != "sha256_csv"}, indent=2))


if __name__ == "__main__":
    main()
