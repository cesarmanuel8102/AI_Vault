# NVDA · Matrix Specialist V15
## La pregunta que cambia la decisión

¿Se puede aprovechar mejor el movimiento sin predecir la ganancia exacta? La V15 mantiene las oportunidades, contratos y tamaños de V13-A y actúa sobre la hora de compra y liquidación. V14 se refiere a su combinación completa ABCD. [Protocolo congelado](../PROTOCOLO.md) · [Comité previo](../COMITE.md) · [Debate posterior y juez](../FALLO.md) · [Gráfico de políticas y costes](NVDA_V15.html).

El ensayo se ejecutó en dos proyectos de QuantConnect. Cada cartera parte de 10.000 USD, con una estructura simultánea, una unidad por pata y hasta 1.000 USD de desembolso. Se simula al ask para comprar y bid para vender en barras de minuto sin rellenar, con tamaño observable y horquilla máxima del 10% del punto medio en la compra. Comisión supuesta de 1 USD por contrato por lado. Estrés vuelve a cargar comisiones y semihorquilla. El efectivo no devenga interés. Son libros simulados dentro de LEAN, sin órdenes nativas. No acreditan llenado real, simultaneidad de las patas ni fidelidad de la tarifa a una cuenta concreta. Drawdown entre cierres, sin medir caída intraposición.

### Qué se comparó
- A compara el ask de las mismas patas con el observado cinco minutos antes de la señal. Si subió, retrasa cinco minutos la compra. Si faltan datos conserva la hora de referencia.
- B liquida si la pérdida empeora y NVDA confirma deterioro. Evalúa cada cinco minutos entre +25 y +55.
- C liquida si aún hay beneficio pero retroceden a la vez el bid y el movimiento favorable de NVDA en dos bloques seguidos. Evalúa de +30 a +55.
- D solo mantiene después de +60 con beneficio y avance simultáneo de prima y subyacente. Revalida en +64 y +69, con salida máxima objetivo +75. La primera salida de B o C prevalece.
- Las reglas se orientan por lado para calls y puts. En strangles importa cuánto se aleja NVDA del precio original, con orientación congelada al evaluar la prolongación. El minuto t es el origen de la señal. La compra normal es t+1, la demorada t+6 y la venta de referencia t+60 en ambos casos. La comparación respeta que demorar la compra reduce el tiempo expuesto.

## Atribución económica en 2022–2026

El control sencillo de comprar siempre en +6 y vender en +60 obtuvo 5.721 USD frente a 5.107 de V13-A. Las 94 órdenes hipotéticas encontraron precio en ambas políticas. La demora redujo el desembolso en 52 casos, lo aumentó en 39 y empató en tres. Del diferencial de 614 USD, 310 vienen de una put el 19 de abril de 2024. El efecto por tipo fue +422 en puts, +222 en strangles y −30 en calls. La mejora fue de 49 USD en 2025 y 2026 juntos. El intervalo del 95% por meses del cambio frente a V13-A va de −221 a +1.566 USD. Con doble fricción la ventaja es 617 USD, intervalo −225,50 a +1.571 USD. Es un control prometedor con incertidumbre amplia.

La regla A solo retrasó 39 compras. Ahorró en 19, encareció 19 y empató una. Subió el beneficio en 373 USD y empeoró el DD en 0,77 puntos porcentuales. Su intervalo de mejora base va de −331 a +1.237 USD. El control incondicional le gana 241 USD. En los ocho contrastes de añadir cada factor a las demás combinaciones, A mejora siete. B, C y D pierden en los ocho cada una. Los contrastes comparten la muestra.

| Cambio de la cartera completa frente a V13-A | Casos | Aporte USD |
|---|---:|---:|
| Compra más tarde por A | 39 | +373 |
| Venta por B en vez de +60 | 59 | −736 |
| Venta por C en vez de +60 | 10 | −1.366 |
| Venta por D en vez de +60 | 6 | −80 |
| Diferencia completa | 94 ventanas | −1.809 |

La columna de casos incluye cambios de compra y venta en una misma ventana. Las 19 posiciones restantes se cerraron en +60. La combinación completa ganó 857 USD sobre las perdedoras originales pero cedió 2.666 USD sobre las ganadoras. Convirtió 14 ganadoras en perdedoras y rescató dos. Su peor pérdida bajó de 202 a 109 USD, aunque la sucesión de resultados dejó algo más de drawdown. La diferencia bajo estrés fue −1.801,50 USD, con banda ajustada de −4.245 a +642 USD. No supera el criterio de adopción.

### Capacidad predictiva y máximos

La previsión original de beneficio no se cambia en V15. Sobre la misma base recalculada de 92 casos, la estimación de V13-A acertó el signo en 51,09% y el modelo B+C de V14 al origen en 55,43%. La nueva capacidad que se examina es prever **qué acción mejora el resultado**. El porcentaje ganador de las operaciones mide una cosa distinta.

- En 91 compras con coste distinto, A eligió la alternativa más barata 39 veces (42,86%), igual que comprar inmediatamente. En tres de las 94 ventanas faltó el ask previo comparable. En la prueba binaria comprar siempre más tarde acertó en 52 de 91.
- En el dilema +60 o +75, con 93 precios distintos, cerrar siempre en +60 acierta 70,97%. V14-D logra 50,54% y el primer voto D de V15 55,91%. Al ejecutar las revalidaciones, D sola mejora cuatro de las 22 extensiones, empata una y empeora 17.
- La combinación ABCD cambia la acción en 84 de 94 ventanas, con 42 mejoras y 42 deterioros. V14 cambió 62, con 28 mejoras, incluyendo sus abstenciones. Las decisiones que cambian difieren entre versiones. Entre compras compartidas con V13-A, V14 cambió 32 y mejoró 13.
- B sola acierta en 34 de 63 cambios pero pierde 757 USD. C sola aumenta el porcentaje ganador hasta 51,06% pero resta 1.055 USD. El 23 de febrero de 2024, un strangle pasó de 1.239 USD de ganancia a 305 con C. Un retroceso intermedio resultó compatible con una expansión posterior.

En las 94 trayectorias completas, la diferencia mediana entre el mejor bid desde +2 hasta +60 y el bid de +60 fue 55,50 USD. Desde +60 hasta +75 fue 12,50 USD. La primera cifra puede incluir cotizaciones aún en pérdida. Son máximos conocidos después del hecho, incompatibles entre sí como salidas simultáneas. No se suman, ni se usaron como pronóstico ni representan dinero recuperable demostrado.

## Reconocer patrones de agotamiento

Análisis adicional solicitado tras el primer resultado. [Definición y limitaciones](../PATRONES.md) · [Episodios](V15/episodios.csv) · [Patrones](V15/patrones.csv) · [Prueba cronológica](V15/repeticiones.csv)

Ocho strangles 0DTE de la ventana de las 10:15 presentaron por primera vez en el minuto +30 una pérdida liquidable creciente y contracción del movimiento de NVDA. En todos, la salida B se ejecutó en +31. El 23 de diciembre de 2022 se habría cerrado por −9 USD en lugar de −79. El 22 de julio de 2026 se habría cerrado por −20 USD y se habría perdido una recuperación hasta +280. Cinco decisiones favorables aportaron 213 USD. Tres desfavorables restaron 499. El saldo diferencial de ese patrón fue −286 USD. Son ejemplos de la misma regla, no trayectorias idénticas.

Para cada regla de salida se buscó si en días previos había aparecido la misma combinación de regla, tipo de estructura, minuto relativo de decisión, hora de la señal y días al vencimiento. La predicción fue el signo mayoritario de la mejora observada en sus antecedentes. Hubo 97 activaciones individuales en 76 ventanas. Solo 51 tenían antecedentes, repartidas en 45 ventanas, con mediana de dos antecedentes. El reconocimiento específico acertó 31 de 51 (60,78%). Usar solo la mayoría histórica general de esa regla, sin distinguir contexto, acertó 29 de 51 (56,86%). La diferencia es de dos aciertos. La regla B aporta 18 de 35, C solo se repite una vez y D aporta 12 de 15. En D, mantener siempre la salida de +60 ya acertaba 13 de 15.

Este análisis utiliza efectos sobre el resultado observado en QC. Un acierto significa predecir correctamente si la intervención mejorará la salida frente a +60. Algunas ventanas están en varios diagnósticos, por lo que no procede sumarlos como cartera. La especificación adicional se eligió después de observar datos del primer periodo. Es exploratoria. La cinta no guarda el vector completo de cada minuto, de modo que no permite afirmar que las intensidades del retroceso, el volumen o la volatilidad implícita fueran iguales.

### Hipótesis pendiente para una prueba inédita
Modelar por separado las secuencias antes del retroceso y durante la recuperación. Registrar únicamente datos ya observables al decidir. Normalizar el movimiento de NVDA por volatilidad propia, el movimiento relativo por SMH, el retroceso del bid por horquilla, la respuesta de la opción por delta y el volumen por hora. Distinguir si el impulso se agota o si solo se ha encarecido temporalmente la salida. Etiquetar a posteriori si la alternativa mejoró frente a +60 después de costes. Incluir ejemplos parecidos con desenlaces opuestos, conservar fecha y familia, y congelar representación, reglas y prueba antes de acceder al periodo de confirmación. La etiqueta puede ser binaria. El importe ganado o cedido sigue siendo la medida del valor de la decisión. Esta propuesta queda sin validar.


## Periodo 2022 al 28 de diciembre de 2026

[QuantConnect 41951239 · df7848443397124011c63cf91670f4c2](https://www.quantconnect.com/project/41951239/df7848443397124011c63cf91670f4c2) · [Registro QC](../V15.datos)

[comparacion](V15/comparacion.csv) · [operaciones](V15/operaciones.csv) · [anual](V15/anual.csv) · [reglas](V15/reglas.csv) · [timing](V15/timing.csv) · [clasificacion](V15/clasificacion.csv) · [extremos](V15/extremos.csv) · [marginales](V15/marginales.csv) · [pareadas](V15/pareadas.csv) · [atribucion](V15/atribucion.csv)

| Política | Ops. | Acierto | Neto USD | Δ V13-A | Δ V14 | Peor USD | DD | Neto estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13-A | 94 | 47,87% | 5.107 | 0 | 1.464 | −202 | 3,70% | 4.163,00 |
| A | 94 | 48,94% | 5.480 | 373 | 1.837 | −189 | 4,48% | 4.536,50 |
| B | 94 | 35,11% | 4.350 | −757 | 707 | −190 | 3,48% | 3.418,00 |
| AB | 94 | 32,98% | 4.746 | −361 | 1.103 | −109 | 3,93% | 3.813,50 |
| C | 94 | 51,06% | 4.052 | −1.055 | 409 | −202 | 2,78% | 3.099,00 |
| AC | 94 | 50,00% | 4.114 | −993 | 471 | −189 | 3,58% | 3.169,00 |
| BC | 94 | 38,30% | 3.194 | −1.913 | −449 | −190 | 2,93% | 2.254,00 |
| ABC | 94 | 34,04% | 3.378 | −1.729 | −265 | −109 | 3,40% | 2.444,00 |
| D | 94 | 47,87% | 4.667 | −440 | 1.024 | −202 | 4,09% | 3.722,00 |
| AD | 94 | 47,87% | 4.955 | −152 | 1.312 | −189 | 5,51% | 4.011,00 |
| BD | 94 | 35,11% | 4.025 | −1.082 | 382 | −190 | 3,88% | 3.083,50 |
| ABD | 94 | 32,98% | 4.376 | −731 | 733 | −109 | 4,33% | 3.436,50 |
| CD | 94 | 51,06% | 3.902 | −1.205 | 259 | −202 | 3,16% | 2.952,50 |
| ACD | 94 | 48,94% | 3.879 | −1.228 | 236 | −189 | 4,60% | 2.938,00 |
| BCD | 94 | 38,30% | 3.114 | −1.993 | −529 | −190 | 3,32% | 2.171,50 |
| ABCD | 94 | 34,04% | 3.298 | −1.809 | −345 | −109 | 3,79% | 2.361,50 |
| V14 | 64 | 48,44% | 3.643 | −1.464 | 0 | −202 | 3,51% | 2.993,50 |

### Controles

| Política | Ops. | Acierto | Neto USD | Δ V13-A | Δ V14 | Peor USD | DD | Neto estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Espera5 | 94 | 52,13% | 5.721 | 614 | 2.078 | −183 | 3,58% | 4.780,00 |
| Inmediata30 | 94 | 42,55% | 2.026 | −3.081 | −1.617 | −176 | 5,28% | 1.119,50 |
| Espera5_30 | 94 | 41,49% | 2.640 | −2.467 | −1.003 | −98 | 3,60% | 1.736,50 |
| Inmediata75 | 94 | 45,74% | 3.442 | −1.665 | −201 | −319 | 6,99% | 2.495,50 |
| Espera5_75 | 94 | 48,94% | 4.056 | −1.051 | 413 | −299 | 5,68% | 3.112,50 |
| Cash | 0 | — | 0 | −5.107 | −3.643 | — | 0,00% | 0,00 |

## Periodo 2019 a 2021

[QuantConnect 41951567 · 60dc3c8a104b14d2c7d6fce66f5c586a](https://www.quantconnect.com/project/41951567/60dc3c8a104b14d2c7d6fce66f5c586a) · [Registro QC](../ANT.datos)

[comparacion](ANT/comparacion.csv) · [operaciones](ANT/operaciones.csv) · [anual](ANT/anual.csv) · [reglas](ANT/reglas.csv) · [timing](ANT/timing.csv) · [clasificacion](ANT/clasificacion.csv) · [extremos](ANT/extremos.csv) · [marginales](ANT/marginales.csv) · [pareadas](ANT/pareadas.csv) · [atribucion](ANT/atribucion.csv)

| Política | Ops. | Acierto | Neto USD | Δ V13-A | Δ V14 | Peor USD | DD | Neto estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13-A | 15 | 20,00% | −898 | 0 | −370 | −344 | 11,64% | −1.163,00 |
| A | 18 | 16,67% | −1.255 | −357 | −727 | −294 | 12,80% | −1.600,50 |
| B | 15 | 20,00% | −117 | 781 | 411 | −127 | 4,39% | −394,00 |
| AB | 18 | 22,22% | −395 | 503 | 133 | −197 | 5,78% | −763,00 |
| C | 15 | 20,00% | −788 | 110 | −260 | −344 | 11,52% | −1.058,00 |
| AC | 18 | 16,67% | −1.255 | −357 | −727 | −294 | 12,80% | −1.603,00 |
| BC | 15 | 20,00% | −7 | 891 | 521 | −127 | 4,35% | −289,00 |
| ABC | 18 | 22,22% | −395 | 503 | 133 | −197 | 5,78% | −765,50 |
| D | 15 | 20,00% | −921 | −23 | −393 | −344 | 11,67% | −1.189,50 |
| AD | 18 | 16,67% | −1.518 | −620 | −990 | −294 | 15,44% | −1.879,50 |
| BD | 15 | 20,00% | −142 | 756 | 386 | −127 | 4,40% | −421,50 |
| ABD | 18 | 22,22% | −660 | 238 | −132 | −197 | 6,60% | −1.043,00 |
| CD | 15 | 20,00% | −811 | 87 | −283 | −344 | 11,54% | −1.084,50 |
| ACD | 18 | 16,67% | −1.278 | −380 | −750 | −294 | 13,05% | −1.629,50 |
| BCD | 15 | 20,00% | −32 | 866 | 496 | −127 | 4,36% | −316,50 |
| ABCD | 18 | 22,22% | −420 | 478 | 108 | −197 | 5,78% | −793,00 |
| V14 | 7 | 28,57% | −528 | 370 | 0 | −257 | 5,55% | −683,00 |

### Controles

| Política | Ops. | Acierto | Neto USD | Δ V13-A | Δ V14 | Peor USD | DD | Neto estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Espera5 | 19 | 15,79% | −1.260 | −362 | −732 | −294 | 12,86% | −1.629,50 |
| Inmediata30 | 15 | 46,67% | −412 | 486 | 116 | −192 | 4,38% | −697,50 |
| Espera5_30 | 19 | 26,32% | −844 | 54 | −316 | −222 | 8,57% | −1.266,00 |
| Inmediata75 | 15 | 33,33% | 322 | 1.220 | 850 | −257 | 6,60% | −3,00 |
| Espera5_75 | 19 | 31,58% | −481 | 417 | 47 | −222 | 6,86% | −937,50 |
| Cash | 0 | — | 0 | 898 | 528 | — | 0,00% | 0,00 |

## Lo que se transfiere a 2019–2021 y lo que cambia
La demora fija ahorra 198 USD en las 14 compras posibles en ambos momentos. La cobertura cambia con cinco operaciones adicionales y una perdida respecto a V13-A. El cambio de composición resta 560 USD y el diferencial queda en −362. La regla A consigue +146 en sus compras compartidas, pero la composición resta 503 y el diferencial es −357. No se conoce al decidir qué órdenes encontrarán cotización futura. Filtrar retrospectivamente solo las comunes inflaría la valoración económica.

La combinación completa mejora 478 USD frente a V13-A pero pierde 420 USD y queda por debajo del efectivo. Bajo estrés pierde 793 USD. La regla B aislada ahorra 781 USD frente al cierre normal de esa ventana histórica, en contraste con los 757 USD que resta posteriormente. De las 21 señales antiguas, V13-A ejecuta 15. El análisis adicional del patrón encuentra solo tres repeticiones evaluables en este tramo, todas B. Los tres votos correctos coinciden con seguir B siempre. No es evidencia independiente de aprendizaje incremental.

## Decisión
Conservar V13-A como referencia experimental, sin promover ABCD ni adoptar retrospectivamente el mejor control. El patrón más prometedor para seguir estudiando es la compra más barata a cambio de menos tiempo de exposición. También merece investigación el coste de cortar grandes recuperaciones. Una política futura debería poder distinguir una mejor cotización de una pérdida de oportunidad sin utilizar información de ejecución futura. Es una hipótesis pendiente de prueba.

## Integridad
La cinta recalculada de V14 coincide con los registros originales de ambas ventanas, incluidas las etiquetas y las carteras. Se conciliaron las compras de V13-A y sus cierres en ambos proyectos. En el periodo antiguo hay 2.094 observaciones de origen y 2.093 etiquetas del subyacente, en concordancia con V14. La reconstrucción independiente JavaScript coincide con los 16 libros por periodo. Seis pruebas locales del motor aprobadas. Controles de tiempo fijo calculados a partir de los mismos registros de QC. Se verificó el gráfico para ambos tramos y costes. [Reproducción](../README.md).

Ambos historiales ya se habían examinado. El protocolo V15 se congeló antes de las corridas. Los máximos solo se calcularon para diagnóstico. Las bandas simultáneas remuestrean 30.000 veces meses completos y cubren los 15 contrastes de V15 contra V13-A, no todas las versiones históricas ni los controles. El análisis complementario de repetición se identifica por separado. Ninguna cifra constituye validación prospectiva.

