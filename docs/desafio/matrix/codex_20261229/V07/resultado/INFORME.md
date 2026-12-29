# Matrix V7 · Salir cuando falta continuidad a los 15 minutos

**Veredicto del 29 de diciembre de 2026. Mantener V4 como referencia y descartar esta regla de V7.** La peor operación mejoró 56 USD. Salir antes en 75 casos costó 345 USD en total y la variante perdió dinero con fricción duplicada. Al retirar NVDA, V7 mejoró 207 USD sobre V4, pero quedó 122 USD por debajo del cierre fijo y perdió 496 USD bajo estrés.

## Comparación en USD

Simulación de 10.000 USD por cuenta. Una opción 0DTE por operación. 749 sesiones entre el 02/01/2024 y el 24/12/2026. Entrada a las 10:32 ET. Se mantienen señales, contratos, compras y salida H3 como control. El efectivo de referencia rinde cero. Las cifras son acumuladas. Peor significa resultado individual mínimo. Ahorro es la diferencia de netos sobre todas las perdedoras de V4, incluidas las que empeoraron. Se sacrifica una ganadora si pasa de positiva a cero o negativa. En el brazo aleatorio se muestran medias de 10.000 sorteos, incluida la media de sus mínimos.

| Universo y método | N | Neto | Peor | Ahorro en pérdidas | Ganadoras sacrificadas | Cambio en ganadoras | Neto estrés |
|---|---:|---:|---:|---:|---:|---:|---:|
| Todos · V4 | 163 | +1.070 | −204 | 0 | 0 de 71 | 0 | +301,50 |
| Todos · V7 | 163 | +725 | −148 | +1.148 | 16 de 71 | −1.493 | −31 |
| Todos · Fija | 163 | +646 | −148 | +2.644 | 22 de 71 | −3.068 | −103 |
| Todos · Azar | 163 | +878,89 | −192,80 | +1.337,45 | 10,84 de 71 | −1.528,56 | +119,51 |
| Sin NVDA · V4 | 104 | −169 | −204 | 0 | 0 de 41 | 0 | −707 |
| Sin NVDA · V7 | 104 | +38 | −148 | +941 | 7 de 41 | −734 | −496 |
| Sin NVDA · Fija | 104 | +160 | −148 | +2.016 | 11 de 41 | −1.687 | −370,50 |
| Sin NVDA · Azar | 104 | +6,10 | −192,80 | +1.033,81 | 5,46 de 41 | −858,71 | −528,71 |

[Resumen](resumen.csv) · [Ahorro y sacrificio](desglose.csv) · [Estrés](estres.csv) · [Sorteos](aleatorio.csv)

## Qué reveló la señal

A las 10:47 ya habían salido 12 ganadoras y había tres instrucciones H3 pendientes. Las 15 se respetaron y aportaron 2.006 USD. Quedaban 148 contratos elegibles, todos con datos para decidir y con bid válido al minuto siguiente. La regla V7 cerró 75, de los cuales 48 correspondían a otros símbolos y 27 a NVDA. El cierre fijo afectó a los 148. En las 104 operaciones sin NVDA hubo 93 elegibles.

- De las 75 marcadas, 59 (78,7 %) terminaron en pérdida con V4. De las otras 73, perdieron 33 (45,2 %). Ese contraste describe el resultado desde la compra. Para decidir a las 10:47 importa cuánto se gana o pierde **desde ese momento** al seguir dentro.
- Las 75 marcadas sumaban −3.127 USD al vender desde las 10:48 y −2.782 USD siguiendo H3. Mantenerlas recuperaba en promedio 4,60 USD por contrato frente a la salida V7. Las otras 73 sumaban +1.767 con salida fija y +1.846 con H3. Dentro de esta muestra, ambos grupos mejoraron en agregado al mantener.
- De las 92 pérdidas de V4, 36 mejoraron en 1.544 USD, 22 empeoraron en 396 y 34 quedaron iguales. Solo una pasó a ganancia. El ahorro neto de 1.148 se divide en +1.320 sobre las 65 pérdidas de dirección adversa y −172 sobre las 27 con movimiento favorable. Las etiquetas se definen en la salida de V4 y jamás entran en la decisión.
- Las 16 ganadoras sacrificadas pasaron de +870 a −623 USD. Las otras 55 no cambiaron. El mayor perjuicio fue TSLA el 21/08/2026, de +172 a −127 USD. La mayor mejora fue SPY el 05/02/2026, de −194 a −16. La peor de V7 fue SPY el 05/03/2026, −148 frente a −98 con H3.
- En NVDA las 59 operaciones de V4 dieron +1.239 y las de V7 +687. Ahorro +207 y coste de nueve ganadoras sacrificadas −759, diferencia −552. Los demás símbolos ahorran 941 en perdedoras, pero siete ganadoras pasan de +428 a −306. V7 mejora 207 netos sobre esa muestra.
- En 2024, 2025 y 2026 hasta el corte, V7 menos V4 fue +248, −475 y −118 USD. Sin NVDA, +403, −227 y +31. La mejora sin NVDA depende de 2024.

[Operaciones V7](ordenes_V7.csv) · [Operaciones V4](ordenes_V4.csv) · [Contrafactual sobre cada contrato](contrafactual.csv) · [Desglose por grupo](grupos.csv)

## Ejecución y controles

Se usó el [backtest V4 original](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) y una [corrida nueva de QC LEAN para V7](https://www.quantconnect.com/project/41876298/742ebbf9f2cdf66c1267786f59a68311). Ambos con 326 fills nativos simulados, conciliados por contrato, fecha, precio, lado, cantidad, tiempo, comisión y saldo, sin inventario ni órdenes pendientes al terminar. Las 163 salidas H3 en sombra reprodujeron las originales en hora, cruce y neto. En la nueva corrida se evaluaron simultáneamente los cuatro métodos con y sin NVDA. Fija y Azar son simulaciones en sombra dentro de QC. El análisis sin NVDA excluye sus 59 operaciones sin buscar reemplazos ni reentrenar la selección. Mide dependencia económica, no cómo operaría un modelo que nunca hubiese visto NVDA.

A las 10:47 se evaluó el cambio de punto medio del subyacente desde la compra, positivo para calls si sube y para puts si baja. Si el cambio firmado era cero o negativo y H3 no había disparado, se vendía al primer bid válido desde las 10:48. H3 continúa en paralelo y sigue alimentando los datos de entrenamiento. Los tres disparos pendientes tuvieron prioridad. Fija cierra a las 10:48 sin exigir la falta de avance. Azar elige sin reemplazo entre elegibles, igualando los recuentos de V7 por año y por NVDA/resto. El recuento final se usa solo para este control estadístico condicionado. No constituye una señal negociable. El 65 % de los sorteos igualó o superó V7 en toda la muestra y el 46,01 % sin NVDA. El peor resultado individual de cualquier sorteo fue −204 en ambas muestras. La media exacta del neto aleatorio, comprobada además por combinatoria, es +875,79 y +4,42 respectivamente. La tabla muestra la realización Monte Carlo registrada por QC.

Precios de barras de un minuto, compra al ask y salida al bid con tamaño publicado, un dólar por lado. Se observaron 9.779 de 9.780 barras posibles de opción en la hora posterior. El 12/12/2025 faltó una barra admisible de NVDA. No faltaron ni se inventaron precios de salida. La simulación no mide latencia intraminuto o profundidad de libro real. El estrés añade un dólar y otra media horquilla por extremo. Con retraso adicional de una barra en todas las salidas, V7 dio +923 frente a +1.096 de V4. Sin NVDA, +195 frente a −72. Con retraso y fricción doble, +161 frente a +322 y −343,50 frente a −616 sin NVDA.

[Protocolo previo](../PROTOCOLO.md) con SHA256 080585cabc87bbd6e7f24e19a1bf39b2a7f577b19442e4ecc1d418fdc90b05bf. En 10.000 remuestreos pareados de 36 meses, el intervalo percentil del 95 % de V7 menos V4 fue [−1.545, +800] USD, y sin NVDA [−888, +1.212]. En la comparación bootstrap con Azar se usa la esperanza condicional exacta para evitar ruido de simulación. [Ver intervalos](intervalos.csv). Historial ya explorado. La señal identifica contratos que suelen acabar mal, pero no demostró que venderlos antes mejore su valor neto. El protocolo impide ajustar hora o umbral en estas fechas.

## Reproducción local sin red

Con Python 3, NumPy y pandas desde la carpeta superior, ejecutar en orden `python -B verificar.py`, `python -B test7.py`, `python -B analisis.py` y `python -B control.py`. Se comprueban los hashes, se prueban los casos de precedencia de órdenes, se reconstruyen las tablas y se contrastan con la medición en QC y los valores teóricos de la aleatorización. V7.py es el main de LEAN y mf_signals_*.py son sus módulos. V7.id.json y ref/TRES.id.json identifican las simulaciones. Para repetir en nube se necesita acceso a los datos de QuantConnect. Los resultados posteriores podrían cambiar por revisiones de datos.
