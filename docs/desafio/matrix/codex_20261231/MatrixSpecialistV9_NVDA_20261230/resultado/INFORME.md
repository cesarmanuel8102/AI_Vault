# NVDA · Matrix Specialist V9

**Contraste principal.** V9 ABCD dejó +2590.00 USD en 103 operaciones frente a +4.886 de V5-B, +3.024 de V8 ABCD y 0 del efectivo sin remuneración. Respecto a V5-B, el cambio neto fue -2296.00 USD. Saldo final 12590.00 USD. Cifras acumuladas del 1 de enero de 2022 al 28 de diciembre de 2026.

**Decisión.** Mantener V5-B como referencia de investigación. Ninguna de las 15 variantes V9 la superó. AB fue la de mayor beneficio entre las variantes nuevas, con 3.472 USD en 77 operaciones, 448 más que V8 pero 1.414 menos que V5-B. Es un máximo observado al comparar variantes. ABCD era la prueba principal y tuvo 16,29 % de drawdown frente al 3,70 % de V5-B.

**El aprendizaje y la fase inicial.** En el primer trimestre de 2022 todavía no había pronósticos económicos anteriores. Las diez entradas sin ajustes produjeron 2.126 USD. Después de esas diez, ABCD añadió solo 464 USD y perdió 514 con costes dobles. Entre 2023 y 2026 V5-B ganó 4.132 USD, AB 194 y ABCD 133. Son comprobaciones descriptivas sobre la misma muestra.

Dentro de los 256 casos donde ya podían aplicarse las cuatro correcciones, ABCD aceptó 47 y perdió 529 USD. En ese mismo conjunto V5-B habría aceptado 71 y ganado 2.610. El contraste por cobertura no aísla causalmente el efecto de aprender porque también varían fecha y composición de los contratos.

**Qué pasó con las 227 adicionales.** AB aceptó 45 y obtuvo 720 USD. Ocho previas a la calibración explican +2.208 y las 37 restantes −1.488. ABCD aceptó 63 y perdió 20. AB rechazó 71 de las 103 de V5-B, renunciando a 2.134 USD netos. ABCD rechazó 63 de las 103 originales, con 4.165 USD sacrificados en ganadoras y 1.889 evitados en perdedoras. Las 40 retenidas aportaron 2.610. [Desglose por año y cobertura](diagnostico.csv).

**El mejor acierto de AB no basta.** En la unión, anticipó el signo correcto del beneficio en el 65,45 % de los casos. Predecir siempre que no habrá ganancia acertaba el 63,33 %. El MAE monetario mejoró 3,51 USD sobre la unión, con intervalo de −11,80 a +4,78 USD para el cambio. Empeoró 3,94 USD en las 103 entradas originales y 7,47 USD en los 63 contratos idénticos de V8. Ninguna diferencia demuestra capacidad futura.

**Pérdida extrema.** Put NVDA 380 a un día del vencimiento. Señal del 25 de mayo de 2023 a las 10:15 ET. La estimación original era +29,48 USD y ABCD anticipó +10,34. El ask pasó de 850 a 865 USD por contrato al ejecutar y el bid de salida fue 297. Restando dos dólares de comisión se perdieron 570. B puro estimaba −24,44 y la mezcla B +2,52. Las 16 combinaciones aceptaron esa operación. Es un caso explicativo, insuficiente para justificar cambiar el peso de B.


[QC V9](https://www.quantconnect.com/project/41936719/003add560b61b19c7e44454793cd5c38) · [QC V8](https://www.quantconnect.com/project/41934116/9b67062c90950de4a3429bc280112543) · [Gráfico de las carteras](NVDA_V9.html) · [Protocolo](../PROTOCOLO.md) · [Debate previo](../COMITE.md) · [Revisión técnica](../REVISION.md) · [Fuentes](../FUENTES.md)

## Mismo subyacente y distinta valoración

V9 modifica la estimación económica de opciones para las estructuras escogidas por V5-B. Se conservan la señal y el horario del pronóstico del subyacente, con 51.80 % de acierto de dirección sobre 3.730 horarios. El error de magnitud fue 37.769 pb. En V8 combinada, la recalibración A+B había obtenido 51.47 %. La vuelta al pronóstico original explica la diferencia entre versiones en el subyacente.

A calibra la esperanza neta en USD. B mezcla en partes iguales la revaloración inicial y un pronóstico del bid conjunto a los 60 minutos. C estima diferencias de error por calls, puts y strangles. D aplica un ajuste por régimen de volatilidad dentro de cada estructura. El orden es B, A, C, D. Los ajustes se estiman sobre los errores de pronósticos emitidos en trimestres previos. B_puro es el control de estimación directa con retorno al modelo original cuando faltan datos.

## Cartera completa y límites

modelo | ops | neto | vsV5 | vsV8 | peor | DD | win | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 103 | 4886.00 | 0.00 | 1862.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 3647.00 | 2295.00
V8 | 108 | 3024.00 | -1862.00 | 0.00 | -219.00 | 6.87 | 41.67 | 1949.00 | 1785.00 | 648.00
Crudo | 330 | 1937.00 | -2949.00 | -1087.00 | -570.00 | 16.21 | 36.67 | -791.50 | 871.00 | -542.00
A | 224 | 1853.00 | -3033.00 | -1171.00 | -570.00 | 15.46 | 37.05 | -291.50 | 787.00 | -565.00
B | 256 | 2543.00 | -2343.00 | -481.00 | -570.00 | 22.16 | 36.72 | 397.50 | 1304.00 | -109.00
C | 287 | 1466.00 | -3420.00 | -1558.00 | -570.00 | 16.73 | 34.49 | -1077.50 | 400.00 | -1013.00
D | 316 | 2392.00 | -2494.00 | -632.00 | -570.00 | 14.52 | 37.34 | -224.50 | 1326.00 | -87.00
ABCD | 103 | 2590.00 | -2296.00 | -434.00 | -570.00 | 16.29 | 41.75 | 1441.00 | 1351.00 | 10.00
B_puro | 183 | 2595.00 | -2291.00 | -429.00 | -325.00 | 12.91 | 38.25 | 1063.00 | 1356.00 | 230.00

DD es el máximo retroceso porcentual entre cierres, sin medir la caída intraposición. Win es el porcentaje de operaciones netas positivas, distinto del acierto predictivo. Estrés duplica costes manteniendo las operaciones. SinDia y sinTres restan las mejores jornadas de la propia cartera. Se reproducen V5-B y C_media y se compara contra los flujos archivados de V8 ABCD. Crudo y C_media coinciden en estas fechas.

### Las dieciséis políticas

modelo | ops | neto | peor | DD | win | estres | bruto | spread | comision
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Crudo | 330 | 1937.00 | -570.00 | 16.21 | 36.67 | -791.50 | 4665.50 | 1880.50 | 848
A | 224 | 1853.00 | -570.00 | 15.46 | 37.05 | -291.50 | 3997.50 | 1568.50 | 576
B | 256 | 2543.00 | -570.00 | 22.16 | 36.72 | 397.50 | 4688.50 | 1475.50 | 670
AB | 77 | 3472.00 | -570.00 | 10.12 | 54.55 | 2565.50 | 4378.50 | 728.50 | 178
C | 287 | 1466.00 | -570.00 | 16.73 | 34.49 | -1077.50 | 4009.50 | 1785.50 | 758
AC | 217 | 1062.00 | -570.00 | 24.62 | 35.94 | -1056.00 | 3180.00 | 1528.00 | 590
BC | 214 | 1589.00 | -570.00 | 23.60 | 35.51 | -362.50 | 3540.50 | 1351.50 | 600
ABC | 99 | 2939.00 | -570.00 | 14.07 | 43.43 | 1815.50 | 4062.50 | 867.50 | 256
D | 316 | 2392.00 | -570.00 | 14.52 | 37.34 | -224.50 | 5008.50 | 1812.50 | 804
AD | 234 | 1610.00 | -570.00 | 15.46 | 36.75 | -596.00 | 3816.00 | 1606.00 | 600
BD | 257 | 2725.00 | -570.00 | 20.88 | 37.35 | 582.00 | 4868.00 | 1471.00 | 672
ABD | 99 | 3378.00 | -570.00 | 13.34 | 49.49 | 2326.50 | 4429.50 | 829.50 | 222
CD | 285 | 1692.00 | -570.00 | 16.73 | 35.09 | -853.00 | 4237.00 | 1791.00 | 754
ACD | 219 | 1704.00 | -570.00 | 22.05 | 36.53 | -459.50 | 3867.50 | 1567.50 | 596
BCD | 219 | 2294.00 | -570.00 | 23.63 | 35.62 | 297.00 | 4291.00 | 1385.00 | 612
ABCD | 103 | 2590.00 | -570.00 | 16.29 | 41.75 | 1441.00 | 3739.00 | 883.00 | 266

### Prueba restringida a los 103 horarios de V5-B

Aplicar la misma predicción a la puerta original permite separar la decisión económica de ampliar el universo. Mismo entrenamiento y contratos. Reconstrucción auxiliar desde las decisiones registradas por LEAN en la unión.

modelo | ops | neto | vsV5 | peor | DD | win | estres
--- | --- | --- | --- | --- | --- | --- | ---
Crudo | 103 | 4886.00 | 0.00 | -202.00 | 3.70 | 44.66 | 3904.50
A | 86 | 4172.00 | -714.00 | -202.00 | 3.70 | 45.35 | 3297.50
B | 92 | 3822.00 | -1064.00 | -202.00 | 3.70 | 43.48 | 2969.50
C | 99 | 4857.00 | -29.00 | -202.00 | 3.70 | 45.45 | 3890.00
D | 103 | 4886.00 | 0.00 | -202.00 | 3.70 | 44.66 | 3904.50
ABCD | 40 | 2610.00 | -2276.00 | -202.00 | 3.75 | 50.00 | 2119.50
B_puro | 56 | 2176.00 | -2710.00 | -202.00 | 4.11 | 42.86 | 1660.50

### Cómo se forma la diferencia

contraste | comunes | delta_comun | nuevas | ganan | neto_nuevas | eliminadas | ganadoras | perdedoras | sacrifica | evita
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Crudo vs V5-B | 103 | 0.00 | 227 | 75 | -2949.00 | 0 | 0 | 0 | 0.00 | -0.00
A vs V5-B | 86 | 0.00 | 138 | 44 | -2319.00 | 17 | 7 | 10 | 1081.00 | 367.00
B vs V5-B | 92 | 0.00 | 164 | 54 | -1279.00 | 11 | 6 | 5 | 1359.00 | 295.00
C vs V5-B | 99 | 0.00 | 188 | 54 | -3391.00 | 4 | 1 | 3 | 50.00 | 21.00
D vs V5-B | 103 | 0.00 | 213 | 72 | -2494.00 | 0 | 0 | 0 | 0.00 | -0.00
ABCD vs V5-B | 40 | 0.00 | 63 | 23 | -20.00 | 63 | 26 | 37 | 4165.00 | 1889.00
ABCD vs Crudo | 103 | 0.00 | 0 | 0 | 0.00 | 227 | 78 | 149 | 7146.00 | 7799.00
ABCD vs V8 | 43 | 274.00 | 60 | 22 | 285.00 | 65 | 24 | 41 | 3243.00 | 2250.00
B_puro vs V5-B | 56 | 0.00 | 127 | 46 | 419.00 | 47 | 22 | 25 | 4113.00 | 1403.00

Comunes se refiere al horario. V8 puede tener una estructura diferente en el mismo horario. Ganadoras y perdedoras corresponden a las eliminadas. En V9 combinada frente a V5-B hay 63 nuevas, 63 eliminadas y 40 comunes.

## Pronóstico económico

Sobre todas las opciones ejecutables de la unión con salida exacta a 60 minutos, incluso las que cada regla rechazó. MAE y RMSE miden el error absoluto medio y el error cuadrático medio en su raíz, en USD por estructura. Sesgo es previsión menos resultado. Acierto compara el signo neto previsto con el realizado, con el cero clasificado como no positivo. Los totales previstos no son saldos y no incluyen el filtro de cada política.

modelo | n | MAE | RMSE | sesgo | acierto | previsto | real | positivas | neto_positivas
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Crudo | 330 | 89.16 | 147.77 | 9.62 | 36.67 | 5113.13 | 1937.00 | 330 | 1937.00
A | 330 | 87.09 | 148.30 | 6.59 | 45.76 | 4111.33 | 1937.00 | 224 | 1853.00
B | 330 | 87.86 | 149.23 | 7.98 | 42.73 | 4570.25 | 1937.00 | 256 | 2543.00
C | 330 | 89.74 | 147.91 | 9.49 | 36.36 | 5069.24 | 1937.00 | 287 | 1466.00
D | 330 | 89.26 | 147.77 | 9.93 | 39.09 | 5213.37 | 1937.00 | 316 | 2392.00
ABCD | 330 | 86.53 | 150.32 | 0.72 | 58.18 | 2173.42 | 1937.00 | 103 | 2590.00
B_puro | 330 | 92.28 | 155.93 | 6.33 | 50.30 | 4027.41 | 1937.00 | 183 | 2595.00

Cobertura de los ajustes en 330 casos con salida exacta: A 320,B 319,C 302,D 257. En B_activo el error bid_MAE compara precio previsto y bid conjunto observado en dólares. Para el modelo estructural es el bid implícito calculado sumando ask de selección y comisiones al EV. El beneficio realizado usa el ask real del minuto siguiente. El error monetario de A, C y D tiene sentido como error neto. Esas correcciones no modelan explícitamente un bid.

modelo | n | bid_MAE | MAE | sesgo | acierto
--- | --- | --- | --- | --- | ---
Crudo | 319 | 83.23 | 82.26 | 15.92 | 35.74
B | 319 | 82.29 | 80.92 | 14.22 | 42.01
B_puro | 319 | 87.56 | 85.49 | 12.52 | 49.84

Comparación homogénea de contratos y fechas. V8_comun contiene solo contratos idénticos con predicción V8 ABCD observable y cierre a 60 minutos en ambas. Es una muestra seleccionada por V8. A los rechazos sin predicción disponible no se les asigna un valor.

muestra | modelo | n | MAE | sesgo | acierto | previsto | real
--- | --- | --- | --- | --- | --- | --- | ---
V5-B | Crudo | 103 | 110.27 | -24.39 | 44.66 | 2374.23 | 4886.00
V5-B | ABCD | 103 | 114.77 | -30.11 | 55.34 | 1784.84 | 4886.00
Extras | Crudo | 227 | 79.58 | 25.06 | 33.04 | 2738.90 | -2949.00
Extras | ABCD | 227 | 73.73 | 14.70 | 59.47 | 388.58 | -2949.00
V8_comun | Crudo | 63 | 121.18 | -29.77 | 49.21 | 1457.70 | 3333.00
V8_comun | ABCD | 63 | 128.55 | -24.80 | 52.38 | 1770.59 | 3333.00
V8_comun | V8 | 63 | 120.51 | -27.51 | 49.21 | 1599.70 | 3333.00
call | Crudo | 132 | 86.04 | 21.58 | 37.88 | 2092.03 | -756.00
call | ABCD | 132 | 80.59 | 13.42 | 61.36 | 1015.95 | -756.00
put | Crudo | 104 | 110.32 | -16.74 | 47.12 | 1830.14 | 3571.00
put | ABCD | 104 | 113.52 | -25.70 | 52.88 | 898.32 | 3571.00
strangle | Crudo | 94 | 70.13 | 22.01 | 23.40 | 1190.96 | -878.00
strangle | ABCD | 94 | 65.03 | 12.10 | 59.57 | 259.15 | -878.00

## Robustez

year | V5-B | V8 | Crudo | A | B | C | D | ABCD | B_puro
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
2022 | 754.00 | -57.00 | 2620.00 | 2682.00 | 2639.00 | 2657.00 | 2719.00 | 2457.00 | 2639.00
2023 | 1971.00 | 1083.00 | -485.00 | -581.00 | -1277.00 | -853.00 | -216.00 | -1159.00 | -526.00
2024 | 1818.00 | 1690.00 | 511.00 | 178.00 | 1056.00 | 528.00 | 513.00 | 1338.00 | 509.00
2025 | -151.00 | -42.00 | -420.00 | -281.00 | -134.00 | -537.00 | -335.00 | 182.00 | 108.00
2026 | 494.00 | 350.00 | -289.00 | -145.00 | 259.00 | -329.00 | -289.00 | -228.00 | -135.00

Intervalos simultáneos aproximados al 95 % de 263 contrastes mediante el máximo error estandarizado en 50.000 remuestreos de 60 bloques mensuales comunes, último mes parcial. El cambio MAE favorece la nueva política si es negativo. Los cambios monetarios positivos la favorecen. Cada efecto promedia ocho pares sobre la unión. SinDia y sinTres restan los días que más favorecieron a la diferencia. La corrección no cubre la selección histórica entre versiones.

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres
--- | --- | --- | --- | --- | --- | ---
ABCD vs Cash | neto | 2590.00 | -6344.11 | 11524.11 | 1351.00 | 10.00
ABCD vs Cash | estres | 1441.00 | -7131.19 | 10013.19 | 247.50 | -1024.50
ABCD vs Crudo | neto | 653.00 | -4783.06 | 6089.06 | 374.00 | -114.00
ABCD vs Crudo | estres | 2232.50 | -3104.14 | 7569.14 | 1937.00 | 1412.00
ABCD vs V5-B | neto | -2296.00 | -10758.33 | 6166.33 | -2859.00 | -3860.00
ABCD vs V5-B | estres | -2463.50 | -10707.74 | 5780.74 | -3012.00 | -3961.50
ABCD vs V8 | neto | -434.00 | -8462.78 | 7594.78 | -997.00 | -1998.00
ABCD vs V8 | estres | -508.00 | -8322.75 | 7306.75 | -1056.50 | -2006.00
ABCD vs Crudo | MAE | -2.62 | -10.97 | 5.72 | — | —
ABCD vs V5-B | MAE | 4.49 | -11.76 | 20.74 | — | —
ABCD vs V8 | MAE | 8.04 | -17.76 | 33.85 | — | —
V5-B vs Cash | neto | 4886.00 | -2224.49 | 11996.49 | 3647.00 | 2295.00
V5-B vs Cash | estres | 3904.50 | -2896.32 | 10705.32 | 2711.00 | 1426.50
V8 vs Cash | neto | 3024.00 | -3092.55 | 9140.55 | 1785.00 | 648.00
V8 vs Cash | estres | 1949.00 | -3949.81 | 7847.81 | 755.50 | -351.50
Efecto A | neto | 246.25 | -2120.26 | 2612.76 | 127.75 | -66.88
Efecto A | estres | 972.25 | -1310.88 | 3255.38 | 847.75 | 635.12
Efecto A | MAE | -2.13 | -5.52 | 1.26 | — | —
Efecto B | neto | 976.75 | -2199.99 | 4153.49 | 787.75 | 452.75
Efecto B | estres | 1801.50 | -1339.32 | 4942.32 | 1575.50 | 1201.75
Efecto B | MAE | -1.27 | -6.65 | 4.11 | — | —
Efecto C | neto | -571.75 | -2219.60 | 1076.10 | -727.00 | -881.00
Efecto C | estres | -527.88 | -2162.98 | 1107.23 | -680.12 | -829.19
Efecto C | MAE | 0.54 | -0.72 | 1.80 | — | —
Efecto D | neto | 190.50 | -583.29 | 964.29 | 47.00 | -50.75
Efecto D | estres | 164.25 | -588.00 | 916.50 | 24.00 | -70.94
Efecto D | MAE | 0.31 | -0.07 | 0.69 | — | —

Comparaciones con límite inferior positivo en estrés frente a V5-B: ninguna. El análisis de las 227 adicionales y la selección de NVDA ya estaban informados por pruebas anteriores. Todo resultado es retrospectivo.

## Juez adversarial

**Fallo definitivo V9. Rechazar adopción. Mantener V5-B como referencia experimental.**

ABCD gana 2.590 USD frente a 4.886 de V5-B y 3.024 de V8. Agrava el drawdown del 3,70 % al 16,29 %. Sin sus tres mejores jornadas conserva apenas 10 USD.

**AB es la alternativa más interesante**, con 3.472 USD, pero tampoco supera V5-B. Su acierto predictivo del 65,45 % apenas excede el 63,33 % de pronosticar siempre resultado no positivo. ABCD alcanza 58,18 %. El acierto operativo de AB es distinto, 54,55 %.

El MAE monetario de AB mejora de 89,16 a 85,65 USD en la unión, sin significación ajustada, y empeora sobre las 103 oportunidades originales.

**Reserva decisiva.** las diez operaciones iniciales sin historial aportaron 2.126 USD. Excluyéndolas, AB gana 1.346 y ABCD 464, este último pierde 514 bajo estrés.

Ninguna variante demuestra ventaja incremental generalizable. AB merece seguimiento prospectivo, sin recalibración retrospectiva.


## Control de ejecución

Carteras independientes con 10.000 USD iniciales, un contrato por pata, prima y comisión de entrada hasta 1.000 USD. Minutos 10:15, 12:15 y 14:15 de Nueva York. Ask del minuto siguiente, venta al bid a partir del minuto 60 desde la señal. Un dólar por contrato y lado. Precios de minuto con tamaño y control de horquilla en la compra. Contabilidad simulada en LEAN, cero órdenes nativas. No se garantiza prioridad, sincronía real de las patas, ausencia de impacto o reproducción en broker.

De 3730 orígenes, 503 quedaron sin origen utilizable por diferencia de contadores (sin desglose de falta de cadena o cotización), 192 no pasaron el control de puntas y 384 excedieron el presupuesto. Se valoraron 2651 estructuras incluyendo oportunidades fuera de la unión. Quedaron 2631 etiquetas ejecutables de 60 minutos para los ajustes posteriores. No entraron 19 por cotización o presupuesto, 1 ejemplos de aprendizaje sin bid exacto y 0 cierres diferidos en la unión. De 331 candidatos de la unión en t, 1 no se pudieron comprar. No se imputan resultados a esos casos. Caja mínima de las carteras 9784.00 USD.

- Huella de predicción V5-B p3095415327571433
- Protocolo SHA-256 373dd1d23ebfa27bae6df37557e3b683f25162a4fb7c3786c6a1b9b6a0787943
- Código principal SHA-256 14ac681828fd407ffcd3f641c6d84b51a26ee202e4d4f7d656afef87b6e35f13
- Traza de la simulación SHA-256 6c53d77d57ebddda553ba53d0b62ab5501a8aa383532aaa02d4e6c8adbde00fe

Reproducción local desde la carpeta superior con numpy, pandas, la carpeta anterior V8 y los archivos de QC guardados. Ejecutar `python -B -X utf8 informe.py V9`, `python -B -X utf8 grafico.py` y `python -B -X utf8 verificar.py`.

[Comparación](comparacion.csv) · [Predicción](prediccion.csv) · [Cinta](cinta.csv) · [Ejecuciones simuladas](operaciones.csv) · [Pares con V8](pareadasV8.csv) · [Entrenamiento](entrenamiento.csv) · [Fallos de entrada](no_ejecutadas.csv) · [Intervalos](intervalos.csv) · [Conciliación](conciliacion.csv)
