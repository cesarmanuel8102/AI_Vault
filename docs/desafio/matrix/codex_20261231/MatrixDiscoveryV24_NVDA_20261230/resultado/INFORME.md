# NVDA Matrix Discovery V24 · Resultado de los cuatro experimentos

**No adoptar V24.** El especialista deja 1.232 USD frente a 1.271 del modelo de frecuencias y 4.439 de la espera de cinco minutos. Se reproducen los controles históricos y se conserva V23. Las muestras se reutilizaron. Los USD son netos simulados de carteras internas en LEAN, sin órdenes nativas.

[Comité final](../FALLO.md) · [Resumen](resumen.csv) · [Diagnóstico de cruces](diagnostico.csv) · [Contribución de grupos](ablacion.csv) · [Comparaciones pareadas](pares.csv) · [Carteras](carteras.csv) · [Predicción](prediccion.csv) · [Trayectorias](trayectoria.csv)

## Lectura conjunta

Los tres tramos suman 148 ventanas admitidas, 367 alternativas contando los contratos originales y 136 pronósticos con historial. El efectivo por falta de historial o por decisión se conserva en el resultado. Cada tramo comienza en 10.000 USD. Se suman resultados monetarios sin componer. DD es la mayor caída de saldos cerrados dentro de un tramo. No hay ajuste por exposición equivalente.

|Cartera|Cierres|Acierto %|Neto|Peor|Mayor DD %|Estrés|
|---|---:|---:|---:|---:|---:|---:|
|Espera cinco minutos|142|45,77|4.439|−322|12,86|2.748,50|
|V13-A|132|43,94|3.969|−344|11,64|2.477|
|V22|135|40,00|1.285|−322|11,03|−232,50|
|V23 E2|70|48,57|124|−344|6,08|−558,50|
|V23 E3|69|34,78|−1.315|−344|8,30|−1.977|
|Frecuencia histórica|34|50,00|1.271|−248|4,34|889|
|Todos los grupos|33|48,48|675|−248|4,34|307|
|Mínimo|34|50,00|1.150|−248|4,34|766|
|V24 especialista|33|51,52|1.232|−248|4,00|858|
|Efectivo|0|—|0|—|0|0|
|Clase futura conocida, imposible en vivo|26|88,46|6.361|−46|0,55|5.871,50|

## Qué se consiguió y qué falló

1. **Trayectorias.** Las 136 pronosticadas incluyen 96 casos de rango y 40 cruces. V24 eligió rango como clase más probable en todas. El 70,59 % de acierto idéntico a la regla trivial se reduce a 20 % al dar el mismo peso a cada una de las cinco clases agrupadas. Incluso en las 4.359 predicciones de la población amplia se obtuvo siempre rango. Ello no implica que la probabilidad combinada de las otras cuatro clases fuera siempre inferior a 50 %. La regla de compra utiliza todo el vector. En el tramo reciente hubo 25 cruces entre las 92 admitidas con pronóstico. Los cinco casos de alza sostenida tocaron la barrera al minuto 33 de mediana y las nueve bajas sostenidas al 28. Son descripciones de muestras pequeñas. Sigue sin haber pronóstico independiente del pico, la duración ni de una causa económica.
2. **Relaciones.** El error de probabilidad Brier ponderado por ventana fue 0,51173 en el prior, 0,49947 con todos los grupos y 0,52109 en el especialista. Menor es mejor. El modelo global redujo el error un 2,40 % frente al prior pero dejó 596 USD menos. El especialista empeoró un 1,83 %. Ninguna banda corregida avala su superioridad. Los datos de NVDA mejoraron individualmente frente al prior y al agregarlos al resto en los tres tramos admitidos. La aportación al agregarlos al final fue de 0,01651, 0,02516 y 0,00539 en orden reciente a antiguo. Esto no prueba rentabilidad de una cartera solo NVDA. El grupo contiene dos retornos redundantes que reciben así más peso. Esa duplicación se conservó para no cambiar el modelo tras medir.
3. **Selección mínima.** La máscara utilizada fue vacía 114 veces y completa 22. La máscara completa también es la referencia de arranque. No se probó que el conjunto vacío sea óptimo. El criterio aprendía en una población con aproximadamente 58,5 % de rango frente al 70,6 % en admitidas. Esta diferencia sugiere comprobar el efecto del selector. No identifica por sí sola una causa.
4. **Especialistas.** V24 supera al global en 557 USD y al mínimo en 82, pero cede 39 respecto al prior. Solo compró 33 de las 148 ventanas, 31 en el tramo reciente. Frente a la espera se perdieron 389 USD en posiciones comunes y 2.818 en la diferencia de cobertura, el 87,9 % del déficit. En 2022–26 V24 dio 1.594 USD y sin su mejor día quedaron 816. En 2019–21 estuvo en efectivo y en 2016–18 perdió 362 en dos cierres. Limitar las operaciones reduce exposición. No prueba superioridad a igual riesgo.

## Contrafactual decisivo

Conocer de antemano la categoría correcta, pero usar exclusivamente pagos estimados con datos anteriores, produce 6.361 USD. Esto incluye 716 USD en 2019–21 y 466 en 2016–18, dos compras en cada caso. En 2022–26 produjo 5.179 USD frente a 5.721 de la espera, y con estrés 4.828 frente a 4.780. La representación no queda eliminada por el criterio estresado del oráculo, aunque la ventaja reciente bajo estrés fue apenas 48 USD. Ningún modelo anticipó con suficiente fiabilidad esas clases. Usar el resultado del oráculo para escoger nuevas reglas convertiría la siguiente prueba sobre estas fechas en exploración.

## Verificación

La [primera corrida reciente](https://www.quantconnect.com/project/41965389/ed93f40fc77e2366710156c3cb7322e6) se conservó en inicial/. La réplica corrigió el denominador del remuestreo y añadió descomposición de cobertura. Se verificó igualdad exacta de todos los resúmenes comparables salvo la banda modificada. Los resultados siguientes utilizan la réplica y los otros dos tramos con el mismo código de cálculo. Ver REVISION.md para las objeciones anteriores a la corrección.


## 2022 al 28 de diciembre de 2026

[QC 41965389 · b56dc4ea9659f0259b1e5e62e6288ff2](https://www.quantconnect.com/project/41965389/b56dc4ea9659f0259b1e5e62e6288ff2) · [carteras](DYN/carteras.csv) · [prediccion](DYN/prediccion.csv) · [trayectoria](DYN/trayectoria.csv) · [pares](DYN/pares.csv)

2651 ventanas amplias, 94 admitidas, 242 alternativas de contrato incluida la original. Sin cierre en el conjunto amplio fuera de cartera, 0. Etiquetas de trayectoria ausentes [amplias, admitidas] = [0, 0].

|Política|Cierres|Acierto %|Neto|Peor cierre*|DD %|Estrés|Sin mejor día|Intentos|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|94|52,13|5721|-183|3,58|4780,0|4426|—|
|V13-A|94|47,87|5107|-202|3,70|4163,0|3868|—|
|V22|93|43,01|2329|-234|5,27|1416,5|1090|—|
|efectivo|0|—|0|—|0,00|0,0|0|—|
|E2|55|49,09|743|-234|3,19|296,0|435|—|
|E3|54|35,19|-18|-234|4,09|-416,0|-261|—|
|prior|31|54,84|1705|-227|3,11|1363,5|927|31|
|global|29|55,17|1345|-234|3,22|1026,5|689|30|
|minimo|31|54,84|1584|-234|4,00|1240,5|806|31|
|V24|31|54,84|1594|-234|4,00|1250,5|816|31|
|claseReal|22|86,36|5179|-46|0,55|4828,0|3884|23|

* Si todas las compras ganaron y existen ventanas sin compra, el mínimo de la serie es cero por el efectivo. En ese caso se deja sin informar la peor compra.

### Atribución de V24

|Control|Compras comunes|Δ común|Δ cobertura|Δ estrés|Límite inferior|Estrés sin mejor día|Ganadoras perdidas|Recuperadas|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|31|-483|-3644|-3529,5|-7347,07|-3738,0|35|3|
|V13-A|31|-242|-3271|-2912,5|-6730,07|-3138,5|29|1|
|V22|31|1299|-2034|-166,0|-3983,57|-771,0|28|5|
|E2|30|583|268|954,5|-2863,07|231,0|13|3|
|E3|27|702|910|1666,5|-2151,07|943,0|10|8|
|prior|31|-111|0|-113,0|-3930,57|-123,0|0|0|
|global|26|126|123|224,0|-3593,57|63,0|1|2|
|minimo|31|10|0|10,0|-3807,57|0,0|0|0|
|claseReal|12|-250|-3335|-3577,5|—|-3738,5|10|8|

### Admitidas

92 predicciones, 92 con datos completos, 82 con soporte de régimen. Acierto medio por clase presente 20,00 %. Predecir rango siempre alcanzaría 72,83 %.

|Clase real|N|Cruce min|Pico abs. pb|Final pb|Acierto clase %|Rango|↑|↑ rev.|↓|↓ rev.|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Rango|67|—|97,26|12,98|100,0|67|0|0|0|0|
|Subida sostenida|5|33,0|159,68|142,44|0,0|5|0|0|0|0|
|Subida revertida|4|39,0|181,92|95,36|0,0|4|0|0|0|0|
|Bajada sostenida|9|28,0|228,52|-218,93|0,0|9|0|0|0|0|
|Bajada revertida|7|44,0|171,94|-90,17|0,0|7|0|0|0|0|

|Predictores|Brier ↓|Acierto %|Elegido por mínimo|Δ Brier a favor de V24|Límite inferior|
|---|---:|---:|---:|---:|---:|
|prior|0,49883|72,83|77|-0,00859|-0,04150|
|mercado|0,50548|72,83|0|-0,00193|-0,03484|
|sector|0,50969|72,83|0|0,00228|-0,03063|
|mercado+sector|0,50943|72,83|0|0,00201|-0,03090|
|accion|0,49279|72,83|0|-0,01463|-0,04753|
|mercado+accion|0,49190|72,83|0|-0,01552|-0,04843|
|sector+accion|0,48992|72,83|0|-0,01750|-0,05040|
|mercado+sector+accion|0,50253|72,83|0|-0,00489|-0,03779|
|opcion|0,48008|72,83|0|-0,02734|-0,06025|
|mercado+opcion|0,48261|72,83|0|-0,02481|-0,05771|
|sector+opcion|0,50435|72,83|0|-0,00307|-0,03597|
|mercado+sector+opcion|0,50045|72,83|0|-0,00697|-0,03987|
|accion+opcion|0,47444|72,83|0|-0,03298|-0,06589|
|mercado+accion+opcion|0,47338|72,83|0|-0,03404|-0,06694|
|sector+accion+opcion|0,48614|72,83|0|-0,02128|-0,05419|
|global|0,48395|72,83|15|-0,02347|-0,05638|
|minimo|0,49838|72,83|—|-0,00904|-0,04194|
|V24|0,50742|72,83|—|0,00000|—|

### Muestra amplia, incluye admitidas

2538 predicciones, 2537 con datos completos, 2390 con soporte de régimen. Acierto medio por clase presente 20,00 %. Predecir rango siempre alcanzaría 57,09 %.

|Clase real|N|Cruce min|Pico abs. pb|Final pb|Acierto clase %|Rango|↑|↑ rev.|↓|↓ rev.|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Rango|1449|—|53,25|3,60|100,0|1449|0|0|0|0|
|Subida sostenida|298|35,5|104,34|92,77|0,0|298|0|0|0|0|
|Subida revertida|209|32,0|83,61|42,00|0,0|209|0|0|0|0|
|Bajada sostenida|309|33,0|118,79|-96,29|0,0|309|0|0|0|0|
|Bajada revertida|273|30,0|83,48|-36,18|0,0|273|0|0|0|0|

|Predictores|Brier ↓|Acierto %|Elegido por mínimo|Δ Brier a favor de V24|Límite inferior|
|---|---:|---:|---:|---:|---:|
|prior|0,62866|57,09|2227|-0,00149|-0,00812|
|mercado|0,64169|57,09|0|0,01155|0,00491|
|sector|0,63915|57,09|0|0,00900|0,00236|
|mercado+sector|0,63826|57,09|0|0,00812|0,00148|
|accion|0,63659|57,09|0|0,00645|-0,00019|
|mercado+accion|0,63861|57,05|0|0,00846|0,00182|
|sector+accion|0,63588|57,05|0|0,00574|-0,00090|
|mercado+sector+accion|0,63907|57,09|0|0,00892|0,00229|
|opcion|0,63292|57,09|0|0,00277|-0,00387|
|mercado+opcion|0,63634|57,09|0|0,00620|-0,00044|
|sector+opcion|0,63603|57,09|0|0,00588|-0,00075|
|mercado+sector+opcion|0,63969|57,21|0|0,00955|0,00291|
|accion+opcion|0,63491|57,01|0|0,00477|-0,00187|
|mercado+accion+opcion|0,63770|57,09|0|0,00755|0,00091|
|sector+accion+opcion|0,63604|57,09|0|0,00589|-0,00074|
|global|0,63808|57,05|311|0,00794|0,00130|
|minimo|0,62898|57,09|—|-0,00116|-0,00780|
|V24|0,63015|57,09|—|0,00000|—|

SHA-256 de main.py `70c45588cdb7144485f13574d95d960f87dfa6e9fbb637592bf9bf7c765ffdd9`

## 2019–2021

[QC 41965758 · 9f44fb5ecd46bd2abc3d84cae37b049f](https://www.quantconnect.com/project/41965758/9f44fb5ecd46bd2abc3d84cae37b049f) · [carteras](ANT/carteras.csv) · [prediccion](ANT/prediccion.csv) · [trayectoria](ANT/trayectoria.csv) · [pares](ANT/pares.csv)

1181 ventanas amplias, 21 admitidas, 52 alternativas de contrato incluida la original. Sin cierre en el conjunto amplio fuera de cartera, 0. Etiquetas de trayectoria ausentes [amplias, admitidas] = [0, 0].

|Política|Cierres|Acierto %|Neto|Peor cierre*|DD %|Estrés|Sin mejor día|Intentos|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|19|15,79|-1260|-294|12,86|-1629,5|-1610|—|
|V13-A|15|20,00|-898|-344|11,64|-1163,0|-1214|—|
|V22|17|11,76|-1076|-216|11,03|-1370,5|-1232|—|
|efectivo|0|—|0|—|0,00|0,0|0|—|
|E2|3|0,00|-608|-344|6,08|-642,5|-608|—|
|E3|7|14,29|-830|-344|8,30|-981,5|-1038|—|
|prior|0|—|0|—|0,00|0,0|0|0|
|global|1|0,00|-236|-236|2,36|-245,0|-236|1|
|minimo|0|—|0|—|0,00|0,0|0|0|
|V24|0|—|0|—|0,00|0,0|0|0|
|claseReal|2|100,00|716|—|0,00|639,5|208|3|

* Si todas las compras ganaron y existen ventanas sin compra, el mínimo de la serie es cero por el efectivo. En ese caso se deja sin informar la peor compra.

### Atribución de V24

|Control|Compras comunes|Δ común|Δ cobertura|Δ estrés|Límite inferior|Estrés sin mejor día|Ganadoras perdidas|Recuperadas|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|0|0|1260|1629,5|4,00|1321,5|3|0|
|V13-A|0|0|898|1163,0|-462,50|807,5|3|0|
|V22|0|0|1076|1370,5|-255,00|1114,0|2|0|
|E2|0|0|608|642,5|-983,00|287,0|0|0|
|E3|0|0|830|981,5|-644,00|626,0|1|0|
|prior|0|0|0|0,0|-1625,50|0,0|0|0|
|global|0|0|236|245,0|-1380,50|0,0|0|0|
|minimo|0|0|0|0,0|-1625,50|0,0|0|0|
|claseReal|0|0|-716|-639,5|—|-639,5|2|0|

### Admitidas

20 predicciones, 20 con datos completos, 20 con soporte de régimen. Acierto medio por clase presente 25,00 %. Predecir rango siempre alcanzaría 65,00 %.

|Clase real|N|Cruce min|Pico abs. pb|Final pb|Acierto clase %|Rango|↑|↑ rev.|↓|↓ rev.|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Rango|13|—|62,88|-19,11|100,0|13|0|0|0|0|
|Subida sostenida|3|57,0|252,33|252,33|0,0|3|0|0|0|0|
|Subida revertida|0|—|—|—|—|0|0|0|0|0|
|Bajada sostenida|2|27,5|248,03|-176,02|0,0|2|0|0|0|0|
|Bajada revertida|2|31,5|229,67|-133,09|0,0|2|0|0|0|0|

|Predictores|Brier ↓|Acierto %|Elegido por mínimo|Δ Brier a favor de V24|Límite inferior|
|---|---:|---:|---:|---:|---:|
|prior|0,54834|65,00|18|-0,02515|-0,12588|
|mercado|0,55708|65,00|0|-0,01641|-0,11714|
|sector|0,58131|65,00|0|0,00782|-0,09291|
|mercado+sector|0,55709|65,00|0|-0,01641|-0,11713|
|accion|0,54024|65,00|0|-0,03325|-0,13398|
|mercado+accion|0,56705|65,00|0|-0,00645|-0,10717|
|sector+accion|0,52747|65,00|0|-0,04602|-0,14675|
|mercado+sector+accion|0,54576|65,00|0|-0,02773|-0,12846|
|opcion|0,56406|65,00|0|-0,00944|-0,11016|
|mercado+opcion|0,55058|65,00|0|-0,02291|-0,12364|
|sector+opcion|0,57425|65,00|0|0,00076|-0,09997|
|mercado+sector+opcion|0,56741|65,00|0|-0,00608|-0,10681|
|accion+opcion|0,54636|65,00|0|-0,02713|-0,12786|
|mercado+accion+opcion|0,57303|65,00|0|-0,00046|-0,10119|
|sector+accion+opcion|0,55622|65,00|0|-0,01728|-0,11800|
|global|0,54225|65,00|2|-0,03124|-0,13196|
|minimo|0,54894|65,00|—|-0,02455|-0,12528|
|V24|0,57349|65,00|—|0,00000|—|

### Muestra amplia, incluye admitidas

1036 predicciones, 1033 con datos completos, 903 con soporte de régimen. Acierto medio por clase presente 20,00 %. Predecir rango siempre alcanzaría 60,62 %.

|Clase real|N|Cruce min|Pico abs. pb|Final pb|Acierto clase %|Rango|↑|↑ rev.|↓|↓ rev.|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Rango|628|—|48,39|4,41|100,0|628|0|0|0|0|
|Subida sostenida|117|35,0|88,15|80,29|0,0|117|0|0|0|0|
|Subida revertida|98|34,0|59,80|29,37|0,0|98|0|0|0|0|
|Bajada sostenida|102|31,0|111,30|-92,84|0,0|102|0|0|0|0|
|Bajada revertida|91|27,0|78,54|-33,43|0,0|91|0|0|0|0|

|Predictores|Brier ↓|Acierto %|Elegido por mínimo|Δ Brier a favor de V24|Límite inferior|
|---|---:|---:|---:|---:|---:|
|prior|0,59780|60,62|796|-0,00574|-0,01735|
|mercado|0,60866|60,62|0|0,00512|-0,00648|
|sector|0,61032|60,62|0|0,00678|-0,00483|
|mercado+sector|0,61340|60,62|0|0,00986|-0,00175|
|accion|0,60572|60,62|0|0,00218|-0,00943|
|mercado+accion|0,60674|60,62|0|0,00320|-0,00841|
|sector+accion|0,60694|60,62|0|0,00340|-0,00821|
|mercado+sector+accion|0,61146|60,62|0|0,00792|-0,00369|
|opcion|0,59702|60,62|0|-0,00652|-0,01813|
|mercado+opcion|0,60185|60,62|0|-0,00169|-0,01330|
|sector+opcion|0,59987|60,62|0|-0,00367|-0,01527|
|mercado+sector+opcion|0,60666|60,62|0|0,00313|-0,00848|
|accion+opcion|0,60133|60,62|0|-0,00221|-0,01382|
|mercado+accion+opcion|0,60658|60,62|0|0,00304|-0,00857|
|sector+accion+opcion|0,60637|60,62|0|0,00283|-0,00878|
|global|0,60584|60,62|240|0,00230|-0,00931|
|minimo|0,60134|60,62|—|-0,00220|-0,01381|
|V24|0,60354|60,62|—|0,00000|—|

SHA-256 de main.py `0be2acee4b4d67b817a37826d60f348266dd4e400af953f1feef12d0dec32c62`

## Abril 2016–2018

[QC 41965936 · 6504a84fd6084a1f58ff261671d3163f](https://www.quantconnect.com/project/41965936/6504a84fd6084a1f58ff261671d3163f) · [carteras](HIST/carteras.csv) · [prediccion](HIST/prediccion.csv) · [trayectoria](HIST/trayectoria.csv) · [pares](HIST/pares.csv)

945 ventanas amplias, 33 admitidas, 73 alternativas de contrato incluida la original. Sin cierre en el conjunto amplio fuera de cartera, 1. Etiquetas de trayectoria ausentes [amplias, admitidas] = [0, 0].

|Política|Cierres|Acierto %|Neto|Peor cierre*|DD %|Estrés|Sin mejor día|Intentos|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|29|44,83|-22|-322|7,97|-402,0|-390|—|
|V13-A|23|43,48|-240|-282|7,73|-523,0|-618|—|
|V22|25|48,00|32|-322|7,06|-278,5|-396|—|
|efectivo|0|—|0|—|0,00|0,0|0|—|
|E2|12|58,33|-11|-322|6,06|-212,0|-389|—|
|E3|8|50,00|-467|-322|5,61|-579,5|-531|—|
|prior|3|0,00|-434|-248|4,34|-474,5|-434|3|
|global|3|0,00|-434|-248|4,34|-474,5|-434|3|
|minimo|3|0,00|-434|-248|4,34|-474,5|-434|3|
|V24|2|0,00|-362|-248|3,62|-392,5|-362|2|
|claseReal|2|100,00|466|—|0,00|404,0|38|3|

* Si todas las compras ganaron y existen ventanas sin compra, el mínimo de la serie es cero por el efectivo. En ese caso se deja sin informar la peor compra.

### Atribución de V24

|Control|Compras comunes|Δ común|Δ cobertura|Δ estrés|Límite inferior|Estrés sin mejor día|Ganadoras perdidas|Recuperadas|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|2|94|-434|9,5|-1089,53|-95,0|13|0|
|V13-A|2|79|-201|130,5|-968,52|31,5|10|0|
|V22|2|163|-557|-114,0|-1213,03|-213,0|12|0|
|E2|2|163|-514|-180,5|-1279,53|-275,0|7|0|
|E3|2|133|-28|187,0|-912,02|105,0|4|0|
|prior|2|0|72|82,0|-1017,02|0,0|0|0|
|global|2|0|72|82,0|-1017,02|0,0|0|0|
|minimo|2|0|72|82,0|-1017,02|0,0|0|0|
|claseReal|0|0|-828|-796,5|—|-796,5|2|0|

### Admitidas

24 predicciones, 24 con datos completos, 22 con soporte de régimen. Acierto medio por clase presente 20,00 %. Predecir rango siempre alcanzaría 66,67 %.

|Clase real|N|Cruce min|Pico abs. pb|Final pb|Acierto clase %|Rango|↑|↑ rev.|↓|↓ rev.|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Rango|16|—|68,37|0,12|100,0|16|0|0|0|0|
|Subida sostenida|2|41,5|115,20|112,80|0,0|2|0|0|0|0|
|Subida revertida|1|54,0|116,60|101,79|0,0|1|0|0|0|0|
|Bajada sostenida|2|58,5|237,27|-237,27|0,0|2|0|0|0|0|
|Bajada revertida|3|39,0|132,20|-31,23|0,0|3|0|0|0|0|

|Predictores|Brier ↓|Acierto %|Elegido por mínimo|Δ Brier a favor de V24|Límite inferior|
|---|---:|---:|---:|---:|---:|
|prior|0,53070|66,67|19|0,00089|-0,06131|
|mercado|0,52455|66,67|0|-0,00526|-0,06746|
|sector|0,54560|66,67|0|0,01579|-0,04641|
|mercado+sector|0,52012|66,67|0|-0,00968|-0,07189|
|accion|0,51763|66,67|0|-0,01218|-0,07438|
|mercado+accion|0,50220|66,67|0|-0,02761|-0,08981|
|sector+accion|0,51071|66,67|0|-0,01909|-0,08130|
|mercado+sector+accion|0,51655|66,67|0|-0,01326|-0,07546|
|opcion|0,54781|66,67|0|0,01800|-0,04420|
|mercado+opcion|0,49950|66,67|0|-0,03031|-0,09251|
|sector+opcion|0,52885|66,67|0|-0,00095|-0,06316|
|mercado+sector+opcion|0,52869|66,67|0|-0,00112|-0,06332|
|accion+opcion|0,54076|66,67|0|0,01095|-0,05125|
|mercado+accion+opcion|0,51886|66,67|0|-0,01095|-0,07315|
|sector+accion+opcion|0,54016|66,67|0|0,01035|-0,05185|
|global|0,52330|66,67|5|-0,00650|-0,06871|
|minimo|0,52644|66,67|—|-0,00337|-0,06558|
|V24|0,52981|66,67|—|0,00000|—|

### Muestra amplia, incluye admitidas

785 predicciones, 782 con datos completos, 718 con soporte de régimen. Acierto medio por clase presente 20,00 %. Predecir rango siempre alcanzaría 60,51 %.

|Clase real|N|Cruce min|Pico abs. pb|Final pb|Acierto clase %|Rango|↑|↑ rev.|↓|↓ rev.|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Rango|475|—|52,02|-0,97|100,0|475|0|0|0|0|
|Subida sostenida|78|32,5|104,75|93,07|0,0|78|0|0|0|0|
|Subida revertida|67|33,0|61,79|35,27|0,0|67|0|0|0|0|
|Bajada sostenida|90|36,0|111,00|-95,75|0,0|90|0|0|0|0|
|Bajada revertida|75|28,0|69,66|-27,57|0,0|75|0|0|0|0|

|Predictores|Brier ↓|Acierto %|Elegido por mínimo|Δ Brier a favor de V24|Límite inferior|
|---|---:|---:|---:|---:|---:|
|prior|0,59751|60,51|624|-0,00084|-0,01115|
|mercado|0,60358|60,51|0|0,00522|-0,00508|
|sector|0,60081|60,51|0|0,00246|-0,00784|
|mercado+sector|0,60459|60,51|0|0,00623|-0,00407|
|accion|0,59729|60,51|0|-0,00107|-0,01137|
|mercado+accion|0,59621|60,51|0|-0,00214|-0,01245|
|sector+accion|0,59299|60,51|0|-0,00537|-0,01567|
|mercado+sector+accion|0,59494|60,51|0|-0,00342|-0,01372|
|opcion|0,60062|60,51|0|0,00227|-0,00804|
|mercado+opcion|0,59936|60,51|0|0,00101|-0,00930|
|sector+opcion|0,60030|60,51|0|0,00195|-0,00836|
|mercado+sector+opcion|0,60081|60,51|0|0,00245|-0,00785|
|accion+opcion|0,59830|60,51|0|-0,00006|-0,01036|
|mercado+accion+opcion|0,59405|60,51|0|-0,00430|-0,01461|
|sector+accion+opcion|0,59490|60,51|0|-0,00346|-0,01376|
|global|0,59805|60,51|161|-0,00030|-0,01061|
|minimo|0,59714|60,51|—|-0,00121|-0,01152|
|V24|0,59835|60,51|—|0,00000|—|

SHA-256 de main.py `35bcaebe8e84c04af9f1f80cbf8325323b2740f7365f7a592cd572fbf92d5df4`

[Protocolo](../PROTOCOLO.md) · [Comité previo](../COMITE.md) · [Revisión durante la ejecución](../REVISION.md) · [Método y límites](../METODO.md) · [V23](../../MatrixDiscoveryV23_NVDA_20261230/resultado/INFORME.md)
