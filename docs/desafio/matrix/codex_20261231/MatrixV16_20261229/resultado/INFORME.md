# Matrix V16 · vetos a las entradas directas del Scanner

[Backtest QC 41893021 / 184622487fac826410ec2d1363659f6b](https://www.quantconnect.com/project/41893021/184622487fac826410ec2d1363659f6b) · [Protocolo](../PROTOCOLO.md) · [Fallo previo](../JUEZ.md) · [Conclusión posterior](../DICTAMEN.md)

## Diseño y objeciones del comité

Se reevalúan 1.251 sesiones de enero de 2022 a 28/12/2026. El historial incluye el periodo que motivó el cambio y el que dio origen a V14-E. No permite validar resultados futuros. La cuenta de cada alternativa arranca con 10.000 USD. USD acumulados tras cruce de puntas y 1 USD por lado. Estrés añade 1 USD y media horquilla por lado. El efectivo rinde cero. Una opción 0DTE por entrada, sin reemplazo. Se mantienen las reglas H3. Los drawdowns se miden por cierres desde el máximo de saldo previo, incluyendo capital inicial.

Las señales se fijan con información de las 10:31 ET. Una alerta conserva el dinero en efectivo y afecta solo a entradas directas de las 10:32. Se mantienen los rescates originales a las 10:38. Los días de NVDA no se sustituyen al excluirla. Los ETF pueden contener NVDA.

- [S · fiscal estadístico](../S.md). Se veta si el subyacente retrocede desde el cierre de las 10:28 contra la dirección propuesta. Hipótesis principal. Un retroceso también puede anticipar continuación.
- [B · mercado](../B.md). Tanto SPY como QQQ van en contra desde la apertura. Sus componentes están correlacionados.
- [M · microestructura](../M.md). Horquilla relativa superior al percentil 90 de las últimas 60 candidatas previas con dato. El juez agrupa activos y lados por falta de observaciones por contrato. La comparación puede mezclar niveles de liquidez distintos.
- SB requiere simultáneamente S y B. La [propuesta de VWAP y cinco minutos](../T.md) quedó fuera por solapamiento y multiplicidad.

## Comparación emparejada

### Con NVDA

64 directas con 30 ganadoras y 34 perdedoras. Casos sin datos suficientes para vetar en S, B y M respectivamente, 0, 0 y 19. Se conserva la operación original en cada regla sin datos.

| Método | Op. | Neto | Δ neto | Peor | DD | DD % | Estrés | Ganadoras vetadas | Perdedoras evitadas |
|---|---|---|---|---|---|---|---|---|---|
| V14-E | 94 | 1404 | 0 | −168 | −460 | −4,54 | 943 | 0 | 0 |
| S | 68 | 1447 | 43 | −168 | −351 | −3,45 | 1106 | 9 | 17 |
| B | 83 | 1089 | −315 | −168 | −599 | −5,16 | 675,5 | 6 | 5 |
| M | 91 | 1239 | −165 | −168 | −460 | −4,54 | 806,5 | 2 | 1 |
| SB | 88 | 1277 | −127 | −168 | −460 | −4,56 | 838 | 3 | 3 |

| Veto | Ahorro | Ganancia omitida | Δ sin mejor día | % pierden vetadas | % pierden conservadas | IC 95 % mín. | IC 95 % máx. |
|---|---|---|---|---|---|---|---|
| S | 709 | 666 | −110 | 65,39 | 44,74 | −719,02 | 744 |
| B | 123 | 438 | −375 | 45,45 | 54,72 | −837 | 91 |
| M | 22 | 187 | −187 | 33,33 | 54,1 | −490 | 44 |
| SB | 66 | 193 | −187 | 50 | 53,45 | −466 | 128 |

El intervalo se refiere al efecto neto frente a V14-E. Los porcentajes de pérdidas solo comparan entradas directas. [Diagnóstico por sentido y por datos suficientes](diagnostico.csv), en fracciones.

#### Estabilidad del incremento neto frente a V14-E por año

| metodo | 2022 | 2023 | 2024 | 2025 | 2026 | 2022-23 | 2024-26 |
|---|---|---|---|---|---|---|---|
| S | 131 | 33 | −23 | −355 | 257 | 164 | −121 |
| B | 4 | −69 | 0 | −63 | −187 | −65 | −250 |
| M | 0 | 0 | 0 | −58 | −107 | 0 | −165 |
| SB | 4 | −46 | 0 | −13 | −72 | −42 | −85 |

### Sin NVDA directa

49 directas con 22 ganadoras y 27 perdedoras. Casos sin datos suficientes para vetar en S, B y M respectivamente, 0, 0 y 19. Se conserva la operación original en cada regla sin datos.

| Método | Op. | Neto | Δ neto | Peor | DD | DD % | Estrés | Ganadoras vetadas | Perdedoras evitadas |
|---|---|---|---|---|---|---|---|---|---|
| V14-E | 69 | 902 | 0 | −168 | −349 | −3,44 | 548,5 | 0 | 0 |
| S | 46 | 810 | −92 | −168 | −240 | −2,35 | 567 | 9 | 14 |
| B | 61 | 575 | −327 | −168 | −452 | −4,1 | 260 | 5 | 3 |
| M | 67 | 715 | −187 | −168 | −349 | −3,44 | 382,5 | 2 | 0 |
| SB | 65 | 713 | −189 | −168 | −349 | −3,46 | 376 | 3 | 1 |

| Veto | Ahorro | Ganancia omitida | Δ sin mejor día | % pierden vetadas | % pierden conservadas | IC 95 % mín. | IC 95 % máx. |
|---|---|---|---|---|---|---|---|
| S | 574 | 666 | −245 | 60,87 | 50 | −823 | 583,02 |
| B | 61 | 388 | −357 | 37,5 | 58,54 | −829 | 38 |
| M | 0 | 187 | −187 | 0 | 57,45 | −503 | 0 |
| SB | 4 | 193 | −193 | 25 | 57,78 | −512 | 4 |

El intervalo se refiere al efecto neto frente a V14-E. Los porcentajes de pérdidas solo comparan entradas directas. [Diagnóstico por sentido y por datos suficientes](diagnostico.csv), en fracciones.

#### Estabilidad del incremento neto frente a V14-E por año

| metodo | 2022 | 2023 | 2024 | 2025 | 2026 | 2022-23 | 2024-26 |
|---|---|---|---|---|---|---|---|
| S | 131 | 33 | −23 | −355 | 122 | 164 | −256 |
| B | 4 | −69 | 0 | −13 | −249 | −65 | −262 |
| M | 0 | 0 | 0 | −58 | −129 | 0 | −187 |
| SB | 4 | −46 | 0 | −13 | −134 | −42 | −147 |

## Detalle de las alertas de la regla principal

| Fecha | Subyacente | Lado | Resultado original | Estrés original |
|---|---|---|---|---|
| 2022-03-25 | INTC | call | −37 | −41 |
| 2022-05-20 | WMT | put | −56 | −62,5 |
| 2022-07-29 | AMD | call | −34 | −37 |
| 2022-10-07 | XOM | call | −4 | −7,5 |
| 2023-02-03 | AAPL | call | 51 | 47,5 |
| 2023-02-24 | NFLX | put | −21 | −29 |
| 2023-03-24 | AMD | put | 46 | 43 |
| 2023-07-06 | SPY | put | −16 | −19 |
| 2023-07-14 | AMD | call | −60 | −65 |
| 2023-08-11 | DIS | call | −33 | −36 |
| 2024-04-11 | SPY | put | −57 | −60,5 |
| 2024-07-11 | QQQ | put | 80 | 76,5 |
| 2025-03-04 | SPY | put | 100 | 94 |
| 2025-03-11 | SPY | put | 113 | 108,5 |
| 2025-08-01 | AAPL | put | 42 | 29,5 |
| 2025-10-03 | PLTR | put | 87 | 78 |
| 2025-10-17 | SLV | put | 13 | 9 |
| 2026-03-13 | TSLA | put | 134 | 128 |
| 2026-04-30 | QQQ | put | −153 | −156,5 |
| 2026-08-24 | SLV | put | −6 | −9,5 |
| 2026-09-04 | NVDA | call | −60 | −63 |
| 2026-09-18 | NVDA | call | −2 | −4,5 |
| 2026-10-02 | TLT | call | −20 | −23 |
| 2026-11-06 | SPCX | call | −18 | −23 |
| 2026-11-09 | SPCX | call | −59 | −63 |
| 2026-12-04 | NVDA | put | −73 | −77 |

## Verificación

QC ejecutó S con NVDA de forma nativa. 136 órdenes simuladas, saldo final $11,447.00, comisiones -$136.00, 0 posiciones u órdenes pendientes, 0 órdenes inválidas. El resto son libros paralelos calculados en LEAN. Se cotejaron las 288 selecciones de las 10:31, incluidas las fallidas, contra el registro original de [E40](https://www.quantconnect.com/project/41890180/17ec8887a5ae867aa59b51bc27430050). Se comprobaron las 10 carteras y se conciliaron contrato, lado, precio, hora, comisión y saldo de las órdenes nativas.

50.000 remuestreos emparejados de los 60 meses, con meses vacíos y diciembre de 2026 parcial. El intervalo descriptivo no corrige la selección histórica. Los límites unilaterales ajustados por 16 comparaciones están en [resumen](resumen.csv). No se añade evidencia independiente al reutilizar meses ni al excluir NVDA.

[Carteras](carteras.csv) · [Señales antes del veto](senales.csv) · [Periodos](periodos.csv) · [Atribución por activo](atribucion.csv). En carteras, una fila con trade=0 describe una operación descartada y conserva los horarios de referencia.
