# Prueba nativa de QC en el universo ampliado

El ranking se calcula en QC con barras de mercado extendido disponibles hasta las 09:25 ET. Las acciones ordinarias estadounidenses se seleccionan cada día a partir de 10.000 millones USD de capitalización, con una clase por emisor. El universo ETF usa el directorio de cotizados de EE. UU. del último día calendario anterior al mes más los seis ETF de referencia, sujeto a presencia en el universo diario, barras válidas y volumen relativo observable. Los fondos nuevos son elegibles desde la siguiente revisión mensual.

El mayor puntaje premercado decide el favorito antes de comprobar la señal original de Yoel. La cartera puede quedar en efectivo. El primer puesto de los seis ETF originales constituye un control de replicación del ranking. Cada cartera parte de 100.000 USD. Un piloto de enero y las carteras de mayor duración son pruebas separadas. Los fondos y las acciones se puntúan sin exigir que exista una opción para ese día.

## Evidencia disponible

[Corridas terminadas con parámetros, cobertura, IDs y enlaces](corridas_nativas.json) · [Carteras conciliadas](comparacion.csv)

| Cartera y ventana | Entradas | Ganadoras | Neto USD | Peor pérdida individual USD |
|---|---:|---:|---:|---:|
| acciones-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |
| baseamplia-cap-20200101-20200131 | 17 | 8 | -10,021.56 | -5,358.25 |
| baseamplia-cap-20200101-20251231 | 263 | 95 | -99,640.19 | -5,358.25 |
| baseamplia-cap-20260101-20261218 | 143 | 29 | -98,934.02 | -7,114.13 |
| baseamplia-cap-spread05-20200101-20251231 | 68 | 33 | -34,074.64 | -5,467.99 |
| baseamplia-cap-spread05-20260101-20261218 | 9 | 8 | 3,898.94 | -538.16 |
| baseamplia-cap-spread05-alterno-20200101-20251231 | 70 | 35 | -33,547.06 | -5,467.99 |
| baseamplia-cap-spread05-alterno-20260101-20261218 | 10 | 8 | -5,510.00 | -9,408.94 |
| cartera-cap-20200101-20251231 | 2 | 0 | -10,224.85 | -6,548.85 |
| cartera-cap-20260101-20261218 | 1 | 1 | 2,163.00 | Ninguna |
| cartera-etf-20200101-20251231 | 2 | 0 | -10,791.55 | -6,635.20 |
| cartera-etf-20260101-20261218 | 0 | 0 | 0.00 | Ninguna |
| control6-20260101-20261218 | 1 | 1 | 766.26 | Ninguna |
| etf-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |
| global-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |
| global-20200101-20251231 | 1 | 0 | -6,922.30 | -6,922.30 |
| global-20260101-20261218 | 0 | 0 | 0.00 | Ninguna |

Los datos auxiliares de Hugging Face se dejaron fuera del cálculo. Las barras del ranking, los precios de opciones, las comisiones y las ejecuciones simuladas provienen de LEAN. Las listas históricas mensuales de ETF se consultan en Massive. Los ceros de las corridas de construcción de universo son meramente técnicos. El estado de este corte incluye exclusivamente las carteras con entradas y efectivo reconciliados contra los eventos de ejecución, incluidas aquellas que terminaron sin órdenes.

## Lectura del comparativo

`cap` designa al primer clasificado diario entre las acciones de gran capitalización, `etf` al primero del universo de ETF y `global` al primero entre ambas familias. `control6` reproduce al primero entre los seis ETF históricos. En todos los casos el puesto se fija a las 09:25 ET. Si ese favorito carece de 0DTE o de señal válida, la cartera permanece en efectivo. Los promedios de cobertura del ranking se encuentran en el registro bajo `NominalDaily`, `LocatedDaily` y `ScoredDaily`.

Como referencia, en 2020–2025 la cartera de los seis ETF sin ranking ejecutó 55 operaciones y perdió 31.476,56 USD netos. Limitada al favorito de los seis, ejecutó seis y perdió 7.803,15 USD. En 2026 las carteras ampliadas comienzan de nuevo con 100.000 USD. La [atribución de los seis ETF por período](../yoel_0925_2020_2026/por_periodo.csv) pertenece a cuentas continuas desde 2020. El efectivo sin remuneración aporta 0 USD al comparativo.

El número de ganadoras excluidas en el universo ampliado requiere una cartera que pueda operar candidatos de cualquier puesto. Las carteras de primer puesto por sí solas solo permiten medir lo que ejecutaron. Para revisar las cifras publicadas, ejecutar `python verificar_publicacion.py` en esta carpeta.

## Origen del neto por cartera

El bruto usa los precios de ejecución simulados e incorpora la fricción que reflejan esos precios. Las comisiones se descuentan una sola vez. Las sumas de ganadoras y perdedoras ya incluyen sus comisiones.

| Cartera | Bruto USD | Comisiones USD | Suma ganadoras USD | Suma perdedoras USD | Fecha y contrato de la peor operación |
|---|---:|---:|---:|---:|---|
| baseamplia-cap-20200101-20200131 | -9,742.21 | 279.35 | 2,332.65 | -12,354.21 | 2020-01-17, AHC   200117C00070000 200117C00070000 |
| baseamplia-cap-20200101-20251231 | -97,416.84 | 2,223.35 | 11,629.67 | -111,269.86 | 2020-01-17, AHC   200117C00070000 200117C00070000 |
| baseamplia-cap-20260101-20261218 | -97,039.92 | 1,894.10 | 7,452.08 | -106,386.10 | 2026-01-09, TGT   260109C00105000 |
| baseamplia-cap-spread05-20200101-20251231 | -32,558.98 | 1,515.65 | 6,473.65 | -40,548.28 | 2020-02-14, SIRI  200214C00003500 |
| baseamplia-cap-spread05-20260101-20261218 | 4,089.44 | 190.50 | 4,437.10 | -538.16 | 2026-11-27, GOOGL 261127P00272500 |
| baseamplia-cap-spread05-alterno-20200101-20251231 | -32,024.20 | 1,522.85 | 7,001.23 | -40,548.28 | 2020-02-14, SIRI  200214C00003500 |
| baseamplia-cap-spread05-alterno-20260101-20261218 | -5,308.65 | 201.35 | 4,437.10 | -9,947.10 | 2026-07-13, AMD   260713C00540000 |
| cartera-cap-20200101-20251231 | -10,194.95 | 29.90 | 0.00 | -10,224.85 | 2020-03-13, DOW   200313P00028500 |
| cartera-cap-20260101-20261218 | 2,182.50 | 19.50 | 2,163.00 | 0.00 | 2026-04-10, AAOI  260410C00143000 |
| cartera-etf-20200101-20251231 | -10,478.25 | 313.30 | 0.00 | -10,791.55 | 2023-05-05, DPST  230505P00005000 |
| control6-20260101-20261218 | 781.86 | 15.60 | 766.26 | 0.00 | 2026-12-15, QQQ   261215P00637000 |
| global-20200101-20251231 | -6,640.20 | 282.10 | 0.00 | -6,922.30 | 2023-05-05, DPST  230505P00005000 |

En la cartera de referencia `baseamplia-cap-20200101-20200131`, 17 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (8 ganadoras y 9 perdedoras). Su aporte neto fue -10,021.56 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-cap-20200101-20251231`, 262 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (95 ganadoras y 167 perdedoras). Su aporte neto fue -96,729.59 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-cap-20260101-20261218`, 142 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (28 ganadoras y 114 perdedoras). Su aporte neto fue -99,077.52 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

[Detalle de ejecución de QC con hora ET, contrato, precio, cantidad, motivo y comisión](fills_qc.csv).

## Coste de cruzar las cotizaciones

Se reconstruye cada operación con el bid y el ask que LEAN guardó al enviar cada orden. La primera columna económica valora las mismas entradas y salidas al punto medio como referencia teórica. Restar el coste de cruzar la horquilla por ambos lados, la diferencia adicional del fill frente al lado ejecutable y las comisiones reproduce el neto publicado. En cuentas con varias operaciones, las cantidades son las que realmente simuló QC.

| Cartera | P&L teórico al punto medio USD | Coste de horquilla USD | Diferencia adicional de ejecución USD | Comisiones USD | Neto USD |
|---|---:|---:|---:|---:|---:|
| baseamplia-cap-20200101-20200131 | -4,111.00 | 4,915.00 | 716.21 | 279.35 | -10,021.56 |
| baseamplia-cap-20200101-20251231 | 6,917.00 | 99,154.00 | 5,179.84 | 2,223.35 | -99,640.19 |
| baseamplia-cap-20260101-20261218 | 1,127.50 | 94,430.50 | 3,736.92 | 1,894.10 | -98,934.02 |
| baseamplia-cap-spread05-20200101-20251231 | -12,037.50 | 15,805.50 | 4,715.98 | 1,515.65 | -34,074.64 |
| baseamplia-cap-spread05-20260101-20261218 | 6,515.50 | 1,635.50 | 790.56 | 190.50 | 3,898.94 |
| baseamplia-cap-spread05-alterno-20200101-20251231 | -11,093.50 | 16,093.50 | 4,837.20 | 1,522.85 | -33,547.06 |
| baseamplia-cap-spread05-alterno-20260101-20261218 | -2,636.00 | 1,790.00 | 882.65 | 201.35 | -5,510.00 |
| cartera-cap-20200101-20251231 | -2,715.00 | 7,225.00 | 254.95 | 29.90 | -10,224.85 |
| cartera-cap-20260101-20261218 | 7,200.00 | 4,800.00 | 217.50 | 19.50 | 2,163.00 |
| cartera-etf-20200101-20251231 | -4,160.00 | 6,040.00 | 278.25 | 313.30 | -10,791.55 |
| control6-20260101-20261218 | 978.00 | 66.00 | 130.14 | 15.60 | 766.26 |
| global-20200101-20251231 | -4,340.00 | 2,170.00 | 130.20 | 282.10 | -6,922.30 |

Al vencer la opción se conserva el importe de ejercicio que registró LEAN. Las acciones recibidas o entregadas se contabilizan con multiplicador 1, y los contratos con multiplicador 100. Los cruces de horquilla son una atribución para las cantidades y horas de las órdenes originales. Una estrategia que cambiase de precio también podría cambiar de señales, tamaño y salidas.

En `baseamplia-cap-20200101-20200131`, 9 de 17 entradas tenían una horquilla superior al 10 % del ask. Hubo 1 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-cap-20200101-20251231`, 204 de 263 entradas tenían una horquilla superior al 10 % del ask. Hubo 8 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-cap-20260101-20261218`, 127 de 143 entradas tenían una horquilla superior al 10 % del ask. Hubo 4 vencimientos con contratos residuales, 3 entregas de acciones y 2 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-cap-spread05-20200101-20251231`, 0 de 68 entradas tenían una horquilla superior al 10 % del ask. Hubo 1 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-cap-spread05-20260101-20261218`, 0 de 9 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-cap-spread05-alterno-20200101-20251231`, 0 de 70 entradas tenían una horquilla superior al 10 % del ask. Hubo 1 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-cap-spread05-alterno-20260101-20261218`, 0 de 10 entradas tenían una horquilla superior al 10 % del ask. Hubo 1 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

[Desglose del control de acciones en 2026, horquillas y vencimientos](CONTROL_ACCIONES_2026.md).

[Intentos que no completaron la verificación](corridas_fallidas.json). Se excluyen de estadísticas económicas.
