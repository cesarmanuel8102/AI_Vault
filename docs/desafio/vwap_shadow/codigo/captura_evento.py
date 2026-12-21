#!/usr/bin/env python3
"""Captura, validación y agregación del registro shadow VWAP.

Solo lee/escribe CSV/JSON/Markdown locales. No envía órdenes, no se conecta
a IBKR ni a ningún broker y no importa librerías de trading.

Uso:
    python3 captura_evento.py validar  --registro ../registro_eventos.csv
    python3 captura_evento.py agregar  --registro ../registro_eventos.csv \
        --salida ../resultados/tabla_agregada.md
    python3 captura_evento.py capturar --registro ../registro_eventos.csv \
        --evento-json evento.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
TOL = 0.011  # tolerancia de redondeo a centavos (USD)

CAMPOS = [
    "event_id", "brazo", "multiplicador_costos", "fecha_hora_ET", "etf",
    "direccion", "control_id", "elegible", "ejecutable",
    "motivo_rechazo_codigo", "motivo_rechazo_detalle",
    "instrumento_descripcion", "vencimiento", "tipo_opcion",
    "strike_largo", "strike_corto", "contratos", "multiplicador_contrato",
    "capital_asignado_usd",
    "entrada_fecha_hora_ET", "entrada_precio", "entrada_bid", "entrada_ask",
    "entrada_quote_id", "entrada_fill_shadow_id",
    "salida_fecha_hora_ET", "salida_precio", "salida_bid", "salida_ask",
    "salida_quote_id", "salida_fill_shadow_id", "motivo_salida",
    "mov_fav_usd", "mov_adv_usd", "mov_fav_pct_capital", "mov_adv_pct_capital",
    "pnl_bruto_usd", "costos_base_usd", "costos_usd", "pnl_neto_usd",
    "bil_retorno_usd", "exceso_efectivo_usd",
    "fuente_cotizaciones", "notas",
]

BRAZOS = ("VWAP", "CONTROL")
ETFS = ("SPY", "IWM")
DIRECCIONES = ("LARGO", "CORTO")
MULTIPLICADORES = ("1", "2")
MOTIVOS_RECHAZO = (
    "NINGUNO", "NO_ELEGIBLE", "SIN_COTIZACION", "SPREAD_EXCESIVO",
    "PUERTA_NO_ENTRAR", "SIN_FILL_SHADOW", "DATOS_INCOMPLETOS", "OTRO",
)
TIPOS_OPCION = ("CALL", "PUT", "")

NUMERICOS = {
    "strike_largo", "strike_corto", "multiplicador_contrato",
    "capital_asignado_usd", "entrada_precio", "entrada_bid", "entrada_ask",
    "salida_precio", "salida_bid", "salida_ask", "mov_fav_usd", "mov_adv_usd",
    "mov_fav_pct_capital", "mov_adv_pct_capital", "pnl_bruto_usd",
    "costos_base_usd", "costos_usd", "pnl_neto_usd", "bil_retorno_usd",
    "exceso_efectivo_usd",
}
FECHAS_HORA = ("fecha_hora_ET", "entrada_fecha_hora_ET", "salida_fecha_hora_ET")


class ErrorValidacion(ValueError):
    pass


def _num(fila: dict, campo: str, ctx: str, requerido: bool = False):
    valor = (fila.get(campo) or "").strip()
    if valor == "":
        if requerido:
            raise ErrorValidacion(f"{ctx}: falta {campo}")
        return None
    try:
        return float(valor)
    except ValueError:
        raise ErrorValidacion(f"{ctx}: {campo} no es numérico: {valor!r}") from None


def _fecha_hora(valor: str, ctx: str, campo: str) -> datetime:
    try:
        dt = datetime.fromisoformat(valor)
    except ValueError:
        raise ErrorValidacion(
            f"{ctx}: {campo} no es ISO 8601: {valor!r}") from None
    if dt.tzinfo is None:
        raise ErrorValidacion(f"{ctx}: {campo} sin offset horario: {valor!r}")
    # El offset debe ser el de America/New_York en esa fecha (EST/EDT).
    esperado = dt.replace(tzinfo=None).replace(tzinfo=ET).utcoffset()
    if dt.utcoffset() != esperado:
        raise ErrorValidacion(
            f"{ctx}: {campo} offset {dt.utcoffset()} != ET {esperado}: {valor!r}")
    return dt


def validar_fila(fila: dict, ctx: str = "fila") -> None:
    desconocidos = set(fila) - set(CAMPOS)
    if desconocidos:
        raise ErrorValidacion(f"{ctx}: campos desconocidos {sorted(desconocidos)}")
    for campo in CAMPOS:
        fila.setdefault(campo, "")
        if fila[campo] is None:
            fila[campo] = ""
        fila[campo] = str(fila[campo]).strip()

    for campo in ("event_id", "brazo", "multiplicador_costos",
                  "fecha_hora_ET", "etf", "direccion", "control_id",
                  "elegible", "ejecutable", "motivo_rechazo_codigo"):
        if not fila[campo]:
            raise ErrorValidacion(f"{ctx}: falta {campo} (obligatorio)")
    if fila["brazo"] not in BRAZOS:
        raise ErrorValidacion(f"{ctx}: brazo inválido {fila['brazo']!r} {BRAZOS}")
    if fila["etf"] not in ETFS:
        raise ErrorValidacion(f"{ctx}: etf inválido {fila['etf']!r} {ETFS}")
    if fila["direccion"] not in DIRECCIONES:
        raise ErrorValidacion(
            f"{ctx}: direccion inválida {fila['direccion']!r} {DIRECCIONES}")
    if fila["multiplicador_costos"] not in MULTIPLICADORES:
        raise ErrorValidacion(
            f"{ctx}: multiplicador_costos debe ser 1 o 2: "
            f"{fila['multiplicador_costos']!r}")
    if fila["motivo_rechazo_codigo"] not in MOTIVOS_RECHAZO:
        raise ErrorValidacion(
            f"{ctx}: motivo_rechazo_codigo inválido "
            f"{fila['motivo_rechazo_codigo']!r} {MOTIVOS_RECHAZO}")
    if fila["tipo_opcion"] not in TIPOS_OPCION:
        raise ErrorValidacion(f"{ctx}: tipo_opcion inválido {fila['tipo_opcion']!r}")
    for campo in ("elegible", "ejecutable"):
        if fila[campo] not in ("0", "1"):
            raise ErrorValidacion(f"{ctx}: {campo} debe ser 0 o 1")
    elegible, ejecutable = fila["elegible"] == "1", fila["ejecutable"] == "1"
    if ejecutable and not elegible:
        raise ErrorValidacion(f"{ctx}: ejecutable=1 exige elegible=1")

    for campo in FECHAS_HORA:
        if fila[campo]:
            _fecha_hora(fila[campo], ctx, campo)
    if fila["vencimiento"]:
        try:
            datetime.strptime(fila["vencimiento"], "%Y-%m-%d")
        except ValueError:
            raise ErrorValidacion(
                f"{ctx}: vencimiento no es YYYY-MM-DD: {fila['vencimiento']!r}"
            ) from None
    nums = {c: _num(fila, c, ctx) for c in NUMERICOS}

    if ejecutable:
        if fila["motivo_rechazo_codigo"] != "NINGUNO":
            raise ErrorValidacion(
                f"{ctx}: ejecutable exige motivo_rechazo_codigo=NINGUNO")
        for campo in ("instrumento_descripcion", "vencimiento", "tipo_opcion",
                      "entrada_fecha_hora_ET", "entrada_quote_id",
                      "entrada_fill_shadow_id", "salida_fecha_hora_ET",
                      "salida_quote_id", "salida_fill_shadow_id",
                      "motivo_salida", "fuente_cotizaciones"):
            if not fila[campo]:
                raise ErrorValidacion(f"{ctx}: ejecutable sin {campo}")
        for campo in ("strike_largo", "strike_corto", "capital_asignado_usd",
                      "entrada_precio", "entrada_bid", "entrada_ask",
                      "salida_precio", "salida_bid", "salida_ask",
                      "mov_fav_usd", "mov_adv_usd", "pnl_bruto_usd",
                      "costos_base_usd", "costos_usd", "pnl_neto_usd",
                      "bil_retorno_usd", "exceso_efectivo_usd"):
            _num(fila, campo, ctx, requerido=True)
        try:
            contratos = int(fila["contratos"])
        except ValueError:
            raise ErrorValidacion(
                f"{ctx}: contratos no es entero: {fila['contratos']!r}") from None
        if contratos <= 0:
            raise ErrorValidacion(f"{ctx}: contratos debe ser > 0")
        mult_contrato = nums["multiplicador_contrato"]
        if mult_contrato is None or mult_contrato <= 0:
            raise ErrorValidacion(f"{ctx}: multiplicador_contrato debe ser > 0")
        if nums["capital_asignado_usd"] <= 0:
            raise ErrorValidacion(f"{ctx}: capital_asignado_usd debe ser > 0")
        if nums["entrada_bid"] > nums["entrada_ask"]:
            raise ErrorValidacion(f"{ctx}: entrada_bid > entrada_ask")
        if nums["salida_bid"] > nums["salida_ask"]:
            raise ErrorValidacion(f"{ctx}: salida_bid > salida_ask")
        t_in = _fecha_hora(fila["entrada_fecha_hora_ET"], ctx, "entrada")
        t_out = _fecha_hora(fila["salida_fecha_hora_ET"], ctx, "salida")
        if t_out < t_in:
            raise ErrorValidacion(f"{ctx}: salida anterior a la entrada")
        if nums["mov_fav_usd"] < 0 or nums["mov_adv_usd"] > 0:
            raise ErrorValidacion(
                f"{ctx}: mov_fav_usd >= 0 y mov_adv_usd <= 0 (signos)")
        # Precio neto firmado: + débito pagado, - crédito recibido.
        bruto_esperado = ((nums["salida_precio"] - nums["entrada_precio"])
                          * contratos * mult_contrato)
        if abs(bruto_esperado - nums["pnl_bruto_usd"]) > TOL:
            raise ErrorValidacion(
                f"{ctx}: pnl_bruto_usd {nums['pnl_bruto_usd']} != "
                f"(salida-entrada)*contratos*multiplicador {bruto_esperado:.2f}")
        costos_esperados = nums["costos_base_usd"] * int(fila["multiplicador_costos"])
        if abs(costos_esperados - nums["costos_usd"]) > TOL:
            raise ErrorValidacion(
                f"{ctx}: costos_usd {nums['costos_usd']} != costos_base_usd x"
                f"{fila['multiplicador_costos']} = {costos_esperados:.2f}")
        if nums["costos_usd"] < 0:
            raise ErrorValidacion(f"{ctx}: costos_usd negativo")
        if abs(nums["pnl_bruto_usd"] - nums["costos_usd"]
               - nums["pnl_neto_usd"]) > TOL:
            raise ErrorValidacion(f"{ctx}: pnl_neto_usd != bruto - costos")
        if abs(nums["pnl_neto_usd"] - nums["bil_retorno_usd"]
               - nums["exceso_efectivo_usd"]) > TOL:
            raise ErrorValidacion(
                f"{ctx}: exceso_efectivo_usd != pnl_neto_usd - bil_retorno_usd")
    else:
        if fila["motivo_rechazo_codigo"] == "NINGUNO":
            raise ErrorValidacion(
                f"{ctx}: no ejecutable exige motivo_rechazo_codigo != NINGUNO")
        if not fila["motivo_rechazo_detalle"]:
            raise ErrorValidacion(f"{ctx}: no ejecutable sin motivo_rechazo_detalle")
        if not elegible and fila["motivo_rechazo_codigo"] != "NO_ELEGIBLE":
            raise ErrorValidacion(
                f"{ctx}: elegible=0 exige motivo_rechazo_codigo=NO_ELEGIBLE")
        # Sin PnL en rechazadas: vacío o 0, para no contaminar sumas.
        for campo in ("pnl_bruto_usd", "costos_usd", "pnl_neto_usd",
                      "exceso_efectivo_usd"):
            if nums[campo] not in (None, 0.0):
                raise ErrorValidacion(
                    f"{ctx}: no ejecutable con {campo} != 0/vacío")


def leer_registro(ruta: Path) -> list[dict]:
    if not ruta.exists():
        raise ErrorValidacion(f"no existe el registro: {ruta}")
    with ruta.open(newline="", encoding="utf-8") as f:
        lector = csv.DictReader(f)
        if lector.fieldnames != CAMPOS:
            raise ErrorValidacion(
                f"cabecera distinta del esquema.\n  esperada: {CAMPOS}\n"
                f"  encontrada: {lector.fieldnames}")
        filas = list(lector)
    claves = set()
    for i, fila in enumerate(filas, start=2):
        if None in fila or None in fila.values():
            raise ErrorValidacion(f"línea {i}: número de columnas incorrecto")
        validar_fila(fila, ctx=f"línea {i} ({fila.get('event_id', '?')})")
        clave = (fila["event_id"], fila["brazo"], fila["multiplicador_costos"])
        if clave in claves:
            raise ErrorValidacion(f"línea {i}: duplicado (event_id, brazo, x) {clave}")
        claves.add(clave)
    return filas


def capturar(ruta_registro: Path, ruta_evento: Path) -> dict:
    evento = json.loads(ruta_evento.read_text(encoding="utf-8"))
    if not isinstance(evento, dict):
        raise ErrorValidacion("el evento JSON debe ser un objeto")
    validar_fila(evento, ctx="evento nuevo")
    if ruta_registro.exists() and ruta_registro.stat().st_size > 0:
        existentes = leer_registro(ruta_registro)
        clave = (evento["event_id"], evento["brazo"],
                 evento["multiplicador_costos"])
        if any((f["event_id"], f["brazo"], f["multiplicador_costos"]) == clave
               for f in existentes):
            raise ErrorValidacion(f"duplicado, no se añade: {clave}")
        modo = "a"
    else:
        modo = "w"
    with ruta_registro.open(modo, newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS)
        if modo == "w":
            escritor.writeheader()
        escritor.writerow({c: evento.get(c, "") for c in CAMPOS})
    return evento


def _fmt(valor, decimales=2):
    return "—" if valor is None else f"{valor:.{decimales}f}"


def tabla_agregada(filas: list[dict]) -> str:
    grupos: dict[tuple, list[dict]] = defaultdict(list)
    # Esqueleto completo: brazo x costos x ETF x dirección, aunque esté vacío.
    for brazo in BRAZOS:
        for mult in MULTIPLICADORES:
            for etf in ETFS:
                for direccion in DIRECCIONES:
                    grupos[(brazo, mult, etf, direccion)] = []
    for fila in filas:
        grupos[(fila["brazo"], fila["multiplicador_costos"],
                fila["etf"], fila["direccion"])].append(fila)

    lineas = [
        "# Tabla agregada — shadow VWAP",
        "",
        f"Filas en el registro: {len(filas)}. "
        f"Eventos únicos: {len({f['event_id'] for f in filas})}.",
        "",
    ]
    if not filas:
        lineas += ["Sin eventos registrados (0). Tabla vacía: solo el "
                   "esqueleto de brazos.", ""]
    lineas += [
        "| Brazo | Señales elegibles | Ops ejecutables | Capital medio (USD) "
        "| Bruto (USD) | Costos (USD) | Neto (USD) | Exceso BIL (USD) "
        "| Neto/señal (USD) | Neto/op (USD) | Drawdown (USD) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for (brazo, mult, etf, direccion), grupo in sorted(grupos.items()):
        elegibles = [f for f in grupo if f["elegible"] == "1"]
        ops = [f for f in grupo if f["ejecutable"] == "1"]
        n_sen, n_ops = len(elegibles), len(ops)

        def suma(campo):
            return sum(float(f[campo] or 0) for f in ops)

        bruto, costos = suma("pnl_bruto_usd"), suma("costos_usd")
        neto, exceso = suma("pnl_neto_usd"), suma("exceso_efectivo_usd")
        capital_medio = (sum(float(f["capital_asignado_usd"]) for f in ops)
                         / n_ops) if n_ops else None
        # Drawdown sobre PnL neto acumulado, orden cronológico de salida.
        acumulado = pico = drawdown = 0.0
        for f in sorted(ops, key=lambda f: (f["salida_fecha_hora_ET"],
                                            f["event_id"])):
            acumulado += float(f["pnl_neto_usd"])
            pico = max(pico, acumulado)
            drawdown = min(drawdown, acumulado - pico)
        etiqueta = f"{brazo}_x{mult}_{etf}_{direccion}"
        lineas.append(
            f"| {etiqueta} | {n_sen} | {n_ops} | {_fmt(capital_medio)} "
            f"| {_fmt(bruto)} | {_fmt(costos)} | {_fmt(neto)} | {_fmt(exceso)} "
            f"| {_fmt(neto / n_sen if n_sen else None)} "
            f"| {_fmt(neto / n_ops if n_ops else None)} | {_fmt(drawdown)} |")
    lineas += [
        "",
        "Definiciones: neto/señal divide entre señales elegibles (incluye "
        "rechazadas); neto/op entre ops ejecutables; exceso BIL = neto menos "
        "el retorno BIL del mismo capital y periodo; drawdown = peor caída "
        "del PnL neto acumulado desde su pico (≤ 0). Ver "
        "`../DICCIONARIO_DATOS.md`.",
        "",
    ]
    return "\n".join(lineas)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="comando", required=True)
    for nombre in ("validar", "agregar", "capturar"):
        p = sub.add_parser(nombre)
        p.add_argument("--registro", required=True, type=Path)
        if nombre == "agregar":
            p.add_argument("--salida", required=True, type=Path)
        if nombre == "capturar":
            p.add_argument("--evento-json", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.comando == "capturar":
            evento = capturar(args.registro, args.evento_json)
            print(f"capturado: {evento['event_id']} {evento['brazo']} "
                  f"x{evento['multiplicador_costos']} en {args.registro}")
        elif args.comando == "validar":
            filas = leer_registro(args.registro)
            print(f"OK: {args.registro} válido; {len(filas)} filas, "
                  f"{len({f['event_id'] for f in filas})} eventos únicos")
        else:
            filas = leer_registro(args.registro)
            args.salida.parent.mkdir(parents=True, exist_ok=True)
            args.salida.write_text(tabla_agregada(filas), encoding="utf-8")
            print(f"tabla escrita en {args.salida} desde {len(filas)} filas")
    except (ErrorValidacion, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
