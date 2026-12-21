# Contraste del subyacente alrededor de las dos salidas

Fuentes consultadas el 20 de diciembre de 2026. En esta comprobación independiente los minutos llevan **hora de inicio ET**. LEAN etiqueta el slice con la hora de fin, de modo que su 14:01 se contrasta con el minuto 14:00–14:01. Se mantienen las dos pérdidas originales.

| Pérdida | Medición independiente en Massive | Lectura económica |
|---|---|---|
| SPY | Del cierre de la barra de las 15:59 del 7 de abril a la apertura de la de las 09:30 del 8 de abril, el ETF subió alrededor del 2,60 %. Hasta el cierre de ese primer minuto, subió un 2,58 %. | El salto fue adverso para las puts. La reproducción LEAN sitúa casi toda la pérdida en el cambio de valor del vertical antes de cruzar la horquilla. |
| IWM | Entre el cierre de las barras de las 13:59 y 14:00 del 17 de junio, el ETF bajó un 0,72 %. En la barra de las 14:00 hubo operaciones en la call 295. Para la call 303 no devolvió agregados de operaciones en la ventana 13:57–14:04. | Hubo movimiento real del subyacente. A las 14:00 la Reserva Federal publicó su decisión y sus proyecciones. La coincidencia temporal no prueba que el anuncio causara el ask observado. Que no haya un agregado de operaciones en la call 303 tampoco mide la firmeza de su cotización. |

**Reproducción en Massive.** Usar el endpoint `/v2/aggs/ticker/{ticker}/range/1/minute/{from_ms}/{to_ms}` con `adjusted=false`, `sort=asc` y las ventanas descritas en ET. Para las opciones los identificadores son `O:IWM260702C00295000` y `O:IWM260702C00303000`. El endpoint de NBBO histórico de opciones devolvió `NOT_ENTITLED` en esta cuenta. Los análisis de bid/ask por pata del informe adjunto proceden de las barras de QC, no de Massive. No se redistribuyen las series del proveedor.

[Fuente oficial de la hora y fecha del FOMC](https://www.federalreserve.gov/monetarypolicy/fomcpresconf20260617.htm) · [Reconstrucción de cotizaciones en LEAN](README.md)
