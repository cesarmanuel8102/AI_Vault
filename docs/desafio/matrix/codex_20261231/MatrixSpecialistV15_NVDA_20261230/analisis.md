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

