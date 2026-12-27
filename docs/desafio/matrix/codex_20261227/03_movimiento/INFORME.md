# Movimiento, coste y Matrix V2

**Resultado de investigación** · 501 sesiones de 2022 y 2023, después de calentamiento desde noviembre de 2020 y entrenamiento en sombra en 2021. Las fechas no pertenecen a la cinta Matrix 2024–26. Se trata de una prueba histórica anterior al diseño y no de una muestra futura independiente.

## Resultado de las cuentas

USD, 10.000 iniciales, sin reiniciar al cambiar de año. Neto de ejecuciones de LEAN con comisión fija de 1 USD por lado. Peor indica la operación individual de peor resultado, no el drawdown. Efectivo sin remuneración.

|Método|N|Ganadoras|2022|2023|Total|Peor|Tensión total|Peor en tensión|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Movimiento|27|12|−153,00|193,00|40,00|−85,00|−85,00|−89,00|
|Filtro simple|0|0|0,00|0,00|0,00|—|0,00|—|
|Matrix V2|187|23|−1056,62|−296,31|−1352,93|−205,00|−1810,51|−210,00|
|Efectivo|0|0|0,00|0,00|0,00|—|0,00|—|

La tensión mantiene los fills y descuenta otra comisión y media horquilla adicional en cada extremo. Es una sensibilidad contable. No hubo una nueva ejecución con libros deteriorados.

## Ventaja de Movimiento sobre cada alternativa

|Escenario|Referencia|Diferencia USD|2022|2023|Intervalo 95 % USD|
|---|---|---:|---:|---:|---:|
|neto|Filtro simple|40,00|−153,00|193,00|−544,00 a 632,03|
|neto|Matrix V2|1392,93|903,62|489,31|202,78 a 2738,36|
|neto|Efectivo|40,00|−153,00|193,00|−544,00 a 632,03|
|tension|Filtro simple|−85,00|−193,50|108,50|−665,01 a 496,04|
|tension|Matrix V2|1725,51|1062,53|662,98|521,12 a 3099,37|
|tension|Efectivo|−85,00|−193,50|108,50|−665,01 a 496,04|

Remuestreo emparejado de los 24 meses, incluidos los meses sin entradas. 10.000 sorteos con reemplazo, semilla 20261227. Describe la incertidumbre de esta historia sin volver a entrenar.

## Qué ocurrió en Movimiento

El sistema aplicó la proyección de continuidad a cada estructura y eligió opciones en sus 27 entradas. El cambio hipotético entre precios medios suma +165 USD. Se perdieron 71 al cruzar las horquillas y otros 54 en comisiones. Quedaron +40 USD. Sin la mejor operación, un put de SPY del 02/05/2023 (+147), el resultado es −107. El peor resultado fue −85 en un call de IWM con strike 168 del 26/09/2022. En 474 sesiones no tomó posición. De las 27 operaciones hubo 12 ganadoras, 14 perdedoras y una neutra.

Las 18 entradas 0DTE aportaron +214 USD (−31 en 2022 y +245 en 2023). Las 9 semanales dejaron −174 USD. El desglose por ETF es QQQ +217, IWM −100 y SPY −77. Son atribuciones posteriores y no permiten escoger a posteriori el ETF o el vencimiento ganador. Si se prohibían los 0DTE y se permitía elegir la siguiente alternativa elegible, la simulación en sombra dejaba −50 USD en 24 entradas.

**Decisión del protocolo** · No supera la prueba. En 2022 perdió dinero, en tensión acaba por debajo del efectivo y su mejor operación supera el beneficio acumulado. No se validó un mecanismo rentable.

## Comparación con V2

Matrix V2 perdió 1.050 USD en 29 opciones semanales y 302,93 USD en 158 operaciones con el subyacente. Antes de comisiones, estas últimas aportaron 13,07 USD. Su peor operación fue un put SPY del 28/07/2022 que perdió 205 USD. Movimiento superó a V2 por 1.392,93 USD. Esto incluye el efecto de operar menos. No prueba una ventaja consistente frente al efectivo. La revisión concilió 428 órdenes de evaluación en 214 operaciones, con precios a las puntas simuladas, comisiones y cierre a los 60 minutos sin residuos.

## Diseño cerrado antes de medir

En cada sesión, SPY, QQQ e IWM conservan el sentido del movimiento entre apertura y 10:30 ET. Las tres carteras observan una acción o participación de ETF en esa dirección, la opción ATM del día si existe y la ATM entre 5 y 10 días más cercana a 7. Se compran calls en subidas y puts en bajadas. Se usó una unidad por entrada. Igualar unidades no iguala riesgo o exposición. Los cortos del subyacente son simulados, sin certificación de préstamo.

Se observan puntas válidas con tamaño a las 10:31 y se elige una sola alternativa con puntuación positiva. Se exige cotización nueva a las 10:32 o se renuncia sin reemplazo. Cierre desde 11:32. Las puntuaciones se recalculan trimestralmente desde datos de operaciones en sombra cerradas antes del corte. El predictor usa riesgo de escala equivalente al débito de una opción o al nocional de una acción.

- Movimiento estima la posibilidad de seguir en la dirección inicial mediante regresión logística sobre la magnitud del impulso dividida por volatilidad de 20 sesiones. Combina dos medias históricas por instrumento, continuación y no continuación, y descuenta las fricciones conocidas al decidir.
- El filtro simple convierte los dos factores del diagnóstico anterior en un selector entrenado para retorno neto por riesgo. Usa el coste relativo y si el contrato vence hoy. No se prohibió el 0DTE solo al control.
- Matrix V2 conserva el modelo de retorno y de pérdidas extremas con veto y penalización. Se recalibró para la misma señal y menú que sus rivales, sin coeficientes de fechas posteriores. No es una reproducción del conjunto multifamilia original.
- El juez exigió superar los tres controles en ambos años con costes normales y estrés, y que el intervalo de ventaja frente al filtro simple fuera favorable. [Decisiones y reglas](PROTOCOLO.md).

## Verificación de las corridas

|Modelo|QC|Sesiones|Candidatos ETF / 0DTE / semanal|Pares de órdenes|Salidas tardías reales del backtest|Residuos|
|---|---|---:|---|---:|---:|---:|
|Movimiento|[41761055 / 5f2ac92d399238494ea8c9b780f50778](https://www.quantconnect.com/project/41761055/5f2ac92d399238494ea8c9b780f50778)|501|1503 / 1143 / 1489|27|0|0|
|Filtro simple|[41761133 / 0cb0c9b9229c342d9289e2ba78925a55](https://www.quantconnect.com/project/41761133/0cb0c9b9229c342d9289e2ba78925a55)|501|1503 / 1143 / 1489|0|0|0|
|Matrix V2|[41761215 / acfdfba9e3dcee317f1585e094b1bbea](https://www.quantconnect.com/project/41761215/acfdfba9e3dcee317f1585e094b1bbea)|501|1503 / 1143 / 1489|187|0|0|

[Piloto técnico de 2021](https://www.quantconnect.com/project/41761018/1cdec349d71b4fc6f1131f8e7301191c) excluido. Se contaron 4.135 candidatos en las 501 sesiones por cartera. Incluyendo la etapa de aprendizaje, se registraron 23 omisiones por cotización de decisión no válida. El filtro simple permaneció en efectivo las 501 sesiones. Tuvo las tres clases de instrumentos a su disposición durante la muestra. Ninguna puntuación superó cero. Las cotizaciones de las órdenes elegidas se verificaron contra los fills, horarios y comisiones, sin desvío material. También se verificaron saldos y ausencia de posiciones finales. En el conjunto de oportunidades de entrenamiento y evaluación en sombra hubo dos retrasos de salida. Se esperó como máximo hasta las 12:59 ET y no quedó ninguna salida sin precio. Los tres códigos son idénticos salvo el selector de cartera. Se comparan recuentos y estadísticas comunes, así como las cotizaciones de operaciones coincidentes. QC no devolvió el campo Tape en el resumen. No se certifica la igualdad byte a byte de todas las cotizaciones no elegidas. La resolución es de minuto, sin garantía de profundidad ejecutable real.

El acierto de continuidad corresponde a todos los ETF-día observados, no a los aciertos de las operaciones elegidas. La logística acertó 790 de 1.503 (52,56 %). No se probó que ese porcentaje supere una regla de dirección constante.

## Sensibilidad por exclusión con nueva elección en sombra

|Método|Sin cortos de ETF, N|Neto|Sin 0DTE, N|Neto|
|---|---:|---:|---:|---:|
|Movimiento|27|40,00|24|−50,00|
|Filtro simple|0|0,00|0|0,00|
|Matrix V2|145|−782,38|187|−1352,93|

Órdenes emparejadas y operaciones (archivo local «operaciones.csv») · [Resultados anuales](resumen.csv) · [Diferencias](cambios.csv) · [Meses](meses.csv) · [Estructuras](instrumentos.csv)

Para reproducir desde las exportaciones, ejecutar python -B -X utf8 informe.py en la carpeta principal con numpy y pandas. No requiere acceso a cuenta ni conexión a QC. Para comprobar las pruebas locales ejecutar python -B -m pytest -q test_panel.py.
