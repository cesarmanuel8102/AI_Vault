## Transferencia en el tiempo
|Periodo|V13-A|Espera5|H1+H2, compra +6|H2+H4, compra +6|Las cuatro, compra +6|
|---|---:|---:|---:|---:|---:|
|2016–2018 desde abril|−240|−22|−225|−116|−324|
|2019–2021|−898|−1.260|−824|−833|−534|
|2022–2026 hasta 28 de diciembre|+5.107|+5.721|+3.999|+4.876|+4.380|

Las operaciones varían con la compra en los dos tramos más antiguos porque cambia la disponibilidad y el coste de los contratos. Para aislar la venta hay que comparar dentro de cada compra. H1+H2 frente a mantener +60 y comprar en +6 dio −203, +436 y −1.722 USD en orden cronológico. En los tres casos la banda simultánea incluye cero. La mejoría del tramo intermedio redujo una pérdida. En ningún tramo quedó una mejora positiva y estadísticamente defendible sobre las referencias con control de riesgo.

H4 es el componente de mayor interés para una nueva validación. En orden cronológico, añadir H4 a las ocho configuraciones posibles con compra +6 aportó en promedio 57,88, 71,13 y 338,75 USD. En las ventanas admitidas, el MSE pasó de 0,0980 a 0,0971, de 0,1319 a 0,1186 y de 0,5223 a 0,5199 al incorporar H4 a H2. Esto muestra consistencia de signo en esta muestra. El tamaño pequeño, la correlación sectorial y la selección posterior limitan su interpretación. La propuesta de seguimiento es congelar H2+H4 y medirlo en fechas nuevas frente a las salidas fijas, sin cambiar los parámetros en función de estas pérdidas.
## Integridad y límites
Se verificaron los 51 libros de cada tramo en Python y en centavos con Node. Se contrastaron las entradas y cotizaciones con la versión previa, el código devuelto por QC y las huellas de los registros. Son 148 ventanas admitidas y 4.629 adicionales. Las 153 series de resultados comparten observaciones. El activo de contraste AMD tuvo 532, 985 y 1.967 ventanas con compra posible en los tres tramos. Se mantuvo el hueco de la put descartada del 18 de julio de 2017 y el histórico incompleto del calentamiento inicial de SMH. Ver [incidencias](HIST/incidencias.json).
Se compró hipotéticamente al ask y se vendió al bid según las cotizaciones de minuto con tamaño y filtro de liquidez. Supuesto de comisión de 1 USD por contrato y por lado. El contador nativo de órdenes de QC está en cero en los tres proyectos. Son libros simulados dentro de LEAN. El simultáneo real entre patas, prioridad, profundidad, deslizamiento adicional y latencia quedan sin probar. Ningún resultado constituye validación prospectiva.
