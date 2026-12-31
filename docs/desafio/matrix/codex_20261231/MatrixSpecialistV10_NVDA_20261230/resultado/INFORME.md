# NVDA · Matrix Specialist V10

30 de diciembre de 2026 · Backtest de opciones sobre NVDA · Enero de 2022 a 28 de diciembre de 2026 · USD por cartera de 10.000. Efectivo sin remuneración, neto cero.

**Decisión del estudio.** Se mantiene V5-B como referencia. Los cuatro filtros juntos dejaron 1.149 USD en la selección original y 3.192 USD al ampliar el universo, frente a 4.886 USD de V5-B. V10 amplia gana 602 USD frente a V9-ABCD y 168 frente a V8, pero pierde 280 frente a V9-AB. El mayor neto entre las variantes amplias fue 4.630 USD con A+C+D. Seleccionarla a posteriori exageraría la evidencia.

**El problema de filtrar ganadoras.** En la selección original se evitaron 2.108 USD de pérdidas y se descartaron 5.845 USD de ganancias. D excluyó por sí solo el strangle del 23 de febrero de 2024 que ganó 1.239 USD. B descartó el put del 19 de abril de 2024 que ganó 778 USD. B y D sí evitaron el put 380 del 25 de mayo de 2023 que perdió 570 USD en el universo amplio. C le asignó apenas un 6,00 % de probabilidad de perder media inversión. Ese episodio era conocido antes de la prueba y V5-B ya lo excluía.

**Qué pasó al ampliar.** Las 227 operaciones adicionales sin filtros perdieron 2.949 USD. V10 conservó 66, con 2.043 USD. De ellas, 20 sin cobertura completa aportaron 2.450 USD y las 46 con todos los filtros disponibles perdieron 407 USD, o 690 USD con costes dobles. Es una comparación descriptiva de periodos y casos diferentes. No demuestra que carecer de historia sea una ventaja.

**Predicción.** La firma de las 3.730 predicciones coincide con V9, con el mismo 51,80 % de acierto direccional y error de magnitud de 37,769 puntos básicos según el informe archivado. C mejora el Brier de cola en las 288 observaciones cubiertas del universo amplio, con una diferencia de −0,02036 e intervalo simultáneo de −0,03457 a −0,00615. Aun así, estima en promedio 10,60 % de riesgo cuando la frecuencia observada es 21,88 %. Con el umbral fijado detecta 4 de 63 pérdidas de al menos media inversión. B y D carecen de una mejora concluyente de error monetario.

**El único incremento en V5-B.** C y A+C son idénticas en esa base. Eliminaron dos operaciones, una call del 5 de enero de 2024 de −86 USD y un strangle del 26 de diciembre de 2025 de −14 USD. Este último perdió menos de media inversión. Resultado de 4.986 USD. El incremento de 100 USD tiene un intervalo ajustado aproximado de −193 a +393 USD. Se conserva C para registrar riesgo y contrastarlo en fechas nuevas antes de decidir si se usa como veto.


## Comparación principal

modelo | ops | neto | vsV5 | vsV9 | peor | DD | win | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Amplio | 330 | 1937.00 | -2949.00 | -653.00 | -570.00 | 16.21 | 36.67 | -791.50 | 871.00 | -542.00
U-ABCD | 99 | 3192.00 | -1694.00 | 602.00 | -282.00 | 7.78 | 47.47 | 2348.00 | 2629.00 | 1508.00
V5-B | 103 | 4886.00 | 0.00 | 2296.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 3647.00 | 2295.00
F-ABCD | 33 | 1149.00 | -3737.00 | -1441.00 | -202.00 | 2.32 | 48.48 | 861.50 | 586.00 | 63.00
V9-AB | 77 | 3472.00 | -1414.00 | 882.00 | -570.00 | 10.12 | 54.55 | 2565.50 | 2233.00 | 892.00
V9-ABCD | 103 | 2590.00 | -2296.00 | 0.00 | -570.00 | 16.29 | 41.75 | 1441.00 | 1351.00 | 10.00
V8 | 108 | 3024.00 | -1862.00 | 434.00 | -219.00 | 6.87 | 41.67 | 1949.00 | 1785.00 | 648.00

F aplica los vetos a V5-B. U los aplica a las oportunidades de V5-B y del modelo de magnitud media, sin duplicar. Un solo veto excluye la operación. Si un filtro carece de historia, deja pasar la decisión previa. DD es el drawdown porcentual entre cierres, win el porcentaje de operaciones con neto positivo, vsV9 el cambio frente a V9-ABCD. Las columnas finales excluyen el mejor día y los tres mejores días de cada cartera. El estrés duplica comisión y distancia al precio medio sobre las mismas operaciones.

[Gráfico interactivo](NVDA_V10.html) · [Comparación](comparacion.csv) · [Operaciones](operaciones.csv) · [Meses](mensual.csv) · [Años](anual.csv) · [Tipos](tipos.csv)

## Debate y dictamen

**Fallo definitivo V10. Rechazar adopción de ABCD en ambos universos.**

- **Amplio.** ABCD gana 3.192 USD frente a 1.937 del control, pero queda 1.694 por debajo de V5-B. Drawdown del 7,78 % frente al 3,70 %. Con los cuatro modelos disponibles apenas gana 52 USD y pierde 349,50 bajo estrés.
- **Original.** ABCD conserva 33 operaciones, gana 1.149 USD y sacrifica 3.737 frente a V5-B. Reduce el drawdown al 2,32 %.

**Diagnósticos.** A apenas discrimina. B empeora el error monetario. C demuestra mejora estadística del Brier de cola únicamente en el universo amplio, pero detecta solo cuatro de 63 pérdidas extremas cubiertas. D mejora el resultado amplio, sin acreditar superioridad predictiva ajustada, y perjudica al original.

**Recomendación del juez.** conservar V5-B como referencia y C como indicador experimental de riesgo. Ninguna política acredita ventaja económica ajustada. Evitar optimizar umbrales retrospectivamente.


[Debate previo](../COMITE.md) · [Protocolo congelado](../PROTOCOLO.md) · [Revisión de implementación](../REVISION.md) · [Fuentes y límites](../FUENTES.md)

## Qué gana y qué pierde cada veto

A exige crecimiento logarítmico esperado positivo. B descarta si el modelo directo de la prima de salida estima neto negativo. C descarta si la probabilidad estimada de perder al menos la mitad del desembolso alcanza 25 %. D descarta si los 30 vecinos históricos de la misma estructura tuvieron neto medio negativo.

modelo | ops | rechaza | ganadoras | perdedoras | sacrifica | evita | delta | delta_x2 | colas
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Amplio | 330 | 0 | 0 | 0 | 0.00 | -0.00 | -0.00 | -0.00 | 0
U-A | 324 | 6 | 1 | 5 | 85.00 | 297.00 | 212.00 | 273.00 | 1
U-B | 183 | 147 | 51 | 96 | 5587.00 | 6245.00 | 658.00 | 1854.50 | 38
U-C | 319 | 11 | 1 | 10 | 41.00 | 702.00 | 661.00 | 730.50 | 4
U-D | 169 | 161 | 49 | 112 | 4324.00 | 6454.00 | 2130.00 | 3512.50 | 32
U-ABCD | 99 | 231 | 74 | 157 | 7912.00 | 9167.00 | 1255.00 | 3139.50 | 49
V5-B | 103 | 0 | 0 | 0 | 0.00 | -0.00 | -0.00 | -0.00 | 0
F-A | 103 | 0 | 0 | 0 | 0.00 | -0.00 | -0.00 | -0.00 | 0
F-B | 56 | 47 | 22 | 25 | 4113.00 | 1403.00 | -2710.00 | -2244.00 | 6
F-C | 101 | 2 | 0 | 2 | 0.00 | 100.00 | 100.00 | 111.00 | 1
F-D | 57 | 46 | 19 | 27 | 3226.00 | 1516.00 | -1710.00 | -1224.50 | 5
F-ABCD | 33 | 70 | 30 | 40 | 5845.00 | 2108.00 | -3737.00 | -3043.00 | 10

Ganadoras y perdedoras cuentan operaciones excluidas. El cambio neto es pérdida evitada menos ganancia sacrificada. Las operaciones en cero aportan cero. [Atribución completa](atribucion.csv)

### Cobertura y aprendizaje

base | factor | cubiertos | vetados | pnl_vetado | pnl_aceptado | pnl_sin_cobertura | cola_real | detecta | precision | sensibilidad
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Amplio | A | 330 | 6 | -212.00 | 2149.00 | 0.00 | 66 | 1 | 16.67 | 1.52
Amplio | B | 319 | 147 | -658.00 | 472.00 | 2123.00 | 64 | 38 | 25.85 | 59.38
Amplio | C | 288 | 11 | -661.00 | -403.00 | 3001.00 | 63 | 4 | 36.36 | 6.35
Amplio | D | 308 | 161 | -2130.00 | 1200.00 | 2867.00 | 64 | 32 | 19.88 | 50.00
V5-B | A | 103 | 0 | 0.00 | 4886.00 | 0.00 | 18 | 0 | — | 0.00
V5-B | B | 100 | 47 | 2710.00 | 2261.00 | -85.00 | 17 | 6 | 12.77 | 35.29
V5-B | C | 85 | 2 | -100.00 | 4274.00 | 712.00 | 16 | 1 | 50.00 | 6.25
V5-B | D | 94 | 46 | 1710.00 | 2473.00 | 703.00 | 17 | 5 | 10.87 | 29.41

Precisión es el porcentaje de vetos que efectivamente habrían perdido al menos media inversión. Sensibilidad es la proporción de esas pérdidas detectadas. Solo se usan casos cubiertos. [Cobertura](cobertura.csv) · [Entrenamiento trimestral](entrenamiento.csv)

modelo | grupo | ops | neto | estres | peor | ganadoras
--- | --- | --- | --- | --- | --- | ---
Amplio | Originales | 103 | 4886.00 | 3904.50 | -202.00 | 46
Amplio | Adicionales | 227 | -2949.00 | -4696.00 | -570.00 | 75
Amplio | Cuatro disponibles | 288 | -1064.00 | -3271.50 | -570.00 | 98
Amplio | Desde 2023 | 275 | -683.00 | -2786.00 | -570.00 | 94
U-ABCD | Originales | 33 | 1149.00 | 861.50 | -202.00 | 16
U-ABCD | Adicionales | 66 | 2043.00 | 1486.50 | -282.00 | 31
U-ABCD | Cuatro disponibles | 64 | 52.00 | -349.50 | -282.00 | 26
U-ABCD | Desde 2023 | 59 | 268.00 | -90.00 | -282.00 | 25
V5-B | Originales | 103 | 4886.00 | 3904.50 | -202.00 | 46
V5-B | Adicionales | 0 | 0.00 | 0.00 | — | 0
V5-B | Cuatro disponibles | 85 | 4174.00 | 3400.00 | -189.00 | 36
V5-B | Desde 2023 | 78 | 4132.00 | 3420.50 | -189.00 | 32
F-ABCD | Originales | 33 | 1149.00 | 861.50 | -202.00 | 16
F-ABCD | Adicionales | 0 | 0.00 | 0.00 | — | 0
F-ABCD | Cuatro disponibles | 18 | 459.00 | 340.50 | -107.00 | 8
F-ABCD | Desde 2023 | 16 | 376.00 | 280.00 | -107.00 | 7

Los grupos se solapan salvo originales y adicionales. [Subgrupos](subgrupos.csv)

### Cruce de origen y disponibilidad para U-ABCD

V5 | completa | ops | neto | estres
--- | --- | --- | --- | ---
0 | False | 20 | 2450.00 | 2176.50
0 | True | 46 | -407.00 | -690.00
1 | False | 15 | 690.00 | 521.00
1 | True | 18 | 459.00 | 340.50

V5 igual a uno identifica las entradas de V5-B. [Desglose](origen_cobertura.csv)

## Capacidad predictiva

La predicción del movimiento permanece fija. Se evalúan la economía de la opción y la clasificación del riesgo. MAE es error absoluto medio en USD frente a la valoración original. Brier mide error cuadrático de probabilidad, con la frecuencia del entrenamiento de C como referencia de cola. Para A se reporta Brier de ganancia sin referencia adicional. Importes menores son mejores. Se excluyen cierres fuera de los 60 minutos y se compara con los mismos casos.

base | factor | metrica | n | error | control | cambio
--- | --- | --- | --- | --- | --- | ---
Amplio | A | Brier signo | 330 | 0.23489 | — | —
Amplio | B | MAE neto | 319 | 85.49288 | 82.26135 | 3.23154
Amplio | C | Brier cola | 288 | 0.17530 | 0.19566 | -0.02036
Amplio | D | MAE neto | 308 | 76.06104 | 80.74938 | -4.68834
V5-B | A | Brier signo | 103 | 0.25170 | — | —
V5-B | B | MAE neto | 100 | 123.49050 | 110.16090 | 13.32960
V5-B | C | Brier cola | 85 | 0.15235 | 0.16816 | -0.01581
V5-B | D | MAE neto | 94 | 107.45532 | 108.43415 | -0.97883

contraste | metrica | cambio | inf95 | sup95
--- | --- | --- | --- | ---
Amplio B | MAE neto | 3.23154 | -8.08742 | 14.55050
Amplio C | Brier cola | -0.02036 | -0.03457 | -0.00615
Amplio D | MAE neto | -4.68834 | -10.49723 | 1.12054
V5-B B | MAE neto | 13.32960 | -9.77208 | 36.43128
V5-B C | Brier cola | -0.01581 | -0.04069 | 0.00906
V5-B D | MAE neto | -0.97883 | -12.40543 | 10.44777

base | n | p_est | p_real | g_est | g_real | l_est | l_real | EV | neto | penalizacion
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Amplio | 330 | 43.83 | 36.67 | 111.08 | 123.05 | -59.08 | -61.97 | 15.49 | 5.87 | 1.04
V5-B | 103 | 46.81 | 44.66 | 127.67 | 175.02 | -69.02 | -55.53 | 23.05 | 47.44 | 1.39

p representa acierto en porcentaje, g y l las ganancias y pérdidas medias condicionadas. EV y neto son medias por operación. La penalización es la diferencia entre EV y valor logarítmico en USD. [Errores](prediccion.csv) · [Asimetría](asimetria.csv)

### Dónde difieren previsión y resultado

modelo | fase | n | previsto | cambio_entrada | error_salida | neto | positivo | cola
--- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | Total | 103 | 2374.23 | -215.00 | 2726.77 | 4886.00 | 46 | 18
V5-B | Sin los cuatro | 18 | 413.98 | 148.00 | 150.02 | 712.00 | 10 | 2
V5-B | Cuatro disponibles | 85 | 1960.25 | -363.00 | 2576.75 | 4174.00 | 36 | 16
F-ABCD | Total | 33 | 826.82 | 100.00 | 222.18 | 1149.00 | 16 | 8
F-ABCD | Sin los cuatro | 15 | 393.65 | 163.00 | 133.35 | 690.00 | 8 | 2
F-ABCD | Cuatro disponibles | 18 | 433.17 | -63.00 | 88.83 | 459.00 | 8 | 6
Amplio | Total | 330 | 5113.13 | -312.00 | -2864.13 | 1937.00 | 121 | 66
Amplio | Sin los cuatro | 42 | 758.24 | 113.00 | 2129.76 | 3001.00 | 23 | 3
Amplio | Cuatro disponibles | 288 | 4354.89 | -425.00 | -4993.89 | -1064.00 | 98 | 63
U-ABCD | Total | 99 | 1739.09 | -50.00 | 1502.91 | 3192.00 | 47 | 17
U-ABCD | Sin los cuatro | 35 | 728.49 | 132.00 | 2279.51 | 3140.00 | 21 | 3
U-ABCD | Cuatro disponibles | 64 | 1010.60 | -182.00 | -776.60 | 52.00 | 26 | 14

El neto es la suma de la valoración previa de V5, el efecto del cambio del ask entre la señal y el minuto de entrada y la diferencia entre el bid realizado y el implícito en esa valoración. Esta última incluye evolución del subyacente y de la volatilidad, error del modelo y horquilla de salida. El ajuste contable no identifica por separado sus causas. La fase sin los cuatro comprende cualquier operación con al menos un filtro sin datos. [Descomposición](descomposicion.csv) · [Pérdidas de al menos media inversión](perdidas_mitad.csv)

## Incertidumbre y decisión

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres | meses_gana | meses_pierde
--- | --- | --- | --- | --- | --- | --- | --- | ---
U-ABCD vs Amplio | neto | 1255.00 | -5684.49 | 8194.49 | 685.00 | 81.00 | 38.00 | 15.00
U-ABCD vs Amplio | estres | 3139.50 | -3696.32 | 9975.32 | 2556.00 | 1909.50 | 39.00 | 14.00
U-ABCD vs V5-B | neto | -1694.00 | -10859.93 | 7471.93 | -2257.00 | -3258.00 | 25.00 | 27.00
U-ABCD vs V5-B | estres | -1556.50 | -10372.34 | 7259.34 | -2105.00 | -3054.50 | 25.00 | 27.00
U-ABCD vs V9-ABCD | neto | 602.00 | -5533.81 | 6737.81 | 32.00 | -661.00 | 23.00 | 17.00
U-ABCD vs V9-ABCD | estres | 907.00 | -5022.40 | 6836.40 | 323.50 | -381.00 | 24.00 | 16.00
V5-B vs Cash | neto | 4886.00 | -1991.84 | 11763.84 | 3647.00 | 2295.00 | 24.00 | 22.00
V5-B vs Cash | estres | 3904.50 | -2671.31 | 10480.31 | 2711.00 | 1426.50 | 23.00 | 23.00
F-ABCD vs V5-B | neto | -3737.00 | -9824.10 | 2350.10 | -3926.00 | -4142.00 | 19.00 | 19.00
F-ABCD vs V5-B | estres | -3043.00 | -8863.20 | 2777.20 | -3269.00 | -3495.50 | 19.00 | 19.00
F-ABCD vs V9-ABCD | neto | -1441.00 | -9658.36 | 6776.36 | -2011.00 | -2618.00 | 26.00 | 17.00
F-ABCD vs V9-ABCD | estres | -579.50 | -8542.65 | 7383.65 | -1163.00 | -1818.00 | 27.00 | 15.00

Los días excluidos aquí son los mejores del diferencial. Cada efecto de filtro promedia los ocho pares de carteras que solo difieren en ese filtro.

contraste | metrica | cambio | inf95 | sup95 | sinDia
--- | --- | --- | --- | --- | ---
Amplio efecto A | neto | 125.50 | -331.15 | 582.15 | 46.50
Amplio efecto A | estres | 172.50 | -331.35 | 676.35 | 85.00
Amplio efecto B | neto | -393.00 | -4799.40 | 4013.40 | -678.00
Amplio efecto B | estres | 412.00 | -3851.94 | 4675.94 | 120.25
Amplio efecto C | neto | 475.00 | -689.86 | 1639.86 | 150.00
Amplio efecto C | estres | 525.00 | -727.36 | 1777.36 | 174.00
Amplio efecto D | neto | 1044.50 | -3695.85 | 5784.85 | 759.50
Amplio efecto D | estres | 2025.50 | -2601.89 | 6652.89 | 1733.75
V5-B efecto A | neto | 0.00 | 0.00 | 0.00 | 0.00
V5-B efecto A | estres | 0.00 | 0.00 | 0.00 | 0.00
V5-B efecto B | neto | -2411.50 | -6295.14 | 1472.14 | -2514.50
V5-B efecto B | estres | -2076.75 | -5736.42 | 1582.92 | -2189.75
V5-B efecto C | neto | 50.00 | -96.70 | 196.70 | 7.00
V5-B efecto C | estres | 55.50 | -101.24 | 212.24 | 10.00
V5-B efecto D | neto | -1375.50 | -5799.46 | 3048.46 | -1470.50
V5-B efecto D | estres | -1021.75 | -5300.31 | 3256.81 | -1134.75

50.000 remuestreos de meses completos como bloques con diciembre de 2026 parcial, 60 posiciones por muestra. Misma selección en cada contraste. Intervalos simultáneos aproximados al 95 % sobre 408 contrastes, valor crítico 3.389. No corrigen la búsqueda entre versiones previas ni preservan dependencia entre meses sucesivos. Se exigen mejora bajo estrés con límite inferior positivo, persistencia sin mejor día y riesgo no agravado frente a base propia y V5-B. Pasan 0 de 30 variantes. Ningún resultado retrospectivo demuestra rentabilidad futura.

[Puerta económica](puerta.csv) · [Intervalos](intervalos.csv) · [Diferencias](diferencias.csv)

## Todas las carteras

modelo | ops | neto | vsV5 | vsV9 | peor | DD | win | estres | retrasos
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Amplio | 330 | 1937.00 | -2949.00 | -653.00 | -570.00 | 16.21 | 36.67 | -791.50 | 0
U-A | 324 | 2149.00 | -2737.00 | -441.00 | -570.00 | 15.62 | 37.04 | -518.50 | 0
U-B | 183 | 2595.00 | -2291.00 | 5.00 | -325.00 | 12.91 | 38.25 | 1063.00 | 0
U-AB | 177 | 2807.00 | -2079.00 | 217.00 | -325.00 | 11.88 | 38.98 | 1336.00 | 0
U-C | 319 | 2598.00 | -2288.00 | 8.00 | -570.00 | 16.21 | 37.62 | -61.00 | 0
U-AC | 313 | 2810.00 | -2076.00 | 220.00 | -570.00 | 15.62 | 38.02 | 212.00 | 0
U-BC | 178 | 3015.00 | -1871.00 | 425.00 | -282.00 | 12.91 | 38.76 | 1527.50 | 0
U-ABC | 172 | 3227.00 | -1659.00 | 637.00 | -282.00 | 11.88 | 39.53 | 1800.50 | 0
U-D | 169 | 4067.00 | -819.00 | 1477.00 | -325.00 | 5.97 | 42.60 | 2721.00 | 0
U-AD | 166 | 4106.00 | -780.00 | 1516.00 | -325.00 | 5.38 | 42.77 | 2793.00 | 0
U-BD | 105 | 2858.00 | -2028.00 | 268.00 | -325.00 | 11.12 | 46.67 | 1947.50 | 0
U-ABD | 102 | 2897.00 | -1989.00 | 307.00 | -325.00 | 10.20 | 47.06 | 2019.50 | 0
U-CD | 162 | 4591.00 | -295.00 | 2001.00 | -282.00 | 5.97 | 43.83 | 3297.50 | 0
U-ACD | 159 | 4630.00 | -256.00 | 2040.00 | -282.00 | 5.38 | 44.03 | 3369.50 | 0
U-BCD | 102 | 3153.00 | -1733.00 | 563.00 | -282.00 | 8.70 | 47.06 | 2276.00 | 0
U-ABCD | 99 | 3192.00 | -1694.00 | 602.00 | -282.00 | 7.78 | 47.47 | 2348.00 | 0
V5-B | 103 | 4886.00 | 0.00 | 2296.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 0
F-A | 103 | 4886.00 | 0.00 | 2296.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 0
F-B | 56 | 2176.00 | -2710.00 | -414.00 | -202.00 | 4.11 | 42.86 | 1660.50 | 0
F-AB | 56 | 2176.00 | -2710.00 | -414.00 | -202.00 | 4.11 | 42.86 | 1660.50 | 0
F-C | 101 | 4986.00 | 100.00 | 2396.00 | -202.00 | 3.70 | 45.54 | 4015.50 | 0
F-AC | 101 | 4986.00 | 100.00 | 2396.00 | -202.00 | 3.70 | 45.54 | 4015.50 | 0
F-BC | 55 | 2190.00 | -2696.00 | -400.00 | -202.00 | 4.11 | 43.64 | 1680.50 | 0
F-ABC | 55 | 2190.00 | -2696.00 | -400.00 | -202.00 | 4.11 | 43.64 | 1680.50 | 0
F-D | 57 | 3176.00 | -1710.00 | 586.00 | -202.00 | 2.69 | 47.37 | 2680.00 | 0
F-AD | 57 | 3176.00 | -1710.00 | 586.00 | -202.00 | 2.69 | 47.37 | 2680.00 | 0
F-BD | 33 | 1149.00 | -3737.00 | -1441.00 | -202.00 | 2.32 | 48.48 | 861.50 | 0
F-ABD | 33 | 1149.00 | -3737.00 | -1441.00 | -202.00 | 2.32 | 48.48 | 861.50 | 0
F-CD | 56 | 3262.00 | -1624.00 | 672.00 | -202.00 | 2.69 | 48.21 | 2771.00 | 0
F-ACD | 56 | 3262.00 | -1624.00 | 672.00 | -202.00 | 2.69 | 48.21 | 2771.00 | 0
F-BCD | 33 | 1149.00 | -3737.00 | -1441.00 | -202.00 | 2.32 | 48.48 | 861.50 | 0
F-ABCD | 33 | 1149.00 | -3737.00 | -1441.00 | -202.00 | 2.32 | 48.48 | 861.50 | 0
V9-AB | 77 | 3472.00 | -1414.00 | 882.00 | -570.00 | 10.12 | 54.55 | 2565.50 | 0
V9-ABCD | 103 | 2590.00 | -2296.00 | 0.00 | -570.00 | 16.29 | 41.75 | 1441.00 | 0
V8 | 108 | 3024.00 | -1862.00 | 434.00 | -219.00 | 6.87 | 41.67 | 1949.00 | 0

## Ejecución y trazabilidad

[QuantConnect V10](https://www.quantconnect.com/project/41937780/4bafe77881baba6590236f8f39da0e37) · [Control V9](https://www.quantconnect.com/project/41936719/003add560b61b19c7e44454793cd5c38)

LEAN calcula las 32 cuentas en paralelo mediante contabilidad interna. La estadística nativa registra cero órdenes. Se simula una posición simultánea, un contrato por pata, compra al ask un minuto después de la señal y salida al bid a los 60 minutos desde la señal o primera punta admisible posterior. Máximo de 1.000 USD con comisión al comprar. Comisión de 1 USD por contrato y lado. No se verifica prioridad de ejecución ni impacto real. Las referencias V9 se cotejan con su cinta original y V8 procede del archivo de V9.

De 3730 observaciones, 331 candidatas llegaron a la unión, 1 no entraron y 330 quedaron ejecutadas en la simulación amplia. 0 cierres demorados. Se verifican caja, ausencia de solapamiento, desembolso, cierre y correspondencia operación a operación. [Embudo](embudo.csv) · [Omisiones](no_ejecutadas.csv) · [Cinta](cinta.csv) · [Conciliación](conciliacion.csv)

- Protocolo SHA256 `8e27d6654d0cf0c156c1001d605367e244a2c431311a6d1bbbbe166a62f22aaa`
- Algoritmo SHA256 `d95cc803b495f1f22e37fa17dde620a6fc3eb39cdc36bb9dbfed548799dcdb5f`
- Datos SHA256 `79cab4bf8bfcd281094fa8d84e09ee19e62d6e4769661306824ef08dbf08d2e7`
- Firma de predicciones compartida con V9 `p3095415327571433`

Para reconstruir localmente con el archivo hermano de V9 disponible, ejecutar desde la carpeta de V10 `python -B -X utf8 informe.py V10`, `python -B grafico.py`, `node verificar.js` y `python -B verificar.py`. La reconstrucción no lanza otro backtest.
