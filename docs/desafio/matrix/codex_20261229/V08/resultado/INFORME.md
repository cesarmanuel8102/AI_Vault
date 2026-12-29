# Matrix V8 · ¿cuándo merece la pena esperar?

**Veredicto del juez tras el contraste adversarial del 29/12/2026.** Descartar esta regla de V8 sin recalibrarla. Mantener V4 como referencia experimental. V8 recuperó seis ganadoras sacrificadas por V7, pero no superó a V4 en el universo completo. De los 301 USD adicionales frente a V7, 299 procedieron de una sola operación en TSLA.

## Resultado histórico

Del 02/01/2024 al 24/12/2026, 749 sesiones, capital inicial 10.000 USD por cuenta, una opción 0DTE por entrada. Importes acumulados en USD tras cruce de puntas y comisión de un dólar por lado. Peor es el mínimo por operación. Ganadora sacrificada significa que V4 ganaba y la variante acaba en cero o pérdida. En este ensayo todas las sacrificadas acabaron en pérdida. El ahorro suma la diferencia en las perdedoras originales, incluidas las que empeoraron.

| Universo | Versión | Operaciones | Ganadas | Neto | Peor | Ganadoras sacrificadas | Ahorro en perdedoras | Neto con fricción doble |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Completo | V4 | 163 | 71 | +1.070 | −204 | 0 de 71 | 0 | +301,50 |
| Completo | V7 | 163 | 56 | +725 | −148 | 16 de 71 | +1.148 | −31 |
| Completo | V8 | 163 | 61 | +1.026 | −204 | 10 de 71 | +716 | +263,50 |
| Sin NVDA | V4 | 104 | 41 | −169 | −204 | 0 de 41 | 0 | −707 |
| Sin NVDA | V7 | 104 | 35 | +38 | −148 | 7 de 41 | +941 | −496 |
| Sin NVDA | V8 | 104 | 37 | +243 | −204 | 4 de 41 | +541 | −296 |

V8 ahorró 716 USD en las pérdidas de V4 y restó 760 USD en las ganadoras. La diferencia es −44. Excluida NVDA ahorró 541 y restó 129, diferencia +412. La peor pérdida de V8 corresponde a AVGO el 13/12/2024. V7 perdía 127 en esa entrada. Sin NVDA, V8 superó a V7 en 205 USD. El resultado de V8 atribuible a las 59 operaciones de NVDA fue +783 USD.

[Resumen](resumen.csv) · [Desglose por año](anual.csv) · [Grupos de V4](grupos.csv) · [Las 163 entradas](contrafactual.csv)

## Regla y evidencia

[Protocolo previo](../PROTOCOLO.md) con SHA256 114d975c0907b1ab6eac6eec7138d6f247e00108ab22fdca1ca944a4b15c0fb2. Euler defendió la recuperación del activo y la opción. Aristóteles exigió superar estrictamente el ask anterior. Hume pidió evaluar el dinero incremental de esperar incluso si el resultado final es negativo. Copérnico fijó la desigualdad estricta y los criterios de descarte antes de medir.

A las 10:47 ET ya habían cerrado 12 operaciones y tres tenían prioridad de salida H3. Entre las 148 elegibles, 75 no habían avanzado desde la compra de las 10:32 y V7 las cerraba desde las 10:48. V8 mantuvo la misma opción hasta la salida H3 de V4 solo si, entre las 10:42 y las 10:47, se recuperaba el punto medio del subyacente en la dirección de la operación y el bid de la opción superaba el ask de las 10:42. Se exigieron barras terminadas, sin relleno, con dos puntas y tamaño. No faltaron datos para decidir en las 75. Las otras 88 operaciones siguieron intactas.

| Muestra que cortaba V7 | Mantener | Ganadoras V4 retenidas | Perdedoras V4 retenidas | Mejora por ganadoras | Cambio por perdedoras | Cambio neto vs V7 |
|---|---:|---:|---:|---:|---:|---:|
| Total 75 | 20 | 6 de 16 | 14 de 59 | +733 | −432 | +301 |
| Sin NVDA 48 | 15 | 3 de 7 | 12 de 41 | +605 | −400 | +205 |

V8 identificó el 37,5 % de las recuperaciones. La proporción que terminó ganando con H3 fue 30 % entre las 20 seleccionadas y 18,2 % entre las 55 descartadas, frente al 21,3 % de los 75 casos. Sin NVDA fue 20 % entre 15 frente al 12,1 % entre 33. Estas proporciones se conocen al cierre. Entre las 20 mantenidas, esperar mejoró 10 resultados y empeoró 10. Cuatro de las 14 perdedoras perdieron menos gracias a la espera. Las otras diez empeoraron. El 22/10/2026, SPY pasó de +9 en V7 a −44 en V8, lo que explica que seis rescates produjeran solo cinco ganancias adicionales en el total. El mayor perjuicio frente a V7 fue SPY el 05/02/2026, de −16 a −194.

[Las 75 decisiones](casos75.csv) · [Matriz de clasificación y utilidad de esperar](discriminacion.csv)

## Robustez

- **Concentración.** TSLA el 21/08/2026 pasó de −127 en V7 a +172 en V8. Al retirar esa observación, la ventaja frente a V7 baja a +2 USD y a −94 sin NVDA. El cambio frente a V7 por año fue −274, +187 y +388 USD en 2024, 2025 y 2026 hasta el corte. Frente a V4 fue −26, −288 y +270 USD.
- **Control aleatorio.** En 10.000 sorteos se retuvo el mismo número de posiciones dentro de cada año y grupo NVDA/resto entre las 75. La esperanza exacta de rescates aleatorios fue 3,60 en total y 2,02 sin NVDA. El 9,37 % de los sorteos rescató al menos seis en total. El 14,26 % igualó o superó el neto de V8. Sin NVDA, el 31,82 % rescató al menos tres y el 11,72 % igualó o superó el neto. El placebo es un contraste estadístico condicionado a los recuentos, no una estrategia operable.
- **Incertidumbre.** En 10.000 remuestreos pareados por 36 meses, intervalos percentiles al 95 % del cambio neto de V8 frente a V4 de −786 a +687 USD y frente a V7 de −575 a +1.258. Sin NVDA fueron de −49 a +921 y de −646 a +1.150, respectivamente. Las fechas ya se habían investigado y no permiten validación prospectiva.
- **Ejecución.** En estrés se añadió media horquilla y un dólar adicional por extremo. Con un minuto extra de retraso en todas las salidas, V8 dio +1.125 frente a +1.096 de V4 y +923 de V7. Con ambas penalizaciones dio +358 frente a +322 y +161. Sin NVDA y ambas penalizaciones V8 dejó −218. La mejora con retraso no compensa los criterios fallidos y no se propone esperar otro minuto tras ver este resultado. Las barras de un minuto no prueban el precio alcanzable intrabar.

[Comparaciones pareadas](intervalos.csv) · [Control aleatorio](placebo.csv) · [Costes y latencia](estres.csv)

## Verificación

Nueva corrida [V8 en QC](https://www.quantconnect.com/project/41876671/4f6e1a79b5ccdf222529ce25b3f999d3) con reproducción simultánea de los controles [V4](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) y [V7](https://www.quantconnect.com/project/41876298/742ebbf9f2cdf66c1267786f59a68311). Se verificaron las tres series de 326 fills simulados nativos, 978 en total. Contrato, cantidad, lado, fecha, minuto, precio, comisión, saldo y cierre sin órdenes ni inventario pendientes. Mismas compras en las tres. La exclusión de NVDA se calculó sobre la misma cinta en LEAN y localmente, sin reemplazar operaciones ni alterar el entrenamiento. Mide dependencia del resultado respecto a NVDA. No simula un algoritmo que nunca vio ese activo.

Para reconstruir sin red con Python 3, NumPy y pandas, desde la carpeta superior ejecutar `python -B verificar.py`, `python -B test8.py`, `python -B analisis.py` y `python -B independiente.py`. El último script usa solo la biblioteca estándar y calcula los netos desde los eventos de órdenes. El algoritmo de QC es V8.py con los módulos mf_signals_*.py. El código, los recibos de las corridas y las órdenes simuladas permiten auditar las cifras. Repetir en QC requiere acceso a los datos históricos correspondientes.
