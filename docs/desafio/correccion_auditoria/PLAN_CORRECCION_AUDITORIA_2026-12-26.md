# Plan de corrección de auditoría — ejecución 2026-12-26

Csar aprobó el plan tras la auditoría completa (commit `f5ced20`, revisión
`e9d8e9cd`). Esto es lo ejecutado hoy, sin órdenes, sin dinero real, sin
tocar Windows ni la base canónica.

## 1. Paridad exacta 85/15+BIL con serie ×2 — HECHA

Serie diaria exacta construida (2.817 días, 2015-10-02 → 2026-12-15),
bootstrap por bloques 21d, 10.000 réplicas, horizonte 252, semilla 123.
Reproduce la cifra vigente al cuarto decimal, incluida la serie ×2 que
faltaba:

| Serie | P | CAGR | Sharpe | maxDD |
|---|---|---|---|---|
| Sin BIL base | 0,8814 | 15,60 % | 1,316 | −15,65 % |
| **Con BIL base** | **0,8937** | **16,34 %** | **1,371** | **−14,93 %** |
| Sin BIL ×2 | 0,8703 | 14,86 % | 1,260 | −16,94 % |
| **Con BIL ×2** | **0,8813** | **15,53 %** | **1,310** | **−15,87 %** |

- Peso cash recuperable de `pesos_objetivo_mensuales_local.csv`
  (`cash_combinado`, media 34,68 %); fórmula `r + peso_cash·r_BIL −
  mult·costo`, costo 5 pb (10 pb ×2) sobre |Δpeso| mensual.
- Puente 64/74 pb resuelto: **+63,9 pb/año aritmético** y **ΔCAGR
  +74,1 pb**; son dos medidas correctas, hay que citar cuál se usa.
- Brecha declarada: la serie fase2 difiere de la base oficial overlay
  (+7,8 pb/año base); aplicar BIL sobre fase2 daría P 0,8952/0,8841,
  que NO es la cifra vigente. Detalle en
  `REPORTE_PARIDAD_8515_BIL_2026-12-26.md`.

Sigue sin cruzar 0,90. P bootstrap no es probabilidad futura calibrada.

## 2. Captura con denominador completo — REGISTRO CREADO, adopción pendiente

- Shadow LLM: 59/59 capturados, 0 capture_failure, pero 44/59 con
  fallback público y contraste degenerado (HOLD 59/59, NO_TRADE 59/59):
  mide supervivencia del registro, no aprendizaje.
- VWAP: 4 sesiones, 1 completa, 3 capture_failure bien selladas;
  barras **84/552 (15,2 %)**, corrigiendo el 73/552 citado.
- ELON: primera sesión 2026-12-28; aún sin `sesiones_registro.jsonl`.
- Creado registro denominador append-only + spec + validador probado
  (ausencia como cero rechazada). Pendiente: adopción por los crons.

## 3. Salvaguardas paper antes del 2027-01-04 — VERIFICADAS CON HALLAZGOS

En código: puerto 4002, client 19763, cuenta única DU o aborta, kill
switch pre-conexión, doble llave, universo cerrado + BIL solo cash,
≤USD 10.000, tramos ≤USD 2.000, limit DAY, fail-closed.

A corregir antes de la primera orden (lista priorizada en
`REPORTE_DENOMINADOR_Y_SALVAGUARDAS_2026-12-26.md`): fail-open parcial
si un símbolo no tiene precio; sin guarda de frescura de señal (podría
ejecutar el objetivo 2026-11-30); salidas imposibles con objetivo 0;
ajenas por símbolo y no secType; máximo/orden sobre precio de
referencia y no límite; kill switch sin re-chequeo pre-`placeOrder`;
sin contraste NetLiquidation vs USD 10.000. El ejecutor no se modificó
hoy; la corrección es el siguiente paso antes del 31-dic/04-ene.

## 4. Conteo ciego WPUT 2026 — NO CORRIDO: flujo no verificable

WPUT es el índice hipotético Cboe S&P 500 One-Week PutWrite: no es un
ETF, no tiene holdings ni genera flujo. Sin replicadores identificados
no hay pagador verificable; medir sería inventar el flujo. Quedan
prerregistro ciego completo, verificación de fuentes y código QC de
conteo listo sin correr (`PREREGISTRO_CIEGO_WPUT_2026-12-26.md`,
`VERIFICACION_FUENTE_FLUJO_WPUT_2026-12-26.md`). Hipótesis aparcada,
ni falsificada ni validada; se activa solo con fuente de flujo real.

## Estado del objetivo

Sin cambio de veredicto: **todavía no** demostrado P > 0,90. Base
operativa 85/15+BIL P 0,8937/0,8813, señal 31-dic, paper 04-ene tras
corregir salvaguardas, shadow ELON desde el lunes 28-dic sin órdenes.
