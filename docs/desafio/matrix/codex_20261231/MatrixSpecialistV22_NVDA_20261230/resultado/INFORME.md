# Matrix Specialist V22 · NVDA

**Decisión del comité. Conservar los controles.** [Panel interactivo](NVDA_V22.html) · [Ecuaciones](../METODO.md) · [Carteras](carteras.csv) · [Predicción](prediccion.csv) · [Pesos](pesos.csv) · [Efectos](efectos.csv) · [Desglose](desglose.csv)

**No promover R-IES.** Incumple el protocolo vinculante.

En 2022–26 empeora el error cuadrático frente al aditivo en contrato (9,53 %), entrada (0,62 %) y salida (75,90 %). Pierde 3.392 USD frente a +6 y aumenta el drawdown del 3,58 % al 5,27 %.

Su ventaja estresada frente al aditivo alcanza apenas 37,50 USD y desaparece sin la mejor jornada. Ningún tramo acredita superioridad simultánea.

V22 contrasta interacciones y regímenes concretos. No refuta todas las relaciones posibles de Matrix. Conservar +60 como referencia.

## Magnitud económica

En 148 ventanas admitidas y 367 alternativas contando el contrato original, V22 completo ejecutó 135 operaciones y ganó 54. La suma descriptiva de los tres ensayos independientes fue de 1.285 USD frente a 3.969 de V13-A y 4.439 de espera cinco minutos. Con costes estresados, V22 sumó −232,50 USD. Son cuentas reiniciadas, sin capitalización entre periodos. No se infiere un drawdown conjunto. No hay validación prospectiva.

En el tramo reciente, acertar el signo de NVDA en 54,35 % de 92 pronósticos en vez de 48,91 % en el modelo aditivo no bastó. El error cuadrático medio del retorno subió 28,89 %. Las decisiones de opción implican además coste y convexidad. En las 93 compras comunes frente a la espera el modelo perdió 2.934 USD adicionales y otra diferencia de −458 USD provino de cobertura. La descomposición por los seis órdenes de incorporación atribuye −1.177 USD al contrato, −186,50 a la entrada y −2.028,50 a la salida. Es una atribución histórica que incluye interacciones. Ninguno de los tres cambios aislados superó la espera de cinco minutos en ese periodo.

## Lectura de códigos

M usa la media histórica. A es el modelo aditivo. X incorpora interacciones entre contrato y datos cambiantes. R permite además pendientes distintas con expansión de volatilidad. I cambia el strike, E decide entre comprar uno o seis minutos tras la señal y S permite salir antes del minuto 60. El control de cinco minutos compra cinco minutos después de V13-A. Los recuentos I y E son intentos. Neto en USD incluye comisiones con compra al ask y venta al bid. DD sobre operaciones cerradas. Acierto económico excluye efectivo. Las predicciones se comparan con A mediante reducción de error cuadrático medio, negativa si empeora. Backtests internos en LEAN sin órdenes nativas. Los datos de los modelos fueron reutilizados en estudios anteriores.


## 2022 – 28 dic 2026

[QC 41962740 · f85be14303c60469c5d35b62e62ded3c](https://www.quantconnect.com/project/41962740/f85be14303c60469c5d35b62e62ded3c) · [carteras](DYN/carteras.csv) · [prediccion](DYN/prediccion.csv) · [desglose](DYN/desglose.csv) · [pesos](DYN/pesos.csv) · [efectos](DYN/efectos.csv)

2651 ventanas amplias, 94 admitidas, 242 alternativas al origen contando los contratos originales. 0 ventanas amplias sin conciliación, ninguna admitida sin resolver. Ventanas bloqueadas por el control anterior 0. Semiancho simultáneo al 95 % para neto estresado de 3801.00 USD.

|Política|Ops.|Acierto %|Neto USD|Δ vs espera|Peor|DD %|Estrés|Prima media|Cambios I|Anticipos E|Cierres S|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|94|52,13|5721|+0|-183|3,58|4780,0|240,1|0|0|0|
|V13-A|94|47,87|5107|-614|-202|3,70|4163,0|246,6|0|94|0|
|M-I|92|55,43|5460|-261|-227|4,63|4366,5|282,9|74|0|0|
|M-E|94|52,13|5627|-94|-189|3,61|4685,0|241,1|0|14|0|
|M-IE|91|53,85|4316|-1405|-234|4,68|3259,0|280,2|74|14|0|
|M-S|94|52,13|5721|+0|-183|3,58|4780,0|240,1|0|0|0|
|M-IS|92|55,43|5460|-261|-227|4,63|4366,5|282,9|74|0|0|
|M-ES|94|52,13|5627|-94|-189|3,61|4685,0|241,1|0|14|0|
|M-IES|91|53,85|4316|-1405|-234|4,68|3259,0|280,2|74|14|0|
|A-I|92|53,26|4936|-785|-227|2,86|4072,5|208,6|54|0|0|
|A-E|94|47,87|5237|-484|-189|3,94|4298,0|245,2|0|42|0|
|A-IE|92|50,00|4475|-1246|-227|2,90|3611,5|213,6|54|38|0|
|A-S|94|43,62|3739|-1982|-183|3,14|2836,5|240,1|0|0|39|
|A-IS|92|40,22|2670|-3051|-227|4,80|1840,0|208,6|54|0|41|
|A-ES|94|39,36|3255|-2466|-183|4,22|2354,5|245,2|0|42|39|
|A-IES|92|36,96|2209|-3512|-227|5,09|1379,0|213,6|54|38|41|
|X-I|93|54,84|4141|-1580|-227|4,26|3224,0|229,3|60|0|0|
|X-E|94|47,87|5568|-153|-189|3,28|4620,0|241,7|0|43|0|
|X-IE|93|49,46|4069|-1652|-234|4,99|3146,0|230,1|60|37|0|
|X-S|94|42,55|4005|-1716|-169|3,24|3092,0|240,1|0|0|36|
|X-IS|93|41,94|1957|-3764|-227|6,81|1065,0|229,3|60|0|38|
|X-ES|94|39,36|3852|-1869|-189|3,19|2932,0|241,7|0|43|36|
|X-IES|93|37,63|1885|-3836|-227|6,86|987,0|230,1|60|37|38|
|R-I|92|55,43|4715|-1006|-227|4,25|3798,5|235,6|55|0|0|
|R-E|94|47,87|5502|-219|-189|3,39|4556,5|242,4|0|46|0|
|R-IE|93|50,54|4561|-1160|-234|4,92|3626,5|234,8|55|41|0|
|R-S|94|42,55|3896|-1825|-169|3,47|2981,0|240,1|0|0|36|
|R-IS|92|46,74|2483|-3238|-227|4,75|1588,5|235,6|55|0|33|
|R-ES|94|39,36|3677|-2044|-189|3,83|2757,5|242,4|0|46|36|
|R-IES|93|43,01|2329|-3392|-234|5,27|1416,5|234,8|55|41|33|

### Pronóstico de R en señales admitidas

|Objetivo|Ventanas|Acierto %|Δ pp vs A|Mejora ECM vs A %|Banda simultánea %|Mejora ECM vs X %|
|---|---:|---:|---:|---:|---:|---:|
|I|86|50,58|+0,00|-9,53|[-101,49 a 82,43]|-0,26|
|E|92|49,28|-3,44|-0,62|[-92,59 a 91,34]|-0,08|
|S|92|50,00|+0,36|-75,90|[-167,87 a 16,06]|-9,61|
|NVDA|92|54,35|+5,43|-28,89|[-120,85 a 63,07]|-1,69|
|Prima|92|52,17|+4,35|-10,36|[-102,32 a 81,61]|-3,34|

Frente a +6, R-IES varió el neto en -2934 USD entre las 93 compras comunes y en -458 USD por diferencias de ejecución. Frente al aditivo completo, varió +120 USD en neto y +37.5 USD en estrés. Límite inferior simultáneo -3763.5 USD. Sin el mejor día relativo, el cambio estresado fue de -250.0 USD.

SHA-256 del archivo principal `377c92e2a86b231583f12264a0741d2ffaef05be869b6dcaeaf13078ca16a6fb`.

## 2019–2021

[QC 41963160 · 4291d53315543069b12a51b8e5edeefc](https://www.quantconnect.com/project/41963160/4291d53315543069b12a51b8e5edeefc) · [carteras](ANT/carteras.csv) · [prediccion](ANT/prediccion.csv) · [desglose](ANT/desglose.csv) · [pesos](ANT/pesos.csv) · [efectos](ANT/efectos.csv)

1181 ventanas amplias, 21 admitidas, 52 alternativas al origen contando los contratos originales. 0 ventanas amplias sin conciliación, ninguna admitida sin resolver. Ventanas bloqueadas por el control anterior 0. Semiancho simultáneo al 95 % para neto estresado de 2081.50 USD.

|Política|Ops.|Acierto %|Neto USD|Δ vs espera|Peor|DD %|Estrés|Prima media|Cambios I|Anticipos E|Cierres S|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|19|15,79|-1260|+0|-294|12,86|-1629,5|364,0|0|0|0|
|V13-A|15|20,00|-898|+362|-344|11,64|-1163,0|340,3|0|21|0|
|M-I|19|10,53|-1920|-660|-294|19,44|-2367,0|501,9|11|0|0|
|M-E|17|17,65|-1265|-5|-344|12,91|-1567,5|347,1|0|14|0|
|M-IE|18|16,67|-1488|-228|-344|15,13|-1895,5|487,3|11|14|0|
|M-S|19|21,05|-851|+409|-243|8,92|-1270,5|364,0|0|0|18|
|M-IS|19|15,79|-1319|-59|-243|13,59|-1810,0|501,9|11|0|18|
|M-ES|17|23,53|-741|+519|-168|7,69|-1073,5|347,1|0|14|16|
|M-IES|18|22,22|-987|+273|-168|10,14|-1428,5|487,3|11|14|17|
|A-I|19|15,79|-1172|+88|-294|11,98|-1494,5|303,9|9|0|0|
|A-E|16|18,75|-1046|+214|-344|11,81|-1321,5|333,3|0|17|0|
|A-IE|17|17,65|-1171|+89|-344|11,97|-1430,0|279,6|9|16|0|
|A-S|19|21,05|-943|+317|-243|9,84|-1343,5|364,0|0|0|12|
|A-IS|19|21,05|-776|+484|-243|8,23|-1113,5|303,9|9|0|11|
|A-ES|16|25,00|-919|+341|-168|9,46|-1213,0|333,3|0|17|10|
|A-IES|17|17,65|-875|+385|-168|9,02|-1139,0|279,6|9|16|10|
|X-I|19|10,53|-1660|-400|-246|16,85|-2000,0|355,6|12|0|0|
|X-E|15|13,33|-1270|-10|-344|12,96|-1506,5|329,9|0|14|0|
|X-IE|17|11,76|-1621|-361|-291|16,46|-1905,5|339,8|12|12|0|
|X-S|19|10,53|-1316|-56|-243|13,42|-1704,5|364,0|0|0|11|
|X-IS|19|10,53|-1116|+144|-217|11,43|-1470,0|355,6|12|0|10|
|X-ES|15|6,67|-1461|-201|-236|14,87|-1704,0|329,9|0|14|8|
|X-IES|17|11,76|-1122|+138|-216|11,49|-1410,5|339,8|12|12|8|
|R-I|19|10,53|-1767|-507|-347|17,92|-2113,5|371,9|11|0|0|
|R-E|15|13,33|-1292|-32|-344|13,18|-1527,5|331,4|0|15|0|
|R-IE|17|11,76|-1729|-469|-402|17,54|-2019,5|358,1|11|14|0|
|R-S|19|15,79|-1125|+135|-294|11,52|-1507,0|364,0|0|0|8|
|R-IS|19|15,79|-1114|+146|-217|11,41|-1474,5|371,9|11|0|8|
|R-ES|15|13,33|-1247|+13|-344|12,73|-1482,5|331,4|0|15|6|
|R-IES|17|11,76|-1076|+184|-216|11,03|-1370,5|358,1|11|14|7|

### Pronóstico de R en señales admitidas

|Objetivo|Ventanas|Acierto %|Δ pp vs A|Mejora ECM vs A %|Banda simultánea %|Mejora ECM vs X %|
|---|---:|---:|---:|---:|---:|---:|
|I|17|55,88|-17,65|-17,99|[-73,81 a 37,82]|+0,23|
|E|20|38,33|-7,50|-31,56|[-87,38 a 24,25]|-2,77|
|S|20|45,00|-3,33|-12,72|[-68,53 a 43,09]|-1,86|
|NVDA|20|55,00|+5,00|-12,27|[-68,08 a 43,55]|+7,66|
|Prima|20|70,00|-20,00|+3,11|[-52,70 a 58,92]|-6,09|

Frente a +6, R-IES varió el neto en +375 USD entre las 16 compras comunes y en -191 USD por diferencias de ejecución. Frente al aditivo completo, varió -201 USD en neto y -231.5 USD en estrés. Límite inferior simultáneo -2313.0 USD. Sin el mejor día relativo, el cambio estresado fue de -505.0 USD.

SHA-256 del archivo principal `6387b5ea26e7fb6f6a0f36a0c89ebbb792ed15c1aac9287d5ec962f045b38319`.

## Abr 2016 – 2018

[QC 41963376 · 40c9a9f719b7e15f7a8f7fa85a178364](https://www.quantconnect.com/project/41963376/40c9a9f719b7e15f7a8f7fa85a178364) · [carteras](HIST/carteras.csv) · [prediccion](HIST/prediccion.csv) · [desglose](HIST/desglose.csv) · [pesos](HIST/pesos.csv) · [efectos](HIST/efectos.csv)

945 ventanas amplias, 33 admitidas, 73 alternativas al origen contando los contratos originales. 1 ventanas amplias sin conciliación, ninguna admitida sin resolver. Ventanas bloqueadas por el control anterior 0. Semiancho simultáneo al 95 % para neto estresado de 1289.50 USD.

|Política|Ops.|Acierto %|Neto USD|Δ vs espera|Peor|DD %|Estrés|Prima media|Cambios I|Anticipos E|Cierres S|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|espera5|29|44,83|-22|+0|-322|7,97|-402,0|199,2|0|0|0|
|V13-A|23|43,48|-240|-218|-282|7,73|-523,0|203,9|0|33|0|
|M-I|27|48,15|47|+69|-357|8,66|-384,5|260,0|15|0|0|
|M-E|29|44,83|-22|+0|-322|7,97|-402,0|199,2|0|0|0|
|M-IE|27|48,15|47|+69|-357|8,66|-384,5|260,0|15|0|0|
|M-S|29|34,48|-483|-461|-322|8,47|-842,5|199,2|0|0|9|
|M-IS|27|37,04|-587|-565|-357|9,40|-984,5|260,0|15|0|7|
|M-ES|29|34,48|-483|-461|-322|8,47|-842,5|199,2|0|0|9|
|M-IES|27|37,04|-587|-565|-357|9,40|-984,5|260,0|15|0|7|
|A-I|26|46,15|63|+85|-278|6,75|-240,5|187,0|12|0|0|
|A-E|26|38,46|-243|-221|-322|7,97|-557,5|196,1|0|7|0|
|A-IE|24|41,67|-131|-109|-278|6,57|-387,5|177,5|12|7|0|
|A-S|29|44,83|219|+241|-322|6,37|-155,5|199,2|0|0|12|
|A-IS|26|42,31|178|+200|-278|5,62|-129,5|187,0|12|0|9|
|A-ES|26|42,31|-72|-50|-322|6,67|-385,0|196,1|0|7|10|
|A-IES|24|41,67|-82|-60|-278|6,06|-343,0|177,5|12|7|8|
|X-I|27|48,15|189|+211|-322|7,63|-166,0|208,2|12|0|0|
|X-E|27|40,74|-284|-262|-282|8,37|-609,0|191,6|0|7|0|
|X-IE|25|48,00|31|+53|-282|7,12|-276,5|199,3|12|7|0|
|X-S|29|37,93|76|+98|-322|7,26|-307,0|199,2|0|0|10|
|X-IS|27|40,74|191|+213|-322|7,33|-171,0|208,2|12|0|8|
|X-ES|27|33,33|-169|-147|-282|7,48|-504,5|191,6|0|7|10|
|X-IES|25|40,00|33|+55|-282|6,83|-281,5|199,3|12|7|8|
|R-I|27|48,15|174|+196|-322|7,78|-183,0|211,7|11|0|0|
|R-E|27|40,74|-324|-302|-322|8,77|-649,0|193,0|0|6|0|
|R-IE|25|48,00|-24|-2|-322|7,66|-333,5|204,7|11|5|0|
|R-S|29|44,83|130|+152|-322|7,23|-247,0|199,2|0|0|8|
|R-IS|27|48,15|230|+252|-322|7,43|-128,0|211,7|11|0|6|
|R-ES|27|40,74|-176|-154|-322|7,69|-501,5|193,0|0|6|7|
|R-IES|25|48,00|32|+54|-322|7,06|-278,5|204,7|11|5|6|

### Pronóstico de R en señales admitidas

|Objetivo|Ventanas|Acierto %|Δ pp vs A|Mejora ECM vs A %|Banda simultánea %|Mejora ECM vs X %|
|---|---:|---:|---:|---:|---:|---:|
|I|17|73,53|+2,94|+28,22|[-32,79 a 89,22]|+5,71|
|E|24|54,86|+8,33|-8,64|[-69,64 a 52,37]|+7,39|
|S|22|62,88|-3,79|+1,56|[-59,45 a 62,56]|+1,04|
|NVDA|24|54,17|+16,67|-26,78|[-87,79 a 34,23]|-2,97|
|Prima|24|62,50|-8,33|-15,41|[-76,42 a 45,59]|-1,91|

Frente a +6, R-IES varió el neto en +115 USD entre las 25 compras comunes y en -61 USD por diferencias de ejecución. Frente al aditivo completo, varió +114 USD en neto y +64.5 USD en estrés. Límite inferior simultáneo -1225.0 USD. Sin el mejor día relativo, el cambio estresado fue de -38.0 USD.

SHA-256 del archivo principal `fc6353ecfb0a4b876278c724faa998fc77f6c50727d0f531fe8594645e5703b8`.

## Auditoría

[Protocolo previo](../PROTOCOLO.md) · [Método y ecuaciones](../METODO.md) · [Comité](../COMITE.md) · [Revisión técnica](../REVISION.md). Los CSV de cada tramo contienen los cambios de cobertura, los resultados por régimen, los coeficientes y los contrastes marginales. La comparación con la ventana antigua está sujeta al calentamiento y al escaso tamaño de muestra.
