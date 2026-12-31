**Resultado económico.** Mantener V5-B como referencia experimental. Ninguna de las 15 variantes V8 ni los tres controles superó sus 4.886 USD. El saldo final de ABCD fue 13.024 USD, frente a 14.886 de V5-B y 10.000 en efectivo. El drawdown entre cierres aumentó 3,17 puntos porcentuales y la peor pérdida empeoró 17 USD. Entre 2025 y 2026, V8 aportó 308 USD frente a 343 de V5-B.

**¿Dónde se perdieron 1.862 USD?** El [registro de diferencias](atribucion.csv) permite separar tres vías que suman exactamente el deterioro.

- Las 20 entradas exclusivas de V8 ganaron en cinco casos y perdieron 774 USD en conjunto. Ya perdían 576,50 al valorar al punto medio. La horquilla costó 137,50 y las comisiones 60.
- Las 15 entradas eliminadas sumaban 343 USD a favor de V5-B. V8 evitó pérdidas por 335 y sacrificó ganancias por 678.
- En las 88 oportunidades compartidas, cambiar de estructura restó 745 USD. En 25 cambió el tipo y en cuatro más cambió el contrato. Por ejemplo, el 1 de septiembre de 2023 a las 10:15 de Nueva York, V5-B eligió un strangle que ganó 150 USD y V8 una call que perdió 219. [Transiciones](transiciones.csv).

**Más frecuencia.** C_media conservó las 103 entradas originales y añadió 227. Para esas 227 el modelo estimó en conjunto unos +2.739 USD después de costes al decidir. Cerraron con −1.202 USD a precio medio, −582 de comisiones y −1.165 por horquilla, total −2.949. El error entre expectativa y resultado incluye el paso del minuto de selección al minuto de compra y los errores del modelo. Incluso con fricción cero al punto medio, esas entradas adicionales habrían reducido el beneficio de la muestra. No se debe extrapolar ese resultado como certeza a otra ventana.

**Selección de contratos.** D cambió cinco de las 103 estructuras. La mejora estimada de valor esperado en conjunto era 9,86 USD, frente a una diferencia realizada de −51 USD. La restricción adicional de prima y delta reprodujo el resultado de V5-B. Hay pocos pares para juzgar el criterio de ordenación.

**Interpretación.** El resultado histórico de los 44 strangles de V8 (+1.552 USD) no prueba que convenga forzar más strangles. Los 11 cambios de call o put a strangle costaron 913 USD en fechas comunes. Esta comparación evita confundir el instrumento con las oportunidades en las que se utiliza.

**Pronóstico.** El acierto de dirección bajó del 51,80 % al 51,47 % sobre el mismo universo, 12 aciertos menos. Intervalo simultáneo del 95 % para el cambio de −2,91 a +2,27 puntos porcentuales. El error de magnitud pasó de 37,769 a 37,733 pb. El valor de la mejora es incierto y no compensa la caída económica. El intervalo del neto incremental de ABCD contra V5-B va de −4.581 a +857 USD. La prueba tampoco permite garantizar que V5-B supere al efectivo a futuro.
