"""Motor shadow sobre barras RTH cerradas. Sin transporte, reloj global ni E/S."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from math import isfinite, log, sqrt
from statistics import median
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
MIN = timedelta(minutes=1)
PASO = 5 * MIN


@dataclass(frozen=True)
class Barra:
    inicio: datetime
    o: float
    h: float
    l: float
    c: float
    vol: float

    def error(self):
        datos = (self.o, self.h, self.l, self.c, self.vol)
        if any(x is None or not isfinite(x) for x in datos):
            return "dato_no_finito"
        if self.vol <= 0:
            return "volumen_no_positivo"
        if not (0 < self.l <= min(self.o, self.c) <= max(self.o, self.c) <= self.h):
            return "ohlc_incoherente"
        return None


@dataclass(frozen=True)
class Punto:
    barra: Barra
    vwap: float
    sigma: float
    z: float | None


def cubeta(rv):
    if rv is None:
        return None
    if rv < .0025:
        return "baja"
    return "alta" if rv > .0045 else "media"


class Secuencia:
    def __init__(self, d):
        self.d = d
        self.reiniciar(-1)

    def reiniciar(self, i):
        self.estado = "IDLE"
        self.ultimo_reset = i
        self.tendencia = self.retroceso = None

    def avanzar(self, puntos):
        i = len(puntos) - 1
        p = puntos[i]
        d = self.d
        z = None if p.z is None else d * p.z
        if self.estado == "IDLE":
            if i - self.ultimo_reset < 3:
                return
            trio = puntos[-3:]
            if (all(q.z is not None and d*q.z > 0 for q in trio)
                    and sum(d*q.z >= 1 for q in trio) >= 2
                    and d*(p.barra.c - trio[0].barra.c) > 0
                    and d*(p.vwap - trio[0].vwap) > 0):
                self.estado = "ESTABLECIDA"
                self.tendencia = i
            return
        if z is not None and z < -.5:
            self.reiniciar(i)
            return "invalidacion"
        if self.estado == "ESTABLECIDA":
            extremo = p.barra.l if d == 1 else p.barra.h
            if (z is not None and -.5 <= z <= .25
                    and d*(extremo-p.vwap) <= .25*p.sigma
                    and d*(p.barra.c-puntos[self.tendencia].barra.c) < 0):
                self.retroceso = i
                self.estado = "RETROCESO"
            elif i-self.tendencia == 6:
                self.reiniciar(i)
                return "expiracion_tendencia"
            return
        b = puntos[self.retroceso]
        extremo = b.barra.h if d == 1 else b.barra.l
        previas = puntos[max(0, i-12):i]
        if (z is not None and z >= .5 and d*(p.barra.c-extremo) > 0
                and len(previas) >= 6 and p.barra.vol >= median(q.barra.vol for q in previas)
                and d*(p.vwap-b.vwap) >= 0):
            return "recuperacion"
        if i-self.retroceso == 3:
            self.reiniciar(i)
            return "expiracion_retroceso"


class Sesion:
    """Una instancia por ETF y sesión oficial. Ingerir cada cierre una sola vez."""

    def __init__(self, etf: str, dia: date, cierre: time):
        if etf not in ("SPY", "IWM"):
            raise ValueError("ETF fuera del prerregistro")
        self.etf = etf
        self.siguiente = datetime.combine(dia, time(9, 30), ET)
        self.cierre = datetime.combine(dia, cierre, ET)
        self.maquinas = {d: Secuencia(d) for d in (1, -1)}
        self.puntos = []
        self.conteos = Counter()
        self.error = None
        self.peso = self.media = self.m2 = 0.
        self.eventos = []
        self.ultimo_control = None

    def fallo(self, motivo, instante=None):
        if self.error is None:
            self.error = ((instante or self.siguiente).isoformat(), motivo)
            for maquina in self.maquinas.values():
                maquina.reiniciar(len(self.puntos)-1)
        return []

    def finalizar(self):
        if self.siguiente != self.cierre:
            self.fallo("barra_ausente")
        return self.error

    def _registro(self, tipo, d, e):
        # Doce retornos cierre/cierre terminados antes de r, sin overnight.
        previas = self.puntos[-14:-1]
        rv = None
        if len(previas) == 13:
            rv = sqrt(sum(log(b.barra.c/a.barra.c)**2 for a, b in zip(previas, previas[1:])))
        p = self.puntos[-1]
        return dict(tipo=tipo, id=f"{tipo}-{e:%Y%m%d}-{self.etf}-{e:%H%M}-{d:+d}",
                    etf=self.etf, E=e.isoformat(), d=d, franja=e.hour, rv60=rv,
                    cubeta=cubeta(rv), vwap=p.vwap, sigma=p.sigma, z=p.z)

    def ingerir(self, barra: Barra, *, observado: datetime):
        if observado.utcoffset() is None or barra.inicio.utcoffset() is None:
            raise ValueError("se requiere zona horaria")
        t = barra.inicio.astimezone(ET)
        e = t + PASO
        if observado < e:
            raise ValueError("barra en curso")
        if self.error:
            return []
        if t != self.siguiente or t >= self.cierre:
            if t > self.siguiente:
                return self.fallo("barra_ausente")
            return self.fallo("barra_fuera_de_orden", t)
        motivo = barra.error()
        if motivo:
            return self.fallo(motivo)
        self.siguiente = e
        tp = (barra.h + barra.l + barra.c)/3
        self.peso += barra.vol
        delta = tp - self.media
        self.media += delta*(barra.vol/self.peso)
        self.m2 += barra.vol*delta*(tp-self.media)
        sigma = sqrt(max(0., self.m2/self.peso))
        z = (barra.c-self.media)/sigma if sigma else None
        self.puntos.append(Punto(barra, self.media, sigma, z))
        ventana = time(10) <= t.time() <= time(14, 50) and e <= self.cierre-65*MIN
        registros = []
        i = len(self.puntos)-1
        for d, maquina in self.maquinas.items():
            cambio = maquina.avanzar(self.puntos)
            self.conteos[f"{d:+d}/{maquina.estado}"] += 1
            if cambio:
                self.conteos[cambio] += 1
            if cambio != "recuperacion":
                continue
            if not ventana:
                tipo = "suppressed_early" if t.time() < time(10) else "suppressed_late"
            elif len(self.eventos) >= 2 or (self.eventos and e-self.eventos[-1] < 65*MIN):
                tipo = "suppressed_repeat"
            else:
                tipo = "VWAP"
                self.eventos.append(e)
            reg = self._registro(tipo, d, e)
            reg.update(a=self.puntos[maquina.tendencia-2].barra.inicio.astimezone(ET).isoformat(),
                       b=self.puntos[maquina.retroceso].barra.inicio.astimezone(ET).isoformat(),
                       r=t.isoformat())
            registros.append(reg)
            maquina.reiniciar(i)
        if registros:
            if registros[0]["tipo"] == "VWAP":
                for maquina in self.maquinas.values():
                    maquina.reiniciar(i)
            return registros
        if (ventana and z is not None and abs(z) >= .5
                and (not self.eventos or e-self.eventos[-1] >= 60*MIN)
                and (self.ultimo_control is None or e-self.ultimo_control >= 60*MIN)):
            d = 1 if z > 0 else -1
            if self.maquinas[d].estado != "RETROCESO":
                registros.append(self._registro("CONTROL", d, e))
                self.ultimo_control = e
        return registros


class Controles:
    """Una cola por serie (diagnóstico o prospectiva) y ETF, en orden temporal."""
    def __init__(self, etf):
        self.etf = etf
        self.pendientes = []
        self.indice = -1
        self.dia = None
        self._vistos = {}

    def abrir(self, dia):
        if self.dia is not None and dia <= self.dia:
            raise ValueError("sesiones desordenadas")
        self.dia = dia
        self._vistos.clear()
        self.indice += 1
        vencidos = [r["id"] for i, r in self.pendientes if self.indice-i > 5]
        self.pendientes = [(i, r) for i, r in self.pendientes if self.indice-i <= 5]
        return vencidos

    def registrar(self, r):
        e = datetime.fromisoformat(r["E"])
        if r["etf"] != self.etf or e.date() != self.dia:
            raise ValueError("registro fuera de la sesión activa")
        if r["id"] in self._vistos:
            return self._vistos[r["id"]]
        self._vistos[r["id"]] = None
        if r["tipo"] == "VWAP":
            self.pendientes.append((self.indice, r.copy()))
        elif r["tipo"] == "CONTROL" and r["cubeta"] is not None:
            for k, (i, evento) in enumerate(self.pendientes):
                if (self.indice > i and e >= datetime.fromisoformat(evento["E"])+65*MIN
                        and all(evento[f] == r[f] for f in ("d", "franja", "cubeta"))):
                    self.pendientes.pop(k)
                    self._vistos[r["id"]] = evento["id"]
                    return evento["id"]
        return None


def costes_nbbo(entrada, salida, cantidad, d, *, vertical=False, prestamo=0., bil=None):
    """Pares (bid,ask) por pata, previamente validados. Sizing ×1 ya congelado.

    Para una vertical se pasan la pata larga y luego la corta (d del ETF se ignora).
    prestamo y bil son importes USD devengados. bil=None indica yield desconocido.
    """
    signos = (1, -1) if vertical else (d,)
    if (len(entrada) != len(signos) or len(salida) != len(signos)
            or d not in (-1, 1) or cantidad <= 0):
        raise ValueError("patas, dirección o tamaño inválidos")
    for bid, ask in (*entrada, *salida):
        if not (0 < bid <= ask and isfinite(ask)):
            raise ValueError("cotización inválida")
    mult = cantidad*(100 if vertical else 1)
    mid = sum(signo*(sum(fin)-sum(ini))/2 for signo, ini, fin in zip(signos, entrada, salida))*mult
    spread = sum(ask-bid for bid, ask in (*entrada, *salida))*mult/2
    comision = 4*.65*cantidad if vertical else 2*max(1., .005*cantidad)
    return [dict(x=x, cantidad=cantidad, pnl_mid=mid, spread=x*spread, comisiones=x*comision,
                 prestamo=x*prestamo, bil=bil,
                 neto=None if bil is None else mid-x*(spread+comision+prestamo)+bil)
            for x in (1, 2)]
