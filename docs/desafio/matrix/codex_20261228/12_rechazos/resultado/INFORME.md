# Matrix 0DTE · ¿Qué aporta la selección sobre los descartes?

**Veredicto histórico.** Conservar el filtro de la referencia fue la mejor decisión de las comparadas. Las tres ampliaciones redujeron el beneficio. Los datos son insuficientes para atribuir una habilidad predictiva estable al modelo. En las 55 posiciones de referencia, una sola operación aporta 415 de los 470 USD. El intervalo del 95 % frente a efectivo abarca pérdidas y ganancias.

Del 2 de enero de 2024 al 24 de diciembre de 2026. Todas las cuentas comienzan con 10.000 USD simulados, sin intereses, una compra diaria como máximo y un contrato entero. Cifras acumuladas en USD. La peor es la pérdida neta de una operación. Cada variante conserva las 55 compras y ventas originales al mismo precio y hora.

## Resultados nativos de QuantConnect

| QC | Cierres | Añade | Neto añadido | Neto total | Peor añadida | Peor total | Estrés total | Saldo |
|---|---|---|---|---|---|---|---|---|
| [AMP](https://www.quantconnect.com/project/41809114/5b1c8ad918d84b4b3bf42e4b1baa9d24) | 55 | 0 | 0 | +470 | — | -194 | +205 | 10470 |
| [MEC](https://www.quantconnect.com/project/41811449/9eadf66dcb3ff32b0572cfa154f59f2f) | 271 | 216 | -415 | +55 | -283 | -283 | -1506,5 | 10055 |
| [APR](https://www.quantconnect.com/project/41811933/cc263c11b9e716e023149994cf1fac80) | 88 | 33 | -375 | +95 | -225 | -225 | -346,5 | 10095 |
| [ORD](https://www.quantconnect.com/project/41812397/9052d8c0e0f5c77653ddcf4413b79878) | 263 | 208 | -1037 | -567 | -263 | -263 | -1793,5 | 9433 |
| Efectivo | 0 | 0 | 0 | 0 | — | — | 0 | 10000 |

AMP es la versión anterior. MEC ordena por impulso ajustado por coste. APR actualiza la predicción según errores pasados por símbolo y tipo de contrato, conserva la exigencia económica y ordena las que superan el veto por impulso ajustado por fricción. ORD ordena por expectativa en dólares, aunque sea negativa para todos. Son variantes separadas en las fechas donde AMP quedó libre a las 10:31 ET. En el estrés se cobra otro dólar y media horquilla adicional por ejecución. El neto ya incorpora cruce de puntas y un dólar por ejecución.

### Cuánto se añade por año y cuánto depende de un activo

| Brazo | 2024 | 2025 | 2026 parcial | Sin la mejor alta | Mejor ticker | Sin ese ticker | Estrés altas |
|---|---|---|---|---|---|---|---|
| MEC | -76 (42) | -572 (48) | +233 (126) | -1199 | NVDA | -1517 | -1711,5 |
| APR | 0 (0) | +133 (5) | -508 (28) | -547 | PLTR | -462 | -551,5 |
| ORD | -610 (35) | +523 (46) | -950 (127) | -1251 | NVDA | -2181 | -1998,5 |

Valores incrementales, con recuentos entre paréntesis. Retirar un ticker a posteriori mide concentración. No se sustituyeron compras ni se entrenó de nuevo el modelo.

### Dónde se pierde dinero en las operaciones añadidas

| Brazo | Grupo | N | A puntos medios | Cruce | Comisiones | Neto |
|---|---|---|---|---|---|---|
| MEC | Todos | 216 | +881,5 | -864,5 | -432 | -415 |
| MEC | Acciones | 195 | +983 | -794 | -390 | -201 |
| MEC | ETF | 21 | -101,5 | -70,5 | -42 | -214 |
| APR | Todos | 33 | -198,5 | -110,5 | -66 | -375 |
| APR | Acciones | 32 | -162,5 | -102,5 | -64 | -329 |
| APR | ETF | 1 | -36 | -8 | -2 | -46 |
| ORD | Todos | 208 | -75,5 | -545,5 | -416 | -1037 |
| ORD | Acciones | 175 | +151 | -441 | -350 | -640 |
| ORD | ETF | 33 | -226,5 | -104,5 | -66 | -397 |

## Auditoría de 2.217 candidatos

El control [AUD](https://www.quantconnect.com/project/41810946/188789ee6ff36b9dd38ec25201f6b971) replicó la referencia. El registro de investigación se truncó. La repetición técnica [REG](https://www.quantconnect.com/project/41812802/8831a3eaf6927271db30f7f5fd48fe2c) generó estadísticas derivadas con la misma lógica. Los 2.217 casos son pares activo y sesión. Incluyen las tres propuestas que fallaron la segunda revisión. Los precios de entrada y salida se marcan al ask y al bid, respectivamente. Una alternativa sin precio queda sin resultado.

| Panel | Casos | Sesiones | Medibles | Faltantes | Neto medio | Peor |
|---|---|---|---|---|---|---|
| ATM sin filtros | 2217 | 426 | 2170 | 47 | -15,81 | -2432 |
| Representantes 10:31 | 706 | 279 | 668 | 38 | -3,22 | -291 |
| Representantes 10:32 | 582 | 241 | 582 | 0 | -5,18 | -283 |

Las alternativas se solapan. La fila de las 10:31 es un recuento de la preselección. Su media solo incluye casos con resultado exportado y los ITM fallidos en la revalidación carecen de marca individual. La comparación de capacidad predictiva se restringe a la fila de las 10:32. La media ATM sin filtros se refiere al contrato más cercano al precio, incluso si excedía el límite de exposición o su horquilla era prohibitiva. Solo las carteras anteriores representan capital invertible bajo las reglas. Entre las alternativas físicamente posibles se utiliza ATM, o ITM si ATM no cumple a las 10:31 y el contrato de referencia supera el control original. No se sustituye al ganador del ranking cuando falla a las 10:32.

| Primer motivo de exclusión previo | Casos ATM medibles | Media neta | Peor |
|---|---|---|---|
| abs | 354 | -26,61 | -352 |
| atm | 118 | -82,41 | -2432 |
| cost | 3 | +8 | -96 |
| model | 1679 | -8,86 | -614 |
| pass | 3 | -71,67 | -204 |
| rel | 13 | -6,92 | -33 |

model indica falta de proyección positiva, abs y rel son límites de horquilla, atm es precio o disponibilidad del ATM de referencia, cost es margen insuficiente y pass identifica los tres finalistas rechazados a las 10:32. El motivo corresponde al candidato, cuyo desenlace ATM puede diferir del ITM.

## Prueba de generalización

| Comparación por sesión | N | MEC | ORD | Diferencia ORD menos MEC |
|---|---|---|---|---|
| misma | 154 | -494 | -494 | 0 |
| solo MEC | 21 | -185 | 0 | +185 |
| solo ORD | 13 | 0 | -331 | -331 |
| distinta con ambas | 89 | +264 | -212 | -476 |
| distinta sin entrar | 2 | 0 | 0 | 0 |

El 2024-03-01 MEC eligió NVDA (+784) y ORD eligió TSLA (-124). La diferencia total de -622 cambia a +286 al retirar esa fecha. Es un diagnóstico posterior de sensibilidad.

| Concordancia ponderada por sesión | Año | N días | Pares | Matrix | Impulso | Ajustada |
|---|---|---|---|---|---|---|
| Por año | 2024 | 42 | 90 | 55,2 % | 56,0 % | 51,6 % |
| Por año | 2025 | 46 | 192 | 64,1 % | 43,1 % | 63,6 % |
| Por año | 2026 | 115 | 234 | 55,4 % | 51,3 % | 57,8 % |

| Medida global | Observaciones | Media | Inferior 95 % | Superior 95 % |
|---|---|---|---|---|
| acierto_orden_matrix | 203 | 57,3 % | 52,6 % | 62,6 % |
| acierto_orden_impulso | 203 | 50,4 % | 45,1 % | 55,9 % |
| diferencia_orden | 203 | 6,9 % | -1,3 % | 15,3 % |
| diferencia_orden_apr | 203 | 0,5 % | -2,5 % | 3,3 % |

La concordancia mide con qué frecuencia la opción mejor puntuada de cada par terminó mejor que la otra, entre alternativas con revalidación superada y desenlace medible. Se excluyen empates de resultado y se promedia por día. Es un diagnóstico posterior. La selección de cartera se hizo antes de la revalidación.

| Panel de pronóstico | N | Real medio | Predicción | MAE original | MAE ajustado | MAE cero |
|---|---|---|---|---|---|---|
| panel | 582 | -5,18 | -33,96 | +78,14 | +78,22 | +81,64 |
| 2024 | 115 | -4,83 | -32,17 | +72,52 | +73,78 | +78,36 |
| 2025 | 160 | -13,25 | -33,88 | +76,19 | +78,03 | +82,34 |
| 2026 | 307 | -1,1 | -34,67 | +81,26 | +79,99 | +82,5 |
| A | 541 | -4,03 | -35,3 | +81,87 | +81,93 | +85,23 |
| F | 41 | -20,37 | -16,33 | +28,93 | +29,27 | +34,22 |
| ATM | 558 | -3,74 | -34,64 | +79,63 | +79,71 | +82,91 |
| ITM | 24 | -38,58 | -18,04 | +43,47 | +43,71 | +52 |
| con | 519 | -3,71 | -34,16 | +78,94 | +79,04 | +81,72 |
| sin | 63 | -17,3 | -32,3 | +71,52 | +71,52 | +80,95 |

MAE es el error absoluto medio en dólares por opción. El ajuste utiliza errores de trimestres anteriores del mismo símbolo y familia, con contracción de peso 20 hacia la previsión base. Se usan también alternativas no compradas. El valor cero sirve como referencia de error, independientemente de la cuenta en efectivo.

El veto original reconstruido sobre los mismos representantes (SIN) habría añadido 0 compras y 0 USD. APR cambia ese resultado en -375 USD. SIN se calculó desde los casos derivados y no tiene un backtest propio.

### Capacidad de distinguir una ganadora

| Método | Pronósticos positivos | Ganadoras detectadas | Perdedoras detectadas | Acierto |
|---|---|---|---|---|
| Matrix | 3 | 1 | 361 | 62,2 % |
| Con ajuste | 64 | 24 | 323 | 59,6 % |
| Siempre pérdida | 0 | 0 | 363 | 62,4 % |

De las 582 alternativas con condiciones físicas suficientes, 219 acabaron en positivo. Matrix proyectó una pérdida media de 33,96 USD frente a una pérdida observada de 5,18. El sesgo pesimista no implica que comprar las rechazadas genere beneficios. Las 582 alternativas suman +412 USD teóricos entre puntos medios, −2.262 USD por cruzar las puntas y −1.164 USD por comisiones. La pérdida agregada de 3.014 USD es un diagnóstico de contratos que se superponen, sin equivalencia con un saldo realizable.

Entre las 89 fechas con ambas compras y elecciones diferentes, Matrix ganó la comparación 52 veces. La ventaja media de esas fechas fue +102,81 USD y la desventaja en las otras -157,35. El acierto de ordenación no mide el tamaño de la pérdida relativa. Las dos selecciones pueden perder en una misma fecha.

La concordancia de Matrix supera en 6,9 puntos porcentuales a la mecánica en esta muestra, con intervalo de −1,3 a +15,3 puntos. El año 2025 explica buena parte de la diferencia. NVDA y TSLA concentran 377 de los 582 casos. No se ha probado que la comparación se traslade a otros activos.

### Siguiente prueba propuesta, sin ejecutar

Mantener un control en efectivo y la referencia congelada. Predecir el valor esperado por separado con la probabilidad de ganar, el tamaño de las ganancias y el de las pérdidas, usando cambios del punto medio para la parte bruta y restando una sola vez costes estimados antes de comprar. Aprender por grupos de liquidez y volatilidad con contracción hacia la muestra completa, dejando fuera un símbolo o grupo completo al evaluar. Contrastar con el selector simple y contra el veto original en meses futuros sin cambiar de umbral. Abandonar la variante si no mejora el neto de la referencia bajo estrés o si depende de un activo. Ajustar al historial conocido solo aporta evidencia exploratoria.

## Incertidumbre y verificación

| Método | Respecto a | Diferencia | Inferior 95 % | Superior 95 % |
|---|---|---|---|---|
| AMP | CASH | +470 | -1403,03 | +2367,05 |
| MEC | CASH | +55 | -3842,05 | +4071 |
| MEC | AMP | -415 | -4114,02 | +3692,05 |
| APR | CASH | +95 | -2318,03 | +2358 |
| APR | AMP | -375 | -1670 | +747,02 |
| APR | SIN | -375 | -1670 | +747,02 |
| ORD | CASH | -567 | -3763,05 | +2295,12 |
| ORD | AMP | -1037 | -3537,05 | +1402,05 |
| ORD | MEC | -622 | -4153,02 | +2528,03 |

Intervalos descriptivos por 10.000 remuestreos de los mismos 36 meses para cada alternativa, incluidos meses sin compras y diciembre parcial. Las fechas ya se habían explorado. No hay confirmación prospectiva, calibración de probabilidad futura ni corrección por todas las hipótesis históricas. Los resultados dependen de barras de minuto, comisiones fijas y fills simulados a las puntas de la barra. No acreditan ejecución real en el broker.

Los resultados nativos se conciliaron por orden, comisiones y saldo. Se cotejaron las elecciones de 749 sesiones de cada selector con la repetición técnica y cada resultado comprado contra su operación. QC omitió los hashes largos originales de las cintas, por lo que no pudo confirmarse su identidad byte a byte. QC omitió también el hash de REG. Dos lecturas con distinta paginación coincidieron en los 91 fragmentos y 72.433 caracteres. Se conserva su hash calculado localmente. Más detalles en README.md y en corridas.csv.

Protocolo SHA-256 19d9015660a25ac54be928ff84d87fc9902d42562ccf6fe795eaa0384ec9222e.

