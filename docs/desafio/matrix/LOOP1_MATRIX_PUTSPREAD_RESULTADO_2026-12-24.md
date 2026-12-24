# Loop 1 Matrix — put spread SPY con pagador: resultado (2026-12-24)

Prerregistro: `PREREGISTRO_LOOP1_MATRIX_PAGADOR_2026-12-24.md`.
QC proyecto 41595951, 4 corridas por trimestre, logs/órdenes en
`browser_downloads/sess-651607034/`. Vehículo de medición con pagador
(demanda de protección / prima VRP-skew), no estrategia nueva: el put
spread mensual ya estaba descartado. Consume 1 hipótesis de familia.

## Validación de conteos

- Líneas M2: 366 + 372 + 384 + 336 = **1.458** = 243 sesiones × 6 celdas
  exacto, 6 por sesión sin excepción, 243 por celda.
- Sorteadas para ejecutar: 243 (1/sesión); elegibles entre ellas 163,
  skips por guarda 80. Órdenes QC: 646 fills (172/156/168/150 por
  trimestre), coherente con 163 spreads ejecutados (entrada+salida,
  menos abiertas al cierre de trimestre).
- Elegibles totales: 980 episodios-celda; con resultado cerrado 940.
  Sin resultado: 96 (motivo 8 salida ausente 69, motivo 4 sin pata larga
  18, motivo 6 con salida ausente 9), registrados vacíos, nunca cero.
  Inelegibles por guarda de crédito: 431; las celdas delta 0,16 (0 y 3)
  casi nunca pasan la guarda (3 elegibles cerrados cada una): el crédito
  de un put 16Δ a 5 sesiones de tenencia no alcanza el 10 % del ancho.
- Skew real capturado (198 valores únicos, sin faltantes), pendiente
  term y VIX sin faltantes. Corrección de captura de la v1 cumplida.

## Esperanza neta (criterio de muerte)

| Muestra | n | Bruto/op | Neto/op | Neto ×2/op | Win % | Gan. media | Pérd. media |
|---|---:|---:|---:|---:|---:|---:|---:|
| Elegibles (ejec.+contraf.) | 940 | −16,72 | **−19,32** | **−21,92** | 53,8 | +85,24 | −141,21 |
| Ejecutadas elegibles | 160 | −21,59 | −24,19 | −26,79 | 51,2 | +87,03 | −141,11 |
| Contrafactuales elegibles | 780 | −15,72 | −18,32 | −20,92 | 54,4 | +84,89 | −141,23 |

USD por spread. Neto/pérdida máxima media −2,07 %. Peor operación
−906,60, mejor +223,40. Bootstrap en bloques de semana (50 bloques):
neto elegible IC95 % [−53,9, +12,3], P(media>0)=0,118; ×2 P=0,093.
Ejecutadas: IC95 % [−63,3, +13,1], P=0,106.

Por trimestre (elegibles, neto/op): Q1 −25,83 (win 42,3 %), Q2 +33,11
(78,8 %), Q3 +15,51 (57,9 %), Q4 **−119,20** (32,7 %). La cola de Q4
borra Q2+Q3: es la firma de vender volatilidad, no un accidente de
muestreo que se pueda retocar.

Por celda (neto/op): 1 (25Δ corto) −11,41; 2 (35Δ corto) −24,19;
4 (25Δ largo) −20,86; 5 (35Δ largo) −20,74; celdas 16Δ sin muestra.

**Criterio de muerte aplicado: esperanza neta elegible ≤0 en base y ×2
en 2026 → la familia muere sin retocar.** Ni siquiera hace falta el ×2:
el bruto ya es negativo (−16,72/op). El pagador no pagó suficiente en
2026 para cubrir la cola realizada a 5 sesiones; fricción (fees 2,60/op)
es menor frente a la pérdida bruta.

## Pesos (variables primitivas, Spearman vs neto, elegibles n=940)

Bonferroni sobre 13 variables: alfa 0,0038. p aproximados sin corregir
por agrupación por día (940 episodios comparten 243 días: p optimistas).

- **DTE rho −0,128** (p~8e-5): signo negativo en los 4 trimestres
  (−0,09/−0,26/−0,16/−0,05) y estable en leave-one-cell-out
  (−0,10 a −0,15). Único peso que sobrevive multiplicidad y estabilidad.
  Pero DTE es factor de diseño (14-21 vs 28-35) confundido con celda:
  pareado por día, corto−largo = +7,22 USD/op en 25Δ (226 pares) y
  −0,91 en 35Δ (232 pares). Dirección mediana favorable al corto,
  media no concluyente. No es regla: es «menos malo el vencimiento
  corto», dentro de una familia muerta.
- Régimen rho +0,106 y crédito/ancho +0,093 superan Bonferroni nominal
  pero cambian de signo entre trimestres (régimen +0,16/−0,32/−0,49/
  +0,14): ruido con nombre, descartados.
- VIX, IV, skew, pendiente term, ATR, spread, moneyness: |rho| ≤0,072,
  sin estabilidad trimestral. Ningún peso causal afirmado.

## Veredicto del loop

Loop 1 completado con captura corregida y contrafactual pareado: la
Matrix ya mide una clase con pagador, y la respuesta es que en 2026 ese
pagador no cubrió la cola. Familia cerrada sin retocar, nada a paper,
sin reabrir sin mecanismo nuevo. Lo que el loop demuestra es el método:
conteos exactos, skips registrados, muerte por criterio pre-escrito.
Siguiente loop solo con pregunta nueva de mecanismo, no con variantes
de esta familia.
