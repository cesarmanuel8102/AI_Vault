# Matrix Specialist V11 · Opciones de NVDA

30 de diciembre de 2026 · Prueba histórica de salidas sobre dos selecciones congeladas · 1 de enero de 2022 a 28 de diciembre de 2026. Neto acumulado en USD por cartera de 10.000. Efectivo sin remuneración, resultado cero.

**Resultado.** La mejor salida entre las políticas probadas fue la referencia de 60 minutos en las dos bases. En V5-B se pasó de 4.886 a 502 USD con las cuatro reglas. Sobre V10-C se pasó de 4.986 a 495. V11 combinada quedó por debajo en cada uno de los cinco años, incluso cuando ambas referencias perdieron en 2025. El drawdown de cierres subió de 3,70 % a 8,77 % aunque la peor pérdida individual mejoró de −202 a −152 USD. Duplicar costes llevó ambos resultados combinados por debajo del efectivo.

**Mecanismo observado.** Con V5-B, A+B+C adelantaron 90 salidas y redujeron el resultado en 3.026 USD. D prolongó tres posiciones que juntas habrían dejado 1.841 USD en +60 y dejaron 483 en +90. El strangle del 23 de febrero de 2024 pasó de 1.239 a 1 USD. La call del 4 de mayo de 2022 habría ganado 563 USD en +60 y se vendió en +16 con pérdida de 67. La política combinada recortó 1.601 USD netos en las perdedoras y cedió 5.985 USD en las ganadoras. Convirtió 25 ganadoras en operaciones no positivas y rescató cinco.

**Lectura estadística.** En V5-B había 42 casos donde +16 hubiera mejorado +60. ABC detectó 39, a costa de recomendar 90 cambios. Entre 102 casos con cobertura completa acertó la decisión de cambiar o mantener el 47,06 % frente a 58,82 % al mantener siempre. D aplicada sola acertó 6 extensiones de 13. Ninguna regla demostró capacidad incremental bajo los criterios previos. El intervalo simultáneo de la diferencia neta ABCD en V5-B abarca de −9.803 a +1.035 USD. La fuerte caída observada basta para descartar su adopción en este ensayo, sin inferir que toda gestión dinámica sea perjudicial.

**Siguiente contraste defendible.** Conservar el cierre en +60 y las dos selecciones congeladas. El beneficio adicional de 100 USD de V10-C proviene de dos exclusiones conocidas. Mantenerlas separadas y recoger casos inéditos para evaluar si se sostiene la diferencia. No optimizar los minutos de salida sobre esta muestra.


## Comparación principal y controles

modelo | ops | neto | vsV5 | vsV10 | peor | DD | win | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 103 | 4886.00 | 0.00 | -100.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 3647.00 | 2295.00
F-ABCD | 103 | 502.00 | -4384.00 | -4484.00 | -152.00 | 8.77 | 25.24 | -448.00 | -276.00 | -1092.00
F-16 | 103 | -682.00 | -5568.00 | -5668.00 | -152.00 | 8.65 | 27.18 | -1599.50 | -1095.00 | -1408.00
F-90 | 103 | 3370.00 | -1516.00 | -1616.00 | -344.00 | 5.89 | 40.78 | 2410.50 | 1402.00 | 80.00
V10-C | 101 | 4986.00 | 100.00 | 0.00 | -202.00 | 3.70 | 45.54 | 4015.50 | 3747.00 | 2395.00
T-ABCD | 101 | 495.00 | -4391.00 | -4491.00 | -152.00 | 8.77 | 24.75 | -443.00 | -283.00 | -1099.00
T-16 | 101 | -689.00 | -5575.00 | -5675.00 | -152.00 | 8.65 | 26.73 | -1594.50 | -1102.00 | -1415.00
T-90 | 101 | 3476.00 | -1410.00 | -1510.00 | -344.00 | 5.89 | 41.58 | 2527.50 | 1508.00 | 186.00

F usa las entradas de V5-B y T las de V10-C. Ambas bases salen a los 60 minutos desde la señal. Las letras después del guion indican qué reglas de V11 se activan. Los controles 16 y 90 usan una hora fija desde la señal, con +60 si +90 no cabe en la sesión. DD mide el drawdown porcentual entre cierres, win el porcentaje de operaciones estrictamente positivas. Las dos últimas columnas excluyen el mejor día o los tres mejores días de cada cuenta. Los conjuntos se solapan, por lo que no deben sumarse.

[Gráfico interactivo](NVDA_V11.html) · [Tabla general](comparacion.csv) · [Operaciones](operaciones.csv) · [Meses](mensual.csv) · [Años](anual.csv) · [Tipos](tipos.csv)

### Evolución por año y riesgo

year | V5-B | F-ABCD | delta_F | V10-C | T-ABCD | delta_T
--- | --- | --- | --- | --- | --- | ---
2022 | 754 | -421 | -1175 | 754 | -421 | -1175
2023 | 1971 | 371 | -1600 | 1971 | 371 | -1600
2024 | 1818 | 777 | -1041 | 1904 | 783 | -1121
2025 | -151 | -229 | -78 | -137 | -242 | -105
2026 | 494 | 4 | -490 | 494 | 4 | -490

modelo | peor_id | estructura | strike | peor | DD | maximo | minimo | tiempo_medio
--- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 20220225615 | put | 237.5 | -202.00 | 3.70 | 11020.00 | 10612.00 | 59.00
F-ABCD | 20220225615 | put | 237.5 | -152.00 | 8.77 | 10070.00 | 9187.00 | 21.43
F-16 | 20220225615 | put | 237.5 | -152.00 | 8.65 | 10070.00 | 9199.00 | 15.00
F-90 | 20240328615 | strangle | 905/900 | -344.00 | 5.89 | 10809.00 | 10172.00 | 89.00
V10-C | 20220225615 | put | 237.5 | -202.00 | 3.70 | 11020.00 | 10612.00 | 59.00
T-ABCD | 20220225615 | put | 237.5 | -152.00 | 8.77 | 10070.00 | 9187.00 | 21.55
T-16 | 20220225615 | put | 237.5 | -152.00 | 8.65 | 10070.00 | 9199.00 | 15.00
T-90 | 20240328615 | strangle | 905/900 | -344.00 | 5.89 | 10809.00 | 10172.00 | 89.00

Los identificadores unen fecha en formato AAAAMMDD y minuto de origen de tres cifras. Máximo y mínimo son los saldos de la mayor caída relativa. Tiempo medio en minutos desde la compra. [Riesgo de las 36 carteras](riesgo.csv)

## Decisión del comité

**Fallo definitivo V11. Rechazar las cuatro modificaciones. Mantener salida fija en +60.**

ABCD obtiene 502 USD sobre V5-B y 495 sobre V10-C, frente a 4.886 y 4.986 originales. Bajo estrés pierde 448 y 443 USD, respectivamente.

**Riesgo.** Reduce la peor pérdida de 202 a 152 USD, pero agrava el drawdown del 3,70 % al 8,77 %. Sobre V5-B recorta pérdidas por 1.601 USD y sacrifica ganancias por 5.985.

**Diagnósticos**

- A es la menos perjudicial, aunque resta 206 USD individualmente.
- B y C anticipan demasiadas salidas y destruyen recuperaciones.
- D empeora las tres extensiones supervivientes de ABC, restando 1.358 USD.

Ninguna regla demuestra capacidad predictiva incremental frente a mantener. Los controles fijos +16 y +90 también resultan inferiores.

**Recomendación del juez.** Conservar V5-B como referencia, sin retocar umbrales ni seleccionar retrospectivamente excepciones. Priorizar validación prospectiva.


[Debate y fallo previo](../COMITE.md) · [Reglas congeladas](../PROTOCOLO.md) · [Revisión del código](../REVISION.md) · [Fuentes](../FUENTES.md)

## Lógica evaluada

- A exige pérdidas liquidables al bid en los minutos 5, 10 y 15, cada vez más grandes.
- B exige ausencia de avance en el sentido de la call o put a los 15 minutos. Para el strangle, movimiento absoluto inferior a la mitad de la mediana pronosticada a una hora.
- C exige que bajen tanto la volatilidad realizada de 15 minutos como la implícita de la pareja de opciones al precio de origen. Es distinta de la C de V10 que selecciona entradas.
- D solo actúa si se sigue dentro. Extiende cuando el neto del minuto 59 supera la mediana del tramo 45–59, esta supera la mediana del tramo 30–44 y ambas medianas son positivas.

A, B y C se deciden en +15. Basta una activa para liquidar desde +16. Si no, D puede prolongar hasta +90. Ante información incompleta se inhabilita solo la regla afectada. No se reabre la operación.

## Qué gana o sacrifica cada regla

modelo | cambios | mejora | empeora | recupera | sacrifica | delta_perdedoras | delta_ganadoras | delta | delta_x2
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 0 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00
F-A | 20 | 9 | 10 | 0 | 6 | 347.00 | -553.00 | -206.00 | -189.50
F-B | 53 | 23 | 29 | 0 | 15 | 693.00 | -2032.00 | -1339.00 | -1325.00
F-C | 71 | 32 | 38 | 5 | 20 | 1425.00 | -3853.00 | -2428.00 | -2397.00
F-D | 13 | 6 | 7 | 0 | 0 | 0.00 | -1241.00 | -1241.00 | -1263.00
F-ABCD | 93 | 39 | 53 | 5 | 25 | 1601.00 | -5985.00 | -4384.00 | -4352.50
F-16 | 103 | 42 | 60 | 8 | 26 | 1884.00 | -7452.00 | -5568.00 | -5504.00
F-90 | 103 | 38 | 63 | 6 | 10 | -674.00 | -842.00 | -1516.00 | -1494.00
V10-C | 0 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00
T-A | 20 | 9 | 10 | 0 | 6 | 347.00 | -553.00 | -206.00 | -189.50
T-B | 52 | 22 | 29 | 0 | 15 | 613.00 | -2032.00 | -1419.00 | -1403.50
T-C | 70 | 31 | 38 | 4 | 20 | 1398.00 | -3853.00 | -2455.00 | -2424.50
T-D | 13 | 6 | 7 | 0 | 0 | 0.00 | -1241.00 | -1241.00 | -1263.00
T-ABCD | 91 | 37 | 53 | 4 | 25 | 1494.00 | -5985.00 | -4491.00 | -4458.50
T-16 | 101 | 40 | 60 | 7 | 26 | 1777.00 | -7452.00 | -5675.00 | -5610.00
T-90 | 101 | 38 | 61 | 6 | 10 | -668.00 | -842.00 | -1510.00 | -1488.00

Se compara operación a operación con +60. Recupera significa que un neto no positivo pasó a ser positivo. Sacrifica significa el caso inverso. El cambio sobre pérdidas y ganancias incluye también alteraciones del importe sin cambio de signo. Los empates iniciales se registran aparte en [atribución](atribucion.csv).

modelo | minuto | ops | neto | original | delta | estres | ganadoras | peor
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-ABCD | 16 | 90 | -1569.00 | 1457.00 | -3026.00 | -2293.00 | 17 | -152.00
F-ABCD | 60 | 10 | 1588.00 | 1588.00 | 0.00 | 1440.00 | 6 | -113.00
F-ABCD | 90 | 3 | 483.00 | 1841.00 | -1358.00 | 405.00 | 3 | 1.00
T-ABCD | 16 | 88 | -1576.00 | 1557.00 | -3133.00 | -2288.00 | 16 | -152.00
T-ABCD | 60 | 10 | 1588.00 | 1588.00 | 0.00 | 1440.00 | 6 | -113.00
T-ABCD | 90 | 3 | 483.00 | 1841.00 | -1358.00 | 405.00 | 3 | 1.00

[Desglose por horizonte](horizontes.csv) · [Instrumento y horizonte](tipos_horizonte.csv)

### Casos de mayor impacto sobre V5-B

fecha | minuto | tipo | K | objetivo | original | neto | delta | A | B | C | D
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
20240223 | 615 | strangle | 810/800 | 90 | 1239 | 1 | -1238 | 0 | 0 | 0 | 1
20220504 | 855 | call | 192.5 | 16 | 563 | -67 | -630 | 0 | 0 | 1 | 1
20231229 | 615 | put | 497.5 | 16 | 574 | -1 | -575 | 0 | 0 | 1 | 1
20230601 | 615 | call | 390 | 16 | 213 | -87 | -300 | 0 | 1 | 0 | 1
20251017 | 615 | call | 182.5 | 16 | -96 | 0 | 96 | 0 | 0 | 1 | 0
20220916 | 615 | call | 129 | 16 | -46 | 53 | 99 | 0 | 0 | 1 | 0
20240328 | 615 | strangle | 905/900 | 16 | -189 | -54 | 135 | 1 | 1 | 1 | 0
20220511 | 615 | call | 172.5 | 16 | -42 | 138 | 180 | 0 | 0 | 1 | 0

El minuto de origen se expresa desde medianoche de Nueva York. La D contrafactual se sigue observando aunque la cartera ya haya salido. Solo las operaciones que seguían abiertas podían usarla. [Todos los cambios de ABCD](cambios_ABCD.csv)

## Capacidad predictiva

El pronóstico del subyacente es idéntico al de V10, comprobado por firma. Acierto direccional de 51,80 % y error de magnitud de 37,769 pb en 3.730 observaciones según la referencia archivada. V11 pronostica la conveniencia de cambiar la hora de salida.

base | factor | n | cubiertos | propuestas | buenas | precision | frecuencia | acierto | mantener | delta_pp | delta_neto
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | A | 103 | 103 | 20 | 9 | 45.00 | 40.78 | 57.28 | 59.22 | -1.94 | -206.00
V5-B | B | 103 | 103 | 53 | 23 | 43.40 | 40.78 | 52.43 | 59.22 | -6.80 | -1339.00
V5-B | C | 103 | 102 | 71 | 32 | 45.07 | 41.18 | 51.96 | 58.82 | -6.86 | -2428.00
V5-B | ABC | 103 | 102 | 90 | 39 | 43.33 | 41.18 | 47.06 | 58.82 | -11.76 | -3026.00
V5-B | D | 103 | 103 | 13 | 6 | 46.15 | 36.89 | 62.14 | 63.11 | -0.97 | -1241.00
V5-B | D tras ABC | 13 | 13 | 3 | 0 | 0.00 | 53.85 | 23.08 | 46.15 | -23.08 | -1358.00
V10-C | A | 101 | 101 | 20 | 9 | 45.00 | 39.60 | 58.42 | 60.40 | -1.98 | -206.00
V10-C | B | 101 | 101 | 52 | 22 | 42.31 | 39.60 | 52.48 | 60.40 | -7.92 | -1419.00
V10-C | C | 101 | 100 | 70 | 31 | 44.29 | 40.00 | 52.00 | 60.00 | -8.00 | -2455.00
V10-C | ABC | 101 | 100 | 88 | 37 | 42.05 | 40.00 | 46.00 | 60.00 | -14.00 | -3133.00
V10-C | D | 101 | 101 | 13 | 6 | 46.15 | 37.62 | 61.39 | 62.38 | -0.99 | -1241.00
V10-C | D tras ABC | 13 | 13 | 3 | 0 | 0.00 | 53.85 | 23.08 | 46.15 | -23.08 | -1358.00

Precisión es la fracción de cambios recomendados que mejoraron el neto. Frecuencia es el porcentaje entre todos los cubiertos donde habría convenido cambiar. Acierto considera tanto cambiar como mantener. Se contrasta con mantener siempre a +60. Un empate no es mejora. En ABC se exige cobertura completa de los tres para esta métrica. En la cuenta se usan todas las reglas disponibles. D tras ABC mide únicamente posiciones supervivientes. [Detalle predictivo](prediccion.csv)

contraste | metrica | cambio | inf95 | sup95
--- | --- | --- | --- | ---
V5-B A | acierto pp | -1.94 | -19.56 | 15.68
V5-B B | acierto pp | -6.80 | -32.97 | 19.38
V5-B C | acierto pp | -6.86 | -34.86 | 21.13
V5-B ABC | acierto pp | -11.76 | -44.29 | 20.76
V5-B D | acierto pp | -0.97 | -12.57 | 10.63
V10-C A | acierto pp | -1.98 | -19.95 | 15.99
V10-C B | acierto pp | -7.92 | -33.85 | 18.01
V10-C C | acierto pp | -8.00 | -36.25 | 20.25
V10-C ABC | acierto pp | -14.00 | -46.22 | 18.22
V10-C D | acierto pp | -0.99 | -12.85 | 10.86

## Incertidumbre y criterio de promoción

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres | meses_gana | meses_pierde
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-ABCD vs Cash | neto | 502.00 | -3391.60 | 4395.60 | -276.00 | -1092.00 | 16.00 | 30.00
F-ABCD vs Cash | estres | -448.00 | -4202.77 | 3306.77 | -1171.50 | -1942.00 | 13.00 | 33.00
F-ABCD vs V5-B | neto | -4384.00 | -9803.22 | 1035.22 | -4564.00 | -4798.00 | 15.00 | 30.00
F-ABCD vs V5-B | estres | -4352.50 | -9743.86 | 1038.86 | -4530.00 | -4765.50 | 15.00 | 30.00
F-ABCD vs V10-C | neto | -4484.00 | -9888.27 | 920.27 | -4664.00 | -4898.00 | 14.00 | 31.00
F-ABCD vs V10-C | estres | -4463.50 | -9838.23 | 911.23 | -4641.00 | -4876.50 | 14.00 | 31.00
F-ABCD vs F-16 | neto | 1184.00 | -1459.68 | 3827.68 | 514.00 | 66.00 | 7.00 | 3.00
F-ABCD vs F-16 | estres | 1151.50 | -1436.91 | 3739.91 | 494.00 | 68.00 | 7.00 | 3.00
F-ABCD vs F-90 | neto | -2868.00 | -8571.88 | 2835.88 | -3158.00 | -3427.00 | 27.00 | 18.00
F-ABCD vs F-90 | estres | -2858.50 | -8547.91 | 2830.91 | -3142.50 | -3407.50 | 27.00 | 18.00
T-ABCD vs Cash | neto | 495.00 | -3400.89 | 4390.89 | -283.00 | -1099.00 | 15.00 | 30.00
T-ABCD vs Cash | estres | -443.00 | -4202.06 | 3316.06 | -1166.50 | -1937.00 | 12.00 | 33.00
T-ABCD vs V5-B | neto | -4391.00 | -9809.14 | 1027.14 | -4571.00 | -4805.00 | 15.00 | 30.00
T-ABCD vs V5-B | estres | -4347.50 | -9740.44 | 1045.44 | -4525.00 | -4760.50 | 15.00 | 30.00
T-ABCD vs V10-C | neto | -4491.00 | -9893.48 | 911.48 | -4671.00 | -4905.00 | 13.00 | 31.00
T-ABCD vs V10-C | estres | -4458.50 | -9832.81 | 915.81 | -4636.00 | -4871.50 | 13.00 | 31.00
T-ABCD vs T-16 | neto | 1184.00 | -1459.68 | 3827.68 | 514.00 | 66.00 | 7.00 | 3.00
T-ABCD vs T-16 | estres | 1151.50 | -1436.91 | 3739.91 | 494.00 | 68.00 | 7.00 | 3.00
T-ABCD vs T-90 | neto | -2981.00 | -8658.33 | 2696.33 | -3271.00 | -3540.00 | 26.00 | 18.00
T-ABCD vs T-90 | estres | -2970.50 | -8633.80 | 2692.80 | -3254.50 | -3519.50 | 26.00 | 18.00

En esta tabla los mejores días son los del diferencial. Cada efecto marginal promedia los ocho pares de carteras que solo difieren por el filtro señalado.

contraste | metrica | cambio | inf95 | sup95 | sinDia
--- | --- | --- | --- | --- | ---
V5-B efecto A | neto | -125.00 | -563.08 | 313.08 | -158.75
V5-B efecto A | estres | -118.62 | -547.20 | 309.95 | -153.00
V5-B efecto B | neto | -872.75 | -2147.58 | 402.08 | -952.75
V5-B efecto B | estres | -868.12 | -2128.58 | 392.33 | -946.62
V5-B efecto C | neto | -2055.25 | -5497.32 | 1386.82 | -2235.25
V5-B efecto C | estres | -2027.38 | -5428.79 | 1374.04 | -2204.88
V5-B efecto D | neto | -1343.25 | -5423.99 | 2737.49 | -1405.75
V5-B efecto D | estres | -1352.75 | -5413.45 | 2707.95 | -1414.00
V10-C efecto A | neto | -125.00 | -563.08 | 313.08 | -158.75
V10-C efecto A | estres | -118.62 | -547.20 | 309.95 | -153.00
V10-C efecto B | neto | -952.75 | -2166.83 | 261.33 | -1024.75
V10-C efecto B | estres | -946.62 | -2147.05 | 253.80 | -1017.12
V10-C efecto C | neto | -2082.25 | -5520.31 | 1355.81 | -2262.25
V10-C efecto C | estres | -2054.88 | -5452.17 | 1342.42 | -2232.38
V10-C efecto D | neto | -1343.25 | -5423.99 | 2737.49 | -1405.75
V10-C efecto D | estres | -1352.75 | -5413.45 | 2707.95 | -1414.00

Se hicieron 50.000 remuestreos comunes de 60 bloques mensuales con reposición, diciembre de 2026 parcial. Semilla 301231. Intervalos simultáneos aproximados al 95 % sobre 486 contrastes mediante máximo estandarizado, crítico 3.305. No corrigen la exploración de versiones previas ni conservan toda la dependencia entre meses. Se exige incremento estresado con límite inferior positivo, persistencia sin mejor día diferencial y riesgo sin empeorar frente a ambas bases. Pasan 0 de 34 alternativas y controles. Cualquier selección futura requiere una muestra inédita.

[Puerta económica](puerta.csv) · [Intervalos](intervalos.csv) · [Diferencias](diferencias.csv)

## Todas las carteras

modelo | ops | neto | vsV5 | vsV10 | peor | DD | win | estres | antes | extiende | retrasos
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 103 | 4886.00 | 0.00 | -100.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 0 | 0 | 0
F-A | 103 | 4680.00 | -206.00 | -306.00 | -202.00 | 5.68 | 38.83 | 3715.00 | 20 | 0 | 0
F-B | 103 | 3547.00 | -1339.00 | -1439.00 | -152.00 | 8.90 | 30.10 | 2579.50 | 53 | 0 | 0
F-AB | 103 | 3456.00 | -1430.00 | -1530.00 | -152.00 | 9.90 | 29.13 | 2491.50 | 55 | 0 | 0
F-C | 103 | 2458.00 | -2428.00 | -2528.00 | -202.00 | 5.82 | 30.10 | 1507.50 | 71 | 0 | 0
F-AC | 103 | 2362.00 | -2524.00 | -2624.00 | -202.00 | 7.22 | 29.13 | 1414.50 | 76 | 0 | 0
F-BC | 103 | 1967.00 | -2919.00 | -3019.00 | -152.00 | 7.71 | 26.21 | 1013.50 | 89 | 0 | 0
F-ABC | 103 | 1860.00 | -3026.00 | -3126.00 | -152.00 | 8.77 | 25.24 | 909.50 | 90 | 0 | 0
F-D | 103 | 3645.00 | -1241.00 | -1341.00 | -202.00 | 3.65 | 44.66 | 2641.50 | 0 | 13 | 0
F-AD | 103 | 3439.00 | -1447.00 | -1547.00 | -202.00 | 5.60 | 38.83 | 2452.00 | 20 | 13 | 0
F-BD | 103 | 2251.00 | -2635.00 | -2735.00 | -152.00 | 8.85 | 30.10 | 1269.00 | 53 | 9 | 0
F-ABD | 103 | 2160.00 | -2726.00 | -2826.00 | -152.00 | 9.85 | 29.13 | 1181.00 | 55 | 9 | 0
F-CD | 103 | 980.00 | -3906.00 | -4006.00 | -202.00 | 5.82 | 30.10 | 27.50 | 71 | 4 | 0
F-ACD | 103 | 884.00 | -4002.00 | -4102.00 | -202.00 | 7.22 | 29.13 | -65.50 | 76 | 4 | 0
F-BCD | 103 | 609.00 | -4277.00 | -4377.00 | -152.00 | 7.71 | 26.21 | -344.00 | 89 | 3 | 0
F-ABCD | 103 | 502.00 | -4384.00 | -4484.00 | -152.00 | 8.77 | 25.24 | -448.00 | 90 | 3 | 0
F-16 | 103 | -682.00 | -5568.00 | -5668.00 | -152.00 | 8.65 | 27.18 | -1599.50 | 103 | 0 | 0
F-90 | 103 | 3370.00 | -1516.00 | -1616.00 | -344.00 | 5.89 | 40.78 | 2410.50 | 0 | 103 | 0
V10-C | 101 | 4986.00 | 100.00 | 0.00 | -202.00 | 3.70 | 45.54 | 4015.50 | 0 | 0 | 0
T-A | 101 | 4780.00 | -106.00 | -206.00 | -202.00 | 5.68 | 39.60 | 3826.00 | 20 | 0 | 0
T-B | 101 | 3567.00 | -1319.00 | -1419.00 | -152.00 | 8.90 | 30.69 | 2612.00 | 52 | 0 | 0
T-AB | 101 | 3476.00 | -1410.00 | -1510.00 | -152.00 | 9.90 | 29.70 | 2524.00 | 54 | 0 | 0
T-C | 101 | 2531.00 | -2355.00 | -2455.00 | -202.00 | 5.82 | 29.70 | 1591.00 | 70 | 0 | 0
T-AC | 101 | 2435.00 | -2451.00 | -2551.00 | -202.00 | 7.22 | 28.71 | 1498.00 | 75 | 0 | 0
T-BC | 101 | 1960.00 | -2926.00 | -3026.00 | -152.00 | 7.71 | 25.74 | 1018.50 | 87 | 0 | 0
T-ABC | 101 | 1853.00 | -3033.00 | -3133.00 | -152.00 | 8.77 | 24.75 | 914.50 | 88 | 0 | 0
T-D | 101 | 3745.00 | -1141.00 | -1241.00 | -202.00 | 3.65 | 45.54 | 2752.50 | 0 | 13 | 0
T-AD | 101 | 3539.00 | -1347.00 | -1447.00 | -202.00 | 5.60 | 39.60 | 2563.00 | 20 | 13 | 0
T-BD | 101 | 2271.00 | -2615.00 | -2715.00 | -152.00 | 8.85 | 30.69 | 1301.50 | 52 | 9 | 0
T-ABD | 101 | 2180.00 | -2706.00 | -2806.00 | -152.00 | 9.85 | 29.70 | 1213.50 | 54 | 9 | 0
T-CD | 101 | 1053.00 | -3833.00 | -3933.00 | -202.00 | 5.82 | 29.70 | 111.00 | 70 | 4 | 0
T-ACD | 101 | 957.00 | -3929.00 | -4029.00 | -202.00 | 7.22 | 28.71 | 18.00 | 75 | 4 | 0
T-BCD | 101 | 602.00 | -4284.00 | -4384.00 | -152.00 | 7.71 | 25.74 | -339.00 | 87 | 3 | 0
T-ABCD | 101 | 495.00 | -4391.00 | -4491.00 | -152.00 | 8.77 | 24.75 | -443.00 | 88 | 3 | 0
T-16 | 101 | -689.00 | -5575.00 | -5675.00 | -152.00 | 8.65 | 26.73 | -1594.50 | 101 | 0 | 0
T-90 | 101 | 3476.00 | -1410.00 | -1510.00 | -344.00 | 5.89 | 41.58 | 2527.50 | 0 | 101 | 0

## Trazabilidad

[QC V11 corregida](https://www.quantconnect.com/project/41938384/97f421cb7a530152d1687c90001eb633) · [QC V10](https://www.quantconnect.com/project/41937780/4bafe77881baba6590236f8f39da0e37) · [Primer envío fallido excluido](https://www.quantconnect.com/project/41938384/3d18b64012452fe531d0390ad0cf37ee)

El primer envío intentó leer un snapshot fuera del minuto de entrada durante el calentamiento. Se corrigió la indentación de la llamada de inicio de seguimiento y se añadió una prueba. Se conservaron los criterios de decisión y los datos. El entrenamiento empieza en enero de 2020. Las decisiones se evalúan en 2022–2026.

LEAN calcula 36 carteras internas en la misma corrida. El informe nativo registra cero órdenes. Se simula un contrato por pata, máximo de 1.000 USD con comisión, una posición a la vez. Ask de +1 y bid conjunto del minuto objetivo o primera punta admisible posterior, sin imputar valores. Un dólar de comisión por lado y contrato. Estrés duplica horquillas y comisiones a operaciones fijas. Sin modelar impacto, prioridad de órdenes ni garantía de ejecución conjunta.

Se conciliaron las 103 entradas de V5-B y las 101 de V10-C, incluyendo precio, tipo de contrato, vencimiento, hora de salida, costes y neto. 103 comparaciones con horizonte de 90 minutos. 0 salidas contrafactuales retrasadas entre los tres horizontes. Las últimas observaciones son previas al cierre y las cuentas se reconstruyen sin solapamiento. [Cinta de decisiones](cinta.csv) · [Conciliación](conciliacion.csv) · [Embudo original](embudo.csv)

- Protocolo SHA256 `3cc3b6bd703338d3195b11c4c1e750b57fe2f82f2dc1b2e7bcd4ea142dae9742`
- Algoritmo SHA256 `e4a471fca35e6b462547aa637a81873705385a6517051161b69c3974130d1bfe`
- Datos SHA256 `e125e5cf97415265c8581950c43ddb0514649f5a0c19437fd7d2d43e9c6e2d5b`
- Firma de predicciones `p3095415327571433`

Para reconstruir con la carpeta hermana de V10 disponible, ejecutar desde V11 `python -B -X utf8 informe.py`, `python -B grafico.py`, `node verificar.js` y `python -B verificar.py`. No requiere otro backtest.
