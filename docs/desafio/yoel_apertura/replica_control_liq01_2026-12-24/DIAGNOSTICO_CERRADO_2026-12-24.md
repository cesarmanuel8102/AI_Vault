# Diagnóstico cerrado Yoel — resultado, 2026-12-24

Orden de Csar: correr el diagnóstico cerrado del comité. Spec congelada en
`COMITE_MEJORAS_2026-12-24.md`; prerregistro previo a la corrida. Una sola
corrida de dinero. Sin retocar nada tras ver el resultado.

## Corridas (QC proyecto 41399551)

- Conteo sin órdenes, «Pensive Apricot Beaver»
  (`05afe1a7c65ee383fd206ad2c4e9ea90`): **23 entradas ejecutables** (≥12),
  27 pases de guarda, 215 rechazos, 0 órdenes. Pasó el mínimo; se midió dinero.
- Dinero, «Calm Apricot Crocodile» (`9c7acc1d93f4c2a8bfdd58b5732d42e3`):
  neto **−USD 102,39** (−0,102 %), equity USD 99.897,61, fees USD 241,05,
  win rate QC 62 %, DD 2,0 %, 23 entradas cerradas, 49 órdenes.

Guardas aplicadas: no-entrada si spread en dólares ≥ TP en dólares
(spread ≥ 0,10×bid), cierre forzado 15 min antes del cierre, sizing cap
≤2 % del valor de cartera por entrada.

## Conciliación desde órdenes descargadas

- 49 órdenes, todas Filled: 23 ENTRY, 17 TARGET, 6 FAILURE_EXIT, 3 TIME_EXIT.
- Bruto reconstruido por operación: **+USD 138,66**; menos fees USD 241,05
  = **−USD 102,39**. Concilia exacto con QC.
- Ganadoras 15/23 (65,2 % por operación reconstruida; QC reporta 62 % con
  su definición). Ganancia media +USD 211,75; pérdida media −USD 379,71.
  Mejor +USD 386,14 (NFLX); peor −USD 767,30 (AMD). Sin la mejor operación
  el bruto cae a −USD 247,48: dependencia de una operación, signo frágil.
- **Ejercicios/entregas/liquidaciones: 0.** La guarda de cierre forzado
  funcionó; no hay menciones de exercise/assign/margin/invalid en logs.
- Dirección: 13 calls / 10 puts entre las entradas; el payoff, no el signo,
  manda: con ganancia truncada por TP10 y pérdida media 1,8× la ganancia
  media, el win rate de equilibrio es ~64 % antes de fees y ~70 % tras
  fees observados. Observado 65 %: insuficiente.

## Criterio escrito, aplicado sin retocar

- Esperanza/op base: −102,39/23 = **−USD 4,45/op ≤ 0**.
- Esperanza/op con fees ×2: −343,44/23 = **−USD 14,93/op ≤ 0**.
- Puerta 85 %: n=23 < 30, win rate ~65 % sin camino a media posterior
  ≥0,85 ni IC90 inferior ≥0,75, esperanza negativa. No cruza.
- Estándar operativo: esperanza negativa; no hay P ni Sharpe que evaluar.

## Comparación normalizada contra LIQ-01

LIQ-01 (spread ≤10 %, sizing 10 %): −USD 16.665,76 en 31 entradas,
−USD 537,61/op. El diagnóstico (guarda spread<TP, sizing ≤2 %):
−USD 4,45/op. Normalizando por riesgo por entrada (2 % vs 10 % de
USD 100.000): diagnóstico −0,22 % del riesgo presupuestado por op frente a
−5,38 % en LIQ-01. La guarda aritmética recorta el coste de horquilla como
predijo el mecanismo —el bruto ya es positivo, +USD 138,66— pero las
comisiones (USD 241,05, USD 10,48/op) se comen el bruto entero. A este
tamaño y frecuencia, la fricción por contrato manda sobre la señal.

## Veredicto

**Familia Yoel direccional cerrada sin retocar**, por el criterio escrito:
esperanza/op ≤0 en base y ×2. Lo que sobrevive no es una estrategia, son
tres guardas reutilizables para cualquier ensayo futuro de opciones:
no-entrada si el spread supera el objetivo en dólares, cierre forzado
pre-vencimiento (0 ejercicios) y sizing por riesgo definido. Nada a paper.
Barrer el umbral o combinar variantes sería minería, rechazado.

Expectativa del comité cumplida en lo esencial: pérdida menor, sin cruzar
ninguna puerta, cierre con evidencia.
