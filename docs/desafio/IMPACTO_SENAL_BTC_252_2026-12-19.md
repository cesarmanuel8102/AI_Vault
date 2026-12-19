# Impacto de la definición de señal BTC «252» en el 85/15 (2026-12-19)

## Titular

La diferencia entre definiciones **es material**, pero la premisa de partida
estaba invertida: la implementación local que produce la cifra honesta vigente
**ya usa 252 días calendario** (252 observaciones diarias cripto), igual que la
ficha y que QC. La alternativa «252 observaciones alineadas a días ETF»
(≈365 días calendario de lookback) es la que **no** está medida en la cifra
vigente, y sale peor: P_éxito 0,8654/0,8523 frente a 0,8814/0,8703, con
drawdown −23,3 % frente a −15,6 %. Ninguna variante cruza el 90 %. La elección
de spec sigue siendo de Csar; esto solo mide el impacto y corrige qué es qué.

## Puerta de reproducción (superada, exacta)

- Ejecutado `recalculo_nocional_real.py` sin modificar, en una copia en
  `/tmp` para no tocar el paquete: variante `nocional_real_overlay` =
  **P 0,8814 base / 0,8703 ×2, CAGR 15,60 %/14,86 %, Sharpe 1,316/1,260,
  DD −15,65 %/−16,94 %**. Exacto contra la cifra honesta vigente.
- Datos: CSV del paquete v2 (`03_codigo/data/`, hasta 2026-12-15). La copia en
  `~/workspace/estrategias_ibkr_validadas/data/` termina 2026-11-20 (ETF) /
  2026-11-22 (BTC) y no puede reproducir la cifra vigente; el solape BTC es
  idéntico salvo el último día parcial 2026-11-22.
- Bootstrap: bloques de 21 días, 10.000 réplicas, horizonte 252 días,
  semilla 123, misma convención de inicios que el recálculo original
  (`integers(0, len−bloque)`). Éxito = esperanza neta anualizada > 0 **y**
  retorno neto compuesto a 12 meses > 0. Ventana 2015-10-02 → 2026-12-15,
  2.817 días ETF. Overlay 85/15 sin mover capital entre sleeves (costo de
  transferencia cero por construcción), nocionales reales ETF USD 8.500 /
  BTC USD 1.500, costos base y ×2, rebalanceo mensual overlay. Todo idéntico
  entre variantes salvo la señal BTC.
- Script de esta medición: `impacto_senal_btc_252.py` en esta misma carpeta
  (sin red, no toca la ficha).

## Corrección de premisa: qué usa realmente el código vigente

En `combinacion.py`, `mop_btc` trabaja sobre el índice BTC diario (sin
huecos: 4.474 días consecutivos), evalúa la señal al cierre del último día
**calendario** del mes y calcula `close[d] / close[d−252 observaciones] − 1`,
es decir, retorno a **252 días calendario**, con efecto en t+1. Es exactamente
lo que dice la ficha §2 («252 días calendario… tal como se implementó y midió:
252 observaciones diarias. Implementar 365 días sería otra estrategia, no la
medida») y lo que usó QC (252 barras diarias cripto).

El origen probable de la confusión es el CSV
`pesos_objetivo_mensuales_local.csv`: su columna `btc_sleeve` coincide
135/135 con el peso BTC vigente **muestreado en la fecha de fin de mes ETF**.
En los meses en que el último día ETF precede al último día calendario
(p. ej. oct-2026: viernes 30 frente a sábado 31), ese muestreo todavía lleva
la señal del mes anterior (sep-2026: flat), mientras que la señal de
oct-2026 del código —y de QC— es long (retorno 252 días calendario
+13,5 % al 30-oct, +13,9 % al 31-oct). No es que el local use 252
observaciones ETF: es un artefacto de etiquetado del CSV exportado. La curva
de equity no se ve afectada, porque usa el peso diario, no el muestreo.

## Variantes medidas

- **V0 — vigente codificada:** señal al fin de mes calendario, retorno BTC a
  252 días calendario, efecto t+1. (La que reproduce la cifra honesta.)
- **A — 252 días calendario, señal a fin de mes ETF:** misma lookback que V0,
  señal al cierre del último día de cotización ETF, efecto el día siguiente.
  Aísla el efecto de la fecha de señal.
- **B — 252 observaciones ETF:** señal a fin de mes ETF, precio de referencia
  de 252 observaciones ETF atrás (≈365 días calendario), efecto el día
  siguiente. A vs B aísla el lookback. El sleeve BTC permanece flat en cash
  hasta su primer long, para mantener la ventana común; el costo de entrada
  se cobra al pasar a long, como en el resto.

| Variante | P base / ×2 | CAGR neto base / ×2 | Sharpe base / ×2 | DD máx. base / ×2 | Equity final base / ×2 (sobre 10.000) | Meses BTC long |
|---|---|---|---|---|---|---|
| V0 vigente (cal. 252, fin mes calendario) | **0,8814 / 0,8703** | 15,60 % / 14,86 % | 1,316 / 1,260 | −15,6 % / −16,9 % | 50.545 / 47.060 | 98/135 (72,6 %) |
| A cal. 252, fin mes ETF | 0,8827 / 0,8719 | 15,65 % / 14,91 % | 1,320 / 1,264 | −15,5 % / −16,8 % | 50.805 / 47.302 | 98/135 (72,6 %) |
| B 252 obs. ETF (≈365 d cal.) | 0,8654 / 0,8523 | 14,42 % / 13,71 % | 1,199 / 1,145 | −23,3 % / −24,4 % | 45.098 / 42.032 | 96/135 (71,1 %) |

## Señales: dónde difieren y señal vigente

- A y V0 dan la **misma señal los 135 meses** (2015-09 → 2026-11): mover la
  fecha de señal del fin de mes calendario al último día ETF nunca voltea el
  signo en esta ventana. Su ΔP (+0,0013/+0,0016 a favor de A) es ruido de
  implementación de 1–2 días, no una definición distinta.
- A (y V0) frente a B difieren en **20 de 135 meses (14,8 %)**:
  2015-09, 2015-10, 2018-07, 2018-08, 2018-09, 2020-02, 2020-03, 2020-04,
  2020-05, 2020-06, 2021-12, 2022-01, 2022-02, 2022-03, 2023-02, 2023-03,
  2023-04, 2023-05, 2025-11 y 2026-10. El patrón es el esperado de un
  lookback más largo: B entra tarde en las recuperaciones (flat en
  2023-02→05 y 2022-02/03 cuando el retorno de 252 días calendario ya era
  +12 % a +47 %) y sale tarde en las caídas (long en 2018-07→09 y
  2020-02→05 con el retorno calendario ya negativo). De ahí su DD mucho peor.
- **Señal a 2026-11-30: flat en ambas definiciones.** Retorno lookback
  −16,0 % en calendario 252 (referencia 2026-03-23) y −34,2 % en 252
  observaciones ETF (referencia 2025-11-26). Para el despliegue inmediato la
  posición BTC de diciembre sería la misma (flat); lo que cambia con la
  definición es la evidencia histórica que respalda la familia y los volteos
  futuros.

## ¿Material o ruido de bootstrap?

Material. ΔP (A − B) = **+0,0173 base / +0,0196 ×2**; ΔP (V0 − B) =
+0,0160/+0,0180. Con los mismos inicios de bloque en ambas variantes
(bootstrap pareado, semilla 123), el error Monte Carlo de la diferencia es
≈0,0022–0,0024, así que la diferencia es ~7–8 veces ese error. En cinco
semillas (1, 42, 123, 777, 20261218) ΔP A−B se mueve entre +0,016 y +0,024
en base y entre +0,017 y +0,022 en ×2, siempre del mismo signo. Lo acompañan
ΔCAGR ≈ +1,2 puntos, ΔSharpe ≈ +0,12 y un DD ≈7–8 puntos menos profundo.
No es ruido de semilla: es el coste medido de alargar el lookback de ~8 a
~12 meses en esta ventana.

## Cautelas (sin cambios)

- Ninguna variante cruza el listón del 90 % en base y ×2; la mejor sigue
  siendo la vigente, 0,8814/0,8703.
- Es un techo optimista: ventana 2015–2026 de era BTC y componentes elegidos
  a posteriori. La P bootstrap no es una probabilidad calibrada de ganar
  dinero en el futuro.
- El overlay sin transferencia mantiene su pequeña optimismo de costo cero
  entre sleeves, igual en las tres variantes.
- No se ha editado la ficha ni se elige definición: si el despliegue paper
  implementara la señal como 252 observaciones ETF, estaría operando la
  variante B (P 0,8654/0,8523, DD −23,3 %), no la medida en la ficha; si
  implementa 252 días calendario, opera la vigente. Fijar cuál de las dos
  entra en la spec congelada es decisión de Csar.
