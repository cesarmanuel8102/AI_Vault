# OPT_PUTSPREAD_SPY_25D_MENSUAL — primera medición ejecutable (QC lab)

Fecha: 2026-12-18. Proyecto QC 41244015, backtest «Formal Red Orange Pony»
(algorithm ID 1b8b70d4a452daf79740089516eff97a), 2016-01-01→2026-12-01,
capital USD 10.000, resolución minuto, cadenas reales bid/ask.

Expectativa escrita antes de correr (proxy Cboe PUT Fase 2): P 0,806,
correlación 0,43 con 85/15; familia probablemente mediocre y correlacionada.

Resultado válido (v1.2, orden combo Leg.create ratio −1/+1, venta inmediata
de asignaciones): retorno neto +23,84 %, CAGR 1,98 %, Sharpe −0,063,
drawdown máximo 21,7 %, 316 órdenes, 166 trades cerrados, win rate 45 %,
expectancy −0,289, fees USD 272,15, equity final USD 12.383,85.
77 entradas (2016-01-15→2026-08-21; no todos los meses: posiciones/asignaciones
bloquean), 7 limpiezas de asignación, 1 margin call 2022-09-16.

Corridas descartadas el mismo día: v1 artefacto +208 % (margen rechazó pata
corta, asignación dejó 46 SPY hasta 2026); v1.1 NameError ComboLeg; ratio
combo mal puesto. Ninguna cuenta como medición.

Veredicto: familia medida con datos ejecutables y débil — CAGR ~2 % con
Sharpe negativo y DD 21,7 % no es tercera fuente ni se acerca al listón.
Coherente con la expectativa previa. No retocar parámetros.
