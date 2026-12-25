# ELON ORB10 por símbolo y Matrix — 2026-12-24

Ventana OOS 2026-08-17 a 2026-12-23, spec congelada, costes analíticos 5 pb/lado base y 10 pb/lado ×2.

**Cobertura honesta: logs en disco de 24/42 símbolos** (1.955 operaciones). Faltan PANW, LLY, JPM, BAC, XOM, CVX, UNH, COST, HD, QQQ, IWM, SPY, SMH, XLK, XLF, XLE, DIA, GLD: sin log descargado al analizar, no se inventan cifras. La tabla se completa cuando lleguen esos 18 BT.

| Símbolo | n | Acierto % | Rango med % | Esp base %/op | Esp base R | Comp base % | Esp ×2 %/op | Esp ×2 R | Comp ×2 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SPCX | 79 | 51.9 | 2.08 | +0.135 | +0.160 | +10.76 | +0.035 | +0.028 | +2.35 |
| HOOD | 79 | 45.6 | 2.25 | +0.126 | +0.019 | +9.75 | +0.026 | -0.098 | +1.42 |
| CRWD | 79 | 45.6 | 2.63 | +0.095 | +0.039 | +6.86 | -0.005 | -0.062 | -1.26 |
| AMD | 82 | 46.3 | 1.95 | +0.021 | +0.023 | +1.13 | -0.079 | -0.104 | -6.83 |
| NFLX | 81 | 49.4 | 1.16 | +0.014 | +0.042 | +0.91 | -0.086 | -0.176 | -6.94 |
| TSLA | 80 | 46.2 | 1.61 | -0.030 | -0.000 | -2.70 | -0.130 | -0.165 | -10.18 |
| CRM | 83 | 38.6 | 1.62 | -0.035 | -0.176 | -3.18 | -0.135 | -0.339 | -10.90 |
| APP | 77 | 42.9 | 2.33 | -0.046 | -0.062 | -4.08 | -0.146 | -0.177 | -11.19 |
| COIN | 81 | 40.7 | 2.33 | -0.066 | -0.075 | -5.76 | -0.166 | -0.185 | -13.10 |
| GOOGL | 84 | 39.3 | 1.04 | -0.068 | -0.266 | -5.72 | -0.168 | -0.512 | -13.32 |
| UBER | 82 | 41.5 | 1.34 | -0.119 | -0.188 | -9.48 | -0.219 | -0.392 | -16.61 |
| AAPL | 75 | 37.3 | 0.98 | -0.127 | -0.358 | -9.19 | -0.227 | -0.631 | -15.77 |
| SHOP | 82 | 36.6 | 2.12 | -0.137 | -0.286 | -11.10 | -0.237 | -0.407 | -18.11 |
| MSFT | 80 | 40.0 | 1.06 | -0.138 | -0.273 | -10.57 | -0.238 | -0.514 | -17.46 |
| NVDA | 83 | 34.9 | 1.30 | -0.171 | -0.351 | -13.52 | -0.271 | -0.560 | -20.42 |
| AVGO | 80 | 38.8 | 1.40 | -0.172 | -0.225 | -13.07 | -0.272 | -0.411 | -19.77 |
| PLTR | 84 | 32.1 | 1.98 | -0.198 | -0.371 | -15.75 | -0.298 | -0.498 | -22.56 |
| META | 80 | 36.2 | 1.47 | -0.205 | -0.316 | -15.33 | -0.305 | -0.493 | -21.86 |
| AMZN | 83 | 32.5 | 1.08 | -0.218 | -0.453 | -16.71 | -0.318 | -0.702 | -23.36 |
| MSTR | 83 | 36.1 | 2.54 | -0.230 | -0.214 | -17.98 | -0.330 | -0.317 | -24.53 |
| MU | 84 | 34.5 | 2.21 | -0.252 | -0.257 | -19.57 | -0.352 | -0.377 | -26.07 |
| SMCI | 84 | 34.5 | 2.64 | -0.306 | -0.265 | -23.26 | -0.406 | -0.365 | -29.47 |
| ORCL | 84 | 31.0 | 2.18 | -0.353 | -0.391 | -26.10 | -0.453 | -0.517 | -32.07 |
| ARM | 86 | 29.1 | 2.39 | -0.450 | -0.344 | -32.57 | -0.550 | -0.451 | -38.15 |

## Operables (esperanza base y ×2 positiva)

- Criterio en %/op: **SPCX y HOOD**.
- Criterio estricto en % y en R: **solo SPCX** (+0,160R base, +0,028R ×2). HOOD es positivo en % (+0,126/+0,026) pero negativo en R ×2 (−0,098): sus ganancias vienen de días de rango grande, no de edge por unidad de riesgo.
- CRWD, AMD y NFLX positivos solo en base; mueren en ×2.
- Multiplicidad: 24 símbolos medidos de 42 pre-registrados; 2 positivos en % es compatible con azar si la esperanza común es negativa (pooled −0,193R base, acierto 39,1 %). Ningún positivo suelto valida. Nada a paper; SPCX sigue a shadow prospectivo según comité.

## Matrix sobre la muestra (1.955 ops, 24 símbolos)

- Rango % contra neto R: correlación +0,061 pooled; quintiles de rango −0,288R (Q1) a −0,075R (Q5): rango mayor pierde menos, mecanismo coste fijo sobre recorrido mayor. Pero signo inestable por mitad (H1 +0,143, H2 −0,012): no es peso demostrado, es hipótesis.
- Lado: long −0,192R (n=992), short −0,194R (n=963). Sin peso de lado.
- Minuto de ruptura: sin patrón (−0,204R a 10-15 min, −0,144R a 15-25, −0,299R tras 40 min). La hipótesis ruptura temprana de SPCX no se generaliza en esta muestra.
- A nivel símbolo, rango mediano contra esperanza R: +0,278 (n=24, débil). Acierto contra esperanza: +0,933, mecánico por construcción TP/SL, no predictor ex ante.
- Mitades: SPCX +0,187R/+0,134R estable; HOOD −0,087R/+0,122R inestable; CRWD +0,067/+0,011; AMD −0,145/+0,191; NFLX +0,018/+0,066.

## Veredicto

La Matrix con esta muestra valida el sensor (conteos, pareo, descomposición) y falsifica la generalización amplia: pooled negativo en base y ×2. Operable estricto: SPCX. HOOD queda como candidato débil a shadow si Csar lo ordena, no como operable demostrado. Completar los 18 símbolos restantes antes de cerrar el universo.

## Actualización 2026-12-25: 36/42 con logs (cuota agotada en SMH)

Reanudación aprobada por Csar («Déjala corriendo hoy y avísame al terminar»). La cuota diaria de logs de QC se había reiniciado y alcanzó para 12 de los 18 pendientes; en SMH volvió el error exacto: «API Error Message: You have exceeded your daily backtest logs allocation. Please upgrade your plan to continue.» SMH corrió sin log descargable; XLK, XLF, XLE, DIA y GLD no se corrieron. No se siguió a ciegas. Logs primarios de los 12 guardados y verificados (líneas TRADE = n en cada uno).

| Símbolo | n | Acierto % | Rango med % | Esp base %/op | Esp base R | Comp base % | Esp ×2 %/op | Esp ×2 R | Comp ×2 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XOM | 80 | 51.2 | 0.81 | -0.000 | -0.045 | -0.11 | -0.100 | -0.370 | -7.79 |
| PANW | 79 | 43.0 | 2.63 | -0.050 | -0.017 | -4.71 | -0.150 | -0.119 | -11.96 |
| CVX | 81 | 48.1 | 0.72 | -0.050 | -0.130 | -3.95 | -0.150 | -0.475 | -11.43 |
| IWM | 89 | 49.4 | 0.40 | -0.060 | -0.407 | -5.57 | -0.160 | -1.048 | -13.62 |
| JPM | 83 | 39.8 | 0.78 | -0.100 | -0.365 | -8.02 | -0.200 | -0.711 | -15.36 |
| LLY | 76 | 42.1 | 1.31 | -0.110 | -0.203 | -8.03 | -0.210 | -0.407 | -14.78 |
| UNH | 79 | 39.2 | 1.10 | -0.110 | -0.295 | -8.25 | -0.210 | -0.537 | -15.23 |
| SPY | 89 | 37.1 | 0.24 | -0.110 | -1.258 | -9.17 | -0.210 | -2.440 | -16.92 |
| COST | 77 | 40.3 | 0.74 | -0.120 | -0.364 | -8.87 | -0.220 | -0.718 | -15.63 |
| HD | 83 | 42.2 | 0.97 | -0.120 | -0.251 | -9.64 | -0.220 | -0.528 | -16.85 |
| QQQ | 89 | 37.1 | 0.44 | -0.120 | -0.666 | -10.52 | -0.220 | -1.252 | -18.15 |
| BAC | 81 | 34.6 | 0.83 | -0.130 | -0.453 | -10.15 | -0.230 | -0.788 | -17.15 |

Lectura: los Overview positivos de anoche (XOM +8,20 %, CVX +4,14 %, IWM +3,22 %, PANW +3,24 %) eran brutos sin costes; con 5 pb/lado los 12 nuevos pierden, ninguno es operable ni en % ni en R, así que no hay operable nuevo que pasar por la Matrix. XOM es el menos malo (prácticamente cero en base, −0,045R) pero muere en ×2. Pooled de los 12: −0,383R base / −0,806R ×2 (986 ops); pooled 36/42 ≈ −0,257R base (2.941 ops, usando el pooled redondeado de anoche). El «solo SPCX» estricto se sostiene en 36/42; quedan SMH, XLK, XLF, XLE, DIA, GLD (XLE era el quinto Overview positivo, +4,06 % bruto) para el reintento tras el reinicio de cuota. Nada valida ni va a paper; multiplicidad declarada. Matrix certera feb–dic 2024 no se tocó: sin cuota tras ELON, como estaba ordenado.
