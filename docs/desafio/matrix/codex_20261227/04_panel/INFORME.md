# Matrix · prueba de transferencia, magnitud y salida

Cuatro variantes de LEAN, con dos corridas técnicas sustituidas, comparados con las tres corridas anteriores verificadas y efectivo al 0 %. Capital de 10.000 USD en cada cuenta, sin reinicio anual. Una unidad por operación y una sola posición simultánea. Entrenamiento desde 2021 y 501 sesiones de 2022–2023 ya exploradas. No es una validación prospectiva. Todas las cifras monetarias se expresan en USD.

|Método|N|Δ entradas|2022|2023|Neto|Δ neto vs MOV|Peor|Neto bajo tensión|Sin mejor operación|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Movimiento anterior|27|0|−153,00|193,00|40,00|0,00|−85,00|−85,00|−107,00|
|Universo ampliado|68|41|−376,00|−162,00|−538,00|−578,00|−237,00|−1005,00|−716,00|
|Magnitud|33|6|−641,00|202,00|−439,00|−479,00|−135,00|−597,50|−586,00|
|Salida anticipada|27|0|−48,00|130,00|82,00|42,00|−85,00|−36,00|−29,00|
|Las tres juntas|63|36|−3160,00|15,00|−3145,00|−3185,00|−1352,00|−4108,00|−3298,00|
|Filtro simple|0|-27|0,00|0,00|0,00|−40,00|—|0,00|0,00|
|Matrix V2|187|160|−1056,62|−296,31|−1352,93|−1392,93|−205,00|−1810,51|−1427,93|
|Efectivo|0|-27|0,00|0,00|0,00|−40,00|—|0,00|0,00|

Tensión conserva las operaciones y carga una segunda comisión de un dólar por orden más media horquilla adicional por extremo. Peor es la pérdida neta individual. La unidad en acciones y la de opciones implican exposiciones distintas. No se verificó el préstamo de los cortos.

## Qué cambió respecto a las 27 entradas anteriores

|Caso|Fechas nuevas|Fechas que pierde|Reemplazos|Mismas entradas|Neto de las nuevas|Intervalo de la diferencia|Pasa el criterio|
|---|---:|---:|---:|---:|---:|---|---|
|H1|41|0|7|20|−143,00|−1557,01 a 180,52|No|
|H2|13|7|0|20|−488,00|−1312,01 a 257,51|No|
|H3|0|0|0|27|0,00|−165,00 a 366,00|No|
|H123|40|4|5|18|−3100,00|−8277,10 a 17,01|No|

Fechas nuevas menos fechas perdidas da el incremento en frecuencia. Cambiar de instrumento, dirección o contrato en una sesión que ya tenía entrada es una sustitución. Intervalos descriptivos de 98,75 % por comparación con MOV, con corrección de cuatro contrastes y remuestreo pareado de 24 meses con reemplazo. No cubren la selección anterior de estrategias.

## Qué midió el panel

- H1 mantiene el aprendizaje en SPY, QQQ e IWM y permite elegir también DIA, XLF, XLE, XLK, AAPL, MSFT, AMZN, GOOGL y FB/META. La cesta se eligió retrospectivamente, con posible sesgo de supervivencia. No representa todas las empresas grandes.
- H2 sustituye dos medias constantes por estimaciones de magnitud que dependen de la intensidad de la primera hora, ajustadas por estructura y dirección posterior en el entrenamiento. Mantiene el predictor de continuidad y resta costes una sola vez.
- H3 ejecuta las mismas entradas y adelanta la salida en la barra posterior a alcanzar un desplazamiento favorable del subyacente de una desviación horaria estimada. Conserva el entrenamiento a 60 minutos.
- H123 aplica conjuntamente las tres reglas ya congeladas. La combinación prueba el efecto total. No permite repartirlo entre todas las interacciones posibles.

## Riesgo y previsión en sombra

Se entrenaron en paralelo modelos que no deciden órdenes. Se usaron las opciones de SPY, QQQ e IWM disponibles a un horizonte de 60 minutos y cierres trimestrales anteriores. La pérdida extrema es perder al menos media prima inicial. Menor error es mejor. ND indica un campo omitido del resumen de QC y no se imputó. El control incluye vencimiento hoy y fricción. El modelo completo añade contrato, impulso y mercado. El error de retorno es cuadrático sobre retorno neto dividido por prima. Brier corresponde a pérdida extrema.

|Vencimiento|Modelo|N|Extremas|Error retorno|Brier|
|---|---|---:|---:|---:|---:|
|Hoy|Dos variables|1143|257|0.281567|0.171548|
|Hoy|Completo|1143|257|0.285627|0.172246|
|Hoy|Sin contrato adicional|1143|257|0.285979|0.172595|
|Hoy|Sin impulso|1143|257|ND|0.172732|
|Hoy|Sin mercado|1143|257|0.281786|ND|
|Semanal|Dos variables|1489|ND|0.029708|0.000705|
|Semanal|Completo|1489|ND|0.038995|0.003671|
|Semanal|Sin contrato adicional|1489|ND|0.038631|0.003219|
|Semanal|Sin impulso|1489|ND|ND|0.003076|
|Semanal|Sin mercado|1489|ND|0.031294|0.001108|

En sombra, vetar las entradas de MOV con retorno previsto no positivo o cola sobre la frecuencia histórica del tipo quitaría 18 entradas, 8 ganadoras. Quedarían −9,00 USD frente a 40,00 de la cuenta original, sin reinvertir ni reemplazar. No se aplica a los cierres anticipados. El control no es una orden ni un backtest adicional.

El análisis secundario de 13 variables pertenece al archivo distinto de 563 señales de Matrix, evaluadas en 2025–26. No se ha usado para cambiar estas reglas. Las griegas, IV, noticias, profundidad completa y flujo institucional no están verificados en este ensayo.

## Evidencia y reproducción

|QC|Proyecto|ID|Candidatos|Cierres anticipados|Posiciones u órdenes restantes|
|---|---|---|---:|---:|---:|
|[MOV](https://www.quantconnect.com/project/41761055/5f2ac92d399238494ea8c9b780f50778)|41761055|5f2ac92d399238494ea8c9b780f50778|4135|0|0|
|[H1](https://www.quantconnect.com/project/41769101/25d9cd122e0d9fb41916cb3767d8efdf)|41769101|25d9cd122e0d9fb41916cb3767d8efdf|13195|0|0|
|[H2](https://www.quantconnect.com/project/41765327/93468b75bc6da9250967870e041782b4)|41765327|93468b75bc6da9250967870e041782b4|4135|0|0|
|[H3](https://www.quantconnect.com/project/41766205/161a1136dbc80bfea6a38c1e90fcdecb)|41766205|161a1136dbc80bfea6a38c1e90fcdecb|4135|9|0|
|[H123](https://www.quantconnect.com/project/41769424/e4335fad2b534eddf515d7b629251e22)|41769424|e4335fad2b534eddf515d7b629251e22|13195|19|0|
|[SIM](https://www.quantconnect.com/project/41761133/0cb0c9b9229c342d9289e2ba78925a55)|41761133|0cb0c9b9229c342d9289e2ba78925a55|4135|0|0|
|[V2](https://www.quantconnect.com/project/41761215/acfdfba9e3dcee317f1585e094b1bbea)|41761215|acfdfba9e3dcee317f1585e094b1bbea|4135|0|0|

Las cuatro corridas nuevas registraron 4.135 oportunidades del universo inicial. La respuesta de QC omitió las huellas de las cintas. Se verifican recuentos, señales ejecutadas y estadísticas emparejadas, sin afirmar igualdad byte a byte de todos los datos. Los controles históricos se contrastan mediante órdenes y recuentos. Para las coincidencias se validan las puntas, el tiempo y el saldo. Se comparan costes simulados y precios por minuto, sin acreditar llenado en producción.

[Protocolo](PROTOCOLO.md) · Operaciones (archivo local «operaciones.csv») · [Cambios por fecha](sesiones.csv) · [Atribución](atribucion.csv) · [Resumen](resumen.csv) · [Intervalos](intervalos.csv) · [Escenarios](escenarios.csv) · Mapa del archivo anterior (archivo local «Mapa.html»)

Para regenerar las tablas desde los datos guardados ejecutar python -B -X utf8 informe.py en la carpeta principal con pandas y numpy. Los JSON conservan las órdenes y metadatos de cada simulación.

## Incidencia de identidad y controles de cobertura

Las dos pruebas que amplían el universo se repitieron por la identidad histórica de Meta. En la primera ejecución se solicitó FB y faltaban 517 observaciones de impulso en H1. El análisis principal usa la solicitud META, conservando FB como clave interna, y añade contadores por símbolo. La corrección quedó definida antes de medir los nuevos resultados y no modificó la política ni la selección. [Cambio anunciado por Meta](https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx).

- H1 · observaciones de Meta antes del cambio 109 y desde el cambio 392. [Ejecución inicial excluida](https://www.quantconnect.com/project/41768884/3af3fdf6138108b7cf8fdf53f851e3cc) con saldo final 10155.
- H123 · observaciones de Meta antes del cambio 109 y desde el cambio 392. [Ejecución inicial excluida](https://www.quantconnect.com/project/41769076/8e4954b71af6d1f6ef9bef22fb973f08) con saldo final 6326.

El archivo de H3 devolvió 64 campos y omitió algunas estadísticas secundarias, incluida la cuenta directa de sesiones en efectivo. Se comprobó por 501 sesiones menos 27 órdenes de entrada. Los campos de diagnóstico que no se recuperaron se indican como ND. En H3 se comparó con MOV la fecha y el contrato de cada entrada. Cambió únicamente la salida en 9 de ellas. El 14/10/2022 en QQQ se pasó de 0 a +99 USD. Si se retira ese cambio la ventaja de la salida anticipada pasa de +42 a −57 USD.

El archivo independiente de 563 señales arroja −5,64 % de error relativo para eventos extremos con 13 variables frente a dos. Para cualquier pérdida el error sube un 6,12 % y para retorno un 8,69 %. La señal de alerta es un diagnóstico y no un permiso para bloquear operaciones. La puntuación de cada variable se estima por la diferencia de error al quitarla. Atributos correlacionados pueden compartir información. Calibración descriptiva en cinco bandas (archivo local «calibracion.csv»).

## Qué se pierde al combinar

El resultado bruto antes de comisiones de la combinación fue −3.019 USD. La variación teórica a precios medios fue −2.182, cruzar las puntas restó 837 y las comisiones otros 126. En las dos pérdidas mayores la opción llegó al límite temporal sin activar la salida anticipada. La prima pagada por el put de GOOGL del 02/02/2022 fue 6.450 USD y su pérdida 1.352. El put de AMZN del 21/01/2022 perdió 1.267. Esas dos explican 2.619 USD de pérdida, un 83,3 % del neto perdido. Quitar retrospectivamente ambas seguiría dejando −526 USD.

Una única unidad no iguala la exposición. En esta combinación, seis contratos cuya prima superó 1.000 USD sumaron −3.012 USD. Es una concentración observada después de medir. El umbral descriptivo no fue filtro de entrada. Una prueba futura tendría que comparar a igual presupuesto de riesgo monetario, registrar no ejecución cuando una unidad no quepa y evaluar con datos sin usar.

En la puntuación en sombra el modelo completo sobre 0DTE emitió 530 alertas y anticipó 145 de 257 extremos. Tuvo 385 falsas alertas. La cuenta de veto de 18 entradas usa conjuntamente la previsión de rentabilidad y la de pérdidas extremas, no solo las alertas. Su resultado se compara con la salida original a 60 minutos. El filtro simple de este diagnóstico es un control de dos variables. Las cifras de error no son beneficios.

## Cobertura y pruebas de control

Las dos corridas corregidas identificaron FB como raíz de Meta y META como símbolo final, además de un split para AMZN y otro para GOOGL. Se observaron 487 sesiones de DIA, 500 de XLE y XLF y 501 para el resto del universo ampliado con datos de impulso. Las carencias impiden suponer que cada símbolo estuvo operable en todas las fechas. Las 16 ausencias se mantuvieron como tales.

Los backtests de las cuatro variantes suman 382 órdenes en 191 operaciones. Las cifras iniciales de H1 y H123 excluidas se conservan en los archivos con esos nombres. Para reproducir el análisis las versiones de referencia son H1M y H123M, que conservan señales y parámetros. Los ficheros de órdenes tienen la clave interna FB para la familia Meta y la identificación de contrato devuelta por QC.
