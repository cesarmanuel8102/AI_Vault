# Matriz especialista V13 · NVDA

30 de diciembre de 2026 · Dos simulaciones históricas de opciones en QuantConnect · Capital inicial de 10.000 USD en cada cartera · Neto en USD acumulado. Las ventanas son independientes en contabilidad. No se encadenan ni se anualizan.

**Decisión económica.** Con las cuatro hipótesis juntas se sacrificaron 347 USD en cada base entre 2022 y 2026. Sobre V10-C, el intervalo ajustado de la diferencia fue de −1.319 a +625 USD. Solo 19 de las 101 oportunidades tenían los cuatro votos. Las 11 aceptadas de esas 19 produjeron 143 USD, mientras 82 oportunidades mantenidas por falta de cobertura aportaron 4.496 USD. El saldo completo no se puede atribuir al modelo combinado.

**El veto A.** La mayor cifra observada, 5.107 USD sobre V10-C, correspondió a A y A+B con las mismas decisiones. Se evitaron 171 USD de seis pérdidas y se excluyó una ganancia de 50 USD. Se mantuvieron las 12 operaciones que superaron el 100 % del desembolso. Los siete descartes eran conocidos de V12. El intervalo ajustado del incremento de 121 USD abarca desde −243 hasta +485 USD. El tramo 2019–2021 no generó ningún descarte A.

**El patrón de entrada.** En la base V10-C reciente, D puntuó 75 candidatas y rechazó las 75. Las 26 operaciones restantes procedieron de la regla de continuidad sin cobertura. Se observaron los dos lados de la comparación para 72 casos. Hubo 20 entradas positivas y mejores que esperar la mediana, pero la puntuación máxima fue 12 de 30 votos. La separación continua fue débil, AUC 0,532. El modelo de venta dio AUC 0,549 para superar la espera mediana y 0,490 para identificar uno de los cuatro mejores minutos. No se obtuvieron ganancias por cambiar la salida.

**Cómo leer las magnitudes.** En las 98 rejillas completas de entrada de V10-C reciente, incluidas las anteriores al ajuste, la volatilidad realizada de NVDA a 15 minutos tuvo mediana de 83,79 pb en las 28 favorables y 70,86 en las otras 70. Sus intervalos intercuartílicos fueron 59,34–99,51 y 56,77–100,56 pb. La IV mediana fue 31,72 % frente a 30,57 %. Son ejemplos descriptivos con fuerte solapamiento. No justifican fijar un umbral a posteriori.

**Transferencia.** El periodo 2019–2021 produjo 15 operaciones en ambas bases. No hubo cobertura C por insuficientes eventos y ABCD conservó las 15. Solo cinco casos contaron a la vez con pronóstico D y etiqueta completa. B terminó con 231 USD en cinco operaciones. Sin su mejor día, perdió 177 USD. Es un contraste escaso y no confirma superioridad. Hubo 2.094 orígenes y 2.093 etiquetas de movimiento completas del subyacente. La captura no identifica el instante de la etiqueta faltante. Los 15 cierres de opciones se reconciliaron y no se imputó precio alguno. El analizador local separa ambos contadores, antes tratados como idénticos.

**Límite del diseño.** Esta prueba puntúa el instante de origen contra esperas del mismo contrato. No evalúa todavía un detector que repuntúe cada minuto y compre en la primera oportunidad favorable. Tampoco distingue perfectamente la conveniencia de comprar del efecto de desplazar la venta, porque para cada compra hipotética la salida también se mueve. La prueba de venta es únicamente diagnóstica.


## Dictamen independiente

El juez usa V5-B para los diagnósticos individuales.

**Fallo definitivo V13. Rechazar adopción. No se demuestra capacidad para identificar momentos óptimos.**

ABCD obtiene 4.539 USD sobre V5-B y 4.639 sobre V10-C. Sacrifica 347 USD en ambas bases, sin reducir drawdown ni peor pérdida.

- **A** aporta 135 USD sobre V5-B, sin significación ajustada.
- **B** sacrifica 2.772 USD, pese a evitar diez pérdidas en ANT.
- **C** solamente dispone de 19 pronósticos evaluables.
- **D** rechaza las 77 entradas cubiertas. Su AUC de 0,528 evidencia escasa discriminación.

**Salida en sombra.** AUC de 0,547 y de 0,487 para identificar el cuartil superior. El 60 % de precisión queda por debajo del 62,34 % incondicional.

**Contraste ANT.** 2.094 orígenes, 2.093 etiquetas y 15 operaciones cerradas. ABCD carece de cobertura conjunta y reproduce −898 USD. Contraste insuficiente.

Aprender de máximos históricos sigue siendo legítimo, pero su ventaja ejecutable permanece indemostrada. Mantener V5-B y +60 sin reajustes.


[Protocolo anterior a las corridas](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Revisión técnica](../REVISION.md) · [Fuentes y limitaciones](../FUENTES.md) · [Decisión en ambas ventanas](decision.csv) · [Distribuciones de variables](distribuciones_ambos.csv)

## Cómo leer la prueba

Las carteras F usan oportunidades V5-B y las T usan V10-C, que ya lleva un filtro de cola anterior. Las letras tras el guion designan los nuevos métodos de V13. El porcentaje win es el acierto entre operaciones ejecutadas. DD es máxima caída porcentual de la cuenta entre cierres. Dobles cuenta operaciones cuyo neto superó el desembolso completo con comisión. La referencia de efectivo sin intereses rinde cero.

1. **A.** Recuperar el veto a la entrada de V12. Si ningún plazo tenía neto previsto positivo, no comprar. El cierre de lo aceptado queda a +60.
2. **B.** Ponderar cada ejemplo histórico por la magnitud absoluta de su resultado neto. Una puntuación monetaria inferior a 0,50 veta la entrada. No es una probabilidad calibrada.
3. **C.** Estimar la probabilidad de superar 100 % neto sobre lo pagado. En solitario, aceptar si excede su frecuencia histórica por tipo de opción. En combinación protege grandes pagos potenciales.
4. **D.** Estimar si comprar en el primer minuto deja un neto positivo superior a la mediana de esperar uno a quince minutos. Cada espera preserva el contrato y cierra a los 60 minutos desde la señal desplazada. El modelo puntúa con 30 antecedentes de la misma estructura más cercanos tras estandarizar variables con historia anterior. Se requieren 100 muestras completas de esa clase.
5. **S, salida en sombra.** Solo con datos disponibles en el minuto 59, anticipar si vender en el 60 supera la mediana de los quince minutos siguientes. La etiqueta admite reducir una pérdida. La simulación económica nunca difiere la venta a causa de este indicador.

La combinación requiere mayoría estricta de vetos de A, B y D que formen parte de la variante. C puede salvar una entrada. Si falta un voto necesario, se respeta la entrada de referencia. La cobertura incompleta puede generar una aparente mejora sin que el método haya decidido. Se separan los rescates de la falta de datos.

## Diagnóstico adicional de ordenación

Tras observar que D no aceptó ninguna entrada puntuada en 2022–2026, se añadió una comprobación descriptiva de la puntuación continua. No se modificó ningún umbral ni se repitió el entrenamiento. El AUC estima con qué frecuencia el modelo da mayor puntuación a un caso favorable que a otro desfavorable, contando medio acierto por empate. Un valor de 0,50 equivale a ordenar al azar. La correlación por rangos con el puesto invierte el signo para que positivo signifique mejor posición. Esta comprobación está fuera de las pruebas confirmatorias prerregistradas.

[Ordenación 2022–2026](V13/ordenacion.csv) · [Ordenación 2019–2021](ANT/ordenacion.csv)

## Patrón y validación temporal

Se congelaron los dos programas antes de ejecutar el primero. El conjunto de entrenamiento de los predictores económicos se actualiza al principio de cada trimestre con hasta ocho anteriores, sin etiquetas del trimestre evaluado. NVDA, SPY, QQQ y SMH aportan contexto. D combina 26 variables de precio, opción, noticia, tendencia, volumen y volatilidad. S observa 11 variables distintas. Los ficheros de distribuciones incluyen medias, desviaciones y percentiles 25, 50 y 75 de los casos cubiertos. Se construyeron después para interpretación. No reajustan el modelo.

El bloque de 2019 a 2021 examina transferencia hacia atrás, con calentamiento desde 2017 y observaciones económicas a partir de 2019. El bloque de 2022 a 2026 reproduce las oportunidades conocidas con calentamiento desde 2020. El calentamiento del segundo comparte años con la prueba anterior. Hay predicciones fuera de la muestra de entrenamiento trimestral, pero no existe un periodo futuro inédito. La muestra pequeña y la exigencia de cotizaciones continuas limitan inferencias, especialmente para los máximos. La selección entre versiones previas no queda corregida por los intervalos.

Se efectuaron 50.000 remuestreos de bloques mensuales con reposición, acordando el mismo sorteo para las carteras de cada periodo. Intervalos simultáneos aproximados del 95 % ajustados por el máximo estandarizado de los contrastes de ese periodo. Los cambios Brier requieren 15 meses cubiertos para el intervalo. No se preserva toda la dependencia entre meses sucesivos. Superan la puerta económica de ambas ventanas 0 de 30 políticas nuevas. Se exige además confirmación prospectiva.

## Qué se ejecutó

Cada backtest calculó 32 cuentas simuladas en LEAN bajo los mismos precios, con cero órdenes nativas. Los saldos provienen del registro interno, verificado de forma independiente a partir de cotizaciones y decisiones. Una estructura simultánea, un contrato por pata. Señal a las 10:15, 12:15 o 14:15 ET, compra al ask en +1, bid conjunto en +60 desde la señal o primera punta válida posterior. Coste supuesto de un dólar por lado y contrato. Bajo estrés se duplican comisiones y coste de cruzar la horquilla en las mismas operaciones. No se garantiza ejecución simultánea, tamaño disponible a posteriori ni prioridad en un broker. [Conciliación con V12](V13/conciliacion.csv).

La referencia de precios futuros solo usa cotizaciones de minuto. La mejor de las dieciséis alternativas no equivale al máximo de toda la sesión. Se excluyen las rejillas incompletas de la etiqueta pertinente y nunca se descarta por ese motivo una operación decidida antes. La secuencia de las rejillas de D se expresa por minutos de retraso desde t y la de S desde +60.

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


## Reconstrucción

SHA256 del protocolo `bc1513da50d7bea5f46a2498bbe30c30f5010b6a2cc50060d15d524c97fc04cc`. Para revisar sin otra corrida desde V13 con la carpeta hermana V12, usar para cada identificador V13 y ANT el comando `python -B -X utf8 informe.py ID`, seguido de `python -B ordenacion.py ID`, `python -B grafico.py ID`, `node verificar.js ID`, `python -B verificar.py ID`. Al final, `python -B reunir.py`.
