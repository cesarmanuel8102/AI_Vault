# Resumen semanal brazo shadow Muse-LLM — semana del 2026-12-28 al 2026-12-31

Categoría shadow separada: nunca sumar con fills reales ni canarios. Sin órdenes nunca; IBKR solo como fuente de precios de solo lectura (client ID 19762, placeOrder/cancelOrder anulados en código).
Benchmarks (cash/SPY/BTC) se reportan como gap/regret, nunca como PnL perdido.

- Semana corta: lunes 2026-12-28 a jueves 2026-12-31 (viernes 2027-01-01 feriado NYSE; jueves 2026-12-31 sesión completa 09:30–16:00 ET, verificada en el ciclo 105). Este resumen se empuja tras el último ciclo de la semana, el 111 (2026-12-31T15:41:57-05:00).
- Ciclos de la semana: 52 (13 cada día, 28–31). Acumulado de la serie: 111 ciclos (2026-12-18 a 2026-12-31).
- Etapa A: conteo mínimo alcanzado el 2026-12-31 en el ciclo 100/100; al cierre de la semana 111 ciclos, errores registrados: 0, supervivencia 111/111. Contraste pareado degenerado: HOLD/NO_TRADE en todos los ciclos, sin valor económico demostrado; Etapa B exige ≥12 semanas y ≥60 cierres por brazo.
- Determinista COMBO_85_15_TSMOM v2: HOLD en 52/52 ciclos de la semana (111/111 acumulado; fuera del rebalanceo mensual, posiciones: cash sin posiciones registradas, pesos no fabricados).
- LLM Muse: NO_TRADE en 52/52 ciclos de la semana (111/111 acumulado; familia ABSTENCION_SIN_EDGE_INTRADIA, contrafactual cash registrado en cada ciclo).
- Capital shadow por brazo: USD 10000, intacto en efectivo en ambos brazos; órdenes: 0.
- Fuente de precios e IBKR: IBKR live (marketDataType=1, 9/9 ETFs con bid/ask/last) en 51/52 ciclos de la semana; único fallo el ciclo 86 (2026-12-30 09:43 ET, error 502, fallback público Finnhub declarado en el ciclo, sin fabricar precios), recuperado en el ciclo siguiente. BTC-USD por proxy público declarado (BTC/USDT Binance vía Finnhub, no Paxos). Denominador sellado por día (den-shadow-2026-12-28 a 2026-12-31): 13/13 capturadas cada día, capture_failure 0, degradadas_fallback_publico 1 en total (ciclo 86), senales=null por contraste degenerado.
- Contrafactuales NO_TRADE puntuados esta semana contra el cierre oficial de SPY de cada día (gap/regret de la abstención frente a SPY, nunca PnL perdido; costos ×1/×2 = USD 0 por no operar; ciclos vecinos correlacionados, Etapa B con bloques no solapados):
  - 2026-12-24 (7, sesión acortada; cierre SPY 740.23): retorno medio referencia→cierre +0.1013 %, mediana +0.0974 %, SPY subió tras la referencia en 7/7.
  - 2026-12-28 (13; cierre SPY 738.58): retorno medio +0.1658 %, mediana +0.1750 %, SPY subió en 11/13.
  - 2026-12-29 (13; cierre SPY 736.27): retorno medio −0.0007 %, mediana +0.0156 %, SPY subió en 7/13.
  - 2026-12-30 (13; cierre SPY 729.61): retorno medio −0.2223 %, mediana −0.2065 %, SPY subió en 3/13.
  - Lectura honesta: la abstención dejó gap frente a SPY los días alcistas y evitó la caída del 30-dic como regret favorable; eso mide costo de oportunidad como regret, no una pérdida ni una ganancia, y sin mecanismo validado no habilita operar. n efectivo mucho menor que 46 por correlación intradía.
- Pendientes de puntuar: 13 contrafactuales NO_TRADE del 2026-12-31 (ciclos 99–111) con horizonte al cierre de las 16:00 ET; la puntuación contra el cierre oficial queda para el siguiente ciclo en ventana, sin fabricar el cierre.
- Referencias de ciclo de la semana: SPY 735.22 (ciclo 60) → 722.98 (ciclo 111), −1.6648 % entre referencias; BTC proxy 48423.05 → 49295.54, +1.8018 % entre referencias. Gap/regret, no PnL.
- Juicio económico: ninguno todavía. Etapa B exige ≥12 semanas y ≥60 cierres por brazo; reinstalación de un LLM en el loop solo si P(esperanza neta ×2 > 0) ≥ 0,90 y P(valor añadido vs determinista > 0) ≥ 0,90.
