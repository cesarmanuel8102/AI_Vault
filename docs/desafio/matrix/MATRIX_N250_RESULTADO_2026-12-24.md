# Matrix N250 — resultado agrupado 2025+2026 (2026-12-24)

Orden de Csar: correr la Matrix corregida hasta n suficiente y
validarla. Prerregistro: `PREREGISTRO_MATRIX_N250_2026-12-24.md`.
QC proyecto 41607986, bloques 20251-20254 (2025) agrupados con
Loop 1 2026 (proyecto 41595951). Familia vehículo: put spread SPY
con pagador (demanda de protección/VRP), ya muerta como estrategia
en 2026; esto es solo medición de pesos, nada a paper.

## Conteos validados

| Ventana | Líneas M2 | Sesiones | Esperadas | Ejecutadas elegibles | Elegibles cerradas |
|---|---:|---:|---:|---:|---:|
| 2025 | 1.500 | 250 | 1.500 | 172 | 991 |
| 2026 | 1.458 | 243 | 1.458 | 163 | 940 |
| **Total** | **2.958** | **493** | **2.958** | **335** | **1.931** |

Conteos exactos sesiones × 6 celdas en ambas ventanas, sin
truncamiento. **n ejecutadas elegibles = 335 ≥ 250 ✓** (332 con
resultado cerrado; 3 sin salida registrada, vacías, nunca cero).
Elegibles sin resultado: 69, registradas vacías.

## Esperanza (descripción del mecanismo, no reapertura)

| Muestra | n | Bruto/op | Neto/op | Neto ×2/op | Win |
|---|---:|---:|---:|---:|---:|
| 2025 elegibles | 991 | +2,33 | −0,27 | −2,87 | 66,6 % |
| 2026 elegibles | 940 | −16,72 | −19,32 | −21,92 | 53,8 % |
| Agrupado elegibles | 1.931 | −6,94 | −9,54 | −12,14 | 60,4 % |
| Agrupado ejecutadas | 332 | −7,08 | −9,68 | −12,28 | 60,2 % |

Bootstrap en bloques de semana, elegibles agrupado: IC95 %
[−32,56, +12,77], P(media>0)=0,207. 2025 casi cero neto y
negativo ×2; no resucita la familia. Ganancia media +79,31 contra
pérdida media −144,97; peor −906,60. Firma de vender
volatilidad: trimestres buenos borrados por Q1-2025 (−70,01/op)
y Q4-2026 (−119,20/op).

## Pesos

Spearman contra neto, 13 variables primitivas, Bonferroni
0,05/13, leave-one-cell-out (LOCO) y signo por año:

| Variable | rho total | rho 2025 | rho 2026 | Bonferroni | LOCO estable |
|---|---:|---:|---:|---|---|
| VIX | +0,137 | +0,203 | +0,072 | sí | sí |
| DTE | −0,128 | −0,136 | −0,128 | sí | sí |
| IV | +0,113 | +0,176 | +0,055 | sí | sí |
| Skew | +0,102 | +0,261 | −0,032 | sí | sí, pero signo por año no |
| Crédito/ancho | +0,088 | +0,096 | +0,093 | sí | sí |
| Régimen | +0,078 | +0,025 | +0,106 | sí | sí |
| Crédito | +0,050 | +0,100 | +0,066 | no | sí |
| Ancho | −0,048 | −0,021 | −0,026 | no | sí |
| Spread/crédito | −0,036 | −0,009 | −0,065 | no | no |
| Moneyness | −0,031 | −0,024 | −0,038 | no | no |
| Term | −0,016 | +0,031 | −0,067 | no | sí |
| Spread total | +0,001 | +0,042 | −0,030 | no | no |
| ATR % | +0,001 | +0,045 | −0,045 | no | no |

Dentro de celda (rangos por celda agrupados, quita confusión de
diseño): IV +0,151, VIX +0,149, moneyness +0,135,
crédito/ancho +0,116, skew +0,110, régimen +0,070; DTE cae a
−0,033 (era factor de diseño, como se sospechó en Loop 1).
Por año dentro de celda, signo estable en ambos: IV, VIX,
moneyness, crédito/ancho, crédito, régimen. Skew cambia de
signo en 2026: no es peso, es régimen de 2025.

**Walk-forward 2025→2026** (ridge 13 variables, entrenar 2025
n=991, predecir 2026 n=940): MSE 25.735 contra 25.017 de
predecir la media de 2025; **R² fuera de muestra −0,029**,
correlación predicción-resultado +0,135. El modelo conjunto
predice peor que la media: las correlaciones univariadas no se
componen en predicción útil a nivel operación, porque la
varianza de cola domina. Importancias de permutación sobre ese
modelo no se afirman como pesos (modelo inválido, lección de la
revisión experta).

Dependencia declarada: 6 celdas el mismo día y solape de 5
sesiones hacen los p-valores optimistas; por eso el criterio
exige signo estable por año, LOCO y walk-forward, no solo p.

## Veredicto

- **Matrix como sensor: validada.** Captura completa sin
  truncar, conteos exactos, n≥250 alcanzado, contrafactual
  pareado, skew real, muerte por criterio reproducible.
- **Matrix como descubridora de pesos explotables: no validada
  todavía.** Hay asociaciones univariadas estables y con
  mecanismo —IV/VIX altos y mayor crédito/ancho pagan mejor al
  vendedor de protección, coherente con VRP—, pero el modelo
  conjunto no predice fuera de muestra mejor que la media y
  ninguna regla derivada se ha probado en ventana no usada.
  Afirmar un peso causal o una regla de entrada desde aquí
  sería minería.
- Ruido con nombre: spread, ATR %, term, ancho, moneyness
  cruda. Skew: inestable entre años.
- Siguiente loop honesto: hipótesis única pre-registrada con
  mecanismo (p. ej. vender solo con IV/VIX altos y
  crédito/ancho suficiente), conteo antes que dinero, ventana
  prospectiva o año no usado. Sin eso, no hay regla.
- Familia put spread sigue muerta como estrategia; nada a
  paper. Lo demostrado es el instrumento y el límite.
