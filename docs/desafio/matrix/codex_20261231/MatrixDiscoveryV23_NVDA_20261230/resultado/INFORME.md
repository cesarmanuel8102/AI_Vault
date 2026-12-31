# Matrix Discovery V23 · NVDA

[Resumen CSV](resumen.csv) · [Carteras](libros.csv) · [Error y acierto](pronostico.csv) · [Referencia aleatoria](azar.csv) · [Debate y juez](../FALLO.md)

**Decisión. No sustituir las referencias existentes.** En 148 ventanas admitidas con 367 alternativas contando las originales, E3 pierde 1.315 USD y bajo estrés pierde 1.977. La pérdida adicional frente a espera5 es de 5.754 USD. En las operaciones comunes pierde 2.277 USD frente a ese control y la distinta cobertura resta 3.477. Se conservaron todas las ventanas, incluidas las que no compraron. Una candidata amplia antigua sin cierre se excluyó del entrenamiento y no pertenecía a las admitidas.

## Resultados acumulados descriptivos

|Política|Cierres|Acierto %|Neto USD|Peor USD|Mayor DD de un tramo %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|Espera 5 min|142|45,77|4.439|−322|12,86|2.748,50|
|V13-A|132|43,94|3.969|−344|11,64|2.477|
|V22|135|40,00|1.285|−322|11,03|−232,50|
|Regresión directa|80|37,50|783|−344|8,88|−117|
|E2 vecinos|70|48,57|124|−344|6,08|−558,50|
|E3 corregida|69|34,78|−1.315|−344|8,30|−1.977|
|Congelada por año|61|40,98|−217|−344|7,38|−774|
|Efectivo sin intereses|0|—|0|0|0|0|

Cada tramo arranca en 10.000 USD. Se suman dólares, sin componer retornos. El acierto acumulado divide todas las ganadoras por todos los cierres. El DD es la peor caída entre saldos cerrados dentro de un periodo, no el drawdown de una cuenta continua. Las filas de acierto predictivo por periodo evalúan todas las reglas con pronóstico, incluidas las descartadas. Las de acierto de cartera se limitan a las compras cerradas.

## Los cuatro experimentos

1. **E1.** Conocer el desenlace permite elegir 13.747 USD en la malla y 21.238 USD con el minuto de salida perfecto entre los observados. El efectivo elimina retrospectivamente las pérdidas. Son máximos condicionados al menú. En 2022–2026 el primero dio 11.046 USD frente a 7.888 de media aleatorizada. Ese contraste no se repite en 2019–2021 ni en 2016–2018, ni en 2026 aislado (p = 0,199). No se interpreta como probabilidad de éxito futuro.
2. **E2.** El error cuadrático de estimar las ventajas por vecinos mejoró frente al ajuste lineal directo en los tres periodos. En 2022–2026 acertó el signo del neto de las reglas un 58,04 % y el 49,09 % de sus operaciones cerró con beneficio. La ventaja económica no sobrevivió al estrés.
3. **E3.** Las correcciones aumentaron el error cuadrático frente a E2 un 3,76 % en el periodo reciente, 0,91 % en el intermedio y 11,36 % en el antiguo. El bloque completo restó 1.439 USD netos frente a E2. No se identifica el efecto particular de cada descriptor. En 2022–2026 hubo 94 ventanas, 55 intentos de compra y 54 compras. Los 40 casos en efectivo explican 3.987 USD de la desventaja reciente y las 54 compras compartidas otros 1.752 USD.
4. **E4.** En 2018, 2021 y 2026, el modelo de actualización trimestral dio respectivamente −567, −525 y −17 USD, frente a −262, −627 y +703 USD al congelar el descubrimiento al iniciar cada año. La actualización ganó solo en 2021. Ninguna política nueva demostró robustez prospectiva.

## Integridad

Tres corridas completadas y verificadas frente a los tres controles heredados. Los hashes de los módulos de V22 coinciden con los originales. La [primera corrida interrumpida](https://www.quantconnect.com/project/41963782/e3b06e7e730f7ec3d86186f7335ce1e2) detectó que el cálculo del techo libre omitía recuperaciones tras el primer retroceso. Se conservó en fallo01 y se añadió una regresión que exige incluir esas recuperaciones. El cambio amplía únicamente el diagnóstico hasta el cierre valorable +60. Se preservó el protocolo. Resultados internos de LEAN, sin órdenes nativas ni actividad del broker.


## 2022 al 28 de diciembre de 2026

[QuantConnect 41963782 · c78a94933aa4cfd156a2a30753b48c5b](https://www.quantconnect.com/project/41963782/c78a94933aa4cfd156a2a30753b48c5b) · [libros](DYN/libros.csv) · [azar](DYN/azar.csv) · [pronostico](DYN/pronostico.csv)

Señales admitidas 94 de 2651 candidatas amplias. 242 contratos o combinaciones admisibles al origen contando los originales. 0 observaciones amplias sin cierre, todas fuera de la cartera.

### Tramo completo

|Política|Cierres|Acierto %|Neto USD|Peor|DD %|Estrés|Compras fallidas|
|---|---:|---:|---:|---:|---:|---:|---:|
|espera5|94|52,13|5721|-183|3,58|4780,0|—|
|V13-A|94|47,87|5107|-202|3,70|4163,0|—|
|V22|93|43,01|2329|-234|5,27|1416,5|—|
|efectivo|0|—|0|0|0,00|0,0|—|
|directo|57|42,11|1293|-234|5,00|797,5|2|
|E2|55|49,09|743|-234|3,19|296,0|1|
|E3|54|35,19|-18|-234|4,09|-416,0|1|
|congelado|45|44,44|723|-227|3,44|414,5|1|
|oraculo|61|100,00|11046|0|0,00|10136,0|—|
|techo|88|100,00|16393|0|0,00|15214,5|—|

El máximo de la malla asciende a 11046 USD. Invirtiendo al azar el signo de los movimientos de valoración por día se obtienen 7888 USD de media y un intervalo central simulado de 5552 a 10154 USD. Proporción igual o superior al observado con corrección de una réplica 0,18 %.

|Predicción sobre reglas|Ventanas|Acierto %|RMSE USD|Error absoluto USD|Reducción ECM vs E2 %|
|---|---:|---:|---:|---:|---:|
|directo|86|56,78|155,98|79,43|-14,35|
|E2|86|58,04|145,87|70,86|0,00|
|E3|86|53,25|148,59|73,76|-3,76|

|Control|Δ E3 neto|Δ E3 estrés|Límite inferior|Δ estrés sin mejor día|
|---|---:|---:|---:|---:|
|espera5|-5739|-5196,0|-9051,5|-5404,5|
|V13-A|-5125|-4579,0|-8434,5|-4805,0|
|V22|-2347|-1832,5|-5688,0|-2140,0|
|efectivo|-18|-416,0|-4271,5|-648,0|
|directo|-1311|-1213,5|-5069,0|-1335,0|
|E2|-761|-712,0|-4567,5|-835,0|
|congelado|-741|-830,5|-4686,0|-1062,5|

### Último año del tramo

|Política|Cierres|Acierto %|Neto USD|Peor|DD %|Estrés|Compras fallidas|
|---|---:|---:|---:|---:|---:|---:|---:|
|espera5|29|44,83|570|-183|2,64|406,0|—|
|V13-A|29|41,38|573|-113|2,36|413,0|—|
|V22|29|44,83|245|-227|2,94|48,5|—|
|efectivo|0|—|0|0|0,00|0,0|—|
|directo|23|34,78|20|-227|4,51|-150,5|1|
|E2|20|35,00|-22|-164|3,09|-165,0|1|
|E3|23|26,09|-17|-227|4,09|-160,5|1|
|congelado|25|44,00|703|-227|3,44|540,0|1|

SHA-256 del algoritmo principal `5ce620e13650c77b744b7cc0e1b60671a082910d143207948e03990668a4bf57`.

## 2019–2021

[QuantConnect 41964403 · 61bf1536387d26a201026f58174e1be4](https://www.quantconnect.com/project/41964403/61bf1536387d26a201026f58174e1be4) · [libros](ANT/libros.csv) · [azar](ANT/azar.csv) · [pronostico](ANT/pronostico.csv)

Señales admitidas 21 de 1181 candidatas amplias. 52 contratos o combinaciones admisibles al origen contando los originales. 0 observaciones amplias sin cierre, todas fuera de la cartera.

### Tramo completo

|Política|Cierres|Acierto %|Neto USD|Peor|DD %|Estrés|Compras fallidas|
|---|---:|---:|---:|---:|---:|---:|---:|
|espera5|19|15,79|-1260|-294|12,86|-1629,5|—|
|V13-A|15|20,00|-898|-344|11,64|-1163,0|—|
|V22|17|11,76|-1076|-216|11,03|-1370,5|—|
|efectivo|0|—|0|0|0,00|0,0|—|
|directo|9|22,22|-173|-344|6,62|-330,5|3|
|E2|3|0,00|-608|-344|6,08|-642,5|2|
|E3|7|14,29|-830|-344|8,30|-981,5|1|
|congelado|3|0,00|-627|-344|6,27|-659,0|0|
|oraculo|9|100,00|1324|0|0,00|1042,0|—|
|techo|18|100,00|2765|0|0,00|2254,0|—|

El máximo de la malla asciende a 1324 USD. Invirtiendo al azar el signo de los movimientos de valoración por día se obtienen 1918 USD de media y un intervalo central simulado de 1025 a 2790 USD. Proporción igual o superior al observado con corrección de una réplica 90,10 %.

|Predicción sobre reglas|Ventanas|Acierto %|RMSE USD|Error absoluto USD|Reducción ECM vs E2 %|
|---|---:|---:|---:|---:|---:|
|directo|20|72,50|141,27|96,60|-12,50|
|E2|20|81,46|133,18|88,17|0,00|
|E3|20|80,42|133,79|86,77|-0,91|

|Control|Δ E3 neto|Δ E3 estrés|Límite inferior|Δ estrés sin mejor día|
|---|---:|---:|---:|---:|
|espera5|430|648,0|-1283,5|376,5|
|V13-A|68|181,5|-1750,0|-75,0|
|V22|246|389,0|-1542,5|132,5|
|efectivo|-830|-981,5|-2913,0|-1147,5|
|directo|-657|-651,0|-2582,5|-817,0|
|E2|-222|-339,0|-2270,5|-505,0|
|congelado|-203|-322,5|-2254,0|-488,5|

### Último año del tramo

|Política|Cierres|Acierto %|Neto USD|Peor|DD %|Estrés|Compras fallidas|
|---|---:|---:|---:|---:|---:|---:|---:|
|espera5|8|0,00|-1111|-294|11,11|-1264,0|—|
|V13-A|7|0,00|-1199|-344|11,99|-1334,0|—|
|V22|8|0,00|-849|-216|8,49|-1019,0|—|
|efectivo|0|—|0|0|0,00|0,0|—|
|directo|4|0,00|-697|-344|6,97|-749,5|1|
|E2|2|0,00|-525|-344|5,25|-543,0|1|
|E3|2|0,00|-525|-344|5,25|-543,0|0|
|congelado|3|0,00|-627|-344|6,27|-659,0|0|

SHA-256 del algoritmo principal `26669181e1d218f207b417138dca90d2eb3a1fc5dec7dcf30a528556bce2af4e`.

## Abril de 2016 a 2018

[QuantConnect 41964644 · d05ce1cc173ba5e664e437784ce65e8e](https://www.quantconnect.com/project/41964644/d05ce1cc173ba5e664e437784ce65e8e) · [libros](HIST/libros.csv) · [azar](HIST/azar.csv) · [pronostico](HIST/pronostico.csv)

Señales admitidas 33 de 945 candidatas amplias. 73 contratos o combinaciones admisibles al origen contando los originales. 1 observaciones amplias sin cierre, todas fuera de la cartera.

### Tramo completo

|Política|Cierres|Acierto %|Neto USD|Peor|DD %|Estrés|Compras fallidas|
|---|---:|---:|---:|---:|---:|---:|---:|
|espera5|29|44,83|-22|-322|7,97|-402,0|—|
|V13-A|23|43,48|-240|-282|7,73|-523,0|—|
|V22|25|48,00|32|-322|7,06|-278,5|—|
|efectivo|0|—|0|0|0,00|0,0|—|
|directo|14|28,57|-337|-322|8,88|-584,0|4|
|E2|12|58,33|-11|-322|6,06|-212,0|3|
|E3|8|50,00|-467|-322|5,61|-579,5|3|
|congelado|13|38,46|-313|-282|7,38|-529,5|5|
|oraculo|15|100,00|1377|0|0,00|1111,5|—|
|techo|23|100,00|2080|0|0,00|1666,0|—|

El máximo de la malla asciende a 1377 USD. Invirtiendo al azar el signo de los movimientos de valoración por día se obtienen 1320 USD de media y un intervalo central simulado de 697 a 1939 USD. Proporción igual o superior al observado con corrección de una réplica 43,21 %.

|Predicción sobre reglas|Ventanas|Acierto %|RMSE USD|Error absoluto USD|Reducción ECM vs E2 %|
|---|---:|---:|---:|---:|---:|
|directo|25|56,67|99,57|56,22|-14,28|
|E2|25|74,17|93,14|50,54|0,00|
|E3|25|71,00|98,29|52,65|-11,36|

|Control|Δ E3 neto|Δ E3 estrés|Límite inferior|Δ estrés sin mejor día|
|---|---:|---:|---:|---:|
|espera5|-445|-177,5|-1330,5|-282,0|
|V13-A|-227|-56,5|-1209,5|-148,0|
|V22|-499|-301,0|-1454,0|-353,0|
|efectivo|-467|-579,5|-1732,5|-635,0|
|directo|-130|4,5|-1148,5|-115,0|
|E2|-456|-367,5|-1520,5|-397,5|
|congelado|-154|-50,0|-1203,0|-212,5|

### Último año del tramo

|Política|Cierres|Acierto %|Neto USD|Peor|DD %|Estrés|Compras fallidas|
|---|---:|---:|---:|---:|---:|---:|---:|
|espera5|16|31,25|-166|-322|8,08|-432,0|—|
|V13-A|11|27,27|-290|-282|7,14|-464,5|—|
|V22|12|33,33|-138|-322|7,06|-337,5|—|
|efectivo|0|—|0|0|0,00|0,0|—|
|directo|9|33,33|-211|-322|7,62|-395,5|2|
|E2|7|42,86|-111|-322|6,12|-250,0|2|
|E3|3|0,00|-567|-322|5,67|-617,5|3|
|congelado|8|25,00|-262|-282|6,04|-398,0|5|

SHA-256 del algoritmo principal `d13485b81a7ec799beb801ce31e34bdd50f83b16472ec021c5c733dcaf2bb6a7`.

[Protocolo](../PROTOCOLO.md) · [Comité adversarial](../COMITE.md) · [Método](../METODO.md) · [Seguimiento V22](../../MatrixSpecialistV22_NVDA_20261230/resultado/INFORME.md)
