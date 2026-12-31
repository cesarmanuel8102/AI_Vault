# Matrix Specialist V12 · Elección previa de horizonte y efectivo en NVDA

30 de diciembre de 2026. Backtest en QuantConnect entre enero de 2022 y el 28 de diciembre de 2026. Cada cartera empieza con 10.000 USD y el efectivo se considera sin remuneración.

**Resultado principal.** Con las cuatro hipótesis ancladas se obtuvieron 3.171 USD en 95 operaciones de las 103 de V5-B y 3.177 en 94 de las 101 de V10-C. El neto cedió 1.715 y 1.809 USD, respectivamente. Los intervalos simultáneos de esas diferencias abarcan cero. Frente a V11 combinada mejoran 2.669 y 2.682 USD sobre los mismos candidatos, una recuperación insuficiente para superar el control de +60.

**La decisión de plazo destruyó el incremento de la selección.** Sobre V10-C, eliminar seis perdedoras por 171 USD y una ganadora de 50 USD aportó 121 USD. Vender 28 posiciones en +16 restó 1.259 USD y esperar a +90 en otras 19 restó 671. El resto de la cartera, 47 operaciones a +60, produjo 3.821 USD. El incremento de 121 USD representa solo siete observaciones y una descomposición histórica. Separar el veto y dejar el plazo fijo requiere una prueba en datos nuevos.

**Predicción.** Sobre las 99 oportunidades de V10-C con modelo ajustado, ABCD anticipó la mejor acción en 20 casos frente a 26 del cierre fijo. El modelo directo con las cuatro hipótesis acertó 31, con intervalo ajustado de −18,21 a +28,31 puntos porcentuales para su incremento. Ese modelo redujo el error absoluto a 16 minutos de 50,08 a 41,17 USD frente a ABCD anclada, mejora ajustada de 0,65 a 17,18 USD. Al descartar 22 ganadoras dejó fuera 5.091 USD de ganancias. Su neto total fue solo 962 USD. El error absoluto medio y contar aciertos dan el mismo peso a episodios con importes económicos muy diferentes.

**Qué conservar.** La mejor combinación nueva observada fue A+B sobre V10-C, con 4.421 USD y drawdown de 3,48 %. La diferencia frente a su control fue de −565 USD. Seleccionarla después de comparar variantes no aporta evidencia externa. El peor resultado de −202 USD fue el put del 25 de febrero de 2022, sin historia suficiente para activar el ajuste. La peor operación en el tramo ajustado de ABCD fue de −194 USD. Ninguna regla justifica sustituir el cierre actual.


## Comparación económica

modelo | ops | neto | vsV5 | vsV10 | peor | DD | win | estres
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-Base | 98 | 2642.00 | -2244.00 | -2344.00 | -202.00 | 6.65 | 37.76 | 1731.00
F-A | 97 | 3915.00 | -971.00 | -1071.00 | -202.00 | 3.66 | 42.27 | 3014.00
F-B | 96 | 2154.00 | -2732.00 | -2832.00 | -202.00 | 7.09 | 38.54 | 1257.50
F-C | 95 | 3408.00 | -1478.00 | -1578.00 | -202.00 | 5.35 | 40.00 | 2493.00
F-D | 98 | 3258.00 | -1628.00 | -1728.00 | -202.00 | 6.10 | 40.82 | 2338.00
F-ABCD | 95 | 3171.00 | -1715.00 | -1815.00 | -202.00 | 4.45 | 41.05 | 2252.50
F-Directo | 45 | 1502.00 | -3384.00 | -3484.00 | -202.00 | 4.50 | 51.11 | 1073.00
F-Directo4 | 51 | 962.00 | -3924.00 | -4024.00 | -202.00 | 3.79 | 43.14 | 550.50
V5-B | 103 | 4886.00 | 0.00 | -100.00 | -202.00 | 3.70 | 44.66 | 3904.50
T-Base | 96 | 2715.00 | -2171.00 | -2271.00 | -202.00 | 6.71 | 37.50 | 1814.50
T-A | 95 | 3988.00 | -898.00 | -998.00 | -202.00 | 3.72 | 42.11 | 3097.50
T-B | 94 | 2254.00 | -2632.00 | -2732.00 | -202.00 | 6.94 | 39.36 | 1368.50
T-C | 93 | 3481.00 | -1405.00 | -1505.00 | -202.00 | 5.40 | 39.78 | 2576.50
T-D | 96 | 3331.00 | -1555.00 | -1655.00 | -202.00 | 6.15 | 40.62 | 2421.50
T-ABCD | 94 | 3177.00 | -1709.00 | -1809.00 | -202.00 | 4.45 | 41.49 | 2265.00
T-Directo | 44 | 1588.00 | -3298.00 | -3398.00 | -202.00 | 4.47 | 52.27 | 1164.00
T-Directo4 | 51 | 962.00 | -3924.00 | -4024.00 | -202.00 | 3.79 | 43.14 | 550.50
V10-C | 101 | 4986.00 | 100.00 | 0.00 | -202.00 | 3.70 | 45.54 | 4015.50

F usa las oportunidades de V5-B y T las de V10-C. Los dos universos se solapan y no se suman. Base es la regresión anclada al valor esperado a 60 minutos, sin A/B/C/D. Directo estima el neto sin ancla y sin A/B/C/D. Directo4 estima el neto con las cuatro familias, sin ancla. El DD es la caída porcentual máxima entre cierres y win el porcentaje de operaciones con neto positivo. Estrés duplica comisiones y coste de cruzar la horquilla, manteniendo las decisiones.

[Gráfico interactivo](NVDA_V12.html) · [Tabla general](comparacion.csv) · [Decisiones](decisiones.csv) · [Operaciones](operaciones.csv) · [Meses](mensual.csv) · [Años](anual.csv) · [Tipos](tipos.csv)

## Comité y reglas

**Fallo definitivo V12. Rechazar ABCD y mantener salida fija en +60.**

ABCD obtiene 3.171 USD sobre V5-B y 3.177 sobre V10-C, frente a 4.886 y 4.986 originales. El drawdown aumenta del 3,70 % al 4,45 %, manteniendo la peor pérdida de 202 USD.

**Diagnóstico económico.** Sobre V5-B, abstenerse aporta 135 USD, pero anticipar salidas sacrifica 1.179 y prolongarlas otros 671.

**Capacidad predictiva.** ABCD acierta la decisión óptima en el 19,80 % frente al 25,74 % del cierre fijo. La estimación directa mejora significativamente el MAE a +16, sin traducirse en superioridad económica.

A presenta el mejor aporte marginal, seguido de C. Ambos carecen de significación ajustada. B y D perjudican.

**Recomendación del juez.** Congelar V5-B para validación prospectiva. Ninguna combinación justifica sustituir el horizonte original. Evitar nuevos ajustes retrospectivos de salida.


[Debate y fallo previo](../COMITE.md) · [Protocolo](../PROTOCOLO.md) · [Revisión técnica](../REVISION.md) · [Fuentes](../FUENTES.md)

- A estima agotamiento mediante retroceso, ineficiencia y cambio del volumen.
- B incorpora frecuencia y contenido de titulares con 15 minutos de retraso. El modo sin B también se usa cuando faltan datos. La actividad en siete días es una aproximación a la cobertura. La comparación puede mezclar cambios de información y muestra de ajuste.
- C mide continuación mediante impulso frente a SMH, persistencia, volumen firmado y aceleración.
- D mide extrínseco, vega, fricción y deterioro temporal específico de cada plazo con precio e IV fijos.

En t se congela la decisión de quedarse en efectivo o salir a los 16, 60 o 90 minutos desde la señal. Se elige el horizonte con neto previsto más alto, siempre que sea positivo. El ancla de 60 minutos sumada por igual a los tres pronósticos se cancela al ordenarlos. La regresión sobre residuos y las características del horizonte pueden cambiar lo aprendido. Cuando las tres matrices de diseño son idénticas, la diferencia frente al directo se concentra en aceptar o rechazar la operación.

## Qué aportan los descartes y el cambio de plazo

modelo | descarta | ganadoras_excluidas | perdedoras_excluidas | evita | sacrifica | delta_caja | delta_plazo | delta | delta_x2
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
F-Base | 5 | 1 | 4 | 24.00 | 50.00 | -26.00 | -2218.00 | -2244.00 | -2173.50
F-A | 6 | 2 | 4 | 24.00 | 123.00 | -99.00 | -872.00 | -971.00 | -890.50
F-B | 7 | 2 | 5 | 103.00 | 568.00 | -465.00 | -2267.00 | -2732.00 | -2647.00
F-C | 8 | 2 | 6 | 104.00 | 83.00 | 21.00 | -1499.00 | -1478.00 | -1411.50
F-D | 5 | 1 | 4 | 100.00 | 50.00 | 50.00 | -1678.00 | -1628.00 | -1566.50
F-ABCD | 8 | 1 | 7 | 185.00 | 50.00 | 135.00 | -1850.00 | -1715.00 | -1652.00
F-Directo | 58 | 22 | 36 | 1757.00 | 4712.00 | -2955.00 | -429.00 | -3384.00 | -2831.50
F-Directo4 | 52 | 22 | 30 | 1682.00 | 5091.00 | -3409.00 | -515.00 | -3924.00 | -3354.00
V5-B | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
T-Base | 5 | 1 | 4 | 24.00 | 50.00 | -26.00 | -2245.00 | -2271.00 | -2201.00
T-A | 6 | 2 | 4 | 24.00 | 123.00 | -99.00 | -899.00 | -998.00 | -918.00
T-B | 7 | 2 | 5 | 103.00 | 568.00 | -465.00 | -2267.00 | -2732.00 | -2647.00
T-C | 8 | 2 | 6 | 104.00 | 83.00 | 21.00 | -1526.00 | -1505.00 | -1439.00
T-D | 5 | 1 | 4 | 100.00 | 50.00 | 50.00 | -1705.00 | -1655.00 | -1594.00
T-ABCD | 7 | 1 | 6 | 171.00 | 50.00 | 121.00 | -1930.00 | -1809.00 | -1750.50
T-Directo | 57 | 22 | 35 | 1743.00 | 4712.00 | -2969.00 | -429.00 | -3398.00 | -2851.50
T-Directo4 | 50 | 22 | 28 | 1582.00 | 5091.00 | -3509.00 | -515.00 | -4024.00 | -3465.00
V10-C | 0 | 0 | 0 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00

Se compara contra el cierre en +60 de cada base. La contribución por quedarse en efectivo es la diferencia contra las operaciones descartadas. El efectivo por sí solo rinde cero. La columna de plazo mide el cambio solo en las posiciones compradas. [Atribución](atribucion.csv)

modelo | minuto | n | neto | original | delta | estres | ganadoras | peor
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-ABCD | 0 | 8 | 0.00 | -135.00 | 135.00 | 0.00 | 0 | 0.00
F-ABCD | 16 | 29 | -110.00 | 1069.00 | -1179.00 | -317.50 | 8 | -68.00
F-ABCD | 60 | 47 | 3821.00 | 3821.00 | 0.00 | 3220.50 | 26 | -202.00
F-ABCD | 90 | 19 | -540.00 | 131.00 | -671.00 | -650.50 | 5 | -194.00
T-ABCD | 0 | 7 | 0.00 | -121.00 | 121.00 | 0.00 | 0 | 0.00
T-ABCD | 16 | 28 | -104.00 | 1155.00 | -1259.00 | -305.00 | 8 | -68.00
T-ABCD | 60 | 47 | 3821.00 | 3821.00 | 0.00 | 3220.50 | 26 | -202.00
T-ABCD | 90 | 19 | -540.00 | 131.00 | -671.00 | -650.50 | 5 | -194.00

Minuto 0 identifica los descartes. [Horizontes](horizontes.csv)

fecha | minuto | tipo | K | objetivo | original | neto | delta
--- | --- | --- | --- | --- | --- | --- | ---
20231229 | 615 | put | 497.5 | 16 | 574.00 | -1.00 | -575.00
20260722 | 615 | strangle | 210/205 | 16 | 280.00 | -13.00 | -293.00
20260702 | 615 | put | 200 | 16 | 308.00 | 75.00 | -233.00
20230810 | 615 | put | 432.5 | 16 | 283.00 | 58.00 | -225.00
20260724 | 615 | put | 207.5 | 16 | -80.00 | -13.00 | 67.00
20261218 | 615 | put | 135 | 0 | -79.00 | 0.00 | 79.00
20240105 | 855 | call | 492.5 | 16 | -86.00 | -6.00 | 80.00
20221223 | 615 | strangle | 152.5/149 | 16 | -79.00 | 38.00 | 117.00

Los minutos de origen se cuentan desde medianoche en Nueva York. [Contrafactuales de ABCD](pareado_ABCD.csv)

## Capacidad predictiva

Se conservó la firma de 3.730 pronósticos de NVDA. El acierto direccional heredado de 51,80 % y el error de magnitud de 37,769 pb no miden el resultado de la opción. La nueva prueba mide el mejor momento de venta entre tres plazos y la decisión de comprar. No estima el minuto exacto del máximo intradiario.

modelo | n | MAE16 | MAE60 | MAE90 | MAE | plazo | plazo60 | accion | accion60 | delta_pp | correctas | referencia
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
F-Base | 101 | 49.87 | 108.60 | 124.38 | 94.29 | 29.70 | 36.63 | 15.84 | 25.74 | -9.90 | 16 | 26
F-A | 101 | 49.72 | 107.73 | 124.48 | 93.98 | 33.66 | 36.63 | 22.77 | 25.74 | -2.97 | 23 | 26
F-B | 101 | 50.45 | 108.88 | 125.91 | 95.08 | 27.72 | 36.63 | 16.83 | 25.74 | -8.91 | 17 | 26
F-C | 101 | 49.69 | 108.47 | 125.28 | 94.48 | 31.68 | 36.63 | 19.80 | 25.74 | -5.94 | 20 | 26
F-D | 101 | 49.66 | 108.70 | 124.77 | 94.38 | 34.65 | 36.63 | 20.79 | 25.74 | -4.95 | 21 | 26
F-ABCD | 101 | 49.46 | 108.41 | 125.91 | 94.59 | 32.67 | 36.63 | 19.80 | 25.74 | -5.94 | 20 | 26
F-Directo | 101 | 38.86 | 107.15 | 121.26 | 89.09 | 29.70 | 36.63 | 34.65 | 25.74 | 8.91 | 35 | 26
F-Directo4 | 101 | 40.65 | 106.84 | 123.66 | 90.38 | 33.66 | 36.63 | 31.68 | 25.74 | 5.94 | 32 | 26
T-Base | 99 | 50.68 | 109.62 | 125.78 | 95.36 | 29.29 | 37.37 | 15.15 | 26.26 | -11.11 | 15 | 26
T-A | 99 | 50.51 | 108.79 | 125.92 | 95.07 | 33.33 | 37.37 | 22.22 | 26.26 | -4.04 | 22 | 26
T-B | 99 | 51.10 | 109.87 | 127.36 | 96.11 | 28.28 | 37.37 | 17.17 | 26.26 | -9.09 | 17 | 26
T-C | 99 | 50.51 | 109.49 | 126.63 | 95.54 | 31.31 | 37.37 | 19.19 | 26.26 | -7.07 | 19 | 26
T-D | 99 | 50.46 | 109.70 | 126.21 | 95.46 | 34.34 | 37.37 | 20.20 | 26.26 | -6.06 | 20 | 26
T-ABCD | 99 | 50.08 | 109.48 | 127.46 | 95.68 | 32.32 | 37.37 | 20.20 | 26.26 | -6.06 | 20 | 26
T-Directo | 99 | 39.43 | 108.41 | 122.73 | 90.19 | 29.29 | 37.37 | 35.35 | 26.26 | 9.09 | 35 | 26
T-Directo4 | 99 | 41.17 | 108.15 | 125.38 | 91.56 | 33.33 | 37.37 | 31.31 | 26.26 | 5.05 | 31 | 26

Solo se incluyen observaciones con modelo ajustado. MAE es el error absoluto medio en USD. Plazo mide el porcentaje de acierto al anticipar el mejor de tres cierres aunque todos den pérdidas. Acción mide el porcentaje de veces que la decisión elegida produce el mayor neto entre esos plazos y efectivo, admitiendo empates. Plazo60 y accion60 usan la regla fija de compra y cierre en +60. El modelo decide con precisión completa. Para valorar pronósticos se usan importes redondeados al centavo. En descartes se reconstruye el ranking hipotético de plazos con esas cifras. [Pronósticos](pronosticos.csv) · [Métricas](prediccion.csv)

contraste | metrica | cambio | inf95 | sup95
--- | --- | --- | --- | ---
F-ABCD vs F-Base | MAE 16 | -0.41 | -3.83 | 3.00
F-ABCD vs F-Directo4 | MAE 16 | 8.81 | 0.68 | 16.94
F-ABCD vs F-Base | MAE 60 | -0.20 | -5.77 | 5.38
F-ABCD vs F-Directo4 | MAE 60 | 1.57 | -11.99 | 15.13
F-ABCD vs F-Base | MAE 90 | 1.53 | -8.93 | 11.99
F-ABCD vs F-Directo4 | MAE 90 | 2.25 | -11.54 | 16.05
F-ABCD vs V5-B | accion pp | -5.94 | -24.04 | 12.16
T-ABCD vs T-Base | MAE 16 | -0.59 | -4.02 | 2.84
T-ABCD vs T-Directo4 | MAE 16 | 8.91 | 0.65 | 17.18
T-ABCD vs T-Base | MAE 60 | -0.14 | -5.81 | 5.54
T-ABCD vs T-Directo4 | MAE 60 | 1.34 | -12.47 | 15.14
T-ABCD vs T-Base | MAE 90 | 1.68 | -8.97 | 12.33
T-ABCD vs T-Directo4 | MAE 90 | 2.08 | -11.97 | 16.14
T-ABCD vs V10-C | accion pp | -6.06 | -24.52 | 12.40

### Aprendizaje y cobertura

Se recalibran los tres modelos cada trimestre con los ocho trimestres anteriores como máximo. La historia incluye candidatos rechazados, sin usar su resultado hasta trimestres posteriores. De 2651 estructuras valoradas, 19 no tuvieron compra válida, 8 carecieron de tres salidas puntuales y 2624 tuvieron etiquetas completas. Este requisito favorece la liquidez. En V5-B hubo 101 observaciones ajustadas, de las cuales 101 tenían cobertura para B. Durante el arranque sin ajuste se mantiene +60.

modelo | fase | n | ops | neto | delta | estres | peor
--- | --- | --- | --- | --- | --- | --- | ---
F-Base | Con ajuste | 101 | 96 | 2724.00 | -2244.00 | 1840.50 | -194.00
F-Base | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
F-ABCD | Con ajuste | 101 | 93 | 3253.00 | -1715.00 | 2362.00 | -194.00
F-ABCD | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
F-Directo | Con ajuste | 101 | 43 | 1584.00 | -3384.00 | 1182.50 | -194.00
F-Directo | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
F-Directo4 | Con ajuste | 101 | 49 | 1044.00 | -3924.00 | 660.00 | -129.00
F-Directo4 | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
V5-B | Con ajuste | 101 | 101 | 4968.00 | 0.00 | 4014.00 | -189.00
V5-B | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
T-Base | Con ajuste | 99 | 94 | 2797.00 | -2271.00 | 1924.00 | -194.00
T-Base | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
T-ABCD | Con ajuste | 99 | 92 | 3259.00 | -1809.00 | 2374.50 | -194.00
T-ABCD | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
T-Directo | Con ajuste | 99 | 42 | 1670.00 | -3398.00 | 1273.50 | -194.00
T-Directo | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
T-Directo4 | Con ajuste | 99 | 49 | 1044.00 | -4024.00 | 660.00 | -129.00
T-Directo4 | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00
V10-C | Con ajuste | 99 | 99 | 5068.00 | 0.00 | 4125.00 | -189.00
V10-C | Sin ajuste | 2 | 2 | -82.00 | 0.00 | -109.50 | -202.00

[Arranque y fase ajustada](etapas.csv) · [Entrenamiento trimestral](entrenamiento.csv)

## Años y riesgo

year | V5-B | F-ABCD | delta_F | V10-C | T-ABCD | delta_T
--- | --- | --- | --- | --- | --- | ---
2022 | 754 | 857 | 103 | 754 | 857 | 103
2023 | 1971 | 772 | -1199 | 1971 | 772 | -1199
2024 | 1818 | 1959 | 141 | 1904 | 1965 | 61
2025 | -151 | -277 | -126 | -137 | -277 | -140
2026 | 494 | -140 | -634 | 494 | -140 | -634

modelo | peor_id | estructura | strike | peor | DD | maximo | minimo | tiempo_medio
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-Base | 20220225615 | put | 237.5 | -202.00 | 6.65 | 13543.00 | 12642.00 | 41.71
F-ABCD | 20220225615 | put | 237.5 | -202.00 | 4.45 | 11050.00 | 10558.00 | 51.57
F-Directo | 20220225615 | put | 237.5 | -202.00 | 4.50 | 12024.00 | 11483.00 | 64.38
F-Directo4 | 20220225615 | put | 237.5 | -202.00 | 3.79 | 10947.00 | 10532.00 | 65.24
V5-B | 20220225615 | put | 237.5 | -202.00 | 3.70 | 11020.00 | 10612.00 | 59.00
T-Base | 20220225615 | put | 237.5 | -202.00 | 6.71 | 13629.00 | 12715.00 | 41.81
T-ABCD | 20220225615 | put | 237.5 | -202.00 | 4.45 | 11050.00 | 10558.00 | 51.96
T-Directo | 20220225615 | put | 237.5 | -202.00 | 4.47 | 12110.00 | 11569.00 | 64.50
T-Directo4 | 20220225615 | put | 237.5 | -202.00 | 3.79 | 10947.00 | 10532.00 | 65.24
V10-C | 20220225615 | put | 237.5 | -202.00 | 3.70 | 11020.00 | 10612.00 | 59.00

Los identificadores unen fecha en formato AAAAMMDD y minuto de origen de tres cifras. Máximo y mínimo son los saldos de la mayor caída relativa. Tiempo medio en minutos desde la compra. [Riesgo](riesgo.csv)

## Incertidumbre y decisión

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres | meses_gana | meses_pierde
--- | --- | --- | --- | --- | --- | --- | --- | ---
F-ABCD vs Cash | neto | 3171.00 | -3563.67 | 9905.67 | 1932.00 | 591.00 | 20.00 | 23.00
F-ABCD vs Cash | estres | 2252.50 | -4211.36 | 8716.36 | 1059.00 | -210.50 | 20.00 | 23.00
F-ABCD vs V5-B | neto | -1715.00 | -4823.48 | 1393.48 | -1832.00 | -1991.00 | 12.00 | 21.00
F-ABCD vs V5-B | estres | -1652.00 | -4712.40 | 1408.40 | -1769.00 | -1930.00 | 12.00 | 21.00
F-ABCD vs V10-C | neto | -1815.00 | -4895.02 | 1265.02 | -1932.00 | -2078.00 | 10.00 | 22.00
F-ABCD vs V10-C | estres | -1763.00 | -4793.80 | 1267.80 | -1880.00 | -2029.00 | 10.00 | 22.00
F-ABCD vs F-Base | neto | 529.00 | -1382.91 | 2440.91 | 168.00 | -127.00 | 12.00 | 12.00
F-ABCD vs F-Base | estres | 521.50 | -1371.60 | 2414.60 | 167.00 | -125.50 | 12.00 | 12.00
F-ABCD vs F-Directo4 | neto | 2209.00 | -3731.67 | 8149.67 | 970.00 | -326.00 | 12.00 | 17.00
F-ABCD vs F-Directo4 | estres | 1702.00 | -4006.35 | 7410.35 | 508.50 | -713.50 | 12.00 | 17.00
T-ABCD vs Cash | neto | 3177.00 | -3559.29 | 9913.29 | 1938.00 | 597.00 | 20.00 | 23.00
T-ABCD vs Cash | estres | 2265.00 | -4202.02 | 8732.02 | 1071.50 | -198.00 | 20.00 | 23.00
T-ABCD vs V5-B | neto | -1709.00 | -4820.50 | 1402.50 | -1826.00 | -1991.00 | 12.00 | 21.00
T-ABCD vs V5-B | estres | -1639.50 | -4706.31 | 1427.31 | -1756.50 | -1930.00 | 12.00 | 21.00
T-ABCD vs V10-C | neto | -1809.00 | -4889.79 | 1271.79 | -1926.00 | -2072.00 | 10.00 | 21.00
T-ABCD vs V10-C | estres | -1750.50 | -4782.67 | 1281.67 | -1867.50 | -2016.50 | 10.00 | 21.00
T-ABCD vs T-Base | neto | 462.00 | -1291.18 | 2215.18 | 181.00 | -114.00 | 12.00 | 11.00
T-ABCD vs T-Base | estres | 450.50 | -1290.33 | 2191.33 | 174.50 | -118.00 | 12.00 | 11.00
T-ABCD vs T-Directo4 | neto | 2215.00 | -3725.04 | 8155.04 | 976.00 | -320.00 | 12.00 | 16.00
T-ABCD vs T-Directo4 | estres | 1714.50 | -3992.68 | 7421.68 | 521.00 | -701.00 | 12.00 | 16.00

Los mejores días excluidos corresponden al diferencial. Cada efecto marginal promedia los ocho pares que difieren únicamente en esa familia de variables.

contraste | metrica | cambio | inf95 | sup95 | sinDia
--- | --- | --- | --- | --- | ---
V5-B efecto A | neto | 596.75 | -861.75 | 2055.25 | 299.25
V5-B efecto A | estres | 589.31 | -868.01 | 2046.64 | 288.69
V5-B efecto B | neto | -267.50 | -1322.06 | 787.06 | -381.50
V5-B efecto B | estres | -249.06 | -1270.13 | 772.01 | -360.94
V5-B efecto C | neto | 349.00 | -1843.26 | 2541.26 | -82.25
V5-B efecto C | estres | 334.94 | -1835.02 | 2504.90 | -90.69
V5-B efecto D | neto | -169.75 | -1528.94 | 1189.44 | -276.25
V5-B efecto D | estres | -174.69 | -1540.85 | 1191.48 | -279.31
V10-C efecto A | neto | 559.75 | -896.75 | 2016.25 | 262.25
V10-C efecto A | estres | 549.88 | -905.71 | 2005.46 | 249.25
V10-C efecto B | neto | -277.50 | -1290.86 | 735.86 | -361.50
V10-C efecto B | estres | -261.00 | -1241.68 | 719.68 | -343.44
V10-C efecto C | neto | 339.00 | -1848.17 | 2526.17 | -92.25
V10-C efecto C | estres | 325.12 | -1839.88 | 2490.13 | -100.50
V10-C efecto D | neto | -219.75 | -1537.39 | 1097.89 | -284.25
V10-C efecto D | estres | -223.75 | -1550.12 | 1102.62 | -288.75

50.000 remuestreos comunes de 60 bloques mensuales con reposición, diciembre de 2026 parcial. Semilla 301232. Intervalos simultáneos aproximados al 95 % para 680 contrastes mediante máximo estandarizado, crítico 3.706. No corrigen la selección en versiones previas ni preservan toda la dependencia entre meses. Se exige mejora estresada con límite inferior positivo frente a ambas bases, resistencia sin el mejor día y riesgo sin empeorar. Pasan 0 de 40 alternativas y controles. Para atribuir mejora predictiva completa se exige además reducción ajustada de MAE en los tres horizontes frente al control anclado. Se requiere confirmación en datos inéditos.

[Puerta económica](puerta.csv) · [Intervalos](intervalos.csv) · [Diferencias](diferencias.csv)

## Las 42 carteras

modelo | ops | neto | vsV5 | vsV10 | peor | DD | win | estres | antes | extiende | caja | retrasos
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
F-Base | 98 | 2642.00 | -2244.00 | -2344.00 | -202.00 | 6.65 | 37.76 | 1731.00 | 46 | 11 | 5 | 0
F-A | 97 | 3915.00 | -971.00 | -1071.00 | -202.00 | 3.66 | 42.27 | 3014.00 | 36 | 18 | 6 | 0
F-B | 96 | 2154.00 | -2732.00 | -2832.00 | -202.00 | 7.09 | 38.54 | 1257.50 | 40 | 11 | 7 | 0
F-AB | 96 | 4335.00 | -551.00 | -651.00 | -202.00 | 3.50 | 42.71 | 3433.00 | 34 | 14 | 7 | 0
F-C | 95 | 3408.00 | -1478.00 | -1578.00 | -202.00 | 5.35 | 40.00 | 2493.00 | 41 | 16 | 8 | 0
F-AC | 97 | 3819.00 | -1067.00 | -1167.00 | -202.00 | 3.58 | 43.30 | 2874.50 | 33 | 17 | 6 | 0
F-BC | 94 | 3201.00 | -1685.00 | -1785.00 | -202.00 | 6.23 | 37.23 | 2298.50 | 40 | 14 | 9 | 0
F-ABC | 93 | 3902.00 | -984.00 | -1084.00 | -202.00 | 3.35 | 41.94 | 2988.00 | 36 | 17 | 10 | 0
F-D | 98 | 3258.00 | -1628.00 | -1728.00 | -202.00 | 6.10 | 40.82 | 2338.00 | 36 | 16 | 5 | 0
F-AD | 98 | 3604.00 | -1282.00 | -1382.00 | -202.00 | 3.83 | 43.88 | 2676.00 | 31 | 21 | 5 | 0
F-BD | 97 | 2542.00 | -2344.00 | -2444.00 | -202.00 | 7.22 | 40.21 | 1637.00 | 33 | 13 | 6 | 0
F-ABD | 95 | 2851.00 | -2035.00 | -2135.00 | -202.00 | 4.12 | 43.16 | 1964.50 | 29 | 15 | 8 | 0
F-CD | 96 | 3634.00 | -1252.00 | -1352.00 | -202.00 | 4.00 | 39.58 | 2715.00 | 39 | 16 | 7 | 0
F-ACD | 97 | 3487.00 | -1399.00 | -1499.00 | -202.00 | 3.53 | 43.30 | 2545.50 | 33 | 23 | 6 | 0
F-BCD | 94 | 3471.00 | -1415.00 | -1515.00 | -202.00 | 5.37 | 40.43 | 2563.50 | 36 | 14 | 9 | 0
F-ABCD | 95 | 3171.00 | -1715.00 | -1815.00 | -202.00 | 4.45 | 41.05 | 2252.50 | 29 | 19 | 8 | 0
F-Directo | 45 | 1502.00 | -3384.00 | -3484.00 | -202.00 | 4.50 | 51.11 | 1073.00 | 2 | 11 | 58 | 0
F-Directo4 | 51 | 962.00 | -3924.00 | -4024.00 | -202.00 | 3.79 | 43.14 | 550.50 | 3 | 15 | 52 | 0
F-16 | 103 | -682.00 | -5568.00 | -5668.00 | -152.00 | 8.65 | 27.18 | -1599.50 | 103 | 0 | 0 | 0
V5-B | 103 | 4886.00 | 0.00 | -100.00 | -202.00 | 3.70 | 44.66 | 3904.50 | 0 | 0 | 0 | 0
F-90 | 103 | 3370.00 | -1516.00 | -1616.00 | -344.00 | 5.89 | 40.78 | 2410.50 | 0 | 103 | 0 | 0
T-Base | 96 | 2715.00 | -2171.00 | -2271.00 | -202.00 | 6.71 | 37.50 | 1814.50 | 45 | 11 | 5 | 0
T-A | 95 | 3988.00 | -898.00 | -998.00 | -202.00 | 3.72 | 42.11 | 3097.50 | 35 | 18 | 6 | 0
T-B | 94 | 2254.00 | -2632.00 | -2732.00 | -202.00 | 6.94 | 39.36 | 1368.50 | 40 | 11 | 7 | 0
T-AB | 95 | 4421.00 | -465.00 | -565.00 | -202.00 | 3.48 | 43.16 | 3524.00 | 34 | 14 | 6 | 0
T-C | 93 | 3481.00 | -1405.00 | -1505.00 | -202.00 | 5.40 | 39.78 | 2576.50 | 40 | 16 | 8 | 0
T-AC | 95 | 3892.00 | -994.00 | -1094.00 | -202.00 | 3.64 | 43.16 | 2958.00 | 32 | 17 | 6 | 0
T-BC | 92 | 3301.00 | -1585.00 | -1685.00 | -202.00 | 6.09 | 38.04 | 2409.50 | 40 | 14 | 9 | 0
T-ABC | 92 | 3908.00 | -978.00 | -1078.00 | -202.00 | 3.34 | 42.39 | 3000.50 | 35 | 17 | 9 | 0
T-D | 96 | 3331.00 | -1555.00 | -1655.00 | -202.00 | 6.15 | 40.62 | 2421.50 | 35 | 16 | 5 | 0
T-AD | 96 | 3597.00 | -1289.00 | -1389.00 | -202.00 | 3.92 | 43.75 | 2681.00 | 29 | 21 | 5 | 0
T-BD | 95 | 2562.00 | -2324.00 | -2424.00 | -202.00 | 7.11 | 41.05 | 1669.50 | 32 | 13 | 6 | 0
T-ABD | 94 | 2857.00 | -2029.00 | -2129.00 | -202.00 | 4.12 | 43.62 | 1977.00 | 28 | 15 | 7 | 0
T-CD | 94 | 3707.00 | -1179.00 | -1279.00 | -202.00 | 4.07 | 39.36 | 2798.50 | 38 | 16 | 7 | 0
T-ACD | 95 | 3480.00 | -1406.00 | -1506.00 | -202.00 | 3.62 | 43.16 | 2550.50 | 31 | 23 | 6 | 0
T-BCD | 92 | 3491.00 | -1395.00 | -1495.00 | -202.00 | 5.26 | 41.30 | 2596.00 | 35 | 14 | 9 | 0
T-ABCD | 94 | 3177.00 | -1709.00 | -1809.00 | -202.00 | 4.45 | 41.49 | 2265.00 | 28 | 19 | 7 | 0
T-Directo | 44 | 1588.00 | -3298.00 | -3398.00 | -202.00 | 4.47 | 52.27 | 1164.00 | 2 | 11 | 57 | 0
T-Directo4 | 51 | 962.00 | -3924.00 | -4024.00 | -202.00 | 3.79 | 43.14 | 550.50 | 3 | 15 | 50 | 0
T-16 | 101 | -689.00 | -5575.00 | -5675.00 | -152.00 | 8.65 | 26.73 | -1594.50 | 101 | 0 | 0 | 0
V10-C | 101 | 4986.00 | 100.00 | 0.00 | -202.00 | 3.70 | 45.54 | 4015.50 | 0 | 0 | 0 | 0
T-90 | 101 | 3476.00 | -1410.00 | -1510.00 | -344.00 | 5.89 | 41.58 | 2527.50 | 0 | 101 | 0 | 0

## Trazabilidad

[QC V12](https://www.quantconnect.com/project/41943044/69e280e0817de41641cbfb06550da54e) · [QC V11R](https://www.quantconnect.com/project/41938384/97f421cb7a530152d1687c90001eb633)

El motor LEAN calcula carteras internas, con cero órdenes nativas. Un contrato por pata, máximo de 1.000 USD incluida comisión y una posición simultánea. Compra al ask de +1 y venta al bid conjunto del minuto objetivo o primera punta válida posterior. Comisión de 1 USD por contrato y lado. Sin modelar impacto, prioridad de ejecución ni garantía de ejecución conjunta. No se enviaron órdenes al broker.

Se conciliaron las 103 oportunidades de V5-B y las 101 de V10-C con V11, incluidos los tres cierres alternativos. [Cinta](cinta.csv) · [Conciliación](conciliacion.csv) · [Embudo](embudo.csv)

- Protocolo SHA256 `aed965f68c6399383fdc2c6560722621a15e55c6bfde275ea7dcd27e2a04ad17`
- Algoritmo SHA256 `368b9fcd2ecb01e3d6742280361a9d83dfbabe71b0341969117d1df7b7e354db`
- Datos SHA256 `4709c5b10d33e50156be6ef94cf3275b95ec604005c893d7c81510f2b4e06210`
- Firma de predicciones `p3095415327571433`

Para reproducir desde la carpeta V12 con el archivo hermano V11 disponible, ejecutar `python -B -X utf8 informe.py`, `python -B grafico.py`, `node verificar.js` y `python -B verificar.py`. No requiere otro backtest.
