# Matrix Specialist V16 · NVDA
## ¿Reconocer el patrón permite comprar y vender mejor?

[Comité adversarial](../COMITE.md) · [Protocolo congelado](../PROTOCOLO.md) · [Fallo final](../FALLO.md) · [Comparador interactivo](NVDA_V16.html) · [Guía de reproducción](../README.md)

El ensayo conserva las oportunidades de V13-A y enfrenta dos referencias fijas. La primera compra al ask en t+1 y la segunda en t+6. Ambas venden al bid en t+60. En cada ventana, t es el momento de decisión original en Nueva York (10:15, 12:15 o 14:15). La pregunta de compra es si esperar abarata el coste. En +29 y +44 se predice si vender al siguiente minuto mejoraría el resultado frente a +60. En +59 se evalúa si prolongar hasta +75 mejoraría la venta. Prevalece la primera salida decidida. Los cuatro pronósticos se registran también en sombra. Ni las posiciones ya cerradas ni las compras fallidas vuelven a abrirse.

El acierto operativo mide cuántas compras terminaron en ganancia. El acierto de decisión mide si la alternativa elegida vence a la otra a la hora de ejecutar. El acierto equilibrado promedia acierto en la clase favorable y en la desfavorable. Brier es el error cuadrático medio de la probabilidad estimada, más bajo es mejor. Cada operación genera hasta cuatro preguntas ligadas entre sí. Estas preguntas no representan operaciones nuevas ni ensayos independientes.

### Hipótesis del comité
- **Núcleo común.** Regresión logística regularizada con tipo de estructura, hora, prima relativa y minutos a vencimiento. Se reentrena por pregunta cada trimestre con las ocho ventanas trimestrales previas como máximo, mínimo cien casos y veinte ejemplos de cada clase. Sin evidencia disponible se conserva la acción de referencia.
- **A · Huella.** Delta, gamma, vega y theta monetarias relativas a la prima, horquilla y relación entre desplazamiento observado e implícito. Estimación teórica por pata al medio, sin dividendos ni tasas, no griegas observadas del proveedor. Se verificó la escala de las derivadas con diferencias finitas.
- **B · Trayectoria.** Pendiente y persistencia de tres retornos consecutivos de cinco minutos, para precio medio de la estructura y subyacente orientado. Exige quince minutos de observación previa del contrato definitivo. Si cambia el strike respecto a la suscripción temprana pueden faltar datos.
- **C · Comparación local.** Mezcla al 50% con los treinta vecinos más cercanos de igual familia cuando hay cien antecedentes del tipo. Se respetan las frecuencias naturales de casos favorables y adversos.
- **D · Estabilidad de la acción.** Para actuar sobre una predicción se exige que el percentil 5 de cien remuestreos mensuales de entrenamiento supere 0,50. Se mantienen escala y vecinos fijos. Se modifica el voto conservando la probabilidad original, por lo que el Brier coincide con la variante sin D.
- **Cuestionamiento de variables.** Se retiró individualmente cada una de las diez variables añadidas a AB y se probó otro bloque de contexto por sí solo y añadido a AB. Contiene rendimiento relativo de NVDA frente a SMH y QQQ, volumen de cinco sobre quince minutos y distancia respecto a una aproximación del VWAP de quince minutos con cierres ponderados por volumen.

### Qué ocurre en 2022–2026
Se reprodujeron las 94 compras de ambas referencias. ABCD retrasa nueve entradas, cierra 40 veces en +30, tres en +45 y 51 en +60. Nunca llega a extender hasta +75. Frente a V13-A gana 100 USD por el precio de compra y pierde 787 USD por las ventas. De estos últimos, 766 corresponden a la venta en +30 y 21 a la venta en +45. Las 23 ventas que ayudaron ahorraron 686 USD. Las otras 20 costaron 1.473 USD.

El 22 de julio de 2026, el strangle de las 10:15 mejoró su compra en 8 USD pero la venta a +30 cedió 301. Terminó con −13 en lugar de +280. En el conjunto de la muestra, V16 recuperó 394 USD sobre operaciones inicialmente no ganadoras y sacrificó 1.081 en las ganadoras. La diferencia total fue −687 USD frente a la entrada original y −1.301 frente a la demora fija. En 2025 y 2026 combinados dejó 59 USD, frente a 446 y 495 respectivamente.

El resultado más instructivo sobre variables es la separación entre clasificación y cartera. El bloque alternativo de mercado obtiene 61,58% de acierto equilibrado en las preguntas comunes frente a 60,60% de AB. Ambos quedan por debajo de las referencias en dinero. Al retirar vega de AB se ganan 207 USD y al retirar desplazamiento se ganan 223. Eliminar la pendiente de la prima resta 59 USD. Todos son diagnósticos del mismo periodo. No autorizan la selección retrospectiva de variables. Los controles de cobertura común abarcan 83 preguntas de entrada y 92 por cada horizonte de venta. Entre las descartadas, el Brier de ABCD empeora de 0,2405 en admitidas a 0,2485 y su acierto equilibrado cae de 56,93% a 52,71%.

### Alcance y riesgo
Cada periodo se simula desde 10.000 USD, efectivo sin intereses y una unidad por pata. Máximo de 1.000 USD por estructura al abrir. Se exige cotización sin relleno, tamaño observable positivo y spread de compra de hasta 10% del medio. Comisión supuesta de 1 USD por pata y lado. Estrés duplica comisiones y semihorquillas. Se utiliza el primer bid válido desde la salida. El drawdown se calcula entre cierres y omite caídas intraposición. Los libros se calcularon dentro de LEAN, sin órdenes nativas. Las barras de minuto no acreditan ejecución real simultánea de ambas patas.

Las ventanas no admitidas son un contraste de transferencia, con resultados unitarios agregados que excluyen reinversión y no imponen disponibilidad acumulada de efectivo. Los resultados de cada trimestre están fuera del ajuste, aunque las etiquetas de la cohorte amplia se incorporan al entrenamiento futuro. Los controles monetarios incluyen los casos en que faltan variables. Las comparaciones predictivas requieren intersección común. No se equipara el historial explorado a una confirmación futura.


## Periodo 2022 al 28 de diciembre de 2026

[QuantConnect 41952276 · 87bb7ad89394046a5cff58af1b35e449](https://www.quantconnect.com/project/41952276/87bb7ad89394046a5cff58af1b35e449) · [Registro QC](../V16.datos)

[comparacion](V16/comparacion.csv) · [operaciones](V16/operaciones.csv) · [anual](V16/anual.csv) · [prediccion](V16/prediccion.csv) · [cobertura](V16/cobertura.csv) · [factores](V16/factores.csv) · [vecinos](V16/vecinos.csv) · [atribucion](V16/atribucion.csv) · [entrenamiento](V16/entrenamiento.csv) · [descartadas](V16/descartadas.csv)

De 3730 observaciones de origen se obtuvieron 3730 etiquetas del subyacente, 2651 candidatas con precio y 94 ventanas de V13-A. El resto cotizado comprende 2557 oportunidades distintas.

| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Comun | 94 | 43 | 45,74 | 2.806 | −2.301 | −2.915 | −202 | 4,29 | 1.910,00 |
| A | 94 | 41 | 43,62 | 2.582 | −2.525 | −3.139 | −202 | 5,52 | 1.685,50 |
| B | 94 | 46 | 48,94 | 2.742 | −2.365 | −2.979 | −202 | 2,36 | 1.842,00 |
| AB | 94 | 44 | 46,81 | 2.534 | −2.573 | −3.187 | −202 | 2,88 | 1.632,50 |
| C | 94 | 41 | 43,62 | 3.194 | −1.913 | −2.527 | −202 | 6,82 | 2.296,00 |
| AC | 94 | 39 | 41,49 | 2.776 | −2.331 | −2.945 | −202 | 6,16 | 1.877,00 |
| BC | 94 | 46 | 48,94 | 3.425 | −1.682 | −2.296 | −202 | 2,00 | 2.527,50 |
| ABC | 94 | 42 | 44,68 | 2.904 | −2.203 | −2.817 | −202 | 2,92 | 2.001,00 |
| D | 94 | 43 | 45,74 | 3.510 | −1.597 | −2.211 | −202 | 3,70 | 2.598,00 |
| AD | 94 | 42 | 44,68 | 4.394 | −713 | −1.327 | −202 | 3,58 | 3.469,00 |
| BD | 94 | 43 | 45,74 | 3.712 | −1.395 | −2.009 | −202 | 3,61 | 2.794,00 |
| ABD | 94 | 42 | 44,68 | 4.448 | −659 | −1.273 | −202 | 3,58 | 3.524,00 |
| CD | 94 | 43 | 45,74 | 3.751 | −1.356 | −1.970 | −202 | 3,70 | 2.830,00 |
| ACD | 94 | 42 | 44,68 | 3.660 | −1.447 | −2.061 | −202 | 3,61 | 2.740,00 |
| BCD | 94 | 43 | 45,74 | 3.533 | −1.574 | −2.188 | −202 | 3,61 | 2.616,00 |
| ABCD | 94 | 42 | 44,68 | 4.420 | −687 | −1.301 | −202 | 3,33 | 3.502,50 |
| V13-A | 94 | 45 | 47,87 | 5.107 | 0 | −614 | −202 | 3,70 | 4.163,00 |
| Espera5 | 94 | 49 | 52,13 | 5.721 | 614 | 0 | −183 | 3,58 | 4.780,00 |

### Sensibilidad de variables

| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AB_sin_Delta | 94 | 43 | 45,74 | 2.535 | −2.572 | −3.186 | −202 | 2,74 | 1.635,00 |
| AB_sin_Gamma | 94 | 44 | 46,81 | 2.554 | −2.553 | −3.167 | −202 | 2,87 | 1.652,50 |
| AB_sin_Vega | 94 | 44 | 46,81 | 2.741 | −2.366 | −2.980 | −202 | 2,24 | 1.839,00 |
| AB_sin_Theta | 94 | 44 | 46,81 | 2.543 | −2.564 | −3.178 | −202 | 2,88 | 1.641,00 |
| AB_sin_Spread | 94 | 44 | 46,81 | 2.545 | −2.562 | −3.176 | −202 | 2,88 | 1.643,50 |
| AB_sin_Desplazamiento | 94 | 45 | 47,87 | 2.757 | −2.350 | −2.964 | −202 | 3,58 | 1.854,50 |
| AB_sin_PendNVDA | 94 | 43 | 45,74 | 2.607 | −2.500 | −3.114 | −202 | 2,21 | 1.707,50 |
| AB_sin_TramosNVDA | 94 | 44 | 46,81 | 2.534 | −2.573 | −3.187 | −202 | 2,88 | 1.632,50 |
| AB_sin_PendPrima | 94 | 44 | 46,81 | 2.475 | −2.632 | −3.246 | −202 | 3,33 | 1.573,00 |
| AB_sin_TramosPrima | 94 | 44 | 46,81 | 2.705 | −2.402 | −3.016 | −202 | 2,13 | 1.799,00 |
| Contexto | 94 | 45 | 47,87 | 3.628 | −1.479 | −2.093 | −202 | 2,01 | 2.725,00 |
| AB_Contexto | 94 | 40 | 42,55 | 2.824 | −2.283 | −2.897 | −202 | 2,60 | 1.917,50 |

### Acierto sobre preguntas de tiempo con cobertura común

| Cohorte | Política | Preguntas | % correcto | % equilibrado | Brier |
|---|---|---:|---:|---:|---:|
| V13 | Comun | 359 | 57,94 | 58,88 | 0,2449 |
| V13 | A | 359 | 58,22 | 58,75 | 0,2451 |
| V13 | B | 359 | 60,45 | 61,27 | 0,2442 |
| V13 | AB | 359 | 59,89 | 60,60 | 0,2438 |
| V13 | ABC | 359 | 60,45 | 61,00 | 0,2405 |
| V13 | ABCD | 359 | 59,89 | 56,93 | 0,2405 |
| V13 | V13-A | 359 | 54,87 | 50,00 | — |
| V13 | Espera5 | 359 | 56,82 | 54,24 | — |
| V13 | Contexto | 359 | 60,72 | 61,58 | 0,2449 |
| V13 | AB_Contexto | 359 | 59,61 | 60,29 | 0,2447 |
| Resto | Comun | 9.645 | 55,34 | 55,35 | 0,2461 |
| Resto | A | 9.645 | 54,83 | 54,84 | 0,2469 |
| Resto | B | 9.645 | 55,44 | 55,44 | 0,2469 |
| Resto | AB | 9.645 | 55,05 | 55,06 | 0,2476 |
| Resto | ABC | 9.645 | 54,81 | 54,82 | 0,2485 |
| Resto | ABCD | 9.645 | 52,52 | 52,71 | 0,2485 |
| Resto | V13-A | 9.645 | 49,73 | 50,00 | — |
| Resto | Espera5 | 9.645 | 49,14 | 49,28 | — |
| Resto | Contexto | 9.645 | 55,15 | 55,15 | 0,2468 |
| Resto | AB_Contexto | 9.645 | 54,94 | 54,95 | 0,2483 |

## Periodo 2019 a 2021

[QuantConnect 41952623 · 4bedad9e4bbbb130b353321b886d22b3](https://www.quantconnect.com/project/41952623/4bedad9e4bbbb130b353321b886d22b3) · [Registro QC](../ANT.datos)

[comparacion](ANT/comparacion.csv) · [operaciones](ANT/operaciones.csv) · [anual](ANT/anual.csv) · [prediccion](ANT/prediccion.csv) · [cobertura](ANT/cobertura.csv) · [factores](ANT/factores.csv) · [vecinos](ANT/vecinos.csv) · [atribucion](ANT/atribucion.csv) · [entrenamiento](ANT/entrenamiento.csv) · [descartadas](ANT/descartadas.csv)

De 2094 observaciones de origen se obtuvieron 2093 etiquetas del subyacente, 1181 candidatas con precio y 21 ventanas de V13-A. El resto cotizado comprende 1160 oportunidades distintas.

| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Comun | 18 | 5 | 27,78 | −726 | 172 | 534 | −192 | 7,53 | −1.092,00 |
| A | 18 | 5 | 27,78 | −307 | 591 | 953 | −192 | 5,25 | −705,00 |
| B | 17 | 4 | 23,53 | −913 | −15 | 347 | −192 | 9,39 | −1.235,00 |
| AB | 17 | 4 | 23,53 | −859 | 39 | 401 | −247 | 8,85 | −1.175,50 |
| C | 18 | 6 | 33,33 | −862 | 36 | 398 | −222 | 8,88 | −1.245,00 |
| AC | 19 | 5 | 26,32 | −934 | −36 | 326 | −222 | 9,60 | −1.356,50 |
| BC | 17 | 5 | 29,41 | −924 | −26 | 336 | −222 | 9,50 | −1.255,50 |
| ABC | 16 | 5 | 31,25 | −867 | 31 | 393 | −247 | 8,93 | −1.146,50 |
| D | 17 | 7 | 41,18 | −542 | 356 | 718 | −192 | 5,69 | −894,50 |
| AD | 17 | 6 | 35,29 | −687 | 211 | 573 | −247 | 7,14 | −1.042,00 |
| BD | 15 | 7 | 46,67 | −552 | 346 | 708 | −236 | 5,79 | −833,50 |
| ABD | 15 | 5 | 33,33 | −689 | 209 | 571 | −237 | 7,62 | −977,00 |
| CD | 17 | 8 | 47,06 | −482 | 416 | 778 | −236 | 5,09 | −837,50 |
| ACD | 17 | 8 | 47,06 | −297 | 601 | 963 | −247 | 5,86 | −663,50 |
| BCD | 15 | 7 | 46,67 | −704 | 194 | 556 | −344 | 7,31 | −980,00 |
| ABCD | 15 | 6 | 40,00 | −759 | 139 | 501 | −344 | 7,86 | −1.034,00 |
| V13-A | 15 | 3 | 20,00 | −898 | 0 | 362 | −344 | 11,64 | −1.163,00 |
| Espera5 | 19 | 3 | 15,79 | −1.260 | −362 | 0 | −294 | 12,86 | −1.629,50 |

### Sensibilidad de variables

| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AB_sin_Delta | 17 | 4 | 23,53 | −859 | 39 | 401 | −247 | 8,85 | −1.175,50 |
| AB_sin_Gamma | 17 | 4 | 23,53 | −859 | 39 | 401 | −247 | 8,85 | −1.175,50 |
| AB_sin_Vega | 17 | 4 | 23,53 | −784 | 114 | 476 | −192 | 8,11 | −1.103,00 |
| AB_sin_Theta | 17 | 4 | 23,53 | −859 | 39 | 401 | −247 | 8,85 | −1.175,50 |
| AB_sin_Spread | 17 | 4 | 23,53 | −784 | 114 | 476 | −192 | 8,11 | −1.103,00 |
| AB_sin_Desplazamiento | 17 | 5 | 29,41 | −569 | 329 | 691 | −247 | 5,96 | −903,00 |
| AB_sin_PendNVDA | 17 | 4 | 23,53 | −784 | 114 | 476 | −192 | 8,11 | −1.103,00 |
| AB_sin_TramosNVDA | 17 | 4 | 23,53 | −770 | 128 | 490 | −192 | 7,97 | −1.110,50 |
| AB_sin_PendPrima | 18 | 5 | 27,78 | −601 | 297 | 659 | −247 | 6,28 | −977,00 |
| AB_sin_TramosPrima | 17 | 4 | 23,53 | −859 | 39 | 401 | −247 | 8,85 | −1.175,50 |
| Contexto | 18 | 5 | 27,78 | −726 | 172 | 534 | −192 | 7,53 | −1.092,00 |
| AB_Contexto | 16 | 4 | 25,00 | −852 | 46 | 408 | −247 | 8,79 | −1.133,50 |

### Acierto sobre preguntas de tiempo con cobertura común

| Cohorte | Política | Preguntas | % correcto | % equilibrado | Brier |
|---|---|---:|---:|---:|---:|
| V13 | Comun | 69 | 55,07 | 51,19 | 0,2471 |
| V13 | A | 69 | 55,07 | 50,53 | 0,2583 |
| V13 | B | 69 | 53,62 | 49,34 | 0,2588 |
| V13 | AB | 69 | 49,28 | 45,77 | 0,2711 |
| V13 | ABC | 69 | 56,52 | 53,04 | 0,2669 |
| V13 | ABCD | 69 | 43,48 | 50,26 | 0,2669 |
| V13 | V13-A | 69 | 39,13 | 50,00 | — |
| V13 | Espera5 | 69 | 39,13 | 46,03 | — |
| V13 | Contexto | 69 | 57,97 | 54,89 | 0,2481 |
| V13 | AB_Contexto | 69 | 46,38 | 43,39 | 0,2696 |
| Resto | Comun | 3.889 | 57,44 | 57,04 | 0,2444 |
| Resto | A | 3.889 | 56,80 | 56,50 | 0,2442 |
| Resto | B | 3.889 | 56,49 | 56,10 | 0,2452 |
| Resto | AB | 3.889 | 56,67 | 56,39 | 0,2450 |
| Resto | ABC | 3.889 | 56,34 | 56,08 | 0,2468 |
| Resto | ABCD | 3.889 | 51,20 | 52,71 | 0,2468 |
| Resto | V13-A | 3.889 | 47,80 | 50,00 | — |
| Resto | Espera5 | 3.889 | 48,19 | 49,34 | — |
| Resto | Contexto | 3.889 | 56,98 | 56,57 | 0,2451 |
| Resto | AB_Contexto | 3.889 | 56,47 | 56,18 | 0,2460 |

## Periodo histórico hasta 2018 (trimestres con cobertura)

[QuantConnect 41953048 · 838318596613a75bbfba8b32536e12a6](https://www.quantconnect.com/project/41953048/838318596613a75bbfba8b32536e12a6) · [Registro QC](../HIST3.datos)

[comparacion](HIST3/comparacion.csv) · [operaciones](HIST3/operaciones.csv) · [anual](HIST3/anual.csv) · [prediccion](HIST3/prediccion.csv) · [cobertura](HIST3/cobertura.csv) · [factores](HIST3/factores.csv) · [vecinos](HIST3/vecinos.csv) · [atribucion](HIST3/atribucion.csv) · [entrenamiento](HIST3/entrenamiento.csv) · [descartadas](HIST3/descartadas.csv)

De 1373 observaciones de origen se obtuvieron 1373 etiquetas del subyacente, 945 candidatas con precio y 33 ventanas de V13-A. El resto cotizado comprende 912 oportunidades distintas.

| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Comun | 24 | 10 | 41,67 | −40 | 200 | −18 | −282 | 6,02 | −353,50 |
| A | 24 | 9 | 37,50 | −95 | 145 | −73 | −282 | 6,56 | −407,00 |
| B | 25 | 7 | 28,00 | −606 | −366 | −584 | −282 | 7,63 | −927,50 |
| AB | 24 | 9 | 37,50 | 5 | 245 | 27 | −262 | 5,83 | −294,50 |
| C | 22 | 10 | 45,45 | −29 | 211 | −7 | −262 | 6,07 | −323,00 |
| AC | 24 | 9 | 37,50 | 25 | 265 | 47 | −282 | 6,25 | −287,00 |
| BC | 24 | 7 | 29,17 | −282 | −42 | −260 | −322 | 7,59 | −602,00 |
| ABC | 24 | 9 | 37,50 | −93 | 147 | −71 | −322 | 6,69 | −403,00 |
| D | 23 | 10 | 43,48 | −186 | 54 | −164 | −282 | 7,28 | −472,50 |
| AD | 23 | 10 | 43,48 | −62 | 178 | −40 | −282 | 7,12 | −351,50 |
| BD | 23 | 10 | 43,48 | −174 | 66 | −152 | −282 | 7,08 | −458,00 |
| ABD | 23 | 10 | 43,48 | −62 | 178 | −40 | −282 | 7,12 | −351,50 |
| CD | 23 | 10 | 43,48 | −198 | 42 | −176 | −282 | 7,40 | −483,00 |
| ACD | 23 | 10 | 43,48 | −200 | 40 | −178 | −282 | 7,42 | −486,00 |
| BCD | 23 | 10 | 43,48 | −224 | 16 | −202 | −282 | 7,57 | −509,50 |
| ABCD | 24 | 10 | 41,67 | −199 | 41 | −177 | −282 | 7,41 | −500,00 |
| V13-A | 23 | 10 | 43,48 | −240 | 0 | −218 | −282 | 7,73 | −523,00 |
| Espera5 | 29 | 13 | 44,83 | −22 | 218 | 0 | −322 | 7,97 | −402,00 |

### Sensibilidad de variables

| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AB_sin_Delta | 24 | 9 | 37,50 | 5 | 245 | 27 | −262 | 5,83 | −294,50 |
| AB_sin_Gamma | 24 | 9 | 37,50 | 5 | 245 | 27 | −262 | 5,83 | −294,00 |
| AB_sin_Vega | 24 | 9 | 37,50 | −36 | 204 | −14 | −177 | 5,98 | −348,50 |
| AB_sin_Theta | 25 | 10 | 40,00 | 42 | 282 | 64 | −282 | 6,02 | −275,00 |
| AB_sin_Spread | 24 | 8 | 33,33 | −5 | 235 | 17 | −282 | 6,27 | −300,00 |
| AB_sin_Desplazamiento | 24 | 8 | 33,33 | −81 | 159 | −59 | −282 | 6,40 | −394,00 |
| AB_sin_PendNVDA | 24 | 9 | 37,50 | 1 | 241 | 23 | −282 | 6,22 | −298,00 |
| AB_sin_TramosNVDA | 24 | 9 | 37,50 | −96 | 144 | −74 | −282 | 6,28 | −400,50 |
| AB_sin_PendPrima | 24 | 9 | 37,50 | −47 | 193 | −25 | −282 | 6,33 | −349,50 |
| AB_sin_TramosPrima | 24 | 9 | 37,50 | 5 | 245 | 27 | −262 | 5,83 | −294,50 |
| Contexto | 24 | 8 | 33,33 | −485 | −245 | −463 | −282 | 6,23 | −781,50 |
| AB_Contexto | 24 | 7 | 29,17 | −443 | −203 | −421 | −177 | 5,82 | −732,50 |

### Acierto sobre preguntas de tiempo con cobertura común

| Cohorte | Política | Preguntas | % correcto | % equilibrado | Brier |
|---|---|---:|---:|---:|---:|
| V13 | Comun | 80 | 53,75 | 55,73 | 0,2497 |
| V13 | A | 80 | 53,75 | 56,77 | 0,2491 |
| V13 | B | 80 | 48,75 | 49,48 | 0,2505 |
| V13 | AB | 80 | 60,00 | 61,98 | 0,2477 |
| V13 | ABC | 80 | 52,50 | 53,65 | 0,2492 |
| V13 | ABCD | 80 | 48,75 | 56,25 | 0,2492 |
| V13 | V13-A | 80 | 40,00 | 50,00 | — |
| V13 | Espera5 | 80 | 35,00 | 41,15 | — |
| V13 | Contexto | 80 | 52,50 | 53,12 | 0,2495 |
| V13 | AB_Contexto | 80 | 57,50 | 58,33 | 0,2501 |
| Resto | Comun | 2.912 | 53,26 | 53,12 | 0,2499 |
| Resto | A | 2.912 | 53,74 | 53,60 | 0,2515 |
| Resto | B | 2.912 | 53,47 | 53,30 | 0,2515 |
| Resto | AB | 2.912 | 53,88 | 53,73 | 0,2530 |
| Resto | ABC | 2.912 | 53,06 | 52,87 | 0,2529 |
| Resto | ABCD | 2.912 | 52,03 | 51,09 | 0,2529 |
| Resto | V13-A | 2.912 | 51,20 | 50,00 | — |
| Resto | Espera5 | 2.912 | 52,37 | 51,74 | — |
| Resto | Contexto | 2.912 | 53,43 | 53,30 | 0,2509 |
| Resto | AB_Contexto | 2.912 | 54,09 | 53,92 | 0,2540 |

## Qué muestra el contraste ampliado

[Composición de la muestra](muestra.csv) · [Comparación conjunta](diagnostico.csv) · [Ablaciones](ablacion.csv) · [Efectos marginales](marginales.csv) · [Concentración](concentracion.csv)

Entre los tres periodos se valoraron 4.777 candidatas iniciales, de las cuales 148 pasaron la selección y 4.629 quedaron fuera. En estas últimas falta una trayectoria de cierre, excluida de los cálculos económicos. Las 148 ventanas se reparten entre 144 días. Los importes de los tres periodos corresponden a cuentas reiniciadas, sin construir una curva retrospectiva única.

El rendimiento del modelo completo ABCD es inferior al efectivo en los dos tramos anteriores a 2022. En 2019–2021 ahorra 139 USD frente a V13-A. La comparación con Espera5 incluye 560 USD atribuibles a haber ejecutado distintas operaciones. En el tramo más antiguo gana 41 USD frente a V13-A y pierde 177 respecto a Espera5. Repetir el análisis sobre las descartadas arroja resultados unitarios agregados negativos de ABCD en los tres tramos. Son oportunidades simuladas independientes, no pérdidas realizadas de una cuenta.

Retirar vega de AB mejoró el neto 207 USD en 2022–2026 y 75 en 2019–2021, pero lo redujo 41 en el tramo anterior. Retirar el desplazamiento implícito mejoró 223 y 290 respectivamente, pero lo redujo 86 en la ampliación. La media de los ocho efectos marginales del bloque secuencial B pasa de +130,63 USD en el tramo reciente a −178,75 y −106,25 en los otros dos. Las ocho comparaciones no son muestras independientes. La aportación media de A es positiva en los tres intervalos, aunque depende de las otras reglas y por sí sola A pierde terreno frente al núcleo en 2022–2026. Los resultados no identifican un conjunto óptimo estable.

### Límites de la ampliación y correcciones
[Disponibilidad de barras](HIST3/disponibilidad.csv) · [Trimestres no evaluados](HIST3/huecos.csv) · [Incidencias](HIST3/incidencias.json)

El [primer intento](https://www.quantconnect.com/project/41952814/c548ac3b8e25e4b8b5c5217593b31eff) se detuvo el 2 de enero de 2015 al faltar un trimestre en la ventana móvil de ocho trimestres. En el primer trimestre de 2014 SMH presentó cero ventanas completas entre las 183 exigidas. El requisito conjunto incluye la primera barra y todos los minutos de la media hora previa. Esto no implica inexistencia total de precios. No se calificó 2015 ni el primer trimestre de 2016 como rentabilidad cero. Incluso en el segundo trimestre de 2016 solo 79 de 192 orígenes tenían la cobertura conjunta de NVDA, SPY, QQQ y SMH. El sesgo de seleccionar minutos muy líquidos puede afectar la extrapolación.

El [segundo intento](https://www.quantconnect.com/project/41952913/e6638c4fd253f7f75deb2b5468842679) se detuvo al solaparse una valoración pendiente con la siguiente ventana. En el tercer intento, una put no admitida del 18 de julio de 2017 a las 10:15 se quedó sin precio de liquidación verificable, con último bid válido a +48. Se separó su seguimiento, no se le imputó un cierre y no se bloqueó ninguna ventana admitida. Los dos intentos fallidos no aportan métricas de desempeño. El algoritmo V16 y los módulos comunes tienen las mismas huellas en las tres corridas completadas. El lanzador del histórico incluye los controles adicionales de disponibilidad y seguimiento. Seis pruebas locales y la segunda reconstrucción de las 30 carteras por periodo pasaron.

### Decisión
El criterio de adopción exigía superioridad estresada frente a ambas referencias, incertidumbre ajustada, menor o igual riesgo y transferencia. Ninguna de las 15 combinaciones supera siquiera a las dos referencias en neto base en 2022–2026. La banda simultánea del 95% del diferencial estresado de ABCD frente a Espera5 en ese tramo es de −4.298 a +1.743 USD. Se remuestrearon meses completos 30.000 veces, ajustando sobre 16 variantes y dos referencias, sin corregir el historial de versiones anteriores. La evidencia no demuestra superioridad y tampoco descarta toda mejora futura. Se conserva V13-A como referencia, sin promover V16 ni un control retrospectivamente favorable.

Los datos justifican separar en una prueba futura el fallo de selección de la salida del fallo de predicción. Una propuesta es fijar la compra, comparar exclusivamente el cierre de +30 con +60 y modelar si el deterioro de la prima procede de la horquilla, de la pérdida de impulso del subyacente o del cambio de volatilidad implícita. Validar cada bloque sobre idénticas observaciones y frente a un control que mantenga. No se ha probado esa descomposición.

