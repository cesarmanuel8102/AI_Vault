# NVDA Specialist V21 · ¿Qué anticipa la recuperación de una opción?

**Decisión. Conservar el control de entrada con espera de cinco minutos y salida al minuto 60 de la señal como referencia de investigación.** La salida adaptativa estudiada recorta las ganadoras recientes y pierde frente a ese control en dos de tres periodos. Los tres backtests reutilizan historia ya examinada. La ventaja prospectiva sigue sin acreditarse.

[Panel interactivo](NVDA_V21.html) · [Dictamen del comité](../FALLO.md) · [Cuaderno y preguntas abiertas](../CUADERNO.md) · [Protocolo](../PROTOCOLO.md) · [Método](../METODO.md) · [Carteras](resumen.csv) · [Auditoría por indicador](auditoria_variables.csv) · [Consistencia](consistencia.csv) · [Dimensiones](dimensiones.csv)

## Lectura económica

* La hipótesis principal H4 combina las desviaciones inesperadas en presión de tamaños, volumen firmado aproximado, fuerza relativa frente a SMH y curvatura de la prima. Se evalúa primero. Con la compra demorada pasa de 5.721 a 2.474 USD en 2022–2026. Salió anticipadamente 52 veces. Ahorró 773 USD en operaciones sin ganancia bajo el control y sacrificó 4.020 USD de sus ganadoras. Recuperó dos y convirtió doce ganadoras en resultados sin beneficio.
* Sobre los mismos 81 retrocesos con pronóstico, H4 acertó la decisión de esperar o salir en 36, el mismo conjunto sin transformar en 40 y esperar en 50. Las otras 13 posiciones se conservaron por falta de pronóstico. H4 recuperó 2.963 USD frente a vender en todos los retrocesos. Quedó 187 USD por debajo del modelo de niveles. La diferencia estresada frente a +60 fue −3.227 USD, con banda simultánea del 95 % de −7.225 a +771. Hay perjuicio observado y amplio margen de incertidumbre.
* En 2019–2021, H4 frente a esperar acertó 8 frente a 5 decisiones de 16 y dejó 112 USD menos en la cartera. En 2016–2018 acertó 13 de 16 y añadió 285 USD, pero su neto estresado fue −114 USD. Esas diferencias tienen muestras pequeñas. Con las cuatro hipótesis juntas se perdieron 3.754, 267 y 98 USD frente al mismo control en los periodos reciente, intermedio y antiguo respectivamente.
* H1 evalúa la calidad del retroceso, H2 el liderazgo relativo y H3 la volatilidad y liquidez de la opción. El mejor conjunto reciente entre las 15 alternativas fue H1+H2+H3, con 3.609 USD. Es un máximo retrospectivo y aún cedió 2.112 USD frente a esperar. Ninguna variante superó las exigencias económicas conjuntas en cada tramo.

## Qué responde al dibujo

La variable observada tiene un nivel, una trayectoria y un contexto. El peso relevante para una salida mide lo que cambia la decisión y su resultado neto al incluirla. Ese peso puede depender del contrato y del escenario. V21 ensaya una parte del proceso. No ajusta todas las relaciones por parejas, distribuciones completas ni pesos económicos adaptativos por contrato.

* 175 indicadores dinámicos tuvieron error medible en los tres tramos. Frente a persistencia, 130 mejoraron el error agregado en los tres con muestreo programado, 134 en retroceso y 127 en ambas pruebas. De los 174 con diez años medibles, 104 mejoraron en cada uno de esos diez años programados. En 2016 no había historial suficiente para evaluar las ecuaciones. Hubo un caso amplio sin cierre en el tramo antiguo, fuera de las admisiones. Ninguna cartera admitida quedó abierta.
* En el periodo reciente mejoraron 141 ecuaciones en el momento programado. La velocidad mejoró un 48,52 % y la curvatura de la prima un 74,16 %. La propia cotización vendible relativa empeoró un 2,87 % y en retrocesos empeoró un 21,98 %. Los cambios de una medida derivada pueden resultar sencillos de anticipar aun cuando el siguiente precio sea incierto. Véase el ejemplo de independencia en el cuaderno.
* Con la entrada demorada, en 2022–2026 las 175 series generaron alguna salida usando cada sorpresa por separado. Todas restaron dinero frente a +60. Incluso la menos desfavorable restó 1.520 USD. En los tramos anteriores algunas sí aportaron. Ninguna sostuvo una diferencia positiva individual en los tres. El cero en un campo sin pronósticos nunca prueba ausencia de efecto.
* Las 18 variables de entrada se estudiaron por su nivel. V21 clasifica las analogías por estructura de opción. Una medida fijada en el instante de entrada, como la probabilidad de alza original, es distinta de una característica contractual inmutable y de una medida que se vuelve a estimar cada minuto.

### ¿Qué dimensión aporta más?

Descomposición exploratoria añadida tras ver el dibujo. Se calcula a partir de carteras ya ejecutadas, sin alterar los resultados de QC. El conjunto vacío conserva hasta +60. Cada bloque puede añadirse a ocho subconjuntos de los otros tres. El promedio marginal en los 24 órdenes posibles reparte la diferencia de la combinación completa frente al control. Incluye efectos de cobertura y cambios en vecinos. No es una medida causal, ni una optimización de pesos.

|Bloque en 2022–2026, compra demorada|Usado solo vs +60|Añadido a los otros tres|Contextos con mejora de 8|Aporte medio USD|
|---|---:|---:|---:|---:|
|H4|−3.247|−1.642|3|−1.248,00|
|H1|−3.589|−8|3|−828,67|
|H2|−3.191|−415|2|−963,67|
|H3|−3.870|−273|5|−713,67|

H3 añadió 1.918 USD a H1+H2 y restó 273 USD al incorporarse a H1+H2+H4. Esta dependencia del conjunto da una razón para estudiar interacciones. Ninguno de esos conjuntos mejoró el resultado de conservar la posición. Un peso fijo basado en el acierto por separado sería insuficiente.

## Cómo leer las tablas

Carteras simuladas internamente en QuantConnect LEAN con 10.000 USD iniciales, un contrato por pata, compra al ask, venta al bid y 1 USD por lado y contrato. Estrés añade otra comisión y media horquilla por ejecución. DD positivo representa la caída máxima entre saldos cerrados. Acierto es la proporción de operaciones netas positivas. Precisión mide decisiones de salida con pronóstico. Las filas +60 de entrada original y demorada reproducen V13-A y el control de cinco minutos respectivamente. Los dos relojes conservan la misma hora final. Sus conjuntos de compras pueden variar por la liquidez. No se suman los libros ni se duplican sus operaciones. Todas las cifras son históricas.


## 2022 al 28 de diciembre de 2026

[QC 41961496 · 3215b2dcd32069d403591da41dc641dc](https://www.quantconnect.com/project/41961496/3215b2dcd32069d403591da41dc641dc) · [Carteras](DYN/comparacion.csv) · [Variables](DYN/variables.csv) · [Por año](DYN/anual.csv) · [Aportes](DYN/aportes.csv) · [Ajustes trimestrales](DYN/ajustes.csv)

2651 candidatas amplias, 2637 con al menos una compra admisible y 2636 retrocesos con instantánea para aprendizaje. El selector admitió 94 señales. De ellas, 94 tuvieron una instantánea de retroceso y 81 pudieron evaluarse con H4 en al menos una compra. Hubo 0 retrasos de salida contando los distintos libros, 0 casos amplios descartados sin cierre resuelto por este evaluador y 0 ventanas bloqueadas en el control histórico heredado.

### Entrada con espera de cinco minutos

|Política|Ops.|Acierto %|Neto|Δ +60|Peor|DD %|Coste ×2|Ventas tempranas|N pred.|Precisión %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|H4|94|41,49|2474|-3247|-138|4,92|1553|52|81|44,44|
|H4 crudo|94|43,62|2661|-3060|-138|5,27|1735|48|81|49,38|
|H1|94|44,68|2132|-3589|-169|3,65|1228,5|43|86|53,49|
|H2|94|44,68|2530|-3191|-169|3,61|1607,5|34|86|54,65|
|H3|94|41,49|1851|-3870|-183|6,04|958,5|37|86|48,84|
|H1+H2|94|44,68|1691|-4030|-169|4,41|789,5|43|86|46,51|
|H1+H3|94|41,49|2879|-2842|-183|5,09|1947|41|86|44,19|
|H2+H3|94|46,81|1757|-3964|-183|6,04|873|39|86|51,16|
|H1+H2+H3|94|46,81|3609|-2112|-183|6,15|2685,5|35|86|55,81|
|H1+H4|94|43,62|1296|-4425|-183|3,26|396,5|46|81|44,44|
|H2+H4|94|40,43|1626|-4095|-169|5,27|722,5|50|81|41,98|
|H1+H2+H4|94|43,62|2240|-3481|-183|4,13|1327|43|81|50,62|
|H3+H4|94|39,36|3012|-2709|-183|3,91|2082|47|81|40,74|
|H1+H3+H4|94|43,62|2382|-3339|-169|2,44|1470|47|81|43,21|
|H2+H3+H4|94|42,55|1975|-3746|-138|4,97|1067,5|47|81|43,21|
|H1+H2+H3+H4|94|43,62|1967|-3754|-169|5,04|1052|43|81|43,21|
|+60|94|52,13|5721|+0|-183|3,58|4780|0|0|—|
|Vender|94|29,79|-489|-6210|-117|9,07|-1369,5|94|0|—|
|Todos crudos|94|45,74|2245|-3476|-183|2,44|1340|45|86|48,84|
|Todos residuos|94|42,55|2089|-3632|-169|4,06|1180,5|47|81|43,21|

### Entrada original

|Política|Ops.|Acierto %|Neto|Δ +60|Peor|DD %|Coste ×2|Ventas tempranas|N pred.|Precisión %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|H4|94|38,30|1860|-3247|-202|5,96|936|52|81|44,44|
|H4 crudo|94|42,55|2047|-3060|-202|6,32|1118|48|81|49,38|
|H1|94|43,62|1518|-3589|-202|5,78|611,5|43|86|53,49|
|H2|94|43,62|1916|-3191|-202|4,66|990,5|34|86|54,65|
|H3|94|42,55|1237|-3870|-202|6,08|341,5|37|86|48,84|
|H1+H2|94|38,30|1077|-4030|-202|5,65|172,5|43|86|46,51|
|H1+H3|94|41,49|2265|-2842|-202|5,14|1330|41|86|44,19|
|H2+H3|94|43,62|1143|-3964|-202|5,93|256|39|86|51,16|
|H1+H2+H3|94|44,68|2995|-2112|-202|6,47|2068,5|35|86|55,81|
|H1+H4|94|40,43|682|-4425|-202|5,82|-220,5|46|81|44,44|
|H2+H4|94|40,43|1012|-4095|-202|6,32|105,5|50|81|41,98|
|H1+H2+H4|94|42,55|1626|-3481|-202|5,17|710|43|81|50,62|
|H3+H4|94|40,43|2398|-2709|-202|5,20|1465|47|81|40,74|
|H1+H3+H4|94|40,43|1768|-3339|-202|5,11|853|47|81|43,21|
|H2+H3+H4|94|40,43|1361|-3746|-202|7,07|450,5|47|81|43,21|
|H1+H2+H3+H4|94|41,49|1353|-3754|-202|6,61|435|43|81|43,21|
|+60|94|47,87|5107|+0|-202|3,70|4163|0|0|—|
|Vender|94|28,72|-1103|-6210|-126|13,75|-1986,5|94|0|—|
|Todos crudos|94|42,55|1631|-3476|-202|5,29|723|45|86|48,84|
|Todos residuos|94|38,30|1475|-3632|-202|5,37|563,5|47|81|43,21|

SHA-256 del algoritmo principal en este periodo `89da2f11881b1c91038f9effb151f68cdcd9db7895ac08703e2a472af8cbdbf1`.

## 2019–2021

[QC 41961973 · 54e2c673263434cf426d58fae8bf6701](https://www.quantconnect.com/project/41961973/54e2c673263434cf426d58fae8bf6701) · [Carteras](ANT/comparacion.csv) · [Variables](ANT/variables.csv) · [Por año](ANT/anual.csv) · [Aportes](ANT/aportes.csv) · [Ajustes trimestrales](ANT/ajustes.csv)

1181 candidatas amplias, 1158 con al menos una compra admisible y 1158 retrocesos con instantánea para aprendizaje. El selector admitió 21 señales. De ellas, 20 tuvieron una instantánea de retroceso y 17 pudieron evaluarse con H4 en al menos una compra. Hubo 0 retrasos de salida contando los distintos libros, 0 casos amplios descartados sin cierre resuelto por este evaluador y 0 ventanas bloqueadas en el control histórico heredado.

### Entrada con espera de cinco minutos

|Política|Ops.|Acierto %|Neto|Δ +60|Peor|DD %|Coste ×2|Ventas tempranas|N pred.|Precisión %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|H4|19|15,79|-1372|-112|-294|13,98|-1748,5|7|16|50,00|
|H4 crudo|19|15,79|-1587|-327|-294|16,12|-1983,5|9|16|37,50|
|H1|19|10,53|-1783|-523|-294|18,08|-2172|8|18|38,89|
|H2|19|15,79|-1607|-347|-294|16,32|-2006,5|10|18|38,89|
|H3|19|21,05|-1403|-143|-294|14,29|-1812|12|18|38,89|
|H1+H2|19|15,79|-1284|-24|-294|13,10|-1679,5|8|18|50,00|
|H1+H3|19|15,79|-1163|+97|-217|11,89|-1578,5|11|18|44,44|
|H2+H3|19|21,05|-1252|+8|-294|12,78|-1666|12|18|50,00|
|H1+H2+H3|19|15,79|-1527|-267|-294|15,52|-1933|9|18|33,33|
|H1+H4|19|15,79|-1279|-19|-294|13,05|-1669|9|16|50,00|
|H2+H4|19|15,79|-1446|-186|-294|14,72|-1836|9|16|37,50|
|H1+H2+H4|19|15,79|-1430|-170|-294|14,56|-1820|6|16|31,25|
|H3+H4|19|15,79|-1319|-59|-243|13,45|-1734|11|16|37,50|
|H1+H3+H4|19|15,79|-1152|+108|-217|11,78|-1567|11|16|50,00|
|H2+H3+H4|19|15,79|-1218|+42|-217|12,44|-1633,5|10|16|43,75|
|H1+H2+H3+H4|19|15,79|-1527|-267|-294|15,52|-1933|9|16|37,50|
|+60|19|15,79|-1260|+0|-294|12,86|-1629,5|0|0|—|
|Vender|19|21,05|-880|+380|-243|8,95|-1301|19|0|—|
|Todos crudos|19|21,05|-843|+417|-217|8,84|-1259,5|16|18|72,22|
|Todos residuos|19|15,79|-1003|+257|-217|10,30|-1408,5|9|16|50,00|

### Entrada original

|Política|Ops.|Acierto %|Neto|Δ +60|Peor|DD %|Coste ×2|Ventas tempranas|N pred.|Precisión %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|H4|15|26,67|-1155|-257|-344|11,81|-1424,5|7|13|38,46|
|H4 crudo|15|26,67|-1155|-257|-344|11,81|-1424,5|7|13|38,46|
|H1|15|20,00|-1396|-498|-344|14,21|-1658|5|14|35,71|
|H2|15|20,00|-1175|-277|-344|12,01|-1447,5|8|14|42,86|
|H3|15|26,67|-916|-18|-344|9,42|-1198|9|14|50,00|
|H1+H2|15|26,67|-1067|-169|-344|10,93|-1345,5|7|14|50,00|
|H1+H3|15|26,67|-676|+222|-236|7,03|-964,5|8|14|57,14|
|H2+H3|15|26,67|-865|+33|-344|8,91|-1152|9|14|50,00|
|H1+H2+H3|15|26,67|-1040|-142|-344|10,66|-1319|6|14|42,86|
|H1+H4|15|26,67|-1007|-109|-344|10,33|-1280|7|13|53,85|
|H2+H4|15|26,67|-1219|-321|-344|12,44|-1492|6|13|30,77|
|H1+H2+H4|15|20,00|-1158|-260|-344|11,84|-1431|4|13|30,77|
|H3+H4|15|26,67|-877|+21|-236|9,03|-1165|7|13|38,46|
|H1+H3+H4|15|26,67|-665|+233|-236|6,92|-953|8|13|61,54|
|H2+H3+H4|15|26,67|-776|+122|-236|8,03|-1064,5|6|13|46,15|
|H1+H2+H3+H4|15|26,67|-1040|-142|-344|10,66|-1319|6|13|46,15|
|+60|15|20,00|-898|+0|-344|11,64|-1163|0|0|—|
|Vender|15|26,67|-562|+336|-168|5,62|-855,5|15|0|—|
|Todos crudos|15|33,33|-470|+428|-160|4,98|-759|11|14|78,57|
|Todos residuos|15|26,67|-776|+122|-236|8,03|-1064,5|6|13|46,15|

SHA-256 del algoritmo principal en este periodo `138f47ac107c6a7c0641f12b2fb1054e31698c58c058a7625ef4fea06734d206`.

## Abril de 2016 a 2018

[QC 41962177 · 6bfeef647e168c7e00a72d1f41c049c9](https://www.quantconnect.com/project/41962177/6bfeef647e168c7e00a72d1f41c049c9) · [Carteras](HIST/comparacion.csv) · [Variables](HIST/variables.csv) · [Por año](HIST/anual.csv) · [Aportes](HIST/aportes.csv) · [Ajustes trimestrales](HIST/ajustes.csv)

945 candidatas amplias, 925 con al menos una compra admisible y 925 retrocesos con instantánea para aprendizaje. El selector admitió 33 señales. De ellas, 30 tuvieron una instantánea de retroceso y 17 pudieron evaluarse con H4 en al menos una compra. Hubo 0 retrasos de salida contando los distintos libros, 1 casos amplios descartados sin cierre resuelto por este evaluador y 0 ventanas bloqueadas en el control histórico heredado.

### Entrada con espera de cinco minutos

|Política|Ops.|Acierto %|Neto|Δ +60|Peor|DD %|Coste ×2|Ventas tempranas|N pred.|Precisión %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|H4|29|48,28|263|+285|-322|5,95|-114|9|16|81,25|
|H4 crudo|29|44,83|109|+131|-322|7,43|-267,5|8|16|62,50|
|H1|29|34,48|-448|-426|-322|7,22|-833,5|11|19|47,37|
|H2|29|44,83|162|+184|-322|6,81|-221,5|7|19|57,89|
|H3|29|37,93|193|+215|-227|5,14|-198|15|19|68,42|
|H1+H2|29|41,38|-7|+15|-322|6,85|-396|9|19|47,37|
|H1+H3|29|34,48|-156|-134|-322|6,72|-537|13|19|47,37|
|H2+H3|29|41,38|184|+206|-322|6,60|-198|9|19|57,89|
|H1+H2+H3|29|34,48|-186|-164|-322|7,11|-563,5|10|19|42,11|
|H1+H4|29|41,38|-430|-408|-322|7,85|-808,5|11|16|56,25|
|H2+H4|29|48,28|62|+84|-322|6,67|-323|9|16|68,75|
|H1+H2+H4|29|41,38|-102|-80|-322|6,68|-477|11|16|56,25|
|H3+H4|29|48,28|263|+285|-322|5,95|-114|9|16|81,25|
|H1+H3+H4|29|37,93|-634|-612|-322|9,05|-1004|11|16|43,75|
|H2+H3+H4|29|48,28|105|+127|-322|6,25|-280|9|16|68,75|
|H1+H2+H3+H4|29|44,83|-120|-98|-322|6,86|-496|9|16|56,25|
|+60|29|44,83|-22|+0|-322|7,97|-402|0|0|—|
|Vender|29|17,24|-576|-554|-227|6,87|-953|29|0|—|
|Todos crudos|29|37,93|174|+196|-322|6,00|-209|10|19|63,16|
|Todos residuos|29|48,28|128|+150|-322|6,03|-256,5|10|16|75,00|

### Entrada original

|Política|Ops.|Acierto %|Neto|Δ +60|Peor|DD %|Coste ×2|Ventas tempranas|N pred.|Precisión %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|H4|23|43,48|-59|+181|-282|5,94|-345|6|12|75,00|
|H4 crudo|23|43,48|-147|+93|-282|6,81|-432|6|12|58,33|
|H1|23|34,78|-648|-408|-282|7,75|-929|5|14|35,71|
|H2|23|43,48|-103|+137|-282|6,38|-385,5|4|14|57,14|
|H3|23|39,13|18|+258|-187|5,03|-269|11|14|78,57|
|H1+H2|23|39,13|-190|+50|-282|6,96|-477|4|14|42,86|
|H1+H3|23|34,78|-335|-95|-282|6,78|-615,5|8|14|42,86|
|H2+H3|23|43,48|-126|+114|-282|6,60|-411,5|6|14|57,14|
|H1+H2+H3|23|39,13|-386|-146|-282|7,56|-659|4|14|28,57|
|H1+H4|23|39,13|-617|-377|-282|7,72|-897|7|12|50,00|
|H2+H4|23|43,48|-59|+181|-282|5,94|-345|6|12|75,00|
|H1+H2+H4|23|39,13|-289|-49|-282|6,60|-565,5|7|12|50,00|
|H3+H4|23|43,48|-59|+181|-282|5,94|-345|6|12|75,00|
|H1+H3+H4|23|34,78|-821|-581|-282|9,41|-1092,5|7|12|33,33|
|H2+H3+H4|23|43,48|-82|+158|-282|6,17|-368,5|5|12|66,67|
|H1+H2+H3+H4|23|39,13|-307|-67|-282|6,78|-584,5|5|12|50,00|
|+60|23|43,48|-240|+0|-282|7,73|-523|0|0|—|
|Vender|23|17,39|-748|-508|-187|7,48|-1023,5|23|0|—|
|Todos crudos|23|39,13|-140|+100|-282|6,46|-430|6|14|57,14|
|Todos residuos|23|43,48|-80|+160|-282|6,15|-362|5|12|66,67|

SHA-256 del algoritmo principal en este periodo `7ee404b909f0ae5b6cef7d360a5364d73d6fb724918046f51a5d90b864d1490a`.

## Alcance de la validación

Los tres proyectos de investigación terminaron sin órdenes nativas. Se verificó la correspondencia de ambos controles con V20, el número de entradas por libro, la conciliación de ganadoras y del neto, y la cobertura común de H4 con su control en niveles. Los 120 resultados son políticas sobre ventanas compartidas. No son 120 experimentos independientes. El comité aconseja seguir midiendo el efecto de los contextos con periodos separados antes de cambiar la estrategia.

