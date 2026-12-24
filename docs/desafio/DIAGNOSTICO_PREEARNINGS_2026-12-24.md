# Diagnóstico cerrado straddle largo pre-earnings (2026-12-24)

Spec congelada del comité (`COMITE_IDEAS_WEB_OPCIONES_2026-12-24.md`, SHA
f3f9bc89), ordenada por Csar el 2026-12-24. Hipótesis de Gao, Xing y Zhang:
comprar straddle ATM 3 sesiones antes de earnings y cerrar sin atravesar el
anuncio.

## Conteo 2026 (sin órdenes, sin P&L)

- Proyecto QC 41586977, backtest "Calculating Orange Goat",
  ID 1f7cd8c9a6ced07ba5edfc5030a1e055, `diag_mode=count`.
- **Diag executable entries: 0** (mínimo prerregistrado: 12).
- Too big 2pct: 116. No quote: 4. Guard reject (spread): 0. Órdenes: 0.
- Log FIN: `ejecutables=0 reject_spread=0 sin_quote=4 grande=116`.
- Débitos observados: el straddle ATM más barato del universo costaba
  USD 2,07 por acción (USD 207 por contrato), por encima del tope de prima
  de USD 200 (2 % de USD 10.000); la mayoría entre USD 500 y USD 8.735.

## Veredicto

**Inoperable a USD 10.000 con prima ≤2 %: el straddle ATM no cabe.**
Según el prerregistro no se corrió la corrida de dinero; no hay veredicto
de dinero. El mecanismo no queda falsificado, queda aparcado por tamaño:
sería medible con capital mayor o sizing distinto, pero bajar el sizing o
retocar el universo para que quepa sería cambiar la spec tras ver el
conteo. Nada a paper. Sin órdenes IBKR.

Desviación declarada en el prerregistro: calendario de earnings 2026
embebido como fechas programadas típicas, porque QC no ofrece calendario
futuro point-in-time.
