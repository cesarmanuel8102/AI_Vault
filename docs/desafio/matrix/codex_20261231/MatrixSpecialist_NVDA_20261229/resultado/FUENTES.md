# Auditoría de fuentes · Matrix Specialist NVDA

## Datos utilizados y reproducidos en LEAN

[QuantConnect, acciones EE. UU.](https://www.quantconnect.com/docs/v2/writing-algorithms/securities/asset-classes/us-equity/requesting-data). Minutos de sesión regular, sin relleno, precios sin ajustar. El código valida cierre temporal, apertura y cierre positivos. Solo usa rendimientos intradía, sin comparar niveles o volumen absoluto entre sesiones de distinto factor. Los horarios usan Nueva York y el cierre de SPY. QC observa 253,252,251,250,252,250,248 sesiones por año desde 2020. El calendario se infiere de los días recibidos, por lo que no detectaría un día ausente en los diez símbolos. Duplicados de minuto 0, barras rechazadas explícitamente 0. Los huecos se cuentan aparte. La simultaneidad es la del reloj de LEAN. La barra no acredita latencia real ni la hora de cada operación.

### Cobertura acumulada de evaluación 2022–2026

| symbol | posibles | entrada | sin_contexto | sin_futuro | usable | cotizacion |
| --- | --- | --- | --- | --- | --- | --- |
| AAPL | 3731 | 3731 | 1 | 0 | 3730 | 3731 |
| AMD | 3731 | 3731 | 1 | 0 | 3730 | 3731 |
| AMZN | 3731 | 3731 | 1 | 0 | 3730 | 3731 |
| INTC | 3731 | 3731 | 1 | 0 | 3730 | 3731 |
| MSFT | 3731 | 3731 | 1 | 0 | 3730 | 3731 |
| NVDA | 3731 | 3731 | 1 | 0 | 3730 | 3731 |
| QQQ | 3731 | 3731 | — | — | — | 3731 |
| SMH | 3731 | 3731 | — | — | — | 3731 |
| SPY | 3731 | 3730 | — | — | — | 3731 |
| TSLA | 3731 | 3731 | 1 | 0 | 3730 | 3731 |

Entrada requiere la apertura y los 31 últimos cierres consecutivos. Posibles ya descuenta medias sesiones incompatibles. Usable exige además contexto completo y los 60 cierres posteriores. Cotización se verifica por separado en todos los orígenes posibles, con puntas positivas ordenadas y tamaño positivo al cierre de la barra. No es una prueba de ejecución, antigüedad exacta o profundidad. SPY, QQQ y SMH solo aportan contexto. Ver [cobertura por año y franja, incluido entrenamiento](cobertura.csv).

## Segunda fuente

Massive, conector de mercado, consulta /v2/aggs/ticker/NVDA/range/1/minute con adjusted=false. Contraste de la primera muestra válida de cada trimestre con datos accesibles, sin escoger por resultado. Se cotejaron barras con inicio a las 10:14–11:14 de Nueva York y cierres de 10:15–11:15 en LEAN. Una comparación auxiliar inicial usó una hora equivocada en octubre. Se descartó y se comprobó la hora local según America/New_York en todos los ejemplos finales con 61 barras de 2025–26. La simulación de QC usa hora de Nueva York directamente. Sin reemplazar precios, etiquetas o métricas de QC. Posible origen común de datos. El plan de Massive rechazó muestras históricas por permisos y por límite de consultas. Los ceros de barras_ok significan ausencia de verificación externa. El contraste se limita a muestras recientes y no cubre los cinco años. [Detalle](contraste_Massive.csv).

En 8 de 20 muestras pude verificar las 61 barras del segundo proveedor. Diferencia absoluta máxima de precio de origen 0.01000 USD, de cierre 0.01000 USD y de magnitud 1.4490 pb. Coincidencias en columnas binarias sobre las series completas.

| campo | coinciden |
| --- | --- |
| misma_direccion | 8.0 |
| mismo_evento | 8.0 |
| mismo_minuto | 8.0 |
| mismo_lado | 8.0 |
| misma_duracion | 8.0 |
| misma_censura | 8.0 |

## Fuentes disponibles o documentadas, fuera de estos tres ajustes

* [Opciones de QC](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/algoseek/us-equity-options). Fuente candidata para comprobar después el coste implícito del movimiento. No se verificaron las cadenas intradía de NVDA en esta prueba. No se atribuye información de opciones al especialista.
* [SEC EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) y [Tiingo en QC](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/tiingo/tiingo-news-feed). Fuentes documentadas. Falta acreditar recepción histórica, versiones y cobertura efectiva antes de cada decisión. No usé fechas de ejercicio, textos revisados ni calendarios actuales como información del pasado.
* [IBKR TWS](https://www.interactivebrokers.com/docs/tws-api/doc/md/market-data-limitations). Restricciones en históricos de opciones vencidas. En ibkr_paper_30d/ibkr_research_tools.py el adaptador de cotizaciones declara source_price_time_status UNKNOWN. No hubo conexión al broker, consulta de permisos ni inferencia de ejecutabilidad.
* No se incorporaron flujos de órdenes, noticias, eventos ni fundamentales al ajuste. Se compara el efecto de cambiar el conjunto de entrenamiento con las mismas 50 variables. Sigue abierta la hipótesis de añadir información específica de NVIDIA.
