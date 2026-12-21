# Prueba nativa de QC en el universo ampliado

El ranking se calcula en QC con barras de mercado extendido disponibles hasta las 09:25 ET. Las acciones ordinarias estadounidenses se seleccionan cada día a partir de 10.000 millones USD de capitalización, con una clase por emisor. El universo ETF usa el directorio de cotizados de EE. UU. del último día calendario anterior al mes más los seis ETF de referencia, sujeto a presencia en el universo diario, barras válidas y volumen relativo observable. Los fondos nuevos son elegibles desde la siguiente revisión mensual.

El mayor puntaje premercado decide el favorito antes de comprobar la señal original de Yoel. La cartera puede quedar en efectivo. El primer puesto de los seis ETF originales constituye un control de replicación del ranking. Cada cartera parte de 100.000 USD. Un piloto de enero y las carteras de mayor duración son pruebas separadas. Los fondos y las acciones se puntúan sin exigir que exista una opción para ese día.

## Evidencia disponible

[Corridas terminadas con parámetros, cobertura, IDs y enlaces](corridas_nativas.json) · [Carteras conciliadas](comparacion.csv)

| Cartera y ventana | Entradas | Ganadoras | Neto USD | Peor pérdida individual USD |
|---|---:|---:|---:|---:|
| acciones-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |
| cartera-cap-20200101-20251231 | 2 | 0 | -10,224.85 | -6,548.85 |
| cartera-cap-20260101-20261218 | 1 | 1 | 2,163.00 | Ninguna |
| etf-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |
| global-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |

Los datos auxiliares de Hugging Face se dejaron fuera del cálculo. Las barras del ranking, los precios de opciones, las comisiones y las ejecuciones simuladas provienen de LEAN. Las listas históricas mensuales de ETF se consultan en Massive. Los ceros de las corridas de construcción de universo son meramente técnicos. El estado de este corte incluye exclusivamente las carteras con entradas y efectivo reconciliados contra los eventos de ejecución, incluidas aquellas que terminaron sin órdenes.

## Lectura del comparativo

`cap` designa al primer clasificado diario entre las acciones de gran capitalización, `etf` al primero del universo de ETF y `global` al primero entre ambas familias. `control6` reproduce al primero entre los seis ETF históricos. En todos los casos el puesto se fija a las 09:25 ET. Si ese favorito carece de 0DTE o de señal válida, la cartera permanece en efectivo. Los promedios de cobertura del ranking se encuentran en el registro bajo `NominalDaily`, `LocatedDaily` y `ScoredDaily`.

Como referencia, en 2020–2025 la cartera de los seis ETF sin ranking ejecutó 55 operaciones y perdió 31.476,56 USD netos. Limitada al favorito de los seis, ejecutó seis y perdió 7.803,15 USD. En 2026 las carteras ampliadas comienzan de nuevo con 100.000 USD. La [atribución de los seis ETF por período](../yoel_0925_2020_2026/por_periodo.csv) pertenece a cuentas continuas desde 2020. El efectivo sin remuneración aporta 0 USD al comparativo.

El número de ganadoras excluidas en el universo ampliado requiere una cartera que pueda operar candidatos de cualquier puesto. Las carteras de primer puesto por sí solas solo permiten medir lo que ejecutaron. Para revisar las cifras publicadas, ejecutar `python verificar_publicacion.py` en esta carpeta.

## Origen del neto por cartera

El bruto usa los precios de ejecución simulados e incorpora la fricción que reflejan esos precios. Las comisiones se descuentan una sola vez. Las sumas de ganadoras y perdedoras ya incluyen sus comisiones.

| Cartera | Bruto USD | Comisiones USD | Suma ganadoras USD | Suma perdedoras USD | Fecha y contrato de la peor operación |
|---|---:|---:|---:|---:|---|
| cartera-cap-20200101-20251231 | -10,194.95 | 29.90 | 0.00 | -10,224.85 | 2020-03-13, DOW   200313P00028500 |
| cartera-cap-20260101-20261218 | 2,182.50 | 19.50 | 2,163.00 | 0.00 | 2026-04-10, AAOI  260410C00143000 |
