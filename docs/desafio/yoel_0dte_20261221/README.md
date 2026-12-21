# Yoel 0DTE · entrega para Muse · 21 de diciembre de 2026

**Conclusión económica.** El control temprano al minuto 5 es el mejor candidato de la comparación final. Añade 4.723,10 USD frente al control de minuto 15 y conserva 48 de las 49 ganadoras. Aun así, la suma de sus cuatro resultados es −11.207,64 USD. El control de minuto 2 resta dinero. La evidencia actual respalda continuar en investigación; todavía falta demostrar una ventaja neta en fechas nuevas.

## Qué se comparó

Seis ETF (DIA, GLD, IWM, QQQ, SPY y USO), opciones 0DTE de delta absoluta objetivo 0,70, primer rebote en medias horarias 20/40/100/200 con confirmación diaria, reloj original desde las 9:30 ET y media utilizada al confirmar la compra. Hasta 10 % del efectivo disponible por entrada, TP de +10 % de prima, cierre intradía. Comisiones modeladas de IB y deslizamiento en los fills de LEAN. En la comparación final, las compras y ventas respetan la menor profundidad mostrada entre bid y ask de la barra de minuto, descontando el tamaño ya utilizado en ese minuto. Las ventas grandes se fraccionan. La liquidez observada a un minuto es una aproximación de simulación.

La base comprueba una vez al minuto 15 si la prima al bid pierde al menos 40 % y el ETF se ha movido en contra desde la compra. Los controles adicionales comprueban las mismas dos condiciones al minuto 2 o 5 con umbral del 25 %. TP10 conserva prioridad. En cada ventana las cuatro variantes compraron los mismos contratos en las mismas horas y a los mismos precios. Las cantidades pueden variar con el saldo. Cada ventana comienza con 100.000 USD independientes; la suma en dólares sirve para comparar reglas y no representa la trayectoria compuesta de una cuenta.

| Ventana | Compras | Base M15 | M2+M15 | M5+M15 | M2+M5+M15 |
|---|---:|---:|---:|---:|---:|
| 2022 | 4 | −9.805,66 | −9.805,66 | −9.805,66 | −9.805,66 |
| 2023–2024 | 25 | −12.500,14 | −13.351,97 | −12.333,43 | −13.377,72 |
| 01/01/2025–25/10/2026 | 29 | +3.140,88 | +1.905,88 | +7.697,27 | +1.813,40 |
| 26/10/2026–18/12/2026 | 3 | +3.234,18 | +3.234,18 | +3.234,18 | +3.234,18 |
| **Suma neta USD** | **61** | **−15.930,74** | **−18.017,57** | **−11.207,64** | **−18.135,80** |
| Cambio frente a base | | 0,00 | −2.086,83 | **+4.723,10** | −2.205,06 |
| Ganadoras de 61 | | 49 | 46 | 48 | 45 |
| Ganadoras de base convertidas en pérdida | | 0 | 3 | 1 | 4 |
| Peor operación USD | | −7.698,60 | −7.506,14 | −7.506,14 | −7.506,14 |

La ventana principal explica 4.556,39 USD (96,5 %) de la mejora de M5. Solo hubo seis activaciones de M5 en las cuatro ventanas en el brazo M5+M15. La mayor pérdida en las cuatro variantes corresponde al call 215 de GLD del 10/04/2024. El umbral de M5 se eligió después de examinar pérdidas históricas; volver sobre las mismas fechas tiene valor de diagnóstico. Para valorar una ventaja reproducible sigue pendiente una evaluación prospectiva con reglas congeladas. [Comparaciones por ventana](controles_2_5/comparacion.csv) · [Entradas emparejadas](controles_2_5/operaciones.csv) · [Código probado](controles_2_5/main.py).

## Recorrido de la investigación

| Ensayo | Qué aportó y dónde auditarlo |
|---|---|
| Universo de seis ETF, top 50 por capitalización y top 10 por volatilidad dentro del top 50 | En la ventana original, +11.774,77, −73.833,57 y −18.345,06 USD respectivamente bajo la ejecución inicial. [Resultados](resultados.csv) · [Método](METODO.md) · [Instantáneas de QC](universos/). |
| Contrato más cercano si falta el 0DTE | En los ETF añadió 8 entradas y restó 2.284,88 USD a la cuenta. También empeoró los universos de acciones. [Comparación](vencimiento_cercano/comparacion.csv). |
| Screener dinámico | Añadió 9 operaciones y restó 1.036,03 USD al neto. El primer intento de implementación falló en la inicialización; se excluyó de las métricas. [Intento fallido](https://www.quantconnect.com/project/41355001/f514531e02fe755c0393b4894a6978f5) · [Paquete ya publicado](../yoel_0dte_screener/README.md). |
| Salidas de protección y debate adversarial | La protección continua a −40 % deterioró la cuenta. El M5 retrospectivo inicial mostró +17.685,17 USD frente a +11.774,77. Al exigir profundidad, el mismo periodo dio +7.697,27 frente a +3.140,88. [Acta y objeciones](panel_20261220/ACTA.md). |
| Salidas parciales, continuación y picos posteriores al TP | Liquidar al TP10 superó las tres salidas mecánicas en bloques. El filtro de continuación dejó +10.238,62 y el seguimiento de cinco minutos +11.484,70 frente a +11.774,77 del control inicial. Los máximos posteriores se conocen a posteriori. [Acta](bloques_20261220/ACTA.md) · [Picos por operación](continuacion_picos/picos_por_operacion.csv). |
| Reentrada tras recuperar el precio del ETF | Dos reentradas aportaron +4.036,93 USD en la ventana reciente. En la réplica, 15 aportaron +188,08 USD por sí mismas; el efecto sobre la cuenta fue +766,33 USD. [Comparación contra mantener el efectivo después de TP10](reentrada_recuperacion/comparacion.csv). |
| Marcar la media al comprar | Una compra adicional en la réplica; ninguna en las otras dos ventanas. [Comparación](media_al_fill/comparacion.csv). |
| Capital por entrada y profundidad | Al 20 %, la ventana principal mejoró pero en 2023–2024 la peor pérdida pasó de −7.698,60 a −15.747,79 USD. Con tope de 100 % alcanzó −24.425,37 USD. [10/20/100 %](profundidad_10_20_100/comparacion.csv). |
| Subir de 10 a 20 % solo con señal y liquidez | Solo aumentó el tamaño una vez, en 2022, y restó 3.192,03 USD. [Tamaño condicional](tamano_condicional/comparacion.csv). |
| Segundo reloj horario desplazado 30 minutos | Añadió 27 entradas sin duplicar señales y restó 28.057,21 USD al conjunto de cuentas. [Atribución y peor pérdida](doble_reloj/comparacion.csv). |
| Minutos 2 y 5 con profundidad | Doce corridas nuevas contra las cuatro bases verificadas. La mejor comparación fue M5+M15. [Resultados y códigos QC](controles_2_5/comparacion.csv). |

## Cómo revisar o reproducir

1. Abrir el [registro de 62 backtests completados](corridas_qc.csv). Incluye proyectos auxiliares de ranking, fechas, parámetros, IDs y enlaces directos. Las variantes reutilizan muchas entradas. Los [1.445 registros de posiciones por corrida](posiciones_qc.csv) agrupan los cierres parciales por contrato y hora de compra. El tamaño de la muestra de la comparación final es de **61 entradas**.
2. Ejecutar `python verificar.py` desde esta carpeta o pasando la ruta absoluta del script. Solo requiere Python 3 y los CSV del repositorio. Reconstruye la comparación final desde las posiciones exportadas y verifica contratos, precios y horas de compra, comisiones, cambios de signo, peores pérdidas y diferencias de patrimonio.
3. Para repetir las últimas variantes en QC/LEAN Python, cargar los tres archivos Python de [controles_2_5](controles_2_5/) y usar exactamente los parámetros de cada fila del registro. La base equivalente utilizada en esos pares corresponde al brazo `clocks=single` de [doble_reloj](doble_reloj/). Para otros ensayos usar la carpeta de la familia correspondiente; en el panel, los archivos `ensayo_*.py` se cargan sin ese prefijo. Los rankings históricos necesitan sus dependencias de datos y Object Store; ver la guía del screener enlazada arriba. El registro enlaza el backtest específico incluso cuando QC requiere acceso al proyecto.
4. Para la investigación previa basada en transcripciones, consultar la [rama de Yoel Sardinas](https://github.com/cesarmanuel8102/AI_Vault/tree/research/yoel-sardinas-transcripts). Para el trabajo distinto de Muse sobre F1/F2/F3 y VWAP, consultar el [paquete de opciones](../opciones_2026_v2/README.md) y el [expediente VWAP](../vwap_shadow/README.md).
