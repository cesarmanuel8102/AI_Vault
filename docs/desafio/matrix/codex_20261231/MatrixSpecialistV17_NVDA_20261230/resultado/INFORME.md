# Matrix Specialist V17 · NVDA
## Veredicto
**Descartar la confirmación anticipada de V17.** La regla B+C estaba designada como prueba principal. Definió 43 ventas anticipadas y replicó V16 una por una en las 94 operaciones de 2022 al 28 de diciembre de 2026. Dejó 4.420 USD, 687 menos que V13-A y 1.301 menos que esperar cinco minutos para comprar y cerrar en +60. Con la compra retrasada idéntica, B+C dejó 4.934 USD, 787 menos que los 5.721 de esa referencia. V17 redujo el drawdown de cierre a cierre frente a la espera fija, pero perdió más en su peor operación. La espera es el mejor control del tramo reciente y aún necesita confirmación futura.

[Comparación interactiva](NVDA_V17.html) · [Protocolo](../PROTOCOLO.md) · [Comité previo](../COMITE.md) · [Dictamen](../FALLO.md) · [Reproducción](../README.md)

## Qué se probó
Misma selección y contratos de V13-A. Tres compras en paralelo para cada política de venta. Principal con la compra de V16 que retrasó nueve de las 94 entradas, dos controles que intentan siempre comprar a +1 o +6. El reloj cuenta desde la señal. La espera fija compra cinco minutos después de la referencia y conserva la salida del minuto 60. Quedan 54 minutos de posición si los precios llegan a tiempo.

La primera alerta de V16 a +29 o +44 se confirma si el clasificador asigna más de 0,50 a que el próximo bid conjunto supere al de +60. Si no se confirma, se mantiene a +60. Las probabilidades se calcularon en el reloj del backtest. Los resultados posteriores solo se incorporan en trimestres siguientes. La comparación principal mantiene la entrada de V16, incluidos sus casos sin compra. La columna de acierto económico indica el porcentaje de operaciones de saldo positivo.

- **B** descompone el cambio del bid desde la señal en tiempo, movimiento de NVDA, volatilidad implícita y semihorquilla. Es una atribución condicionada al modelo y al orden de revaloración. La suma ya está en el núcleo y puede cambiar la regularización efectiva.
- **C** mide distancia al máximo y rebote desde el mínimo del bid de la posición en 15 minutos.
- **A** mide impulso de SPY y QQQ, fuerza sectorial de SMH y turbulencia de QQQ.
- **D** permite que los coeficientes cambien en un régimen de volatilidad alta de NVDA, con penalización doble. El núcleo común controla estructura, hora, tiempo al vencimiento, prima relativa y cambio del bid.

## Por qué no funcionó en 2022–2026
En las 43 primeras alertas, V17-BC estimó de 50,84 % a 73,15 % de probabilidad de mejorar la venta. En las 23 favorables su media fue 62,39 % y en las 20 perjudiciales 62,19 %. Confirmar todo consigue 53,49 % de acierto al decidir la venta y 50 % de acierto equilibrado. El acierto económico de la cartera fue 42/94, 44,68 %. Son tres preguntas distintas.

El ahorro medio fue 29,83 USD frente al sacrificio medio de 73,65. Para compensar ese desequilibrio, manteniendo esas medias, se habría necesitado acertar un 71,2 % de las ventas. Esta cuenta retrospectiva ilustra la asimetría y no se usó como filtro. Las 23 mejoras sumaron 686 USD y los 20 deterioros restaron 1.473 USD. Se rescataron dos ganadoras y se perdieron cinco frente a +60 con idénticas compras. El efecto fue negativo en calls (−165), puts (−213) y strangles (−409). Las mismas operaciones pagaron 246 USD en comisiones por política. La diferencia aparece en los bids de venta.

El strangle 210/205 del 22 de julio de 2026 pasó de +288 USD al minuto 60 a −13 al anticipar la venta. El 490/485 del 5 de enero de 2024 pasó de +297 a +65. Incluso eliminando ambas diferencias, las ventas anticipadas cuestan 254 USD. ABCD vetó una sola alerta el 10 de agosto de 2023, convirtiendo +313 en +283.

### ¿Había una señal aunque las decisiones coincidieran?
Diagnóstico posterior de ordenación sin cambiar ningún umbral. El área bajo la curva ROC compara pares favorables y desfavorables. 0,50 indica ausencia de ordenación. Con 23 frente a 20 casos hay mucha incertidumbre. B dio 0,472, C 0,550, B+C 0,489, ABCD 0,446 y núcleo 0,524. C mejoró ligeramente el Brier de 0,2577 a 0,2557. B+C marcó 0,2575 y no mejoró el acierto equilibrado. Sobre 1.012 primeras alertas fuera de cartera, B+C confirmó 1.001, con acierto equilibrado 50,14 % y Brier 0,2394 frente a 0,2381 del núcleo. En las 4.855 preguntas comunes fuera de cartera, incluidas las que no activaron alerta, pasó de 53,21 % a 52,59 % de acierto equilibrado. Son preguntas correlacionadas, con un máximo de dos por ventana. No se sumaron como beneficio.

Con comisiones y semihorquillas dobles, B+C deja 3.502,50 USD frente a 4.780 de la espera fija. Diferencia −1.277,50, banda simultánea histórica al 95 % de −2.527 a −28 USD sobre los 16 modelos y cinco comparaciones. Frente a mantener +60 con compra V16, diferencia −764 y banda de −2.013,50 a +485,50. Se remuestrearon 30.000 veces los meses, incluidos meses sin operaciones. La banda es condicional a esta selección de periodo, señales y modelos. No cubre la investigación acumulada de versiones anteriores. La regla incumple el criterio económico y de discriminación.

[43 alertas, probabilidades y resultados por operación](V17/alertas.csv) · [Comparación de las tres compras](V17/comparacion.csv) · [Atribución](V17/atribucion.csv) · [Predicción](V17/prediccion.csv) · [Intervalos](V17/intervalos.csv) · [Resultados por año](V17/anual.csv)



## Resultados en QuantConnect por periodo

Las tablas presentan importes netos de los libros simulados con cotizaciones dentro de LEAN. Estrés significa duplicar las comisiones y las semihorquillas. DD es la profundidad porcentual máxima de cierre a cierre. Capital inicial independiente de 10.000 USD, una unidad por pata. Efectivo sin remunerar equivale a cero en cada periodo.

### 2022 al 28 de diciembre de 2026

[QC 41953687 · b4dbb61b8bd17b7bb4b253946594c2c2](https://www.quantconnect.com/project/41953687/b4dbb61b8bd17b7bb4b253946594c2c2) · 94 ventanas admitidas y 2557 restantes. [Operaciones](V17/operaciones.csv) · [Comparación](V17/comparacion.csv) · [Atribución](V17/atribucion.csv) · [Predicción](V17/prediccion.csv) · [Entrenamiento](V17/entrenamiento.csv)

|Modelo|Ops.|Acierto %|Neto USD|Δ V13-A|Δ espera|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|V13-A|94|47,87|5 107|0|−614|−202|3,70|4 163|0|
|Espera5|94|52,13|5 721|614|0|−183|3,58|4 780|0|
|V16|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|Compra16_60|94|47,87|5 207|100|−514|−202|3,70|4 266,5|0|
|B|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|C|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|BC|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|A|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|D|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|Comun|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|AB|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|AC|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|ABC|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|AD|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|BD|94|44,68|4 390|−717|−1 331|−202|3,33|3 472,5|42|
|ABD|94|44,68|4 390|−717|−1 331|−202|3,33|3 472,5|42|
|CD|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|ACD|94|44,68|4 420|−687|−1 301|−202|3,33|3 502,5|43|
|BCD|94|44,68|4 390|−717|−1 331|−202|3,33|3 472,5|42|
|ABCD|94|44,68|4 390|−717|−1 331|−202|3,33|3 472,5|42|

|Compra|Salida|Ops.|Acierto %|Neto USD|Δ vs. +60 con igual compra|Peor USD|DD %|
|---|---|---:|---:|---:|---:|---:|---:|
|Compra16|BC|94|44,68|4 420|−787|−202|3,33|
|Compra16|ABCD|94|44,68|4 390|−817|−202|3,33|
|Compra1|BC|94|44,68|4 320|−787|−202|3,33|
|Compra1|ABCD|94|44,68|4 290|−817|−202|3,33|
|Compra6|BC|94|47,87|4 934|−787|−183|3,22|
|Compra6|ABCD|94|47,87|4 904|−817|−183|3,22|

SHA256 de la cinta `6b90bba43e10cba48fbf883fbbd67f3078007a0767ef9b6aa90af6b0c985de37`.

### 2019–2021

[QC 41954120 · f584a843b0c7a277fab79b04e051b6fc](https://www.quantconnect.com/project/41954120/f584a843b0c7a277fab79b04e051b6fc) · 21 ventanas admitidas y 1160 restantes. [Operaciones](ANT/operaciones.csv) · [Comparación](ANT/comparacion.csv) · [Atribución](ANT/atribucion.csv) · [Predicción](ANT/prediccion.csv) · [Entrenamiento](ANT/entrenamiento.csv)

|Modelo|Ops.|Acierto %|Neto USD|Δ V13-A|Δ espera|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|V13-A|15|20,00|−898|0|362|−344|11,64|−1 163|0|
|Espera5|19|15,79|−1 260|−362|0|−294|12,86|−1 629,5|0|
|V16|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|Compra16_60|15|20,00|−867|31|393|−344|11,34|−1 120|0|
|B|15|40,00|−399|499|861|−344|6,89|−679|6|
|C|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|BC|15|40,00|−399|499|861|−344|6,89|−679|6|
|A|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|D|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|Comun|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|AB|15|40,00|−399|499|861|−344|6,89|−679|6|
|AC|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|ABC|15|40,00|−399|499|861|−344|6,89|−679|6|
|AD|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|BD|15|40,00|−399|499|861|−344|6,89|−679|6|
|ABD|15|40,00|−399|499|861|−344|6,89|−679|6|
|CD|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|ACD|15|40,00|−759|139|501|−344|7,86|−1 034|7|
|BCD|15|33,33|−511|387|749|−344|7,91|−790,5|5|
|ABCD|15|40,00|−399|499|861|−344|6,89|−679|6|

|Compra|Salida|Ops.|Acierto %|Neto USD|Δ vs. +60 con igual compra|Peor USD|DD %|
|---|---|---:|---:|---:|---:|---:|---:|
|Compra16|BC|15|40,00|−399|468|−344|6,89|
|Compra16|ABCD|15|40,00|−399|468|−344|6,89|
|Compra1|BC|15|40,00|−430|468|−344|7,19|
|Compra1|ABCD|15|40,00|−430|468|−344|7,19|
|Compra6|BC|19|21,05|−872|388|−297|8,99|
|Compra6|ABCD|19|21,05|−872|388|−297|8,99|

SHA256 de la cinta `23b7b5f921f313a6386ce9c24c6f0e2732564f1708e92f0992668439257ea1df`.

### Abril de 2016–2018

[QC 41954363 · 452ac233b5fd4ea09d69c24cf3a97037](https://www.quantconnect.com/project/41954363/452ac233b5fd4ea09d69c24cf3a97037) · 33 ventanas admitidas y 912 restantes. [Operaciones](HIST/operaciones.csv) · [Comparación](HIST/comparacion.csv) · [Atribución](HIST/atribucion.csv) · [Predicción](HIST/prediccion.csv) · [Entrenamiento](HIST/entrenamiento.csv)

|Modelo|Ops.|Acierto %|Neto USD|Δ V13-A|Δ espera|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|V13-A|23|43,48|−240|0|−218|−282|7,73|−523|0|
|Espera5|29|44,83|−22|218|0|−322|7,97|−402|0|
|V16|24|41,67|−199|41|−177|−282|7,41|−500|6|
|Compra16_60|24|41,67|−262|−22|−240|−282|7,95|−555,5|0|
|B|24|41,67|−199|41|−177|−282|7,41|−500|6|
|C|24|41,67|−199|41|−177|−282|7,41|−500|6|
|BC|24|41,67|−199|41|−177|−282|7,41|−500|6|
|A|24|41,67|−199|41|−177|−282|7,41|−500|6|
|D|24|41,67|−199|41|−177|−282|7,41|−500|6|
|Comun|24|41,67|−199|41|−177|−282|7,41|−500|6|
|AB|24|41,67|−199|41|−177|−282|7,41|−500|6|
|AC|24|41,67|−199|41|−177|−282|7,41|−500|6|
|ABC|24|41,67|−199|41|−177|−282|7,41|−500|6|
|AD|24|41,67|−189|51|−167|−282|7,31|−489,5|5|
|BD|24|41,67|−199|41|−177|−282|7,41|−500|6|
|ABD|24|41,67|−189|51|−167|−282|7,31|−489,5|5|
|CD|24|41,67|−199|41|−177|−282|7,41|−500|6|
|ACD|24|41,67|−199|41|−177|−282|7,41|−500|6|
|BCD|24|41,67|−199|41|−177|−282|7,41|−500|6|
|ABCD|24|41,67|−199|41|−177|−282|7,41|−500|6|

|Compra|Salida|Ops.|Acierto %|Neto USD|Δ vs. +60 con igual compra|Peor USD|DD %|
|---|---|---:|---:|---:|---:|---:|---:|
|Compra16|BC|24|41,67|−199|63|−282|7,41|
|Compra16|ABCD|24|41,67|−199|63|−282|7,41|
|Compra1|BC|23|43,48|−178|62|−282|7,20|
|Compra1|ABCD|23|43,48|−178|62|−282|7,20|
|Compra6|BC|29|44,83|55|77|−322|7,45|
|Compra6|ABCD|29|44,83|55|77|−322|7,45|

SHA256 de la cinta `b00a0156469a8578ce0f43bbf154a882f7c0956111044cb6f46d5cc755f8d30e`.

## ¿Se repite la mejora?
En 2019–2021 B+C redujo la pérdida a 399 USD frente a 759 de V16. La mejora se concentra íntegramente en una call 505 del 21 de agosto de 2020. Esperar al minuto 60 dejó 408 USD en vez de 48. Hubo ocho alertas con alguna compra posible y siete con compra V16. En 2016–2018 las siete alertas con alguna entrada posible se confirmaron todas y seis correspondían a compras de V16. El neto de B+C igualó los −199 de V16. Hay pocas observaciones y ninguna réplica convincente. La distinta disponibilidad de las compras explica las diferencias de recuentos. Las comparaciones con igual compra figuran debajo de cada tabla.

La propia espera de cinco minutos acabó en pérdidas en los dos tramos previos. En el tramo reciente dejó 1.103, 1.782, 2.341, −75 y 570 USD por año, respectivamente. 2026 termina el 28 de diciembre. Solo 495 USD provienen de los dos últimos años juntos. Conservaría la espera fija y V13-A para evaluación futura, sin promover una estrategia por el rendimiento observado.

## Auditoría y límites
Se verificaron 48 cuentas por periodo mediante reconstrucciones en Python y en centavos con Node, además de cotejar las 16 principales con las estadísticas de ejecución de QC. Se replicaron fechas, contratos, precios, decisiones y resultados de V16 y referencias en las 148 ventanas admitidas. Se vieron 4.629 ventanas adicionales para evaluación fuera de cartera. Hay una put descartada del 18 de julio de 2017 sin bid desde el minuto 49. Se conserva como ausente. El simulador retiene las etiquetas válidas a +60 aunque falte la cotización posterior a +75. El calentamiento incompleto excluyó enero de 2015 a marzo de 2016, sin imputar meses. Ver [incidencias](HIST/incidencias.json) y [fuentes](../FUENTES.md).

Las tres simulaciones ejecutan modelos de valoración y libros de investigación en QuantConnect. Las órdenes nativas de LEAN suman cero. Las puntas de minuto y los tamaños visibles permiten comparar hipótesis bajo reglas comunes. Quedan fuera prioridad, latencia, impacto real, profundidad y simultaneidad garantizada entre patas. La comisión es un supuesto de 1 USD por contrato y lado. Los datos de eventos tienen cobertura desigual. El entrenamiento trimestral respeta el orden temporal pero los periodos ya se estudiaron. La evidencia es retrospectiva.

## Siguiente contraste propuesto, pendiente de prueba
Estimar por separado cuánto podría ahorrar una salida hoy y cuánto podría costar renunciar a la recuperación, usando solo los datos disponibles al decidir. Evaluar también ventanas sin alerta para comprobar si el filtro inicial de V16 impide detectar ventas útiles. Congelar la comparación frente a +60, exigir mejora neta tras costes con incertidumbre y comprobar si sobrevive sin los mejores días. Mantener intacta la referencia de entrada y reservar fechas nuevas.

