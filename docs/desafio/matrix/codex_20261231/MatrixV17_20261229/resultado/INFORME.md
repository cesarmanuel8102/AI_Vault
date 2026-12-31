# Matrix V17 · Qué hacer cuando falla una señal del Scanner

[Backtest en QuantConnect](https://www.quantconnect.com/project/41896989/91d2825b584bb3770764ec13fb9a9747) · [Protocolo](../PROTOCOLO.md) · [Decisión previa del juez](../JUEZ.md) · [Conclusión](../DICTAMEN.md)

## Pregunta y comparación

Una call pierde valor tanto en una caída como en una pausa. ¿La alarma permite comprar rentablemente la put contraria o solo evitar la compra original? El defensor señala la oportunidad de capturar la primera caída. Estadística exige superar a quedarse en efectivo. Microestructura advierte del coste de cruzar las puntas y riesgo exige comprobar un minuto de latencia. [Fiscal](../Debate_H1.md) · [Defensa](../Debate_H2.md) · [Objeción](../Debate_H3.md) · [Ejecución](../Debate_H4.md).

Se evaluaron 1.251 sesiones de 2022 a 28/12/2026, con entrenamiento previo y 1.174 señales de partida. USD acumulados por cuenta de 10.000, un contrato 0DTE como máximo al día, entrada al ask y salida al bid con 1 USD por lado. Bajo estrés se añade 1 USD y media horquilla por lado. El efectivo rinde cero. DD es la mayor caída desde máximo de saldo al cierre, no mide la pérdida intradía. Retirar NVDA excluye sus fechas sin reemplazo. Los ETF pueden seguir expuestos a la compañía.

Una alarma significa que de 10:28 a 10:31 ET el subyacente fue contra la dirección de la entrada. Las estrategias cambian solo las alertas correspondientes. Los rescates son entradas de la base que requieren confirmación a las 10:37. Para esperar se exige liquidez en 10:37 y 10:38. Para la put contraria se elige el strike ATM a las 10:30, con liquidez en 10:31 y 10:32. Se conserva el disparador de salida de V14-E orientado al lado comprado. Al no activarse, se busca la primera cotización válida desde las 11:32. Ningún cierre se ha completado con un precio inventado.

1. **Cancelar** omite la call directa alertada. La expansión aumenta la preselección suplementaria de 5 acciones y 5 ETF a 10 y 10, con el mismo núcleo y ranking.
2. **Reanudar** exige que la put directa alertada recupere la tesis bajista a las 10:37 para entrar a las 10:38. VetarPut cancela y DemorarPut espera hasta 10:38 sin exigir ese movimiento.
3. **Esperar** exige avance y volumen de la call alertada antes de entrar a las 10:38. **Invertir** compra la put contraria a las 10:32. Call33 y Put33 retrasan la entrada un minuto con revalidación.
4. **Persistir** omite el rescate de put si el movimiento adverso sigue presente a las 10:37 frente a las 10:28. PersistirAmbos extiende la regla a rescates de calls.

Una ganadora sacrificada es una operación positiva de V14-E que pasa a efectivo o a un resultado no positivo. La columna «Omit.» identifica las que pasan a efectivo. «Recup.» cuenta pérdidas que pasan a ganancias. Las filas son alternativas excluyentes. No se suman entre sí.

## Preselección original

288 candidatas seleccionadas a las 10:31. 67 no revalidaron a las 10:32 y 127 no completaron el requisito de rescate. Quedan 94 operaciones base.

### Con NVDA

| Método | Op. | Neto | Δ base | Estrés | Peor | DD | DD % | Sacrif. | Omit. | Recup. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 94 | 1404 | 0 | 943 | −168 | −460 | −4,54 | 0 | 0 | 0 |
| Cancelar | 83 | 1680 | 276 | 1258,5 | −168 | −367 | −3,62 | 1 | 1 | 0 |
| Reanudar | 84 | 979 | −425 | 574 | −219 | −475 | −4,68 | 6 | 5 | 0 |
| VetarPut | 79 | 1171 | −233 | 790,5 | −168 | −444 | −4,37 | 8 | 8 | 0 |
| DemorarPut | 92 | 1061 | −343 | 603,5 | −219 | −487 | −4,69 | 2 | 0 | 0 |
| Esperar | 84 | 1649 | 245 | 1222 | −168 | −367 | −3,62 | 1 | 1 | 0 |
| Invertir | 92 | 1758 | 354 | 1293,5 | −168 | −349 | −2,89 | 1 | 0 | 4 |
| Call33 | 93 | 1321 | −83 | 863,5 | −168 | −462 | −4,54 | 1 | 1 | 0 |
| Put33 | 92 | 1765 | 361 | 1300,5 | −168 | −302 | −2,92 | 1 | 0 | 4 |
| Persistir | 90 | 1436 | 32 | 989 | −153 | −611 | −6,03 | 2 | 2 | 0 |
| PersistirAmbos | 89 | 1285 | −119 | 843 | −153 | −611 | −6,03 | 3 | 3 | 0 |

Solo en calls directas con alarma, frente a efectivo en esas mismas fechas. Incluye alertas sin ejecución a cero. Los intervalos del 95 % se calculan por meses.

| Alternativa | Alertas | Op. | Gana | Pierde | Neto | Estrés | Peor | Sin mejor | Inf. | Sup. | Inf. estrés | Sup. estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 11 | 11 | 1 | 10 | −276 | −315,5 | −60 | −327 | −562 | −26 | −626,5 | −49,49 |
| Esperar | 11 | 1 | 0 | 1 | −31 | −36,5 | −31 | −31 | −93 | 0 | −109,5 | 0 |
| Invertir | 11 | 9 | 4 | 5 | 78 | 35 | −57 | −84 | −227 | 415 | −270,5 | 355,5 |
| Call33 | 11 | 10 | 0 | 10 | −359 | −395 | −69 | −359 | −675 | −112 | −737 | −125,5 |
| Put33 | 11 | 9 | 4 | 5 | 85 | 42 | −47 | −65 | −177 | 406 | −220,5 | 344 |

### Sin NVDA

| Método | Op. | Neto | Δ base | Estrés | Peor | DD | DD % | Sacrif. | Omit. | Recup. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 69 | 902 | 0 | 548,5 | −168 | −349 | −3,44 | 0 | 0 | 0 |
| Cancelar | 60 | 1116 | 214 | 796,5 | −168 | −256 | −2,52 | 1 | 1 | 0 |
| Reanudar | 60 | 404 | −498 | 102,5 | −219 | −364 | −3,58 | 6 | 5 | 0 |
| VetarPut | 55 | 596 | −306 | 319 | −168 | −333 | −3,27 | 8 | 8 | 0 |
| DemorarPut | 67 | 559 | −343 | 209 | −219 | −364 | −3,59 | 2 | 0 | 0 |
| Esperar | 61 | 1085 | 183 | 760 | −168 | −256 | −2,52 | 1 | 1 | 0 |
| Invertir | 67 | 1081 | 179 | 729,5 | −168 | −245 | −2,38 | 1 | 0 | 3 |
| Call33 | 68 | 822 | −80 | 472 | −168 | −346 | −3,43 | 1 | 1 | 0 |
| Put33 | 67 | 1082 | 180 | 731 | −168 | −245 | −2,39 | 1 | 0 | 3 |
| Persistir | 66 | 862 | −40 | 519,5 | −153 | −459 | −4,53 | 2 | 2 | 0 |
| PersistirAmbos | 66 | 862 | −40 | 519,5 | −153 | −459 | −4,53 | 2 | 2 | 0 |

Solo en calls directas con alarma, frente a efectivo en esas mismas fechas. Incluye alertas sin ejecución a cero. Los intervalos del 95 % se calculan por meses.

| Alternativa | Alertas | Op. | Gana | Pierde | Neto | Estrés | Peor | Sin mejor | Inf. | Sup. | Inf. estrés | Sup. estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 9 | 9 | 1 | 8 | −214 | −248 | −60 | −265 | −474 | 12 | −530 | −9,5 |
| Esperar | 9 | 1 | 0 | 1 | −31 | −36,5 | −31 | −31 | −93 | 0 | −109,5 | 0 |
| Invertir | 9 | 7 | 3 | 4 | −35 | −67 | −57 | −80 | −277 | 187 | −320,5 | 154,5 |
| Call33 | 9 | 8 | 0 | 8 | −294 | −324,5 | −69 | −294 | −586 | −73 | −641,01 | −84 |
| Put33 | 9 | 7 | 3 | 4 | −34 | −65,5 | −47 | −74 | −221 | 141 | −265 | 108 |

### Trayectoria del subyacente

Directas con y sin alarma, incluyendo NVDA. Las medias están en puntos básicos desde el cierre de 10:32 hasta cierre de 10:38 y medio cotizado de 11:32. Los signos describen al subyacente. El neto corresponde a la opción con su propia salida.

| Lado | Alarma | Número | Ganan | Neto | Obs. 38 | Caídas | pb a 10:38 | Obs. 11:32 | pb a 11:32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| call | 0 | 16 | 9 | 441 | 16 | 6 | 6,84 | 16 | 28,07 |
| call | 1 | 11 | 1 | −276 | 11 | 5 | −2,29 | 11 | −36,85 |
| put | 0 | 22 | 12 | 462 | 22 | 12 | −11,82 | 22 | −13,28 |
| put | 1 | 15 | 8 | 233 | 15 | 11 | −7,97 | 15 | −13,36 |

Call · 4 alertas con control del mismo ticker y lado, emparejado por movimiento desde apertura hasta 10:28 más cercano. Medias a 10:38 de -22.6 pb en las alertas y 20.3 pb en los controles. Hay 3 fechas de control distintas. Comparación descriptiva con reposición y sin restricción temporal, ajena a la selección de operaciones.

Put · 8 alertas con control del mismo ticker y lado, emparejado por movimiento desde apertura hasta 10:28 más cercano. Medias a 10:38 de -8.4 pb en las alertas y -6.5 pb en los controles. Hay 6 fechas de control distintas. Comparación descriptiva con reposición y sin restricción temporal, ajena a la selección de operaciones.

## Preselección ampliada

343 candidatas seleccionadas a las 10:31. 96 no revalidaron a las 10:32 y 148 no completaron el requisito de rescate. Quedan 99 operaciones base.

### Con NVDA

| Método | Op. | Neto | Δ base | Estrés | Peor | DD | DD % | Sacrif. | Omit. | Recup. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 99 | 703 | 0 | 208,5 | −187 | −891 | −7,72 | 0 | 0 | 0 |
| Cancelar | 87 | 922 | 219 | 479 | −187 | −698 | −6,03 | 2 | 2 | 0 |
| Reanudar | 87 | 365 | −338 | −61,5 | −219 | −788 | −7,1 | 7 | 6 | 0 |
| VetarPut | 80 | 612 | −91 | 220,5 | −168 | −526 | −4,74 | 10 | 10 | 0 |
| DemorarPut | 96 | 292 | −411 | −196 | −252 | −1040 | −9,22 | 2 | 0 | 0 |
| Esperar | 88 | 891 | 188 | 442,5 | −187 | −729 | −6,3 | 2 | 2 | 0 |
| Invertir | 96 | 967 | 264 | 485,5 | −187 | −633 | −5,48 | 2 | 0 | 4 |
| Call33 | 98 | 643 | −60 | 153,5 | −187 | −915 | −7,95 | 1 | 1 | 0 |
| Put33 | 96 | 1019 | 316 | 537 | −187 | −574 | −4,97 | 2 | 0 | 4 |
| Persistir | 95 | 759 | 56 | 279,5 | −187 | −819 | −7,1 | 2 | 2 | 0 |
| PersistirAmbos | 95 | 759 | 56 | 279,5 | −187 | −819 | −7,1 | 2 | 2 | 0 |

Solo en calls directas con alarma, frente a efectivo en esas mismas fechas. Incluye alertas sin ejecución a cero. Los intervalos del 95 % se calculan por meses.

| Alternativa | Alertas | Op. | Gana | Pierde | Neto | Estrés | Peor | Sin mejor | Inf. | Sup. | Inf. estrés | Sup. estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 12 | 12 | 2 | 9 | −219 | −270,5 | −61 | −270 | −594 | 79 | −675,5 | 43,5 |
| Esperar | 12 | 1 | 0 | 1 | −31 | −36,5 | −31 | −31 | −93 | 0 | −109,5 | 0 |
| Invertir | 12 | 9 | 4 | 5 | 45 | 6,5 | −57 | −83 | −158 | 260 | −192 | 203,5 |
| Call33 | 12 | 11 | 2 | 9 | −279 | −325,5 | −69 | −322 | −688 | 17 | −765 | −12 |
| Put33 | 12 | 9 | 4 | 5 | 97 | 58 | −47 | −61 | −141 | 398 | −172 | 332 |

### Sin NVDA

| Método | Op. | Neto | Δ base | Estrés | Peor | DD | DD % | Sacrif. | Omit. | Recup. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 77 | 495 | 0 | 97 | −187 | −730 | −6,5 | 0 | 0 | 0 |
| Cancelar | 67 | 618 | 123 | 265,5 | −187 | −633 | −5,63 | 2 | 2 | 0 |
| Reanudar | 65 | 190 | −305 | −140 | −219 | −594 | −5,51 | 7 | 6 | 0 |
| VetarPut | 59 | 350 | −145 | 51 | −168 | −462 | −4,27 | 10 | 10 | 0 |
| DemorarPut | 74 | 117 | −378 | −274,5 | −252 | −846 | −7,72 | 2 | 0 | 0 |
| Esperar | 68 | 587 | 92 | 229 | −187 | −664 | −5,9 | 2 | 2 | 0 |
| Invertir | 74 | 525 | 30 | 141,5 | −187 | −733 | −6,51 | 2 | 0 | 2 |
| Call33 | 76 | 427 | −68 | 34 | −187 | −762 | −6,81 | 1 | 1 | 0 |
| Put33 | 74 | 547 | 52 | 164,5 | −187 | −694 | −6,17 | 2 | 0 | 2 |
| Persistir | 74 | 479 | −16 | 93 | −187 | −730 | −6,51 | 2 | 2 | 0 |
| PersistirAmbos | 74 | 479 | −16 | 93 | −187 | −730 | −6,51 | 2 | 2 | 0 |

Solo en calls directas con alarma, frente a efectivo en esas mismas fechas. Incluye alertas sin ejecución a cero. Los intervalos del 95 % se calculan por meses.

| Alternativa | Alertas | Op. | Gana | Pierde | Neto | Estrés | Peor | Sin mejor | Inf. | Sup. | Inf. estrés | Sup. estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 10 | 10 | 2 | 7 | −123 | −168,5 | −60 | −174 | −376 | 104 | −441,5 | 68,51 |
| Esperar | 10 | 1 | 0 | 1 | −31 | −36,5 | −31 | −31 | −93 | 0 | −109,5 | 0 |
| Invertir | 10 | 7 | 2 | 5 | −93 | −124 | −57 | −138 | −333 | 125 | −379 | 89,5 |
| Call33 | 10 | 9 | 2 | 7 | −191 | −231,5 | −69 | −234 | −482 | 34 | −545 | 7,5 |
| Put33 | 10 | 7 | 2 | 5 | −71 | −101 | −47 | −111 | −257 | 103 | −300,51 | 74,5 |

### Trayectoria del subyacente

Directas con y sin alarma, incluyendo NVDA. Las medias están en puntos básicos desde el cierre de 10:32 hasta cierre de 10:38 y medio cotizado de 11:32. Los signos describen al subyacente. El neto corresponde a la opción con su propia salida.

| Lado | Alarma | Número | Ganan | Neto | Obs. 38 | Caídas | pb a 10:38 | Obs. 11:32 | pb a 11:32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| call | 0 | 18 | 9 | 299 | 18 | 8 | 6,34 | 18 | 34,93 |
| call | 1 | 12 | 2 | −219 | 12 | 7 | −0,51 | 12 | −21,73 |
| put | 0 | 22 | 10 | 74 | 22 | 11 | −10,69 | 22 | 1,24 |
| put | 1 | 19 | 10 | 91 | 19 | 13 | −9,71 | 19 | −14,32 |

Hay 19 operaciones sin coincidencia exacta de fecha, activo, sentido y strike en la base original. Pueden reemplazar operaciones del mismo día. Su neto aislado de -260 USD no representa el incremento de cartera.

Call · 6 alertas con control del mismo ticker y lado, emparejado por movimiento desde apertura hasta 10:28 más cercano. Medias a 10:38 de -18.3 pb en las alertas y 2.7 pb en los controles. Hay 6 fechas de control distintas. Comparación descriptiva con reposición y sin restricción temporal, ajena a la selección de operaciones.

Put · 12 alertas con control del mismo ticker y lado, emparejado por movimiento desde apertura hasta 10:28 más cercano. Medias a 10:38 de -12.1 pb en las alertas y -6.6 pb en los controles. Hay 9 fechas de control distintas. Comparación descriptiva con reposición y sin restricción temporal, ajena a la selección de operaciones.

## Auditoría y límites

LEAN ejecutó Invertir con NVDA en la lista original. Se verificaron las 184 órdenes simuladas por contrato, tipo, sentido, cantidad, precio, hora y comisión. Saldo $11,758.00, comisiones -$184.00, sin órdenes pendientes ni posiciones finales. Los demás resultados son libros paralelos calculados en LEAN. La API no devolvió hash0 ni hash1. Se verificó por separado y en conjunto la igualdad de las dos descargas, sus índices, las longitudes publicadas y las huellas SHA-256 locales abreviadas 69066938f251db04 y e0c35ecc71f64a08 y se cotejaron 44 resúmenes de número, neto y peor cierre. Las 288 observaciones originales, alertas y cotizaciones de referencia coinciden con V16.

Se remuestrearon conjuntamente los 60 meses, incluidos los meses sin operaciones y diciembre de 2026 parcial, en 50.000 repeticiones con semilla 172912. El contraste principal es Invertir menos Cancelar en el universo original incluyendo NVDA. Las demás pruebas son exploratorias. El historial se reutilizó para descubrir la regla de calls y los dos universos se solapan. La valoración al cierre del mismo minuto no demuestra prioridad en la cola ni que sobreviva a la latencia. Esta prueba no valida rentabilidad futura.

[Resumen](resumen.csv) · [Solo alertas de calls](contraste.csv) · [Detalle por fecha y método](libros.csv) · [Oportunidades y descartes](oportunidades.csv) · [Años](anual.csv) · [Símbolos](por_activo.csv) · [Trayectorias](trayectoria.csv) · [Controles](pares.csv) · [Código](../V17.py) · [Reglas](../mf_signals_v17.py) · [Conciliación](../auditar17.py) · [Identificadores y SHA](../V17.id.json)
