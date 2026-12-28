# Matrix 0DTE · ¿Cuánto cuesta ejecutar la señal?

**2 de enero de 2024 a 24 de diciembre de 2026 · 749 sesiones · USD 10.000 por alternativa · un contrato por posición.** Cifras acumuladas en USD simulados. Efectivo sin intereses.

El filtro de liquidez a mercado deja **+470 USD**, mejora 2.616 USD frente al screener y pierde 149 USD en 2026. Usar límites además del filtro cambia el resultado en **-406 USD**. Ninguna variante cumplió todas las condiciones fijadas antes de medir.

## Resultados de QuantConnect LEAN

| QC | Intentos | Compras canceladas | Cerradas | Ganadoras | Ventas forzadas | Neto | Δ vs SCAN | Peor | Sin la mejor | Estrés |
|---|---|---|---|---|---|---|---|---|---|---|
| [SCAN](https://www.quantconnect.com/project/41783419/fc85d8dd7570adabcce4a5247e29d1e1) | 148 | 0 | 148 | 62 | 0 | -2146 | 0 | -459 | -2561 | -6124.5 |
| [LIQ](https://www.quantconnect.com/project/41784967/3bface5cfb418b3b319b582cef72e8cb) | 55 | 0 | 55 | 27 | 0 | +470 | +2616 | -194 | +55 | +205 |
| [LIM](https://www.quantconnect.com/project/41785094/ec43985011577614ad0e760acdaa5e45) | 148 | 82 | 66 | 27 | 30 | -231 | +1915 | -331 | -654 | -1361.5 |
| [BOTH](https://www.quantconnect.com/project/41785225/ded7a247526a0f10b61c40b484160dbf) | 55 | 25 | 30 | 12 | 16 | +64 | +2210 | -180 | -359 | -99.5 |
| Efectivo | 0 | 0 | 0 | 0 | 0 | 0 | +2146 | — | 0 | 0 |

SCAN es el screener de referencia. LIQ aplica el filtro y cruza a mercado. LIM mantiene los intentos de SCAN y envía límites. BOTH envía límites en los intentos de LIQ. Todas las cuentas terminan sin posiciones ni órdenes abiertas. Peor significa resultado neto de una operación cerrada.

| Método | 2024 | 2025 | 2026 parcial | Peor fecha | Contrato |
|---|---|---|---|---|---|
| SCAN | -69 (41) | -1066 (41) | -1011 (66) | 2026-04-29 | AMZN  260429C00265000 |
| LIQ | +211 (25) | +408 (10) | -149 (20) | 2026-02-05 | SPY   260205P00677000 |
| LIM | -572 (18) | -569 (17) | +910 (31) | 2025-01-17 | META  250117P00607500 |
| BOTH | -295 (12) | +183 (6) | +176 (12) | 2024-11-21 | QQQ   241121P00498000 |

Cada año muestra neto y número de operaciones. La medida de estrés añade USD 1 por cada ejecución y media horquilla adicional por cada extremo en su barra de ejecución, sobre el precio efectivamente simulado. Las compras canceladas se conservan con resultado cero. No hay intereses ni rentabilidad sobre el efectivo ocioso.

## Dónde se pierde dinero

El control [AUD](https://www.quantconnect.com/project/41784922/4b52f1e7d0bc5828264cb75737cf8235) reproduce las 296 ejecuciones históricas. En SCAN el cambio teórico entre puntos medios suma +1.832,50. Cruzar las puntas resta 3.682,50 y las comisiones 296. De ese cruce, 3.460 USD se concentran en 136 extremos con horquilla superior a diez centavos. En 68 de 71 entradas anchas y 64 de 65 salidas anchas persiste en cuatro o más de las siete barras examinadas. Las dos barras posteriores solo se usan para el diagnóstico.

AMZN, call 265 del 29 de abril de 2026, muestra 2,70/6,70 a las 10:32 y 2,13/6,30 a las 11:32 ET. Se pierden 459 USD, incluidos 408,50 de cruce y 2 de comisión. Ninguna de las 14 barras de las dos ventanas muestra volumen negociado. Las barras agregadas no permiten distinguir por sí solas entre datos anómalos y falta de contrapartida.

En LIQ el cambio a puntos medios cae a +735. El coste de cruzar baja a 155 y las comisiones a 110. De la mejora de 2.616, evitar 93 operaciones explica 2.569 y cambiar de contrato en cinco fechas explica 47. Las otras 50 operaciones son idénticas. La evidencia favorece controlar fricción. La predicción direccional no se modificó.

| Primer motivo atribuido a la exclusión | Excluidas | Ganadoras excluidas | Neto anterior |
|---|---|---|---|
| Ancho absoluto | 71 | 23 | -2264 |
| Pronóstico insuficiente frente al coste | 19 | 8 | -686 |
| Salto de ancho | 3 | 3 | +381 |

Los motivos se registran en secuencia por candidato y el motivo final por sesión puede corresponder al contrato alternativo. Las tres exclusiones por salto de anchura sumaban +381. Es una observación posterior sobre tres casos, insuficiente para suprimir esa regla.

## Órdenes limitadas y selección adversa

**LIM frente a SCAN.** En los 66 contratos ejecutados, la entrada aporta +575 y la salida -266. Los 82 que no se compraron incluían 33 ganadores y habrían dejado -1606. Diferencia total de +1915.

**BOTH frente a LIQ.** En los 30 contratos ejecutados, la entrada aporta +48 y la salida -290. Los 25 que no se compraron incluían 13 ganadores y habrían dejado +164. Diferencia total de -406.

La diferencia de −406 entre BOTH y LIQ se explica por −164 de oportunidades perdidas y −242 al ejecutar los contratos comunes. Para las órdenes limitadas, el modelo de ejecución exige atravesar estrictamente el límite con la punta contraria al cierre de una de las dos barras siguientes, con tamaño positivo. Imputa el precio límite. Si la venta falla, cancela y cruza al primer bid admisible. Este supuesto de cola es una simulación. Los cierres por minuto omiten cruces intrabar, el precio real puede diferir y el mercado a las 10:32 se simula sobre la misma barra de revalidación. La diferencia también refleja demora y selección de qué contratos se ejecutan.

## Concentración e incertidumbre

| Método | Fechas principales · neto (n) | Fechas añadidas · neto (n) |
|---|---|---|
| SCAN | -883 (48) | -1263 (100) |
| LIQ | -359 (34) | +829 (21) |
| LIM | -1171 (26) | +940 (40) |
| BOTH | -344 (19) | +408 (11) |

En las fechas añadidas por el screener, LIQ deja +515 en 2024, +310 en 2025 y +4 en 2026. En ese último tramo son ocho operaciones y bajo estrés dejan −41,50. En la cartera LIQ completa, el put de QQQ del 9 de junio de 2026 aporta +415. Si se elimina, quedan +55 en casi tres años. Los subgrupos se examinaron tras medir, sin crear una nueva estrategia.

| Variante | Referencia | Δ neto | Inferior 95 % | Superior 95 % |
|---|---|---|---|---|
| SCAN | CASH | -2146 | -5511 | +1096.05 |
| SCAN | LIQ | -2616 | -5561.05 | +96.1 |
| LIQ | CASH | +470 | -1370.05 | +2383.03 |
| LIQ | SCAN | +2616 | -96.1 | +5561.05 |
| LIM | CASH | -231 | -1962.05 | +1629.03 |
| LIM | SCAN | +1915 | -675.02 | +4662.07 |
| LIM | LIQ | -701 | -2827.03 | +1773.1 |
| BOTH | CASH | +64 | -1074 | +1386 |
| BOTH | SCAN | +2210 | -687.08 | +5296.05 |
| BOTH | LIQ | -406 | -1695.03 | +893 |
| LIQS | CASH | +829 | -295 | +2139 |
| LIQP | CASH | -359 | -1684.03 | +931.02 |

LIQS y LIQP desglosan LIQ en fechas adicionales y principales. Intervalos descriptivos de la diferencia acumulada por remuestreo pareado de 36 meses con reemplazo, incluidos meses sin operaciones y diciembre de 2026 parcial. Se usan 10.000 repeticiones y semilla 20261227. Reutilizar años conocidos, seleccionar tras observar AMZN y probar varios métodos limita la inferencia sobre el futuro.

## Alcance y trazabilidad

LEAN comienza en noviembre de 2020 para acumular antecedentes y entrenar. La primera fecha evaluada es el 2 de enero de 2024. El CAGR global que presenta la plataforma incluye años previos sin operar. Aquí se comparan los saldos durante las 749 sesiones de evaluación. Se mantiene la dirección de Matrix, el mismo límite previo de prima y el mismo horizonte H3. El disparador favorable se mide desde las 10:32 ET y se pide la salida en la barra siguiente o desde las 11:32. Son 105 fechas principales y 644 adicionales, con hasta una elección diaria entre doce subyacentes. LIQ evalúa a las 10:31 y revalida a las 10:32. Exige tamaño en ambas puntas, horquilla ≤0,10 y ≤5 % del punto medio, volumen negociado en ambas barras, estimación neta superior a una horquilla completa más dos dólares y estabilidad del ancho. Ver PROTOCOLO.md para las reglas completas.

El archivo corridas.csv vincula proyectos, backtests y hashes de código. eventos.csv y operaciones.csv concilian cantidades, precios, comisiones y saldos con QC. En cancelaciones LEAN reemplazó la etiqueta por el motivo. Se recuperó la correspondencia por la fecha ET única y el identificador exacto del contrato, comprobando hora y cotización de la orden contra su referencia. Los JSON originales permanecen intactos. Los meses, señales, alternativas, rechazos y ventanas de cotizaciones se incluyen en los CSV adyacentes.

SHA-256 del protocolo dc76554854af4b196541b379930c46a8c52ff76d8de10a43ece43c5e6bc9eca7
