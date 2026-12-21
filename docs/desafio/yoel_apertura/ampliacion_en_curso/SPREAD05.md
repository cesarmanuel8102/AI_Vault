# Yoel 0DTE con límite de horquilla de entrada

La [validación de 2020–2025 y la prueba del strike alternativo](validacion_spread05/README.md) encontraron pérdidas históricas con ambas variantes. Esta página documenta el resultado inicial de 2026.

Se compararon dos cuentas simuladas de 100.000 USD en 243 sesiones hasta el 18 de diciembre de 2026. Ambas podían operar todas las acciones ordinarias estadounidenses del universo diario de gran capitalización. El ranking de las 09:25 se registró para atribución. Cada entrada conservó la señal de Yoel, el objetivo de delta 0,70, vencimiento ese día, hasta el 10 % del efectivo disponible, TP10 y los controles de salida de los minutos 5 y 15.

| Variante | Entradas | Ganadoras | Neto USD | Peor operación USD | Comisiones USD | Drawdown de QC |
|---|---:|---:|---:|---:|---:|---:|
| [Control](https://www.quantconnect.com/project/41385219/340703350e7a768005a9e7aa28b9b01d) | 143 | 29 | −98.934,02 | −7.114,13 | 1.894,10 | 98,9 % |
| [Spread máximo 5 %](https://www.quantconnect.com/project/41387459/b4f2d6f8778b44f364264e1b97acd0fc) | 9 | 8 | +3.898,94 | −538,16 | 190,50 | 0,5 % |

## Regla y alcance

Se fijó el límite en la mitad del TP antes de ejecutar la variante, después de examinar las pérdidas del control. En la barra de cotización de un minuto vigente, se exige (ask − bid) / ask ≤ 0,05. Se mantiene el contrato previamente elegido por delta. Si falla se descarta la entrada. Ambas variantes exigen bid y ask positivos y tamaño suficiente a ambos lados. Se descuenta la profundidad usada en el mismo minuto. LEAN simula las órdenes a mercado. Una barra histórica de un minuto aproxima la liquidez disponible durante el envío.

El saldo final fue de 103.898,94 USD. Se limitaron ocho compras por profundidad y cinco salidas se repartieron en bloques. La asignación media efectiva fue del 4,08 %. Ocho posiciones salieron por objetivo y la pérdida de GOOGL del 27 de noviembre salió por el control de fallo. Se verificaron 23 fills, nueve compras y catorce ventas, con saldo final de posiciones cero y sin ejercicio. La diferencia de P&L respecto al control fue +102.832,96 USD. El coste atribuido al cruce de las horquillas bajó de 94.430,50 a 1.635,50 USD. También cambiaron la frecuencia, el saldo y los tamaños de las operaciones.

De las 143 entradas originales, cinco pasaban el umbral. En la simulación completa el efectivo conservado permitió cuatro compras adicionales en AAPL, CRWV, NVDA y GOOGL. Los 233 rechazos registrados son intentos de entrada en la trayectoria nueva. El filtro se diseñó sobre este mismo período y la muestra de nueve operaciones requiere validación independiente.

El [primer intento](https://www.quantconnect.com/project/41387459/f21dff41c2516fc3d36378c7074d7ba7) terminó con Runtime Error. Queda excluido. Al repetir el mismo código y parámetros, QC confirmó Completed y se reprodujeron los 23 fills con los mismos instrumentos, horas, precios, cantidades y comisiones.

## Evidencia

[Comparación](spread05_comparacion.csv) · [Operaciones](spread05_operaciones.csv) · [Fills](spread05_fills.csv) · [Controles de precio y profundidad](spread05_entradas.csv) · [IDs y parámetros](spread05_corridas.json) · [Algoritmo de la variante](spread05.py) · [Control](control_amplio_v2.py)
