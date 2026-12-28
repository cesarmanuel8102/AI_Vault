# Matrix 0DTE · Ampliación, magnitud y ejecución

Resultados simulados de QuantConnect LEAN del 2 de enero de 2024 al 24 de diciembre de 2026. Cuenta inicial de 10.000 USD por variante, efectivo al cero, máximo una compra diaria de un contrato. Rendimientos acumulados en USD. El calentamiento y aprendizaje comienzan antes del periodo.

## Comparación sobre 749 sesiones

| QC | Cierres | Añade | Omite | Gana | Neto | Δ vs LIQ | Peor | Estrés | Sin la mejor | Pasa |
|---|---|---|---|---|---|---|---|---|---|---|
| [LIQ](https://www.quantconnect.com/project/41784967/3bface5cfb418b3b319b582cef72e8cb) | 55 | 0 | 0 | 27 | +470 | 0 | -194 | +205 | +55 | referencia |
| [AMP](https://www.quantconnect.com/project/41809114/5b1c8ad918d84b4b3bf42e4b1baa9d24) | 55 | 0 | 0 | 27 | +470 | 0 | -194 | +205 | +55 | no |
| [MAG](https://www.quantconnect.com/project/41809397/eb609d5ca5ec3c22c47ae22d52cdc7c0) | 4 | 0 | 51 | 3 | +177 | -293 | -152 | +143.5 | +18 | no |
| [HIB](https://www.quantconnect.com/project/41809615/0f92718dab0a0d034c76bf4a15ca7388) | 30 | 0 | 25 | 15 | +354 | -116 | -181 | +192 | -63 | no |
| Efectivo | 0 | 0 | 55 | 0 | 0 | -470 | — | 0 | 0 | control |

LIQ es el filtro de liquidez anterior. AMP amplía la búsqueda, MAG exige confirmación de magnitud y HIB compra limitada y vende a mercado. Son experimentos separados. Cada variante conserva el horizonte H3 y la exposición de la referencia. La peor pérdida corresponde a una posición cerrada. El estrés añade otro dólar más media horquilla de la barra de ejecución por cada extremo.

| Método | 2024 | 2025 | 2026 parcial | Día peor | Contrato |
|---|---|---|---|---|---|
| LIQ | +211 (25) | +408 (10) | -149 (20) | 2026-02-05 | SPY   260205P00677000 |
| AMP | +211 (25) | +408 (10) | -149 (20) | 2026-02-05 | SPY   260205P00677000 |
| MAG | +128 (1) | +42 (1) | +7 (2) | 2026-11-04 | AAPL  261104C00352500 |
| HIB | -246 (12) | +325 (6) | +275 (12) | 2024-11-21 | QQQ   241121P00498000 |

## Ampliación

Se preservaron las 55 compras, cierres y precios de LIQ. Al quedar libre una sesión a las 10:31 ET se examinó la alternativa mejor clasificada que pasaba el filtro. Las fechas añadidas no modifican el aprendizaje. La preselección por volumen monetario previo se limita a cinco acciones adicionales de las 50 mayores por capitalización y cinco ETF de una lista de 15. Este diseño no evalúa cada cadena de opciones de las 50 acciones cada mañana.

| Etapa por activo y sesión | Acciones | ETF |
|---|---|---|
| Preselecciones | 3745 | 3745 |
| Sin opción 0DTE en la dirección | 2611 | 2314 |
| Con contrato para examinar | 1043 | 1395 |
| Admisibles en sesiones libres | 2 | 1 |

Sesiones libres 686. Selecciones previas a revalidación 3. Casos sin historia completa 4, sin barras de apertura o de 10:30 89. Fechas con universo de fecha distinta 0. Consultar universo.csv.

| Procedencia | N | Neto | Peor | Estrés |
|---|---|---|---|---|
| Principales | 34 | -359 | -194 | -525 |
| Screener previo | 21 | +829 | -153 | +730 |
| Acciones nuevas | 0 | 0 | — | 0 |
| ETF nuevos | 0 | 0 | — | 0 |

Las 749 sesiones tienen una lista con fecha efectiva comprobada. Coinciden las 748 listas disponibles de la corrida anterior. La preselección rotó por 54 símbolos adicionales. En las 686 sesiones sin elección de LIQ se evaluaron 2.217 candidatos con contrato ATM. Cuando hay dos alternativas se registra el primer motivo del candidato, sin contar dos veces la sesión por activo.

| Resultado a las 10:31 | Activos por sesión acumulados |
|---|---|
| Sin estimación de beneficio neto positivo tras el filtro ATM | 1683 |
| Ancho absoluto | 363 |
| Ancho relativo | 13 |
| Sin cotización ATM admisible o fuera del límite | 152 |
| Margen previsto insuficiente frente al coste | 3 |
| Admisible a las 10:31 | 3 |

A las 10:32, AVGO (13 diciembre 2024) y GLD (30 octubre 2026) proyectaban 8,06 y 10,73 USD, por debajo de los 11 USD exigidos en ambos casos. TSLA (8 abril 2026) abrió la horquilla a 0,15 USD, superior a 0,10. No se midió aquí el resultado económico posterior de los candidatos descartados. Se identificó el filtro que los excluye, sin establecer si los excluyó correctamente.

## Magnitud

Se pudieron puntuar 55 de las 55 propuestas de LIQ, incluidas las rechazadas con desenlace conocido. Error absoluto medio en unidades de volatilidad diaria 0.3351 frente a 0.3504 de la media previa por familia. Signo correcto 49.1% frente a 38.2%. La etiqueta mide el movimiento direccional a la salida H3. Es una predicción condicionada por esa regla de salida. Los datos de evaluación no se usan antes del fin de la operación.

Como diagnóstico secundario, se remuestrearon los mismos meses para medir el cambio del error y del signo. La reducción relativa del error fue 4,36 % (intervalo descriptivo 0,93 % a 7,99 %). El signo mejoró 10,91 puntos porcentuales (−9,23 a +32,69). La referencia es la media de entrenamiento por familia, no la previsión original de alcanzar H3, que predice otra variable. La magnitud como veto eliminó 51 operaciones que sumaban +293 USD.

## Ejecución híbrida

Se contrastaron las compras contra [BOTH](https://www.quantconnect.com/project/41785225/ded7a247526a0f10b61c40b484160dbf) y las ventas contra [LIQ](https://www.quantconnect.com/project/41784967/3bface5cfb418b3b319b582cef72e8cb). Las 25 órdenes de compra sin ejecución habrían dejado +164 USD. Para las otras 30 posiciones la compra pasiva añade 48 USD a la compra a mercado. Se recuperan 290 USD al eliminar la espera para vender respecto a BOTH. El cruce estricto en una barra posterior solo aproxima la ejecución pasiva. El libro de órdenes real y el turno en cola son desconocidos.

## Incertidumbre

| Método | Referencia | Δ | Inferior 95 % | Superior 95 % |
|---|---|---|---|---|
| LIQ | CASH | +470 | -1370.05 | +2383.03 |
| AMP | CASH | +470 | -1370.05 | +2383.03 |
| AMP | LIQ | 0 | 0 | 0 |
| MAG | CASH | +177 | 0 | +475 |
| MAG | LIQ | -293 | -2280.03 | +1647.1 |
| HIB | CASH | +354 | -810.08 | +1694.03 |
| HIB | LIQ | -116 | -1262 | +1097.03 |

Se remuestrearon 36 meses emparejados 10.000 veces, incluidos los meses sin cierres y diciembre de 2026 parcial. El histórico ya se había usado. Los intervalos describen la muestra, sin corregir selección múltiple. La simulación de mercado cruza las puntas de la propia barra de revalidación y supone comisiones fijas de 1 USD por orden ejecutada. No se verificó una tarifa personal de IBKR ni se operó una cuenta.

Ver PROTOCOLO.md, corridas.csv, anual.csv, predicciones.csv, diferencias.csv y operaciones.csv. Los saldos coinciden con QC. SHA-256 del protocolo bd3e64df94c7bdb02b4b91d967245283a6104505998206a59e52df0a27bf4daa
