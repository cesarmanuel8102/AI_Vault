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

