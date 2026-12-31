# QC Live · Revisión HIVE y posible relación con Matrix

29/12/2026, consultas de solo lectura desde las 17:54 ET. [Proyecto 29652652](https://www.quantconnect.com/project/29652652) · Brain V9 Forex V1 · L-03eb6bc168cc5d53259a861b72d5a8b1. Solo había un despliegue Running en live/list. PaperBrokerage. Último indicador publicado 17:00, sin parada de cartera, sin posiciones ni beneficio flotante. Patrimonio USD 48.202,02. El estado Running indica proceso activo. No garantiza que todos los módulos estén generando señales ni que cada dato llegue a tiempo. El lector de logs devolvió cero filas.

## Fallo del juez

HIVE sigue en Running Paper, sin posiciones. Mantendría Matrix en simulación independiente. **No sustituiría HIVE todavía.**

Las 47 filas de órdenes son distintas por clave compuesta. La función `qc_hive_orders` devolvió 12 al fusionar identificadores repetidos entre despliegues. Los 19 cierres acumulan −1.780,91 USD netos. Los cuatro últimos, todos de GLD, suman −253,60 USD. Mezclar etapas impide juzgar la versión vigente.

Salvaría la reserva compartida, los límites por estrategia y la trazabilidad. Verificaría que el máximo patrimonial sobreviva a reinicios y el bloqueo permita salidas.

Compararía HIVE, Matrix y su combinación en fechas inéditas, con igual capital, costes, estrés y límites agregados. Exigiría superioridad neta de Matrix con riesgo comparable y que invertir supere a cancelar incluso entrando a las 10:33.

[Debate de los cuatro roles](PANEL_HIVE.md) · [Cifras de la API](cifras_hive.log) · [Reconstrucción](reconcile_hive.py).

## Tres ventanas que se solapan

| Inicio UTC | Fuente | Cierres | Bruto USD | Costes | Neto USD |
|---|---|---:|---:|---:|---:|
| 14/04 21:16:58 | live/read.dtLaunched, qc_hive_ledger_cumulative | 19 | −1.701,82 | 79,09 | −1.780,91 |
| 17/08 18:29:32 | Límite del monitor V4, qc_hive_ledger | 9 | −611,55 | 43,32 | −654,87 |
| 29/10 22:14:42 | live/list, último lanzamiento, contrastado con órdenes y cierres | 4 | −233,12 | 20,48 | −253,60 |

La cifra del último tramo coincide con el Net Profit de la instancia (−0,52 %). La del historial no representa una única versión. Hay etiquetas de pruebas forzadas en julio. No son rendimientos comparables directamente con los backtests de Matrix. Estos importes son resultados de cierres de una simulación y no una reconciliación de toda la cuenta desde su capital inicial.

| GLD en el despliegue actual | Sentido | Bruto | Neto |
|---|---|---:|---:|
| 05–12 noviembre | Largo 23 | −498,87 | −504,23 |
| 19–27 noviembre | Corto 25 | +174,25 | +168,89 |
| 04–11 diciembre | Largo 25 | −63,00 | −70,09 |
| 11–18 diciembre | Corto 25 | +154,50 | +151,84 |

Siete órdenes ejecutadas. El 11/12 una venta de 50 cerró 25 largas y abrió 25 cortas. El 18/12 recompró 25. El número de transiciones no es el de operaciones cerradas. La mayor pérdida del tramo supera por sí sola la suma de las dos ganancias y el resultado bruto ya era negativo.

## Cómo decide

Inspección del código devuelto por live/read, no del nombre ni de una copia de trabajo. Huellas SHA-256 abreviadas de main.py b5329966e30c6762, p62_core.py b2214713af6d3d6c y bpe_sleeve.py a4cc9fb24eb86603. Los parámetros indicados son valores predeterminados salvo constancia expresa.

- P62 procesa aperturas de futuros y rupturas de rango. Otra rutina de tendencia en p62_core.py 409–453 compara hueco, impulso y tendencia. Su presencia en código no demuestra que haya originado las operaciones actuales.
- BPE intenta verticales alcistas de puts tras resultados empresariales. Exige calendario, hueco, selección de contratos y riesgo. El contador marca cinco eventos, cero entradas. No hay evidencia para explicar individualmente el descarte de todos. Los cinco eventos no equivalen a cinco órdenes rechazadas. El módulo envía combinaciones y usa referencias de precios medios en su contabilidad. No extrapolarla a 0DTE.
- ETF combina estructura de 4 h con disparadores de 15 min en SPY, QQQ, DIA e IWM. Declara cero operaciones. Overnight filtra por tendencia de 50 días, publica objetivos cinco minutos antes del cierre y los libera cinco minutos tras la apertura. Sin contador íntegro de Overnight en la lectura. PEAD busca continuidad de un hueco tras resultados y registra una comprobación bloqueada por hueco.
- TF, main.py 595–679, revisa TLT, IEF y GLD a los 35 minutos de apertura cada cinco jornadas. Con los valores por defecto exige retorno absoluto de 126 barras de al menos 1,5 % y cociente entre desplazamiento absoluto y camino recorrido de al menos 0,12. Va largo o corto. Peso limitado al menor de 18 % y 11 % dividido por volatilidad anualizada de 21 barras. Solo llama a SetHoldings si cambia la dirección. El último diagnóstico declara 8 revisiones de cartera, 24 comprobaciones y cero señales activas en la última. Es el único módulo con actividad de órdenes observada en el último lanzamiento.
- Cartera común, main.py 846–850, 910–919 y 988–1007. Reserva por módulo y global. Paradas al 2 % diario y al 6 % desde máximo. No confundir con el presupuesto de reserva, cuyo valor por defecto es 6 % y cuyo parámetro en el proyecto editable figura en 8 %. Falta demostrar su valor efectivo en la instancia. Una reserva no acota por contrato la pérdida. En TF, la decisión de entrar consulta la reserva al pasar de neutral a invertido. Un giro directo de largo a corto no pasa por esa condición. El bloqueo común devuelve el control antes de rebalancear. Verificar las salidas y la persistencia del máximo antes de reutilizarlo.

## Qué corregiría antes de vincularlos

El conector local qc_hive_orders devuelve 12 elementos y live/orders/read devuelve 47, de los cuales 36 tienen estado 3 y 11 estado 5. En C:/AI_VAULT/mcp_quantconnect/qc_client.py la función de identidad prioriza el id numérico. Los identificadores reinician entre despliegues. Con id, fecha y símbolo hay 47 claves distintas. Usaría despliegue más id cuando esté disponible, conservando eventos y verificando la hora. La discrepancia afecta a la observación. No demuestra un fallo al cursar órdenes.

1. Mantener HIVE intacto y registrar en sombra el estado de Matrix sin compartir órdenes. Para ensayar la idea de P62, congelar a las 10:31 hueco frente al cierre previo, impulso desde apertura y tendencia previa. Separar lo que sería una pausa dentro de una subida del caso plenamente bajista. Comparar con cancelar en las mismas alertas. Es una hipótesis pendiente de prueba.
2. Comparar en fechas comunes y nuevas el HIVE actual, Matrix y una combinación con la misma cuenta, coste y exposición máxima. Identificar por operación qué módulo originó el resultado y cada rechazo. Medir drawdown tanto al cierre como intradía y probar costes, retrasos y reinicios. No usar los cierres de GLD como validación de opciones.
3. Antes de reemplazar nada, exigir beneficio incremental tras costes y estrés fuera del periodo usado para diseñar, riesgo comparable y conciliación de entradas, salidas y fallos. No se ha modificado ningún despliegue ni enviado órdenes.

