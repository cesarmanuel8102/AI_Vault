# Matrix V2 · selección de instrumento sobre señales emparejadas

2024 inicia entrenamiento. Trimestres de 2025 y 2026 hasta el 18 de diciembre evaluados solo con cierres previos. Simulación local con fills de siete backtests de QC, sin órdenes al broker. Una estructura o una acción, misma decisión y 60 minutos de horizonte objetivo. Los costes afectan al saldo y a la secuencia.

## Predicción de retorno sobre riesgo en el contrato original

|Año|N|Error V1|Error V2|Mejora|Acierto V1|Acierto V2|
|---|---:|---:|---:|---:|---:|---:|
|global|563|0.05220|0.05371|-2.88%|67.50%|65.54%|
|2025|151|0.02329|0.02702|-16.02%|60.26%|55.63%|
|2026|412|0.06280|0.06349|-1.09%|70.15%|69.17%|

Intervalo descriptivo de mejora del 95 % por 24 meses, -11.27% a 3.75%. Brier de pérdidas extremas 0.0812 frente a 0.1635 para la tasa de entrenamiento. Detectadas 101 de 105. El control de cola excluye 0 ganadoras con pronóstico positivo.

## Cuenta reconstruida con 10.000 USD, una operación simultánea

|Método|Entradas|Neto USD|Peor USD|Neto bajo tensión USD|
|---|---:|---:|---:|---:|
|efectivo|0|0.00|—|0.00|
|sin_filtro|343|-5903.00|-490.00|-10013.50|
|V1_congelada|103|-2708.00|-932.00|-5717.00|
|V1|19|-882.00|-337.00|-1100.00|
|V2_original|45|-1006.00|-187.00|-1596.50|
|V2|169|-475.52|-87.00|-897.64|

V1 congelada conserva los pronósticos históricos aunque el horizonte cambia. V1 recalibra el método de V1 al nuevo objetivo. V2 original usa el predictor de cola sobre el contrato original. V2 selecciona una estructura por puntuación positiva. Tensión repite comisiones más media horquilla adicional por lado. Efectivo al 0 %.

No se cumple la condición para aumentar tamaño. Se mantiene una unidad.

Las cuentas y el selector se reconstruyen con operaciones individuales, sin mezclar patrimonios. Las señales proceden de operaciones históricas ejecutadas, no de todas las oportunidades. No hay control prospectivo. La venta corta carece de confirmación de préstamo. Los escenarios sin sonda DIR, sin Yoel, sin venta corta del subyacente y completos permiten medir dependencia. El horizonte original de las estrategias varía y no es comparable directamente con 60 minutos. El orden de señales simultáneas sigue la regla de puntuación y desempate del protocolo.

## Corridas QC

|Brazo|Proyecto y backtest|Cierres|Salidas posteriores a 60 min|
|---|---|---:|---:|
|ORI|[41727936 / 0f721c69c9b0023979be00a574c63706](https://www.quantconnect.com/project/41727936/0f721c69c9b0023979be00a574c63706)|749|26|
|ATM|[41728022 / 2eefffe9828f36e213c456d0cdb97247](https://www.quantconnect.com/project/41728022/2eefffe9828f36e213c456d0cdb97247)|672|13|
|ITM|[41728110 / f4c42294125297ec7c24b7607f68e54e](https://www.quantconnect.com/project/41728110/f4c42294125297ec7c24b7607f68e54e)|690|23|
|SEM|[41728190 / d0293a3a5fde2a453de0e3a086810a9e](https://www.quantconnect.com/project/41728190/d0293a3a5fde2a453de0e3a086810a9e)|697|4|
|DEB|[41728284 / 8684fe32153444baa6d3aa7195f19341](https://www.quantconnect.com/project/41728284/8684fe32153444baa6d3aa7195f19341)|647|4|
|CRE|[41728419 / 0843f9d6fa608d693c2a48b6a2cb1297](https://www.quantconnect.com/project/41728419/0843f9d6fa608d693c2a48b6a2cb1297)|641|0|
|SUB|[41728527 / c85ca74818ca20c9063c5dbad79dfb3f](https://www.quantconnect.com/project/41728527/c85ca74818ca20c9063c5dbad79dfb3f)|778|4|

[Protocolo](PROTOCOLO.md) · [Conciliación](conciliacion.csv) · [Comparación pareada](pares.csv) · [Carteras](economia.csv) · [Predicción](prediccion.csv) · Cobertura (archivo local «cobertura.csv»)

## Dictamen y atribución

**Descartar V2 para operar.** El selector reduce la pérdida frente a V1 en 406,48 USD, pero pierde 475,52 USD frente al efectivo al 0 %. Bajo tensión ahorra 202,36 USD frente a V1 y pierde 897,64 USD frente al efectivo. El saldo base acaba en 9.524,48 USD. La peor operación baja de −337 a −87 USD. Conservar la reparación del calendario y estudiar la alarma de pérdidas aparte. La puerta 5 falla. No se modificaron señales, pesos ni tamaños en función del resultado.

|Año|Pares|V1 USD|V2 USD|V2 menos V1 USD|V1 tensión USD|V2 tensión USD|
|---|---:|---:|---:|---:|---:|---:|
|2025|151|−259,00|−207,39|+51,61|−368,50|−339,23|
|2026 al 18/12|412|−623,00|−268,13|+354,87|−731,50|−558,41|

Son dos tramos de saldo continuo. El comparador primario vuelve a estimar V1 a 60 minutos. Frente a los pronósticos históricos congelados aplicados a esta misma prueba, V2 pierde 2.232,48 USD menos. Las cifras de la cuenta V1 histórica con sus propios horizontes y cantidades quedan fuera de esta comparación.

### En qué se perdió el dinero

- V2 tuvo 20 ganadoras de 169. Las 167 entradas en una sola acción o participación de ETF produjeron +27,34 USD antes de comisiones, pagaron 333,86 y dejaron −306,52. Las otras dos fueron opciones originales sobre SPY y SOXS y dejaron −87 y −82. Ninguna alternativa de opciones distinta del original ganó la selección final. Total bruto −137,66 y comisiones 337,86. El bruto ya incorpora los precios simulados por QC. No se resta el spread dos veces.
- A igual cantidad de unidades cambia mucho la exposición. El cambio de instrumento y de frecuencia explica la diferencia de P&L junto con la selección. No se acreditó mejor predicción. Mantener el original con filtro V2 empeoró el neto en 124 USD frente a la V1 comparable.
- La sonda DIR alterna dirección y aporta 130 de las 169 entradas y −335,37 USD. Al excluirla y repetir la estimación, V2 deja −352,98 y V1 +82 en apenas cuatro operaciones. Al exigir las siete estructuras (408 señales), V2 deja −381,13 frente a −533. Sin cortos de subyacente V2 deja −691,16. Sin Yoel, V2 −337,65 frente a V1 −310. La ventaja relativa es inestable.
- En las oportunidades emparejadas con el original, los netos medios por una unidad de cada alternativa fueron ATM −33,53, ITM −54,01, semanal −27,56, vertical de débito −28,17, vertical de crédito −28,77 y subyacente −1,95 USD. Tienen subconjuntos y nocionales distintos. No son seis carteras.

### Pronóstico y riesgo de cola

Se predice el retorno neto dividido por el riesgo inicial de la estructura, con ridge y penalización fija 20. Para cada trimestre solo se usan episodios cerrados antes de empezar el trimestre. El intervalo de cambio de error usa 5.000 remuestreos de los 24 meses. Incluye cero. Pronosticar siempre resultado no positivo acertaría el signo en 385 de 563 casos (68,38 %), más que ambas versiones.

La alarma señaló 197 originales e identificó 101 de 105 pérdidas de al menos la mitad del riesgo inicial. Sensibilidad 96,19 % y precisión 51,27 %. Hubo 96 falsas alarmas, incluidas 28 ganadoras. Sin embargo, entre las 46 predicciones positivas de V2 sobre el original solo vetó una, que perdió 32 USD y no era extrema. **Detectar 101 pérdidas graves no equivale a evitar 101 operaciones.** En 2025 falló el único extremo. En 2026 detectó 101 de 104. Los dos grupos Yoel concentran 104 de 105 extremos y 179 de 197 alertas. Su tasa extrema conjunta fue 104/202 (51,49 %), similar a la precisión global de la alerta. Esta comparación descriptiva posterior advierte de un posible efecto de familia. La sonda DIR aporta 276 pares, ELON 76 y F1/F2/F3 solo 2/4/3. No se valida una capacidad general de anticipar pérdidas.

## Integridad de la ejecución

- La cinta histórica contiene 848 señales. Se excluyeron tres ELON del 21 al 23 de diciembre posteriores al corte. Los siete conjuntos de fuentes contienen las mismas 845 entradas, 196 de entrenamiento en 2024, 160 en 2025 y 489 en 2026. De las 649 de evaluación, 85 sin original ejecutado y una sin alternativa (CR, id 509) quedan fuera del emparejamiento. No se atribuye rentabilidad a rechazos.
- De 5.915 combinaciones, 4.874 cerraron y 1.041 quedaron sin orden. Omitidas por brazo ORI 96, ATM 173, ITM 155, SEM 148, DEB 198, CRE 204, SUB 67. Las causas agregadas pueden contar varias evaluaciones del mismo instante, en especial MF2 seen y overlap. Cobertura cuenta identificadores únicos. No se infiere una causa por señal de esos acumulados.
- Verificadas 12.414 órdenes de una unidad por pata, sin residuos ni diferencias de patrimonio o comisiones de un centavo o más. Se cotejaron hora de entrada al minuto siguiente, dirección del subyacente, vencimiento, tipo, cantidad y strike de las patas originales. Los ids 603 y 738 llevan SIXG en la señal y UFOX en las exportaciones QC de las tres estructuras disponibles. Se conserva la correspondencia interna de QC sin certificación externa del cambio de símbolo. Solo 738 aparece en la cuenta V2 por −1,99 USD.
- 74 salidas tardías en 2026. El máximo fue 326 minutos. En los 537 pares con original cerrado a los 60 minutos exactos, el error de V2 aumenta 3,59 % con las mismas predicciones. Todas las posiciones elegidas por V1 recalibrada y V2 cerraron a 60 minutos. El cierre ATM de PAA del 06/02/2026, id 566, muestra bid 0,10 y ask 0,05 cruzados. Se conserva el fill simulado y neto base −2,00. Su coste de tensión es desconocido y queda vacío. Ninguna cartera lo seleccionó. La simulación se detiene si necesita ese coste. El control sin filtro bajo tensión agotó la cuenta y terminó en −13,50 USD de saldo bajo el modelo de costes, sin acreditar financiación.
- WDC del 23/01/2026, id 542. Una unidad del original dejó −292 USD, ATM −238, ITM −292, semanal −317, débito −169 y una acción −6,43. Sin orden de crédito. V1 congelada tomó el original. V1 recalibrada y V2 se abstuvieron.
- [Calendario corregido](CONTROL_CAL2.md) y [backtest CAL2](https://www.quantconnect.com/project/41726230/2b7c2c52cd1c2e8455406977e88d7888). Neto +544 USD frente a −3.157,50 con inventario abierto anteriormente. El 21/04/2025 se evitó reabrir las patas de abril tras la asignación. Persistieron la asignación y la liquidación por margen. La mejora es de ejecución y queda fuera de las cuentas de Matrix.
- Los siete backtests de muestreo usan saldo de investigación independiente de un millón de USD por brazo. Las carteras de 10.000 son reconstrucciones locales sobre ejecuciones simuladas de QC y presuponen disponibilidad de esas cotizaciones. El dato de precio es de barra por minuto. No se ha demostrado ejecución simultánea real ni equivalencia de costes con una cuenta específica de IBKR.

[Verificaciones reproducibles](auditar_cierre.py) · Episodios (archivo local «episodios.csv») · Cartera operación por operación (archivo local «cartera.csv») · Pronósticos (archivo local «predicciones.csv») · [Coste no observable](sin_coste_tension.csv)

Para regenerar desde las exportaciones conservadas, ejecutar en la carpeta MatrixV2_20261226 primero `python -B -X utf8 evaluar2.py` y luego `python -B -X utf8 auditar_cierre.py`. El último paso verifica las tablas y añade este dictamen específico de esta corrida. Las 17 pruebas aisladas se ejecutan con PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 y `python -B -X utf8 -m pytest -q -p no:cacheprovider`.
