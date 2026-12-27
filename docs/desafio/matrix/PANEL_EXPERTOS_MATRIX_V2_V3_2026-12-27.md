# Panel de expertos — Matrix V2 y diseño V3 para cumplir su objetivo

**Fecha:** 2026-12-27 · **Orden de Csar:** someter el informe Matrix V2 al panel; acabar la Matrix para que cumpla el objetivo para el que se creó: descubrir patrón y pagador, no solo descartar.
**Fuente:** informe Matrix V2 adjuntado por Csar (selección de instrumento sobre señales emparejadas, 2025–2026 hasta 18-dic, simulación local con fills QC, sin órdenes).
**Panel:** proponente ofensivo, escéptico, juez, market maker/microestructura, quant, riesgo, ejecución y auditor.

## Veredicto del panel

**V2 descartada para operar, sin retocar. Matrix no se cierra: se reconstruye como V3 en el orden correcto — pagador → edge bruto → Matrix filtra/selecciona → tamaño.**

V2 no descubrió un patrón; eligió el instrumento menos malo entre señales con esperanza bruta negativa. Perdió 475,52 USD frente a efectivo (897,64 bajo tensión) aunque perdió 406,48 menos que V1. Eso es dilución de exposición, no aprendizaje rentable. El pagador actual es Csar y cobra el market maker vía horquilla y comisiones.

## Diagnóstico V2 (consenso)

1. **Materia prima negativa.** Sin filtro −5.903 USD; medias pareadas por unidad todas negativas: ATM −33,53; ITM −54,01; semanal −27,56; débito −28,17; crédito −28,77; subyacente −1,95 USD/op. Ningún selector crea esperanza eligiendo entre alternativas negativas.
2. **El bruto ya pierde.** −137,66 USD brutos y 337,86 de comisiones. Con comisiones cero seguiría perdiendo: no es solo fricción, aunque la fricción manda (acción/ETF: +27,34 brutos, −333,86 comisiones, −306,52 neto; 20 ganadoras de 169).
3. **Degeneración y unidad inválida.** 167/169 entradas en una acción/ETF; ninguna alternativa de opciones distinta del original ganó la selección. Una acción no equivale en delta, nocional, margen ni riesgo a un contrato: V2 redujo la peor operación de −337 a −87 reduciendo tamaño efectivo. Con el contrato original, el filtro V2 perdió 1.006 frente a 882 de V1: el predictor empeora, el selector lo enmascara.
4. **Predicción peor que el trivial.** Error +2,88 % peor que V1 (intervalo 95 % −11,27 % a +3,75 %, incluye cero); acierto de signo 65,54 % frente a 68,38 % de predecir siempre «no positivo». Objetivo retorno/riesgo mezcla familias heterogéneas; un ridge único aprende identidad de familia/régimen, no relación causal.
5. **Alarma de cola = detector de familia, por ahora.** Sensibilidad 96,19 % (101/105), precisión 51,27 %, pero 104/105 extremos son Yoel y su tasa extrema (51,49 %) iguala la precisión. Entre 46 predicciones positivas solo vetó una, no extrema. Detectar pérdidas que no ibas a tomar no ahorra un dólar; debe evaluarse como política de veto pareada, dentro de familia.
6. **Denominador incompleto y fills no ejecutables demostrados.** Señales de operaciones históricas ejecutadas, no de todas las oportunidades; 85/649 sin original fuera del emparejamiento; 1.041/5.915 combinaciones sin orden; DIR (placebo) aportó 130/169 entradas y −335,37; cortos sin préstamo confirmado; barras de minuto QC, 74 salidas tardías, un bid/ask cruzado conservado. La tensión (media horquilla extra) casi duplica la pérdida y sigue siendo amable: sin riesgo de pata, parciales, latencia ni borrow.

## Qué falta: sensor y predictor

**Sensor punto-en-el-tiempo, para todo el denominador** —candidatos, aceptados, rechazados, abstenciones y días sin señal, append-only, `capture_failure` nunca cero—: NBBO bid/ask/tamaño y edad de cada pata y del subyacente en el instante de decidir y a la salida; precio ejecutable pesimista (comprar ask, vender bid; mid solo diagnóstico); spread/mid y coste total por dólar de riesgo; delta/gamma/vega/theta, IV, moneyness, DTE, skew y term; IV frente a realizada y movimiento esperado frente a breakeven; volumen/open interest; préstamo y fee si hay corto; eventos/earnings; margen, pérdida máxima y delta-nocional; motivo exacto de cada no-ejecución; latencia decisión→orden.

**Predictor:** descomponer esperanza —P(ganar), ganancia si gana, pérdida si pierde, P(cola), coste esperado— en vez de predecir retorno/riesgo directo; riesgo homogéneo (misma pérdida máxima o delta-nocional, nunca «una unidad»); jerarquía por familia con contracción y evaluación dentro de familia; incertidumbre y abstención (operar solo si el límite inferior de esperanza neta ×2 es positivo); baselines obligatorios: efectivo, siempre-no-positivo y tasa extrema por familia; calibración prospectiva.

## Diseño V3 medible (ofensivo, concentrado)

Matrix deja de buscar pesos entre variables de operaciones perdedoras y pasa a medir si un pagador identificado paga de más. Una interacción declarada por ruta antes de medir; nada de minería de pesos.

| Ruta | Pagador | Prueba única prerregistrada | Si funciona (USD 10.000) | P cruzar puerta 12 m |
|---|---|---|---:|---:|
| 1. Seguro caro, spec corregida | Compradores de cobertura | Put spread definido δ10-16, 14-21 DTE, IV alta vs realizada, spread/riesgo bajo. Es la spec del comité no medida tal cual; no retoca la VRP δ25 muerta | +400 a +840/año | 12 % |
| 2. Term structure real | Demanda de protección/evento | Calendar/diagonal definido con pata trasera real, frente caro ajustado por earnings, salida mecánica | +240 a +750/año | 8 % |
| 3. Dispersión ETF (reserva) | Cobertura de índice | Vol. índice vs sectorial, riesgo igualado, correlación implícita > realizada | +240 a +800/año | 6 % |
| 4. Earnings prima de lotería | Compradores direccionales | Venta definida solo si movimiento implícito > distribución realizada del nombre; sin proxy IV genérico | +180 a +720/año | 7 % |

Orden: **rutas 1 y 2 primero** (misma captura de superficie, dos pagadores); 4 solo con captura NBBO limpia; 3 en reserva. Fuera DIR y Yoel del entrenamiento (placebo y familia cerrada). Controles pareados: operar vs abstenerse y vs instrumento original; comparación solo a riesgo igualado.

### Secuencia 30 / 90 / 365

- **30 días — sensor.** Congelar specs 1-2, capturador prospectivo NBBO IBKR sin órdenes, denominador completo, registro append-only. Éxito del mes: ≥95 % de candidatos con NBBO y costes observables, cero huecos como cero. No es PnL.
- **90 días — primera sangre.** Shadow prospectivo hasta n≥30 ejecutables por ruta o 90 días. Lectura solo para matar, nunca para ajustar umbrales. Bruto ≤0 → ruta cerrada.
- **365 días — puerta o cierre.** Ruta que cruce puerta del 85 % / estándar operativo (esperanza neta >0 base y ×2, n suficiente, pareada contra abstención) pasa a paper, riesgo ≤1 %/op (100 USD), kill de overlay −5 %. Si ninguna cruza, Matrix descubridora se cierra y queda sensor/veto + calendario corregido; el capital sigue en 85/15+BIL (~1.600 USD/año esperados), sin diluir con cash para maquillar P.

### Criterios de éxito

Esperanza neta/op >0 base y ×2; P(esperanza>0) ≥85 % para paper, ≥90 % para validada; superar efectivo y política sin Matrix en pareado; predicción bate baselines con intervalo que excluya cero; alarma mejora neto del veto tras ganadoras sacrificadas; peor operación dentro de presupuesto y DD shadow ≤5 %; mínimo 100 seleccionadas y 6 meses prospectivos para afirmar, o inoperable declarado sin bajar el listón.

### Criterios de muerte, sin retocar

1. Ruta: n≥30 y esperanza ×2 ≤0, o bruto ≤0, o no supera abstenerse pareado → muerta.
2. Tras 60 ops, esperanza ×2 ≤0 y P(esperanza>0)<20 %, o pérdida shadow acumulada 300 USD → cerrar.
3. Selector: si a riesgo igualado sigue escogiendo menor riesgo y comisiones > bruto, se elimina selección de instrumento; Matrix solo filtra.
4. Alarma: precisión fuera de Yoel no supera tasa base de la familia → retirada como veto general.
5. Predicción no supera «siempre no positivo» fuera de muestra → no entra; solo abstención medida.
6. Cobertura NBBO/costes <90 % o denominador incompleto → corrida no cuenta como evidencia.
7. Global: 365 días sin familia en puerta → Matrix descubridora cerrada.

## Probabilidades del panel

| Afirmación | P |
|---|---:|
| Sensor V3 fiable y auditable | 80–85 % |
| V2 tal cual rentable prospectiva neta ×2 | 3–5 % |
| Captura NBBO real peor que la tensión modelada | 65–75 % |
| Veto por coste/horquilla reduce pérdidas mediblemente | 70–80 % |
| Ese veto convierte una familia actual en positiva | <10 % |
| Alarma con habilidad dentro de familia / fuera de Yoel | 20–25 % |
| Predictor bate baselines triviales y por familia | 25–30 % |
| Descubrir familia que cruce puerta 85 % en 12 m (conjunto) | ~15 % |
| Añadir ≥400 USD/año sobre 85/15+BIL sin empeorar cola | 8–10 % |
| Validación P>0,90 en 12 m | ~3 % |
| Seguir ajustando selector sobre histórico descubre algo | <2 % |

## Frase del panel

V2 demostró que Matrix sabe perder menos; todavía no sabe encontrar quién paga. Acabarla es darle pagadores concretos, denominador prospectivo NBBO y permiso para matar rápido — o cerrarla como descubridora en un año, conservando sensor, veto si se valida y calendario corregido. Nada a paper por «casi»; nunca dinero real sin cruzar el estándar.
