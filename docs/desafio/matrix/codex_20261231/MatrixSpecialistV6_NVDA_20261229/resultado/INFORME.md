# Matrix Specialist V6 · NVDA
[Simulación LEAN](https://www.quantconnect.com/project/41909116/44a17128bf16ccfbfc0b13187e1574a4) · [Referencia V5](https://www.quantconnect.com/project/41907996/99ca074641b798d327bcc35c15f7f972) · [Protocolo congelado](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Segunda revisión](../REVISION.md) · [Fuentes](../FUENTES.md)

## Decisión
**Fallo definitivo V6. Rechazar adopción.** ABCD perdió 259 USD frente a los 4.886 ganados por V5-B. Bajo estrés pierde 333,50 USD. Ninguna hipótesis acredita mejora económica marginal ajustada.

- **A.** Mejora significativamente el Brier de expansión de IV, pero excluye 93 operaciones y sacrifica 4.265 USD netos. Conservar como predictor auxiliar.
- **B.** Las griegas no superan la revaloración completa.
- **C.** No modifica ninguna decisión. En 69 pares equivalentes, crédito supera significativamente a débito por 605 USD, explicados casi íntegramente por menores horquillas. Ambos pierden dinero.
- **D.** Empeora significativamente dirección probabilística y magnitud. Auditar resultados corporativos, activos en 3.457 de 3.730 observaciones, y shock sectorial nunca habilitado.

**Siguiente paso.** El juez recomienda congelar V5-B para validación prospectiva y auditar clasificación de noticias y costes ejecutables. La réplica demuestra reproducibilidad sobre estos datos. La generalización y rentabilidad futura quedan pendientes.

## Interpretación de los controles
- La regla de pronosticar siempre expansión acierta 61,58 %. La frecuencia histórica horaria alcanza 72,24 %, a medio punto porcentual del signo de V5-B. El Brier de A mejora 0,00678 sobre la frecuencia horaria, con banda simultánea de 0,00090 a 0,01267. La información estadística no justificó el veto. A eliminó las tres operaciones más rentables del control.
- B elevó la tasa de operaciones rentables pero excluyó ganancias de 5.526 USD por pérdidas evitadas de 2.224. V5-B capturó los movimientos grandes aun cuando la probabilidad de pérdida individual era alta.
- C no cambió las decisiones de compra. Los controles mecánicos sí operaron verticales, con exposiciones al vencimiento equivalentes. El crédito dejó 723,50 USD al medio y el débito 720. Ambos pagaron 276 USD en comisiones y las horquillas restaron 600,50 y 1.202 USD respectivamente. La diferencia neta fue de 605 USD, con banda ajustada de 125 a 1.085 USD. Hay un cierre de crédito con precio fuera del intervalo contractual. Se mantuvo la punta adversa sin recortar la pérdida. Sin una cotización histórica del paquete completo, el coste real sigue indeterminado.
- D añadió 69 entradas que dejaron −1.135 USD, excluyó 36 que aportaban 1.493 USD y sustituyó 21 vehículos con una mejora de 387 USD. El incremento de acierto de signo de 0,43 puntos porcentuales tiene un intervalo ajustado de −2,41 a +3,27 puntos. No se puede afirmar que mejore la dirección.
- En V5-B el resultado de 2025 fue −151 USD y el de 2026 +494 USD. La concentración en un histórico ya seleccionado y el intervalo frente al efectivo que incluye cero impiden considerarlo validado. Evitar seleccionar otra combinación por su máximo histórico.



## Resultados en USD
21 carteras independientes de 10.000 USD. Simulación contable dentro de QC, sin órdenes nativas. Precios de minuto observados con tamaño, entrada a la punta contraria en t+1, cierre en t+60 o siguiente punta válida. Historial explorado de enero de 2022 al 28 de diciembre de 2026 tras dos años de entrenamiento inicial, reajustado trimestralmente. ABCD aporta -5145.00 frente a V5-B, -4451.00 frente a V3-D y -3507.00 frente a V2. Efectivo al 0 %.

A filtra vega positiva por expansión probable. B veta si las griegas pronostican más del 50 % de probabilidad de perder. C compara cada dirección con vender un vertical protegido. D permite al especialista modificar su pronóstico según el régimen. Los controles Reval, Credito y Debito aíslan la regla de pérdida con valoración completa y la exposición equivalente de los verticales.

modelo | ops | neto | vsV5 | peor | DD | win | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 3248.00 | -1638.00 | -352.00 | 3.39 | 46.75 | 2597.50 | 2470.00 | 1333.00
V3-D | 118 | 4192.00 | -694.00 | -352.00 | 5.27 | 42.37 | 3064.00 | 2953.00 | 1601.00
V5-B | 103 | 4886.00 | 0.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 3647.00 | 2295.00
A | 10 | 621.00 | -4265.00 | -113.00 | 2.04 | 30.00 | 551.00 | 58.00 | -245.00
B | 31 | 1584.00 | -3302.00 | -202.00 | 2.80 | 48.39 | 1277.00 | 806.00 | 3.00
AB | 3 | 428.00 | -4458.00 | -113.00 | 1.28 | 33.33 | 393.00 | -135.00 | -135.00
C | 103 | 4886.00 | 0.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 3647.00 | 2295.00
AC | 10 | 621.00 | -4265.00 | -113.00 | 2.04 | 30.00 | 551.00 | 58.00 | -245.00
BC | 31 | 1584.00 | -3302.00 | -202.00 | 2.80 | 48.39 | 1277.00 | 806.00 | 3.00
ABC | 3 | 428.00 | -4458.00 | -113.00 | 1.28 | 33.33 | 393.00 | -135.00 | -135.00
D | 136 | 2645.00 | -2241.00 | -233.00 | 7.23 | 35.29 | 1397.00 | 1406.00 | 123.00
AD | 21 | -304.00 | -5190.00 | -92.00 | 3.85 | 19.05 | -462.00 | -547.00 | -665.00
BD | 65 | 328.00 | -4558.00 | -233.00 | 5.41 | 33.85 | -225.00 | -450.00 | -998.00
ABD | 10 | -259.00 | -5145.00 | -92.00 | 3.40 | 20.00 | -333.50 | -343.00 | -377.00
CD | 136 | 2645.00 | -2241.00 | -233.00 | 7.23 | 35.29 | 1397.00 | 1406.00 | 123.00
ACD | 21 | -304.00 | -5190.00 | -92.00 | 3.85 | 19.05 | -462.00 | -547.00 | -665.00
BCD | 65 | 328.00 | -4558.00 | -233.00 | 5.41 | 33.85 | -225.00 | -450.00 | -998.00
ABCD | 10 | -259.00 | -5145.00 | -92.00 | 3.40 | 20.00 | -333.50 | -343.00 | -377.00
Reval | 30 | 1592.00 | -3294.00 | -202.00 | 2.73 | 50.00 | 1288.50 | 814.00 | 11.00
Credito | 69 | -153.00 | -5039.00 | -151.00 | 3.31 | 52.17 | -1029.50 | -255.00 | -408.00
Debito | 69 | -758.00 | -5644.00 | -146.00 | 8.74 | 40.58 | -2236.00 | -835.00 | -959.00

DD máximo entre cierres y acierto económico (win) en %. Estrés duplica comisiones y fricciones frente al medio sobre las mismas operaciones. sinDia y sinTres quitan mejores jornadas propias. Consultar las diferencias para concentración relativa.

La [primera ejecución](https://www.quantconnect.com/project/41908772/26378d1651484aa1fc432c440d67ba9f) contenía un fallo en el orden de validación de los dos controles de verticales. Se corrigió la prioridad de la cartera de referencia y se repitió todo el backtest. La verificación exige igualdad de los otros 19 resultados, sus 60 meses, los pronósticos, los ajustes y la atribución de griegas entre corridas. Ver [incidencia y corrección](../REVISION.md).

## Predicción del activo a 60 minutos
Sobre 3730 instantes idénticos, solo D cambia los pronósticos del activo. El signo distingue retorno positivo del resto. Error absoluto de magnitud en puntos básicos. Duración en minutos desde el primer cruce de 50 pb hasta que deja de sostenerse, cero si no cruza y truncada al final de la hora.

signo | D_signo | Brier | D_Brier | MAE_pb | D_MAE_pb | MAE_min | D_MAE_min | Brier_cruce | D_Brier_cruce
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
0.517962 | 0.522252 | 0.252211 | 0.257297 | 37.768964 | 38.485639 | 6.716622 | 6.754424 | 0.157981 | 0.156894

Los regímenes son simultáneos. Trimestres indica si al menos una máscara alcanzó el mínimo histórico de 100 en el ajuste, sin afirmar uso en cada predicción. Resultados es un indicador de noticias de 24 h con demora mínima de 15 minutos. Tendencia se refiere a rendimiento acumulado dentro de las últimas veinte sesiones, sin noches.

regimen | observaciones | trimestres
--- | --- | ---
Tendencia | 1065 | 20
Consolidacion | 1056 | 20
Shock SMH | 262 | 0
Alta volatilidad | 931 | 20
Resultados | 3457 | 20

## A · Volatilidad
Se observó IV en 3215 de 3730 instantes iniciales y a ambos extremos en 3058. Cambio de la media de call y put para el mismo strike inicial, normalizada por raíz de tiempo restante. Las cotizaciones ausentes pueden seleccionar contra movimientos extremos. A usa probabilidad de expansión superior a 0,50 si la vega convencional es positiva. En ausencia de estimación conserva la política previa.

modelo | acierto | sensibilidad | especificidad | exp_pred | exp_real | Brier
--- | --- | --- | --- | --- | --- | ---
Siempre baja | 0.38424 | 0.00000 | 1.00000 | 0.00000 | 0.61576 | 0.61576
V5-B signo | 0.72727 | 0.78970 | 0.62723 | 0.62950 | 0.61576 | 0.27273
Frecuencia | 0.72237 | 0.82050 | 0.56511 | 0.67233 | 0.61576 | 0.19639
A | 0.72073 | 0.81678 | 0.56681 | 0.66939 | 0.61576 | 0.18961

Tasas en fracciones. Sensibilidad mide detección de expansiones y especificidad la de no expansiones. Brier menor es mejor. Para reglas binarias se usan 0 y 1, para A y Frecuencia se usan probabilidades. La referencia horaria se recalcula en los ocho trimestres anteriores.

anio | pares | siempre_baja | siempre_sube | V5B | hora | A | Brier_hora | Brier_A
--- | --- | --- | --- | --- | --- | --- | --- | ---
2022 | 610.00000 | 0.35246 | 0.64754 | 0.72787 | 0.72623 | 0.72459 | 0.19370 | 0.18905
2023 | 632.00000 | 0.36076 | 0.63924 | 0.75949 | 0.75791 | 0.75475 | 0.18085 | 0.17762
2024 | 572.00000 | 0.41608 | 0.58392 | 0.69231 | 0.69580 | 0.68357 | 0.21380 | 0.20717
2025 | 636.00000 | 0.36950 | 0.63050 | 0.70755 | 0.70440 | 0.71698 | 0.20377 | 0.18925
2026 | 608.00000 | 0.42599 | 0.57401 | 0.74671 | 0.72533 | 0.72039 | 0.19116 | 0.18648

## B · Griegas y veto por pérdidas
Brier de pérdida sobre 103 cierres puntuales V5-B con revaloración completa 0.251699 y griegas 0.252335. En 103 casos con IV final por pata, la atribución lineal y cuadrática acumulada de delta, gamma, theta y vega da +3397.64, +5628.68, -1952.26 y -227.06 USD, respectivamente. Costes 981.50 USD. Residuo firmado -979.49, error absoluto medio 21.19 USD. Neto atribuible a las operaciones cubiertas +4886.00. El residuo incluye aproximación local y el minuto entre decisión y compra. [Desglose por entrada](griegas.csv).

## C · Verticales frente a prima comprada
De 73 candidatas direccionales de V5-B, 70 tenían vertical de crédito cotizable, 69 también su equivalente de débito y 69 parejas se pudieron ejecutar junto a la compra original. En el universo tras el filtro de magnitud con compra cotizable se contaron 77 orígenes direccionales, 74 créditos valorables y 10 con valor esperado positivo. Los controles mecánicos prescinden de ese último filtro. No se presume simultaneidad real de patas. Sin dividendos ni asignación anticipada modelados. Cada vertical reserva el riesgo contractual más comisiones de apertura y cierre hasta 1.000 USD. La salida se registra sin truncar incluso si cruza el ancho del spread.

modelo | vehiculo | ops | neto | estres
--- | --- | --- | --- | ---
V5-B | call | 35 | 1095.00 | 838.00
V5-B | put | 38 | 2646.00 | 2299.50
V5-B | strangle | 30 | 1145.00 | 767.00
C | call | 35 | 1095.00 | 838.00
C | put | 38 | 2646.00 | 2299.50
C | strangle | 30 | 1145.00 | 767.00
ABCD | call | 5 | -41.00 | -88.00
ABCD | put | 5 | -218.00 | -245.50
Credito | bull put | 34 | -210.00 | -655.00
Credito | bear call | 35 | 57.00 | -374.50
Debito | bull call | 34 | -409.00 | -1048.50
Debito | bear put | 35 | -349.00 | -1187.50

## Comparaciones
contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres
--- | --- | --- | --- | --- | --- | ---
V5-B vs V3-D | neto | 694.00 | -693.55 | 2081.55 | 342.00 | 123.00
V5-B vs V3-D | estres | 840.50 | -599.86 | 2280.86 | 474.00 | 237.00
A vs V5-B | neto | -4265.00 | -10352.33 | 1822.33 | -4467.00 | -4769.00
A vs V5-B | estres | -3353.50 | -9172.74 | 2465.74 | -3579.50 | -3910.50
B vs V5-B | neto | -3302.00 | -9174.32 | 2570.32 | -3491.00 | -3694.00
B vs V5-B | estres | -2627.50 | -8240.59 | 2985.59 | -2853.50 | -3073.50
C vs V5-B | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
C vs V5-B | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
D vs V5-B | neto | -2241.00 | -7055.31 | 2573.31 | -2533.00 | -3041.00
D vs V5-B | estres | -2507.50 | -7287.66 | 2272.66 | -2807.00 | -3304.50
ABCD vs V5-B | neto | -5145.00 | -11740.57 | 1450.57 | -5347.00 | -5649.00
ABCD vs V5-B | estres | -4238.00 | -10557.86 | 2081.86 | -4464.00 | -4796.50
ABCD vs V2 | neto | -3507.00 | -8957.89 | 1943.89 | -3859.00 | -4178.00
ABCD vs V2 | estres | -2931.00 | -8175.66 | 2313.66 | -3297.50 | -3634.00
ABCD vs V3-D | neto | -4451.00 | -11198.64 | 2296.64 | -4803.00 | -5194.00
ABCD vs V3-D | estres | -3397.50 | -9895.09 | 3100.09 | -3764.00 | -4203.50
ABCD vs Cash | neto | -259.00 | -858.40 | 340.40 | -343.00 | -377.00
ABCD vs Cash | estres | -333.50 | -962.29 | 295.29 | -403.00 | -431.50
Efecto A | neto | -2239.25 | -6031.61 | 1553.11 | -2355.75 | -2571.75
Efecto A | estres | -1551.25 | -5158.31 | 2055.81 | -1674.25 | -1899.25
Efecto B | neto | -1441.75 | -4130.74 | 1247.24 | -1493.50 | -1572.50
Efecto B | estres | -1069.75 | -3640.37 | 1500.87 | -1125.12 | -1211.62
Efecto C | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
Efecto C | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
Efecto D | neto | -1277.25 | -3595.69 | 1041.19 | -1390.25 | -1584.75
Efecto D | estres | -1437.25 | -3773.67 | 899.17 | -1556.25 | -1753.00
B vs Reval | neto | -8.00 | -34.28 | 18.28 | -8.00 | -8.00
B vs Reval | estres | -11.50 | -49.28 | 26.28 | -11.50 | -11.50
Credito vs Debito | neto | 605.00 | 125.07 | 1084.93 | 511.00 | 408.00
Credito vs Debito | estres | 1206.50 | 275.80 | 2137.20 | 1019.50 | 831.50

contraste | metrica | cambio | inf95 | sup95
--- | --- | --- | --- | ---
A | Brier_hora | 0.006784 | 0.000895 | 0.012672
A | acierto_vs_caida | 0.336494 | 0.293384 | 0.379605
A | acierto_vs_V5 | -0.006540 | -0.018201 | 0.005120
B | Brier_perdida | -0.000637 | -0.004251 | 0.002978
D | Brier | -0.005086 | -0.009671 | -0.000500
D | signo | 0.004290 | -0.024091 | 0.032670
D | MAE_pb | -0.716675 | -1.342539 | -0.090812
D | MAE_min | -0.037802 | -0.118994 | 0.043390
D | Brier_cruce | 0.001086 | -0.001950 | 0.004122

Las mejoras predictivas positivas indican más acierto o menor error. Las económicas en USD. Efecto medio de cada factor sobre sus ocho pares. Cada mejor día excluido en los contrastes es el de mayor ventaja relativa. Bandas simultáneas aproximadas con máximo estandarizado del 95 % para 239 contrastes, 50.000 remuestreos de 60 meses emparejados. Sin corregir selección histórica de NVDA, versiones anteriores, dependencias entre meses ni sesgo de cobertura.

de | hasta | adicionales | neto_extra | excluidas | neto_excluido | ganadoras_excluidas | perdedoras_excluidas | ganancia_sacrificada | perdida_evitada | sustituye | cambio_neto
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | A | 0.00 | 0.00 | 93.00 | 4265.00 | 43.00 | 50.00 | 7185.00 | 2920.00 | 0.00 | 0.00
V5-B | B | 0.00 | 0.00 | 72.00 | 3302.00 | 31.00 | 41.00 | 5526.00 | 2224.00 | 0.00 | 0.00
V5-B | C | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00
V5-B | D | 69.00 | -1135.00 | 36.00 | 1493.00 | 16.00 | 20.00 | 2599.00 | 1106.00 | 21.00 | 387.00
Reval | B | 1.00 | -8.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00
Debito | Credito | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 69.00 | 605.00
V5-B | ABCD | 8.00 | -234.00 | 101.00 | 4911.00 | 46.00 | 55.00 | 8051.00 | 3140.00 | 0.00 | 0.00
V2 | V5-B | 30.00 | 1145.00 | 4.00 | -493.00 | 1.00 | 3.00 | 78.00 | 571.00 | 0.00 | 0.00
V3-D | V5-B | 0.00 | 0.00 | 15.00 | -694.00 | 4.00 | 11.00 | 189.00 | 883.00 | 0.00 | 0.00

Las adicionales son instantes nuevos, las exclusiones muestran neto firmado omitido y las sustituciones cuentan instrumentos distintos en un mismo instante. [Todos los contrastes](cambios.csv).

## Costes y selección
modelo | bruto | comision | spread | riesgo_medio | neto_riesgo | retrasos | sin_punta | capital | fuera | peor_x2
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 3898.50 | 154.00 | 496.50 | 245.86 | 17.16 | 0 | 0 | 0 | 0 | -366.50
V3-D | 5320.00 | 318.00 | 810.00 | 250.58 | 14.18 | 0 | 0 | 0 | 0 | -366.50
V5-B | 5867.50 | 266.00 | 715.50 | 237.93 | 19.94 | 0 | 0 | 0 | 0 | -226.00
A | 691.00 | 20.00 | 50.00 | 175.80 | 35.32 | 0 | 0 | 0 | 0 | -119.00
B | 1891.00 | 62.00 | 245.00 | 289.29 | 17.66 | 0 | 0 | 0 | 0 | -213.50
C | 5867.50 | 266.00 | 715.50 | 237.93 | 19.94 | 0 | 0 | 0 | 0 | -226.00
D | 3893.00 | 324.00 | 924.00 | 246.33 | 7.90 | 0 | 0 | 0 | 0 | -246.00
ABCD | -184.50 | 20.00 | 54.50 | 236.30 | -10.96 | 0 | 0 | 0 | 0 | -104.00
Reval | 1895.50 | 60.00 | 243.50 | 296.83 | 17.88 | 0 | 0 | 0 | 0 | -213.50
Credito | 723.50 | 276.00 | 600.50 | 145.75 | -1.52 | 0 | 0 | 0 | 1 | -175.00
Debito | 720.00 | 276.00 | 1202.00 | 148.59 | -7.39 | 0 | 0 | 0 | 0 | -161.50

Bruto al medio. 1 USD por contrato y lado. Riesgo contractual medio con comisiones y neto porcentual sobre suma de esos riesgos. Los límites de compra en las estrategias anteriores se comprueban contra prima y tarifa de entrada. Sin_punta incluye rechazos de entrada tras decidir. Fuera cuenta cierres de verticales fuera del intervalo contractual a las puntas observadas. Saldo mínimo entre carteras 9145.00 USD.

modelo | n_eval | signo_% | Brier | MAE_pb | MAE_min | EV_n | EV_media | real_media | error_EV
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 61.0390 | 0.2372 | 52.2591 | 8.5974 | 77.0000 | 23.7119 | 42.1818 | 111.3013
V3-D | 118 | 54.2373 | 0.2447 | 55.0920 | 8.5593 | 118.0000 | 19.1684 | 35.5254 | 105.2745
V5-B | 103 | 58.2524 | 0.2406 | 55.3249 | 8.5631 | 103.0000 | 23.0507 | 47.4369 | 110.2721
A | 10 | 70.0000 | 0.2141 | 64.2852 | 2.8000 | 10.0000 | 26.1814 | 62.1000 | 118.9690
B | 31 | 67.7419 | 0.2223 | 63.3151 | 7.7419 | 31.0000 | 36.3447 | 51.0968 | 109.8121
C | 103 | 58.2524 | 0.2406 | 55.3249 | 8.5631 | 103.0000 | 23.0507 | 47.4369 | 110.2721
D | 136 | 55.1471 | 0.2630 | 51.2518 | 9.2353 | 136.0000 | 28.2686 | 19.4485 | 95.3066
ABCD | 10 | 50.0000 | 0.2880 | 47.0677 | 11.4000 | 10.0000 | 34.0939 | -25.9000 | 74.9817
Reval | 30 | 66.6667 | 0.2241 | 64.3446 | 7.9333 | 30.0000 | 36.7302 | 53.0667 | 112.3798
Credito | 69 | 62.3188 | 0.2343 | 53.3465 | 8.7391 | 0.0000 | — | — | —
Debito | 69 | 62.3188 | 0.2343 | 53.3465 | 8.7391 | 0.0000 | — | — | —

Estos pronósticos están condicionados a la selección particular de cada política. EV_n mide cobertura de valoraciones económicas. Los controles mecánicos no necesitan estimar EV.

## Años
year | modelo | ops | neto | estres
--- | --- | --- | --- | ---
2022 | V5-B | 25 | 754.00 | 484.00
2022 | A | 2 | 541.00 | 512.00
2022 | B | 15 | 780.00 | 613.00
2022 | C | 25 | 754.00 | 484.00
2022 | D | 35 | 1017.00 | 620.50
2022 | ABCD | 2 | 62.00 | 35.50
2022 | V2 | 20 | 715.00 | 498.50
2022 | V3-D | 31 | 528.00 | 191.00
2023 | V5-B | 24 | 1971.00 | 1680.50
2023 | A | 1 | 243.00 | 232.00
2023 | B | 3 | 217.00 | 187.50
2023 | C | 24 | 1971.00 | 1680.50
2023 | D | 29 | -36.00 | -359.50
2023 | ABCD | 2 | -184.00 | -208.00
2023 | V2 | 19 | 1645.00 | 1441.50
2023 | V3-D | 28 | 1534.00 | 1199.00
2024 | V5-B | 13 | 1818.00 | 1613.00
2024 | A | 2 | -97.00 | -105.00
2024 | B | 3 | 707.00 | 644.00
2024 | C | 13 | 1818.00 | 1613.00
2024 | D | 15 | 2504.00 | 2243.50
2024 | ABCD | 0 | 0.00 | 0.00
2024 | V2 | 6 | 660.00 | 583.50
2024 | V3-D | 13 | 1818.00 | 1613.00
2025 | V5-B | 11 | -151.00 | -203.50
2025 | A | 2 | -10.00 | -16.00
2025 | B | 2 | -50.00 | -57.00
2025 | C | 11 | -151.00 | -203.50
2025 | D | 23 | -551.00 | -640.00
2025 | ABCD | 3 | -136.00 | -146.00
2025 | V2 | 8 | -84.00 | -116.00
2025 | V3-D | 11 | -151.00 | -203.50
2026 | V5-B | 30 | 494.00 | 330.50
2026 | A | 3 | -56.00 | -72.00
2026 | B | 8 | -70.00 | -110.50
2026 | C | 30 | 494.00 | 330.50
2026 | D | 34 | -289.00 | -467.50
2026 | ABCD | 3 | -1.00 | -15.00
2026 | V2 | 24 | 312.00 | 190.00
2026 | V3-D | 35 | 463.00 | 264.50

## Integridad
180 comparaciones mensuales con los tres controles anteriores. [Conciliación](conciliacion.csv) · [Pronóstico](prediccion.csv) · [Resultados](comparacion.csv) · [Intervalos](intervalos.csv) · [Mensual](mensual.csv).
- Proyecto 41909116, backtest 44a17128bf16ccfbfc0b13187e1574a4, archivo V6R.py con SHA-256 1233532d10ef61aaad96a17db5fc038593c5579e76754dae13374fce0fd85152.
- Protocolo 74c497e777e6888af5cd741f1f19128ee6f96f68be4c5fae62ade27db0371661. Datos extraídos 90377f562b5bacbdb051511d602c35ada23246cb4445eaf68616a0483edc6715. Módulos en ../V6R.id.json.
- Para reproducir los agregados, ejecutar python -B -X utf8 informe.py V6R desde la carpeta del estudio. Reconstruir cada cartera requiere procesar de nuevo las cotizaciones en LEAN.
