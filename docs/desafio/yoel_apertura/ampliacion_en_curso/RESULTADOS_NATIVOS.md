# Prueba nativa de QC en el universo ampliado

## Comparación con todos los puestos del ranking

Misma señal de primer rebote, solo 0DTE, entrada de hasta el 10 % del efectivo, TP del 10 % y límites de tamaño al bid y al ask. Cada ventana empieza con 100.000 USD independientes. El efectivo sin remunerar gana 0 USD. El corte de 2026 llega al 18 de diciembre.

| Universo | Ventana | Entradas base | Neto base USD | Peor base USD | Entradas líder | Neto líder USD | Peor líder USD | Ganadoras fuera del primer puesto / ganadoras base |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Grandes acciones | 2020–2025 | 263 | -99,640.19 | -5,358.25 | 2 | -10,224.85 | -6,548.85 | 95 / 95 |
| ETF | 2020–2025 | 214 | -99,637.46 | -5,917.28 | 2 | -10,791.55 | -6,635.20 | 56 / 56 |
| Grandes acciones | 2026 | 143 | -98,934.02 | -7,114.13 | 1 | 2,163.00 | — | 28 / 29 |
| ETF | 2026 | 133 | -98,784.44 | -9,103.50 | 0 | 0.00 | — | 20 / 20 |

La última columna cuenta las operaciones rentables efectivamente ejecutadas en la cartera amplia cuyo ticker no lideraba su familia a las 09:25 ET. El total no representa todas las señales posibles ni ganancias recuperables. Cambiar de cartera altera efectivo, tamaño y señales posteriores. El guion indica ausencia de pérdidas, incluida la falta de operaciones.

AAOI el 10 de abril de 2026 explica toda la ganancia del líder de grandes acciones. La cuenta amplia compró 1 contrato y ganó 143,50 USD. El líder compró 15 y ganó 2.163 USD. La escasa frecuencia y las pérdidas en la ventana larga impiden afirmar una ventaja reproducible.

[Exclusiones y coincidencia por fecha, símbolo, hora y media](exclusiones_ampliadas.csv) · [Verificador de cobertura y continuidad de los tramos](verificar_tramos.py)

### Interpretación y límites

- El líder global, elegido entre ambos universos, tuvo una entrada en 2020–2025, DPST, con una pérdida de 6.922,30 USD. En 2026 no operó. Las 199 de 200 ganadoras excluidas corresponden al primer puesto **por familia**. No se suman controles separados para simular una cartera global con capital compartido.
- En las cuentas amplias sin filtro adicional de horquilla, 619 de 753 compras tenían (ask − bid) / ask superior al 10 % al enviar la orden. Fueron 204/263 y 127/143 en acciones, 175/214 y 113/133 en ETF. Había tamaño cotizado y aun así el coste de cruzar podía superar el objetivo de beneficio. Esta es una medida al entrar, no una atribución causal de todas las pérdidas. La [prueba separada con límite del 5 %](SPREAD05.md) no se mezcla con este control.
- En el control ETF se congeló la última lista de miembros conocida a las 09:25 ET. En 328 de 1.508 sesiones históricas y 52 de 243 en 2026 el proveedor no renovó ese listado el mismo día. El retraso máximo fue de tres días naturales. Esto limita la precisión de la pertenencia diaria. Los precios de premercado siguen siendo de la sesión correspondiente. El directorio mensual y los filtros de actividad limitan la cobertura efectiva.
- La ventana larga de ETF acabó con 362,54 USD. La falta de operaciones en tramos posteriores también depende de poder pagar contratos enteros con el saldo restante. No equivale a ausencia de señales. Los tramos pertenecen a una misma cuenta por ventana y sus drawdowns individuales no se suman.

El ranking se calcula en QC con barras de mercado extendido disponibles hasta las 09:25 ET. Las acciones ordinarias estadounidenses se seleccionan cada día a partir de 10.000 millones USD de capitalización, con una clase por emisor. El universo ETF usa el directorio de cotizados de EE. UU. del último día calendario anterior al mes más los seis ETF de referencia, sujeto a presencia en el universo diario, barras válidas y volumen relativo observable. Los fondos nuevos son elegibles desde la siguiente revisión mensual.

El mayor puntaje premercado decide el favorito antes de comprobar la señal original de Yoel. La cartera puede quedar en efectivo. El primer puesto de los seis ETF originales constituye un control de replicación del ranking. Cada ventana de estudio parte de 100.000 USD. Las filas baseamplia-etf-tramo de una misma ventana enlazan efectivo y medias usadas, y se muestran separadas para verificar cada ID. El piloto de enero queda fuera de las sumas. Un piloto de enero y las carteras de mayor duración son pruebas separadas. Los fondos y las acciones se puntúan sin exigir que exista una opción para ese día.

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
| baseamplia-etf-sesion-20260101-20260131 | 32 | 4 | -64,460.34 | -9,103.50 |
| baseamplia-etf-tramo-20200101-20200630 | 35 | 14 | -43,092.00 | -5,917.28 |
| baseamplia-etf-tramo-20200701-20201231 | 35 | 6 | -39,922.92 | -4,680.50 |
| baseamplia-etf-tramo-20210101-20210629 | 50 | 6 | -13,234.94 | -1,010.34 |
| baseamplia-etf-tramo-20210630-20211230-r2 | 26 | 9 | -1,512.95 | -213.73 |
| baseamplia-etf-tramo-20211231-20220628 | 23 | 9 | -924.21 | -128.65 |
| baseamplia-etf-tramo-20220629-20221229 | 23 | 7 | -616.04 | -113.60 |
| baseamplia-etf-tramo-20221230-20230627 | 13 | 1 | -273.20 | -40.38 |
| baseamplia-etf-tramo-20230628-20231231 | 6 | 3 | -35.29 | -17.65 |
| baseamplia-etf-tramo-20240101-20240430 | 1 | 0 | -12.63 | -12.62 |
| baseamplia-etf-tramo-20240501-20240827 | 0 | 0 | 0.00 | Ninguna |
| baseamplia-etf-tramo-20240828-20241231 | 0 | 0 | 0.00 | Ninguna |
| baseamplia-etf-tramo-20250101-20250429 | 2 | 1 | -13.29 | -15.54 |
| baseamplia-etf-tramo-20250430-20250826 | 0 | 0 | 0.00 | Ninguna |
| baseamplia-etf-tramo-20250827-20251231 | 0 | 0 | 0.00 | Ninguna |
| baseamplia-etf-tramo-20260101-20260428-r2 | 70 | 5 | -90,137.19 | -9,103.50 |
| baseamplia-etf-tramo-20260429-20260825 | 42 | 8 | -7,510.54 | -611.25 |
| baseamplia-etf-tramo-20260826-20261218 | 21 | 7 | -1,136.71 | -155.44 |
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

## Cobertura del ranking

Promedios diarios ponderados por sesión. La última columna cuenta los símbolos con puntaje antes del control de splits. La réplica del favorito de los seis ETF coincidió en las 1.751 sesiones de cada familia.

| Familia | Ventana | Sesiones | En directorio | Identificados | Con puntaje |
|---|---|---:|---:|---:|---:|
| cap | 2020–2025 | 1508 | 581.74 | 580.47 | 151.41 |
| cap | 2026 al 18 dic | 243 | 660.97 | 659.18 | 233.97 |
| etf | 2020–2025 | 1508 | 3006.94 | 2981.23 | 119.87 |
| etf | 2026 al 18 dic | 243 | 5115.02 | 5065.94 | 307.22 |

El cálculo usa barras reales con volumen de 08:30 a 09:25 ET, exige cinco barras válidas y una cotización desde las 09:21. El volumen relativo usa la mediana de al menos ocho observaciones válidas entre las diez sesiones previas. El puntaje multiplica la brecha absoluta desde el cierre anterior por el volumen relativo limitado a tres. Si la brecha tiene signo contrario a SPY se aplica un factor de 0,75. El volumen del día entra en el historial después de fijar el ranking.


## Lectura del comparativo

`cap` designa al primer clasificado diario entre las acciones de gran capitalización, `etf` al primero del universo de ETF y `global` al primero entre ambas familias. `control6` reproduce al primero entre los seis ETF históricos. En todos los casos el puesto se fija a las 09:25 ET. Si ese favorito carece de 0DTE o de señal válida, la cartera permanece en efectivo. Los promedios de cobertura del ranking se encuentran en el registro bajo `NominalDaily`, `LocatedDaily` y `ScoredDaily`.

Como referencia, en 2020–2025 la cartera de los seis ETF sin ranking ejecutó 55 operaciones y perdió 31.476,56 USD netos. Limitada al favorito de los seis, ejecutó seis y perdió 7.803,15 USD. En 2026 las carteras ampliadas comienzan de nuevo con 100.000 USD. La [atribución de los seis ETF por período](../yoel_0925_2020_2026/por_periodo.csv) pertenece a cuentas continuas desde 2020. El efectivo sin remuneración aporta 0 USD al comparativo.

Para revisar las cifras publicadas, ejecutar `python verificar_publicacion.py` y `python verificar_tramos.py` desde esta carpeta.

## Origen del neto por cartera

El bruto usa los precios de ejecución simulados e incorpora la fricción que reflejan esos precios. Las comisiones se descuentan una sola vez. Las sumas de ganadoras y perdedoras ya incluyen sus comisiones.

| Cartera | Bruto USD | Dividendos USD | Comisiones USD | Suma ganadoras USD | Suma perdedoras USD | Fecha y contrato de la peor operación |
|---|---:|---:|---:|---:|---:|---|
| baseamplia-cap-20200101-20200131 | -9,742.21 | 0.00 | 279.35 | 2,332.65 | -12,354.21 | 2020-01-17, AHC   200117C00070000 200117C00070000 |
| baseamplia-cap-20200101-20251231 | -97,416.84 | 0.00 | 2,223.35 | 11,629.67 | -111,269.86 | 2020-01-17, AHC   200117C00070000 200117C00070000 |
| baseamplia-cap-20260101-20261218 | -97,039.92 | 0.00 | 1,894.10 | 7,452.08 | -106,386.10 | 2026-01-09, TGT   260109C00105000 |
| baseamplia-cap-spread05-20200101-20251231 | -32,558.98 | 0.00 | 1,515.65 | 6,473.65 | -40,548.28 | 2020-02-14, SIRI  200214C00003500 |
| baseamplia-cap-spread05-20260101-20261218 | 4,089.44 | 0.00 | 190.50 | 4,437.10 | -538.16 | 2026-11-27, GOOGL 261127P00272500 |
| baseamplia-cap-spread05-alterno-20200101-20251231 | -32,024.20 | 0.00 | 1,522.85 | 7,001.23 | -40,548.28 | 2020-02-14, SIRI  200214C00003500 |
| baseamplia-cap-spread05-alterno-20260101-20261218 | -5,308.65 | 0.00 | 201.35 | 4,437.10 | -9,947.10 | 2026-07-13, AMD   260713C00540000 |
| baseamplia-etf-sesion-20260101-20260131 | -63,655.94 | 0.00 | 804.40 | 1,546.18 | -66,006.52 | 2026-01-16, FTC   260116C00162000 |
| baseamplia-etf-tramo-20200101-20200630 | -41,665.30 | 0.00 | 1,426.70 | 5,543.62 | -48,635.62 | 2020-03-13, EPI   200313P00021000 |
| baseamplia-etf-tramo-20200701-20201231 | -39,115.12 | -17.00 | 790.80 | 937.52 | -40,860.44 | 2020-07-17, USDU  200717P00028000 |
| baseamplia-etf-tramo-20210101-20210629 | -12,964.04 | 95.00 | 365.90 | 245.35 | -13,480.29 | 2021-01-22, TLT   210122P00152000 |
| baseamplia-etf-tramo-20210630-20211230-r2 | -1,421.70 | 0.00 | 91.25 | 216.02 | -1,728.97 | 2021-10-13, QQQ   211013P00360000 |
| baseamplia-etf-tramo-20211231-20220628 | -863.96 | 0.00 | 60.25 | 105.70 | -1,029.91 | 2022-01-21, HYMB  220121P00060000 |
| baseamplia-etf-tramo-20220629-20221229 | -567.24 | 0.00 | 48.80 | 23.52 | -639.56 | 2022-07-15, JDST  220715C00015500 |
| baseamplia-etf-tramo-20221230-20230627 | -248.20 | 0.00 | 25.00 | 2.18 | -275.38 | 2023-01-06, TQQQ  230106P00017000 |
| baseamplia-etf-tramo-20230628-20231231 | -23.29 | 0.00 | 12.00 | 11.50 | -46.79 | 2023-09-15, ERY   230915P00024000 |
| baseamplia-etf-tramo-20240101-20240430 | -10.62 | 0.00 | 2.00 | 0.00 | -12.62 | 2024-01-19, NUGT  240119P00027000 |
| baseamplia-etf-tramo-20250101-20250429 | -9.29 | 0.00 | 4.00 | 2.25 | -15.54 | 2025-03-14, HYG   250314P00079000 |
| baseamplia-etf-tramo-20260101-20260428-r2 | -89,114.04 | 0.00 | 1,023.15 | 1,640.63 | -91,777.82 | 2026-01-16, FTC   260116C00162000 |
| baseamplia-etf-tramo-20260429-20260825 | -7,374.04 | 0.00 | 136.50 | 363.52 | -7,874.06 | 2026-05-15, SBU   260515C00021000 260515C00021000 |
| baseamplia-etf-tramo-20260826-20261218 | -1,080.41 | 0.00 | 56.30 | 82.49 | -1,219.20 | 2026-09-11, XLI   260911P00172500 |
| cartera-cap-20200101-20251231 | -10,194.95 | 0.00 | 29.90 | 0.00 | -10,224.85 | 2020-03-13, DOW   200313P00028500 |
| cartera-cap-20260101-20261218 | 2,182.50 | 0.00 | 19.50 | 2,163.00 | 0.00 | 2026-04-10, AAOI  260410C00143000 |
| cartera-etf-20200101-20251231 | -10,478.25 | 0.00 | 313.30 | 0.00 | -10,791.55 | 2023-05-05, DPST  230505P00005000 |
| control6-20260101-20261218 | 781.86 | 0.00 | 15.60 | 766.26 | 0.00 | 2026-12-15, QQQ   261215P00637000 |
| global-20200101-20251231 | -6,640.20 | 0.00 | 282.10 | 0.00 | -6,922.30 | 2023-05-05, DPST  230505P00005000 |

En la cartera de referencia `baseamplia-cap-20200101-20200131`, 17 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (8 ganadoras y 9 perdedoras). Su aporte neto fue -10,021.56 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-cap-20200101-20251231`, 262 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (95 ganadoras y 167 perdedoras). Su aporte neto fue -96,729.59 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-cap-20260101-20261218`, 142 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (28 ganadoras y 114 perdedoras). Su aporte neto fue -99,077.52 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-sesion-20260101-20260131`, 32 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (4 ganadoras y 28 perdedoras). Su aporte neto fue -64,460.34 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20200101-20200630`, 35 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (14 ganadoras y 21 perdedoras). Su aporte neto fue -43,092.00 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20200701-20201231`, 35 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (6 ganadoras y 29 perdedoras). Su aporte neto fue -39,922.92 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20210101-20210629`, 50 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (6 ganadoras y 44 perdedoras). Su aporte neto fue -13,234.94 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20210630-20211230-r2`, 26 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (9 ganadoras y 17 perdedoras). Su aporte neto fue -1,512.95 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20211231-20220628`, 23 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (9 ganadoras y 14 perdedoras). Su aporte neto fue -924.20 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20220629-20221229`, 23 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (7 ganadoras y 16 perdedoras). Su aporte neto fue -616.04 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20221230-20230627`, 12 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (1 ganadoras y 11 perdedoras). Su aporte neto fue -240.60 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20230628-20231231`, 6 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (3 ganadoras y 3 perdedoras). Su aporte neto fue -35.29 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20240101-20240430`, 1 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (0 ganadoras y 1 perdedoras). Su aporte neto fue -12.62 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20240501-20240827`, 0 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (0 ganadoras y 0 perdedoras). Su aporte neto fue 0.00 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20240828-20241231`, 0 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (0 ganadoras y 0 perdedoras). Su aporte neto fue 0.00 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20250101-20250429`, 2 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (1 ganadoras y 1 perdedoras). Su aporte neto fue -13.29 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20250430-20250826`, 0 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (0 ganadoras y 0 perdedoras). Su aporte neto fue 0.00 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20250827-20251231`, 0 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (0 ganadoras y 0 perdedoras). Su aporte neto fue 0.00 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20260101-20260428-r2`, 70 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (5 ganadoras y 65 perdedoras). Su aporte neto fue -90,137.19 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20260429-20260825`, 42 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (8 ganadoras y 34 perdedoras). Su aporte neto fue -7,510.54 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

En la cartera de referencia `baseamplia-etf-tramo-20260826-20261218`, 21 operaciones ejecutadas estuvieron fuera del primer puesto de las 09:25 ET (7 ganadoras y 14 perdedoras). Su aporte neto fue -1,136.71 USD. Es atribución dentro de esa cartera con su propio efectivo y límite de posiciones.

[Detalle de ejecución de QC con hora ET, contrato, precio, cantidad, motivo y comisión](fills_qc.csv).

## Coste de cruzar las cotizaciones

Se reconstruye cada operación con el bid y el ask que LEAN guardó al enviar cada orden. La primera columna económica valora las mismas entradas y salidas al punto medio como referencia teórica e incluye los dividendos con su signo. Restar el coste de cruzar la horquilla por ambos lados, la diferencia adicional del fill frente al lado ejecutable y las comisiones reproduce el neto publicado. En cuentas con varias operaciones, las cantidades son las que realmente simuló QC.

| Cartera | P&L teórico al punto medio USD | Coste de horquilla USD | Diferencia adicional de ejecución USD | Comisiones USD | Neto USD |
|---|---:|---:|---:|---:|---:|
| baseamplia-cap-20200101-20200131 | -4,111.00 | 4,915.00 | 716.21 | 279.35 | -10,021.56 |
| baseamplia-cap-20200101-20251231 | 6,917.00 | 99,154.00 | 5,179.84 | 2,223.35 | -99,640.19 |
| baseamplia-cap-20260101-20261218 | 1,127.50 | 94,430.50 | 3,736.92 | 1,894.10 | -98,934.02 |
| baseamplia-cap-spread05-20200101-20251231 | -12,037.50 | 15,805.50 | 4,715.98 | 1,515.65 | -34,074.64 |
| baseamplia-cap-spread05-20260101-20261218 | 6,515.50 | 1,635.50 | 790.56 | 190.50 | 3,898.94 |
| baseamplia-cap-spread05-alterno-20200101-20251231 | -11,093.50 | 16,093.50 | 4,837.20 | 1,522.85 | -33,547.06 |
| baseamplia-cap-spread05-alterno-20260101-20261218 | -2,636.00 | 1,790.00 | 882.65 | 201.35 | -5,510.00 |
| baseamplia-etf-sesion-20260101-20260131 | -4,783.50 | 57,079.50 | 1,792.94 | 804.40 | -64,460.34 |
| baseamplia-etf-tramo-20200101-20200630 | 21,899.50 | 61,273.50 | 2,291.30 | 1,426.70 | -43,092.00 |
| baseamplia-etf-tramo-20200701-20201231 | -4,202.00 | 33,754.00 | 1,176.12 | 790.80 | -39,922.92 |
| baseamplia-etf-tramo-20210101-20210629 | -3,213.00 | 9,199.00 | 457.04 | 365.90 | -13,234.94 |
| baseamplia-etf-tramo-20210630-20211230-r2 | 329.50 | 1,657.50 | 93.70 | 91.25 | -1,512.95 |
| baseamplia-etf-tramo-20211231-20220628 | 349.50 | 1,159.50 | 53.96 | 60.25 | -924.21 |
| baseamplia-etf-tramo-20220629-20221229 | -187.00 | 358.00 | 22.24 | 48.80 | -616.04 |
| baseamplia-etf-tramo-20221230-20230627 | -53.00 | 186.00 | 9.20 | 25.00 | -273.20 |
| baseamplia-etf-tramo-20230628-20231231 | 9.00 | 28.00 | 4.29 | 12.00 | -35.29 |
| baseamplia-etf-tramo-20240101-20240430 | -2.50 | 7.50 | 0.62 | 2.00 | -12.63 |
| baseamplia-etf-tramo-20250101-20250429 | 9.00 | 17.00 | 1.29 | 4.00 | -13.29 |
| baseamplia-etf-tramo-20260101-20260428-r2 | -4,913.00 | 81,711.00 | 2,490.04 | 1,023.15 | -90,137.19 |
| baseamplia-etf-tramo-20260429-20260825 | 1,913.00 | 9,042.00 | 245.04 | 136.50 | -7,510.54 |
| baseamplia-etf-tramo-20260826-20261218 | -7.00 | 1,031.00 | 42.41 | 56.30 | -1,136.71 |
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

En `baseamplia-etf-sesion-20260101-20260131`, 28 de 32 entradas tenían una horquilla superior al 10 % del ask. Hubo 2 vencimientos con contratos residuales, 2 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20200101-20200630`, 27 de 35 entradas tenían una horquilla superior al 10 % del ask. Hubo 2 vencimientos con contratos residuales, 1 entregas de acciones y 1 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20200701-20201231`, 28 de 35 entradas tenían una horquilla superior al 10 % del ask. Hubo 5 vencimientos con contratos residuales, 4 entregas de acciones y 2 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20210101-20210629`, 41 de 50 entradas tenían una horquilla superior al 10 % del ask. Hubo 4 vencimientos con contratos residuales, 4 entregas de acciones y 2 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20210630-20211230-r2`, 21 de 26 entradas tenían una horquilla superior al 10 % del ask. Hubo 1 vencimientos con contratos residuales, 1 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20211231-20220628`, 19 de 23 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20220629-20221229`, 22 de 23 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20221230-20230627`, 12 de 13 entradas tenían una horquilla superior al 10 % del ask. Hubo 1 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20230628-20231231`, 2 de 6 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20240101-20240430`, 1 de 1 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20240501-20240827`, 0 de 0 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20240828-20241231`, 0 de 0 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20250101-20250429`, 2 de 2 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20250430-20250826`, 0 de 0 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20250827-20251231`, 0 de 0 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20260101-20260428-r2`, 62 de 70 entradas tenían una horquilla superior al 10 % del ask. Hubo 2 vencimientos con contratos residuales, 2 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20260429-20260825`, 36 de 42 entradas tenían una horquilla superior al 10 % del ask. Hubo 2 vencimientos con contratos residuales, 2 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

En `baseamplia-etf-tramo-20260826-20261218`, 15 de 21 entradas tenían una horquilla superior al 10 % del ask. Hubo 0 vencimientos con contratos residuales, 0 entregas de acciones y 0 liquidaciones por margen. El resultado incluye el coste y la variación de esas acciones hasta su liquidación.

## Conciliación de ejercicios

El contador Physical settlements registra las liquidaciones que envió el algoritmo. En el segundo semestre de 2020 hubo cuatro entregas de acciones y tres liquidaciones explícitas. LEAN vendió las 100 acciones de UNL por margen antes del cierre explícito. En GSLC vendió 597 por margen y el algoritmo vendió las 1.103 restantes. El 21 de diciembre de 2020 las 100 acciones cortas de USDU devengaron un débito de 17 USD. [Verificación en QC](https://www.quantconnect.com/project/41681686/4d7446a3b74cad0ded72c111ab4a4f4c) y [registro de distribuciones](distribuciones.json).

En marzo de 2021 LEAN vinculó HYXU y EUHY al mismo identificador permanente. La entrega de 100 acciones en corto quedó cubierta con 88 por margen y 12 por la estrategia. El identificador del subyacente permite conciliar ambas ejecuciones sin depender del nombre. Las entregas de COWZ y PGX devengaron 65 y 30 USD en dividendos respectivamente. [Sonda de eventos en QC](https://www.quantconnect.com/project/41685695/aca04c535d1888b9d34f59cef4f127fe).

[Desglose del control de acciones en 2026, horquillas y vencimientos](CONTROL_ACCIONES_2026.md).

[Intentos que no completaron la verificación](corridas_fallidas.json). Se excluyen de estadísticas económicas.
