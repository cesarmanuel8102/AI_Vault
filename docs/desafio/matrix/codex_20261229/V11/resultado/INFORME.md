# Matrix V11 · Selección de entradas antes de comprar

**29/12/2026 · QuantConnect LEAN · Cuenta inicial de 10.000 USD**

**Decisión del juez. V11 no supera la prueba.** La combinación dejó +458 USD, 612 menos que V4. Sin NVDA perdió 693. El criterio familiar aislado perdió 735 sin NVDA y tampoco superó el placebo. El control con IV permutada igualó el neto de la revaloración completa en ambos universos. Ningún filtro acredita la superioridad requerida.

**Fortaleza relativa merece seguimiento.** Dejó +716 en 65 compras, frente a +626 del modelo común. Su AUC de 0,557 frente a 0,543 indica una mejora pequeña en el orden de las oportunidades. Con estrés de costes dejó +394,50, 93 más que V4. Con costes normales ahorró 2.393 en 58 perdedoras descartadas, pero dejó escapar 2.747 en 40 ganadoras. De ahí el déficit de 354 respecto de V4. La peor operación fue SPY el 05/02/2026, −194.

**El aumento de precisión no basta.** Sin NVDA, la fortaleza relativa alcanzó AUC de 0,640 frente a 0,612 de la base. Dejó +327 frente a −169 de V4 y +243 de V8. Solo 40 de los 496 dólares de mejora sobre V4 corresponden a añadir la fuerza relativa al modelo común. El intervalo mensual del 95 % frente a V4 va de −515 a +1.446. La ganancia de QQQ del 09/06/2026 fue +415. Al retirarla quedan −88. En esta muestra solo 2025 ganó dinero con la fuerza relativa.

**Conclusión económica.** El filtro de fuerza relativa mejora el neto por compra de 6,56 a 11,02 USD frente a V4 en el universo completo, pero reduce demasiado el número de compras y no protege frente a las peores caídas tanto como V10. Mantener las referencias anteriores. Si se continúa, la prueba útil es registrar en fechas nuevas la fuerza relativa como dato de priorización frente al modelo base congelado, con el mismo presupuesto y sin calibrar otro umbral sobre estos años.

## Diseño adversarial

El comité dio prioridad a tres objeciones. Averroes exigió congelar cada oportunidad antes de comprar y seguir también las rechazadas. Faraday impugnó comparar el acierto de entrada con el acierto de gestión a las 10:47. Harvey objetó la aproximación lineal del precio de opciones 0DTE. En la réplica se cuestionaron la concentración de NVDA y la dependencia entre volatilidad y recorrido del subyacente. El juez Locke exigió controles de azar, estrés y exclusión de símbolos antes de aceptar complejidad adicional.

Se mantuvo el selector de V4 TRES. Desde las 10:26 hasta las 10:31 ET se recogen las últimas variables. A las 10:31 se congela la decisión. A las 10:32 se revalida sin sustituir el contrato. Se prueba comprar un contrato 0DTE y salir como V4, al siguiente bid admisible después del desplazamiento favorable de una desviación horaria, o desde las 11:32. Cada compra paga el ask, cada venta recibe el bid y se descuenta un dólar por lado. Todas las ganancias son acumuladas del 02/01/2024 al 24/12/2026, 749 sesiones. Peor es el neto de una sola operación. El efectivo sin remunerar deja cero.

El modelo común B estima el beneficio H3 neto en dólares. Usa datos de precio, volatilidad y coste. Se añaden por separado la fortaleza direccional frente a SPY o QQQ, una corrección de residuos regularizada por familia y la revaloración de la opción en escenarios históricos. La combinación usa las tres. Solo se compra con pronóstico positivo después del calentamiento. [Especificación previa y criterios de rechazo](../PROTOCOLO.md).

La IV se infiere a partir del centro bid/ask mediante un modelo europeo sin tipos ni dividendos. La revaloración aplica a la opción actual los movimientos históricos firmados y normalizados, el tiempo de cada salida H3 y los cambios de IV emparejados. Incorpora curvatura y paso del tiempo. Se registran delta y gamma como diagnósticos. El filtro O incorpora el valor estimado como predictor, no como orden directa. La horquilla de salida prevista se aproxima con la actual. El resultado económico se calcula después con los precios del backtest.

## Cómo leer las medidas

**Exactitud de entrada** cuenta compras ganadoras y rechazos correctos de operaciones que habrían terminado sin ganancia con V4. **Acierto de compras** divide las operaciones ganadoras por las compras realizadas, cada una con su propia salida. V4, V8 y ambas V10 compran las mismas candidatas. Para la primera medida se usa su decisión implícita de aceptar todo. No se les atribuye un pronóstico de entrada. AUC mide si el pronóstico ordena mejor una ganadora que una no ganadora. El 0,50 corresponde a un orden sin discriminación. La columna de error mide en dólares el error absoluto medio respecto del neto de V4.

## Con NVDA

163 oportunidades. Acertaría 43,6 % aceptando todas y 56,4 % rechazando todas. Esta última regla gana cero. Se incluyeron 1704 observaciones con desenlace, de ellas 1067 de calentamiento y 474 alternativas. El primer pronóstico se entrenó sobre 1067 observaciones y el último sobre 1700.

| Método | Compras | Ganan | Acierto compras | Exactitud entrada | AUC | Error USD | Neto USD | Peor USD | Peor caso |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 163 | 71 | 43,6 % | 43,6 % | 0,500 | — | +1.070 | −204 | AVGO 2024-12-13 |
| V8 | 163 | 61 | 37,4 % | 43,6 % | 0,500 | — | +1.026 | −204 | AVGO 2024-12-13 |
| V10 relativa | 163 | 66 | 40,5 % | 43,6 % | 0,500 | — | +1.029 | −153 | QQQ 2026-04-30 |
| V10 conjunta | 163 | 65 | 39,9 % | 43,6 % | 0,500 | — | +969 | −153 | QQQ 2026-04-30 |
| Base común | 67 | 30 | 44,8 % | 52,1 % | 0,543 | 66,55 | +626 | −194 | SPY 2026-02-05 |
| Fortaleza | 65 | 31 | 47,7 % | 54,6 % | 0,557 | 66,46 | +716 | −194 | SPY 2026-02-05 |
| Familia | 76 | 37 | 48,7 % | 55,2 % | 0,533 | 68,56 | +356 | −194 | SPY 2026-02-05 |
| Potencial | 67 | 30 | 44,8 % | 52,1 % | 0,543 | 66,43 | +593 | −194 | SPY 2026-02-05 |
| Las tres | 81 | 38 | 46,9 % | 53,4 % | 0,534 | 68,86 | +458 | −194 | SPY 2026-02-05 |
| IV constante | 67 | 30 | 44,8 % | 52,1 % | 0,537 | 66,43 | +593 | −194 | SPY 2026-02-05 |
| IV permutada | 67 | 30 | 44,8 % | 52,1 % | 0,542 | 66,43 | +593 | −194 | SPY 2026-02-05 |


Las pérdidas que se evitan y las ganancias a las que se renuncia se miden sobre la misma oportunidad de V4. Los diferenciales de la derecha son en dólares.

| Filtro | Pérdidas evitadas | Ahorra USD | Ganadoras excluidas | Renuncia USD | Δ V4 | Δ V8 | Δ V10 relativa | Δ V10 conjunta | Δ B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Base común | 55 | +2.343 | 41 | +2.787 | −444 | −400 | −403 | −343 | 0 |
| Fortaleza | 58 | +2.393 | 40 | +2.747 | −354 | −310 | −313 | −253 | +90 |
| Familia | 53 | +2.310 | 34 | +3.024 | −714 | −670 | −673 | −613 | −270 |
| Potencial | 55 | +2.289 | 41 | +2.766 | −477 | −433 | −436 | −376 | −33 |
| Las tres | 49 | +2.098 | 33 | +2.710 | −612 | −568 | −571 | −511 | −168 |


Estrés añade otra media horquilla y un dólar por lado. Demora añade una barra válida a la salida. Se muestra la aportación de NVDA dentro de la cartera de cada método.

| Método | 2024 | 2025 | 2026 | Estrés | Demora | Sin mejor día | NVDA |
|---|---:|---:|---:|---:|---:|---:|---:|
| V4 | −324 | +1.003 | +391 | +301,50 | +1.096 | +655 | +1.239 |
| V8 | −350 | +715 | +661 | +263,50 | +1.125 | +611 | +783 |
| V10 relativa | −15 | +1.047 | −3 | +267,50 | +1.106 | +614 | +1.121 |
| V10 conjunta | +27 | +1.020 | −78 | +208 | +1.091 | +554 | +1.072 |
| Base común | +6 | +283 | +337 | +304 | +732 | +211 | +120 |
| Fortaleza | −60 | +411 | +365 | +394,50 | +869 | +301 | +141 |
| Familia | −343 | +461 | +238 | +3,50 | +254 | +184 | +546 |
| Potencial | +33 | +283 | +277 | +264 | +722 | +178 | +60 |
| Las tres | −325 | +298 | +485 | +71,50 | +403 | +250 | +463 |
| IV constante | +33 | +283 | +277 | +264 | +722 | +178 | +60 |
| IV permutada | +33 | +283 | +277 | +264 | +722 | +178 | +60 |


Se usaron 20.000 remuestreos pareados de meses y sesiones, con ceros por inactividad. Los límites inferiores simultáneos bajo estrés se calculan contra V4 al 95 % unilateral, Bonferroni para cuatro variantes y dos universos. El intervalo ordinario es mensual bilateral y sin corrección. El azar conserva tantas compras por año y grupo NVDA/resto como cada variante en 10.000 sorteos.

| Método | IC 95 % Δ V4 | Δ estrés | Límite meses | Límite sesiones | Neto medio azar | Azar igual o mejor |
|---|---:|---:|---:|---:|---:|---:|
| Fortaleza | −1.851,03 a +1.079,03 | +93 | −1.799 | −1.597,02 | −25,06 | 7,8 % |
| Familia | −2.336,03 a +822 | −298 | −2.429,02 | −2.403,52 | +366,44 | 51,0 % |
| Potencial | −2.011,03 a +991,02 | −37,50 | −1.964,51 | −1.714,55 | +17,42 | 13,9 % |
| Las tres | −2.115,03 a +780 | −230 | −2.230,50 | −2.228,52 | +347,07 | 42,3 % |


Al retirar del entrenamiento el propio ticker, el modelo base dejó +557 USD y el familiar +764 USD. El percentil 95 de 1.000 asignaciones de familias al azar conservando tamaño por número de símbolos fue +988,10 USD. El 19,3 % igualó o superó el modelo familiar. Las etiquetas aleatorias se usan solo para este diagnóstico.

En la última predicción, 4 de 1700 escenarios precisaron IV constante por faltar una de las dos estimaciones. En las entradas oficiales faltó la señal económica en 2 casos y la relativa en 0. La permutación de IV usa una realización fija por ajuste, dentro de familia y grupo de duración.

## Sin NVDA

104 oportunidades. Acertaría 39,4 % aceptando todas y 60,6 % rechazando todas. Esta última regla gana cero. Se incluyeron 1499 observaciones con desenlace, de ellas 1067 de calentamiento y 328 alternativas. El primer pronóstico se entrenó sobre 1067 observaciones y el último sobre 1496.

| Método | Compras | Ganan | Acierto compras | Exactitud entrada | AUC | Error USD | Neto USD | Peor USD | Peor caso |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 104 | 41 | 39,4 % | 39,4 % | 0,500 | — | −169 | −204 | AVGO 2024-12-13 |
| V8 | 104 | 37 | 35,6 % | 39,4 % | 0,500 | — | +243 | −204 | AVGO 2024-12-13 |
| V10 relativa | 104 | 37 | 35,6 % | 39,4 % | 0,500 | — | −91 | −182 | QQQ 2024-11-21 |
| V10 conjunta | 104 | 37 | 35,6 % | 39,4 % | 0,500 | — | −96 | −153 | QQQ 2026-04-30 |
| Base común | 58 | 26 | 44,8 % | 54,8 % | 0,612 | 72,92 | +287 | −194 | SPY 2026-02-05 |
| Fortaleza | 59 | 27 | 45,8 % | 55,8 % | 0,640 | 72,67 | +327 | −194 | SPY 2026-02-05 |
| Familia | 53 | 22 | 41,5 % | 51,9 % | 0,525 | 75,89 | −735 | −204 | AVGO 2024-12-13 |
| Potencial | 56 | 26 | 46,4 % | 56,7 % | 0,630 | 72,66 | +314 | −194 | SPY 2026-02-05 |
| Las tres | 50 | 21 | 42,0 % | 52,9 % | 0,549 | 75,76 | −693 | −204 | AVGO 2024-12-13 |
| IV constante | 54 | 25 | 46,3 % | 56,7 % | 0,627 | 72,68 | +192 | −194 | SPY 2026-02-05 |
| IV permutada | 56 | 26 | 46,4 % | 56,7 % | 0,631 | 72,64 | +314 | −194 | SPY 2026-02-05 |


Las pérdidas que se evitan y las ganancias a las que se renuncia se miden sobre la misma oportunidad de V4. Los diferenciales de la derecha son en dólares.

| Filtro | Pérdidas evitadas | Ahorra USD | Ganadoras excluidas | Renuncia USD | Δ V4 | Δ V8 | Δ V10 relativa | Δ V10 conjunta | Δ B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Base común | 31 | +1.507 | 15 | +1.051 | +456 | +44 | +378 | +383 | 0 |
| Fortaleza | 31 | +1.507 | 14 | +1.011 | +496 | +84 | +418 | +423 | +40 |
| Familia | 32 | +1.319 | 19 | +1.885 | −566 | −978 | −644 | −639 | −1.022 |
| Potencial | 33 | +1.599 | 15 | +1.116 | +483 | +71 | +405 | +410 | +27 |
| Las tres | 34 | +1.449 | 20 | +1.973 | −524 | −936 | −602 | −597 | −980 |


Estrés añade otra media horquilla y un dólar por lado. Demora añade una barra válida a la salida. Se muestra la aportación de NVDA dentro de la cartera de cada método.

| Método | 2024 | 2025 | 2026 | Estrés | Demora | Sin mejor día | NVDA |
|---|---:|---:|---:|---:|---:|---:|---:|
| V4 | −440 | +389 | −118 | −707 | −72 | −584 | 0 |
| V8 | −311 | +324 | +230 | −296 | +323 | −172 | 0 |
| V10 relativa | −198 | +423 | −316 | −624 | +45 | −506 | 0 |
| V10 conjunta | −89 | +385 | −392 | −629,50 | +82 | −511 | 0 |
| Base común | +12 | +301 | −26 | +6,50 | +387 | −128 | 0 |
| Fortaleza | −35 | +388 | −26 | +38 | +472 | −88 | 0 |
| Familia | −773 | +370 | −332 | −997,50 | −764 | −907 | 0 |
| Potencial | −59 | +307 | +66 | +42 | +464 | −101 | 0 |
| Las tres | −643 | +282 | −332 | −942,50 | −703 | −865 | 0 |
| IV constante | −181 | +307 | +66 | −65 | +321 | −223 | 0 |
| IV permutada | −59 | +307 | +66 | +42 | +464 | −101 | 0 |


Se usaron 20.000 remuestreos pareados de meses y sesiones, con ceros por inactividad. Los límites inferiores simultáneos bajo estrés se calculan contra V4 al 95 % unilateral, Bonferroni para cuatro variantes y dos universos. El intervalo ordinario es mensual bilateral y sin corrección. El azar conserva tantas compras por año y grupo NVDA/resto como cada variante en 10.000 sorteos.

| Método | IC 95 % Δ V4 | Δ estrés | Límite meses | Límite sesiones | Neto medio azar | Azar igual o mejor |
|---|---:|---:|---:|---:|---:|---:|
| Fortaleza | −515 a +1.446 | +745 | −526,01 | −591,51 | −106,15 | 19,8 % |
| Familia | −1.932 a +615,02 | −290,50 | −2.077 | −2.133,54 | −84,17 | 90,4 % |
| Potencial | −557,02 a +1.498,03 | +749 | −553,50 | −616,52 | −147 | 18,7 % |
| Las tres | −1.875,03 a +647,02 | −235,50 | −2.028,53 | −2.099,02 | −75,77 | 89,2 % |


Al retirar del entrenamiento el propio ticker, el modelo base dejó +211 USD y el familiar −240 USD. El percentil 95 de 1.000 asignaciones de familias al azar conservando tamaño por número de símbolos fue +687,30 USD. El 92,8 % igualó o superó el modelo familiar. Las etiquetas aleatorias se usan solo para este diagnóstico.

En la última predicción, 4 de 1496 escenarios precisaron IV constante por faltar una de las dos estimaciones. En las entradas oficiales faltó la señal económica en 2 casos y la relativa en 0. La permutación de IV usa una realización fija por ajuste, dentro de familia y grupo de duración.

## Trazabilidad y límites

[Control QC](https://www.quantconnect.com/project/41879772/e00cb316588f4dbd1683fb9af3e01324) · [V4](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) · [V8](https://www.quantconnect.com/project/41876671/4f6e1a79b5ccdf222529ce25b3f999d3) · [V10](https://www.quantconnect.com/project/41878193/7e7262ee16d165d3ff188dd2b52e86b3) · [V11](https://www.quantconnect.com/project/41879202/866397697494a1a5e0259543d8cbbcfd)

V11 se ejecutó en un backtest nuevo. Solo la combinación con NVDA envió órdenes simuladas. Las demás variantes se calcularon en paralelo en LEAN con las mismas oportunidades. Se verificaron los precios de las aceptadas y las rechazadas contra las órdenes originales de V4 y los 1.869 pronósticos contra una segunda implementación de la regresión por mínimos cuadrados aumentados. Las cuentas sin NVDA retiran su participación directa del entrenamiento de entrada, escenarios y evaluación. El universo y selector originales se mantienen y las referencias de índices pueden contener exposición indirecta.

QC truncó el registro a 122 de 199 fragmentos. El control separado en LEAN, sin órdenes, leyó los datos completos en Object Store y verificó la huella de V11. Allí se ejecutaron el segundo cálculo de predicciones y las permutaciones por familia. Localmente se verificó la huella de los 163 contratos, compras y desenlaces frente a V4 y se calcularon remuestreos y comparaciones. El histórico ya había sido explorado. Los intervalos no cubren toda la selección acumulada de versiones, ni sustituyen un periodo futuro intacto. Los precios de minuto y las comisiones fijas no garantizan ejecución real. El primer envío de código fue rechazado por una dependencia de compresión. Se retiró y se exportaron los resultados en texto plano antes de crear el backtest. No hubo una corrida anterior de V11 con resultados.

SHA256 del protocolo 849ab1f1be567459ab786542f938095a7679ef9f302012d30838bda480c41c22

[Resumen](resumen.csv) · [Comparaciones](comparaciones.csv) · [Por año](anual.csv) · [Por familia](familias.csv) · [Cada operación](detalle.csv) · [Control familiar](control_familias.csv) · [Predicciones](predicciones_all.csv) · [Sin NVDA](predicciones_ex.csv)

Verificación local desde la raíz con Python, NumPy y pandas. Ejecutar primero `python -B verificar.py`. Para regenerar las tablas a partir de predicciones derivadas sin red usar en orden `python -B test11.py`, `python -B analisis.py` y `python -B informe.py`. Para repetir en LEAN, V11.py como archivo principal y mf_signals_*.py de la raíz como módulos. El archivo de observaciones permanece en QC y no se incluye por licencia. El registro de QC usa el identificador del proyecto original en la clave de texto. Para un proyecto nuevo usar su propio identificador.
