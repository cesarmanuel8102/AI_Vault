# NVDA · Matrix Specialist V8

## Hipótesis principal

Con 10.000 USD iniciales, ABCD cerró 108 operaciones, +3,024.00 USD netos y +1,949.00 con costes dobles. Diferencia de -1,862.00 USD respecto de V5-B y +2,723.00 respecto de V7 combinada. El efectivo sin remunerar dejó cero. Son acumulados desde enero de 2022 al 28 de diciembre de 2026.

**Resultado económico.** Mantener V5-B como referencia experimental. Ninguna de las 15 variantes V8 ni los tres controles superó sus 4.886 USD. El saldo final de ABCD fue 13.024 USD, frente a 14.886 de V5-B y 10.000 en efectivo. El drawdown entre cierres aumentó 3,17 puntos porcentuales y la peor pérdida empeoró 17 USD. Entre 2025 y 2026, V8 aportó 308 USD frente a 343 de V5-B.

**¿Dónde se perdieron 1.862 USD?** El [registro de diferencias](atribucion.csv) permite separar tres vías que suman exactamente el deterioro.

- Las 20 entradas exclusivas de V8 ganaron en cinco casos y perdieron 774 USD en conjunto. Ya perdían 576,50 al valorar al punto medio. La horquilla costó 137,50 y las comisiones 60.
- Las 15 entradas eliminadas sumaban 343 USD a favor de V5-B. V8 evitó pérdidas por 335 y sacrificó ganancias por 678.
- En las 88 oportunidades compartidas, cambiar de estructura restó 745 USD. En 25 cambió el tipo y en cuatro más cambió el contrato. Por ejemplo, el 1 de septiembre de 2023 a las 10:15 de Nueva York, V5-B eligió un strangle que ganó 150 USD y V8 una call que perdió 219. [Transiciones](transiciones.csv).

**Más frecuencia.** C_media conservó las 103 entradas originales y añadió 227. Para esas 227 el modelo estimó en conjunto unos +2.739 USD después de costes al decidir. Cerraron con −1.202 USD a precio medio, −582 de comisiones y −1.165 por horquilla, total −2.949. El error entre expectativa y resultado incluye el paso del minuto de selección al minuto de compra y los errores del modelo. Incluso con fricción cero al punto medio, esas entradas adicionales habrían reducido el beneficio de la muestra. No se debe extrapolar ese resultado como certeza a otra ventana.

**Selección de contratos.** D cambió cinco de las 103 estructuras. La mejora estimada de valor esperado en conjunto era 9,86 USD, frente a una diferencia realizada de −51 USD. La restricción adicional de prima y delta reprodujo el resultado de V5-B. Hay pocos pares para juzgar el criterio de ordenación.

**Interpretación.** El resultado histórico de los 44 strangles de V8 (+1.552 USD) no prueba que convenga forzar más strangles. Los 11 cambios de call o put a strangle costaron 913 USD en fechas comunes. Esta comparación evita confundir el instrumento con las oportunidades en las que se utiliza.

**Pronóstico.** El acierto de dirección bajó del 51,80 % al 51,47 % sobre el mismo universo, 12 aciertos menos. Intervalo simultáneo del 95 % para el cambio de −2,91 a +2,27 puntos porcentuales. El error de magnitud pasó de 37,769 a 37,733 pb. El valor de la mejora es incierto y no compensa la caída económica. El intervalo del neto incremental de ABCD contra V5-B va de −4.581 a +857 USD. La prueba tampoco permite garantizar que V5-B supere al efectivo a futuro.


[Gráfico interactivo](NVDA_V8.html) · [QC V8R](https://www.quantconnect.com/project/41934116/9b67062c90950de4a3429bc280112543) · [V7R](https://www.quantconnect.com/project/41910335/496939c4d9f0d2dca3b5cd7e37a00914) · [Protocolo](../PROTOCOLO.md) · [Debate](../COMITE.md) · [Revisión previa](../REVISION.md) · [Fuentes](../FUENTES.md)

## Qué se probó

A corrige las probabilidades con errores previos de NVDA en 50 situaciones parecidas por compresión y volumen. B aprende cómo cambia la dirección después de extensión y pérdida de velocidad. C compara el desplazamiento mediano con el precio de compra del straddle ajustado a una hora. D cambia strike o vencimiento según el beneficio esperado en dólares, con tope de prima del original.

Se conservan los horarios de Nueva York 10:15, 12:15 y 14:15. A y B se ajustan con pronósticos de trimestres anteriores a partir de 2022. Durante el arranque, el brazo que carece de historial suficiente conserva el pronóstico previo. La prueba mide anticipación a 60 minutos y no adelanta los horarios de entrada.

## Referencias y controles

Neto, peor operación y estrés en dólares. DD en porcentaje entre cierres. Win es el porcentaje de operaciones netas positivas. Signo es el acierto sobre la dirección de NVDA a una hora en el subconjunto de cada brazo, que incluye strangles. No deben confundirse. V2 y V3-D proceden del panel previo. La columna ABCD sin prefijo corresponde a V8.

modelo | ops | neto | peor | DD | win | signo | estres
--- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 3248.00 | -352.00 | 3.39 | 46.75 | 61.04 | 2597.50
V3-D | 118 | 4192.00 | -352.00 | 5.27 | 42.37 | 54.24 | 3064.00
V5-B | 103 | 4886.00 | -202.00 | 3.70 | 44.66 | 58.25 | 3904.50
V7 ABCD | 30 | 301.00 | -147.00 | 3.01 | 40.00 | 53.33 | 41.00
A | 124 | 2803.00 | -352.00 | 7.57 | 41.13 | 50.00 | 1579.50
B | 88 | 3683.00 | -202.00 | 4.44 | 45.45 | 57.95 | 2753.00
C | 96 | 4074.00 | -202.00 | 3.95 | 43.75 | 57.29 | 3164.00
D | 103 | 4835.00 | -202.00 | 3.71 | 44.66 | 58.25 | 3866.00
ABCD | 108 | 3024.00 | -219.00 | 6.87 | 41.67 | 51.85 | 1949.00
C_media | 330 | 1937.00 | -570.00 | 16.21 | 36.67 | 53.94 | -791.50
D_ratio | 103 | 4031.00 | -216.00 | 3.20 | 40.78 | 58.25 | 3211.50
D_pareado | 103 | 4886.00 | -202.00 | 3.70 | 44.66 | 58.25 | 3904.50

## Calidad del pronóstico sobre horarios comunes

modelo | n | signo | Brier | Brier4 | MAE_pb | MAE_media | lado_cambia
--- | --- | --- | --- | --- | --- | --- | ---
V5-B | 3730.00000 | 51.79625 | 0.25221 | 0.56298 | 37.76896 | 38.18830 | 0.00000
A | 3730.00000 | 52.06434 | 0.25380 | 0.56603 | 37.74039 | 38.27239 | 879.00000
B | 3730.00000 | 51.52815 | 0.25106 | 0.56087 | 37.76896 | 38.18830 | 939.00000
AB | 3730.00000 | 51.47453 | 0.25232 | 0.56326 | 37.73307 | 38.27011 | 1487.00000

Signo en porcentaje. Menos error Brier es mejor. Brier4 distingue subida y bajada a cada lado del umbral absoluto de 150 pb. Los errores de magnitud son en puntos básicos, con mediana y con media. A tuvo vecinos suficientes en 3544 horarios. B tuvo regresión y variables disponibles en 1394 de 1568 casos direccionales. El straddle se incorporó en 3215 y el desplazamiento posterior superó su referencia al medio en 865. C y D heredan las probabilidades. El error de duración permanece en 6,72 min, sin cambio de modelo temporal.

Diferencias frente a V5-B en los 3.730 pronósticos. Signo en fracción. Los intervalos consideran en conjunto los contrastes registrados.

contraste | metrica | cambio | inf95 | sup95
--- | --- | --- | --- | ---
A vs V5-B | Brier | 0.001584 | 0.000004 | 0.003163
A vs V5-B | signo | 0.002681 | -0.015523 | 0.020885
A vs V5-B | MAE_pb | -0.028574 | -0.160573 | 0.103425
A vs V5-B | Brier4 | 0.003048 | -0.000334 | 0.006431
A vs V5-B | MAE_media | 0.084096 | -0.109911 | 0.278103
B vs V5-B | Brier | -0.001154 | -0.003830 | 0.001522
B vs V5-B | signo | -0.002681 | -0.023841 | 0.018479
B vs V5-B | MAE_pb | 0.000000 | 0.000000 | 0.000000
B vs V5-B | Brier4 | -0.002113 | -0.007215 | 0.002989
B vs V5-B | MAE_media | 0.000000 | 0.000000 | 0.000000
AB vs V5-B | Brier | 0.000106 | -0.002867 | 0.003078
AB vs V5-B | signo | -0.003217 | -0.029093 | 0.022658
AB vs V5-B | MAE_pb | -0.035890 | -0.169156 | 0.097376
AB vs V5-B | Brier4 | 0.000279 | -0.005736 | 0.006294
AB vs V5-B | MAE_media | 0.081811 | -0.112841 | 0.276463

## Comparación de todas las carteras

modelo | ops | win | neto | vsV5 | peor | DD | estres | sinDia | sinTres | fallan
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 103 | 44.66 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 3647.00 | 2295.00 | 0
A | 124 | 41.13 | 2803.00 | -2083.00 | -352.00 | 7.57 | 1579.50 | 1564.00 | 427.00 | 1
B | 88 | 45.45 | 3683.00 | -1203.00 | -202.00 | 4.44 | 2753.00 | 2444.00 | 1363.00 | 1
AB | 117 | 42.74 | 3250.00 | -1636.00 | -222.00 | 6.85 | 2054.50 | 2011.00 | 874.00 | 2
C | 96 | 43.75 | 4074.00 | -812.00 | -202.00 | 3.95 | 3164.00 | 2835.00 | 1483.00 | 0
AC | 116 | 40.52 | 2637.00 | -2249.00 | -352.00 | 7.68 | 1513.00 | 1398.00 | 261.00 | 1
BC | 83 | 44.58 | 2947.00 | -1939.00 | -202.00 | 4.73 | 2081.50 | 1708.00 | 751.00 | 1
ABC | 108 | 41.67 | 2999.00 | -1887.00 | -222.00 | 6.95 | 1899.50 | 1760.00 | 623.00 | 2
D | 103 | 44.66 | 4835.00 | -51.00 | -202.00 | 3.71 | 3866.00 | 3596.00 | 2244.00 | 0
AD | 124 | 41.13 | 2805.00 | -2081.00 | -352.00 | 7.61 | 1601.50 | 1566.00 | 429.00 | 1
BD | 88 | 45.45 | 3647.00 | -1239.00 | -202.00 | 4.45 | 2732.00 | 2408.00 | 1327.00 | 1
ABD | 117 | 42.74 | 3275.00 | -1611.00 | -219.00 | 6.77 | 2104.00 | 2036.00 | 899.00 | 2
CD | 96 | 43.75 | 4023.00 | -863.00 | -202.00 | 3.96 | 3125.50 | 2784.00 | 1432.00 | 0
ACD | 116 | 40.52 | 2639.00 | -2247.00 | -352.00 | 7.72 | 1535.00 | 1400.00 | 263.00 | 1
BCD | 83 | 44.58 | 2921.00 | -1965.00 | -202.00 | 4.75 | 2068.00 | 1682.00 | 725.00 | 1
ABCD | 108 | 41.67 | 3024.00 | -1862.00 | -219.00 | 6.87 | 1949.00 | 1785.00 | 648.00 | 2
C_media | 330 | 36.67 | 1937.00 | -2949.00 | -570.00 | 16.21 | -791.50 | 871.00 | -542.00 | 1
D_ratio | 103 | 40.78 | 4031.00 | -855.00 | -216.00 | 3.20 | 3211.50 | 2792.00 | 1651.00 | 0
D_pareado | 103 | 44.66 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 3647.00 | 2295.00 | 0

Cash al 0 %. C_media compara la media frente al punto medio del straddle. D_ratio maximiza rendimiento estimado sobre desembolso. D_pareado exige además prima y delta monetaria absoluta dentro del 10 % de la referencia al decidir. Todas las reglas de D exigen desembolso no superior al original en selección y entrada. Las sensibilidades pueden variar durante el siguiente minuto. La mínima caja de todas las carteras fue de 9,644.00 USD.

## Descomposición

contraste | n_par | cambian | lado | delta_par | extra | neto_extra | excluidas | ganadoras_excluidas | ganancia_sacrificada | perdida_evitada
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
A vs V5-B | 95 | 12 | 12 | -772.00 | 29 | -1127.00 | 8 | 3 | 439.00 | 255.00
B vs V5-B | 88 | 21 | 21 | -788.00 | 0 | 0.00 | 15 | 6 | 745.00 | 330.00
C vs V5-B | 96 | 0 | 0 | 0.00 | 0 | 0.00 | 7 | 4 | 919.00 | 107.00
D vs V5-B | 103 | 5 | 0 | -51.00 | 0 | 0.00 | 0 | 0 | 0.00 | -0.00
ABCD vs V5-B | 88 | 29 | 25 | -745.00 | 20 | -774.00 | 15 | 5 | 678.00 | 335.00
C_media vs V5-B | 103 | 0 | 0 | 0.00 | 227 | -2949.00 | 0 | 0 | 0.00 | -0.00
D_ratio vs V5-B | 103 | 66 | 0 | -855.00 | 0 | 0.00 | 0 | 0 | 0.00 | -0.00
D_pareado vs V5-B | 103 | 0 | 0 | 0.00 | 0 | 0.00 | 0 | 0 | 0.00 | -0.00
C vs C_media | 96 | 0 | 0 | 0.00 | 0 | 0.00 | 234 | 79 | 7757.00 | 9894.00
D vs D_ratio | 103 | 61 | 0 | 804.00 | 0 | 0.00 | 0 | 0 | 0.00 | -0.00
D vs D_pareado | 103 | 5 | 0 | -51.00 | 0 | 0.00 | 0 | 0 | 0.00 | -0.00

Cambio neto de ABCD = -745.00 por señales comunes + (-774.00) por nuevas entradas − (+343.00) por excluidas. Cambian incluye cambios de vencimiento, strike o tipo. Los efectos individuales no son sumables porque comparten señales.

modelo | bruto | comision | spread | neto | prima_media | delta_abs | gamma | vega | demora
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 5867.50 | 266 | 715.50 | 4886.00 | 236.64 | 8504.50 | 12.61 | 8.31 | 0
A | 4026.50 | 328 | 895.50 | 2803.00 | 262.62 | 8248.40 | 12.25 | 8.97 | 0
B | 4613.00 | 266 | 664.00 | 3683.00 | 245.56 | 6649.04 | 12.80 | 9.33 | 0
C | 4984.00 | 252 | 658.00 | 4074.00 | 232.15 | 8377.28 | 12.78 | 8.37 | 0
D | 5804.00 | 266 | 703.00 | 4835.00 | 229.12 | 8453.76 | 12.59 | 8.22 | 0
ABCD | 4099.00 | 304 | 771.00 | 3024.00 | 251.42 | 7459.43 | 11.95 | 9.05 | 0
C_media | 4665.50 | 848 | 1880.50 | 1937.00 | 216.07 | 8678.32 | 13.36 | 8.09 | 0
D_ratio | 4850.50 | 266 | 553.50 | 4031.00 | 171.13 | 6143.42 | 11.21 | 7.53 | 0
D_pareado | 5867.50 | 266 | 715.50 | 4886.00 | 236.64 | 8504.50 | 12.61 | 8.31 | 0

Bruto a punto medio. Prima media incluye comisión inicial. Sensibilidades al seleccionar. En estrés se resta nuevamente la comisión y la distancia entre punta y medio, con operaciones congeladas. Demora cuenta salidas posteriores al objetivo de 60 minutos por falta de precio o tamaño.

## Dependencia temporal y focalización

year | V5-B | A | B | C | D | ABCD
--- | --- | --- | --- | --- | --- | ---
2022 | 754.00 | -51.00 | 687.00 | 75.00 | 718.00 | -57.00
2023 | 1971.00 | 967.00 | 1174.00 | 1888.00 | 1956.00 | 1083.00
2024 | 1818.00 | 1583.00 | 1440.00 | 1818.00 | 1818.00 | 1690.00
2025 | -151.00 | -235.00 | 139.00 | -145.00 | -151.00 | -42.00
2026 | 494.00 | 539.00 | 243.00 | 438.00 | 494.00 | 350.00

Cada efecto promedia ocho diferencias emparejadas. Se tomaron 50.000 remuestreos comunes de meses con reposición sobre 60 bloques, el último incompleto. Intervalos aproximados simultáneos del 95 % por máximo estandarizado entre 159 contrastes. SinDia y sinTres suprimen las mejores jornadas del diferencial. No corrigen la reutilización del histórico en investigaciones previas.

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres
--- | --- | --- | --- | --- | --- | ---
V5-B vs Cash | neto | 4886.00 | -1629.50 | 11401.50 | 3647.00 | 2295.00
V5-B vs Cash | estres | 3904.50 | -2325.41 | 10134.41 | 2711.00 | 1426.50
A vs V5-B | neto | -2083.00 | -4721.13 | 555.13 | -2205.00 | -2388.00
A vs V5-B | estres | -2325.00 | -5018.26 | 368.26 | -2451.50 | -2622.00
B vs V5-B | neto | -1203.00 | -3359.53 | 953.53 | -1384.00 | -1681.00
B vs V5-B | estres | -1151.50 | -3296.65 | 993.65 | -1331.00 | -1626.50
C vs V5-B | neto | -812.00 | -3135.43 | 1511.43 | -891.00 | -919.00
C vs V5-B | estres | -740.50 | -2970.64 | 1489.64 | -823.00 | -868.50
D vs V5-B | neto | -51.00 | -185.39 | 83.39 | -66.00 | -66.00
D vs V5-B | estres | -38.50 | -174.55 | 97.55 | -57.00 | -57.00
ABCD vs V5-B | neto | -1862.00 | -4581.29 | 857.29 | -2043.00 | -2383.00
ABCD vs V5-B | estres | -1955.50 | -4707.58 | 796.58 | -2135.00 | -2471.00
ABCD vs Cash | neto | 3024.00 | -2583.72 | 8631.72 | 1785.00 | 648.00
ABCD vs Cash | estres | 1949.00 | -3459.69 | 7357.69 | 755.50 | -351.50
Efecto A | neto | -948.00 | -2826.41 | 930.41 | -1229.50 | -1505.00
Efecto A | estres | -1182.31 | -3053.41 | 688.79 | -1455.31 | -1724.81
Efecto B | neto | -369.50 | -1971.53 | 1232.53 | -545.50 | -857.50
Efecto B | estres | -330.94 | -1926.07 | 1264.20 | -514.19 | -821.69
Efecto C | neto | -490.00 | -1826.49 | 846.49 | -535.50 | -574.50
Efecto C | estres | -407.44 | -1673.16 | 858.29 | -454.69 | -498.19
Efecto D | neto | -13.75 | -137.25 | 109.75 | -28.75 | -46.50
Efecto D | estres | 3.94 | -126.33 | 134.21 | -14.56 | -36.62
C vs C_media | neto | 2137.00 | -5684.22 | 9958.22 | 1567.00 | 960.00
C vs C_media | estres | 3955.50 | -3934.74 | 11845.74 | 3372.00 | 2717.00
D vs D_ratio | neto | 804.00 | -611.99 | 2219.99 | 643.00 | 369.00
D vs D_ratio | estres | 654.50 | -742.77 | 2051.77 | 493.00 | 226.00
D vs D_pareado | neto | -51.00 | -185.39 | 83.39 | -66.00 | -66.00
D vs D_pareado | estres | -38.50 | -174.55 | 97.55 | -57.00 | -57.00

Comparaciones con límite inferior positivo contra V5-B en estrés: ninguna. Cualquier mejora histórica exige confirmación inédita.

## Juez adversarial

**Fallo definitivo V8. Rechazar las cuatro modificaciones. Mantener V5-B como referencia experimental.**

**Capacidad predictiva.** Sobre 3.730 pronósticos, A empeora significativamente el Brier direccional y no mejora el de cuatro categorías. B reduce ligeramente ambos errores, sin significación ajustada. AB tampoco acredita mejora de dirección ni magnitud.

**Rentabilidad.** ABCD obtiene 3.024 USD frente a 4.886 de V5-B. Bajo estrés conserva 1.949 frente a 3.904,50. El drawdown aumenta del 3,70 % al 6,87 %.

- A sacrifica 2.083 USD.
- B sacrifica 1.203 USD.
- C elimina siete operaciones que aportaban 812 USD.
- D cambia cinco estructuras y pierde 51 USD. Con prima y delta restringidas reproduce V5-B.

Ningún aporte marginal acredita superioridad económica ajustada.

**Conclusión.** la réplica confirma reproducibilidad. El histórico reutilizado sigue sin demostrar rentabilidad generalizable. Priorizar validación prospectiva de V5-B.


## Ejecución y trazabilidad

El [primer intento](https://www.quantconnect.com/project/41934116/14edbbcdb55522dd45414e14aecb11c5) falló el primer día de entrenamiento por una referencia al módulo de vencimientos. V8R corrigió la referencia y agregó campos de auditoría. V5-B se reprodujo con las mismas 103 operaciones y huella global de pronósticos. La API de resultados de V8R devolvió solo parte de las estadísticas mensuales. La [réplica de auditoría](https://www.quantconnect.com/project/41934592/5ff0a9951dd894b6e4f0bb90c00678ad) conservó el código de decisión y los módulos. Exportó los 60 meses junto con el SHA-256 del registro económico completo generado en paralelo. Coincidieron el SHA-256 económico y los 200 caracteres conservados de cada uno de los 33 meses visibles en V8R. La serie completa procede de la réplica. Se conciliaron los saldos y riesgos de las 19 carteras. Un contrato por pata, sin superposición, NVDA en bruto. Compras al ask del minuto siguiente y ventas al bid a los 60 minutos desde la señal. Cartera simulada dentro de LEAN a partir de puntas de minuto. Cero órdenes nativas. No mide impacto, prioridad ni simultaneidad real de las patas. No se utilizó broker.

- SHA-256 protocolo 3d5876e2f230423a4a996bfb352638b3fdd8bd7f6235388f6565e341950023b8
- Código QC d16448b0e122eacf6fa1b6d8fb1b1a57c4f0e8c0db1f74309563ea6ddf7dd026
- Traza económica 380ae28b92748dc907aee97eb6b4c53d75c5d6e04f6e726b2b5d6fe0be5d1a83
- Huella de la predicción de referencia p3095415327571433

Desde la carpeta superior, `python -B -X utf8 informe.py V8R` y `python -B -X utf8 grafico.py` reconstruyen la entrega con las trazas guardadas y la carpeta V7. [Panel](panel.csv) · [todas las carteras](comparacion.csv) · [predicción](prediccion.csv) · [operaciones](operaciones.csv) · [exclusiones de ejecución](exclusiones.csv) · [pares](cambios.csv) · [intervalos](intervalos.csv) · [conciliación](conciliacion.csv).
