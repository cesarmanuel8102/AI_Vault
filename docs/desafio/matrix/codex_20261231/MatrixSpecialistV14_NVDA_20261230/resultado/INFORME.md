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



## 2022–28 de diciembre de 2026

[Backtest QC b214846982694b32781456dd1d0b4553](https://www.quantconnect.com/project/41950248/b214846982694b32781456dd1d0b4553) · [Datos de la simulación](../V14.datos) · [Operaciones](V14/operaciones.csv) · [Comparación e intervalos](V14/comparacion.csv) · [Predicción](V14/prediccion.csv) · [Atribución](V14/atribucion.csv)

3730 observaciones originales, 3730 etiquetas del subyacente, 2651 candidatas cotizadas, 94 ventanas admitidas por V13-A, 92 pronósticos comunes. Neto, diferencia, peor resultado individual y estrés en USD. Los resultados de D son escenarios en sombra. El porcentaje ganador se calcula solo con compras ejecutadas.

| Política | Ops. | Ganadoras | % ganador | Neto | Δ V13-A | Peor | DD % | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13-A | 94 | 45 | 47,87 | 5.107 | 0 | −202 | 3,70 | 4.163,00 |
| A | 48 | 25 | 52,08 | 2.922 | −2.185 | −202 | 2,14 | 2.412,00 |
| B | 42 | 21 | 50,00 | 1.843 | −3.264 | −202 | 3,01 | 1.423,00 |
| AB | 49 | 25 | 51,02 | 1.920 | −3.187 | −202 | 2,92 | 1.466,50 |
| C | 44 | 24 | 54,55 | 3.103 | −2.004 | −202 | 3,00 | 2.669,50 |
| AC | 67 | 32 | 47,76 | 4.120 | −987 | −202 | 3,34 | 3.459,00 |
| BC | 47 | 25 | 53,19 | 3.633 | −1.474 | −202 | 3,38 | 3.136,50 |
| ABC | 64 | 31 | 48,44 | 3.525 | −1.582 | −202 | 3,32 | 2.877,50 |
| D | 94 | 44 | 46,81 | 5.102 | −5 | −202 | 3,93 | 4.165,50 |
| AD | 48 | 25 | 52,08 | 3.042 | −2.065 | −202 | 3,07 | 2.531,50 |
| BD | 42 | 21 | 50,00 | 2.008 | −3.099 | −202 | 3,70 | 1.586,50 |
| ABD | 49 | 25 | 51,02 | 2.110 | −2.997 | −202 | 3,20 | 1.655,00 |
| CD | 44 | 24 | 54,55 | 2.829 | −2.278 | −202 | 3,19 | 2.400,50 |
| ACD | 67 | 32 | 47,76 | 3.796 | −1.311 | −202 | 3,85 | 3.131,00 |
| BCD | 47 | 25 | 53,19 | 3.769 | −1.338 | −202 | 3,57 | 3.270,00 |
| ABCD | 64 | 31 | 48,44 | 3.643 | −1.464 | −202 | 3,51 | 2.993,50 |

### Controles aritméticos sobre la misma cinta

| Política | Ops. | Ganadoras | % ganador | Neto | Δ V13-A | Peor | DD % | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ridge_t | 43 | 25 | 58,14 | 3.220 | −1.887 | −202 | 2,13 | 2.765,50 |
| Espera15 | 91 | 45 | 49,45 | 1.922 | −3.185 | −305 | 5,96 | 1.099,50 |
| A_fija | 48 | 25 | 52,08 | 2.902 | −2.205 | −202 | 2,14 | 2.386,50 |
| ABC_fija | 64 | 30 | 46,88 | 3.494 | −1.613 | −202 | 3,32 | 2.832,50 |
| Base75 | 94 | 43 | 45,74 | 3.442 | −1.665 | −319 | 6,99 | 2.495,50 |
| ABC75 | 64 | 27 | 42,19 | 1.775 | −3.332 | −297 | 6,94 | 1.105,50 |
| Cash | 0 | 0 | — | 0 | −5.107 | — | 0,00 | 0,00 |

## 2019–2021

[Backtest QC 12231649dd9d748b5ae1d5aecb286322](https://www.quantconnect.com/project/41950641/12231649dd9d748b5ae1d5aecb286322) · [Datos de la simulación](../ANT.datos) · [Operaciones](ANT/operaciones.csv) · [Comparación e intervalos](ANT/comparacion.csv) · [Predicción](ANT/prediccion.csv) · [Atribución](ANT/atribucion.csv)

2094 observaciones originales, 2093 etiquetas del subyacente, 1181 candidatas cotizadas, 21 ventanas admitidas por V13-A, 14 pronósticos comunes. Neto, diferencia, peor resultado individual y estrés en USD. Los resultados de D son escenarios en sombra. El porcentaje ganador se calcula solo con compras ejecutadas.

| Política | Ops. | Ganadoras | % ganador | Neto | Δ V13-A | Peor | DD % | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13-A | 15 | 3 | 20,00 | −898 | 0 | −344 | 11,64 | −1.163,00 |
| A | 5 | 1 | 20,00 | −569 | 329 | −236 | 5,96 | −666,50 |
| B | 1 | 1 | 100,00 | 29 | 927 | 0 | 0,00 | 22,00 |
| AB | 4 | 1 | 25,00 | −470 | 428 | −197 | 4,98 | −557,00 |
| C | 5 | 1 | 20,00 | −636 | 262 | −344 | 6,63 | −680,50 |
| AC | 8 | 2 | 25,00 | −650 | 248 | −344 | 6,77 | −810,50 |
| BC | 4 | 2 | 50,00 | −343 | 555 | −344 | 5,67 | −412,50 |
| ABC | 7 | 2 | 28,57 | −616 | 282 | −344 | 6,43 | −768,50 |
| D | 15 | 5 | 33,33 | 87 | 985 | −257 | 6,74 | −223,50 |
| AD | 5 | 1 | 20,00 | −570 | 328 | −237 | 5,97 | −667,00 |
| BD | 1 | 1 | 100,00 | 29 | 927 | 0 | 0,00 | 22,00 |
| ABD | 4 | 1 | 25,00 | −468 | 430 | −197 | 4,96 | −555,50 |
| CD | 5 | 1 | 20,00 | −550 | 348 | −257 | 5,77 | −597,00 |
| ACD | 8 | 2 | 25,00 | −564 | 334 | −257 | 5,91 | −727,00 |
| BCD | 4 | 2 | 50,00 | −257 | 641 | −257 | 4,83 | −329,00 |
| ABCD | 7 | 2 | 28,57 | −528 | 370 | −257 | 5,55 | −683,00 |

### Controles aritméticos sobre la misma cinta

| Política | Ops. | Ganadoras | % ganador | Neto | Δ V13-A | Peor | DD % | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ridge_t | 2 | 1 | 50,00 | −207 | 691 | −236 | 2,35 | −223,00 |
| Espera15 | 16 | 6 | 37,50 | 568 | 1.466 | −332 | 4,63 | 250,50 |
| A_fija | 5 | 1 | 20,00 | −537 | 361 | −236 | 5,64 | −599,50 |
| ABC_fija | 7 | 2 | 28,57 | −586 | 312 | −344 | 6,13 | −703,00 |
| Base75 | 15 | 5 | 33,33 | 322 | 1.220 | −257 | 6,60 | −3,00 |
| ABC75 | 7 | 3 | 42,86 | 397 | 1.295 | −257 | 4,87 | 262,00 |
| Cash | 0 | 0 | — | 0 | 898 | — | 0,00 | 0,00 |

## Verificación en el tramo antiguo

Entre 2019 y 2021 hubo una observación sin etiqueta completa del subyacente, también ausente en V13. En seis de las 21 ventanas de V13-A falló la compra bajo las condiciones fijadas. El resultado reproduce las 15 operaciones originales. En B y BD el peor quebranto fue cero porque solo se ejecutó una ganadora de 29 USD. De los 14 pronósticos comunes solo dos acabaron positivos. Predecir siempre pérdida habría acertado el 85,71%. El 78,57% de B+C no supera esa regla trivial. La muestra impide extrapolar.

D sobre la referencia mejora seis de ocho extensiones y aporta 985 USD. Termina en +87 USD con costes base y −223,50 con costes dobles. Esperar incondicionalmente hasta +75 obtiene +322 USD en el mismo tramo. En 2022–2026, D sobre la referencia mejora cuatro de 27 y empeora 23. Sobre ABC mejora dos de tres en el tramo antiguo y tres de 17 en el reciente. Las diferencias entre periodos desaconsejan elegir retrospectivamente el que favorezca una hipótesis.

## Dictamen y siguiente prueba

[Revisión adversarial completa](../FALLO.md). No hay señal suficiente para ajustar el tamaño ni para sustituir V13-A. La propia referencia pierde en el periodo antiguo. El único contraste propuesto para datos inéditos es separar la mejora del precio de compra de la eliminación de oportunidades. Sobre el mismo contrato y las mismas ventanas, evaluar compra inmediata, espera decidida con información contemporánea y abstención. Cerrar siempre a t+60. Congelar reglas antes del periodo nuevo. Medir el beneficio por ventana incluyendo las abstenciones, la fricción doble y el efecto de retirar la mejor jornada. Es una propuesta pendiente.

## Trazabilidad

Los controles de V13-A se conciliaron operación por operación en ambos tramos. El código Python verificó los archivos y los totales del algoritmo. Una segunda implementación en JavaScript reconstruyó los 16 saldos por tramo desde los registros, incluyendo comisiones, estrés y drawdown. No hubo cierres demorados en las carteras comparadas. Ocho pruebas locales superadas. [Guía de reproducción](../README.md) y [gráfico interactivo](NVDA_V14.html). Las dos ventanas ya habían sido exploradas. El ajuste usa solo trimestres anteriores y no equivale a validación prospectiva independiente.

