"""Serie económica principal íntegra 85/15 (enmienda 2026-12-20).

Implementación de referencia mínima de las reglas de medición enmendadas:
- Todos los días/meses desde el inicio fijado hasta el endpoint están en la
  serie principal, haya o no pausa, fallo operativo o rebalanceo omitido.
- La pausa impide órdenes; el calendario y los benchmarks siguen avanzando.
- Valoración ausente = dato ausente (última válida + antigüedad, provisional),
  nunca retorno cero fabricado ni periodo eliminado.
- La vista operativa (disponibilidad, rebalanceos, incidencias,
  intervenciones, valoración pendiente) es separada: que falle no retira
  ningún día ni pérdida de la curva económica principal.
- PAPER_SIMULADO_MUSE y fills IBKR son series separadas; no se fusionan.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

CATEGORIAS = ("PAPER_SIMULADO_MUSE", "IBKR")


@dataclass
class Dia:
    fecha: date
    categoria: str
    equity: float | None          # None = valoración ausente (dato ausente)
    benchmark_bil: float          # mismo calendario, avanza siempre
    benchmark_pasiva_85_15: float  # mezcla pasiva SPY/BTC, mismas fechas
    en_pausa: bool = False        # pausa = sin órdenes, no sin medición
    ordenes_permitidas: bool = True
    incidencias: list[str] = field(default_factory=list)
    intervenciones: list[str] = field(default_factory=list)
    rebalanceo_programado: bool = False
    rebalanceo_ejecutado: bool = False
    comisiones: float = 0.0       # reales/modeladas según categoría, x1


class SerieEconomica:
    """Una serie por categoría; el inicio fijado nunca se desplaza."""

    def __init__(self, categoria: str, inicio: date, endpoint: date,
                 capital_inicial: float = 10_000.0):
        if categoria not in CATEGORIAS:
            raise ValueError(f"categoría no separada/válida: {categoria}")
        if endpoint < inicio:
            raise ValueError("endpoint anterior al inicio")
        self.categoria = categoria
        self.inicio = inicio          # fijado: el primer fallo no lo mueve
        self.endpoint = endpoint
        self.capital_inicial = capital_inicial
        self.dias: dict[date, Dia] = {}

    def registrar(self, dia: Dia) -> None:
        if dia.categoria != self.categoria:
            raise ValueError(
                "no se fusionan categorías: "
                f"{dia.categoria} no entra en la serie {self.categoria}")
        if not (self.inicio <= dia.fecha <= self.endpoint):
            raise ValueError(f"{dia.fecha} fuera de [inicio, endpoint]")
        if dia.en_pausa:
            dia.ordenes_permitidas = False
        self.dias[dia.fecha] = dia

    def calendario(self) -> list[date]:
        n = (self.endpoint - self.inicio).days
        return [self.inicio + timedelta(days=i) for i in range(n + 1)]

    def curva_principal(self) -> list[dict]:
        """Todos los días del calendario, sin eliminar ninguno.

        Día sin valoración registrada o con equity=None: queda en la curva
        como dato ausente, con última valoración válida y su antigüedad,
        marcado provisional. No se inserta retorno cero.
        """
        curva, ultima_valida, fecha_ultima = [], None, None
        for fecha in self.calendario():
            dia = self.dias.get(fecha)
            if dia is not None and dia.equity is not None:
                ultima_valida, fecha_ultima = dia.equity, fecha
                curva.append({
                    "fecha": fecha, "equity": dia.equity,
                    "ultima_valida": ultima_valida, "antiguedad_dias": 0,
                    "provisional": False,
                    "benchmark_bil": dia.benchmark_bil,
                    "benchmark_pasiva_85_15": dia.benchmark_pasiva_85_15,
                    "en_pausa": dia.en_pausa,
                    "ordenes_permitidas": dia.ordenes_permitidas,
                })
            else:
                curva.append({
                    "fecha": fecha, "equity": None,  # dato ausente
                    "ultima_valida": ultima_valida,
                    "antiguedad_dias": (None if fecha_ultima is None
                                        else (fecha - fecha_ultima).days),
                    "provisional": True,
                    # benchmarks del día si se registraron; si no, ausentes
                    "benchmark_bil": dia.benchmark_bil if dia else None,
                    "benchmark_pasiva_85_15": (
                        dia.benchmark_pasiva_85_15 if dia else None),
                    "en_pausa": dia.en_pausa if dia else False,
                    "ordenes_permitidas": (
                        dia.ordenes_permitidas if dia else True),
                })
        return curva

    def retornos_definitivos(self) -> list[dict]:
        """Retornos solo entre valoraciones válidas.

        Si hubo un hueco de valoración, el retorno del intervalo completo
        entra íntegro al restablecerse (marcado con su longitud); los días
        del hueco no reciben retorno cero.
        """
        validos = [(d.fecha, d.equity) for d in
                   (self.dias[f] for f in sorted(self.dias))
                   if d.equity is not None]
        return [{"desde": f0, "hasta": f1, "dias": (f1 - f0).days,
                 "retorno": e1 / e0 - 1.0}
                for (f0, e0), (f1, e1) in zip(validos, validos[1:])]

    def resumen_mensual(self, anio: int, mes: int) -> dict | None:
        """El mes permanece en la serie aunque la operativa haya fallado."""
        del_mes = [self.dias[f] for f in sorted(self.dias)
                   if f.year == anio and f.month == mes]
        if not del_mes:
            return None
        validos = [d for d in del_mes if d.equity is not None]
        previo = [self.dias[f] for f in sorted(self.dias)
                  if f < del_mes[0].fecha and self.dias[f].equity is not None]
        equity_inicio = previo[-1].equity if previo else self.capital_inicial
        equity_fin = validos[-1].equity if validos else None
        return {
            "anio": anio, "mes": mes,
            "equity_inicio": equity_inicio, "equity_fin": equity_fin,
            "retorno_mes": (None if equity_fin is None
                            else equity_fin / equity_inicio - 1.0),
            "pnl_mes": (None if equity_fin is None
                        else equity_fin - equity_inicio),
            "comisiones_mes": sum(d.comisiones for d in del_mes),
            "provisional": equity_fin is None or del_mes[-1].equity is None,
            "benchmark_bil_fin": del_mes[-1].benchmark_bil,
            "benchmark_pasiva_85_15_fin": del_mes[-1].benchmark_pasiva_85_15,
        }

    def vista_operativa(self) -> dict:
        """Vista (b), separada de la económica: su fallo no borra la curva."""
        dias = [self.dias[f] for f in sorted(self.dias)]
        programados = [d for d in dias if d.rebalanceo_programado]
        ejecutados = [d for d in programados if d.rebalanceo_ejecutado]
        omitidos = [d.fecha for d in programados if not d.rebalanceo_ejecutado]
        incidencias = [i for d in dias for i in d.incidencias]
        intervenciones = [i for d in dias for i in d.intervenciones]
        pendientes = [d.fecha for d in dias if d.equity is None]
        ok = (not incidencias and not intervenciones and not omitidos
              and not pendientes)
        return {
            "evaluacion_operativa": "OK" if ok else "FALLO",
            "dias_registrados": len(dias),
            "dias_calendario": len(self.calendario()),
            "disponibilidad": (len(dias) / len(self.calendario())
                               if self.calendario() else None),
            "rebalanceos_programados": len(programados),
            "rebalanceos_ejecutados": len(ejecutados),
            "rebalanceos_omitidos": omitidos,
            "incidencias": incidencias,
            "intervenciones": intervenciones,
            "valoracion_pendiente": pendientes,
        }
