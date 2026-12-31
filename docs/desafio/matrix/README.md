# Matrix nivel serio v1 — 2026-12-24

[Entrega para Muse · Matrix V16–V19, E40 y NVDA V1–V29 · 31/12](codex_20261231/README.md)

[Matrix V04 a V15 para Muse · 29/12 · índices, código, protocolos y resultados](codex_20261229/README.md) · [Cuatro revisiones y fallo](codex_20261229/panel/DICTAMEN.md)

[Resultados de Codex del 28/12 · etapas 07 a 13](codex_20261228/README.md)

[Resultados de Codex para Muse · ensayos, decisiones y corridas de QC](codex_20261227/README.md)

Herramienta de diagnóstico ordenada por Csar, método del comité
(`docs/desafio/COMITE_TODAS_IDEAS_MATRIX_2026-12-24.md`). No es estrategia:
su producto son guardas, descartes y pesos.

## Esquema cerrado (~25 variables + pagador obligatorio)

Internas: delta, gamma, theta/día, vega, IV, IV vs realizada, skew, pendiente
term structure, DTE, moneyness, spread USD, spread % prima, prima/capital,
TP, stop, trailing, hora entrada. Externas: VIX, pendiente VIX, régimen
tendencia, ATR, distancia VWAP, calendario (earnings/FOMC/expiración),
liquidez subyacente, tasas. Operador: riesgo/operación, frecuencia.
**Pagador identificado: campo obligatorio en cada fila.**

Diccionario: cada variable se captura en el instante de decidir, con fuente y
hora; ausente = vacío declarado, nunca imputado a cero.

## Registro único poblado

`registro_operaciones.csv`: **841 operaciones** de familias ya medidas
(Yoel ampliación/screener, verticales F1/F2/F3 v2, straddle50, ITM50),
con fecha, familia, ticker, dirección, contratos, bruto, fees, neto, prima,
spread y DTE donde la fuente los trae. Variables que faltan en casi todo lo
histórico: griegas, IV, skew, VIX, NBBO/profundidad, pagador verificado.
Sin esos datos no hay descomposición por griega; se declara, no se inventa.
Descomposición posible hoy: bruto − fees = neto donde hay fees; en Yoel el
coste de horquilla ya atribuido fue USD 94.430,50 contra +1.127,50 teórico.

## Correlaciones y pesos

`correlaciones.csv`: todas contra todas (mapa, no peso causal).
`pesos.json`: importancia por permutación fuera de muestra, validación
temporal 70/30, regresión ridge, objetivo neto/prima, n=100 con prima y DTE
completos (screener + verticales). Importancias: DTE 0,0045, prima 0,0024,
dirección −0,0010, contratos −0,0031 sobre MSE base 0,225. Es decir:
**ninguna variable disponible predice fuera de muestra**; dos importancias
negativas = permutar mejora, firma de ruido. Muestra por familia muy por
debajo de 10 ops/variable para 25 variables: Matrix v1 es **descriptiva,
sin conclusiones causales**.

## Qué manda, qué es ruido, ¿hay patrón?

Manda el coste: spread y theta ya demostrados en cada familia; en el registro,
familia y tamaño explican la escala de la pérdida, no su signo. Dirección y
score correlacionan 0,98 entre sí y ~0 con neto/prima. **No hay patrón
explotable en estas familias con las variables disponibles.** Conclusión del
criterio de cierre del comité, sin retocar variables.

## Registro prospectivo armado

Plantilla por operación futura (shadow/paper): fecha/hora ET decisión, familia,
pagador declarado, las 25 variables con fuente, NBBO y profundidad, prima,
riesgo %, regla de salida congelada, contrafactual no-entrar, y al cierre:
bruto, fees, spread cruzado, neto base y ×2. Captura en el momento de
decidir; reconstrucción posterior = fila inválida para pesos.
Mínimo para pesos causales: ≥250 operaciones de una familia o reducir
variables; validación temporal y estabilidad de signo obligatorias.
