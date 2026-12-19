# Paridad 85/15 en QuantConnect — resultado (2026-12-18)

Proyecto QC COMBO_85_15_PARIDAD_QC (ID 41245591), backtest «Calm Red Orange
Salamander» (8ccd951482f612fb74b5773b6190c579), 2015-10-01→2026-12-01,
USD 10.000, resolución diaria. Expectativa pre-registrada en
PREREGISTRO_PARIDAD_85_15_QC.md antes de correr.

Resultado QC: equity final USD 51.754,01 (local base USD 50.545; rango
pre-registrado 45.000–55.000 ✓), CAGR 15,84 % (local 15,60 % ✓), drawdown
16,2 % (local 15,65 % ✓), vol anual QC 9,5 %, fees USD 682,64, 802 órdenes,
135 REBAL, 0 SKIP. Sharpe QC 0,901 no comparable directamente: QC lo calcula
con otra convención (benchmark/tasa) que el local rf=0 (1,316); no usar como
discrepancia de implementación.

Pesos: primera y última señal idénticas al CSV local (2015-09-30 y
2026-11-30, cash 0,6611 y 0,8111 exactos). Diferencias puntuales por datos
cerca de umbrales cero (2015-10-30: TLT/GLD difieren un escalón) y una
diferencia de definición declarada: BTC local = 252 observaciones alineadas
a días ETF (~363 días calendario), QC = 252 barras diarias cripto calendario;
en 2026-10-30 el signo difiere (QC +13,9 % largo, local flat). Es la
ambigüedad ficha/implementación ya declarada ante el auditor, no un bug nuevo.

Veredicto: paridad de implementación confirmada por segundo motor dentro del
rango pre-registrado. No prueba edge ni mueve el listón: P honesta sigue
0,8814/0,8703 < 0,90.
