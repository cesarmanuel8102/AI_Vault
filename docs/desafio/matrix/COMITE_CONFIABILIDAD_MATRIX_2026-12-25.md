# Comité adversarial — Confiabilidad de la Matrix como sensor y predictor

Fecha: 2026-12-25. Orden de Csar: someter el análisis de confiabilidad al comité adversarial, con porcentajes.

## Evidencia sometida

- Sensor: captura corregida Loop 1/N250, conteos exactos (2.958 líneas = 493 sesiones × 6 celdas), n=335 ejecutadas elegibles ≥250, contrafactual pareado mismo día, skew real, revisión experta que invalidó «manda theta» como peso.
- Predictor: walk-forward 2025→2026 R² −0,029 (peor que la media). Hipótesis única certera (VIX/IV/crédito-ancho, umbrales desde 2025) en 2024 no usado: regla=1 +73,63/+71,03 USD/op, win 87,2 %, n=94 elegibles ejecutadas; pareado mismo día no superó a regla=0. Ni muerta ni validada.
- ELON por símbolo 42: solo SPCX operable criterio estricto; Matrix sin pesos demostrados n=79, hipótesis rango/minuto inestables.
- Faltante: acierto prospectivo shadow, más familias, pagador que varíe, captura IBKR en vivo NBBO/cadena, descomposición griegas limpia, n mayor por familia.

## Roles

### Proponente
Sensor demostrado con conteos exactos y muerte por criterio (put spread, ELON generalización). Hipótesis certera ganó fuera de ventana de estimación con pagador consistente (call espejo pierde). Plan faltante es ejecutable con infraestructura existente (shadow, IBKR solo lectura, QC Object Store).

### Escéptico
Predictor hoy no predice: R² negativo, pareado fallido, una sola familia profunda, régimen 2024-2026 favorable a vender protección tras sustos. Porcentajes de éxito histórico no son probabilidad futura calibrada. Multiplicidad de todo el proyecto reduce cualquier positivo suelto.

### Market maker
Sin NBBO real ni slippage de ruptura/salida, pesos QC sobreestiman ejecutabilidad. Spread pequeño en SPY líquido no generaliza a nombres anchos. Captura IBKR es condición necesaria, no adorno.

### Quant
Asociaciones VIX/IV/crédito estables y Bonferroni, pero asociación ≠ regla explotable tras costes ×2 y cola. n=94 con win 87 % puede ser venta de cola: ganancia media vs pérdida media manda. Bootstrap por bloques y pareado son el juez, no el win rate.

### Riesgo
Operar regla no validada concentra cola: un mes tipo Q4-2026 (−119 USD/op) borra trimestres. Tamaño cero hasta shadow prospectivo. Puertas Csar (85 % eventos, 0,85 cartera, 0,90 validación) no se rebajan por entusiasmo.

### Ejecución / microestructura
Fills LEAN al precio exacto, préstamo shorts sin verificar en ELON, Object Store/cuota logs limitan captura. Sin pagador identificado con obligación, flujo puede desaparecer (post-IPO SPCX).

### Auditor independiente
Prerregistros, hashes, conteos reconciliados y correcciones públicas dan trazabilidad alta. Debilidad: ventanas reutilizadas en diseño, captura truncada inicial, griegas con unidades rotas corregidas después. Reproducibilidad depende de QC/cadenas licenciadas.

## Probabilidades del juez (estimaciones, no calibradas)

| Pregunta | Probabilidad |
|---|---:|
| Matrix es sensor confiable hoy (captura, conteos, contrafactual, descarte) | **85 %** |
| Matrix es predictor confiable hoy (regla explotable demostrada) | **15 %** |
| Con plan faltante completo llega a predictor certero (acierta prospectivo y supera pareado) | **35 %** |
| Descubre una regla que cruce puertas de Csar (85 %/0,85, esperanza ×2 >0) en 12 meses de loops | **10 %** |
| Descubre regla que cruce validación 0,90 en ese plazo | **3 %** |
| Su mayor valor real sea descartar familias y evitar pérdidas, no encontrar edge | **70 %** |

## Riesgos principales

1. Venta de cola disfrazada de win alto (probabilidad de que explique parte del positivo certera: 40 %).
2. Régimen único 2024-2026; cambio de régimen invalida pesos (35 %).
3. Ejecutabilidad real menor que QC por slippage/spread/préstamo (50 % de que el ×2 real sea peor que el medido).
4. Multiplicidad y selección de familia/ventana (30 % de positivo por azar en algún loop).

## Veredicto

Sensor confiable al 85 %: usarla para medir, descartar y proponer. Predictor confiable hoy solo 15 %: tamaño cero, nada a paper por Matrix sola. Con plan faltante, 35 % de llegar a predictor certero y 10 % de cruzar puertas en 12 meses. El camino correcto es shadow prospectivo sin tocar umbrales, más familias con pagador distinto y captura IBKR en vivo; si falla pareado prospectivo, muere por criterio sin retocar.
