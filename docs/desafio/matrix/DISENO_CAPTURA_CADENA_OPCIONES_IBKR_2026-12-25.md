# Diseño — Captura IBKR cadena de opciones en el instante de decidir

Fecha: 2026-12-25. Solo lectura, cliente 19762, sin órdenes.
Objetivo: que la Matrix pese variables con NBBO real, no fills QC.

## Cuándo capturar
En cada evento shadow/paper (VWAP, ELON, Matrix, 85/15 no aplica):
instante de decisión E y salida/horizonte. Snapshot antes de conocer outcome.

## Qué capturar por subyacente (SPY, IWM, SPCX si hay cadena)
- Spot bid/ask/last, marketDataType, timestamp ET y edad de quote.
- Cadena: vencimientos 0–45 DTE, strikes ATM ±10 %, call/put:
  bid/ask/tamaños, IV, delta/gamma/theta/vega modelo IBKR, open interest,
  volumen, multiplicador, conId (sin cuenta ni IP en repo).
- Derivados Matrix: skew 25Δ (IV put−call ~30 DTE), pendiente term
  ATM larga−corta, crédito/ancho ejecutable celdas put/call spread,
  spread % prima, moneyness, DTE. Ausente = vacío, nunca cero.
- Contexto: VIX (declarar retrasado si marketDataType=3), régimen SMA50,
  ATR14, calendario earnings/FOMC/OPEX conocido en E, pagador declarado.

## Reglas de integridad
- Quote vieja >5 s en E = capture_failure parcial, marcada, no imputada.
- Sin suscripción/no verificable se declara; nunca fabricar griegas.
- Hash del snapshot y event_id común con el brazo ETF/cash.
- Almacenamiento local goal hidden_files; a la rama solo agregados y
  diccionario, sin datos licenciados crudos ni identificadores de cuenta.

## Validación previa a uso
Prueba en sesión real: 1 snapshot SPY completo <10 s, conteo contratos,
% quotes con bid/ask, skew/term calculables, relectura idéntica por hash.
Si SPCX no tiene cadena IBKR verificable, ELON shadow sigue solo acciones.
