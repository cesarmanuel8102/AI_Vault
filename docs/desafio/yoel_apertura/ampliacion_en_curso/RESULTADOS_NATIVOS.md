# Prueba nativa de QC en el universo ampliado

El ranking se calcula en QC con barras de mercado extendido disponibles hasta las 09:25 ET. Las acciones ordinarias estadounidenses se seleccionan cada día a partir de 10.000 millones USD de capitalización, con una clase por emisor. El universo ETF usa el directorio de cotizados de EE. UU. del último día calendario anterior al mes más los seis ETF de referencia, sujeto a presencia en el universo diario, barras válidas y volumen relativo observable. Los fondos nuevos son elegibles desde la siguiente revisión mensual.

El mayor puntaje premercado decide el favorito antes de comprobar la señal original de Yoel. La cartera puede quedar en efectivo. El primer puesto de los seis ETF originales constituye un control de replicación del ranking. Cada cartera parte de 100.000 USD. Un piloto de enero y las carteras de mayor duración son pruebas separadas. Los fondos y las acciones se puntúan sin exigir que exista una opción para ese día.

## Evidencia disponible

[Corridas terminadas con parámetros, cobertura, IDs y enlaces](corridas_nativas.json) · [Carteras conciliadas](comparacion.csv)

| Cartera y ventana | Entradas | Ganadoras | Neto USD | Peor pérdida individual USD |
|---|---:|---:|---:|---:|
| acciones-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |
| cartera-cap-20260101-20261218 | 1 | 1 | 2,163.00 | Ninguna |
| etf-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |
| global-20200101-20200131 | 0 | 0 | 0.00 | Ninguna |

Los datos auxiliares de Hugging Face se dejaron fuera del cálculo. Las barras del ranking, los precios de opciones, las comisiones y las ejecuciones simuladas provienen de LEAN. Las listas históricas mensuales de ETF se consultan en Massive. Los ceros de las corridas de construcción de universo son meramente técnicos. El estado de este corte incluye exclusivamente las carteras con entradas y efectivo reconciliados contra los eventos de ejecución, incluidas aquellas que terminaron sin órdenes.
