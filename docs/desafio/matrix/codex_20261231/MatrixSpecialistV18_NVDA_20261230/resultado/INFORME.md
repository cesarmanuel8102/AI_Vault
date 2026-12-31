# Matrix Specialist V18 · NVDA
## Veredicto
**Conservar las dos referencias y descartar el cambio de salida para adopción.** En las 94 operaciones de 2022 al 28 de diciembre de 2026, esperar cinco minutos adicionales para comprar al minuto 6 y vender al minuto 60 dejó 5.721 USD netos. V13-A dejó 5.107 USD. H1+H2, contraste principal fijado de antemano, dejó 3.999 USD con la compra demorada y 3.385 con la original. La pérdida relativa fue idéntica, 1.722 USD. Ambas series comparten las mismas decisiones de venta. No constituyen dos réplicas independientes.

La mejor variante V18 por neto en el tramo reciente fue H2+H4 con la compra demorada. Dejó 4.876 USD, 845 menos que esperar hasta +60, con un drawdown de 4,52 % frente a 3,58 %. Su selección por ranking es exploratoria. El año 2024 explica 2.567 USD y los dos últimos años juntos aportaron 222 USD. Espera5 obtuvo 495 USD en los dos últimos años. El resultado reciente depende en gran medida del periodo.

[Panel interactivo](NVDA_V18.html) · [Reglas fijadas](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Dictamen](../FALLO.md) · [Reproducir](../README.md)

## Qué se midió
El universo, la admisión, los instrumentos, los strikes y los momentos de compra de las referencias se verificaron contra V17. La prueba cambia la decisión de vender y mantiene una unidad por pata. A los 29 y 44 minutos desde la señal se decide si conviene vender al minuto siguiente o dejar abierta la posición. La primera orden de venta simulada es definitiva. Si ninguna se activa, el objetivo es +60. Esta vez cada ventana se evalúa, aunque V16 hubiera guardado silencio.

Se ajustan modelos por horizonte usando como máximo ocho trimestres anteriores, con datos de ventanas admitidas y descartadas que tienen precios válidos. Se exige al menos una compra posible y ambos bids de salida exactos para las etiquetas. Cada hipótesis se añadió por separado y junto a las demás para formar las 16 combinaciones, incluido el núcleo. Se comprueban dos compras fijas y la de V16 como diagnóstico. Las etiquetas de +44 quedan en sombra si ya se vendió. Las operaciones perdidas por falta de precio de compra se informan en cada tabla CSV, sin inventar fills.

## Qué aportó cada variable en el tramo reciente
Cada contraste marginal compara dos políticas idénticas salvo por el componente indicado. Se calculan ocho por componente. Los efectos no son sumables ni independientes.

|Factor|Qué observa|Δ medio USD al añadirlo con compra +6|Rango USD|
|---|---|---:|---:|
|H1|Tres tramos consecutivos de la prima y del precio orientado de NVDA|−316,50|−582 a −131|
|H2|Ahorro y sacrificio potenciales relativos a la prima|+1.186,50|+905 a +1.353|
|H3|Desequilibrio de tamaños y volumen firmado de cinco minutos|−132,00|−322 a +52|
|H4|Entrenamiento compartido con opciones de AMD|+338,75|+171 a +545|

**H1.** Exigir la trayectoria completa y resumirla en tercios no distinguió las recuperaciones grandes. Los movimientos de los tres tramos de la prima suman el cambio acumulado que ya está en el núcleo. La redundancia también afecta la regularización. Esta prueba no agota todas las formas de representar la trayectoria.

**H2.** Sustituir la decisión binaria por una que estima magnitudes redujo el coste de vender mal frente al núcleo. No llegó a batir la salida fija. H1+H2 generó las mismas ventas que una regresión directa en las 94 operaciones. Con diseño y penalización idénticos, la diferencia de los dos ajustes lineales equivale al ajuste directo antes de aplicar pisos de cero. El algoritmo comprobó esa identidad en cada ajuste.

**H3.** La cobertura de tamaños y volumen alcanzó las 188 preguntas de cartera. Los tamaños visibles de cierre de minuto y el volumen orientado por signo del cambio de cierre no identifican por sí solos quién inició la negociación. No se probó el libro completo de órdenes.

**H4.** De 2.651 ventanas NVDA con estructura, 1.967 tuvieron una compra equivalente en AMD en al menos uno de los momentos. H4 sola redujo la peor pérdida reciente de 183 a 102 USD con compra +6 y dejó 3.551 USD. Su incremento de 319 frente al núcleo depende de una jornada de 365. Entrenar H1+H2 en NVDA y aplicarlo a AMD dio 51,06 % de acierto equilibrado en 3.478 preguntas cubiertas. El modelo propio de AMD alcanzó 52,17 %. AMD comparte el sector y solo se estudia en fechas y estructuras ligadas a NVDA. La prueba no demuestra generalización a otros sectores ni ofrece un saldo de AMD.

## Dónde se cedió el dinero
Con compra +6, las 61 ventas anticipadas de H1+H2 mejoraron 32 resultados por 842 USD, empeoraron 28 por 2.564 USD y empataron uno. Transformaron dos operaciones no ganadoras en ganadoras y sacrificaron diez ganadoras. La operación de mayor sacrificio fue una call 192,50 del 4 de mayo de 2022 con dos días a vencimiento. La venta a +30 obtuvo 118 USD, frente a 633 a +60. En una put 497,50 del 29 de diciembre de 2023 se obtuvieron 196 en lugar de 561. Incluso quitando esos dos casos, el deterioro fue de 842 USD.

|Partición|Ventas anticipadas|Importe a favor USD|Importe en contra USD|Δ neto USD|
|---|---:|---:|---:|---:|
|Minuto 30|40|550|−2.138|−1.588|
|Minuto 45|21|292|−426|−134|
|Con alerta previa de V16|33|330|−1.157|−827|
|Sin alerta de V16|28|512|−1.407|−895|

Las dos primeras filas y las dos últimas son particiones alternativas de las mismas 61 salidas. No se deben sumar entre sí. El diferencial en los casos vendidos a +30 no estima lo que ocurriría con una nueva política que esperase hasta +45, porque cambiaría el conjunto que recibe esa segunda decisión.

## Capacidad predictiva
En 184 decisiones con cobertura común, el acierto equilibrado frente a +60 fue 52,88 % en el núcleo, 51,73 % en H1, 55,48 % en H2, 55,95 % en H1+H2 y 58,03 % al combinar las cuatro. El error cuadrático de magnitud aumentó de 0,5223 en H2 a 0,5438 en H1+H2. En 4.853 preguntas de NVDA fuera de cartera el acierto equilibrado de H1+H2 bajó a 52,15 %. Las preguntas por horizonte se solapan. El acierto de venta y la proporción de operaciones rentables tienen denominadores diferentes.

Con fricción duplicada, H1+H2 con espera dejó 3.090,50 USD frente a 4.780 USD de la espera fija. El diferencial fue −1.689,50, con banda simultánea histórica al 95 % de −4.245,50 a +866,50. La amplitud impide asegurar un perjuicio estadísticamente concluyente o sostener una mejora. Se usaron 30.000 remuestreos de meses operables completos, incluidos los que carecen de operaciones. El ajuste considera las variantes de esta versión y no la totalidad de decisiones de investigación anteriores.



## Resultados en QuantConnect por periodo

Las tablas presentan importes netos de los libros simulados con cotizaciones dentro de LEAN. Estrés significa duplicar las comisiones y las semihorquillas. DD es la profundidad porcentual máxima de cierre a cierre. Capital inicial independiente de 10.000 USD, una unidad por pata. Efectivo sin remunerar equivale a cero en cada periodo.

## 2022 al 28 de diciembre de 2026

[QC 41955453 · 5cf1117ca691f01527ba8cd6b219a6d2](https://www.quantconnect.com/project/41955453/5cf1117ca691f01527ba8cd6b219a6d2) · 94 ventanas admitidas y 2557 restantes. [Operaciones](V18/operaciones.csv) · [Comparación](V18/comparacion.csv) · [Atribución](V18/atribucion.csv) · [Predicción](V18/prediccion.csv) · [Entrenamiento](V18/entrenamiento.csv)

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|V13-A|94|47,87|5 107|0|−202|3,70|4 163|0|
|H1|94|42,55|2 480|−2 627|−202|4,09|1 583|77|
|H2|94|40,43|3 967|−1 140|−202|7,32|3 047,5|58|
|H1+H2|94|42,55|3 385|−1 722|−202|4,97|2 473,5|61|
|Nucleo|94|44,68|2 618|−2 489|−202|4,55|1 714|79|
|H3|94|41,49|2 448|−2 659|−202|5,76|1 546|80|
|H4|94|45,74|2 937|−2 170|−202|4,55|2 030|77|
|H1+H3|94|42,55|2 158|−2 949|−202|6,00|1 263,5|77|
|H2+H3|94|40,43|3 801|−1 306|−202|5,73|2 878,5|57|
|H1+H2+H3|94|41,49|3 363|−1 744|−202|5,02|2 451|59|
|H1+H4|94|43,62|2 651|−2 456|−202|5,29|1 748|79|
|H2+H4|94|40,43|4 262|−845|−202|5,53|3 337,5|60|
|H1+H2+H4|94|45,74|3 803|−1 304|−202|4,31|2 882|54|
|H3+H4|94|43,62|2 834|−2 273|−202|5,15|1 929|78|
|H1+H3+H4|94|43,62|2 703|−2 404|−202|4,50|1 800,5|78|
|H2+H3+H4|94|40,43|3 974|−1 133|−202|6,07|3 050,5|61|
|H1+H2+H3+H4|94|44,68|3 766|−1 341|−202|4,35|2 846,5|52|
|Directa12|94|42,55|3 385|−1 722|−202|4,97|2 473,5|61|

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Espera5|94|52,13|5 721|0|−183|3,58|4 780|0|
|H1|94|42,55|3 094|−2 627|−183|3,20|2 200|77|
|H2|94|41,49|4 581|−1 140|−183|5,52|3 664,5|58|
|H1+H2|94|43,62|3 999|−1 722|−183|4,67|3 090,5|61|
|Nucleo|94|44,68|3 232|−2 489|−183|3,31|2 331|79|
|H3|94|42,55|3 062|−2 659|−183|3,94|2 163|80|
|H4|94|44,68|3 551|−2 170|−102|3,31|2 647|77|
|H1+H3|94|42,55|2 772|−2 949|−183|3,86|1 880,5|77|
|H2+H3|94|43,62|4 415|−1 306|−183|4,63|3 495,5|57|
|H1+H2+H3|94|43,62|3 977|−1 744|−183|4,71|3 068|59|
|H1+H4|94|43,62|3 265|−2 456|−183|3,41|2 365|79|
|H2+H4|94|43,62|4 876|−845|−183|4,52|3 954,5|60|
|H1+H2+H4|94|44,68|4 417|−1 304|−183|4,18|3 499|54|
|H3+H4|94|42,55|3 448|−2 273|−102|3,34|2 546|78|
|H1+H3+H4|94|43,62|3 317|−2 404|−183|3,40|2 417,5|78|
|H2+H3+H4|94|42,55|4 588|−1 133|−183|4,64|3 667,5|61|
|H1+H2+H3+H4|94|45,74|4 380|−1 341|−183|4,22|3 463,5|52|
|Directa12|94|43,62|3 999|−1 722|−183|4,67|3 090,5|61|

### Entrada V16, verificación auxiliar

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|V16|94|44,68|4 420|−787|−202|3,33|3 502,5|43|
|Compra16_60|94|47,87|5 207|0|−202|3,70|4 266,5|0|
|H1|94|42,55|2 580|−2 627|−202|4,09|1 686,5|77|
|H2|94|40,43|4 067|−1 140|−202|7,32|3 151|58|
|H1+H2|94|42,55|3 485|−1 722|−202|4,97|2 577|61|
|H2+H4|94|40,43|4 362|−845|−202|5,53|3 441|60|
|H1+H2+H3+H4|94|44,68|3 866|−1 341|−202|4,35|2 950|52|

[Cambios por factor](V18/marginal.csv) · [Ganancias y sacrificios por grupo](V18/desglose.csv) · [Casos de H1+H2](V18/operaciones12.csv) · [Intervalos](V18/intervalos.csv)

SHA256 de la cinta `39e748eda6fc8ed9b875657e7ccf9c64c977834923013af0119b9abf7923f93a`.

## 2019–2021

[QC 41955818 · 1a867bc90ee3e836944b20203f53a8ee](https://www.quantconnect.com/project/41955818/1a867bc90ee3e836944b20203f53a8ee) · 21 ventanas admitidas y 1160 restantes. [Operaciones](ANT/operaciones.csv) · [Comparación](ANT/comparacion.csv) · [Atribución](ANT/atribucion.csv) · [Predicción](ANT/prediccion.csv) · [Entrenamiento](ANT/entrenamiento.csv)

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|V13-A|15|20,00|−898|0|−344|11,64|−1 163|0|
|H1|15|46,67|−401|497|−192|4,37|−692|13|
|H2|15|20,00|−562|336|−216|9,00|−831|7|
|H1+H2|15|20,00|−542|356|−216|8,98|−811|8|
|Nucleo|15|46,67|−401|497|−192|4,37|−692|13|
|H3|15|46,67|−401|497|−192|4,37|−692|13|
|H4|15|46,67|−401|497|−192|4,37|−692|13|
|H1+H3|15|46,67|−401|497|−192|4,37|−692|13|
|H2+H3|15|20,00|−562|336|−216|9,00|−831|7|
|H1+H2+H3|15|20,00|−542|356|−216|8,98|−811|8|
|H1+H4|15|40,00|−554|344|−192|6,01|−843,5|13|
|H2+H4|15|33,33|−596|302|−192|6,36|−883,5|10|
|H1+H2+H4|15|26,67|−277|621|−192|6,49|−568,5|9|
|H3+H4|15|46,67|−401|497|−192|4,37|−692|13|
|H1+H3+H4|15|40,00|−579|319|−192|6,06|−869,5|14|
|H2+H3+H4|15|33,33|−248|650|−192|6,15|−541|10|
|H1+H2+H3+H4|15|26,67|−277|621|−192|6,49|−568,5|9|
|Directa12|15|20,00|−542|356|−216|8,98|−811|8|

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Espera5|19|15,79|−1 260|0|−294|12,86|−1 629,5|0|
|H1|19|26,32|−898|362|−222|9,25|−1 306|17|
|H2|19|15,79|−799|461|−222|8,41|−1 177|10|
|H1+H2|19|15,79|−824|436|−222|8,51|−1 200|11|
|Nucleo|19|26,32|−828|432|−222|8,55|−1 250,5|18|
|H3|19|26,32|−828|432|−222|8,55|−1 250,5|18|
|H4|19|26,32|−828|432|−222|8,55|−1 250,5|18|
|H1+H3|19|26,32|−908|352|−222|9,35|−1 316|16|
|H2+H3|19|15,79|−799|461|−222|8,41|−1 177|10|
|H1+H2+H3|19|15,79|−824|436|−222|8,51|−1 200|11|
|H1+H4|19|26,32|−1 031|229|−222|10,58|−1 455|17|
|H2+H4|19|26,32|−833|427|−222|8,60|−1 229,5|13|
|H1+H2+H4|19|21,05|−534|726|−222|5,63|−945|13|
|H3+H4|19|26,32|−828|432|−222|8,55|−1 250,5|18|
|H1+H3+H4|19|26,32|−1 066|194|−222|10,93|−1 491|17|
|H2+H3+H4|19|26,32|−485|775|−222|5,47|−887|13|
|H1+H2+H3+H4|19|21,05|−534|726|−222|5,63|−945|13|
|Directa12|19|15,79|−824|436|−222|8,51|−1 200|11|

### Entrada V16, verificación auxiliar

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|V16|15|40,00|−759|108|−344|7,86|−1 034|7|
|Compra16_60|15|20,00|−867|0|−344|11,34|−1 120|0|
|H1|15|46,67|−370|497|−192|4,06|−649|13|
|H2|15|20,00|−531|336|−192|8,70|−788|7|
|H1+H2|15|20,00|−511|356|−192|8,68|−768|8|
|H2+H4|15|33,33|−565|302|−192|6,05|−840,5|10|
|H1+H2+H3+H4|15|26,67|−246|621|−192|6,19|−525,5|9|

[Cambios por factor](ANT/marginal.csv) · [Ganancias y sacrificios por grupo](ANT/desglose.csv) · [Casos de H1+H2](ANT/operaciones12.csv) · [Intervalos](ANT/intervalos.csv)

SHA256 de la cinta `c3e289e1dd2e4c5c0f4a9afb0362cf59f80384991294827405f67e81fd1a69c4`.

## Abril de 2016–2018

[QC 41956026 · 5f51bbc0e45690bfe31f43e29bef9ebf](https://www.quantconnect.com/project/41956026/5f51bbc0e45690bfe31f43e29bef9ebf) · 33 ventanas admitidas y 912 restantes. [Operaciones](HIST/operaciones.csv) · [Comparación](HIST/comparacion.csv) · [Atribución](HIST/atribucion.csv) · [Predicción](HIST/prediccion.csv) · [Entrenamiento](HIST/entrenamiento.csv)

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|V13-A|23|43,48|−240|0|−282|7,73|−523|0|
|H1|23|43,48|−119|121|−282|6,84|−409,5|9|
|H2|23|43,48|−493|−253|−282|6,80|−776|11|
|H1+H2|23|34,78|−597|−357|−282|7,61|−869,5|9|
|Nucleo|23|43,48|−101|139|−282|6,94|−398|11|
|H3|23|43,48|−101|139|−282|6,94|−398|11|
|H4|23|43,48|−97|143|−282|6,90|−394,5|10|
|H1+H3|23|43,48|−99|141|−282|6,82|−392|9|
|H2+H3|23|43,48|−513|−273|−282|6,99|−798|11|
|H1+H2+H3|23|34,78|−613|−373|−282|7,58|−881,5|10|
|H1+H4|23|43,48|−128|112|−282|6,93|−419|10|
|H2+H4|23|47,83|−364|−124|−282|6,64|−654,5|10|
|H1+H2+H4|23|39,13|−552|−312|−282|7,16|−830|10|
|H3+H4|23|43,48|−97|143|−282|6,90|−394,5|10|
|H1+H3+H4|23|47,83|−79|161|−282|6,63|−374,5|10|
|H2+H3+H4|23|47,83|−364|−124|−282|6,64|−654,5|10|
|H1+H2+H3+H4|23|39,13|−572|−332|−282|7,18|−847,5|10|
|Directa12|23|34,78|−597|−357|−282|7,61|−869,5|9|

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Espera5|29|44,83|−22|0|−322|7,97|−402|0|
|H1|29|41,38|138|160|−322|7,14|−257|11|
|H2|29|41,38|−143|−121|−322|6,31|−530,5|15|
|H1+H2|29|41,38|−225|−203|−322|6,67|−600,5|14|
|Nucleo|29|41,38|156|178|−322|7,24|−245,5|13|
|H3|29|41,38|67|89|−322|6,58|−346,5|15|
|H4|29|41,38|252|274|−322|6,47|−147|15|
|H1+H3|29|41,38|158|180|−322|7,13|−239,5|11|
|H2+H3|29|41,38|−131|−109|−322|6,19|−523,5|15|
|H1+H2+H3|29|41,38|−371|−349|−322|6,73|−745|16|
|H1+H4|29|41,38|221|243|−322|6,49|−171,5|15|
|H2+H4|29|44,83|−116|−94|−322|6,07|−516|16|
|H1+H2+H4|29|37,93|−327|−305|−322|6,48|−713|16|
|H3+H4|29|41,38|252|274|−322|6,47|−147|15|
|H1+H3+H4|29|41,38|270|292|−322|6,20|−127|15|
|H2+H3+H4|29|44,83|−116|−94|−322|6,07|−516|16|
|H1+H2+H3+H4|29|41,38|−324|−302|−322|6,27|−709|16|
|Directa12|29|41,38|−225|−203|−322|6,67|−600,5|14|

### Entrada V16, verificación auxiliar

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|V16|24|41,67|−199|63|−282|7,41|−500|6|
|Compra16_60|24|41,67|−262|0|−282|7,95|−555,5|0|
|H1|24|41,67|−140|122|−282|7,04|−444,5|10|
|H2|24|41,67|−514|−252|−282|7,00|−811|12|
|H1+H2|24|33,33|−618|−356|−282|7,81|−904,5|10|
|H2+H4|24|45,83|−385|−123|−282|6,85|−689,5|11|
|H1+H2+H3+H4|24|37,50|−593|−331|−282|7,38|−882,5|11|

[Cambios por factor](HIST/marginal.csv) · [Ganancias y sacrificios por grupo](HIST/desglose.csv) · [Casos de H1+H2](HIST/operaciones12.csv) · [Intervalos](HIST/intervalos.csv)

SHA256 de la cinta `1e63856f0b21cf53709b89f24fe1a23ca63fb2b1fa87477b20609249576a38f7`.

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

