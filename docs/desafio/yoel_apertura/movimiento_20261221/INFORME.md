# Qué aporta el gráfico antes de abrir · 21-12-2026

**Decisión de investigación:** mantener el premercado de las 9:25 ET como lista de vigilancia de movimiento, conservar los niveles del gráfico como escenarios con invalidación, descartar por ahora comprar en la dirección del rango o excluir activos por el ranking gráfico. En las mismas operaciones Yoel, las cifras todavía no acreditan una cartera de alta rentabilidad. Las comparaciones son históricas y exploratorias.

## Preguntas enfrentadas

- La concentración de rangos junto al máximo o mínimo de veinte sesiones puede preceder una expansión. La hipótesis rival es que solo identifica una tendencia madura o un extremo que revierte. Se fija el nivel antes de abrir y se registra si el precio lo cruza en 09:31–10:01 y si termina dentro o fuera.
- Un gap con negociación inusual puede anticipar actividad. Eso no determina si conviene comprar a favor del gap.
- Medir únicamente el recorrido absoluto favorece a activos que casi siempre se mueven más. Por ello se restó a cada activo su excursión matutina media de sus veinte observaciones anteriores completas. En cada sesión se comparó la sorpresa media de seleccionados y otros elegibles. Los intervalos son descriptivos por bloques circulares de cinco sesiones; son varias hipótesis sobre fechas compartidas.

## Preselección y decisión económica

454 sesiones del 1 de enero de 2025 al 25 de octubre de 2026, con seis ETF fijos y las cincuenta empresas estadounidenses de mayor capitalización en el universo histórico de cada día. Cupo de un ETF y hasta diez acciones por lista; desempate alfabético. La clasificación técnica usa la compresión (mediana del rango porcentual de 5 días / mediana de 20 días) y la ubicación del último cierre entre el máximo y el mínimo de 20 días. Las barras son regulares y ya cerradas. El premercado usa gap, volumen relativo anterior al corte y concordancia con SPY. Los criterios matemáticos exactos y los casos con datos faltantes están en [el protocolo](preapertura/PROTOCOLO.md). QC permite suscripciones de minuto en horario extendido. [Documentación](https://www.quantconnect.com/docs/v2/writing-algorithms/securities/asset-classes/us-equity/requesting-data).

| Sorpresa de movimiento posterior, elegidos menos resto (puntos básicos) | ETF | Acciones |
|---|---:|---:|
| Gráfico | −0,57 | −5,50 |
| Gráfico y confirmación premercado | −1,32 | −5,54 |
| Prioridad por gap y volumen premercado con contexto SPY | +5,70 | +21,97 |

Un punto básico son 0,01 puntos porcentuales del subyacente. La variable es la máxima excursión en cualquier dirección desde las 9:31 a las 10:01. Es distinta de un retorno obtenible al comprar. Las columnas por año, número de sesiones con pares válidos e intervalos se pueden consultar en [timing](preapertura_timing.csv).

La cuenta QC de 100.000 USD con rebote Yoel, M5+M15, TP10, 0DTE, tamaño máximo del 10 % y profundidad sobre el universo combinado cerró 85 posiciones y perdió 66.364,36 USD. Al atribuir sus operaciones a la lista gráfica congelada coincidieron 10 ETF (+571,19 USD) y 27 acciones (−23.697,95 USD). Sin su mejor sesión, el subtotal ETF pasa a −567,90 USD. Con las dos confirmaciones coincidieron un ETF y una acción. Son subconjuntos de fills al mismo tamaño que en esa cuenta, no corridas de carteras filtradas ni ganancias alcanzables automáticamente. [Comparación de posiciones](preapertura_opciones.csv) · [Cuenta ejecutada](https://www.quantconnect.com/project/41378069/e6b57aad6eeb3dc90c510af669c6068b) · [Cruce en QC](https://www.quantconnect.com/project/41378304/27e8a38962cd566736b5f84f5d6e251c).

## Contrastes del panel

- **Esperar la primera hora.** A las 10:30, rango porcentual y volumen deben superar cada uno 1,5 veces su propia mediana de las veinte primeras horas previas. Desde 10:31 a 11:01 la excursión superó la mitad del rango habitual en el 70,10 % de los ETF elegidos frente al 30,96 % de los demás; en acciones, 44,84 % frente a 14,65 %. De 25.324 oportunidades clasificadas, 20.519 tuvieron 30 barras completas. El P&L direccional en sombra a favor de la primera hora fue positivo en 2025 y negativo en 2026 en ambos grupos seleccionados. Las unidades son oportunidades independientes de hasta 10.000 USD, con bid/ask de minuto y comisiones supuestas, sin simular garantía de fills, préstamo ni cartera. [Métricas](postapertura_expansion.csv) · [Fuente QC](https://www.quantconnect.com/project/41378051/59ea2fe60df088b83cb2b7f32e78e945) · [Agregados QC](https://www.quantconnect.com/project/41378175/eb5a15de978a0d78250818179a5df319).
- **Ventaja direccional de Yoel.** En las 61 compras históricas, 16 llegaron a +0,5 ATR antes de −0,5 ATR en 30 minutos, frente a 18 de 61 controles del mismo ETF y hora. Exigir dos cierres favorables fuera de la banda de ruido: 5/61 frente a 3/61. Ambos intervalos pareados incluyen cero. [Método](senal/METODO.md) · [Resultados](senal/metricas.json) · [QC](https://www.quantconnect.com/project/41377931/7ff8f46d9005a84e3f3673aa18e87952).
- **Dar más recorrido a las ganadoras.** Al sustituir TP10 por una salida tras avanzar 0,5 ATR horario desde el fill, las 61 compras coincidieron por contrato, hora y precio. El neto pasó de −11.207,64 a −14.205,14 USD, diez ganadoras pasaron a pérdidas y la peor operación pasó de −7.506,14 a −8.166,30 USD. Las cuatro cuentas de 100.000 USD se suman sin componer. [Pruebas QC](salidas/validacion_QC.csv) · [Desglose](salidas/comparacion.csv).
- **Cambiar de vehículo.** Con calendario de salidas y cantidades de contratos de los fills QC originales, el 1DTE en sombra quedó 5.451,82 USD por debajo del 0DTE en 19 pares con liquidez. A exposición inicial delta equivalente, el ETF solo tuvo profundidad para cuatro pares. A igual capital, el ETF dejó −20,06 USD en 32 pares; la exposición es considerablemente menor. [Informe y supuestos](vehiculos/INFORME.md) · [QC](https://www.quantconnect.com/project/41377926/eeecb78b16a549ddafa9b5a4ecf07068).


## Debate de ruptura y falsa ruptura

Sobre los nombres de la lista gráfica se fijó el máximo o mínimo de veinte sesiones ya cerradas. A las 10:01 se clasificó la primera media hora como sin cruce, cruce sostenido o vuelta dentro del rango. En una comparación exploratoria se siguió la ruptura sostenida o se operó en sentido contrario tras la fallida, siempre desde 10:31 hasta 11:01. Ningún dato de esas últimas barras participó en la etiqueta de las 10:01.

| Regla | ETF: casos con cotizaciones y P&L medio sombra | Acciones: casos y P&L medio sombra |
|---|---:|---:|
| Seguir la ruptura sostenida | 120; −5,69 USD | 967; −5,80 USD |
| Revertir tras falsa ruptura | 38; −5,16 USD | 563; −6,62 USD |

Cada oportunidad admite hasta 10.000 USD y queda sujeta al tamaño mostrado; se incluyen los costes supuestos de las acciones. La prueba no mide entrar inmediatamente al cruce ni a las 10:01. [Resultado QC](https://www.quantconnect.com/project/41378393/4984ff729486bf65db9e9bb221f3fd6e).

**Trazabilidad de la preapertura.** La corrida de origen completó los datos de 454 sesiones, guardó y releyó el conjunto íntegro, y terminó con un error al escribir una segunda copia auxiliar de banderas. La validación económica proviene de corridas analíticas completadas que leyeron el primer conjunto dentro de QC, con 25.424 pares activo-sesión. Los precios históricos permanecen dentro de QC; los entregables son resultados derivados, conteos y P&L simulado.
