## 2022–28 de diciembre de 2026

[Gráfico interactivo](V13/NVDA_V13.html) · [QC](https://www.quantconnect.com/project/41947977/a5d3bce37fc2184f0dc5b96504757bdd) · [Comparación](V13/comparacion.csv) · [Operaciones](V13/operaciones.csv)

modelo | ops | ganadoras | win | neto | vsV5 | vsV10 | peor | DD | estres | dobles
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 103 | 46 | 44.66 | 4886.00 | 0.00 | -100.00 | -202.00 | 3.70 | 3904.50 | 12
F-A | 95 | 45 | 47.37 | 5021.00 | 135.00 | 35.00 | -202.00 | 3.70 | 4072.00 | 12
F-B | 33 | 20 | 60.61 | 2114.00 | -2772.00 | -2872.00 | -202.00 | 2.00 | 1801.00 | 4
F-C | 94 | 42 | 44.68 | 4517.00 | -369.00 | -469.00 | -202.00 | 3.70 | 3589.00 | 10
F-D | 26 | 13 | 50.00 | 599.00 | -4287.00 | -4387.00 | -202.00 | 3.82 | 356.00 | 2
F-ABCD | 95 | 43 | 45.26 | 4539.00 | -347.00 | -447.00 | -202.00 | 3.70 | 3607.50 | 10
V10-C | 101 | 46 | 45.54 | 4986.00 | 100.00 | 0.00 | -202.00 | 3.70 | 4015.50 | 12
T-A | 94 | 45 | 47.87 | 5107.00 | 221.00 | 121.00 | -202.00 | 3.70 | 4163.00 | 12
T-B | 33 | 20 | 60.61 | 2114.00 | -2772.00 | -2872.00 | -202.00 | 2.00 | 1801.00 | 4
T-C | 92 | 42 | 45.65 | 4617.00 | -269.00 | -369.00 | -202.00 | 3.70 | 3700.00 | 10
T-D | 26 | 13 | 50.00 | 599.00 | -4287.00 | -4387.00 | -202.00 | 3.82 | 356.00 | 2
T-ABCD | 93 | 43 | 46.24 | 4639.00 | -247.00 | -347.00 | -202.00 | 3.70 | 3718.50 | 10

### Origen del cambio frente a la base respectiva

modelo | cubiertas | descarta | ganadoras_excluidas | perdedoras_excluidas | evita | sacrifica | delta | delta_x2 | excluye_dobles
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 103 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
F-A | 101 | 8 | 1 | 7 | 185.00 | 50.00 | 135.00 | 167.50 | 0
F-B | 101 | 70 | 26 | 44 | 2257.00 | 5029.00 | -2772.00 | -2103.50 | 8
F-C | 19 | 9 | 4 | 5 | 261.00 | 630.00 | -369.00 | -315.50 | 2
F-D | 77 | 77 | 33 | 44 | 2195.00 | 6482.00 | -4287.00 | -3548.50 | 10
F-ABCD | 19 | 8 | 3 | 5 | 261.00 | 608.00 | -347.00 | -297.00 | 2
V10-C | 101 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
T-A | 99 | 7 | 1 | 6 | 171.00 | 50.00 | 121.00 | 147.50 | 0
T-B | 99 | 68 | 26 | 42 | 2157.00 | 5029.00 | -2872.00 | -2214.50 | 8
T-C | 19 | 9 | 4 | 5 | 261.00 | 630.00 | -369.00 | -315.50 | 2
T-D | 75 | 75 | 33 | 42 | 2095.00 | 6482.00 | -4387.00 | -3659.50 | 10
T-ABCD | 19 | 8 | 3 | 5 | 261.00 | 608.00 | -347.00 | -297.00 | 2

El neto incremental es la pérdida evitada menos la ganancia sacrificada. Los descartes tienen rendimiento real simulado cero. Los resultados contrafactuales de entrar se guardan por separado. [Atribución](V13/atribucion.csv) · [Rechazadas](V13/rechazadas.csv) · [Rescates](V13/rescates.csv)

modelo | fase | n | ops | neto | delta | estres | peor
--- | --- | --- | --- | --- | --- | --- | ---
V5-B | Cuatro disponibles | 19 | 19 | 490.00 | 0.00 | 382.50 | -103.00
V5-B | Sin los cuatro | 84 | 84 | 4396.00 | 0.00 | 3522.00 | -202.00
F-ABCD | Cuatro disponibles | 19 | 11 | 143.00 | -347.00 | 85.50 | -103.00
F-ABCD | Sin los cuatro | 84 | 84 | 4396.00 | 0.00 | 3522.00 | -202.00
V10-C | Cuatro disponibles | 19 | 19 | 490.00 | 0.00 | 382.50 | -103.00
V10-C | Sin los cuatro | 82 | 82 | 4496.00 | 0.00 | 3633.00 | -202.00
T-ABCD | Cuatro disponibles | 19 | 11 | 143.00 | -347.00 | 85.50 | -103.00
T-ABCD | Sin los cuatro | 82 | 82 | 4496.00 | 0.00 | 3633.00 | -202.00

[Arranque y cobertura](V13/etapas.csv) · [Entrenamiento por trimestre](V13/entrenamiento.csv)

### ¿Se identifica un momento favorable?

base | factor | n | pronosticos | etiquetas | pares | alertas | aciertos | positivos | frecuencia | precision | sensibilidad
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | C | 103 | 19 | 103 | 19 | 10 | 2 | 4 | 21.05 | 20.00 | 50.00
V5-B | D | 103 | 77 | 99 | 73 | 0 | 0 | 20 | 27.40 | — | 0.00
V5-B | S | 103 | 77 | 103 | 77 | 40 | 24 | 48 | 62.34 | 60.00 | 50.00
V10-C | C | 101 | 19 | 101 | 19 | 10 | 2 | 4 | 21.05 | 20.00 | 50.00
V10-C | D | 101 | 75 | 98 | 72 | 0 | 0 | 20 | 27.78 | — | 0.00
V10-C | S | 101 | 75 | 101 | 75 | 39 | 23 | 46 | 61.33 | 58.97 | 50.00

base | factor | brier | referencia | delta
--- | --- | --- | --- | ---
V5-B | C | 0.19905 | 0.20004 | -0.00099
V5-B | D | 0.21029 | 0.20350 | 0.00679
V5-B | S | 0.24294 | 0.25333 | -0.01039
V10-C | C | 0.19905 | 0.20004 | -0.00099
V10-C | D | 0.21222 | 0.20557 | 0.00665
V10-C | S | 0.24264 | 0.25294 | -0.01031

Brier menor es mejor. La referencia de cada modelo es la frecuencia histórica de esa clase de estructura en su ventana de entrenamiento. El contraste se limita a casos con referencia, pronóstico previo y desenlace completo. La alerta es superar la frecuencia para C, al menos 15 votos favorables para D o más de 15 para S. La precisión es la fracción de alertas con etiqueta favorable, no el porcentaje de ventas en el máximo.

contraste | cambio | inf95 | sup95
--- | --- | --- | ---
V5-B D | 0.00679 | -0.01765 | 0.03124
V5-B S | -0.01039 | -0.04077 | 0.01999
V10-C D | 0.00665 | -0.01805 | 0.03134
V10-C S | -0.01031 | -0.04161 | 0.02099

base | factor | grupo | n | efectividad | maximo | top4 | pct_top4 | rango | versus_media | versus_mediana | hasta_max
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | D | Cubiertas | 73 | 27.40 | 7.00 | 18.00 | 24.66 | 9.14 | 1.09 | 1.01 | 40.92
V5-B | D | Recomienda | 0 | — | 0.00 | 0.00 | — | — | — | — | —
V5-B | D | No recomienda | 73 | 27.40 | 7.00 | 18.00 | 24.66 | 9.14 | 1.09 | 1.01 | 40.92
V5-B | S | Cubiertas | 77 | 62.34 | 12.00 | 31.00 | 40.26 | 7.09 | 7.03 | 8.84 | 35.68
V5-B | S | Recomienda | 40 | 60.00 | 7.00 | 14.00 | 35.00 | 7.25 | 16.11 | 19.68 | 29.02
V5-B | S | No recomienda | 37 | 64.86 | 5.00 | 17.00 | 45.95 | 6.92 | -2.79 | -2.86 | 42.86
V10-C | D | Cubiertas | 72 | 27.78 | 7.00 | 18.00 | 25.00 | 9.06 | 1.24 | 1.17 | 41.17
V10-C | D | Recomienda | 0 | — | 0.00 | 0.00 | — | — | — | — | —
V10-C | D | No recomienda | 72 | 27.78 | 7.00 | 18.00 | 25.00 | 9.06 | 1.24 | 1.17 | 41.17
V10-C | S | Cubiertas | 75 | 61.33 | 11.00 | 29.00 | 38.67 | 7.24 | 7.15 | 9.01 | 36.61
V10-C | S | Recomienda | 39 | 58.97 | 6.00 | 13.00 | 33.33 | 7.41 | 16.45 | 20.10 | 29.77
V10-C | S | No recomienda | 36 | 63.89 | 5.00 | 16.00 | 44.44 | 7.06 | -2.92 | -3.00 | 44.03

Las últimas tres columnas son USD medios por caso. Las dos primeras comparan el neto del instante original con la media y mediana de esperar de 1 a 15 minutos. La última es la distancia retrospectiva al mejor neto de los 16, que nunca se suma al resultado. El rango 1 es el mejor. Desempates por mejor puesto compartido. Máximo y top4 son cantidades.

[Diagnóstico](V13/prediccion.csv) · [Minutos](V13/momentos.csv) · [Rejillas por operación](V13/rejillas.csv) · [Variables](V13/variables.csv) · [Distribuciones](V13/distribuciones.csv) · [Cinta](V13/cinta.csv)

### Riesgo, años e incertidumbre

year | V5-B | F-ABCD | delta_F | V10-C | T-ABCD | delta_T
--- | --- | --- | --- | --- | --- | ---
2022 | 754 | 754 | 0 | 754 | 754 | 0
2023 | 1971 | 1971 | 0 | 1971 | 1971 | 0
2024 | 1818 | 1818 | 0 | 1904 | 1904 | 0
2025 | -151 | -151 | 0 | -137 | -137 | 0
2026 | 494 | 147 | -347 | 494 | 147 | -347

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres | meses_gana | meses_pierde
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-ABCD vs Cash | neto | 4539.00 | -2096.99 | 11174.99 | 3300.00 | 1948.00 | 23.00 | 22.00
F-ABCD vs Cash | estres | 3607.50 | -2743.93 | 9958.93 | 2414.00 | 1129.50 | 22.00 | 23.00
F-ABCD vs V5-B | neto | -347.00 | -1318.67 | 624.67 | -427.00 | -585.00 | 1.00 | 3.00
F-ABCD vs V5-B | estres | -297.00 | -1214.82 | 620.82 | -380.00 | -545.00 | 1.00 | 3.00
F-ABCD vs V10-C | neto | -447.00 | -1452.69 | 558.69 | -527.00 | -685.00 | 1.00 | 5.00
F-ABCD vs V10-C | estres | -408.00 | -1368.19 | 552.19 | -491.00 | -656.00 | 1.00 | 5.00
T-ABCD vs Cash | neto | 4639.00 | -2007.14 | 11285.14 | 3400.00 | 2048.00 | 23.00 | 21.00
T-ABCD vs Cash | estres | 3718.50 | -2641.76 | 10078.76 | 2525.00 | 1240.50 | 22.00 | 22.00
T-ABCD vs V5-B | neto | -247.00 | -1266.39 | 772.39 | -333.00 | -492.00 | 3.00 | 3.00
T-ABCD vs V5-B | estres | -186.00 | -1159.73 | 787.73 | -277.00 | -442.50 | 3.00 | 3.00
T-ABCD vs V10-C | neto | -347.00 | -1318.67 | 624.67 | -427.00 | -585.00 | 1.00 | 3.00
T-ABCD vs V10-C | estres | -297.00 | -1214.82 | 620.82 | -380.00 | -545.00 | 1.00 | 3.00

contraste | metrica | cambio | inf95 | sup95 | sinDia
--- | --- | --- | --- | --- | ---
V5-B efecto A | neto | 1090.88 | -426.59 | 2608.34 | 781.12
V5-B efecto A | estres | 908.38 | -532.73 | 2349.48 | 610.00
V5-B efecto B | neto | -638.62 | -2022.80 | 745.55 | -703.38
V5-B efecto B | estres | -495.38 | -1818.46 | 827.71 | -557.69
V5-B efecto C | neto | 1417.12 | -1341.89 | 4176.14 | 797.62
V5-B efecto C | estres | 1112.38 | -1527.20 | 3751.95 | 515.62
V5-B efecto D | neto | -1037.62 | -2486.62 | 411.37 | -1084.88
V5-B efecto D | estres | -877.00 | -2257.11 | 503.11 | -933.50
V10-C efecto A | neto | 1110.62 | -410.29 | 2631.54 | 800.88
V10-C efecto A | estres | 928.62 | -515.59 | 2372.84 | 630.25
V10-C efecto B | neto | -661.88 | -2050.65 | 726.90 | -726.62
V10-C efecto B | estres | -520.62 | -1847.84 | 806.59 | -582.94
V10-C efecto C | neto | 1472.38 | -1294.84 | 4239.59 | 852.88
V10-C efecto C | estres | 1175.38 | -1471.07 | 3821.82 | 578.62
V10-C efecto D | neto | -1060.88 | -2513.19 | 391.44 | -1108.12
V10-C efecto D | estres | -902.25 | -2285.14 | 480.64 | -958.75

Cada efecto marginal compara ocho pares de carteras en los que cambia solo una regla. Las columnas sinDia y sinTres de los contrastes eliminan los mejores días del diferencial. Multiplicidad ajustada dentro de este periodo para 320 contrastes, valor crítico 3.300. Superan la exigencia económica 0 de 30 variantes en este periodo. [Intervalos](V13/intervalos.csv) · [Criterios](V13/puerta.csv) · [Meses](V13/mensual.csv) · [Años](V13/anual.csv)

### Las 32 carteras

modelo | ops | win | neto | vsV5 | vsV10 | peor | DD | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 103 | 44.66 | 4886.00 | 0.00 | -100.00 | -202.00 | 3.70 | 3904.50 | 3647.00 | 2295.00
F-A | 95 | 47.37 | 5021.00 | 135.00 | 35.00 | -202.00 | 3.70 | 4072.00 | 3782.00 | 2430.00
F-B | 33 | 60.61 | 2114.00 | -2772.00 | -2872.00 | -202.00 | 2.00 | 1801.00 | 1551.00 | 790.00
F-AB | 95 | 47.37 | 5021.00 | 135.00 | 35.00 | -202.00 | 3.70 | 4072.00 | 3782.00 | 2430.00
F-C | 94 | 44.68 | 4517.00 | -369.00 | -469.00 | -202.00 | 3.70 | 3589.00 | 3278.00 | 1926.00
F-AC | 102 | 45.10 | 4965.00 | 79.00 | -21.00 | -202.00 | 3.70 | 3987.00 | 3726.00 | 2374.00
F-BC | 95 | 45.26 | 4539.00 | -347.00 | -447.00 | -202.00 | 3.70 | 3607.50 | 3300.00 | 1948.00
F-ABC | 102 | 45.10 | 4965.00 | 79.00 | -21.00 | -202.00 | 3.70 | 3987.00 | 3726.00 | 2374.00
F-D | 26 | 50.00 | 599.00 | -4287.00 | -4387.00 | -202.00 | 3.82 | 356.00 | 36.00 | -270.00
F-AD | 96 | 46.88 | 4962.00 | 76.00 | -24.00 | -202.00 | 3.70 | 4009.00 | 3723.00 | 2371.00
F-BD | 42 | 54.76 | 1803.00 | -3083.00 | -3183.00 | -202.00 | 2.77 | 1424.00 | 1240.00 | 479.00
F-ABD | 42 | 54.76 | 1803.00 | -3083.00 | -3183.00 | -202.00 | 2.77 | 1424.00 | 1240.00 | 479.00
F-CD | 94 | 44.68 | 4517.00 | -369.00 | -469.00 | -202.00 | 3.70 | 3589.00 | 3278.00 | 1926.00
F-ACD | 102 | 45.10 | 4965.00 | 79.00 | -21.00 | -202.00 | 3.70 | 3987.00 | 3726.00 | 2374.00
F-BCD | 95 | 45.26 | 4539.00 | -347.00 | -447.00 | -202.00 | 3.70 | 3607.50 | 3300.00 | 1948.00
F-ABCD | 95 | 45.26 | 4539.00 | -347.00 | -447.00 | -202.00 | 3.70 | 3607.50 | 3300.00 | 1948.00
V10-C | 101 | 45.54 | 4986.00 | 100.00 | 0.00 | -202.00 | 3.70 | 4015.50 | 3747.00 | 2395.00
T-A | 94 | 47.87 | 5107.00 | 221.00 | 121.00 | -202.00 | 3.70 | 4163.00 | 3868.00 | 2516.00
T-B | 33 | 60.61 | 2114.00 | -2772.00 | -2872.00 | -202.00 | 2.00 | 1801.00 | 1551.00 | 790.00
T-AB | 94 | 47.87 | 5107.00 | 221.00 | 121.00 | -202.00 | 3.70 | 4163.00 | 3868.00 | 2516.00
T-C | 92 | 45.65 | 4617.00 | -269.00 | -369.00 | -202.00 | 3.70 | 3700.00 | 3378.00 | 2026.00
T-AC | 100 | 46.00 | 5065.00 | 179.00 | 79.00 | -202.00 | 3.70 | 4098.00 | 3826.00 | 2474.00
T-BC | 93 | 46.24 | 4639.00 | -247.00 | -347.00 | -202.00 | 3.70 | 3718.50 | 3400.00 | 2048.00
T-ABC | 100 | 46.00 | 5065.00 | 179.00 | 79.00 | -202.00 | 3.70 | 4098.00 | 3826.00 | 2474.00
T-D | 26 | 50.00 | 599.00 | -4287.00 | -4387.00 | -202.00 | 3.82 | 356.00 | 36.00 | -270.00
T-AD | 95 | 47.37 | 5048.00 | 162.00 | 62.00 | -202.00 | 3.70 | 4100.00 | 3809.00 | 2457.00
T-BD | 42 | 54.76 | 1803.00 | -3083.00 | -3183.00 | -202.00 | 2.77 | 1424.00 | 1240.00 | 479.00
T-ABD | 42 | 54.76 | 1803.00 | -3083.00 | -3183.00 | -202.00 | 2.77 | 1424.00 | 1240.00 | 479.00
T-CD | 92 | 45.65 | 4617.00 | -269.00 | -369.00 | -202.00 | 3.70 | 3700.00 | 3378.00 | 2026.00
T-ACD | 100 | 46.00 | 5065.00 | 179.00 | 79.00 | -202.00 | 3.70 | 4098.00 | 3826.00 | 2474.00
T-BCD | 93 | 46.24 | 4639.00 | -247.00 | -347.00 | -202.00 | 3.70 | 3718.50 | 3400.00 | 2048.00
T-ABCD | 93 | 46.24 | 4639.00 | -247.00 | -347.00 | -202.00 | 3.70 | 3718.50 | 3400.00 | 2048.00

En esta tabla se retiran los mejores días de cada cuenta. Las bases se solapan. No se suman. Se ejecutaron 3730 observaciones con firma de predicciones p3095415327571433. El entrenamiento recibió 2632 entradas simulables del conjunto amplio incluido el de rechazadas y 2631 cierres puntuales. Hubo 2505 rejillas de entrada y 2624 de salida completas sobre ese conjunto. 0 demoras de salida en la cartera base. [Cobertura amplia](V13/embudo.csv)

- Algoritmo SHA256 `7ebb87facb53146ac01013aefc785ce52d54231a23c3b23f9c6d86e04eb8670f`
- Exportación SHA256 `f98df661f714fe4aadc798b5bddadd58bde4eb0c0848b809652b0431f4bdc6d9`
