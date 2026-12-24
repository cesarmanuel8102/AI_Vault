# Resumen semanal brazo shadow Muse-LLM — semana del 2026-12-21 al 2026-12-24

Categoría shadow separada: nunca sumar con fills reales ni canarios. Sin órdenes nunca; IBKR solo como fuente de precios de solo lectura (client ID 19762, placeOrder/cancelOrder anulados en código).
Benchmarks (cash/SPY/BTC) se reportan como gap/regret, nunca como PnL perdido.

- Semana corta: lunes 2026-12-21 a jueves 2026-12-24 (viernes 2026-12-25 feriado NYSE; jueves con cierre anticipado a las 13:00 ET). Este resumen se empuja tras el último ciclo de la semana, el 59 (2026-12-24T12:41:57-05:00), antes del cierre anticipado.
- Ciclos de la semana: 46 (13 el 21, 13 el 22, 13 el 23 y 7 el 24). Acumulado de la serie: 59 ciclos (2026-12-18 a 2026-12-24).
- Etapa A: 59/100 ciclos mínimos; errores registrados: 0; supervivencia 59/59. La Etapa A aún no termina.
- Determinista COMBO_85_15_TSMOM v2: HOLD en 46/46 ciclos de la semana (59/59 acumulado; fuera del rebalanceo mensual, posiciones: cash sin posiciones registradas, pesos no fabricados).
- LLM Muse: NO_TRADE en 46/46 ciclos de la semana (59/59 acumulado; familia ABSTENCION_SIN_EDGE_INTRADIA, contrafactual cash registrado en cada ciclo).
- Capital shadow por brazo: USD 10000, intacto en efectivo en ambos brazos; órdenes: 0.
- Fuente de precios e IBKR: primer ciclo live el 2026-12-21 09:42 ET (marketDataType=1 en 9/9 ETFs); después el Gateway dejó de responder y los ciclos 22-52 registraron 31 fallos consecutivos con fallback a fuente pública declarada en cada ciclo, sin fabricar precios. El 2026-12-24 IBKR volvió live: 7/7 ciclos del día con marketDataType=1 y bid/ask/last en los 9 ETFs, sin errores. BTC-USD por proxy público declarado (BTC/USDT Binance vía Finnhub, no Paxos).
- Contrafactuales NO_TRADE puntuados esta semana contra el cierre oficial de SPY de cada día (gap/regret de la abstención frente a SPY, nunca PnL perdido; costos x1/x2 = USD 0 por no operar; ciclos vecinos correlacionados, Etapa B con bloques no solapados):
  - 2026-12-18 (13, quad witching; cierre SPY 727.39): retorno medio referencia→cierre +0.3653 %, mediana +0.1721 %, SPY subió tras la referencia en 13/13.
  - 2026-12-21 (13; cierre SPY 731.48): retorno medio +0.1361 %, mediana +0.1355 %, SPY subió en 11/13.
  - 2026-12-22 (13; cierre SPY 728.70): retorno medio +0.2443 %, mediana +0.2366 %, SPY subió en 13/13.
  - 2026-12-23 (13; cierre SPY 734.44): retorno medio +0.4391 %, mediana +0.4555 %, SPY subió en 13/13.
  - Lectura honesta: abstenerse dejó gap frente a SPY en una semana alcista; eso mide el costo de oportunidad de la abstención como regret, no una pérdida, y sin mecanismo validado no habilita operar. n efectivo mucho menor que 52 por correlación intradía.
- Pendientes de puntuar: 7 contrafactuales NO_TRADE del 2026-12-24 (ciclos 53-59) con horizonte al cierre anticipado de las 13:00 ET; la puntuación contra el cierre oficial queda para el siguiente ciclo en ventana, sin fabricar el cierre.
- Referencias de ciclo de la semana: SPY 730.515 (ciclo 14) -> 739.07 (ciclo 59), +1.1711 % entre referencias; BTC proxy 44908.89 -> 49807.73, +10.9084 % entre referencias. Gap/regret, no PnL.
- Juicio económico: ninguno todavía. Etapa B exige >=12 semanas y >=60 cierres por brazo; reinstalación de un LLM en el loop solo si P(esperanza neta x2 > 0) >= 0,90 y P(valor añadido vs determinista > 0) >= 0,90.
