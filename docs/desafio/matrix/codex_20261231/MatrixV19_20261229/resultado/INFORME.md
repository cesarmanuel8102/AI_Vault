# Matrix V19 · Más oportunidades, diversificación, tamaño y horario

[QC · simulación](https://www.quantconnect.com/project/41899183/e6f18362e10c60ffe81ebac9f287f557) · [Dictamen posterior](../DICTAMEN.md) · [Debate previo](../COMITE.md) · [Protocolo](../PROTOCOLO.md)

V17 conserva al titular y veta calls directas que se deterioran entre 10:28 y 10:31. V18-H4 añade el segundo puesto, sin promoverlo si se rechaza el titular. Las 15 variantes se aplican sobre V18-H4. Las etiquetas H1 a H4 de esta tabla corresponden exclusivamente a V19.

1. **H1 · Más puestos.** Congela hasta cuatro del ranking suplementario TRES a las 10:31 y exige igual hora de entrada que el titular. El tercer y cuarto puesto no sustituyen al titular.
2. **H2 · Diversificación.** Veta secundarios del mismo sector histórico o con correlación absoluta de 0,70 o más con alguno ya admitido, sobre 20 rendimientos diarios previos. Si falta historia sincronizada se excluye el secundario. Los ETF no reciben sector ficticio.
3. **H3 · Tamaño.** Tras reservar una unidad por entrada, permite como máximo un contrato extra al día para la compra de mayor margen esperado positivo, descontando el ancho y 2 USD. Se exige profundidad en ambas puntas y volumen para dos en las dos comprobaciones previas. La salida del segundo espera un bid válido posterior si no hay dos disponibles.
4. **H4 · Mediodía.** Recalcula TRES en los candidatos suplementarios a las 12:31 usando el impulso 11:30–12:30, preserva el gap de apertura y aplica las mismas reglas con dos horas de desplazamiento. Los activos ya comprados se excluyen sin sustituirlos.

Se evaluaron 1.251 sesiones desde enero de 2022 al 28/12/2026. Entrenamiento anterior. Se usan los 1.174 días de señal de la cinta, con 1163 sesiones aptas por horario para la segunda ventana y 181 con ranking de mediodía. La independencia temporal no queda demostrada. Sin NVDA se descarta la ventana cuando es titular o su puesto cuando es secundario. Los ETF pueden incluirla. Las comparaciones usan precios históricos simulados y no requieren conexión al broker.

Cuenta de 10.000 USD por variante. Prima diaria limitada por la cinta sin reutilizar desembolsos. Una entrada es un activo y señal, con uno o dos contratos. Neto en USD acumulado por el periodo, al ask para entrar, al bid para salir y con 1 USD de comisión por lado y contrato. Estrés añade otro dólar y media horquilla por lado. Efectivo a 0. Δ op. es la diferencia de conteos. La atribución por identificador distingue entradas nuevas de eliminadas. Peor agrupa contratos de una señal. Día suma todos los cierres de esa jornada. DD desde el máximo al cierre, partiendo del capital inicial. No mide el mínimo intradía.

## Con NVDA

| Variante | Op. | Contratos | Δ op. 17 | Δ op. 18 | Neto | Δ USD 17 | Δ USD 18 | Estrés | Peor | Día | DD | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V17 | 83 | 83 | 0 | −12 | 1680 | 0 | −631 | 1258,5 | −168 | −168 | −367 | −3,62 |
| V18-H4 | 95 | 95 | 12 | 0 | 2311 | 631 | 0 | 1799,5 | −168 | −168 | −340 | −3,26 |
| H1 | 112 | 112 | 29 | 17 | 2100 | 420 | −211 | 1448 | −261 | −174 | −469 | −3,74 |
| H2 | 85 | 85 | 2 | −10 | 1972 | 292 | −339 | 1535 | −168 | −168 | −284 | −2,78 |
| H1+H2 | 93 | 93 | 10 | −2 | 1900 | 220 | −411 | 1416 | −168 | −168 | −369 | −3,13 |
| H3 | 95 | 119 | 12 | 0 | 1976 | 296 | −335 | 1346 | −336 | −336 | −574 | −5,49 |
| H1+H3 | 112 | 136 | 29 | 17 | 1765 | 85 | −546 | 994,5 | −336 | −336 | −704 | −5,66 |
| H2+H3 | 85 | 109 | 2 | −10 | 1637 | −43 | −674 | 1081,5 | −336 | −336 | −518 | −5,06 |
| H1+H2+H3 | 93 | 117 | 10 | −2 | 1565 | −115 | −746 | 962,5 | −336 | −336 | −604 | −4,97 |
| H4 | 145 | 145 | 62 | 50 | 1678 | −2 | −633 | 931,5 | −226 | −265 | −542 | −4,99 |
| H1+H4 | 171 | 171 | 88 | 76 | 1190 | −490 | −1121 | 235 | −261 | −265 | −667 | −6,03 |
| H2+H4 | 132 | 132 | 49 | 37 | 1501 | −179 | −810 | 843,5 | −226 | −265 | −542 | −5,17 |
| H1+H2+H4 | 142 | 142 | 59 | 47 | 1471 | −209 | −840 | 751 | −226 | −265 | −592 | −5,49 |
| H3+H4 | 144 | 168 | 61 | 49 | 1350 | −330 | −961 | 488,5 | −336 | −336 | −684 | −6,34 |
| H1+H3+H4 | 170 | 194 | 87 | 75 | 862 | −818 | −1449 | −208 | −336 | −336 | −822 | −7,09 |
| H2+H3+H4 | 131 | 155 | 48 | 36 | 1173 | −507 | −1138 | 400,5 | −336 | −336 | −684 | −6,57 |
| H1+H2+H3+H4 | 141 | 165 | 58 | 46 | 1143 | −537 | −1168 | 308 | −336 | −336 | −734 | −6,86 |

### Qué produjo la diferencia frente a V18-H4

| Regla | Nuevas | Nuevas ganan | Neto nuevas | Omitidas | Ganadoras perdidas | Neto omitido | Δ en comunes | Δ total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 | 17 | 6 | −211 | 0 | 0 | 0 | 0 | −211 |
| H2 | 0 | 0 | 0 | 10 | 4 | 339 | 0 | −339 |
| H3 | 0 | 0 | 0 | 0 | 0 | 0 | −335 | −335 |
| H4 | 50 | 20 | −633 | 0 | 0 | 0 | 0 | −633 |
| H1+H2+H3+H4 | 56 | 23 | −494 | 10 | 4 | 339 | −335 | −1168 |

La diferencia se obtiene sumando el neto de las entradas nuevas y el cambio de tamaño en las comunes, y restando el neto de las omitidas. Se conserva la señal con el mismo identificador incluso si cambia su cantidad.

### Prima, tamaño y concentración

| Variante | Primas acumuladas | Prima máx. día | Neto / prima % | Prima NVDA % | HHI | Extras | Neto extras | Salidas partidas | Entradas PM | Neto PM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V17 | 12134 | 299 | 13,85 | 20,43 | 0,17 | 0 | 0 | 0 | 0 | 0 |
| V18-H4 | 14031 | 358 | 16,47 | 24,72 | 0,17 | 0 | 0 | 0 | 0 | 0 |
| H1 | 17156 | 609 | 12,24 | 21,38 | 0,15 | 0 | 0 | 0 | 0 | 0 |
| H2 | 12532 | 358 | 15,74 | 20,86 | 0,17 | 0 | 0 | 0 | 0 | 0 |
| H3 | 18712 | 584 | 10,56 | 18,53 | 0,18 | 24 | −335 | 2 | 0 | 0 |
| H4 | 18705 | 415 | 8,97 | 30,28 | 0,17 | 0 | 0 | 0 | 50 | −633 |
| H1+H2+H3+H4 | 23118 | 707 | 4,94 | 20,04 | 0,15 | 24 | −335 | 2 | 48 | −422 |

HHI es la suma de las participaciones de prima por activo al cuadrado. Mayor valor indica más concentración. Neto por prima usa primas acumuladas, no patrimonio. Las últimas cuatro columnas pueden coincidir en un contrato adicional de mediodía, por lo que no se deben sumar.

### Aporte marginal

| Regla | Mejor | Igual | Peor | Mínimo Δ | Máximo Δ | Mejor estrés | Mejor estrés sin mejor día |
|---|---:|---:|---:|---:|---:|---:|---:|
| H1 | 0 | 0 | 8 | −488 | −30 | 0 | 0 |
| H2 | 2 | 0 | 6 | −339 | 281 | 2 | 2 |
| H3 | 0 | 0 | 8 | −335 | −328 | 0 | 0 |
| H4 | 0 | 0 | 8 | −910 | −422 | 0 | 0 |

Cada fila compara los ocho pares de variantes que se diferencian solo en esa regla. No son muestras independientes.

### Incertidumbre del incremento respecto a V18-H4

| Regla | Coste | Δ | Sin mejor día | Meses con Δ | Inf. 95 % | Sup. 95 % | Inf. simultáneo | Sup. simultáneo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 | neto | −211 | −475 | 14 | −1057 | 582 | −1454 | 1032 |
| H1 | estres | −351,5 | −578,5 | 14 | −1189,5 | 401,5 | −1562,38 | 859,38 |
| H2 | neto | −339 | −395 | 9 | −1037 | 195 | −1294,44 | 616,44 |
| H2 | estres | −264,5 | −328,5 | 9 | −930,5 | 251 | −1178,76 | 649,76 |
| H3 | neto | −335 | −488 | 19 | −1152 | 474 | −1581,08 | 911,08 |
| H3 | estres | −453,5 | −600,5 | 19 | −1277,5 | 345,5 | −1697 | 790 |
| H4 | neto | −633 | −743 | 30 | −1532,03 | 163 | −1926,11 | 660,11 |
| H4 | estres | −868 | −974 | 30 | −1803,5 | −49,5 | −2206,94 | 470,94 |
| H1+H2+H3+H4 | neto | −1168 | −1321 | 44 | −2435,03 | 107 | −3121,36 | 785,36 |
| H1+H2+H3+H4 | estres | −1491,5 | −1638,5 | 44 | −2778 | −207 | −3467,53 | 484,53 |

### Resultados anuales en USD

| metodo | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|
| H1 | −111 | 530 | 618 | 943 | 120 |
| H1+H2+H3+H4 | −170 | 554 | 234 | 755 | −230 |
| H2 | −111 | 203 | 356 | 1179 | 345 |
| H3 | −177 | 204 | 859 | 1111 | −21 |
| H4 | −104 | 552 | 398 | 571 | 261 |
| V17 | −111 | 43 | 356 | 1179 | 213 |
| V18-H4 | −111 | 352 | 668 | 1057 | 345 |

## Sin NVDA

| Variante | Op. | Contratos | Δ op. 17 | Δ op. 18 | Neto | Δ USD 17 | Δ USD 18 | Estrés | Peor | Día | DD | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V17 | 60 | 60 | 0 | −1 | 1116 | 0 | −160 | 796,5 | −168 | −168 | −256 | −2,52 |
| V18-H4 | 61 | 61 | 1 | 0 | 1276 | 160 | 0 | 947,5 | −168 | −168 | −245 | −2,35 |
| H1 | 67 | 67 | 7 | 6 | 878 | −238 | −398 | 516 | −261 | −174 | −295 | −2,82 |
| H2 | 61 | 61 | 1 | 0 | 1276 | 160 | 0 | 947,5 | −168 | −168 | −245 | −2,35 |
| H1+H2 | 66 | 66 | 6 | 5 | 1139 | 23 | −137 | 785,5 | −168 | −168 | −295 | −2,82 |
| H3 | 61 | 85 | 1 | 0 | 941 | −175 | −335 | 494 | −336 | −336 | −559 | −4,86 |
| H1+H3 | 67 | 91 | 7 | 6 | 543 | −573 | −733 | 62,5 | −336 | −336 | −677 | −6,03 |
| H2+H3 | 61 | 85 | 1 | 0 | 941 | −175 | −335 | 494 | −336 | −336 | −559 | −4,86 |
| H1+H2+H3 | 66 | 90 | 6 | 5 | 804 | −312 | −472 | 332 | −336 | −336 | −677 | −5,9 |
| H4 | 85 | 85 | 25 | 24 | 1261 | 145 | −15 | 804,5 | −168 | −168 | −298 | −2,59 |
| H1+H4 | 97 | 97 | 37 | 36 | 839 | −277 | −437 | 307,5 | −261 | −174 | −366 | −3,27 |
| H2+H4 | 85 | 85 | 25 | 24 | 1261 | 145 | −15 | 804,5 | −168 | −168 | −298 | −2,59 |
| H1+H2+H4 | 93 | 93 | 33 | 32 | 1129 | 13 | −147 | 627,5 | −168 | −168 | −366 | −3,18 |
| H3+H4 | 85 | 109 | 25 | 24 | 926 | −190 | −350 | 351 | −336 | −336 | −603 | −5,23 |
| H1+H3+H4 | 97 | 121 | 37 | 36 | 504 | −612 | −772 | −146 | −336 | −336 | −723 | −6,44 |
| H2+H3+H4 | 85 | 109 | 25 | 24 | 926 | −190 | −350 | 351 | −336 | −336 | −603 | −5,23 |
| H1+H2+H3+H4 | 93 | 117 | 33 | 32 | 794 | −322 | −482 | 174 | −336 | −336 | −723 | −6,28 |

### Qué produjo la diferencia frente a V18-H4

| Regla | Nuevas | Nuevas ganan | Neto nuevas | Omitidas | Ganadoras perdidas | Neto omitido | Δ en comunes | Δ total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 | 6 | 1 | −398 | 0 | 0 | 0 | 0 | −398 |
| H2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| H3 | 0 | 0 | 0 | 0 | 0 | 0 | −335 | −335 |
| H4 | 24 | 12 | −15 | 0 | 0 | 0 | 0 | −15 |
| H1+H2+H3+H4 | 32 | 14 | −147 | 0 | 0 | 0 | −335 | −482 |

La diferencia se obtiene sumando el neto de las entradas nuevas y el cambio de tamaño en las comunes, y restando el neto de las omitidas. Se conserva la señal con el mismo identificador incluso si cambia su cantidad.

### Prima, tamaño y concentración

| Variante | Primas acumuladas | Prima máx. día | Neto / prima % | Prima NVDA % | HHI | Extras | Neto extras | Salidas partidas | Entradas PM | Neto PM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V17 | 9655 | 299 | 11,56 | 0 | 0,21 | 0 | 0 | 0 | 0 | 0 |
| V18-H4 | 9918 | 358 | 12,87 | 0 | 0,2 | 0 | 0 | 0 | 0 | 0 |
| H1 | 11046 | 577 | 7,95 | 0 | 0,2 | 0 | 0 | 0 | 0 | 0 |
| H2 | 9918 | 358 | 12,87 | 0 | 0,2 | 0 | 0 | 0 | 0 | 0 |
| H3 | 14599 | 584 | 6,45 | 0 | 0,24 | 24 | −335 | 2 | 0 | 0 |
| H4 | 12107 | 415 | 10,41 | 0 | 0,16 | 0 | 0 | 0 | 24 | −15 |
| H1+H2+H3+H4 | 17939 | 707 | 4,43 | 0 | 0,18 | 24 | −335 | 2 | 27 | −10 |

HHI es la suma de las participaciones de prima por activo al cuadrado. Mayor valor indica más concentración. Neto por prima usa primas acumuladas, no patrimonio. Las últimas cuatro columnas pueden coincidir en un contrato adicional de mediodía, por lo que no se deben sumar.

### Aporte marginal

| Regla | Mejor | Igual | Peor | Mínimo Δ | Máximo Δ | Mejor estrés | Mejor estrés sin mejor día |
|---|---:|---:|---:|---:|---:|---:|---:|
| H1 | 0 | 0 | 8 | −422 | −132 | 0 | 0 |
| H2 | 4 | 4 | 0 | 0 | 290 | 4 | 2 |
| H3 | 0 | 0 | 8 | −335 | −335 | 0 | 0 |
| H4 | 0 | 0 | 8 | −39 | −10 | 0 | 0 |

Cada fila compara los ocho pares de variantes que se diferencian solo en esa regla. No son muestras independientes.

### Incertidumbre del incremento respecto a V18-H4

| Regla | Coste | Δ | Sin mejor día | Meses con Δ | Inf. 95 % | Sup. 95 % | Inf. simultáneo | Sup. simultáneo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 | neto | −398 | −521 | 6 | −1093 | 146 | −1355,05 | 559,05 |
| H1 | estres | −431,5 | −549,5 | 6 | −1144,01 | 125 | −1413,9 | 550,9 |
| H2 | neto | 0 | 0 | 0 | 0 | 0 | — | — |
| H2 | estres | 0 | 0 | 0 | 0 | 0 | — | — |
| H3 | neto | −335 | −488 | 19 | −1152 | 474 | −1581,08 | 911,08 |
| H3 | estres | −453,5 | −600,5 | 19 | −1277,5 | 345,5 | −1697 | 790 |
| H4 | neto | −15 | −125 | 19 | −498 | 459 | −744,63 | 714,63 |
| H4 | estres | −143 | −249 | 19 | −650 | 338 | −898,64 | 612,64 |
| H1+H2+H3+H4 | neto | −482 | −635 | 36 | −1483 | 533 | −2018,33 | 1054,33 |
| H1+H2+H3+H4 | estres | −773,5 | −920,5 | 36 | −1788 | 238,5 | −2320,6 | 773,6 |

### Resultados anuales en USD

| metodo | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|
| H1 | −111 | 375 | 277 | 390 | −53 |
| H1+H2+H3+H4 | −119 | 548 | 468 | 362 | −465 |
| H2 | −111 | 339 | 327 | 651 | 70 |
| H3 | −177 | 191 | 518 | 705 | −296 |
| H4 | −53 | 539 | 327 | 424 | 24 |
| V17 | −111 | 179 | 327 | 651 | 70 |
| V18-H4 | −111 | 339 | 327 | 651 | 70 |

## Reproducibilidad

QC ejecutó con órdenes de LEAN la combinación completa con NVDA. Las demás carteras se calcularon dentro del algoritmo sobre la misma secuencia de datos. Se verificaron sus 330 órdenes simuladas por contrato, cantidad, hora, precio, lado y comisión. Saldo $11,143.00, comisiones -$330.00. Sin órdenes ni posiciones finales. Se cotejaron las 288 candidatas titulares y 202 segundas de V18, junto con ambas referencias monetarias, y se conciliaron unidades, beneficio y peor unidad para las 34 carteras. La salida de texto se contrastó por su longitud y por la huella publicada cuando estuvo disponible o por doble lectura. SHA-256 local de la traza 552c325a58b67c8739696b77808a98dc384c9bb589ac238a76e72e76011daa6e.

La tabla de candidatas contiene todas las referencias de V18. Para las candidatas nuevas retiene solo los turnos donde un titular habría podido pasar el filtro inicial. El contador de turnos de mediodía con ranking incluye también los que no podían pasar. Los datos de minuto no prueban el orden intraminuto de llegada de la orden y el precio.

Intervalos por remuestreo conjunto de 60 meses con ceros, último mes parcial, 50.000 réplicas, semilla 172912. El percentil 95 del máximo absoluto estandarizado ajusta conjuntamente quince variantes, dos universos y dos costes. No corrige las versiones previas ni garantiza generalización. Contraste primario de la combinación completa frente a V18-H4. Los demás resultados son exploratorios.

[Resumen](resumen.csv) · [Atribución](atribucion.csv) · [Marginales](marginal.csv) · [Intervalos](intervalos.csv) · [Contratos](contratos.csv) · [Operaciones](operaciones.csv) · [Días](diario.csv) · [Años](anual.csv) · [Activos](activos.csv) · [Candidatas](candidatas.csv) · [Filtros](filtros.csv) · [Algoritmo](../V19.py) · [Reglas](../mf_signals_v19.py) · [Auditoría](../auditar19.py) · [ID y hashes](../V19.id.json)
