## 2019–2021

[Gráfico interactivo](ANT/NVDA_V13.html) · [QC](https://www.quantconnect.com/project/41948263/17ea487d39125eb991da1f70e3d235c5) · [Comparación](ANT/comparacion.csv) · [Operaciones](ANT/operaciones.csv)

modelo | ops | ganadoras | win | neto | vsV5 | vsV10 | peor | DD | estres | dobles
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1
F-A | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1
F-B | 5 | 3 | 60.00 | 231.00 | 1129.00 | 1129.00 | -236.00 | 3.89 | 128.00 | 1
F-C | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1
F-D | 6 | 1 | 16.67 | -459.00 | 439.00 | 439.00 | -236.00 | 4.87 | -508.50 | 0
F-ABCD | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1
V10-C | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1
T-A | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1
T-B | 5 | 3 | 60.00 | 231.00 | 1129.00 | 1129.00 | -236.00 | 3.89 | 128.00 | 1
T-C | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1
T-D | 6 | 1 | 16.67 | -459.00 | 439.00 | 439.00 | -236.00 | 4.87 | -508.50 | 0
T-ABCD | 15 | 3 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | 1

### Origen del cambio frente a la base respectiva

modelo | cubiertas | descarta | ganadoras_excluidas | perdedoras_excluidas | evita | sacrifica | delta | delta_x2 | excluye_dobles
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 15 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
F-A | 14 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
F-B | 14 | 10 | 0 | 10 | 1129.00 | 0.00 | 1129.00 | 1291.00 | 0
F-C | 0 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
F-D | 9 | 9 | 2 | 7 | 1055.00 | 616.00 | 439.00 | 654.50 | 1
F-ABCD | 0 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
V10-C | 15 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
T-A | 14 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
T-B | 14 | 10 | 0 | 10 | 1129.00 | 0.00 | 1129.00 | 1291.00 | 0
T-C | 0 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0
T-D | 9 | 9 | 2 | 7 | 1055.00 | 616.00 | 439.00 | 654.50 | 1
T-ABCD | 0 | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0

El neto incremental es la pérdida evitada menos la ganancia sacrificada. Los descartes tienen rendimiento real simulado cero. Los resultados contrafactuales de entrar se guardan por separado. [Atribución](ANT/atribucion.csv) · [Rechazadas](ANT/rechazadas.csv) · [Rescates](ANT/rescates.csv)

modelo | fase | n | ops | neto | delta | estres | peor
--- | --- | --- | --- | --- | --- | --- | ---
V5-B | Cuatro disponibles | 0 | 0 | 0.00 | 0.00 | 0.00 | —
V5-B | Sin los cuatro | 15 | 15 | -898.00 | 0.00 | -1163.00 | -344.00
F-ABCD | Cuatro disponibles | 0 | 0 | 0.00 | 0.00 | 0.00 | —
F-ABCD | Sin los cuatro | 15 | 15 | -898.00 | 0.00 | -1163.00 | -344.00
V10-C | Cuatro disponibles | 0 | 0 | 0.00 | 0.00 | 0.00 | —
V10-C | Sin los cuatro | 15 | 15 | -898.00 | 0.00 | -1163.00 | -344.00
T-ABCD | Cuatro disponibles | 0 | 0 | 0.00 | 0.00 | 0.00 | —
T-ABCD | Sin los cuatro | 15 | 15 | -898.00 | 0.00 | -1163.00 | -344.00

[Arranque y cobertura](ANT/etapas.csv) · [Entrenamiento por trimestre](ANT/entrenamiento.csv)

### ¿Se identifica un momento favorable?

base | factor | n | pronosticos | etiquetas | pares | alertas | aciertos | positivos | frecuencia | precision | sensibilidad
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | C | 15 | 0 | 15 | 0 | 0 | 0 | 0 | — | — | —
V5-B | D | 15 | 9 | 9 | 5 | 0 | 0 | 0 | 0.00 | — | —
V5-B | S | 15 | 10 | 15 | 10 | 4 | 0 | 2 | 20.00 | 0.00 | 0.00
V10-C | C | 15 | 0 | 15 | 0 | 0 | 0 | 0 | — | — | —
V10-C | D | 15 | 9 | 9 | 5 | 0 | 0 | 0 | 0.00 | — | —
V10-C | S | 15 | 10 | 15 | 10 | 4 | 0 | 2 | 20.00 | 0.00 | 0.00

base | factor | brier | referencia | delta
--- | --- | --- | --- | ---
V5-B | C | — | — | —
V5-B | D | 0.09600 | 0.07783 | 0.01817
V5-B | S | 0.25211 | 0.27186 | -0.01975
V10-C | C | — | — | —
V10-C | D | 0.09600 | 0.07783 | 0.01817
V10-C | S | 0.25211 | 0.27186 | -0.01975

Brier menor es mejor. La referencia de cada modelo es la frecuencia histórica de esa clase de estructura en su ventana de entrenamiento. El contraste se limita a casos con referencia, pronóstico previo y desenlace completo. La alerta es superar la frecuencia para C, al menos 15 votos favorables para D o más de 15 para S. La precisión es la fracción de alertas con etiqueta favorable, no el porcentaje de ventas en el máximo.

contraste | cambio | inf95 | sup95
--- | --- | --- | ---

base | factor | grupo | n | efectividad | maximo | top4 | pct_top4 | rango | versus_media | versus_mediana | hasta_max
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | D | Cubiertas | 5 | 0.00 | 0.00 | 0.00 | 0.00 | 14.60 | -98.39 | -93.40 | 189.80
V5-B | D | Recomienda | 0 | — | 0.00 | 0.00 | — | — | — | — | —
V5-B | D | No recomienda | 5 | 0.00 | 0.00 | 0.00 | 0.00 | 14.60 | -98.39 | -93.40 | 189.80
V5-B | S | Cubiertas | 10 | 20.00 | 1.00 | 2.00 | 20.00 | 12.00 | -68.79 | -65.50 | 166.30
V5-B | S | Recomienda | 4 | 0.00 | 0.00 | 0.00 | 0.00 | 13.25 | -90.15 | -85.25 | 230.00
V5-B | S | No recomienda | 6 | 33.33 | 1.00 | 2.00 | 33.33 | 11.17 | -54.56 | -52.33 | 123.83
V10-C | D | Cubiertas | 5 | 0.00 | 0.00 | 0.00 | 0.00 | 14.60 | -98.39 | -93.40 | 189.80
V10-C | D | Recomienda | 0 | — | 0.00 | 0.00 | — | — | — | — | —
V10-C | D | No recomienda | 5 | 0.00 | 0.00 | 0.00 | 0.00 | 14.60 | -98.39 | -93.40 | 189.80
V10-C | S | Cubiertas | 10 | 20.00 | 1.00 | 2.00 | 20.00 | 12.00 | -68.79 | -65.50 | 166.30
V10-C | S | Recomienda | 4 | 0.00 | 0.00 | 0.00 | 0.00 | 13.25 | -90.15 | -85.25 | 230.00
V10-C | S | No recomienda | 6 | 33.33 | 1.00 | 2.00 | 33.33 | 11.17 | -54.56 | -52.33 | 123.83

Las últimas tres columnas son USD medios por caso. Las dos primeras comparan el neto del instante original con la media y mediana de esperar de 1 a 15 minutos. La última es la distancia retrospectiva al mejor neto de los 16, que nunca se suma al resultado. El rango 1 es el mejor. Desempates por mejor puesto compartido. Máximo y top4 son cantidades.

[Diagnóstico](ANT/prediccion.csv) · [Minutos](ANT/momentos.csv) · [Rejillas por operación](ANT/rejillas.csv) · [Variables](ANT/variables.csv) · [Distribuciones](ANT/distribuciones.csv) · [Cinta](ANT/cinta.csv)

### Riesgo, años e incertidumbre

year | V5-B | F-ABCD | delta_F | V10-C | T-ABCD | delta_T
--- | --- | --- | --- | --- | --- | ---
2019 | -138 | -138 | 0 | -138 | -138 | 0
2020 | 439 | 439 | 0 | 439 | 439 | 0
2021 | -1199 | -1199 | 0 | -1199 | -1199 | 0

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres | meses_gana | meses_pierde
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-ABCD vs Cash | neto | -898.00 | -2729.47 | 933.47 | -1214.00 | -1451.00 | 3 | 9
F-ABCD vs Cash | estres | -1163.00 | -3004.36 | 678.36 | -1431.50 | -1619.50 | 3 | 9
F-ABCD vs V5-B | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0
F-ABCD vs V5-B | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0
F-ABCD vs V10-C | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0
F-ABCD vs V10-C | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0
T-ABCD vs Cash | neto | -898.00 | -2729.47 | 933.47 | -1214.00 | -1451.00 | 3 | 9
T-ABCD vs Cash | estres | -1163.00 | -3004.36 | 678.36 | -1431.50 | -1619.50 | 3 | 9
T-ABCD vs V5-B | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0
T-ABCD vs V5-B | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0
T-ABCD vs V10-C | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0
T-ABCD vs V10-C | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0

contraste | metrica | cambio | inf95 | sup95 | sinDia
--- | --- | --- | --- | --- | ---
V5-B efecto A | neto | -196.00 | -506.75 | 114.75 | -224.00
V5-B efecto A | estres | -243.19 | -568.32 | 81.95 | -263.94
V5-B efecto B | neto | 305.50 | -41.93 | 652.93 | 219.50
V5-B efecto B | estres | 330.94 | -43.26 | 705.14 | 242.06
V5-B efecto C | neto | -415.25 | -983.03 | 152.53 | -441.25
V5-B efecto C | estres | -494.56 | -1107.05 | 117.93 | -515.31
V5-B efecto D | neto | 133.00 | -184.52 | 450.52 | 47.00
V5-B efecto D | estres | 171.81 | -162.58 | 506.20 | 82.94
V10-C efecto A | neto | -196.00 | -506.75 | 114.75 | -224.00
V10-C efecto A | estres | -243.19 | -568.32 | 81.95 | -263.94
V10-C efecto B | neto | 305.50 | -41.93 | 652.93 | 219.50
V10-C efecto B | estres | 330.94 | -43.26 | 705.14 | 242.06
V10-C efecto C | neto | -415.25 | -983.03 | 152.53 | -441.25
V10-C efecto C | estres | -494.56 | -1107.05 | 117.93 | -515.31
V10-C efecto D | neto | 133.00 | -184.52 | 450.52 | 47.00
V10-C efecto D | estres | 171.81 | -162.58 | 506.20 | 82.94

Cada efecto marginal compara ocho pares de carteras en los que cambia solo una regla. Las columnas sinDia y sinTres de los contrastes eliminan los mejores días del diferencial. Multiplicidad ajustada dentro de este periodo para 316 contrastes, valor crítico 2.753. Superan la exigencia económica 0 de 30 variantes en este periodo. [Intervalos](ANT/intervalos.csv) · [Criterios](ANT/puerta.csv) · [Meses](ANT/mensual.csv) · [Años](ANT/anual.csv)

### Las 32 carteras

modelo | ops | win | neto | vsV5 | vsV10 | peor | DD | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-A | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-B | 5 | 60.00 | 231.00 | 1129.00 | 1129.00 | -236.00 | 3.89 | 128.00 | -177.00 | -414.00
F-AB | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-C | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-AC | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-BC | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-ABC | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-D | 6 | 16.67 | -459.00 | 439.00 | 439.00 | -236.00 | 4.87 | -508.50 | -488.00 | -488.00
F-AD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-BD | 9 | 33.33 | -21.00 | 877.00 | 877.00 | -236.00 | 3.98 | -157.50 | -429.00 | -666.00
F-ABD | 9 | 33.33 | -21.00 | 877.00 | 877.00 | -236.00 | 3.98 | -157.50 | -429.00 | -666.00
F-CD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-ACD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-BCD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
F-ABCD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
V10-C | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-A | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-B | 5 | 60.00 | 231.00 | 1129.00 | 1129.00 | -236.00 | 3.89 | 128.00 | -177.00 | -414.00
T-AB | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-C | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-AC | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-BC | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-ABC | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-D | 6 | 16.67 | -459.00 | 439.00 | 439.00 | -236.00 | 4.87 | -508.50 | -488.00 | -488.00
T-AD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-BD | 9 | 33.33 | -21.00 | 877.00 | 877.00 | -236.00 | 3.98 | -157.50 | -429.00 | -666.00
T-ABD | 9 | 33.33 | -21.00 | 877.00 | 877.00 | -236.00 | 3.98 | -157.50 | -429.00 | -666.00
T-CD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-ACD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-BCD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00
T-ABCD | 15 | 20.00 | -898.00 | 0.00 | 0.00 | -344.00 | 11.64 | -1163.00 | -1214.00 | -1451.00

En esta tabla se retiran los mejores días de cada cuenta. Las bases se solapan. No se suman. Se ejecutaron 2093 observaciones con firma de predicciones p3941857869187337. El entrenamiento recibió 1130 entradas simulables del conjunto amplio incluido el de rechazadas y 1129 cierres puntuales. Hubo 953 rejillas de entrada y 1127 de salida completas sobre ese conjunto. 0 demoras de salida en la cartera base. [Cobertura amplia](ANT/embudo.csv)

- Algoritmo SHA256 `863bbf33e58a39ddccd5566fdad25ceaf56864c814d54f3bb841d4d8b08765be`
- Exportación SHA256 `151d2d2f774a0accf8d4fd19cbe2c8bfae8e14d365d6185c27da613108599053`
