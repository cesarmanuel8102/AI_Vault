# NVDA Matrix Specialist V27 · 30 diciembre 2026

**Rechazada la combinación primaria.** El resultado histórico de H1 merece comprobación independiente. H1+H2 es el máximo descriptivo de una búsqueda sobre historia reutilizada. No actualizar la estrategia con ese resultado.

[Comité y prerregistro](../PROTOCOLO.md) · [Revisión de código](../REVISION.md) · [Dictamen](../FALLO.md) · [Resumen](resumen.csv) · [Carteras](carteras.csv) · [Contrastes por periodo](pares.csv) · [Contrastes agregados](contrastes.csv) · [Marginales](marginales.csv) · [Soporte](soporte.csv) · [Errores](error.csv)

## Diseño

Se mantiene V26-14 (H2+H3+H4 de V26, contrato original) como base de todos los cambios. V26-15 es V26 completa con cambio de contrato. Las etiquetas H1 a H4 de las tablas se refieren solo a reglas nuevas. V27 completa es la fila 15. Los modelos comparten 148 ventanas admitidas entre 4.777 amplias, una amplia rechazada sin resolución, sin imputar. Las 16 alternativas se resolvieron juntas en cada tramo. Primero se calcularon H3 y H4 y después los filtros H1 y H2. Los modelos usan los ocho trimestres anteriores como máximo, con ajuste trimestral. Un registro por ventana para ponderar las regresiones. Ninguna validación prospectiva.

## Resultados de los cuatro experimentos

### H3 · Movimiento y sensibilidad

Se añadió aceleración del medio, cambios de precio traducidos en dólares mediante delta y gamma por pata, variación de IV y minutos pendientes. La velocidad ya estaba representada por la variación a cinco minutos. IV y griegas aproximadas con tipos y dividendos cero y reloj de mercado de 252 × 390 minutos, no griegas observadas de un proveedor. H3 altera 40 resultados de 90, mejora 26 por 661 USD y empeora 14 por 1.695. Diferencia de −1.034. Aporta en dos de ocho combinaciones. El error absoluto medio del diferencial de mantener hasta +60 frente a liquidar al siguiente bid pasa de 90,57 a 92,59 USD en 1.190 de 1.386 estados de deterioro durante tenencia común, con 79 ventanas ponderadas por igual. No mide acierto direccional. En error.csv g=2 son las posiciones abiertas comunes y g=0 y 1 son rechazadas y admitidas en todas las variantes de contrato. Dividir errorBase y errorH3 acumulados entre n.

### H4 · Agotamiento

Adelanta 31 cierres frente a V26-14. Diez mejoran por 709 USD y 21 empeoran por 3.611, coste neto 2.902. Ninguno de sus ocho marginales agregados es positivo. El modelo aprendió a comparar con +60, aunque la salida original también podía adelantarse. Ese desajuste es una explicación posible, no una causa probada. H3+H4 mantienen las 90 compras y pierden 2.813 USD relativos. Su diferencia por tramo es −73, +253 y −2.993, respectivamente.

### H1 · Régimen previo

La expansión de volatilidad se define con dos intervalos sucesivos de 15 minutos. El filtro se apoya en el neto histórico de V26-14 por régimen, con contracción a la media. Tiene soporte en 76 de 148 ventanas. Bloquea 21, de las cuales nueve tenían compra efectiva. Evita seis pérdidas por 751 y sacrifica tres ganadoras por 523. Mejora en los ocho marginales agregados, pero el resultado aislado depende de 2019–21. Diferencias respecto de la base de +6, +268 y −46 USD. El control de media conjunta produce 5.141 frente a 5.322 de H1.

### H2 · Rescate

49 de 56 vetos tienen soporte para pronóstico. Recupera cuatro operaciones, tres ganadoras suman 67 y la perdedora resta 134. Sin aplicar el filtro H1, pierde 67 USD relativos. Cuando H1 prevalece, las dos compras recuperadas aportan 43 USD entre ambas. No justifican elegir la combinación a posteriori.

## Decisión y límites

V27 deja 2.589 USD, −2.505 frente a V26-14, −2.266 frente a V26 completa y −1.850 frente a espera5. Frente a la primera, −2.780 en operaciones comunes y +275 por diferencias de cobertura. El mejor neto histórico es H1+H2 con 5.365, de los que 5.841 proceden del periodo reciente. No confundir el resultado acumulado con una cartera continua. Los tres tramos reinician en 10.000 USD y se suman dólares sin componer. DD es la mayor caída de saldos cerrados dentro de un tramo. Efectivo sin remunerar. 

En pares.csv se aplicaron 30.000 remuestreos de meses con meses vacíos y banda máxima absoluta simultánea de 37 contrastes por tramo. lower es el límite inferior de la diferencia estresada y drop retira el día del diferencial más favorable. En contrastes.csv estas dos columnas dan los mínimos entre tramos y no son un intervalo de la suma. Ninguna mejora supera el requisito simultáneo de réplica. Las ocho combinaciones marginales comparten observaciones y no son ocho réplicas.

## Verificación

Simulación en libros internos de LEAN con cero órdenes nativas. Una unidad por pata, entrada al ask siguiente a decisión, salida al bid válido siguiente o desde +60. Un dólar por pata y sentido. Estrés duplica esa comisión y resta media horquilla adicional a entrada y salida. No acredita ejecución simultánea ni deslizamiento real. Las tres corridas reproducen compras, aciertos, neto, estrés, peor pérdida, DD, prima, retrasos y salidas anticipadas de cuatro controles previos. Archivos *.id.json con hashes de protocolo, fuentes e identificadores. 37 pruebas locales. Repetición desde agregados con python -B analizar.py para cada argumento HIST, ANT, DYN, después python -B agregar.py y python -B informe.py. Sin cambios en V26.

## Suma de tramos y enlaces a QC

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|V26-14|90|51.11|5094.00|-227.00|8.06|4054.00|
|H1|81|53.09|5322.00|-172.00|5.38|4400.50|
|H2|94|52.13|5027.00|-227.00|8.06|3949.00|
|H1+H2|83|54.22|5365.00|-172.00|5.38|4426.50|
|H3|90|44.44|4060.00|-253.00|5.58|3009.00|
|H1+H3|81|45.68|4144.00|-253.00|4.48|3208.50|
|H2+H3|94|45.74|3993.00|-253.00|6.50|2904.00|
|H1+H2+H3|83|46.99|4187.00|-253.00|4.48|3234.50|
|H4|90|50.00|2192.00|-225.00|7.37|1186.00|
|H1+H4|81|51.85|2556.00|-172.00|5.08|1660.50|
|H2+H4|94|51.06|2137.00|-225.00|7.37|1097.00|
|H1+H2+H4|83|53.01|2603.00|-172.00|5.08|1694.00|
|H3+H4|90|45.56|2281.00|-253.00|5.53|1252.00|
|H1+H3+H4|81|46.91|2542.00|-253.00|4.43|1621.00|
|H2+H3+H4|94|46.81|2226.00|-253.00|5.53|1163.00|
|H1+H2+H3+H4|83|48.19|2589.00|-253.00|4.43|1654.50|
|V26-15|90|51.11|4855.00|-248.00|6.68|3864.50|
|espera5|142|45.77|4439.00|-322.00|12.86|2748.50|
|sin veto|143|46.85|4913.00|-350.00|13.60|3142.00|
|media conjunta|85|52.94|5141.00|-227.00|5.38|4184.00|
|efectivo|0|—|0.00|0.00|0.00|0.00|

## 2016–18 · [QC 41971400 / d6bde679ec82a62638da9bee10df4928](https://www.quantconnect.com/project/41971400/d6bde679ec82a62638da9bee10df4928)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|V26-14|18|44.44|2.00|-227.00|5.28|-211.00|
|H1|14|50.00|8.00|-87.00|1.60|-121.50|
|H2|21|47.62|-82.00|-227.00|6.36|-327.50|
|H1+H2|15|53.33|34.00|-87.00|1.60|-107.00|
|H3|18|38.89|-12.00|-227.00|5.42|-230.00|
|H1+H3|14|42.86|-6.00|-87.00|1.74|-140.50|
|H2+H3|21|42.86|-96.00|-227.00|6.50|-346.50|
|H1+H2+H3|15|46.67|20.00|-87.00|1.74|-126.00|
|H4|18|44.44|-57.00|-87.00|2.66|-264.50|
|H1+H4|14|50.00|8.00|-87.00|1.60|-121.50|
|H2+H4|21|47.62|-129.00|-134.00|3.67|-365.00|
|H1+H2+H4|15|53.33|38.00|-87.00|1.60|-99.50|
|H3+H4|18|38.89|-71.00|-87.00|2.80|-283.50|
|H1+H3+H4|14|42.86|-6.00|-87.00|1.74|-140.50|
|H2+H3+H4|21|42.86|-143.00|-134.00|3.80|-384.00|
|H1+H2+H3+H4|15|46.67|24.00|-87.00|1.74|-118.50|
|V26-15|17|47.06|17.00|-248.00|4.64|-172.00|
|espera5|29|44.83|-22.00|-322.00|7.97|-402.00|
|sin veto|29|44.83|77.00|-227.00|7.06|-300.00|
|media conjunta|15|46.67|-219.00|-227.00|3.83|-370.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|

## 2019–21 · [QC 41971144 / 5dd5b8b4c6531494f8129b1e38e00628](https://www.quantconnect.com/project/41971144/5dd5b8b4c6531494f8129b1e38e00628)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|V26-14|10|20.00|-778.00|-225.00|8.06|-954.50|
|H1|8|25.00|-510.00|-172.00|5.38|-665.00|
|H2|10|20.00|-778.00|-225.00|8.06|-954.50|
|H1+H2|8|25.00|-510.00|-172.00|5.38|-665.00|
|H3|10|20.00|-530.00|-253.00|5.58|-716.00|
|H1+H3|8|25.00|-419.00|-253.00|4.48|-586.50|
|H2+H3|10|20.00|-530.00|-253.00|5.58|-716.00|
|H1+H2+H3|8|25.00|-419.00|-253.00|4.48|-586.50|
|H4|10|20.00|-709.00|-225.00|7.37|-892.00|
|H1+H4|8|25.00|-480.00|-172.00|5.08|-642.50|
|H2+H4|10|20.00|-709.00|-225.00|7.37|-892.00|
|H1+H2+H4|8|25.00|-480.00|-172.00|5.08|-642.50|
|H3+H4|10|20.00|-525.00|-253.00|5.53|-716.00|
|H1+H3+H4|8|25.00|-414.00|-253.00|4.43|-586.50|
|H2+H3+H4|10|20.00|-525.00|-253.00|5.53|-716.00|
|H1+H2+H3+H4|8|25.00|-414.00|-253.00|4.43|-586.50|
|V26-15|10|20.00|-639.00|-225.00|6.68|-809.50|
|espera5|19|15.79|-1260.00|-294.00|12.86|-1629.50|
|sin veto|20|20.00|-1334.00|-350.00|13.60|-1798.00|
|media conjunta|8|25.00|-510.00|-172.00|5.38|-665.00|
|efectivo|0|—|0.00|0.00|0.00|0.00|

## 2022–28 dic 2026 · [QC 41970703 / 8e95196a101540682dbe7e71455fb850](https://www.quantconnect.com/project/41970703/8e95196a101540682dbe7e71455fb850)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|V26-14|62|58.06|5870.00|-112.00|3.50|5219.50|
|H1|59|57.63|5824.00|-112.00|3.50|5187.00|
|H2|63|58.73|5887.00|-112.00|3.50|5231.00|
|H1+H2|60|58.33|5841.00|-112.00|3.50|5198.50|
|H3|62|50.00|4602.00|-124.00|3.17|3955.00|
|H1+H3|59|49.15|4569.00|-113.00|3.17|3935.50|
|H2+H3|63|50.79|4619.00|-124.00|3.17|3966.50|
|H1+H2+H3|60|50.00|4586.00|-113.00|3.17|3947.00|
|H4|62|56.45|2958.00|-112.00|2.70|2342.50|
|H1+H4|59|55.93|3028.00|-112.00|2.70|2424.50|
|H2+H4|63|57.14|2975.00|-112.00|2.70|2354.00|
|H1+H2+H4|60|56.67|3045.00|-112.00|2.70|2436.00|
|H3+H4|62|51.61|2877.00|-124.00|2.49|2251.50|
|H1+H3+H4|59|50.85|2962.00|-113.00|2.49|2348.00|
|H2+H3+H4|63|52.38|2894.00|-124.00|2.49|2263.00|
|H1+H2+H3+H4|60|51.67|2979.00|-113.00|2.49|2359.50|
|V26-15|63|57.14|5477.00|-167.00|2.86|4846.00|
|espera5|94|52.13|5721.00|-183.00|3.58|4780.00|
|sin veto|94|53.19|6170.00|-169.00|2.89|5240.00|
|media conjunta|62|58.06|5870.00|-112.00|3.50|5219.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|
