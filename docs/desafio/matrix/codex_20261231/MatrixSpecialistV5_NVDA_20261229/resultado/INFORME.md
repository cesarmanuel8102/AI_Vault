# Matrix Specialist V5 · NVDA
[Backtest en LEAN](https://www.quantconnect.com/project/41907996/99ca074641b798d327bcc35c15f7f972) · [Referencia V4](https://www.quantconnect.com/project/41907128/f8efe259758506f1fd152b80021907cb) · [Protocolo](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Revisión](../REVISION.md) · [Fuentes](../FUENTES.md)

## Decisión
**Fallo V5. Rechazo ABCD y cualquier adopción inmediata.** ABCD ganó 1.104 USD, perdió 8.520 bajo estrés y alcanzó un drawdown del 36,22 %. A y C deterioran el rendimiento marginal. D reproduce V3-D individualmente.

**B merece validación prospectiva.** Obtuvo 4.886 USD frente a 4.192 de U y V3-D, controles idénticos. Excluyó quince operaciones que en conjunto restaban dinero, aportando 694 USD y 840,50 bajo estrés. El drawdown bajó al 3,70 %. Sin embargo, los intervalos económicos ajustados incluyen cero.

La IV variable mejora significativamente el error logarítmico, pero no acredita mayor precisión monetaria. El 95,5 % del incremento de B procede de 2022–2023.

**Generalización indemostrada.** Mantener una estructura simultánea, límite de 1.000 USD y capital de 10.000. Los cero bloqueos observados no acreditan escalabilidad ni ejecución real.

### Qué explica las diferencias
- **B frente a V3-D.** Las 103 entradas coincidentes dejaron el mismo neto. De las 15 eliminadas cuatro habían sido ganadoras. Las exclusiones sumaron −274 USD en dos calls, −219 USD en dos puts y −201 USD en once strangles. De estos once, tres fueron ganadores. Tras excluir el día de mayor diferencia favorable, la ventaja de B se reduce de 694 a 342 USD. Sin los tres mejores días diferenciales queda en 123 USD.
- **Concentración temporal.** B añadió 226 USD en 2022, 437 en 2023, cero en 2024 y 2025, y 31 en 2026. Desde 2024 B gana 2.161 USD frente a 2.130 de V3-D. El 23 de febrero de 2024 ambas compraron el strangle que aportó 1.239 USD. Fue decisivo para el nivel de beneficio de las dos, sin explicar la diferencia entre ellas.
- **D.** La segunda valoración rescató los 21 strangles. Al retirar el mayor ganador quedan solo 80 USD de 1.319. En el subconjunto de esos 21, B retuvo 18 que sumaron 1.397 USD y excluyó tres que perdieron 78 USD. Este desglose es descriptivo y no justifica una variante nueva sobre los mismos casos.
- **A.** Conservó las 118 operaciones e incorporó 620 que juntas perdieron 3.505 USD. **C** añadió 45 horarios que restaron 832,52 USD, excluyó una pérdida de 76 y cambió el instrumento en otros 45 con efecto de −1.161 USD. C sola no eligió verticales y ABCD solo eligió cinco. No hay muestra para concluir que los verticales carezcan de ventaja.
- **ABCD.** Del bruto al medio de 10.728,83 USD se descontaron 2.714 USD de comisiones y 6.910,59 de horquillas. Quedaron 0,91 USD por operación. Una salida se retrasó 13 minutos.
- **Próxima comprobación propuesta.** Congelar B y su control U en paralelo sobre fechas inéditas. Registrar las discrepancias con ambas puntas, volatilidad al decidir y una hora después, coste y resultado de todo lo excluido. Comparar también con predecir siempre caída de IV. El 72,73 % de signo de IV se midió solo en 3.058 pares disponibles y se desconoce la tasa de esa regla trivial. El contraste actual sí compara error continuo frente a IV constante.


## Resultados en USD
Capital independiente de 10.000 USD. Evaluación sobre histórico ya explorado desde enero de 2022 al 28 de diciembre de 2026, con entrenamiento inicial 2020–2021. Simulación contable de diecinueve carteras dentro de un backtest de LEAN. Cero órdenes nativas. Los resultados corresponden a puntas históricas de minuto con tamaño, sin ejecución real ni garantía de simultaneidad.

ABCD cambia el neto en -3087.76 USD frente a V3-D, -2143.76 USD frente a V2 y +1104.24 USD frente al efectivo sin intereses. A sustituye la regla de magnitud por beneficio esperado positivo. B exige ganancia esperada con volatilidad implícita variable. C elige instrumento por ganancia esperada sobre pérdida media en el peor 5 % de escenarios. D contrasta strangles descartados por V4-A contra una segunda valoración histórica estresada. V2 incluye H1+H2+H3. V3-D añade strangles. U reproduce B con IV constante.

modelo | ops | neto | vsV3 | vsV2 | peor | DD | win | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 3248.00 | -944.00 | 0.00 | -352.00 | 3.39 | 46.75 | 2597.50 | 2470.00 | 1333.00
V3-D | 118 | 4192.00 | 0.00 | 944.00 | -352.00 | 5.27 | 42.37 | 3064.00 | 2953.00 | 1601.00
A | 738 | 687.00 | -3505.00 | -2561.00 | -570.00 | 39.38 | 36.86 | -5203.50 | -1721.00 | -3565.00
B | 103 | 4886.00 | 694.00 | 1638.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 3647.00 | 2295.00
AB | 877 | 2167.00 | -2025.00 | -1081.00 | -570.00 | 31.26 | 37.86 | -4806.00 | -241.00 | -2085.00
C | 162 | 2274.48 | -1917.52 | -973.52 | -352.00 | 7.52 | 43.21 | 837.68 | 1035.48 | -85.52
AC | 1000 | -1146.71 | -5338.71 | -4394.71 | -570.00 | 46.08 | 38.70 | -9309.17 | -3542.66 | -5354.66
BC | 145 | 3680.93 | -511.07 | 432.93 | -189.00 | 4.71 | 45.52 | 2491.14 | 2441.93 | 1399.93
ABC | 1216 | 1189.24 | -3002.76 | -2058.76 | -570.00 | 34.88 | 39.06 | -8600.85 | -1206.71 | -3275.71
D | 118 | 4192.00 | 0.00 | 944.00 | -352.00 | 5.27 | 42.37 | 3064.00 | 2953.00 | 1601.00
AD | 737 | 748.00 | -3444.00 | -2500.00 | -570.00 | 38.94 | 36.91 | -5134.00 | -1660.00 | -3504.00
BD | 103 | 4886.00 | 694.00 | 1638.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 3647.00 | 2295.00
ABD | 848 | 2281.00 | -1911.00 | -967.00 | -570.00 | 31.40 | 38.33 | -4406.00 | -127.00 | -1971.00
CD | 162 | 2274.48 | -1917.52 | -973.52 | -352.00 | 7.52 | 43.21 | 837.68 | 1035.48 | -85.52
ACD | 1001 | -1053.71 | -5245.71 | -4301.71 | -570.00 | 46.45 | 38.66 | -9233.17 | -3449.66 | -5261.66
BCD | 145 | 3680.93 | -511.07 | 432.93 | -189.00 | 4.71 | 45.52 | 2491.14 | 2441.93 | 1399.93
ABCD | 1209 | 1104.24 | -3087.76 | -2143.76 | -570.00 | 36.22 | 39.62 | -8520.35 | -1291.71 | -3360.71
V4-A | 97 | 2873.00 | -1319.00 | -375.00 | -352.00 | 5.27 | 44.33 | 2020.00 | 2095.00 | 958.00
U | 118 | 4192.00 | 0.00 | 944.00 | -352.00 | 5.27 | 42.37 | 3064.00 | 2953.00 | 1601.00

DD entre cierres y porcentaje de operaciones rentables (win) en %. Peor pérdida individual neta. Estrés duplica tarifa y fricción manteniendo las operaciones fijas. sinDia y sinTres excluyen las mejores jornadas de cada cartera.

## Capacidad predictiva
El mismo pronóstico base en 3730 instantes produce 51.796 % de acierto de dirección y Brier 0.252211. El error absoluto medio de magnitud terminal es 37.769 pb, el de duración 6.717 minutos. La duración mide el tiempo sostenido desde el primer cruce de 50 pb, cero sin cruce y truncado al final de la hora. Cambiar el instrumento o el filtro no modifica estas predicciones. El signo condicionado a las operaciones elegidas aparece más abajo.

Volatilidad implícita disponible en 3215 de 3730 orígenes. A ambos extremos de la hora se obtiene en 3058. MAE de logaritmo del ratio con persistencia 0.045755, con B 0.041092. Acierto de aumento frente a no aumento 72.73 %. Se estima la IV media call/put para el strike ATM original y mismo vencimiento, con tiempo de mercado restante. La pérdida de cobertura puede seleccionar escenarios de menor movimiento. Se extrapola el ratio a todas las patas.

En 118 operaciones V3-D comparables, el error absoluto medio del resultado previsto pasa de 106.08 USD a 105.27 USD. Incluye persistencia de respaldo si falta la medición inicial. Las dos diferencias de error se definen como valor previo menos valor nuevo.

contraste | metrica | cambio | inf95 | sup95
--- | --- | --- | --- | ---
Ratio vs constante | mejora_MAE_log | 0.004662 | 0.003213 | 0.006112
Ratio vs constante | mejora_MAE_USD | 0.808702 | -1.710248 | 3.327652

modelo | n_eval | signo_% | Brier | MAE_pb | MAE_min | EV_n | EV_media | real_media | error_EV
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 61.0390 | 0.2372 | 52.2591 | 8.5974 | 77.0000 | 29.5350 | 42.1818 | 110.9796
V3-D | 118 | 54.2373 | 0.2447 | 55.0920 | 8.5593 | 118.0000 | 26.4016 | 35.5254 | 106.0832
A | 738 | 51.0840 | 0.2559 | 43.8168 | 7.3198 | 738.0000 | 11.6700 | 0.9309 | 84.0070
B | 103 | 58.2524 | 0.2406 | 55.3249 | 8.5631 | 103.0000 | 23.0507 | 47.4369 | 110.2721
AB | 877 | 52.9076 | 0.2550 | 37.8091 | 6.3945 | 877.0000 | 8.9552 | 2.4709 | 70.6632
C | 162 | 53.7037 | 0.2460 | 60.1008 | 9.8827 | 162.0000 | 17.1534 | 14.0400 | 76.3342
D | 118 | 54.2373 | 0.2447 | 55.0920 | 8.5593 | 118.0000 | 26.4016 | 35.5254 | 106.0832
ABCD | 1209 | 52.1919 | 0.2544 | 37.4649 | 6.5145 | 1209.0000 | 7.2492 | 0.9133 | 66.8144
V4-A | 97 | 56.7010 | 0.2419 | 55.4966 | 8.6289 | 97.0000 | 26.5502 | 29.6186 | 98.6903
U | 118 | 54.2373 | 0.2447 | 55.0920 | 8.5593 | 118.0000 | 26.4016 | 35.5254 | 106.0832

Los errores del subyacente se condicionan a entradas con etiqueta válida. EV_n cuenta entradas valorables y permite contrastar la expectativa media por operación en USD con la media observada sobre esas mismas operaciones. Un acierto de signo alcista o bajista no equivale a beneficio, en especial para estructuras de dos patas.

## Las 21 exclusiones
De 41 strangles de V3-D, 20 sobrevivían al filtro V4-A. Los otros 21 sumaron +1.319 USD. D recupera 21 de esos 21 por +1319.00 USD (+1044.00 con doble coste), con 7 positivas y 14 negativas. Los restantes 0 sumaron +0.00 USD. Distribución empírica del retorno firmado por horario de los ocho trimestres anteriores. Cada trimestre se actualiza sin condicionar a las 21 etiquetas conocidas. [Desglose con fechas, strikes y valoraciones](strangles.csv).

fecha | minuto | call | put | empirico_x2 | rescate | neto | estres
--- | --- | --- | --- | --- | --- | --- | ---
20230630.00 | 615.00 | 425.00 | 415.00 | 60.07 | True | -46.00 | -55.50
20230804.00 | 615.00 | 450.00 | 445.00 | 66.85 | True | -9.00 | -24.00
20230901.00 | 615.00 | 492.50 | 487.50 | 85.51 | True | 150.00 | 132.00
20230908.00 | 615.00 | 462.50 | 457.50 | 88.63 | True | 27.00 | 11.50
20230915.00 | 615.00 | 450.00 | 445.00 | 91.31 | True | 42.00 | 25.50
20230929.00 | 615.00 | 442.50 | 437.50 | 96.40 | True | -85.00 | -97.50
20231208.00 | 615.00 | 477.50 | 472.50 | 131.68 | True | -92.00 | -104.00
20240105.00 | 615.00 | 490.00 | 485.00 | 168.83 | True | 294.00 | 279.50
20240112.00 | 615.00 | 550.00 | 545.00 | 145.77 | True | -95.00 | -107.50
20240223.00 | 615.00 | 810.00 | 800.00 | 21.86 | True | 1239.00 | 1193.50
20240328.00 | 615.00 | 905.00 | 900.00 | 124.21 | True | -189.00 | -226.00
20241025.00 | 615.00 | 144.00 | 142.00 | 15.62 | True | -12.00 | -18.00
20241108.00 | 615.00 | 148.00 | 146.00 | 12.67 | True | -53.00 | -59.00
20241227.00 | 615.00 | 136.00 | 134.00 | 5.72 | True | -26.00 | -33.00
20251226.00 | 615.00 | 192.50 | 187.50 | 15.88 | True | -14.00 | -20.00
20260626.00 | 615.00 | 197.50 | 192.50 | 8.19 | True | 6.00 | -1.00
20260710.00 | 615.00 | 210.00 | 205.00 | 5.96 | True | -41.00 | -47.00
20260722.00 | 615.00 | 210.00 | 205.00 | 12.78 | True | 280.00 | 269.50
20260819.00 | 615.00 | 220.00 | 215.00 | 17.15 | True | -8.00 | -14.00
20260821.00 | 615.00 | 217.50 | 212.50 | 18.33 | True | -24.00 | -30.00
20261012.00 | 615.00 | 227.50 | 222.50 | 15.86 | True | -25.00 | -31.00

## Atribución y riesgo
contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres
--- | --- | --- | --- | --- | --- | ---
V3-D vs V2 | neto | 944.00 | -3372.14 | 5260.14 | -295.00 | -869.00
V3-D vs V2 | estres | 466.50 | -3738.03 | 4671.03 | -727.00 | -1276.00
A vs V3-D | neto | -3505.00 | -17081.19 | 10071.19 | -5913.00 | -7224.00
A vs V3-D | estres | -8267.50 | -21841.20 | 5306.20 | -10621.00 | -11870.50
B vs V3-D | neto | 694.00 | -654.00 | 2042.00 | 342.00 | 123.00
B vs V3-D | estres | 840.50 | -558.81 | 2239.81 | 474.00 | 237.00
C vs V3-D | neto | -1917.52 | -5448.31 | 1613.27 | -2432.52 | -2720.52
C vs V3-D | estres | -2226.32 | -5824.15 | 1371.52 | -2731.32 | -3010.32
D vs V3-D | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
D vs V3-D | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
ABCD vs V3-D | neto | -3087.76 | -17973.66 | 11798.14 | -5483.71 | -7104.71
ABCD vs V3-D | estres | -11584.35 | -26752.12 | 3583.42 | -13923.26 | -15457.76
ABCD vs V2 | neto | -2143.76 | -17359.63 | 13072.11 | -4539.71 | -6608.71
ABCD vs V2 | estres | -11117.85 | -26575.68 | 4339.98 | -13456.76 | -15410.26
ABCD vs Cash | neto | 1104.24 | -13455.11 | 15663.59 | -1291.71 | -3360.71
ABCD vs Cash | estres | -8520.35 | -23236.05 | 6195.35 | -10859.26 | -12812.76
Efecto A | neto | -3011.35 | -16271.77 | 10249.08 | -5419.35 | -6505.35
Efecto A | estres | -9475.96 | -22841.31 | 3889.39 | -11829.46 | -12857.71
Efecto B | neto | 1463.47 | -1912.33 | 4839.28 | 1111.47 | 562.72
Efecto B | estres | 941.82 | -2541.28 | 4424.92 | 575.32 | 32.82
Efecto C | neto | -1504.39 | -5536.81 | 2528.03 | -2015.89 | -2494.89
Efecto C | estres | -2924.17 | -6926.01 | 1077.66 | -3419.67 | -3859.17
Efecto D | neto | 22.88 | -213.55 | 259.30 | -0.50 | -26.25
Efecto D | estres | 78.25 | -158.47 | 314.97 | 52.81 | 24.12
AB vs A | neto | 1480.00 | -3562.10 | 6522.10 | 1010.00 | 211.00
AB vs A | estres | 397.50 | -4907.67 | 5702.67 | -70.00 | -847.00
D vs V4-A | neto | 1319.00 | -2899.38 | 5537.38 | 80.00 | -494.00
D vs V4-A | estres | 1044.00 | -3034.92 | 5122.92 | -149.50 | -698.50
B vs U | neto | 694.00 | -654.00 | 2042.00 | 342.00 | 123.00
B vs U | estres | 840.50 | -558.81 | 2239.81 | 474.00 | 237.00

Cada efecto promedia ocho comparaciones con y sin el factor, al mantener los otros tres fijos. Los intervalos ajustados al 95 % usan 50.000 remuestreos comunes de meses y el máximo estandarizado de 180 contrastes. La fila sinDia en las diferencias elimina la mejor jornada diferencial. La selección previa de NVDA y de versiones queda fuera del ajuste. Meses adyacentes y regímenes pueden depender entre sí. Ningún resultado es validación prospectiva.

factor | de | hasta | adicionales | neto_extra | excluidas | neto_excluido | sustituye | cambio_neto | iguales | delta_iguales
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
A | V3-D | A | 620.00 | -3505.00 | 0.00 | 0.00 | 0.00 | 0.00 | 118.00 | 0.00
B | V3-D | B | 0.00 | 0.00 | 15.00 | -694.00 | 0.00 | 0.00 | 103.00 | 0.00
C | V3-D | C | 45.00 | -832.52 | 1.00 | -76.00 | 45.00 | -1161.00 | 72.00 | 0.00
D | V3-D | D | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 118.00 | 0.00
control | V3-D | D | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 118.00 | 0.00
control | V4-A | D | 21.00 | 1319.00 | 0.00 | 0.00 | 0.00 | 0.00 | 97.00 | 0.00
control | U | B | 0.00 | 0.00 | 15.00 | -694.00 | 0.00 | 0.00 | 103.00 | 0.00
control | V3-D | ABCD | 1099.00 | -2832.21 | 8.00 | 44.00 | 42.00 | -211.55 | 68.00 | 0.00
control | V2 | ABCD | 1137.00 | -1807.21 | 5.00 | 51.00 | 34.00 | -285.55 | 38.00 | 0.00

Las adicionales son horarios sin entrada en el control. Las excluidas muestran el resultado firmado que sí obtuvo el control. Las sustituciones reflejan el cambio neto en el mismo instante con instrumento distinto. [Comparaciones completas](cambios.csv).

modelo | bruto | comision | spread | prima_media | neto_prima | retrasos | bloqueos | sin_punta | capital | peor_x2
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 3898.50 | 154.00 | 496.50 | 244.86 | 17.23 | 0 | 0 | 0 | 0 | -366.50
V3-D | 5320.00 | 318.00 | 810.00 | 249.23 | 14.25 | 0 | 0 | 0 | 0 | -366.50
A | 6577.50 | 1746.00 | 4144.50 | 256.55 | 0.36 | 1 | 0 | 1 | 2 | -583.50
B | 5867.50 | 266.00 | 715.50 | 236.64 | 20.05 | 0 | 0 | 0 | 0 | -226.00
AB | 9140.00 | 2018.00 | 4955.00 | 290.83 | 0.85 | 0 | 0 | 1 | 0 | -583.50
C | 3711.28 | 482.00 | 954.79 | 377.89 | 3.72 | 1 | 0 | 1 | 0 | -366.50
D | 5320.00 | 318.00 | 810.00 | 249.23 | 14.25 | 0 | 0 | 0 | 0 | -366.50
ABCD | 10728.83 | 2714.00 | 6910.59 | 332.94 | 0.27 | 1 | 0 | 3 | 3 | -583.50
V4-A | 3726.00 | 234.00 | 619.00 | 251.86 | 11.76 | 0 | 0 | 0 | 0 | -366.50
U | 5320.00 | 318.00 | 810.00 | 249.23 | 14.25 | 0 | 0 | 0 | 0 | -366.50

Bruto al medio. Desembolso medio con comisión inicial incluye el importe de acciones. neto_prima es porcentaje sobre desembolso acumulado, sin ajustar por duración. Los contadores de orden solo incluyen señales que superaron los filtros previos. Diferencial máximo de entrada del 10 % del medio por pata. Compra al ask y venta al bid en t+1. Salida inversa en t+60 o primera punta válida posterior. Un contrato por pata, tope de 1.000 USD. Saldo mínimo realizado entre las carteras 7650.10 USD.

modelo | vehiculo | ops | neto | estres
--- | --- | --- | --- | ---
V3-D | accion | 0 | 0.00 | 0.00
V3-D | call | 37 | 821.00 | 535.00
V3-D | put | 40 | 2427.00 | 2062.50
V3-D | ITMcall | 0 | 0.00 | 0.00
V3-D | ITMput | 0 | 0.00 | 0.00
V3-D | verticalC | 0 | 0.00 | 0.00
V3-D | verticalP | 0 | 0.00 | 0.00
V3-D | strangle | 41 | 944.00 | 466.50
C | accion | 28 | 4.48 | -58.81
C | call | 26 | -264.00 | -454.00
C | put | 20 | 661.00 | 491.50
C | ITMcall | 5 | 504.00 | 416.00
C | ITMput | 4 | -342.00 | -387.00
C | verticalC | 0 | 0.00 | 0.00
C | verticalP | 0 | 0.00 | 0.00
C | strangle | 79 | 1711.00 | 830.00
ABCD | accion | 39 | 14.24 | -74.35
ABCD | call | 463 | -2808.00 | -5934.00
ABCD | put | 225 | 3351.00 | 1868.50
ABCD | ITMcall | 228 | 1003.00 | -1253.50
ABCD | ITMput | 106 | -700.00 | -1723.50
ABCD | verticalC | 1 | 77.00 | 65.00
ABCD | verticalP | 4 | 70.00 | 37.00
ABCD | strangle | 143 | 97.00 | -1505.50

## Años
year | modelo | ops | neto | estres
--- | --- | --- | --- | ---
2022 | V3-D | 31 | 528.00 | 191.00
2022 | A | 137 | 2090.00 | 557.50
2022 | B | 25 | 754.00 | 484.00
2022 | C | 48 | 647.16 | 205.53
2022 | D | 31 | 528.00 | 191.00
2022 | ABCD | 221 | 1122.34 | -1271.99
2022 | V2 | 20 | 715.00 | 498.50
2023 | V3-D | 28 | 1534.00 | 1199.00
2023 | A | 149 | -2664.00 | -4366.50
2023 | B | 24 | 1971.00 | 1680.50
2023 | C | 36 | 437.04 | -14.31
2023 | D | 28 | 1534.00 | 1199.00
2023 | ABCD | 213 | -1668.76 | -4207.71
2023 | V2 | 19 | 1645.00 | 1441.50
2024 | V3-D | 13 | 1818.00 | 1613.00
2024 | A | 90 | 1537.00 | 604.50
2024 | B | 13 | 1818.00 | 1613.00
2024 | C | 20 | 1366.95 | 1125.63
2024 | D | 13 | 1818.00 | 1613.00
2024 | ABCD | 184 | 2584.85 | 857.80
2024 | V2 | 6 | 660.00 | 583.50
2025 | V3-D | 11 | -151.00 | -203.50
2025 | A | 159 | -342.00 | -1053.00
2025 | B | 11 | -151.00 | -203.50
2025 | C | 23 | -94.67 | -187.67
2025 | D | 11 | -151.00 | -203.50
2025 | ABCD | 313 | -1405.34 | -2900.99
2025 | V2 | 8 | -84.00 | -116.00
2026 | V3-D | 35 | 463.00 | 264.50
2026 | A | 203 | 66.00 | -946.00
2026 | B | 30 | 494.00 | 330.50
2026 | C | 35 | -82.00 | -291.50
2026 | D | 35 | 463.00 | 264.50
2026 | ABCD | 278 | 471.15 | -997.45
2026 | V2 | 24 | 312.00 | 190.00

## Verificación
Se cotejaron 180 filas mensuales de V2, V3-D y V4-A con V4 para actividad, neto, estrés y errores. [Conciliación](conciliacion.csv) · [Pronóstico](prediccion.csv) · [Resultados](comparacion.csv) · [Intervalos](intervalos.csv) · [Mensual](mensual.csv).
- Proyecto 41907996, backtest 99ca074641b798d327bcc35c15f7f972, archivo V5.py con SHA-256 5af3abcf6a2774e7ed66361aa016f4f4997aa1dbc75b50d6c52325028c8ea100.
- Protocolo 48279d568f733a5eabf517d56e858f60f081b2a2149a4da2c2ac4a0d99ac6925. Datos extraídos 4ac6fd9b56f7579e6e2e8fd4d297bfa0de39afeba3ac4a2d447af7598262687b. Módulos en ../V5.id.json.
- Para reproducir cálculos desde los agregados descargados, ejecutar python -B -X utf8 informe.py V5 en la carpeta del estudio. La reconstrucción de todas las órdenes hipotéticas requiere reprocesar cotizaciones en LEAN.
