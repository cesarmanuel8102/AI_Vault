# Captura de 0,5 ATR horario frente a TP10

Los cuatro backtests del proyecto QC 41377899 terminaron. El cambio de salida redujo el neto agregado en 2.997,50 USD y las ganadoras de 48 a 38. Se suman cuatro cuentas independientes de 100.000 USD iniciales. La ventana reciente contiene solo tres entradas.

| Ventana inclusiva | Señales / posiciones en ambos | Ganadoras M5 → ATR | Neto M5 USD | Neto ATR USD | Diferencia USD | Peor posición M5 → ATR USD |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 22 / 4 | 2 → 2 | −9.805,66 | −9.457,81 | +347,85 | −6.938,63 → −6.938,63 |
| 2023–2024 | 37 / 25 | 17 → 13 | −12.333,43 | −16.461,28 | −4.127,85 | −7.506,14 → −8.166,30 |
| 01/01/2025–25/10/2026 | 37 / 29 | 26 → 20 | +7.697,27 | +3.082,57 | −4.614,70 | −3.473,30 → −7.587,29 |
| 26/10/2026–18/12/2026 | 3 / 3 | 3 → 3 | +3.234,18 | +8.631,38 | +5.397,20 | +766,26 → +2.025,06 |
| Total | 99 / 61 | 48 → 38 | −11.207,64 | −14.205,14 | −2.997,50 | −7.506,14 → −8.166,30 |

## Recorrido y ejecución

El ATR14 es la media simple del true range de las últimas 14 barras horarias del subyacente, incluida la barra cerrada de señal. Se conserva en la posición. En cada minuto elegible se compara el avance desde el precio del subyacente al fill con la mitad de ese ATR. El signo favorece subidas en calls y bajadas en puts. Al alcanzar el umbral con profundidad, se inicia la salida y se completa por bloques según el código del control. Se mantiene el filtro económico de entrada al 10 %, la asignación del 10 %, M5 y M15 adversos, y el cierre de sesión. Cada bloque usa el mismo capital inicial y calentamiento que su control.

Las 61 entradas coincidieron en contrato, minuto y precio. En 10 cambió la cantidad con el dimensionamiento original sobre saldo disponible. Las ganadoras netas pasaron del 78,69 % al 62,30 %. Se registraron 39 objetivos ATR frente a 47 TP10, siete salidas por fallo en cada brazo y 15 cierres por tiempo frente a siete. Se reconciliaron posiciones completas, comisiones, fills parciales, vencimiento 0DTE, profundidad consumida y efectivo final. La precisión del neto QC por ventana llega al céntimo. El detalle por posición conserva las fracciones de céntimo de LEAN.

## Pérdidas y concentración

El peor día realizado fue el 05/08/2022 en ambos brazos, con −10.178,94 USD para M5 y −10.314,05 USD para ATR. La peor posición ATR fue la call SPY 457 del 28/07/2023 con −8.166,30 USD. La peor M5 fue la call GLD 215 del 10/04/2024 con −7.506,14 USD. El mayor drawdown de una ventana alcanzó el 19,1 % en ATR durante 2023–2024. El control de esa ventana registró un 13,7 %.

Los tres mejores días aportaron el 29,05 % de la suma de días positivos en ATR y el 24,15 % en M5. El 19/11/2026 fue el mejor día de ambos, con +6.606,32 y +2.467,92 USD, respectivamente. SPY aportó +6.848,12 USD en ATR y representó el 89,70 % de las contribuciones netas positivas por ETF, frente al 68,16 % en M5. USO fue la mayor pérdida neta por ETF de ATR, con −8.199,57 USD.

La mayor diferencia diaria desfavorable fue −9.186,24 USD el 28/07/2023. Al excluir solo ese día como medida de concentración, el diferencial sería +6.188,74 USD. Al excluir solo el día de mayor mejora, 19/11/2026, sería −7.135,91 USD. El resultado principal incluye todas las fechas. Los extremos diarios de los CSV se calculan sobre días con posiciones cerradas.

## Reproducción y alcance

El protocolo se fijó antes de las ejecuciones. La comparación es histórica y exploratoria sobre fechas ya estudiadas. La profundidad corresponde a cotizaciones por minuto en el simulador de QC. Los controles archivados permiten comparar el número de señales por media y las identidades de todas las entradas. El archivo de control carece de una traza individual de cada señal que quedó sin fill.

En esta carpeta, main.py y los dos módulos core contienen el algoritmo enviado a QC. parametros.json conserva los parámetros de cada ventana y compilacion.json registra los identificadores y las huellas del código. Los JSON por ventana contienen resultados, IDs y trazas. control_archivado contiene los cuatro controles M5. Para repetir la conciliación local, ejecutar `python -B auditar.py` desde esta carpeta con los archivos históricos en su ubicación original. comparacion.csv contiene la vista por ventana y agregada. operaciones.csv documenta las posiciones emparejadas. dias.csv y concentracion_etf.csv desglosan el P&L. senales.csv contiene los contadores de señales y validacion_QC.csv vincula cifras e identificadores.
