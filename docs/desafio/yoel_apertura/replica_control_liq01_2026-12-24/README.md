# Réplica control Yoel y LIQ-01 — conciliación 2026-12-24

Proyecto QC 41399551. Backtests completados el 2026-12-21, no reportados como resultados en el paquete previo: control "Logical Violet Elephant" (34782512c6e6454cf4d315c75006afba) y LIQ-01 "Determined Red Panda" (5837d907593f0b53e286cc5853c6289f). Ventana 2026-01-01 a 2026-12-18, USD 100.000 por brazo. Sin órdenes IBKR.

## 1. Conciliación del control contra lo publicado

Referencia: `ampliacion_en_curso/fills_qc.csv`, cartera `baseamplia-cap-20260101-20261218`, punta ccaad5cc: 338 eventos (143 ENTRY, 85 FAILURE_EXIT, 31 TARGET, 67 TIME_EXIT, 4 VENCIMIENTO, 3 ENTREGA_ACCIONES, 2 Margin Call, 3 SETTLEMENT).

Descarga QC del control: 335 órdenes, todas Filled (143 ENTRY, 85 FAILURE_EXIT, 31 TARGET, 67 TIME_EXIT, 3 SETTLEMENT, 2 Margin Call, 4 Option Exercise sin tag).

**Concilia exacto en lo económico.** 330 eventos coinciden en contrato, timestamp UTC, cantidad y precio sin tolerancia. Las 8 diferencias restantes son de representación, no de economía:

- 335 vs 338: las 3 ENTREGA_ACCIONES publicadas son la pata de acciones de 3 de las 4 órdenes Option Exercise; QC las cuenta dentro de la misma orden y el ledger publicado las separa. 335 + 3 = 338.
- Los 4 VENCIMIENTO publicados llevan precio 0; la orden QC Option Exercise lleva el strike (TGT 105, ALNY 360, DXCM 62, WDC). Cantidad y timestamp idénticos.
- ROKU 2026-07-17: el contrato publicado duplica el sufijo (`ROKU 260717C00143000 260717C00143000`); entrada y salida coinciden en hora, cantidad y precio (2,317 / 0,884).

Neto -USD 98.934,02, fees USD 1.894,10, equity final USD 1.065,98, DD 98,9 %, win rate 18 %. La asociación de código inferida queda confirmada por paridad de fills, no solo de estadísticas.

## 2. LIQ-01 (spread de entrada ≤10 %): comparación exploratoria ya medida

Umbral elegido tras ver las pérdidas del control: **exploratorio, no validación**.

| Brazo | Entradas | Órdenes | Neto USD | Fees USD | DD | Win rate |
|---|---:|---:|---:|---:|---:|---:|
| Control | 143 | 335 | -98.934,02 | 1.894,10 | 98,9 % | 18 % |
| LIQ-01 ≤10 % | 31 | 77 | -16.665,76 | 901,80 | 20,6 % | 50 % (23/46 cierres) |

LIQ-01 rechazó 210 entradas por spread (32 aceptadas en log, 31 entradas ejecutadas; 46 cierres por salidas parciales: 26 TARGET, 11 FAILURE_EXIT, 9 TIME_EXIT). Esperanza -USD 537,61 por entrada (-USD 362,30 por cierre), Sharpe QC -1,439, peor cierre -USD 4.738,88.

Lectura: el filtro trunca coste y mejora el neto en USD 82.268,26 frente al control, pero sigue perdiendo. No cruza la puerta del 85 % (win 50 %, esperanza negativa base y ×2) ni el estándar operativo (esperanza negativa, Sharpe negativo). Coherente con spread05: en 2020-2025 el filtro del 5 % perdió -USD 34.074,64. Filtrar spread selecciona otro subconjunto; no crea edge.

## 3. Revisión adversarial y correcciones propuestas

Bien: contabilidad reconciliada, coste de horquilla atribuido, evidencia negativa conservada, umbral exploratorio declarado, orden de continuidad correcto.

Correcciones aceptadas como guarda, no como estrategia:
1. No-entrada si el spread en dólares supera el objetivo TP en dólares por contrato; LIQ-01 10 % sigue laxo frente a TP10.
2. Cierre forzado pre-vencimiento para evitar ejercicios, entregas y liquidaciones por margen.
3. Sizing por pérdida máxima definida (vertical) o cap de contratos; a USD 10.000 el riesgo por operación sería 7-10 % de la cuenta.
4. Insumos hasheados: PANELDATA de ambas corridas idéntico (abajo).
5. Shadow con NBBO real (quote age/size) antes de cualquier paper; fills LEAN con barras de minuto sobreestiman ejecutabilidad en spreads del 38 %.

Rechazado como minería: barrer el umbral de spread, combinar variantes ganadoras ex post, retestear hasta que 2026 sonría. El pagador no aparece: se paga convexity cara. Ranking 09:25 no anticipa dirección.

## 4. Hashes de insumos y descargas

PANELDATA (ambas corridas):
- `41383628/cap-20260101-20261218.json` sha256 b927b45dae0086af33fda443e90823e9e18a37034b4fa27fbdd52fa60d7ad767
- `41381690/cap-deltas.json` sha256 9c9a4360a0a6c0a63362bfd8b9503828a8c07c1d55b2f77535e03ad6a3106b1f

SHA256 descargas QC (2026-12-24):
- LIQ-01 json bf714e40da97e1bbfcad385005efc6988d883197cabd6df57fe56b8e4feb3d58; orders 10df04fc10b388bad4c17cd660e4bb975170589258102d88c49ef47f53bdc3a2; logs 6ed9783ba0a79eb9cede0836a48c6860d1573e22e7cca5015bc142f1e38b893b
- Control json 59fca2b67b1625f775728208c59d7691885e2f1255b514b8af5d1614a72e7342; orders 0e0e72ae094142c695a65a0fe5f69bff236911af34a2c7421e1b387c0ba92180; logs fac9eba9be24c4eb23515d29ced4f7adeddab0804024647b0a1ac8933feadb40

## 5. Qué cambia para paper

Nada. Ninguna variante Yoel entra a paper. El filtro de spread queda como guarda de no-entrada para ensayos futuros de opciones. El 85/15 + BIL y los shadows siguen siendo lo único en curso.
