# Vehículos para las 61 compras M5 archivadas

Un único backtest de diagnóstico QC recorrió las cuatro ventanas con cero órdenes. Los cuatro backtests M5 de cuenta aportan los fills y las comisiones originales. El runner recuperó las 165 barras del 0DTE con idénticos bid, ask y tamaños y las 61 deltas de entrada modeladas. Las medias por ventana concuerdan con las estadísticas QC a cuatro decimales. Los archivos de órdenes QC identifican las comisiones por fill.

## Exposición inicial comparable

Importes en USD. Neto y comisiones corresponden a señales con todos los tramos dentro de profundidad. La exposición es la mediana absoluta delta-dólar de esas señales. El capital mediano incluye todas las entradas con precio, incluso cuando al menos un tramo supera el tamaño mostrado. Efectivo conserva el débito de la compra original.

| Ventana | Vehículo | Compras | Con profundidad | Neto | Comisiones | Exposición mediana | Capital mediano |
|---|---|---|---|---|---|---|---|
| 2022 | 0DTE | 4 | 4 | -9,805.66 | 124.80 | 547,791.03 | 5,904.75 |
| 2022 | efectivo | 4 | 4 | 0.00 | 0.00 | 0.00 | 5,904.75 |
| 2022 | ETF | 4 | 0 | — | — | — | 498,993.98 |
| 2022 | 1DTE | 4 | 0 | — | — | — | — |
| 2023–2024 | 0DTE | 25 | 25 | -12,333.43 | 1,048.35 | 323,002.31 | 1,724.58 |
| 2023–2024 | efectivo | 25 | 25 | 0.00 | 0.00 | 0.00 | 1,724.58 |
| 2023–2024 | ETF | 25 | 4 | -87.70 | 10.38 | 26,768.42 | 282,808.92 |
| 2023–2024 | 1DTE | 25 | 9 | -1,731.50 | 183.75 | 99,739.68 | 5,494.90 |
| 1 ene 2025–25 oct 2026 | 0DTE | 29 | 29 | 7,697.27 | 1,223.40 | 771,323.68 | 5,922.22 |
| 1 ene 2025–25 oct 2026 | efectivo | 29 | 29 | 0.00 | 0.00 | 0.00 | 5,922.22 |
| 1 ene 2025–25 oct 2026 | ETF | 29 | 0 | — | — | — | 684,180.00 |
| 1 ene 2025–25 oct 2026 | 1DTE | 29 | 10 | -1,271.49 | 311.75 | 468,758.93 | 14,131.11 |
| 26 oct–18 dic 2026 | 0DTE | 3 | 3 | 3,234.18 | 52.00 | 529,267.45 | 6,783.10 |
| 26 oct–18 dic 2026 | efectivo | 3 | 3 | 0.00 | 0.00 | 0.00 | 6,783.10 |
| 26 oct–18 dic 2026 | ETF | 3 | 0 | — | — | — | 265,923.00 |
| 26 oct–18 dic 2026 | 1DTE | 3 | 0 | — | — | — | 12,206.50 |
| Total | 0DTE | 61 | 61 | -11,207.64 | 2,448.55 | 529,267.45 | 5,246.08 |
| Total | efectivo | 61 | 61 | 0.00 | 0.00 | 0.00 | 5,246.08 |
| Total | ETF | 61 | 4 | -87.70 | 10.38 | 26,768.42 | 503,136.42 |
| Total | 1DTE | 61 | 19 | -3,002.99 | 495.50 | 467,994.13 | 12,033.96 |

## Diferencias sobre las mismas compras

| Ventana | A | B | Pares | A neto | B neto | B menos A |
|---|---|---|---|---|---|---|
| 2022 | 0DTE | efectivo | 4 | -9,805.66 | 0.00 | 9,805.66 |
| 2022 | 0DTE | ETF | 0 | — | — | — |
| 2022 | 0DTE | 1DTE | 0 | — | — | — |
| 2022 | efectivo | ETF | 0 | — | — | — |
| 2022 | efectivo | 1DTE | 0 | — | — | — |
| 2022 | ETF | 1DTE | 0 | — | — | — |
| 2023–2024 | 0DTE | efectivo | 25 | -12,333.43 | 0.00 | 12,333.43 |
| 2023–2024 | 0DTE | ETF | 4 | -111.27 | -87.70 | 23.57 |
| 2023–2024 | 0DTE | 1DTE | 9 | -1,197.68 | -1,731.50 | -533.82 |
| 2023–2024 | efectivo | ETF | 4 | 0.00 | -87.70 | -87.70 |
| 2023–2024 | efectivo | 1DTE | 9 | 0.00 | -1,731.50 | -1,731.50 |
| 2023–2024 | ETF | 1DTE | 2 | 48.40 | 20.94 | -27.46 |
| 1 ene 2025–25 oct 2026 | 0DTE | efectivo | 29 | 7,697.27 | 0.00 | -7,697.27 |
| 1 ene 2025–25 oct 2026 | 0DTE | ETF | 0 | — | — | — |
| 1 ene 2025–25 oct 2026 | 0DTE | 1DTE | 10 | 3,646.50 | -1,271.49 | -4,918.00 |
| 1 ene 2025–25 oct 2026 | efectivo | ETF | 0 | — | — | — |
| 1 ene 2025–25 oct 2026 | efectivo | 1DTE | 10 | 0.00 | -1,271.49 | -1,271.49 |
| 1 ene 2025–25 oct 2026 | ETF | 1DTE | 0 | — | — | — |
| 26 oct–18 dic 2026 | 0DTE | efectivo | 3 | 3,234.18 | 0.00 | -3,234.18 |
| 26 oct–18 dic 2026 | 0DTE | ETF | 0 | — | — | — |
| 26 oct–18 dic 2026 | 0DTE | 1DTE | 0 | — | — | — |
| 26 oct–18 dic 2026 | efectivo | ETF | 0 | — | — | — |
| 26 oct–18 dic 2026 | efectivo | 1DTE | 0 | — | — | — |
| 26 oct–18 dic 2026 | ETF | 1DTE | 0 | — | — | — |
| Total | 0DTE | efectivo | 61 | -11,207.64 | 0.00 | 11,207.64 |
| Total | 0DTE | ETF | 4 | -111.27 | -87.70 | 23.57 |
| Total | 0DTE | 1DTE | 19 | 2,448.83 | -3,002.99 | -5,451.82 |
| Total | efectivo | ETF | 4 | 0.00 | -87.70 | -87.70 |
| Total | efectivo | 1DTE | 19 | 0.00 | -3,002.99 | -3,002.99 |
| Total | ETF | 1DTE | 2 | 48.40 | 20.94 | -27.46 |

Dos compras admitieron los cuatro vehículos al tamaño primario, ambas en réplica. En esas dos, el 0DTE sumó 38,08 USD, el ETF 48,40 USD, el 1DTE 20,94 USD y el efectivo 0 USD.

## Sensibilidad al mismo capital inicial

Cada entrada dispone exactamente del débito del control más su comisión de entrada. Se toma la mayor cantidad entera que cabe al precio de entrada, sin consultar las salidas para dimensionar. Una salida que exigiría una fracción de acción o contrato invalida el par. La garantía propia del corto se estima al 50%. Esta sensibilidad cambia la exposición direccional. El saldo sin invertir rinde cero.

| Ventana | Vehículo | Pares | Neto | 0DTE mismos pares | Estados |
|---|---|---|---|---|---|
| 2022 | ETF | 3 | 13.23 | -2,867.03 | {"OK": 3, "FRACCION_INDIVISIBLE": 1} |
| 2022 | 1DTE | 0 | — | — | {"NO_LISTADO_QC": 4} |
| 2023–2024 | ETF | 14 | -144.76 | -14,487.75 | {"FRACCION_INDIVISIBLE": 8, "OK": 14, "NO_CABE_UNIDAD": 3} |
| 2023–2024 | 1DTE | 5 | -1,836.40 | -3,045.69 | {"NO_LISTADO_QC": 13, "OK": 5, "FRACCION_INDIVISIBLE": 3, "NO_CABE_UNIDAD": 3, "TAMANO_INSUFICIENTE": 1} |
| 1 ene 2025–25 oct 2026 | ETF | 12 | 30.28 | 6,563.02 | {"FRACCION_INDIVISIBLE": 17, "OK": 12} |
| 1 ene 2025–25 oct 2026 | 1DTE | 6 | 787.26 | 3,206.81 | {"FRACCION_INDIVISIBLE": 15, "OK": 6, "TAMANO_INSUFICIENTE": 3, "NO_LISTADO_QC": 5} |
| 26 oct–18 dic 2026 | ETF | 3 | 81.19 | 3,234.18 | {"OK": 3} |
| 26 oct–18 dic 2026 | 1DTE | 0 | — | — | {"TAMANO_INSUFICIENTE": 2, "FRACCION_INDIVISIBLE": 1} |
| Total | ETF | 32 | -20.06 | -7,557.59 | {"OK": 32, "FRACCION_INDIVISIBLE": 26, "NO_CABE_UNIDAD": 3} |
| Total | 1DTE | 11 | -1,049.14 | 161.12 | {"NO_LISTADO_QC": 22, "OK": 11, "FRACCION_INDIVISIBLE": 19, "NO_CABE_UNIDAD": 3, "TAMANO_INSUFICIENTE": 6} |

## Costes, cobertura y límites

En el 1DTE, QC listó vencimiento del derecho correcto en 39 de 61 entradas. En 20 de las 39, el tamaño exigido superó la profundidad conservadora al menos una vez. En las 19 restantes el coste frente al punto medio sumó 7.597,00 USD de horquilla, 2.788,49 USD de deslizamiento supuesto y 495,50 USD de comisión. En ETF hubo cotizaciones para las 61, pero 57 superaron el límite de tamaño. En las cuatro restantes la comisión sumó 10,38 USD. El 0DTE pagó 2.448,55 USD en comisiones según los eventos de cuenta.

La exposición ETF se redondea por contrato y se mantiene fija. Las opciones evolucionan con el mercado y el paso del tiempo. El recuento de contratos 1DTE conserva exactamente las salidas aunque su delta difiera. El capital de entrada no agrega posiciones simultáneas. En el ETF, 46 entradas requerían por sí solas más de los 100.000 USD iniciales. Ninguna entrada ETF ni 1DTE con precio cabía a exposición primaria en el débito original. Las barras representan el último precio y tamaño de cada lado en el minuto. No identifican cola, profundidad de más niveles ni disponibilidad histórica de préstamo. El neto indicativo de los CSV ignora insuficiencia de tamaño y queda fuera de los pares principales.

## Reproducción y archivos

En la carpeta vehiculos, prepare.py reconstruye señales y calendario. run.py usa lean.container para el proyecto aislado, recupera el único backtest y descarga SEL y LEG. order_fees.py descarga las órdenes archivadas. Finalmente python -B informe.py reconstruye CSV, parámetros, verificaciones e informe. criterios.md fija los supuestos. tramos.csv facilita la auditoría de cotizaciones y operaciones.csv muestra exposición, capital, estado y costes por señal. pareadas.csv identifica las señales de cada comparación.

[Backtest QC del diagnóstico](https://www.quantconnect.com/project/41377926/eeecb78b16a549ddafa9b5a4ecf07068) · [Datos de cotización ETF en QC](https://www.quantconnect.com/docs/v2/cloud-platform/datasets/quantconnect/us-equities)
