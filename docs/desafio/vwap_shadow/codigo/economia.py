"""Economía shadow desde dos archivos locales de evidencia. Ver ECONOMIA.md."""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import mean, median
from zoneinfo import ZoneInfo

D = Decimal
CAPITAL = D(10000)
RIESGO = D(200)
HORAS = 365 * 24
HORA = timedelta(hours=1)
ET = ZoneInfo("America/New_York")
COSTE_PATA = D("0.65")


class Falta(ValueError):
    """Falta evidencia necesaria para esta medición."""


class Rechazo(ValueError):
    """La evidencia de entrada acredita una causa observada."""


def numero(valor):
    try:
        n = D(str(valor))
    except InvalidOperation:
        raise Falta("numero_ausente_o_invalido") from None
    if not n.is_finite():
        raise Falta("numero_no_finito")
    return n


def instante(valor):
    try:
        t = datetime.fromisoformat(valor)
    except (ValueError, TypeError):
        raise Falta("timestamp_invalido") from None
    if t.tzinfo is None:
        raise Falta("timestamp_sin_offset")
    return t.astimezone(ET)


def fecha(valor):
    try:
        return date.fromisoformat(valor)
    except (ValueError, TypeError):
        raise Falta("fecha_invalida") from None


def cotizacion(datos, inicio):
    """Primera NBBO válida por tiempo, aun si resulta demasiado ancha."""
    validas = []
    for q in datos if isinstance(datos, list) else []:
        if not isinstance(q, dict):
            continue
        try:
            t = instante(q.get("ts"))
            b, a, bs, az = (numero(q.get(k)) for k in ("bid", "ask", "bid_size", "ask_size"))
        except Falta:
            continue
        if inicio <= t < inicio + timedelta(minutes=1) and 0 < b <= a and min(bs, az) > 0:
            validas.append((t, q, b, a))
    if not validas:
        raise Falta("sin_nbbo_valida")
    _, q, b, a = min(validas, key=lambda x: x[0])
    return {"bid": b, "ask": a, "mid": (a+b)/2, "spread": a-b, "fuente": q}


def precio_etf(datos, t, proxy):
    if not proxy:
        return cotizacion(datos.get("etf_nbbo"), t)
    barra = datos.get("barra") or {}
    p = numero(barra.get("open"))
    if instante(barra.get("ts")) != t or p <= 0:
        raise Falta("barra_invalida")
    medio = p / 10000
    return {"bid": p-medio, "ask": p+medio, "mid": p, "spread": 2*medio}


def rendimiento(s, t):
    previas = s.get("sesiones_previas") or []
    dias = [fecha(d) for d in previas]
    if len(dias) > 5 or dias != sorted(set(dias)) or any(d >= t.date() for d in dias):
        raise ValueError("sesiones_previas debe enumerar las últimas sesiones en orden")
    tasas = []
    for b in s.get("bil") or []:
        try:
            ts, tasa = instante(b.get("ts")), numero(b.get("tasa"))
            as_of = fecha(b["as_of"]) if "as_of" in b else ts.date()
        except Falta:
            continue
        if ts <= t and as_of <= ts.date() and (as_of == t.date() or as_of in dias):
            tasas.append((as_of, ts, tasa))
    if not tasas:
        return None, "sin_yield"
    as_of, _, tasa = max(tasas, key=lambda x: x[:2])
    return tasa, "vigente" if as_of == t.date() else "stale_yield"


def prestamo(s, t, cantidad):
    p = s.get("prestamo") or {}
    try:
        ts = instante(p.get("ts"))
        disp, tasa = numero(p.get("acciones")), numero(p.get("tasa"))
        if (p.get("prestable") is True and ts.date() == t.date() and ts < t
                and disp >= cantidad and tasa >= 0):
            return tasa
    except Falta:
        pass
    raise Rechazo("borrow_unverified")


def ancho_etf(q):
    return q["spread"] > max(D("0.10"), q["mid"] / 1000)


def plan_etf(s, t, q, d):
    entrada = q["ask" if d == 1 else "bid"]
    cantidad = int(CAPITAL // entrada)
    if ancho_etf(q):
        raise Rechazo("illiquid")
    if cantidad == 0:
        raise Falta("sin_sizing_etf_definido")
    tasa = prestamo(s, t, cantidad) if d == -1 else D(0)
    nocional = cantidad * entrada
    return dict(cantidad=cantidad, nocional=nocional, mid_entrada=q["mid"],
                medio_spread_entrada=q["spread"]/2, unidades=d*cantidad,
                comision_lado=max(D(1), cantidad*D("0.005")),
                prestamo_base=nocional*tasa/HORAS)


def plan_vertical(s, t, spot, d):
    cadena = s.get("cadena")
    if not isinstance(cadena, dict):
        raise Falta("sin_cadena")
    vencs = [(fecha(k)-t.date()).days for k in cadena]
    elegibles = [n for n in vencs if 7 <= n <= 14]
    if not elegibles:
        raise Rechazo("no_expiry_7_14")
    dte = min(elegibles, key=lambda n: (abs(n-10), n))
    venc = (t.date()+timedelta(days=dte)).isoformat()
    strikes = cadena[venc]
    if not isinstance(strikes, dict) or not strikes:
        raise Falta("sin_strikes")
    listado = {numero(k): k for k in strikes}
    if min(listado) <= 0 or len(listado) != len(strikes):
        raise Falta("strikes_invalidos")
    larga = min(listado, key=lambda k: (abs(k-spot), d*k))
    lado = [k for k in listado if d*(k-larga) > 0]
    if not lado:
        raise Rechazo("width_out_of_range")
    corta = min(lado, key=lambda k: (abs(abs(k-larga)-spot/D(200)), abs(k-larga)))
    ancho = abs(corta-larga)
    if not 1 <= ancho <= 5:
        raise Rechazo("width_out_of_range")
    kl, kc = listado[larga], listado[corta]
    ql, qc = (cotizacion(strikes[k], t) for k in (kl, kc))
    oi = [numero(q["fuente"].get("oi")) for q in (ql, qc)]
    if min(oi) < 0:
        raise Falta("oi_invalido")
    if min(oi) < 100 or any(q["spread"] > max(D("0.10"), q["mid"]/10) for q in (ql, qc)):
        raise Rechazo("illiquid")
    mid = ql["mid"]-qc["mid"]
    debito = ql["ask"]-qc["bid"]
    if mid > ancho*D("0.60") or debito > ancho*D("0.65"):
        raise Rechazo("expensive")
    if debito <= 0:
        raise Falta("vertical_sin_debito")
    cantidad = int(RIESGO // (debito*100 + 2*COSTE_PATA))
    if cantidad == 0:
        raise Rechazo("debit_over_risk")
    delta = None
    try:
        dl, dc = (numero(q["fuente"].get("delta")) for q in (ql, qc))
        if all(0 <= d*x <= 1 for x in (dl, dc)):
            delta = dl-dc
    except Falta:
        pass
    return dict(cantidad=cantidad, unidades=100*cantidad, nocional=100*cantidad*debito,
                comision_lado=2*COSTE_PATA*cantidad, prestamo_base=D(0),
                mid_entrada=mid, medio_spread_entrada=debito-mid, vencimiento=venc,
                strike_largo=kl, strike_corto=kc, tipo="CALL" if d == 1 else "PUT",
                dte=dte, debito_ancho=debito/ancho, delta_neta=delta,
                nocional_delta=None if delta is None else abs(delta)*100*cantidad*spot)


def cierre_vertical(resultado, t, p):
    strikes = (resultado.get("cadena") or {}).get(p["vencimiento"], {})
    ql, qc = (cotizacion(strikes.get(p[k]), t) for k in ("strike_largo", "strike_corto"))
    mid = ql["mid"]-qc["mid"]
    return mid, mid-(ql["bid"]-qc["ask"])


def efectivo(saldo, tasa):
    return None if tasa is None else saldo*tasa/HORAS


def posicion(p, brazo, tasa, x):
    u = abs(p["unidades"])
    lado = 1 if p["unidades"] > 0 else -1
    precio = p["mid_entrada"] + lado*x*p["medio_spread_entrada"]
    comprometido = u*precio
    if brazo == "VERTICAL":
        comprometido += x*p["comision_lado"]
    saldo = CAPITAL-comprometido
    return dict(precio_entrada=precio, nocional_escenario=u*precio,
                capital_comprometido=comprometido, residual=saldo,
                devengo_bil=efectivo(max(D(0),saldo), tasa))


def contabilizar(p, brazo, mid_salida, medio_salida, tasa, x):
    pos = posicion(p, brazo, tasa, x)
    u = abs(p["unidades"])
    mid = p["unidades"]*(mid_salida-p["mid_entrada"])
    spread = x*u*(p["medio_spread_entrada"]+medio_salida)
    comision = x*2*p["comision_lado"]
    prest = x*p["prestamo_base"]
    bil = pos["devengo_bil"]
    neto = None if bil is None else mid-spread-comision-prest+bil
    lado = 1 if p["unidades"] > 0 else -1
    return dict(**p, **pos, pnl_mid=mid, spread=spread, comisiones=comision, prestamo=prest,
                precio_salida=mid_salida-lado*x*medio_salida, bruto=mid-spread, neto=neto)


def filas_evento(s, resultado):
    t, d = instante(s["E"]), s["direccion"]
    control = s["rol"] == "control"
    proxy = s.get("modo_etf", "nbbo") == "bar_proxy"
    if proxy and s["periodo"] != "diagnostico":
        raise ValueError("bar_proxy solo en diagnóstico")
    tasa, fuente_bil = rendimiento(s, t)
    bil = efectivo(CAPITAL, tasa)
    base = {k: s.get(k) for k in ("id", "rol", "periodo", "event_id", "E", "etf", "direccion")}
    base.update(dia=t.date().isoformat(), capital=CAPITAL, yield_estado=fuente_bil,
                modo_etf="bar_proxy" if proxy else "nbbo")
    entrada = salida = None
    try:
        entrada = precio_etf(s, t, proxy)
    except Falta:
        pass
    try:
        salida = precio_etf(resultado, t+HORA, proxy)
    except Falta:
        pass
    retorno = None
    if entrada and salida:
        retorno = d*10000*(salida["mid"]-entrada["mid"])/entrada["mid"]
    base["retorno_direccional_pb"] = retorno
    brazos = ["ETF"] if control else ["ETF", "VERTICAL", "BIL"]
    filas = []
    for brazo in brazos:
        plan = {}
        estado, causa = "ejecutable", None
        try:
            if brazo != "BIL":
                if entrada is None:
                    raise Falta("entrada_etf")
                if brazo == "ETF":
                    plan = plan_etf(s, t, entrada, d)
                    if salida is None:
                        raise Falta("salida_etf")
                    mid, medio = salida["mid"], salida["spread"]/2
                    plan["wide_exit"] = ancho_etf(salida)
                else:
                    plan = plan_vertical(s, t, entrada["mid"], d)
                    mid, medio = cierre_vertical(resultado, t+HORA, plan)
        except Rechazo as e:
            estado, causa = "rechazado", str(e)
        except Falta as e:
            estado, causa = "capture_failure", str(e)
        for x in ([1] if brazo == "BIL" else [1, 2]):
            f = dict(base, brazo=brazo, x=x, estado=estado, causa=causa)
            if estado == "capture_failure":
                f.update(plan, neto=None)
                if plan:
                    f.update(posicion(plan, brazo, tasa, x))
            elif brazo == "BIL" or estado == "rechazado":
                f.update(cantidad=0, nocional=CAPITAL if brazo == "BIL" else 0,
                         nocional_escenario=CAPITAL if brazo == "BIL" else 0,
                         capital_comprometido=0, residual=CAPITAL, pnl_mid=0, bruto=0,
                         spread=0, comisiones=0, prestamo=0, devengo_bil=bil, neto=bil)
            else:
                f.update(contabilizar(plan, brazo, mid, medio, tasa, x))
                if brazo == "VERTICAL" and plan["delta_neta"] is not None and salida:
                    f["delta_implicado"] = (plan["delta_neta"]*plan["unidades"]
                                            *(salida["mid"]-entrada["mid"]))
                    f["residuo"] = f["pnl_mid"]-f["delta_implicado"]
            if f["neto"] is None and estado != "capture_failure":
                f.update(estado="capture_failure", causa="sin_yield", rechazo_observado=causa)
            n = f["neto"]
            bruto = f.get("bruto")
            nocional = f.get("nocional_escenario")
            f.update(bruto_pb_capital=None if bruto is None else bruto*10000/CAPITAL,
                     bruto_R=None if bruto is None else bruto/RIESGO,
                     bruto_pb_nocional=bruto*10000/nocional if bruto is not None and nocional else None,
                     pb_delta=n*10000/f["nocional_delta"] if n is not None and f.get("nocional_delta") else None,
                     pb_capital=None if n is None else n*10000/CAPITAL,
                     R=None if n is None else n/RIESGO,
                     exceso_bil=None if n is None else n-bil,
                     pb_nocional=n*10000/nocional if n is not None and nocional else None)
            for k in ("pnl_mid", "spread", "comisiones", "prestamo", "devengo_bil",
                      "bruto", "capital_comprometido", "residual", "nocional", "nocional_escenario", "cantidad"):
                f.setdefault(k, None)
            filas.append(f)
    return filas

def indice(registros):
    indice_id = {}
    for r in registros:
        k = r.get("id")
        if not isinstance(k, str) or not k.strip() or k in indice_id:
            raise ValueError(f"id ausente o duplicado: {k!r}")
        indice_id[k] = r
    return indice_id


def solapamientos(snapshots):
    grupos = {}
    for periodo in {s["periodo"] for s in snapshots}:
        fin = grupo = dia = None
        for s in sorted((s for s in snapshots if s["periodo"] == periodo),
                        key=lambda s: (instante(s["E"]), s["id"])):
            t = instante(s["E"])
            if dia != t.date() or t >= fin:
                grupo = f"{periodo}/{t.isoformat()}"
            grupos[s["id"]] = grupo
            dia, fin = t.date(), t+HORA
    return grupos


def calcular(snapshots, resultados):
    """Filas de detalle por observación/brazo/escenario. Importes Decimal o None."""
    entradas, salidas = indice(snapshots), indice(resultados)
    huerfanos = salidas.keys()-entradas.keys()
    if huerfanos:
        raise ValueError(f"resultados sin snapshot: {sorted(huerfanos)}")
    controles = {}
    horarios = defaultdict(list)
    for s in entradas.values():
        if (s.get("rol") not in ("evento", "control") or s.get("etf") not in ("SPY", "IWM")
                or type(s.get("direccion")) is not int or s["direccion"] not in (-1, 1)
                or s.get("periodo") not in ("diagnostico", "prospectivo")
                or s.get("modo_etf", "nbbo") not in ("nbbo", "bar_proxy")):
            raise ValueError(f"{s['id']}: identidad de snapshot inválida")
        t = instante(s.get("E"))
        if s["rol"] == "evento":
            horarios[s["periodo"], t.date(), s["etf"]].append(t)
        if s["rol"] != "control" or not s.get("event_id"):
            continue
        eid = s["event_id"]
        e = entradas.get(eid)
        if not e or e.get("rol") != "evento" or eid in controles:
            raise ValueError(f"{s['id']}: asignación de control inválida")
        te = instante(e["E"])
        cubeta = s.get("cubeta_rv60", s.get("cubeta"))
        anteriores = s.get("sesiones_previas")
        antiguedad = (t.date()-te.date()).days
        en_ventana = (te.date().isoformat() in anteriores if anteriores is not None
                      else antiguedad <= 5)
        if (any(s.get(k) != e.get(k) for k in ("etf", "direccion", "periodo"))
                or cubeta is None or cubeta != e.get("cubeta_rv60", e.get("cubeta"))
                or te.hour != t.hour or t-te < timedelta(minutes=65)
                or not en_ventana):
            raise ValueError(f"{s['id']}: par incompatible")
        controles[eid] = s["id"]
    for clave, horas in horarios.items():
        if len(horas) > 2 or (len(horas) == 2 and max(horas)-min(horas) < timedelta(minutes=65)):
            raise ValueError(f"{clave}: señales incompatibles con el enfriamiento o tope diario")
    grupos = solapamientos(list(entradas.values()))
    filas = []
    for s in entradas.values():
        for f in filas_evento(s, salidas.get(s["id"], {})):
            f["overlap_group"] = grupos[s["id"]]
            f["control_id"] = s["id"] if s["rol"] == "control" else controles.get(s["id"])
            filas.append(f)
    return filas


def distribucion(pares):
    """Media por evento e incertidumbre por día de señal, sin anualizar capital."""
    dias = defaultdict(list)
    for dia, valor in pares:
        vs = dias[dia]
        if valor is not None:
            vs.append(float(valor))
    valores = [x for vs in dias.values() for x in vs]
    if not valores:
        return dict(media=None, mediana=None, total_conocido=None, ic90=None,
                    win_pct=None, media_ganancia=None, media_perdida=None,
                    mejor_dia=None, mejor_dia_pct=None, sin_mejor_dia=None,
                    sin_un_dia={}, cambio_signo=None, fragil=None, dias_positivos_pct=None)
    bloques = [(d, sum(dias[d]), len(dias[d])) for d in sorted(dias)]
    total, n = sum(valores), len(valores)
    validos = [b for b in bloques if b[2]]
    mejor, suma_mejor, _ = max(validos, key=lambda b: b[1])
    loo = {d: (total-s)/(n-k) if n > k else None for d, s, k in bloques}
    cambio = any(v is not None and v*total < 0 for v in loo.values())
    peso = suma_mejor/abs(total)*100 if total else None
    if len(validos) == 1:
        ic = [total/n, total/n]
    else:
        rng = random.Random(20261220)
        replicas = []
        for _ in range(10000):
            muestra = rng.choices(bloques, k=len(bloques))
            n_muestra = sum(b[2] for b in muestra)
            if n_muestra:
                replicas.append(sum(b[1] for b in muestra)/n_muestra)
        replicas.sort()
        ic = []
        for q in (0.05, 0.95):
            i = (len(replicas)-1)*q
            ic.append(replicas[int(i)] + (i-int(i))*(replicas[int(i)+1]-replicas[int(i)]))
    ganan = [v for v in valores if v > 0]
    pierden = [v for v in valores if v < 0]
    return dict(media=total/n, mediana=median(valores), total_conocido=total,
                ic90=ic, win_pct=100*len(ganan)/n,
                media_ganancia=mean(ganan) if ganan else None,
                media_perdida=mean(pierden) if pierden else None,
                mejor_dia=mejor, mejor_dia_pct=peso, sin_mejor_dia=loo[mejor],
                sin_un_dia=loo, cambio_signo=cambio,
                fragil=cambio or (peso is not None and peso > 25),
                dias_positivos_pct=100*sum(s > 0 for _, s, _ in validos)/len(validos))


def comparaciones(eventos, controles, x):
    pares, senal, atribucion = [], [], []
    for brazos in eventos.values():
        e, v = brazos["ETF", x], brazos["VERTICAL", x]
        if e["estado"] == v["estado"] == "ejecutable":
            pares.append(dict(e, neto=v["neto"]-e["neto"], pb_nocional=None))
            a = dict(id=e["id"], dia=e["dia"], diferencia=v["neto"]-e["neto"],
                     mid=v["pnl_mid"]-e["pnl_mid"], bil=v["devengo_bil"]-e["devengo_bil"])
            for k in ("spread", "comisiones", "prestamo"):
                a[k] = e[k]-v[k]
            a["delta_menos_etf"] = (v["delta_implicado"]-e["pnl_mid"]
                                     if "delta_implicado" in v else None)
            a["residuo"] = v.get("residuo")
            a["ratio_nocional_delta"] = (v["nocional_delta"]/e["nocional_escenario"]
                                          if v["nocional_delta"] is not None else None)
            atribucion.append(a)
        c = controles.get(e["control_id"])
        pb = e["retorno_direccional_pb"]
        pc = c["retorno_direccional_pb"] if c else None
        diferencia = None if pb is None or pc is None else pb-pc
        causa = "control_missing" if not c else "sin_mid"
        senal.append(dict(e, neto=diferencia, pb_nocional=None, control_pb=pc,
                          estado="ejecutable" if diferencia is not None else "capture_failure",
                          causa=None if diferencia is not None else causa))
    return pares, senal, atribucion


def resumir(nombre, x, seleccion, universo, unidad="USD"):
    n = len(seleccion)
    conocidos = [f for f in seleccion if f["neto"] is not None]
    fallos = sum(f["estado"] == "capture_failure" and f["causa"] != "control_missing"
                 for f in seleccion)
    ejec = sum(f["estado"] == "ejecutable" for f in seleccion)
    nocionales = [f["pb_nocional"] for f in conocidos if f["pb_nocional"] is not None]
    stats = distribucion([(f["dia"], f["neto"]) for f in seleccion])
    emp = sum(bool(f["control_id"]) for f in seleccion)
    dias = Counter(f["dia"] for f in seleccion)
    importes = {}
    if nombre.split(" ")[0] in ("ETF", "VERTICAL", "BIL"):
        for k in ("capital", "capital_comprometido", "residual", "pnl_mid", "spread",
                  "comisiones", "prestamo", "bruto", "devengo_bil", "neto", "exceso_bil"):
            valores = [f[k] for f in seleccion if f[k] is not None]
            campo = dict(n=len(valores), media=mean(valores) if valores else None)
            if k not in ("capital", "capital_comprometido", "residual"):
                campo["total"] = sum(valores) if valores and len(valores) == n else None
            importes[k] = campo
    return dict(serie=nombre, x=x, unidad=unidad, n_universo=universo, n_eventos=n,
                n_dias=len(dias), eventos_por_dia=dict(dias), n_conocido=len(conocidos),
                n_ejecutable=ejec, ejecutable_pct=100*ejec/n if n else None,
                n_fallo_captura=fallos, fallo_pct=100*fallos/n if n else None,
                causas=dict(Counter(f["causa"] for f in seleccion if f["causa"])),
                n_asignado=emp, fraccion_emparejada=emp/n if n else None,
                inconcluso_captura=bool(n and (fallos/n > 0.2 or
                    (nombre == "SEÑAL−CONTROL" and emp/n < 0.5))),
                total=stats.get("total_conocido") if n == len(conocidos) else None,
                media_pb_capital=stats.get("media") if unidad == "USD" else None,
                media_R=stats["media"]/200 if unidad == "USD" and conocidos else None,
                n_pb_nocional=len(nocionales), importes=importes,
                media_pb_nocional=mean(nocionales) if nocionales else None, **stats)


def tabla(filas):
    """Resumen por periodo, corte marginal, brazo y población. Pares por id."""
    resumen, atribuciones, pares_senal, medias_atribucion = [], [], [], []
    controles = {f["id"]: f for f in filas if f["rol"] == "control" and f["x"] == 1}
    for periodo in ("diagnostico", "prospectivo"):
        poblacion = [f for f in filas if f["rol"] == "evento" and f["periodo"] == periodo]
        for corte, clave, valor in (("todos", None, None), ("SPY","etf","SPY"),
                                    ("IWM","etf","IWM"), ("largo","direccion",1),
                                    ("corto","direccion",-1)):
            eventos = defaultdict(dict)
            for f in poblacion:
                if clave is None or f[clave] == valor:
                    eventos[f["id"]][f["brazo"], f["x"]] = f
            n = len(eventos)
            def agregar(nombre, x, datos, unidad="USD"):
                resumen.append(dict(periodo=periodo, corte=corte,
                                    **resumir(nombre, x, datos, n, unidad)))
            agregar("BIL", 1, [e["BIL", 1] for e in eventos.values()])
            for x in (1, 2):
                for brazo in ("ETF", "VERTICAL"):
                    grupo = [e[brazo, x] for e in eventos.values()]
                    agregar(brazo, x, grupo)
                    agregar(brazo+" ejecutable", x, [f for f in grupo if f["estado"] == "ejecutable"])
                pares, senal, atrib = comparaciones(eventos, controles, x)
                agregar("VERTICAL−ETF ambos ejecutables", x, pares)
                if corte == "todos":
                    atribuciones.extend(dict(a, periodo=periodo, x=x) for a in atrib)
                for k in ("diferencia", "mid", "spread", "comisiones", "prestamo", "bil",
                          "delta_menos_etf", "residuo", "ratio_nocional_delta"):
                    valores = [a[k] for a in atrib if a[k] is not None]
                    medias_atribucion.append(dict(periodo=periodo, corte=corte, x=x,
                        componente=k, n_pares=len(atrib), n_conocido=len(valores),
                        media=mean(valores) if valores else None))
                if x == 1:
                    agregar("SEÑAL−CONTROL", x, senal, "pb")
                    if corte == "todos":
                        pares_senal.extend(dict(id=f["id"], control_id=f["control_id"],
                            periodo=periodo, senal_pb=f["retorno_direccional_pb"],
                            control_pb=f["control_pb"], diferencia_pb=f["neto"],
                            causa=f["causa"]) for f in senal)
                    nivel = []
                    for e in eventos.values():
                        f = e["ETF", 1]
                        pb = f["retorno_direccional_pb"]
                        nivel.append(dict(f, neto=pb, pb_nocional=None,
                                          causa="sin_mid" if pb is None else None,
                                          estado="capture_failure" if pb is None else "ejecutable"))
                    agregar("SEÑAL mid", x, nivel, "pb")
    return {"detalle": filas, "resumen": resumen, "pares_senal": pares_senal,
            "atribucion": atribuciones, "medias_atribucion": medias_atribucion}


def leer(rutas):
    for ruta in rutas:
        with Path(ruta).open(encoding="utf-8-sig") as archivo:
            for i, linea in enumerate(archivo, 1):
                if linea.strip():
                    try:
                        r = json.loads(linea, parse_float=Decimal)
                    except ValueError as e:
                        raise ValueError(f"{ruta}:{i}: JSON inválido") from e
                    if not isinstance(r, dict):
                        raise ValueError(f"{ruta}:{i}: se esperaba un objeto")
                    yield r


def markdown(informe):
    lineas = ["| Periodo | Corte | Serie | × | Unidad | Universo | Selección | Ejecutables | NA captura | Pares asignados | Conocidos | Media | Total íntegro |",
              "|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in informe["resumen"]:
        if r["corte"] != "todos" and not r["n_universo"]:
            continue
        valores = [r.get(k) for k in ("periodo", "corte", "serie", "x", "unidad", "n_universo",
                   "n_eventos", "n_ejecutable", "n_fallo_captura", "n_asignado", "n_conocido", "media", "total")]
        lineas.append("| " + " | ".join("NA" if v is None else
                      f"{v:.4f}" if isinstance(v, float) else str(v) for v in valores) + " |")
    lineas.extend(["", "### Capital por evento y componentes en USD", "",
        "| Periodo | Corte | Brazo | × | Capital medio | Comprometido medio | Residual medio | Bruto | Spread | Comisiones | Préstamo | Devengo BIL | Neto | Exceso BIL |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for r in informe["resumen"]:
        if r["serie"] not in ("ETF", "VERTICAL", "BIL") or (r["corte"] != "todos" and not r["n_universo"]):
            continue
        c = r["importes"]
        cifras = [c[k]["media"] for k in ("capital", "capital_comprometido", "residual")]
        cifras += [c[k]["total"] for k in ("bruto", "spread", "comisiones", "prestamo",
                                           "devengo_bil", "neto", "exceso_bil")]
        lineas.append("| " + " | ".join([r["periodo"], r["corte"], r["serie"], str(r["x"])]
                      + [f"{v:.4f}" if v is not None else "NA" for v in cifras]) + " |")
    return "\n".join(lineas)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("comando", choices=["tabla"])
    p.add_argument("--snapshots", nargs="+", required=True, type=Path)
    p.add_argument("--resultados", nargs="+", required=True, type=Path)
    p.add_argument("--formato", choices=["md", "json"], default="md")
    p.add_argument("--salida", type=Path, help="archivo nuevo (por defecto stdout)")
    args = p.parse_args()
    try:
        informe = tabla(calcular(leer(args.snapshots), leer(args.resultados)))
        contenido = (json.dumps(informe, default=float, ensure_ascii=False, allow_nan=False, indent=2)
                     if args.formato == "json" else markdown(informe))
        if args.salida:
            with args.salida.open("x", encoding="utf-8") as archivo:
                archivo.write(contenido+"\n")
        else:
            sys.stdout.reconfigure(encoding="utf-8")
            print(contenido)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        p.exit(2, f"economia: {e}\n")


if __name__ == "__main__":
    main()
