#!/usr/bin/env python3
"""Test de la enmienda 2026-12-20: el mes malo permanece en la curva.

Escenario: enero de 2027, posición abierta, la salida falla, el precio cae,
hay un día sin valoración, un rebalanceo omitido en pausa y el cierre final
paga comisión. La evaluación operativa FALLA; aun así el mes y su pérdida
completa (caída + comisión) permanecen en la serie económica principal,
los benchmarks avanzan en las mismas fechas y el inicio no se desplaza.

Ejecutar:  python3 test_serie_economica_integra.py
"""
from datetime import date, timedelta

from serie_economica import Dia, SerieEconomica

INICIO = date(2027, 1, 4)       # primer rebalanceo programado (señal 2026-12-31)
ENDPOINT = date(2027, 1, 31)    # fin del mes del escenario
CAPITAL = 10_000.0


def construir_escenario() -> SerieEconomica:
    s = SerieEconomica("PAPER_SIMULADO_MUSE", INICIO, ENDPOINT, CAPITAL)
    bil, pasiva = CAPITAL, CAPITAL
    for i in range((ENDPOINT - INICIO).days + 1):
        fecha = INICIO + timedelta(days=i)
        bil *= 1.0001           # BIL avanza cada día, también en pausa
        pasiva *= 1.001         # mezcla pasiva 85/15 SPY/BTC, mismas fechas
        dia = Dia(fecha=fecha, categoria="PAPER_SIMULADO_MUSE",
                  equity=CAPITAL, benchmark_bil=bil,
                  benchmark_pasiva_85_15=pasiva)
        if fecha == INICIO:
            # Posición abierta: 8.500 en ETFs/BTC + 1.500 cash/BIL.
            dia.rebalanceo_programado = True
            dia.rebalanceo_ejecutado = True
            dia.comisiones = 10.0
            dia.equity = CAPITAL - 10.0
        elif fecha == date(2027, 1, 15):
            # Fallo de salida: la orden de venta no se ejecuta; la posición
            # real sigue abierta y expuesta. Pausa: sin órdenes desde aquí.
            dia.incidencias.append("fallo_salida: orden no ejecutada")
            dia.en_pausa = True
            dia.equity = 9_990.0
        elif fecha > date(2027, 1, 15):
            dia.en_pausa = True  # la pausa impide órdenes, no la medición
            dia.equity = 9_990.0
        if fecha == date(2027, 1, 20):
            dia.equity = None    # valoración ausente: dato ausente
        if fecha == date(2027, 1, 22):
            # Caída del 20 % sobre la posición de 8.500 que no se pudo cerrar.
            dia.equity = 9_990.0 - 0.20 * 8_500.0        # 8.290
        if fecha > date(2027, 1, 22):
            dia.equity = 8_290.0
        if fecha == date(2027, 1, 29):
            # Rebalanceo programado omitido por la pausa: queda registrado.
            dia.rebalanceo_programado = True
            dia.rebalanceo_ejecutado = False
        if fecha == ENDPOINT:
            # Cierre final (intervención) con comisión: entra en la serie.
            dia.intervenciones.append("cierre_manual_tras_fallo_salida")
            dia.comisiones = 25.0
            dia.equity = 8_290.0 - 25.0                  # 8.265
        s.registrar(dia)
    return s


def main() -> None:
    s = construir_escenario()
    curva = s.curva_principal()
    operativa = s.vista_operativa()
    enero = s.resumen_mensual(2027, 1)

    # 1. Todos los días del calendario están en la curva principal.
    assert len(curva) == (ENDPOINT - INICIO).days + 1 == 28, len(curva)
    assert curva[0]["fecha"] == INICIO and curva[-1]["fecha"] == ENDPOINT

    # 2. La evaluación operativa falla (incidencia, intervención, omisión,
    #    valoración pendiente) y eso NO retira el mes ni la pérdida.
    assert operativa["evaluacion_operativa"] == "FALLO", operativa
    assert operativa["rebalanceos_omitidos"] == [date(2027, 1, 29)]
    assert operativa["valoracion_pendiente"] == [date(2027, 1, 20)]
    assert enero is not None
    assert enero["equity_fin"] == 8_265.0, enero
    assert enero["pnl_mes"] == -1_735.0, enero        # caída + comisiones
    assert enero["comisiones_mes"] == 35.0, enero     # 10 apertura + 25 cierre
    assert enero["retorno_mes"] == 8_265.0 / 10_000.0 - 1.0
    assert enero["provisional"] is False

    # 3. La pérdida está en la curva día a día, también durante la pausa,
    #    y en pausa no se permiten órdenes pero los benchmarks avanzan.
    por_fecha = {d["fecha"]: d for d in curva}
    assert por_fecha[date(2027, 1, 22)]["equity"] == 8_290.0
    assert por_fecha[date(2027, 1, 25)]["en_pausa"] is True
    assert por_fecha[date(2027, 1, 25)]["ordenes_permitidas"] is False
    assert (por_fecha[date(2027, 1, 25)]["benchmark_bil"]
            > por_fecha[date(2027, 1, 15)]["benchmark_bil"])
    assert (por_fecha[date(2027, 1, 25)]["benchmark_pasiva_85_15"]
            > por_fecha[date(2027, 1, 15)]["benchmark_pasiva_85_15"])

    # 4. Valoración ausente: dato ausente con última válida y antigüedad,
    #    provisional; sin retorno cero fabricado ni día eliminado.
    hueco = por_fecha[date(2027, 1, 20)]
    assert hueco["equity"] is None and hueco["provisional"] is True
    assert hueco["ultima_valida"] == 9_990.0 and hueco["antiguedad_dias"] == 1
    retornos = s.retornos_definitivos()
    # Ningún retorno (cero o no) se fabrica para el día sin valoración.
    assert all(r["hasta"] != date(2027, 1, 20) for r in retornos)
    intervalo = [r for r in retornos if r["hasta"] == date(2027, 1, 21)]
    assert intervalo and intervalo[0]["dias"] == 2, intervalo  # hueco íntegro

    # 5. El primer fallo no desplaza el inicio ni acorta la serie.
    assert s.inicio == INICIO and s.endpoint == ENDPOINT

    # 6. PAPER_SIMULADO_MUSE y fills IBKR no se fusionan.
    try:
        s.registrar(Dia(fecha=INICIO, categoria="IBKR", equity=10_000.0,
                        benchmark_bil=10_000.0,
                        benchmark_pasiva_85_15=10_000.0))
    except ValueError:
        pass
    else:
        raise AssertionError("un fill IBKR entró en la serie simulada")

    print("OK: enero permanece en la curva principal con PnL -1.735 USD "
          "(caída + comisiones) aunque la evaluación operativa FALLA; "
          "28/28 días, benchmarks avanzando en pausa, hueco de valoración "
          "provisional sin retorno cero, inicio sin desplazar.")


if __name__ == "__main__":
    main()
