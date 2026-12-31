# NVDA V20 · ¿La confirmación distingue una caída de una pausa?

**La respuesta sigue siendo insuficiente.** El criterio principal H1+H4 liquidó antes de +60 en todas las operaciones de las tres muestras. En las 94 compras demoradas de 2022–2026, la protección aportó 1.518 USD entre las no ganadoras del control y redujo 7.905 USD las ganancias del resto. El resultado fue −666 USD frente a +5.721 USD. Recuperó 7 ganadoras y sacrificó 25. Es 1.229 USD inferior al neto de 563 USD de la política principal por estado de V19. Al exigir todas las hipótesis según la regla de combinación, el neto cambió a −653 USD.

[Comparación interactiva](NVDA_V20.html) · [108 libros agregados](resumen.csv) · [Protocolo previo](../PROTOCOLO.md) · [Comité previo](../COMITE.md) · [Revisión y juez](../FALLO.md) · [Método y trazabilidad](../README.md)

## Qué aporta cada aviso

- H1 busca deterioro conjunto del subyacente y la prima. En la muestra reciente apareció en 5 de 94 máximos observados y cinco minutos después en 82 de 87 ocasiones medibles. El detector básico de caída de prima ya aparecía en 85 de 87. Observar esa caída después de elegir retrospectivamente el mejor precio es esperable por construcción.
- H2 exige reversión del impulso anterior. Al combinarse con H1 no cambió el neto en los tres periodos. H2 aislada dejó 1.089 USD con compra demorada en la muestra reciente.
- H3 requiere divergencia entre movimiento favorable y prima decreciente con horquilla estable o menor. Su neto reciente fue +4.109 USD y redujo ligeramente la peor pérdida y el DD frente a +60. El precio fue sacrificar 16 ganadoras y recuperar una. A doble coste dejó 3.194,50 USD frente a 4.780 USD.
- H4 exige dos avisos consecutivos de la misma causa. Los dos tramos de cinco minutos se solapan cuatro minutos. Al añadir H4 a H3, vender a +90 de forma mecánica seguía ganando por 130 USD en el periodo reciente y también superó la combinación en los dos anteriores. La combinación retiene muchas posiciones hasta el límite. No hay evidencia estable de que prediga el máximo.

## Interpretación de las tablas

Los tiempos se miden desde la señal. Las entradas son +1 y +6 y las referencias +60 y +90. Los ingresos son netos de horquilla y comisiones simuladas. Las columnas de recuperación y sacrificio comparan el signo frente a +60 con idéntica entrada. El DD es la caída desde el máximo de saldo entre operaciones cerradas. Estrés duplica las comisiones y las semihorquillas. Cada tramo reinicia su capital de 10.000 USD. Para la selección principal, H1+H4 con compra +6, la diferencia a doble coste contra +60 en 2022–2026 fue −6.312,50 USD. La banda simultánea histórica al 95 % va de −11.486,03 a −1.138,98 USD. Ni siquiera el extremo superior alcanza cero bajo ese método.


## 2022 al 28 de diciembre de 2026

[QC 41959938 · 74107adf933d8bbb2d07afdeaddbcbbe](https://www.quantconnect.com/project/41959938/74107adf933d8bbb2d07afdeaddbcbbe) · 94 ventanas. [Comparación](DYN/comparacion.csv) · [Máximos](DYN/picos.csv) · [Efecto de añadir cada variable](DYN/marginal.csv)

H1 apareció en 30 de 84 cinco minutos antes del mejor bid, 5 de 94 en el máximo, 82 de 87 cinco minutos después. El máximo se identifica al final. Se incluyen avisos posteriores a la salida y solo ventanas con datos comparables para cada instante.

### Compra con espera de cinco minutos · 0 sin compra válida

|Salida|Ops.|Acierto|Neto USD|Δ +60|Peor|DD|Estrés|Antes de +60|Recupera|Sacrifica|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|94|52,13 %|5721|+0|-183|3,58 %|4780|0|0|0|
|Fija90|94|40,43 %|4310|-1411|-324|4,73 %|3389|0|2|13|
|H1+H4|94|32,98 %|-666|-6387|-156|9,36 %|-1532,5|94|7|25|
|H1|94|30,85 %|-516|-6237|-117|9,33 %|-1398|94|6|26|
|H2|94|34,04 %|1089|-4632|-156|7,12 %|191|88|5|22|
|H3|94|36,17 %|4109|-1612|-170|3,39 %|3194,5|49|1|16|
|H4|94|32,98 %|-680|-6401|-156|9,50 %|-1544|94|8|26|
|H1+H2+H3+H4|94|32,98 %|-653|-6374|-156|9,23 %|-1518,5|94|7|25|
|Base|94|29,79 %|-489|-6210|-117|9,07 %|-1369,5|94|5|26|
|H1+H2|94|30,85 %|-516|-6237|-117|9,33 %|-1398|94|6|26|
|H1+H3|94|29,79 %|-479|-6200|-117|8,97 %|-1359,5|94|5|26|
|H2+H3|94|28,72 %|890|-4831|-156|7,05 %|2|93|5|27|
|H1+H2+H3|94|29,79 %|-479|-6200|-117|8,97 %|-1359,5|94|5|26|
|H2+H4|94|46,81 %|1349|-4372|-324|3,16 %|433,5|65|7|12|
|H1+H2+H4|94|32,98 %|-666|-6387|-156|9,36 %|-1532,5|94|7|25|
|H3+H4|94|37,23 %|4180|-1541|-324|4,60 %|3258,5|11|1|15|
|H1+H3+H4|94|32,98 %|-653|-6374|-156|9,23 %|-1518,5|94|7|25|
|H2+H3+H4|94|43,62 %|1103|-4618|-324|3,62 %|193|67|6|14|

### Compra original · 0 sin compra válida

|Salida|Ops.|Acierto|Neto USD|Δ +60|Peor|DD|Estrés|Antes de +60|Recupera|Sacrifica|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|94|47,87 %|5107|+0|-202|3,70 %|4163|0|0|0|
|Fija90|94|42,55 %|3696|-1411|-344|5,89 %|2772|0|4|9|
|H1+H4|94|29,79 %|-1280|-6387|-186|14,25 %|-2149,5|94|6|23|
|H1|94|29,79 %|-1130|-6237|-126|14,02 %|-2015|94|7|24|
|H2|94|37,23 %|475|-4632|-186|9,44 %|-426|88|4|14|
|H3|94|37,23 %|3495|-1612|-190|4,72 %|2577,5|49|3|13|
|H4|94|29,79 %|-1294|-6401|-186|14,39 %|-2161|94|6|23|
|H1+H2+H3+H4|94|29,79 %|-1267|-6374|-186|14,13 %|-2135,5|94|6|23|
|Base|94|28,72 %|-1103|-6210|-126|13,75 %|-1986,5|94|6|24|
|H1+H2|94|29,79 %|-1130|-6237|-126|14,02 %|-2015|94|7|24|
|H1+H3|94|28,72 %|-1093|-6200|-126|13,65 %|-1976,5|94|6|24|
|H2+H3|94|31,91 %|276|-4831|-186|9,34 %|-615|93|4|19|
|H1+H2+H3|94|28,72 %|-1093|-6200|-126|13,65 %|-1976,5|94|6|24|
|H2+H4|94|44,68 %|735|-4372|-344|4,06 %|-183,5|65|6|9|
|H1+H2+H4|94|29,79 %|-1280|-6387|-186|14,25 %|-2149,5|94|6|23|
|H3+H4|94|39,36 %|3566|-1541|-344|5,71 %|2641,5|11|3|11|
|H1+H3+H4|94|29,79 %|-1267|-6374|-186|14,13 %|-2135,5|94|6|23|
|H2+H3+H4|94|41,49 %|489|-4618|-344|4,01 %|-424|67|5|11|

## 2019–2021

[QC 41960046 · 861ce9ad0236c284814ce3eb29618342](https://www.quantconnect.com/project/41960046/861ce9ad0236c284814ce3eb29618342) · 21 ventanas. [Comparación](ANT/comparacion.csv) · [Máximos](ANT/picos.csv) · [Efecto de añadir cada variable](ANT/marginal.csv)

H1 apareció en 1 de 13 cinco minutos antes del mejor bid, 3 de 19 en el máximo, 16 de 18 cinco minutos después. El máximo se identifica al final. Se incluyen avisos posteriores a la salida y solo ventanas con datos comparables para cada instante.

### Compra con espera de cinco minutos · 2 sin compra válida

|Salida|Ops.|Acierto|Neto USD|Δ +60|Peor|DD|Estrés|Antes de +60|Recupera|Sacrifica|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|19|15,79 %|-1260|+0|-294|12,86 %|-1629,5|0|0|0|
|Fija90|19|31,58 %|-1254|+6|-297|12,76 %|-1646|0|3|0|
|H1+H4|19|26,32 %|-793|+467|-243|9,29 %|-1192,5|19|3|1|
|H1|19|21,05 %|-910|+350|-243|9,25 %|-1338,5|19|2|1|
|H2|19|5,26 %|-1237|+23|-222|12,37 %|-1626|19|0|2|
|H3|19|21,05 %|-1280|-20|-297|12,85 %|-1696,5|11|1|0|
|H4|19|26,32 %|-803|+457|-243|9,39 %|-1225|19|3|1|
|H1+H2+H3+H4|19|26,32 %|-793|+467|-243|9,29 %|-1192,5|19|3|1|
|Base|19|21,05 %|-880|+380|-243|8,95 %|-1301|19|2|1|
|H1+H2|19|21,05 %|-910|+350|-243|9,25 %|-1338,5|19|2|1|
|H1+H3|19|21,05 %|-910|+350|-243|9,25 %|-1338,5|19|2|1|
|H2+H3|19|5,26 %|-1100|+160|-222|11,00 %|-1487|19|0|2|
|H1+H2+H3|19|21,05 %|-910|+350|-243|9,25 %|-1338,5|19|2|1|
|H2+H4|19|15,79 %|-1445|-185|-357|14,45 %|-1847|17|2|2|
|H1+H2+H4|19|26,32 %|-793|+467|-243|9,29 %|-1192,5|19|3|1|
|H3+H4|19|26,32 %|-1365|-105|-297|13,87 %|-1757|2|2|0|
|H1+H3+H4|19|26,32 %|-793|+467|-243|9,29 %|-1192,5|19|3|1|
|H2+H3+H4|19|10,53 %|-1551|-291|-357|15,51 %|-1957,5|18|1|2|

### Compra original · 6 sin compra válida

|Salida|Ops.|Acierto|Neto USD|Δ +60|Peor|DD|Estrés|Antes de +60|Recupera|Sacrifica|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|15|20,00 %|-898|+0|-344|11,64 %|-1163|0|0|0|
|Fija90|15|33,33 %|-473|+425|-338|8,61 %|-766,5|0|2|0|
|H1+H4|15|26,67 %|-420|+478|-168|4,29 %|-704,5|15|2|1|
|H1|15|20,00 %|-592|+306|-168|5,92 %|-893|15|2|2|
|H2|15|6,67 %|-695|+203|-139|6,95 %|-978|15|0|2|
|H3|15|26,67 %|-482|+416|-249|8,96 %|-777,5|9|1|0|
|H4|15|26,67 %|-435|+463|-168|4,44 %|-737|15|2|1|
|H1+H2+H3+H4|15|26,67 %|-420|+478|-168|4,29 %|-704,5|15|2|1|
|Base|15|26,67 %|-562|+336|-168|5,62 %|-855,5|15|3|2|
|H1+H2|15|20,00 %|-592|+306|-168|5,92 %|-893|15|2|2|
|H1+H3|15|20,00 %|-592|+306|-168|5,92 %|-893|15|2|2|
|H2+H3|15|6,67 %|-618|+280|-139|6,18 %|-901|15|0|2|
|H1+H2+H3|15|20,00 %|-592|+306|-168|5,92 %|-893|15|2|2|
|H2+H4|15|6,67 %|-711|+187|-192|7,11 %|-998|14|0|2|
|H1+H2+H4|15|26,67 %|-420|+478|-168|4,29 %|-704,5|15|2|1|
|H3+H4|15|33,33 %|-584|+314|-338|8,69 %|-877,5|2|2|0|
|H1+H3+H4|15|26,67 %|-420|+478|-168|4,29 %|-704,5|15|2|1|
|H2+H3+H4|15|6,67 %|-817|+81|-192|8,17 %|-1108,5|15|0|2|

## Abril 2016–2018

[QC 41960221 · 637ddd75839f3c1651c8823652497267](https://www.quantconnect.com/project/41960221/637ddd75839f3c1651c8823652497267) · 33 ventanas. [Comparación](HIST/comparacion.csv) · [Máximos](HIST/picos.csv) · [Efecto de añadir cada variable](HIST/marginal.csv)

H1 apareció en 6 de 25 cinco minutos antes del mejor bid, 1 de 29 en el máximo, 26 de 26 cinco minutos después. El máximo se identifica al final. Se incluyen avisos posteriores a la salida y solo ventanas con datos comparables para cada instante.

### Compra con espera de cinco minutos · 4 sin compra válida

|Salida|Ops.|Acierto|Neto USD|Δ +60|Peor|DD|Estrés|Antes de +60|Recupera|Sacrifica|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|29|44,83 %|-22|+0|-322|7,97 %|-402|0|0|0|
|Fija90|29|44,83 %|331|+353|-227|8,72 %|-58|0|3|3|
|H1+H4|29|20,69 %|-546|-524|-227|6,96 %|-930|29|2|9|
|H1|29|17,24 %|-593|-571|-227|6,94 %|-970|29|1|9|
|H2|29|24,14 %|-480|-458|-307|6,68 %|-880|27|1|7|
|H3|29|34,48 %|508|+530|-262|7,61 %|122,5|12|0|3|
|H4|29|20,69 %|-597|-575|-227|6,97 %|-981,5|29|2|9|
|H1+H2+H3+H4|29|20,69 %|-546|-524|-227|6,96 %|-930|29|2|9|
|Base|29|17,24 %|-576|-554|-227|6,87 %|-953|29|1|9|
|H1+H2|29|17,24 %|-593|-571|-227|6,94 %|-970|29|1|9|
|H1+H3|29|17,24 %|-587|-565|-227|6,88 %|-964|29|1|9|
|H2+H3|29|20,69 %|-407|-385|-262|6,15 %|-809,5|29|0|7|
|H1+H2+H3|29|17,24 %|-587|-565|-227|6,88 %|-964|29|1|9|
|H2+H4|29|24,14 %|-361|-339|-227|6,97 %|-739|23|0|6|
|H1+H2+H4|29|20,69 %|-546|-524|-227|6,96 %|-930|29|2|9|
|H3+H4|29|41,38 %|308|+330|-227|7,93 %|-77|4|2|3|
|H1+H3+H4|29|20,69 %|-546|-524|-227|6,96 %|-930|29|2|9|
|H2+H3+H4|29|24,14 %|-343|-321|-227|6,79 %|-725|24|0|6|

### Compra original · 10 sin compra válida

|Salida|Ops.|Acierto|Neto USD|Δ +60|Peor|DD|Estrés|Antes de +60|Recupera|Sacrifica|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|23|43,48 %|-240|+0|-282|7,73 %|-523|0|0|0|
|Fija90|23|34,78 %|-396|-156|-187|8,35 %|-664|0|1|3|
|H1+H4|23|17,39 %|-690|-450|-187|7,05 %|-970,5|23|0|6|
|H1|23|17,39 %|-759|-519|-187|7,59 %|-1034,5|23|0|6|
|H2|23|26,09 %|-651|-411|-267|7,09 %|-941,5|21|1|5|
|H3|23|30,43 %|-204|+36|-222|8,23 %|-474|8|0|3|
|H4|23|17,39 %|-755|-515|-187|7,55 %|-1034,5|23|0|6|
|H1+H2+H3+H4|23|17,39 %|-690|-450|-187|7,05 %|-970,5|23|0|6|
|Base|23|17,39 %|-748|-508|-187|7,48 %|-1023,5|23|0|6|
|H1+H2|23|17,39 %|-759|-519|-187|7,59 %|-1034,5|23|0|6|
|H1+H3|23|17,39 %|-759|-519|-187|7,59 %|-1034,5|23|0|6|
|H2+H3|23|26,09 %|-592|-352|-222|6,50 %|-886|23|1|5|
|H1+H2+H3|23|17,39 %|-759|-519|-187|7,59 %|-1034,5|23|0|6|
|H2+H4|23|26,09 %|-566|-326|-187|7,44 %|-841|17|0|4|
|H1+H2+H4|23|17,39 %|-690|-450|-187|7,05 %|-970,5|23|0|6|
|H3+H4|23|34,78 %|-363|-123|-187|8,03 %|-632|2|1|3|
|H1+H3+H4|23|17,39 %|-690|-450|-187|7,05 %|-970,5|23|0|6|
|H2+H3+H4|23|26,09 %|-556|-316|-187|7,34 %|-830,5|18|0|4|

## ¿Cuándo avisa realmente?

La [cuarta corrida de QC](https://www.quantconnect.com/project/41960266/6e450add87e68a4896687a1f3e05ebad) reconstruyó el selector desde 2020. Confirmó las 94 admisiones y coincidieron todos los campos de los 36 resúmenes de rendimiento de 2022–2026. Para el 29 de diciembre de 2026 se evaluaron las tres ventanas y no se admitió ninguna entrada. El selector registró 375 minutos de NVDA dentro de su ventana de seguimiento. No se obtuvo una muestra operada nueva.

Los siguientes conteos son un diagnóstico retrospectivo adicional de la cuarta corrida con compra +6. Se comparan los primeros avisos con la primera aparición del mejor bid conjunto entre +17 y el límite. Un aviso anterior puede coincidir con la mejor ejecución si el máximo ocurre al minuto siguiente. La columna central incluye el propio minuto de máximo.

|H1+H4|Avisos iniciales|Antes del máximo|Entre el máximo y 5 minutos después|Más tarde|
|---|---:|---:|---:|---:|
|Call|29|26|3|0|
|Put|36|32|3|1|
|Strangle|29|23|5|1|
|Total|94|81|11|2|

El pico estaba a entre uno y cinco minutos de distancia en 430 de 6.862 minutos de decisión posibles (6,27 %). Entre los 2.362 minutos que activaban H1+H4, solo 61 (2,58 %) precedían así al máximo. El máximo acababa de ocurrir o coincidía con el aviso en 151 (6,39 %), frente al 7,62 % de todos los minutos. El deterioro no localiza bien el máximo. Cada operación genera observaciones solapadas, incluidas observaciones en sombra posteriores a la venta. Estos porcentajes no son probabilidades futuras calibradas.

H3+H4 generó un primer aviso antes del límite en 18 de las 94 posiciones. Trece de esos 18 casos correspondían a strangles, tres a calls y dos a puts. Dejar correr por falta de señal explica buena parte de su diferencia frente a la política principal. [Conteos por familia](avisos.csv).

## Decisión

Mantener la espera de cinco minutos con referencia +60 como control de investigación. La política principal empeoró el neto en 6.387 USD en el tramo reciente, lo mejoró en 467 USD en 2019–2021 y lo empeoró en 524 USD en el histórico inicial. El propio control perdió en los dos tramos anteriores. No existe evidencia de que el horizonte fijo sea universalmente óptimo ni una prueba prospectiva de rentabilidad. Si se sigue explorando, la pregunta pendiente es qué distingue una pausa recuperable de la pérdida de la tesis de entrada. La política debe demostrar mejora neta contra un control de duración comparable.

