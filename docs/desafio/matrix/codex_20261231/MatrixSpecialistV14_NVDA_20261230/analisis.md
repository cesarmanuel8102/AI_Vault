# Matrix Specialist V14 · NVDA

**Decisión del ensayo. Conservar V13-A como referencia de investigación.** Ninguna de las 15 combinaciones de V14 mejora el neto base del tramo principal. El control de entradas ABC y la simulación completa ABCD reducen algo el drawdown entre cierres. Mantienen la misma peor pérdida. No se justifica sustituir V13-A ni pasar a operativa real.

## Qué se probó
Se fijaron reglas en [el protocolo](../PROTOCOLO.md) tras la confrontación de cuatro revisores y [el fallo del juez](../COMITE.md). Se corrigió antes de ejecutar que el entrenamiento del detector de salida no admitiera minutos sin datos válidos de señal. Se guardó el signo antes de redondear los pronósticos de entrada. El control de espera fija solo exige liquidez. Código y protocolo identificados en los recibos de QC.

- **A** escanea cada minuto desde una oportunidad admitida por V13-A y hasta 15 minutos después. Acepta la primera estimación neta positiva con liquidez. El contrato queda congelado. Si la compra al minuto siguiente falla, no se reintenta.
- **B** añade interacciones de retorno orientado con desequilibrio de volumen y con fortaleza relativa frente a SMH, volatilidad realizada con implícita y extrínseco relativo con tiempo restante. Variables estandarizadas exclusivamente con entrenamiento previo.
- **C** añade retorno orientado, fortaleza frente a SMH, volatilidad realizada y volumen firmado a 5, 10, 15 y 30 minutos. B usa como ingredientes cuatro de las magnitudes a 15 minutos. Las aportaciones pueden solaparse.
- **D** decide en sombra en el minuto +59 si aplazar la salida de +60 a +75. Predice el incremento en dólares de esperar, en función de la trayectoria de liquidación, retroceso, pendientes y horquilla. Exige todos los minutos previos desde la compra.
- **Regresión común.** Con A, B o C se pronostica el neto a +60 mediante ridge con regularización 0,1, usando como base tipo, prima, volatilidad implícita, extrínseco relativo, minutos restantes, hora y costes. Sin A solo se decide en el origen. El control Ridge_t permite aislar el cambio de modelo. D sola conserva las entradas de V13-A. Reajuste trimestral con ocho trimestres previos como máximo, 100 ventanas distintas como mínimo y una unidad de peso total por ventana, incluidas oportunidades cotizadas que la base habría descartado. Sin modelo se conserva la referencia.
- **Alcance.** Las ventanas nacen a las 10:15, 12:15 o 14:15 de Nueva York. El escáner no crea nuevas ventanas durante el resto del día. Se prueban calls, puts o strangles de NVDA en los mismos contratos de V13-A, según vencimiento disponible. La referencia es la versión T-A de Specialist V13 sobre V10-C.

## Lectura económica 2022–2026
En las 3.730 observaciones del modelo base, 2.651 ventanas dieron precio candidato para el estudio amplio. V13-A admitió 94 y las 94 reprodujeron contrato, desembolso, precio de entrada, precio de salida, plazo, neto y estrés del ensayo anterior. Sobre 10.000 USD iniciales, V13-A obtuvo 6.051 USD antes de fricción, menos 698 de horquillas y 246 de comisiones, para 5.107 netos. Las ganancias se concentraron en 2022–2024, con 4.661 USD. Los dos años siguientes aportaron 446 en conjunto. ABCD dejó −352 en esos dos últimos años.

### Por qué la combinación perdió terreno
| Paso | Diferencia USD | Saldo acumulado de ganancias USD |
|---|---:|---:|
| V13-A | — | 5.107 |
| Omitir 15 ganadoras | −2.485 | 2.622 |
| Omitir 15 perdedoras | +706 | 3.328 |
| Esperar para comprar en 17 casos, conservando la hora de venta inicial | +166 | 3.494 |
| Desplazar también la hora de venta para mantener +60 | +31 | 3.525 |
| D en sombra sobre ABC, 17 extensiones | +118 | 3.643 |

Los 17 retrasos selectivos a salida fija dieron ocho mejoras, siete deterioros y dos empates. Dos entradas de julio de 2026 explican 134 de los 166 USD. La extensión de ABC depende de una sola put del 19 de abril de 2024 que aportó 410 USD adicionales. Sin ella, prolongar restó 292 USD. D sola activó 27 extensiones y restó 5 USD. Extender siempre a +75 dejó 3.442 USD y elevó el drawdown a 7,00%. Esperar siempre 15 minutos dejó 1.922 USD en 91 operaciones. Ninguna de esas esperas incondicionales supera la referencia.

El contraste principal ABC pierde 1.582 USD contra V13-A. El intervalo descriptivo pareado del 95% por meses va de −3.216 a −298 USD. Bajo costes dobles el diferencial es −1.285,50 USD. Su intervalo simultáneo de 95% ajustado por las quince comparaciones va de −4.637,50 a +2.066,50 USD. No se demuestra superioridad. Los intervalos usan 30.000 remuestreos de meses completos, incluidos los meses sin operaciones. No corrigen todo el historial de búsqueda entre versiones.

## Qué significa predecir
Se pronostica si la estructura de opciones dejará dinero después de costes. El acierto direccional de la acción sería otra métrica. Para aislar la predicción, se compara en el instante original sobre las mismas 92 entradas con ambos modelos disponibles. El pronóstico anterior es el componente de valor a 60 minutos de V12-ABCD sobre el que opera V13-A. El filtro de V13-A también evalúa otros horizontes, aunque siempre liquida a +60. La AUC resume si se asigna una puntuación mayor a una ganadora que a una perdedora. 0,50 corresponde al azar en esa comparación.

| Modelo en el origen | Signo correcto | Error absoluto medio USD | AUC |
|---|---:|---:|---:|
| Referencia V13-A | 51,09% | 114,83 | 0,566 |
| Ridge común | 59,78% | 114,72 | 0,565 |
| B | 52,17% | 115,09 | 0,535 |
| C | 56,52% | 118,60 | 0,549 |
| B+C, pronóstico de ABC en el origen | 55,43% | 120,17 | 0,536 |

B+C acierta cuatro signos adicionales, pero el error medio crece 5,34 USD y la AUC baja. El intervalo mensual del 95% del cambio de error va de −1,87 a +14,07 USD. Pasar de 81 pronósticos positivos a 45 con 44 ganancias efectivas explica por qué importa distinguir el umbral de decisión de la capacidad de ordenar. El 59,78% del ridge solo al origen se traduce en 43 operaciones y 3.220 USD. D acierta el signo de la extensión en 50% de 92 casos de referencia y 53,23% de 62 casos de ABC. AUC respectivas de 0,347 y 0,414.

## Condiciones
Capital nominal independiente de 10.000 USD por política. Una unidad por pata. Presupuesto inicial por estructura de hasta 1.000 USD con comisión. Compra al ask del minuto siguiente a la decisión y venta al bid desde el objetivo contado respecto a la señal. Ambos lados con tamaño disponible, horquilla al comprar de hasta 10% del punto medio. 1 USD por lado y pata. Estrés resta además las mismas comisiones y semihorquillas. Efectivo al 0%. El drawdown entre cierres no mide la caída intraposición. El algoritmo calcula libros simulados dentro de LEAN con cotizaciones por minuto, sin órdenes nativas. No garantiza ejecución simultánea de las patas, fiscalidad, impacto ni resultado realizable.


