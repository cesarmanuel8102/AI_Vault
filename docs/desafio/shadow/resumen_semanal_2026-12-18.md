# Resumen semanal brazo shadow Muse-LLM — semana del 2026-12-18

Categoría shadow separada: nunca sumar con fills reales ni canarios. Sin órdenes, sin broker.
Benchmarks (cash/SPY/BTC) se reportan como gap/regret, nunca como PnL perdido.

- Ciclos registrados: 13 (2026-12-18T09:41:57-05:00 a 2026-12-18T15:41:57-05:00), todos el viernes 2026-12-18, primer día de la serie.
- Etapa A: 13/100 ciclos mínimos; errores registrados: 0; supervivencia 13/13.
- Determinista COMBO_85_15_TSMOM v2: {'HOLD': 13} (fuera del rebalanceo mensual; posiciones: cash sin posiciones registradas, pesos no fabricados).
- LLM Muse: {'NO_TRADE': 13} (familia ABSTENCION_SIN_EDGE_INTRADIA; contrafactual cash registrado en cada ciclo).
- Capital shadow por brazo: USD 10000, intacto en efectivo en ambos brazos; órdenes: 0.
- Predicciones pendientes de puntuar: 13 contrafactuales NO_TRADE sobre SPY con horizonte al cierre del 2026-12-18. Este resumen se empuja en el último ciclo dentro de ventana (15:41 ET), antes del cierre; la puntuación a precio de cierre con costos x1/x2 queda para el siguiente ciclo en ventana, sin fabricar el cierre.
- SPY: 716.705 (ciclo 1) -> 726.93 (ciclo 13), +1.43% entre referencias de ciclo; gap/regret frente a cash pendiente del cierre oficial.
- BTC (proxy BTC/USDT Binance vía Finnhub, no Paxos): 44440.41 -> 45633.16, +2.68% entre referencias; gap/regret pendiente.
- Régimen pre-registrado: `quad_witching_2026-12-18` en todos los ciclos del día y `nasdaq100_reconstitution_close` en el ciclo de cierre (13). Volumen/flujos de hoy = mecánica de vencimiento, no convicción; ningún resultado de hoy cuenta por sí solo como evidencia económica. Etapa B debe estratificar/excluir estos ciclos en análisis de sensibilidad declarado, sin borrarlos.
- Fuente de precios: Finnhub vía browser.search (vertical finance), desviación registrada frente a Yahoo Finance citado en el protocolo; hora de cada dato en ciclos.jsonl (registro local append-only).
- Juicio económico: ninguno todavía. Etapa B exige >=12 semanas y >=60 cierres por brazo; reinstalación de un LLM solo si P(esperanza neta x2 > 0) >= 0,90 y P(valor añadido vs determinista > 0) >= 0,90.
