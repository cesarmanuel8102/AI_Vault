# Matrix Specialist V4 · NVDA
[Backtest en LEAN](https://www.quantconnect.com/project/41907128/f8efe259758506f1fd152b80021907cb) · [Control previo V3](https://www.quantconnect.com/project/41904178/a04f55a5f81c6a128bc6e3fce8df31ec) · [Protocolo previo](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Segunda revisión](../REVISION.md) · [Fuentes](../FUENTES.md)

## Decisión del juez tras abrir resultados
**Fallo definitivo V4. Rechazo la adopción de las cuatro modificaciones.**

ABCD obtuvo 620 USD en 33 operaciones, frente a 3.248 de V2 y 4.192 de V3-D. Reduce el drawdown al 2,84 %, pero pierde 404 USD excluyendo sus tres mejores jornadas.

**Aportes marginales medios**

- **A** −272 USD. Usa la señal ya existente que distingue extremos mejor que la frecuencia horaria, sin monetización demostrada.
- **B** −119 USD. Empeora el Brier direccional.
- **C** −2.033 USD. Reduce exposición, sacrificando rentabilidad.
- **D** −842 USD. Protección y extensión también perjudican individualmente.

Todos los efectos marginales económicos presentan intervalos ajustados compatibles con cero. ABCD tampoco acredita superioridad frente al efectivo.

**Mantener V2 como referencia y V3-D como hipótesis prospectiva**, pendiente de demostrar independencia de jornadas excepcionales.

## Qué explica el resultado
- **El predictor de movimientos extremos sí distingue escenarios.** De 3.730 instantes fijos, hubo 270 movimientos de al menos 1,5 % a una hora. Se concentraron 199 en los 1.471 instantes que superaban la frecuencia histórica del horario y 71 en los 2.259 restantes. La mejora de Brier sobre esa frecuencia es 0,00693, intervalo simultáneo de 0,00154 a 0,01232. Esta capacidad ya estaba en la curva anterior. A ensaya usarla como filtro de compra.
- **La distinción no bastó para elegir qué primas pagar.** A conservó 20 de 41 strangles. Cinco de los 20 alcanzaron el umbral y juntos los 20 dejaron −375 USD. Los 21 excluidos alcanzaron el umbral solo dos veces y sumaron +1.319 USD. En V3-D los 41 aportaron +944 USD frente a V2. Al quitar el día de mayor ventaja relativa, la diferencia pasa a −295 USD. No se puede atribuir el resultado a una causa concreta de valoración de primas con estos agregados.
- **B** hizo 14 aciertos direccionales menos en el reloj fijo. En las ventanas de ruptura pasó de 50,62 % a 50,87 % con peor Brier. Su beneficio aislado quedó 74 USD por debajo de V3-D.
- **C** redujo la peor pérdida a 122 USD y bajó el rendimiento por dólar de prima de 14,25 % a 8,71 %. Escanear sin gatillo elevó las operaciones a 252, pero con doble coste dejó −190,50 USD. C bajo el mismo estrés dejó +328,50 USD.
- **D** activó 26 cierres por protección, de los cuales 21 terminaron en pérdida. Frente a V3-D el cambio por vehículo fue +12 USD en calls, −846 USD en puts y −1.303 USD en strangles. Probados individualmente, la protección recortó 706 USD y la extensión recortó 1.679 USD. Hay interacción y esas diferencias no se suman.
- **ABCD** acertó el signo en 20 de 33 instantes de entrada, pero obtuvo beneficio neto en 14. Las 16 calls aportaron 641 USD, los 13 puts 4 USD y los cuatro strangles −25 USD. Los últimos dos años aportaron −257 USD. Quitar los mejores días es una prueba de concentración, no una cartera operable.



## Comparación principal
ABCD frente a V3-D cambia el neto acumulado en -3572.00 USD y frente a V2 en -2628.00 USD. Su resultado frente a efectivo a interés cero es +620.00 USD. Capital independiente de 10.000 USD. Historial explorado 2022–28 diciembre 2026 tras entrenamiento inicial de dos años. Veinte carteras simuladas dentro de una ejecución de QC. Todas las entradas y salidas son cálculos propios en LEAN con datos de minuto, sin órdenes nativas ni fills del broker. El saldo nativo de QC no mide estas carteras.

A filtra strangles por riesgo de movimiento absoluto ≥1,5 % a una hora. B añade titulares y pares sectoriales al predictor direccional. C cambia los horarios por rupturas con volumen. D activa protección tras +25 % y evalúa prolongar hasta 90 minutos. V2 conserva H1+H2+H3. V3-D añade strangles en indecisión. Malla usa 19 horarios sin ruptura y conserva la lógica de V3-D.

modelo | ops | neto | vsV3 | vsV2 | peor | DD | acierto_% | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 3248.00 | -944.00 | 0.00 | -352.00 | 3.39 | 46.75 | 2597.50 | 2470.00 | 1333.00
V3-D | 118 | 4192.00 | 0.00 | 944.00 | -352.00 | 5.27 | 42.37 | 3064.00 | 2953.00 | 1601.00
A | 97 | 2873.00 | -1319.00 | -375.00 | -352.00 | 5.27 | 44.33 | 2020.00 | 2095.00 | 958.00
B | 118 | 4118.00 | -74.00 | 870.00 | -352.00 | 4.94 | 43.22 | 2999.50 | 2879.00 | 1527.00
AB | 99 | 2665.00 | -1527.00 | -583.00 | -352.00 | 4.43 | 44.44 | 1806.50 | 1887.00 | 750.00
C | 45 | 693.00 | -3499.00 | -2555.00 | -122.00 | 3.26 | 46.67 | 328.50 | 195.00 | -331.00
AC | 33 | 868.00 | -3324.00 | -2380.00 | -122.00 | 2.88 | 57.58 | 605.50 | 370.00 | -156.00
BC | 43 | 689.00 | -3503.00 | -2559.00 | -122.00 | 3.21 | 46.51 | 340.50 | 191.00 | -335.00
ABC | 32 | 811.00 | -3381.00 | -2437.00 | -122.00 | 2.45 | 56.25 | 558.50 | 313.00 | -213.00
D | 118 | 2055.00 | -2137.00 | -1193.00 | -352.00 | 5.93 | 38.14 | 935.00 | 1432.00 | 340.00
AD | 97 | 2052.00 | -2140.00 | -1196.00 | -352.00 | 3.68 | 38.14 | 1200.00 | 1429.00 | 337.00
BD | 118 | 1909.00 | -2283.00 | -1339.00 | -352.00 | 4.96 | 38.98 | 798.50 | 1286.00 | 194.00
ABD | 99 | 1808.00 | -2384.00 | -1440.00 | -352.00 | 3.49 | 38.38 | 950.50 | 1185.00 | 93.00
CD | 46 | 529.00 | -3663.00 | -2719.00 | -122.00 | 2.96 | 39.13 | 167.50 | 31.00 | -495.00
ACD | 34 | 756.00 | -3436.00 | -2492.00 | -122.00 | 2.54 | 44.12 | 495.00 | 258.00 | -268.00
BCD | 44 | 446.00 | -3746.00 | -2802.00 | -122.00 | 3.49 | 38.64 | 102.00 | -52.00 | -578.00
ABCD | 33 | 620.00 | -3572.00 | -2628.00 | -122.00 | 2.84 | 42.42 | 370.50 | 122.00 | -404.00
Malla | 252 | 1951.00 | -2241.00 | -1297.00 | -571.00 | 13.17 | 38.10 | -190.50 | 1140.00 | -121.00
Proteccion | 118 | 3486.00 | -706.00 | 238.00 | -352.00 | 4.84 | 38.98 | 2374.00 | 2247.00 | 1110.00
Extension | 118 | 2513.00 | -1679.00 | -735.00 | -352.00 | 4.97 | 40.68 | 1383.00 | 1735.00 | 538.00

Importes en USD. DD porcentual de máximo a mínimo entre cierres, con riesgo intradía no medido. Acierto económico es la fracción de operaciones netas positivas. Estrés duplica comisiones y fricción de horquilla manteniendo operaciones. sinDia y sinTres quitan los mejores días propios. En la tabla de diferencias se quitan los mejores días de ventaja relativa.

## Predicción
reloj | n | subidas | signo | signo_B | Brier | Brier_B | MAE_pb | MAE_min | Brier_cruce
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Fijo | 3730 | 0.516354 | 0.517962 | 0.514209 | 0.252211 | 0.252744 | 37.768964 | 6.716622 | 0.157981
Malla | 23636 | 0.513750 | 0.505035 | 0.504527 | 0.253346 | 0.253719 | 34.512124 | 6.290997 | 0.176765
Ruptura | 3572 | 0.521837 | 0.506159 | 0.508679 | 0.253764 | 0.254300 | 34.323539 | 6.251680 | 0.175847

Sobre los mismos 3730 instantes del reloj fijo B cambia el acierto en -0.375 puntos porcentuales. El contador de uso sectorial y textual en orígenes fijos marca 3674, incluyendo eventuales orígenes sin etiqueta completa. B conserva la predicción original si faltan datos. El error de Brier mide calidad probabilística y cuanto menor mejor. El signo es subida frente a retorno no positivo a una hora, con umbral 0,50 para evaluar. La dirección del movimiento de NVDA y la ganancia de la opción son variables distintas. Magnitud absoluta en puntos básicos al final de 60 minutos. Duración en minutos desde el primer cruce de 50 pb hasta que deja de sostenerse, truncada al final de la hora y cero si no cruza. Solo B cambia la distribución direccional. Ninguna hipótesis cambia el modelo de magnitud o duración en los mismos instantes.

reloj | extremos | P_cola | Brier_cola | Brier_hora | pasan_A | cola_pasa | cola_fuera
--- | --- | --- | --- | --- | --- | --- | ---
Fijo | 270 | 0.072386 | 0.058972 | 0.065902 | 1471 | 0.135282 | 0.031430
Malla | 1357 | 0.057412 | 0.049678 | 0.054647 | 8138 | 0.111084 | 0.029230
Ruptura | 213 | 0.059630 | 0.051675 | 0.056541 | 1208 | 0.116722 | 0.030457

A se mide sobre todos los orígenes y en cartera solo filtra strangles. Su referencia es la frecuencia histórica del horario más cercano. Las rupturas son una selección diferente, con etiquetas superpuestas. Una mejor tasa condicionada no prueba que haya mejorado el predictor.

contraste | metrica | cambio | inf95 | sup95
--- | --- | --- | --- | ---
Fijo | mejoraB | -0.000532 | -0.001212 | 0.000148
Fijo | mejoraCola | 0.006930 | 0.001541 | 0.012318
Malla | mejoraB | -0.000373 | -0.000652 | -0.000094
Malla | mejoraCola | 0.004969 | 0.001721 | 0.008217
Ruptura | mejoraB | -0.000536 | -0.001156 | 0.000085
Ruptura | mejoraCola | 0.004866 | 0.001008 | 0.008724

Valores positivos de mejoraB y mejoraCola significan menor Brier que la predicción original y que la frecuencia horaria, respectivamente.

## Diferencias emparejadas
contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres
--- | --- | --- | --- | --- | --- | ---
V3-D vs V2 | neto | 944.00 | -3311.29 | 5199.29 | -295.00 | -869.00
V3-D vs V2 | estres | 466.50 | -3678.76 | 4611.76 | -727.00 | -1276.00
V3-D vs Cash | neto | 4192.00 | -2337.39 | 10721.39 | 2953.00 | 1601.00
V3-D vs Cash | estres | 3064.00 | -3207.98 | 9335.98 | 1870.50 | 586.00
A vs V3-D | neto | -1319.00 | -5477.91 | 2839.91 | -1508.00 | -1695.00
A vs V3-D | estres | -1044.00 | -5065.42 | 2977.42 | -1270.00 | -1481.50
B vs V3-D | neto | -74.00 | -926.65 | 778.65 | -159.00 | -304.00
B vs V3-D | estres | -64.50 | -885.07 | 756.07 | -148.00 | -289.50
C vs V3-D | neto | -3499.00 | -9311.19 | 2313.19 | -3851.00 | -4242.00
C vs V3-D | estres | -2735.50 | -8333.89 | 2862.89 | -3102.00 | -3541.50
D vs V3-D | neto | -2137.00 | -6823.59 | 2549.59 | -2232.00 | -2396.00
D vs V3-D | estres | -2129.00 | -6772.85 | 2514.85 | -2221.50 | -2382.00
ABCD vs V3-D | neto | -3572.00 | -9418.72 | 2274.72 | -3924.00 | -4315.00
ABCD vs V3-D | estres | -2693.50 | -8316.40 | 2929.40 | -3060.00 | -3499.50
ABCD vs V2 | neto | -2628.00 | -6902.60 | 1646.60 | -2980.00 | -3299.00
ABCD vs V2 | estres | -2227.00 | -6334.56 | 1880.56 | -2593.50 | -2930.00
ABCD vs Cash | neto | 620.00 | -1528.79 | 2768.79 | 122.00 | -404.00
ABCD vs Cash | estres | 370.50 | -1696.60 | 2437.60 | -93.00 | -591.00
Efecto A | neto | -272.25 | -1535.81 | 991.31 | -366.75 | -460.25
Efecto A | estres | -91.12 | -1292.36 | 1110.11 | -204.12 | -309.88
Efecto B | neto | -119.00 | -733.92 | 495.92 | -169.00 | -259.50
Efecto B | estres | -111.12 | -710.28 | 488.03 | -163.38 | -250.38
Efecto C | neto | -2032.50 | -5787.81 | 1722.81 | -2384.50 | -2703.50
Efecto C | estres | -1350.75 | -4951.77 | 2250.27 | -1717.25 | -2053.75
Efecto D | neto | -841.75 | -2565.99 | 882.49 | -889.25 | -971.25
Efecto D | estres | -838.00 | -2536.77 | 860.77 | -884.25 | -965.75
C vs Malla | neto | -1258.00 | -6793.00 | 4277.00 | -1610.00 | -2220.00
C vs Malla | estres | 519.00 | -4731.17 | 5769.17 | 152.50 | -478.50

Cada efecto es la media de ocho comparaciones del mismo conjunto con y sin el factor. Intervalos simultáneos aproximados del 95 % para 132 contrastes mediante 50.000 remuestreos comunes de 60 meses, máximo estandarizado 3.189. Preservan dependencia intramensual, sin corregir la elección histórica de NVDA, las versiones anteriores o la dependencia entre meses. Los intervalos expresan incertidumbre de la muestra. El análisis requiere evidencia prospectiva independiente.

## Costes, exposición y salidas
modelo | ops | bruto | comision | spread | prima_media | por_prima_% | estres_prima_% | bloqueos | sin_punta | capital | retrasos
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 3898.50 | 154.00 | 496.50 | 244.86 | 17.23 | 13.78 | 0 | 0 | 0 | 0
V3-D | 118 | 5320.00 | 318.00 | 810.00 | 249.23 | 14.25 | 10.42 | 0 | 0 | 0 | 0
A | 97 | 3726.00 | 234.00 | 619.00 | 251.86 | 11.76 | 8.27 | 0 | 0 | 0 | 0
B | 118 | 5236.50 | 314.00 | 804.50 | 244.85 | 14.25 | 10.38 | 0 | 0 | 0 | 0
C | 45 | 1057.50 | 122.00 | 242.50 | 176.80 | 8.71 | 4.13 | 5 | 0 | 0 | 0
D | 118 | 3175.00 | 318.00 | 802.00 | 249.23 | 6.99 | 3.18 | 0 | 0 | 0 | 0
ABCD | 33 | 869.50 | 74.00 | 175.50 | 195.33 | 9.62 | 5.75 | 1 | 0 | 0 | 0
Malla | 252 | 4092.50 | 686.00 | 1455.50 | 210.36 | 3.68 | -0.36 | 110 | 0 | 0 | 0
Proteccion | 118 | 4598.00 | 318.00 | 794.00 | 249.23 | 11.85 | 8.07 | 0 | 0 | 0 | 0
Extension | 118 | 3643.00 | 318.00 | 812.00 | 249.23 | 8.55 | 4.70 | 0 | 0 | 0 | 0

Bruto al medio antes de fricciones, 1 USD por contrato y lado. Por prima divide resultado por suma de desembolsos con comisión de entrada, sin ajustar tiempo en mercado. Límite de 1.000 USD por entrada, una posición simultánea, un contrato por pata, compra al ask del minuto siguiente y venta al bid conjunto. Los contadores de ejecución parten de propuestas que ya pasaron filtros en el instante de la señal. sin_punta incluye cotizaciones inválidas, tamaño insuficiente y vetos de horquilla en entrada. La demora de salida se cuenta desde el momento programado. Ni prioridad de ejecución ni simultaneidad intraminuto están garantizadas.

modelo | armadas | stop | stop_perdida | neto_stop | extiende | neto_ext | tiempo | antes | despues
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 0 | 0 | 0 | 0.00 | 0 | 0.00 | 60.00 | 0 | 0
V3-D | 0 | 0 | 0 | 0.00 | 0 | 0.00 | 60.00 | 0 | 0
A | 0 | 0 | 0 | 0.00 | 0 | 0.00 | 60.00 | 0 | 0
B | 0 | 0 | 0 | 0.00 | 0 | 0.00 | 60.00 | 0 | 0
C | 0 | 0 | 0 | 0.00 | 0 | 0.00 | 60.00 | 0 | 0
D | 59 | 26 | 21 | -266.00 | 12 | 1961.00 | 57.05 | 23 | 12
ABCD | 19 | 8 | 7 | -73.00 | 2 | 189.00 | 54.09 | 8 | 2
Malla | 0 | 0 | 0 | 0.00 | 0 | 0.00 | 60.00 | 0 | 0
Proteccion | 59 | 24 | 20 | -314.00 | 0 | 0.00 | 54.18 | 23 | 0
Extension | 0 | 0 | 0 | 0.00 | 14 | 1968.00 | 63.56 | 0 | 14

Los resultados de protecciones y extensiones pueden solaparse. neto_stop y neto_ext recogen resultados completos, no el aporte incremental. El tiempo se mide desde la señal. stop_perdida cuenta cierres activados por protección que perdieron dinero.

## Composición
modelo | vehiculo | ops | neto | estres
--- | --- | --- | --- | ---
V3-D | call | 37 | 821.00 | 535.00
V3-D | put | 40 | 2427.00 | 2062.50
V3-D | strangle | 41 | 944.00 | 466.50
A | call | 37 | 821.00 | 535.00
A | put | 40 | 2427.00 | 2062.50
A | strangle | 20 | -375.00 | -577.50
B | call | 37 | 636.00 | 355.50
B | put | 42 | 2309.00 | 1925.00
B | strangle | 39 | 1173.00 | 719.00
C | call | 16 | 618.00 | 478.00
C | put | 13 | 236.00 | 151.50
C | strangle | 16 | -161.00 | -301.00
D | call | 37 | 833.00 | 525.00
D | put | 40 | 1581.00 | 1236.00
D | strangle | 41 | -359.00 | -826.00
ABCD | call | 16 | 641.00 | 505.50
ABCD | put | 13 | 4.00 | -68.50
ABCD | strangle | 4 | -25.00 | -66.50
V2 | call | 37 | 821.00 | 535.00
V2 | put | 40 | 2427.00 | 2062.50
V2 | strangle | 0 | 0.00 | 0.00

modelo | n_eval | signo_% | Brier | MAE_pb | MAE_min | extremos | cola_strangle | fecha | minuto | pata
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 61.04 | 0.24 | 52.26 | 8.60 | 15 | 0 | 20231003 | 615 | call
V3-D | 118 | 54.24 | 0.24 | 55.09 | 8.56 | 22 | 7 | 20231003 | 615 | call
A | 97 | 56.70 | 0.24 | 55.50 | 8.63 | 20 | 5 | 20231003 | 615 | call
B | 118 | 55.93 | 0.24 | 55.37 | 8.57 | 22 | 7 | 20231003 | 615 | call
C | 45 | 60.00 | 0.23 | 42.78 | 6.56 | 5 | 1 | 20220407 | 645 | call
D | 118 | 54.24 | 0.24 | 55.09 | 8.56 | 22 | 7 | 20231003 | 615 | call
ABCD | 33 | 60.61 | 0.23 | 47.41 | 7.58 | 5 | 1 | 20220407 | 645 | call
Malla | 252 | 51.19 | 0.25 | 47.34 | 7.42 | 32 | 10 | 20240223 | 675 | put
Proteccion | 118 | 54.24 | 0.24 | 55.09 | 8.56 | 22 | 7 | 20231003 | 615 | call
Extension | 118 | 54.24 | 0.24 | 55.09 | 8.56 | 22 | 7 | 20231003 | 615 | call

Precisión condicionada a entradas evaluables. Las últimas tres columnas identifican la peor operación, con minuto de la señal desde medianoche en Nueva York.

## Calendario
year | modelo | ops | neto | estres
--- | --- | --- | --- | ---
2022 | V3-D | 31 | 528.00 | 191.00
2022 | A | 31 | 528.00 | 191.00
2022 | B | 31 | 528.00 | 191.00
2022 | C | 10 | 655.00 | 543.00
2022 | D | 31 | 619.00 | 272.00
2022 | ABCD | 10 | 538.00 | 430.00
2022 | V2 | 20 | 715.00 | 498.50
2023 | V3-D | 28 | 1534.00 | 1199.00
2023 | A | 21 | 1547.00 | 1311.00
2023 | B | 27 | 1392.00 | 1077.50
2023 | C | 10 | 217.00 | 100.50
2023 | D | 28 | 1540.00 | 1198.00
2023 | ABCD | 6 | 338.00 | 268.50
2023 | V2 | 19 | 1645.00 | 1441.50
2024 | V3-D | 13 | 1818.00 | 1613.00
2024 | A | 6 | 660.00 | 583.50
2024 | B | 14 | 1842.00 | 1633.50
2024 | C | 4 | 157.00 | 129.50
2024 | D | 13 | -312.00 | -495.50
2024 | ABCD | 3 | 1.00 | -11.00
2024 | V2 | 6 | 660.00 | 583.50
2025 | V3-D | 11 | -151.00 | -203.50
2025 | A | 10 | -137.00 | -183.50
2025 | B | 11 | -87.00 | -140.00
2025 | C | 8 | -101.00 | -137.50
2025 | D | 11 | -85.00 | -137.00
2025 | ABCD | 5 | -60.00 | -78.50
2025 | V2 | 8 | -84.00 | -116.00
2026 | V3-D | 35 | 463.00 | 264.50
2026 | A | 29 | 275.00 | 118.00
2026 | B | 35 | 443.00 | 237.50
2026 | C | 13 | -235.00 | -307.00
2026 | D | 35 | 293.00 | 97.50
2026 | ABCD | 9 | -197.00 | -238.50
2026 | V2 | 24 | 312.00 | 190.00

## Integridad
Se conciliaron 120 filas de controles mes a mes con la versión anterior para operaciones, neto, estrés, pronósticos y errores. [Conciliación](conciliacion.csv) · [Cobertura](cobertura.csv) · [Resultados](comparacion.csv) · [Predicciones](prediccion.csv) · [Intervalos](intervalos.csv) · [Mensual](mensual.csv).

- Proyecto 41907128, backtest f8efe259758506f1fd152b80021907cb, archivo V4R.py con SHA-256 b2e757ccfe58af0d8da6722adbbd9e31d27d579e0505193f6ae09facfe8b881d.
- Protocolo 456e038ae30d748a07a17355fcad276474e0bb6fe2774a6c7fb4dc718866b5c9. Datos extraídos 14900aafccc5435c55faf8bf4b5df561a20b0185a554a9b3317374f87fcd9462. Módulos en ../V4R.id.json.
- Repetir el análisis local con python -B -X utf8 informe.py V4R desde la carpeta del estudio. Los agregados descargados permiten verificar totales y contrastes. Para reconstruir cada operación se requiere volver a procesar las cotizaciones en LEAN.
