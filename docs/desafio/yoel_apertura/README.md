# Investigación Yoel 0DTE y ranking de las 09:25 ET

**Cierre del universo ampliado · 26 de diciembre de 2026.** [Comparación de carteras, peor pérdida y ganadoras excluidas](ampliacion_en_curso/RESULTADOS_NATIVOS.md) · [CSV de exclusiones](ampliacion_en_curso/exclusiones_ampliadas.csv) · [IDs de QuantConnect](ampliacion_en_curso/corridas_nativas.json). En 1.751 sesiones el primer puesto por familia dejó fuera 199 de las 200 operaciones rentables de los cuatro controles amplios. El único acierto del líder en 2026 fue AAOI. Las cuentas empiezan con 100.000 USD por ventana. La referencia de seis ETF que sigue corresponde al estudio anterior.

## Estudio inicial de los seis ETF

Corte del 21 de diciembre de 2026. Opciones simuladas en QuantConnect. Mantenemos el primer rebote de Yoel, 10 % del efectivo disponible, TP10, delta objetivo 0,70 y límites por profundidad de bid y ask.

| Ventana y universo | Todos los ETF | Solo el primero | Los otros cinco | Ganadoras de la base excluidas |
|---|---:|---:|---:|---:|
| 2018–2019, seis ETF | 7 entradas, +1.820,48 USD | 2, +653,02 USD | 5, +1.167,46 USD | 4 de 6 |
| 2020–18 dic 2026, seis ETF | 72 entradas, −22.851,35 USD | 7, −7.036,89 USD | 65, −17.063,38 USD | 49 de 53 |

Cada brazo empezó con 100.000 USD y dimensionó sus órdenes según su propio saldo. En la segunda ventana las peores operaciones fueron −8.142,81 USD para los seis ETF, −6.938,63 USD para el elegido y −8.350,89 USD para los otros cinco. Comprar solo el primero perdió menos dólares en esa ventana, pero su resultado neto fue negativo. En la primera ventana, restringirse al elegido redujo la ganancia. El ranking sigue bajo investigación.

## Dónde revisar cada prueba

- [Control de grandes capitalizaciones y límite de spread del 5 % en 2026](ampliacion_en_curso/SPREAD05.md). Incluye las órdenes y la comprobación de profundidad.

- [Resultados, operaciones y atribución 2018–2019](yoel_0925_2018_2019/comparacion.csv).
- [Comparación 2020–2026](yoel_0925_2020_2026/comparacion.csv), [operaciones](yoel_0925_2020_2026/operaciones.csv), [ganadoras y perdedoras excluidas](yoel_0925_2020_2026/excluidas.csv), [comparación 2020–2025 y 2026](yoel_0925_2020_2026/por_periodo.csv) y [desglose anual de las carteras continuas](yoel_0925_2020_2026/por_año.csv).
- [Estudio de movimiento, vehículos, escenarios de gráfico y premercado](movimiento_20261221/INFORME.md) y [protocolo del ranking](movimiento_20261221/preapertura/PROTOCOLO.md) y [registro de 21 corridas anteriores](movimiento_20261221/registro_qc.json).
- [Primera ruptura, recuperación del nivel y efectivo](retest_0925/RESULTADOS.md). Esta prueba cambió el disparador de entrada. Sus operaciones se contabilizan por separado de la señal original.
- [Evidencia de las doce corridas terminadas](corridas_qc.json), con proyecto, backtest, parámetros, estadísticas de QC y URL. Cada carpeta contiene las fuentes LEAN correspondientes. El universo de seis ETF comprende DIA, GLD, IWM, QQQ, SPY y USO.
- [Resultados de la ampliación a acciones y ETF](ampliacion_en_curso/RESULTADOS_NATIVOS.md), [corridas finalizadas en QC](ampliacion_en_curso/corridas_nativas.json) y [cobertura histórica de los universos](ampliacion_en_curso/ESTADO.md). Las carteras completas y los pilotos mensuales aparecen con sus fechas por separado.
- [Corte anterior y controles de salida](../yoel_0dte_20261221/README.md).

## Reproducir la contabilidad

Desde una instalación autenticada de LEAN CLI se pueden descargar los resultados con los identificadores de corridas_qc.json. Para auditar sin lanzar nuevas corridas, desde esta carpeta ejecutar `python verificar.py` para los cruces públicos, o `python descargar_qc.py` y después `python auditar.py` desde cada carpeta Yoel y `python ordenes.py` desde retest_0925. Las comisiones y el deslizamiento de LEAN ya están incorporados en los resultados. Las barras y cotizaciones comerciales se consultan en sus plataformas de origen.
