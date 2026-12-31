# Matrix V18 · Tendencia, estructura, mercado y segunda posición

[Resultado en QC](https://www.quantconnect.com/project/41898282/85b6b983570a437bc0c002496843665e) · [Fallo y conclusiones](../DICTAMEN.md) · [Comité](../COMITE.md) · [Protocolo previo](../PROTOCOLO.md)

Una simulación de opciones 0DTE en LEAN. La muestra de evaluación incluye 1.251 sesiones desde enero de 2022 hasta el 28/12/2026 y 1.174 señales candidatas. V14-E constituye la referencia previa al veto. V17 cancela una call de entrada directa si el cierre de las 10:31 ET fue inferior al de las 10:28. Las cuatro ideas se aplican sobre V17. Las 15 configuraciones son alternativas, no sumas de carteras.

1. **H1, tendencia.** Volver a comprar una call cancelada solo si abrió por encima del cierre previo, avanzó desde la apertura y la pendiente de los 20 cierres previos fue positiva.
2. **H2, estructura.** Vetar si los retornos de los 240 minutos regulares terminados a las 10:16 y los siguientes 15 minutos contradicen la dirección. Se excluye el salto nocturno. Es una adaptación, no una copia del módulo ETF de HIVE.
3. **H3, mercado.** Vetar si SPY y al menos 6 sectores de 11 se oponen al lado desde la apertura, con todos los datos presentes.
4. **H4, riesgo compartido.** Conservar el primer clasificado e incluir el segundo del ranking suplementario solo si ambos cumplen las reglas en el mismo minuto y sus primas juntas respetan el límite de la señal. No hay sustitución. Se comprueba tanto en directas de las 10:32 como en rescates de las 10:38.

USD sobre 10.000 iniciales por cuenta, acumulados en todo el periodo. Entrada al ask y salida al bid. Un dólar por contrato y lado. Estrés añade otro dólar y media horquilla por lado. Efectivo sin remuneración. Salida al primer bid válido después de alcanzar el umbral de movimiento favorable o desde 11:32. Sin NVDA, sus días de titular quedan vacíos. Si era segundo, se excluye solo ese contrato. Los ETF conservan exposición indirecta.

Peor es el resultado neto mínimo por contrato. Día mide el peor resultado sumando contratos simultáneos. DD mide la caída máxima desde pico según cierres diarios, con capital inicial incluido. G14 y G17 cuentan ganadoras de cada referencia que dejaron de ejecutarse aunque otra ganara el mismo día. En V14-E respecto a V17 se puede recuperar una ganadora, sin sacrificar ninguna de V17.

## Con NVDA

| Variante | Op. | Neto | Δ14 | Δ17 | Estrés | Peor | Día | DD | DD % | G14 | G17 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 94 | 1404 | 0 | −276 | 943 | −168 | −168 | −460 | −4,54 | 0 | 0 |
| V17 | 83 | 1680 | 276 | 0 | 1258,5 | −168 | −168 | −367 | −3,62 | 1 | 0 |
| H1 | 83 | 1680 | 276 | 0 | 1258,5 | −168 | −168 | −367 | −3,62 | 1 | 0 |
| H2 | 76 | 1625 | 221 | −55 | 1240,5 | −168 | −168 | −405 | −4 | 5 | 4 |
| H1+H2 | 76 | 1625 | 221 | −55 | 1240,5 | −168 | −168 | −405 | −4 | 5 | 4 |
| H3 | 66 | 1263 | −141 | −417 | 928,5 | −168 | −168 | −297 | −2,92 | 12 | 11 |
| H1+H3 | 66 | 1263 | −141 | −417 | 928,5 | −168 | −168 | −297 | −2,92 | 12 | 11 |
| H2+H3 | 62 | 1267 | −137 | −413 | 955,5 | −168 | −168 | −297 | −2,6 | 14 | 13 |
| H1+H2+H3 | 62 | 1267 | −137 | −413 | 955,5 | −168 | −168 | −297 | −2,6 | 14 | 13 |
| H4 | 95 | 2311 | 907 | 631 | 1799,5 | −168 | −168 | −340 | −3,26 | 1 | 0 |
| H1+H4 | 96 | 2225 | 821 | 545 | 1706,5 | −168 | −168 | −340 | −3,29 | 1 | 0 |
| H2+H4 | 86 | 2315 | 911 | 635 | 1857 | −168 | −168 | −322 | −3,09 | 5 | 4 |
| H1+H2+H4 | 87 | 2229 | 825 | 549 | 1764 | −168 | −168 | −322 | −3,12 | 5 | 4 |
| H3+H4 | 71 | 1406 | 2 | −274 | 1039,5 | −168 | −168 | −297 | −2,69 | 12 | 11 |
| H1+H3+H4 | 72 | 1320 | −84 | −360 | 946,5 | −168 | −168 | −297 | −2,71 | 12 | 11 |
| H2+H3+H4 | 67 | 1410 | 6 | −270 | 1066,5 | −168 | −168 | −297 | −2,56 | 14 | 13 |
| H1+H2+H3+H4 | 68 | 1324 | −80 | −356 | 973,5 | −168 | −168 | −297 | −2,58 | 14 | 13 |

### Aporte de cada regla

Cada regla se añade por separado a los ocho subconjuntos de las otras tres. Los contrastes se solapan. Una cuenta de ocho resultados favorables no equivaldría a ocho réplicas independientes.

| Regla | Mejora | Igual | Empeora | Δ mín. | Δ máx. | Mejora bajo estrés | Mejora sin mejor día |
|---|---:|---:|---:|---:|---:|---:|---:|
| H1 | 0 | 4 | 4 | −86 | 0 | 0 | 0 |
| H2 | 6 | 0 | 2 | −55 | 4 | 6 | 0 |
| H3 | 0 | 0 | 8 | −905 | −358 | 0 | 0 |
| H4 | 8 | 0 | 0 | 57 | 690 | 8 | 4 |

### Riesgo y utilización del límite

| Método | Días | Pares | Neto segundas | Dos pérdidas | Máx. prima/día | Primas acumuladas | Minutos × contratos | Comisiones |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 94 | 0 | 0 | 0 | 299 | 13063 | 4396 | 188 |
| V17 | 83 | 0 | 0 | 0 | 299 | 12134 | 3792 | 166 |
| H4 | 83 | 12 | 631 | 1 | 358 | 14031 | 4386 | 190 |
| H1+H2+H3+H4 | 62 | 6 | 57 | 2 | 310 | 10602 | 3073 | 136 |

H4 · 83 titulares. Sin segundo en el ranking para 32. Superan los filtros y coinciden en hora 13 pares antes del límite de gasto. Descarta por prima 1. Admite 12 pares, 10 con igual sentido, 2 con sentido opuesto. El sentido no mide la exposición a un mismo sector.

H1+H2+H3+H4 · 62 titulares. Sin segundo en el ranking para 32. Superan los filtros y coinciden en hora 7 pares antes del límite de gasto. Descarta por prima 1. Admite 6 pares, 6 con igual sentido, 0 con sentido opuesto. El sentido no mide la exposición a un mismo sector.

### Neto incremental frente a V17

| Método | Coste | Δ | Sin mejor día | Meses con Δ | Inf. 95 % | Sup. 95 % | Inf. simultáneo | Sup. simultáneo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 | neto | 0 | 0 | 0 | 0 | 0 | — | — |
| H1 | estres | 0 | 0 | 0 | 0 | 0 | — | — |
| H2 | neto | −55 | −87 | 6 | −175 | 44 | −214,61 | 104,61 |
| H2 | estres | −18 | −54,5 | 6 | −132,01 | 91,5 | −179,08 | 143,08 |
| H3 | neto | −417 | −537 | 14 | −1012 | 123 | −1238,57 | 404,57 |
| H3 | estres | −330 | −457 | 14 | −900 | 200,51 | −1125,1 | 465,1 |
| H4 | neto | 631 | 404 | 11 | −31 | 1441 | −428,4 | 1690,4 |
| H4 | estres | 541 | 325,5 | 11 | −93 | 1313 | −471,7 | 1553,7 |
| H1+H2+H3+H4 | neto | −356 | −583 | 20 | −1128 | 448 | −1490,95 | 778,95 |
| H1+H2+H3+H4 | estres | −285 | −500,5 | 20 | −1038,5 | 497,01 | −1390,93 | 820,93 |

### Desglose anual

| metodo | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|
| H1 | −111 | 43 | 356 | 1179 | 213 |
| H1+H2+H3+H4 | −197 | 2 | 554 | 782 | 183 |
| H2 | −111 | −24 | 366 | 1179 | 215 |
| H3 | −111 | −10 | 317 | 884 | 183 |
| H4 | −111 | 352 | 668 | 1057 | 345 |
| V14-E | −186 | 1 | 356 | 1179 | 54 |
| V17 | −111 | 43 | 356 | 1179 | 213 |

## Sin NVDA

| Variante | Op. | Neto | Δ14 | Δ17 | Estrés | Peor | Día | DD | DD % | G14 | G17 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 69 | 902 | 0 | −214 | 548,5 | −168 | −168 | −349 | −3,44 | 0 | 0 |
| V17 | 60 | 1116 | 214 | 0 | 796,5 | −168 | −168 | −256 | −2,52 | 1 | 0 |
| H1 | 60 | 1116 | 214 | 0 | 796,5 | −168 | −168 | −256 | −2,52 | 1 | 0 |
| H2 | 56 | 1049 | 147 | −67 | 751,5 | −168 | −168 | −285 | −2,81 | 4 | 3 |
| H1+H2 | 56 | 1049 | 147 | −67 | 751,5 | −168 | −168 | −285 | −2,81 | 4 | 3 |
| H3 | 50 | 679 | −223 | −437 | 418 | −168 | −168 | −297 | −2,73 | 9 | 8 |
| H1+H3 | 50 | 679 | −223 | −437 | 418 | −168 | −168 | −297 | −2,73 | 9 | 8 |
| H2+H3 | 48 | 673 | −229 | −443 | 424,5 | −168 | −168 | −297 | −2,73 | 10 | 9 |
| H1+H2+H3 | 48 | 673 | −229 | −443 | 424,5 | −168 | −168 | −297 | −2,73 | 10 | 9 |
| H4 | 61 | 1276 | 374 | 160 | 947,5 | −168 | −168 | −245 | −2,35 | 1 | 0 |
| H1+H4 | 61 | 1276 | 374 | 160 | 947,5 | −168 | −168 | −245 | −2,35 | 1 | 0 |
| H2+H4 | 57 | 1209 | 307 | 93 | 902,5 | −168 | −168 | −245 | −2,37 | 4 | 3 |
| H1+H2+H4 | 57 | 1209 | 307 | 93 | 902,5 | −168 | −168 | −245 | −2,37 | 4 | 3 |
| H3+H4 | 50 | 679 | −223 | −437 | 418 | −168 | −168 | −297 | −2,73 | 9 | 8 |
| H1+H3+H4 | 50 | 679 | −223 | −437 | 418 | −168 | −168 | −297 | −2,73 | 9 | 8 |
| H2+H3+H4 | 48 | 673 | −229 | −443 | 424,5 | −168 | −168 | −297 | −2,73 | 10 | 9 |
| H1+H2+H3+H4 | 48 | 673 | −229 | −443 | 424,5 | −168 | −168 | −297 | −2,73 | 10 | 9 |

### Aporte de cada regla

Cada regla se añade por separado a los ocho subconjuntos de las otras tres. Los contrastes se solapan. Una cuenta de ocho resultados favorables no equivaldría a ocho réplicas independientes.

| Regla | Mejora | Igual | Empeora | Δ mín. | Δ máx. | Mejora bajo estrés | Mejora sin mejor día |
|---|---:|---:|---:|---:|---:|---:|---:|
| H1 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| H2 | 0 | 0 | 8 | −67 | −6 | 4 | 0 |
| H3 | 0 | 0 | 8 | −597 | −376 | 0 | 0 |
| H4 | 4 | 4 | 0 | 0 | 160 | 4 | 0 |

### Riesgo y utilización del límite

| Método | Días | Pares | Neto segundas | Dos pérdidas | Máx. prima/día | Primas acumuladas | Minutos × contratos | Comisiones |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V14-E | 69 | 0 | 0 | 0 | 299 | 10468 | 3186 | 138 |
| V17 | 60 | 0 | 0 | 0 | 299 | 9655 | 2702 | 120 |
| H4 | 60 | 1 | 160 | 0 | 358 | 9918 | 2749 | 122 |
| H1+H2+H3+H4 | 48 | 0 | 0 | 0 | 292 | 8331 | 2147 | 96 |

H4 · 60 titulares. Sin segundo en el ranking para 32. Superan los filtros y coinciden en hora 1 pares antes del límite de gasto. Descarta por prima 0. Admite 1 pares, 0 con igual sentido, 1 con sentido opuesto. El sentido no mide la exposición a un mismo sector.

H1+H2+H3+H4 · 48 titulares. Sin segundo en el ranking para 32. Superan los filtros y coinciden en hora 0 pares antes del límite de gasto. Descarta por prima 0. Admite 0 pares, 0 con igual sentido, 0 con sentido opuesto. El sentido no mide la exposición a un mismo sector.

### Neto incremental frente a V17

| Método | Coste | Δ | Sin mejor día | Meses con Δ | Inf. 95 % | Sup. 95 % | Inf. simultáneo | Sup. simultáneo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 | neto | 0 | 0 | 0 | 0 | 0 | — | — |
| H1 | estres | 0 | 0 | 0 | 0 | 0 | — | — |
| H2 | neto | −67 | −88 | 4 | −185 | 25 | −223,36 | 89,36 |
| H2 | estres | −45 | −74 | 4 | −152,5 | 58 | −193,35 | 103,35 |
| H3 | neto | −437 | −520 | 9 | −971 | 12 | −1146,32 | 272,32 |
| H3 | estres | −378,5 | −465,5 | 9 | −878 | 49,5 | −1048 | 291 |
| H4 | neto | 160 | 0 | 1 | 0 | 480 | −289,99 | 609,99 |
| H4 | estres | 151 | 0 | 1 | 0 | 453 | −273,68 | 575,68 |
| H1+H2+H3+H4 | neto | −443 | −526 | 10 | −987,02 | 20 | −1172,42 | 286,42 |
| H1+H2+H3+H4 | estres | −372 | −459 | 10 | −884 | 72 | −1061,56 | 317,56 |

### Desglose anual

| metodo | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|
| H1 | −111 | 179 | 327 | 651 | 70 |
| H1+H2+H3+H4 | −111 | 0 | 327 | 491 | −34 |
| H2 | −111 | 112 | 327 | 651 | 70 |
| H3 | −111 | 6 | 327 | 491 | −34 |
| H4 | −111 | 339 | 327 | 651 | 70 |
| V14-E | −186 | 137 | 327 | 651 | −27 |
| V17 | −111 | 179 | 327 | 651 | 70 |

## Control de calidad

Coinciden las 288 candidatas originales y registros de entrada y salida con V17. En las 94 compras de V14-E, 1 no tuvieron historia completa para H2 y 2 quedaron sin dato completo de mercado en H3. En esos casos se conservó la decisión previa. Se registraron 202 candidatos a segundo puesto. Cada huella de la traza se verificó contra la estadística publicada por QC cuando estuvo disponible, o mediante descarga doble y longitud.

QC ejecutó la combinación H1+H2+H3+H4 con NVDA en el libro nativo de LEAN. Se conciliaron sus 136 órdenes simuladas, símbolos, vencimientos, strikes, cantidades, horas, precios y comisiones. Saldo final $11,324.00, comisiones -$136.00. Sin posiciones ni órdenes pendientes al terminar. Las restantes 33 carteras se calcularon en paralelo dentro del mismo backtest. La reconstrucción independiente comprobó para las 34 carteras cantidad de operaciones, neto y peor operación. La ejecución al precio del mismo minuto no prueba que el precio dure hasta la recepción de una orden real.

Se remuestrearon juntos 60 meses con meses en cero y último mes parcial, 50.000 veces, semilla 172912. Los intervalos simultáneos usan el percentil 95 del máximo absoluto estandarizado de desviaciones del remuestreo entre los 15 subconjuntos, dos universos y dos medidas de coste frente a V17. Se omiten límites simultáneos cuando no hay dispersión. No corrigen las decisiones de investigación previas a esta versión. Son datos ya examinados. El contraste principal es la combinación completa frente a V17. No elegir el máximo retrospectivo como validación.

[Resumen](resumen.csv) · [Atribución](atribucion.csv) · [Marginales](marginal.csv) · [Intervalos](intervalos.csv) · [Operaciones](operaciones.csv) · [Días con señal](diario.csv) · [Años](anual.csv) · [Pares](pares.csv) · [Candidatas](oportunidades.csv) · [Algoritmo](../V18.py) · [Reglas](../mf_signals_v18.py) · [Control](../auditar18.py) · [Identificadores](../V18.id.json)
