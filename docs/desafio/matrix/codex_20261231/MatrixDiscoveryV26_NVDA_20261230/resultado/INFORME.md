# Matrix Specialist V26 · NVDA
30 diciembre 2026 · Comparación histórica exploratoria en QuantConnect LEAN

**Conservar la candidata íntegra para contrastación independiente. No supera la puerta de validación.** V26 principal (15) aporta 416 USD frente a espera5, 3.623 frente a V24 y 4.093 frente a V25. Mayor neto observado en H2+H3+H4, elegido después de mirar. Las 16 combinaciones comparten señales. Ninguna es una réplica independiente del resto.

[Comité y protocolo previo](../PROTOCOLO.md) · [Revisión adversarial](../REVISION.md) · [Juez](../FALLO.md) · [Resumen](resumen.csv) · [Carteras por tramo](carteras.csv) · [Pares por tramo](pares.csv) · [Contrastes](contrastes.csv) · [Marginales](marginales.csv)

## Atribución

1. H1 cambia contrato al origen conservando el selector. Sola pierde 219 USD relativos. Gana 189 donde ambos compran, pierde 408 por cobertura. Aporta en dos de ocho contrastes de neto base. Exposición distinta.
2. H2 anticipa si el pago esperado positivo supera esperar por el mismo contrato. Añade 271 USD, 63 de ahorro de prima en las compras comunes y 208 de una sola compra adicional. Seis de ocho contrastes positivos. Sin H2 la combinación completa deja 4.891 USD.
3. H3 veta deterioro confirmado por dos estimaciones. Aislada emite 58 vetos, 55 sobre compras realizables. Evita 32 pérdidas por 2.624 y sacrifica 23 ganancias por 3.003. Pierde 379 USD frente a espera5, pero gana 314 bajo estrés. Su contribución depende del resto. Con H2 una compra anticipada positiva no puede ser vetada en el mismo instante.
4. H4 reevalúa salidas cada minuto del +11 al +58 con deterioro conjunto y regresión de continuación. Suma 203 USD sola con 56 salidas tempranas. Mejora el neto al añadirla en los ocho contrastes agregados, en promedio 330,13 USD. Empeora el peor DD aislada y pierde 137 USD relativos en 2019–21. Salir al primer deterioro sin regresión produjo −1.537 USD. El modelo se entrenó también en contratos valorables sin ejecución de entrada verificada. No se midió qué proporción representan. La comparación sin modelo se hizo solo para H4 aislada.

## Cobertura y exposición

4.777 ventanas amplias, una rechazada sin resolución. 148 admitidas, 367 variantes contando referencias. V26 principal ejecuta en 90, 53 vetos y 5 intentos sin compra. Anticipa 29 compras y cierra 36 antes de +60. En las 88 compras comunes frente a espera5 añade 313 USD y por cobertura 103 USD. Frente a V25 pierde 116 en las 40 comunes y suma 4.209 en las adicionales. La mejora frente a V25 procede de ampliar cobertura.

La prima acumulada pagada fue 20.863 USD en V26 y 35.259 en espera5. Capital reutilizado, sin igualar riesgo. Delta y gamma son aproximaciones agregadas al origen, sin emparejar exposición común. alt cuenta elecciones, no fills. V24 y V25 omiten algunos diagnósticos de elección. Las señales proceden de pruebas previas sobre este mismo histórico.

## Robustez

Con estrés, diferencias V26 menos espera5 en 2016–18, 2019–21 y 2022–26 de +230, +820 y +66 USD. Límites inferiores simultáneos de −846, −1.021 y −4.197. Se usan 30.000 remuestreos mensuales por tramo, máximo absoluto sobre 36 contrastes. No corrige búsqueda entre versiones. En pares.csv lower es límite simultáneo por tramo y drop es diferencial estresado al retirar el mejor día del diferencial. En contrastes.csv figuran los mínimos de esos campos entre tramos, no un intervalo agregado. En 2022–26 la diferencia base es −244 y drop es −369. La variante sin H1 destaca por neto y pérdida individual, pero tiene mayor drawdown que V26 y constituye una hipótesis exploratoria.

## Método y reproducción

Carteras internas de simulación en LEAN, sin órdenes nativas ni fills de broker. Un contrato por pata. Ask de entrada al minuto siguiente, bid de salida desde el minuto siguiente a la decisión o desde +60. La espera decide a +5 y compra a +6. Control de horquilla, cantidad y prima heredado. Base un dólar por pata y sentido, estrés duplica comisión y resta además media horquilla de entrada y salida. Sin garantía de simultaneidad entre patas. Efectivo al 0 %. Tramos reiniciados a 10.000 USD cada uno, se suman dólares sin componer. Drawdown máximo entre tramos sobre saldos cerrados, sin riesgo intraposición. 

32 pruebas locales. Los tres controles coinciden por tramo en operaciones, ganadoras, neto, estrés, peor pérdida, DD, retrasos y prima. Los archivos de identificación incluyen hashes de protocolo y módulos. Para repetir el análisis desde agregados, ejecutar python -B analizar.py HIST, repetir para ANT y DYN, después python -B agregar.py y python -B informe.py. No lanzar lote.py para leer resultados.

## Totales y enlaces a QuantConnect

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|142|45.77|4439.00|-322.00|12.86|2748.50|
|H1|136|45.59|4220.00|-278.00|12.02|2740.00|
|H2|143|46.15|4710.00|-294.00|12.23|2994.00|
|H1+H2|137|44.53|4315.00|-248.00|11.12|2783.50|
|H3|87|48.28|4060.00|-322.00|6.86|3062.50|
|H1+H3|88|53.41|4569.00|-278.00|6.20|3623.00|
|H2+H3|90|48.89|4750.00|-236.00|7.65|3705.00|
|H1+H2+H3|90|51.11|4522.00|-248.00|6.43|3516.00|
|H4|142|45.77|4642.00|-350.00|14.23|2896.50|
|H1+H4|136|44.85|4639.00|-278.00|12.02|3173.00|
|H2+H4|143|46.85|4913.00|-350.00|13.60|3142.00|
|H1+H2+H4|137|44.53|4734.00|-248.00|11.31|3216.50|
|H3+H4|87|49.43|4458.00|-322.00|7.38|3471.00|
|H1+H3+H4|88|52.27|4891.00|-278.00|6.55|3961.00|
|H2+H3+H4|90|51.11|5094.00|-227.00|8.06|4054.00|
|H1+H2+H3+H4|90|51.11|4855.00|-248.00|6.68|3864.50|
|V24|33|51.52|1232.00|-248.00|4.00|858.00|
|V25|40|47.50|762.00|-248.00|3.57|300.50|
|H4 sin modelo|142|23.24|-1537.00|-237.00|10.37|-3219.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|

## 2016–18 · [QC 41970164 / 02c38c06d2df9aded700b0bfd82064f6](https://www.quantconnect.com/project/41970164/02c38c06d2df9aded700b0bfd82064f6)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|29|44.83|-22.00|-322.00|7.97|-402.00|
|H1|26|46.15|81.00|-278.00|6.51|-222.50|
|H2|29|44.83|62.00|-227.00|7.07|-317.50|
|H1+H2|26|46.15|100.00|-248.00|6.23|-208.00|
|H3|18|44.44|-97.00|-322.00|6.25|-313.00|
|H1+H3|17|47.06|-27.00|-278.00|5.07|-210.50|
|H2+H3|18|44.44|-13.00|-227.00|5.43|-228.50|
|H1+H2+H3|17|47.06|-8.00|-248.00|4.89|-196.00|
|H4|29|44.83|-7.00|-322.00|7.96|-384.50|
|H1+H4|26|46.15|106.00|-278.00|6.49|-198.50|
|H2+H4|29|44.83|77.00|-227.00|7.06|-300.00|
|H1+H2+H4|26|46.15|125.00|-248.00|6.21|-184.00|
|H3+H4|18|44.44|-82.00|-322.00|6.11|-295.50|
|H1+H3+H4|17|47.06|-2.00|-278.00|4.83|-186.50|
|H2+H3+H4|18|44.44|2.00|-227.00|5.28|-211.00|
|H1+H2+H3+H4|17|47.06|17.00|-248.00|4.64|-172.00|
|V24|2|0.00|-362.00|-248.00|3.62|-392.50|
|V25|3|0.00|-350.00|-248.00|3.50|-397.50|
|H4 sin modelo|29|10.34|-418.00|-122.00|4.90|-799.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|

## 2019–21 · [QC 41969918 / b30ac80481cab01aaf0064225c0a84b1](https://www.quantconnect.com/project/41969918/b30ac80481cab01aaf0064225c0a84b1)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|19|15.79|-1260.00|-294.00|12.86|-1629.50|
|H1|19|15.79|-1176.00|-246.00|12.02|-1498.00|
|H2|20|20.00|-1197.00|-294.00|12.23|-1604.50|
|H1+H2|20|20.00|-1057.00|-246.00|11.12|-1424.50|
|H3|8|12.50|-658.00|-150.00|6.86|-794.00|
|H1+H3|8|12.50|-592.00|-157.00|6.20|-717.00|
|H2+H3|10|20.00|-737.00|-236.00|7.65|-919.50|
|H1+H2+H3|10|20.00|-615.00|-236.00|6.43|-794.00|
|H4|19|15.79|-1397.00|-350.00|14.23|-1823.00|
|H1+H4|19|15.79|-1176.00|-246.00|12.02|-1490.50|
|H2+H4|20|20.00|-1334.00|-350.00|13.60|-1798.00|
|H1+H2+H4|20|20.00|-1057.00|-246.00|11.31|-1417.00|
|H3+H4|8|12.50|-710.00|-150.00|7.38|-839.50|
|H1+H3+H4|8|12.50|-627.00|-157.00|6.55|-743.00|
|H2+H3+H4|10|20.00|-778.00|-225.00|8.06|-954.50|
|H1+H2+H3+H4|10|20.00|-639.00|-225.00|6.68|-809.50|
|V24|0|—|0.00|0.00|0.00|0.00|
|V25|5|20.00|-240.00|-236.00|2.40|-322.50|
|H4 sin modelo|19|15.79|-1010.00|-237.00|10.37|-1420.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|

## 2022–28 dic 2026 · [QC 41969483 / b30b6ad614cfe47fba1654824ecb489e](https://www.quantconnect.com/project/41969483/b30b6ad614cfe47fba1654824ecb489e)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|94|52.13|5721.00|-183.00|3.58|4780.00|
|H1|91|51.65|5315.00|-201.00|3.40|4460.50|
|H2|94|52.13|5845.00|-183.00|2.93|4916.00|
|H1+H2|91|49.45|5272.00|-201.00|2.98|4416.00|
|H3|61|54.10|4815.00|-183.00|3.65|4169.50|
|H1+H3|63|60.32|5188.00|-187.00|3.42|4550.50|
|H2+H3|62|54.84|5500.00|-183.00|3.69|4853.00|
|H1+H2+H3|63|57.14|5145.00|-187.00|2.99|4506.00|
|H4|94|52.13|6046.00|-169.00|3.55|5104.00|
|H1+H4|91|50.55|5709.00|-201.00|3.35|4862.00|
|H2+H4|94|53.19|6170.00|-169.00|2.89|5240.00|
|H1+H2+H4|91|49.45|5666.00|-201.00|2.84|4817.50|
|H3+H4|61|55.74|5250.00|-140.00|3.62|4606.00|
|H1+H3+H4|63|58.73|5520.00|-167.00|3.36|4890.50|
|H2+H3+H4|62|58.06|5870.00|-112.00|3.50|5219.50|
|H1+H2+H3+H4|63|57.14|5477.00|-167.00|2.86|4846.00|
|V24|31|54.84|1594.00|-234.00|4.00|1250.50|
|V25|32|56.25|1352.00|-214.00|3.57|1020.50|
|H4 sin modelo|94|28.72|-109.00|-92.00|6.10|-999.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|
