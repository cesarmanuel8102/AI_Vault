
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

