# NVDA Matrix Specialist V19 · ¿Qué avisa que conviene salir?

**Decisión de investigación. Conservar la entrada con espera de cinco minutos y la venta a +60 como referencia.** Entre 2022 y el 28 de diciembre de 2026 dejó 5.721 USD en 94 operaciones. La política prioritaria H1+H3 dejó 563 USD y las cuatro hipótesis juntas 1.616 USD. La peor operación mejoró con las cuatro, de −183 a −116 USD, pero el drawdown aumentó de 3,58 % a 4,41 %. Ninguna de las 16 políticas de estado batió a +60 con ninguna de las dos entradas en ese periodo. A doble coste, los tres resultados con espera de cinco minutos fueron 4.780, −289,50 y 755,50 USD, respectivamente.

[Panel de resultados](NVDA_Estado.html) · [Protocolo congelado](../PROTOCOLO.md) · [Debate previo](../COMITE.md) · [Dictamen posterior](../FALLO.md) · [Reproducir](../README.md)

## Qué sabía el modelo al vender

La primera pregunta es si la prima que se puede cobrar todavía sube. La segunda es si NVDA sigue empujando a favor de la posición y si la volatilidad implícita acompaña. La tercera es si esperar ofrece una mejora neta frente a liquidar en la siguiente cotización válida. Se usa el bid conjunto para vender las patas. La decisión usa datos disponibles hasta el minuto observado. El mejor bid posterior se calcula al final para diagnosticar errores.

* **H1** añade beneficio de liquidar, cambio del bid en 15 minutos y retroceso desde el mayor bid visto tras comprar, relativos a la prima inicial.
* **H3** incorpora al aprendizaje ventanas comparables de AMD y AVGO. Las operaciones de la cartera siguen siendo en NVDA. Su efecto mide la transferencia de ejemplos entre acciones. El modelo no observa en vivo un cruce de los tres activos como disparador.
* **H2** aproxima por pata qué parte del cambio puede provenir del subyacente, convexidad, volatilidad implícita y paso del tiempo. Las griegas se estiman con simplificaciones. No son una atribución exacta.
* **H4** mide la edad del último máximo del bid y el cambio de impulso del subyacente en dos tramos de cinco minutos, orientado según la posición.

La prueba evalúa el valor de continuar cada minuto desde +16 hasta +89 tras la señal. El primer pronóstico no positivo activa la venta al siguiente bid válido. La primera venta posible es +17 y el límite operativo +90 o antes del cierre. Hay variables de tiempo en el modelo. Sin pronóstico se espera hasta +59 y después se liquida si sigue faltando. Las dos entradas compran a +1 y +6. La segunda retrasa la primera cinco minutos, por lo que una venta en +17 supone once minutos en posición. El plazo de referencia +60 cuenta desde la señal.

## Qué falló en 2022–2026

En la compra demorada, H1+H3 liquidó 61 veces en la primera oportunidad. Esas ventas explican 4.580 de los 5.158 USD de deterioro. Hay 75 salidas anteriores a +60, 17 posteriores y dos a +60 sin previsión al decidir. Las anteriores mejoraron 27 casos por 1.427 USD y dañaron 48 por 6.504 USD. Las posteriores restaron otros 81 USD netos. Incluso quitando los dos errores tempranos más caros, el grupo de salidas tempranas pierde 3.208 USD frente a +60.

|En qué operaciones cambia el resultado frente a +60|H1+H3|Todas juntas|
|---|---:|---:|
|Mejora neta entre operaciones que a +60 no ganaban|+1.163|+1.277|
|Cambio neto en las ganadoras a +60|−6.321|−5.382|
|Resultado incremental|−5.158|−4.105|
|Ganadoras recuperadas / sacrificadas|5 / 21|8 / 16|

El impacto de las cuatro hipótesis juntas fue de −175 USD en 29 calls, −2.418 en 36 puts y −1.512 en 29 strangles. La mejora en la peor pérdida no compensa los beneficios interrumpidos. [Detalle por instrumento](DYN/mecanismo.csv) · [Impacto de vender en la primera oportunidad](DYN/coste_aviso.csv) · [Comparación emparejada](DYN/atribucion.csv).

## Señales de alerta y falsas alarmas

En las 75 salidas tempranas de H1+H3, la mediana del retroceso observado fue 11,34 % de la prima inicial cuando vender ayudó y 12,07 % cuando perjudicó. El tiempo desde el máximo fue de 6 y 4,5 minutos respectivamente. El diferencial pronosticado de continuación tuvo correlación de rangos de 0,05 con el beneficio de vender temprano frente a +60. Son descripciones condicionadas a los avisos generados. No identifican por sí solas el instante óptimo ni el rendimiento de una nueva política.

* El bid aún subía en la comparación de 15 minutos en 32 avisos. Vender perjudicó en 23 y ese subconjunto restó 3.872 USD. Cuando no subía también empeoró el resultado, en 1.205 USD. El caso más costoso fue el strangle del 23 de febrero de 2024. La señal apareció a las 10:15 ET. Al decidir, el bid estaba en el máximo observado desde la compra. Vender a +17 produjo +86 USD, frente a +1.295 a +60. El mejor bid observado a +52 habría dejado +1.520 USD.
* El 28 de marzo de 2024, en otro strangle con el bid en máximo desde compra al decidir, la salida a +17 dejó −44 USD frente a −169 a +60. La misma lectura aislada puede coincidir con desenlaces opuestos.
* 76 operaciones tuvieron algún bid rentable en la ventana observada entre +17 y el límite. El control conservó 49 ganadoras. H1+H3 conservó 33 y las cuatro juntas 41. La suma de máximos perfectos alcanzó 14.345 USD. Es un techo retrospectivo condicionado a la ventana y las cotizaciones disponibles. No mide beneficio recuperable. H1+H3 coincidió con el mejor precio en 4, salió antes en 68 y después en 22.

[Estado al decidir](DYN/estado13.csv) · [Señales contradictorias](DYN/contradicciones.csv) · [Medianas y correlaciones](DYN/variables.csv) · [Avisos](DYN/avisos.csv) · [Máximos](DYN/picos.csv).

## Capacidad predictiva y límites

En 92 operaciones con 6.702 minutos de cobertura común, el acierto del signo de esperar hasta el límite frente al siguiente bid pasó de 50,03 % en el núcleo a 52,82 % con H1+H3. Al equilibrar las dos clases, 46,98 % y 49,50 %. Las cuatro juntas alcanzaron 49,49 % equilibrado. El acierto de H1+H3 para su propia política de continuación fue 50,25 %. Los minutos de cada operación se solapan. La cifra de 6.702 no equivale a otras tantas operaciones independientes.

La diferencia de H1+H3 frente al control bajo estrés fue −5.069,50 USD. La banda simultánea de 95 % en 30.000 remuestreos de meses para ese tramo va de −9.867,52 a −271,48 USD. El ajuste cubre las variantes dinámicas y los controles previstos dentro del tramo, sin compensar la búsqueda en todas las versiones anteriores. Las cuatro juntas quedaron por debajo del control en cada uno de los cinco años. Todo es investigación histórica sobre fechas utilizadas previamente.


## Tablas de QuantConnect por periodo

Las carteras son libros de investigación dentro de LEAN. Todas empiezan con 10.000 USD. El drawdown (DD) mide profundidad en porcentaje de cierre a cierre. Estrés duplica semihorquillas y comisiones. Las dos entradas intentan comprar un contrato por pata. Fija60 equivale a V13-A en la compra original y a la espera de cinco minutos en la demorada. Δ +60 compara la venta manteniendo fija la compra. Efectivo sin interés equivale a cero.

## 2022 al 28 de diciembre de 2026

[QC 41957595 · 6e9c5d92351ae6ffd02c1e40b878b80b](https://www.quantconnect.com/project/41957595/6e9c5d92351ae6ffd02c1e40b878b80b) · 94 ventanas admitidas y 2557 restantes en NVDA. [Operaciones](DYN/operaciones.csv) · [Comparación](DYN/comparacion.csv) · [Atribución](DYN/atribucion.csv) · [Predicción](DYN/prediccion.csv) · [Entrenamiento](DYN/entrenamiento.csv)

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|94|52,13|5 721|0|−183|3,58|4 780|0|0|
|H1|94|35,11|396|−5 325|−264|8,18|−458|23|68|
|H3|94|38,30|1 030|−4 691|−131|5,18|161,5|23|69|
|H1+H3|94|35,11|563|−5 158|−134|6,71|−289,5|17|75|
|H2|94|38,30|628|−5 093|−160|7,34|−239|20|70|
|H4|94|35,11|768|−4 953|−116|5,04|−106|18|74|
|H1+H2+H3+H4|94|43,62|1 616|−4 105|−116|4,41|755,5|22|70|
|Nucleo|94|38,30|860|−4 861|−131|5,32|−15,5|24|68|
|H1+H2|94|39,36|740|−4 981|−160|6,57|−110|27|64|
|H2+H3|94|32,98|1 358|−4 363|−131|5,34|483,5|15|76|
|H1+H2+H3|94|37,23|827|−4 894|−128|6,59|−31|19|72|
|H1+H4|94|36,17|762|−4 959|−116|5,38|−98|17|75|
|H2+H4|94|39,36|661|−5 060|−160|7,17|−209|20|72|
|H1+H2+H4|94|32,98|497|−5 224|−160|6,81|−358,5|18|74|
|H3+H4|94|37,23|1 015|−4 706|−193|6,50|141|20|72|
|H1+H3+H4|94|42,55|876|−4 845|−116|6,43|10|28|64|
|H2+H3+H4|94|31,91|970|−4 751|−131|5,60|96,5|15|77|
|Fija90|94|40,43|4 310|−1 411|−324|4,73|3 389|94|0|

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|94|47,87|5 107|0|−202|3,70|4 163|0|0|
|H1|94|36,17|332|−4 775|−202|7,22|−546,5|20|72|
|H3|94|35,11|65|−5 042|−229|9,86|−811,5|20|72|
|H1+H3|94|32,98|190|−4 917|−202|9,06|−686,5|17|74|
|H2|94|36,17|345|−4 762|−202|8,81|−531|24|67|
|H4|94|32,98|126|−4 981|−202|8,42|−740|19|73|
|H1+H2+H3+H4|94|30,85|72|−5 035|−204|9,97|−795,5|19|73|
|Nucleo|94|35,11|387|−4 720|−202|6,49|−491,5|18|74|
|H1+H2|94|37,23|257|−4 850|−202|7,88|−610|25|67|
|H2+H3|94|29,79|1 541|−3 566|−202|7,07|630,5|23|69|
|H1+H2+H3|94|35,11|1 491|−3 616|−202|6,87|588|25|67|
|H1+H4|94|38,30|483|−4 624|−202|7,63|−388,5|32|59|
|H2+H4|94|37,23|111|−4 996|−202|9,41|−764|23|69|
|H1+H2+H4|94|39,36|915|−4 192|−202|5,99|25,5|30|62|
|H3+H4|94|32,98|104|−5 003|−202|9,31|−768,5|17|74|
|H1+H3+H4|94|37,23|901|−4 206|−225|7,53|27|25|66|
|H2+H3+H4|94|29,79|908|−4 199|−202|7,00|12,5|25|67|
|Fija90|94|42,55|3 696|−1 411|−344|5,89|2 772|94|0|

[Aporte de los componentes](DYN/marginal.csv) · [Intervalos](DYN/intervalos.csv) · [Por año](DYN/anual.csv) · [Cobertura](DYN/cobertura.csv)

[Brecha frente al mejor bid observado](DYN/picos.csv) · [Estado al decidir en H1+H3](DYN/estado13.csv) · [Diferencia por operación](DYN/efecto.csv)

SHA256 de la cinta `a64eb6e7f75022e42085939b59a4bdd956f93d05e36d676a226b6f90aea027d6`.

## 2019–2021

[QC 41958066 · da6ffe293e8e4a3b817ed17befdca23b](https://www.quantconnect.com/project/41958066/da6ffe293e8e4a3b817ed17befdca23b) · 21 ventanas admitidas y 1160 restantes en NVDA. [Operaciones](ANT/operaciones.csv) · [Comparación](ANT/comparacion.csv) · [Atribución](ANT/atribucion.csv) · [Predicción](ANT/prediccion.csv) · [Entrenamiento](ANT/entrenamiento.csv)

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|19|15,79|−1 260|0|−294|12,86|−1 629,5|0|0|
|H1|19|21,05|−881|379|−217|9,34|−1 288,5|0|18|
|H3|19|15,79|−1 184|76|−243|12,33|−1 587,5|1|17|
|H1+H3|19|15,79|−1 242|18|−243|12,91|−1 645|2|16|
|H2|19|15,79|−1 184|76|−243|12,33|−1 587,5|1|17|
|H4|19|21,05|−1 028|232|−243|10,78|−1 432|0|18|
|H1+H2+H3+H4|19|21,05|−1 258|2|−243|13,07|−1 649|2|16|
|Nucleo|19|21,05|−1 028|232|−243|10,78|−1 432|0|18|
|H1+H2|19|26,32|−986|274|−243|10,39|−1 388,5|1|17|
|H2+H3|19|21,05|−1 172|88|−297|12,24|−1 669|0|18|
|H1+H2+H3|19|21,05|−1 248|12|−243|12,97|−1 637|2|16|
|H1+H4|19|21,05|−881|379|−217|9,34|−1 288,5|0|18|
|H2+H4|19|15,79|−1 184|76|−243|12,33|−1 587,5|1|17|
|H1+H2+H4|19|15,79|−1 103|157|−243|11,53|−1 506|1|17|
|H3+H4|19|15,79|−1 184|76|−243|12,33|−1 587,5|1|17|
|H1+H3+H4|19|15,79|−1 241|19|−243|12,90|−1 638,5|2|16|
|H2+H3+H4|19|21,05|−992|268|−243|10,45|−1 391,5|0|18|
|Fija90|19|31,58|−1 254|6|−297|12,76|−1 646|19|0|

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H1|15|26,67|−625|273|−168|6,52|−901,5|0|14|
|H3|15|26,67|−741|157|−249|7,68|−1 017|1|13|
|H1+H3|15|26,67|−481|417|−168|5,09|−757|0|14|
|H2|15|26,67|−741|157|−249|7,68|−1 017|1|13|
|H4|15|26,67|−585|313|−168|6,12|−861,5|0|14|
|H1+H2+H3+H4|15|26,67|−588|310|−168|6,15|−864,5|0|14|
|Nucleo|15|33,33|−418|480|−249|4,46|−707|3|11|
|H1+H2|15|26,67|−456|442|−249|4,84|−742,5|2|12|
|H2+H3|15|26,67|−741|157|−249|7,68|−1 017|1|13|
|H1+H2+H3|15|26,67|−588|310|−168|6,15|−864,5|0|14|
|H1+H4|15|26,67|−625|273|−168|6,52|−901,5|0|14|
|H2+H4|15|26,67|−585|313|−168|6,12|−861,5|0|14|
|H1+H2+H4|15|26,67|−623|275|−249|6,50|−895,5|2|12|
|H3+H4|15|26,67|−741|157|−249|7,68|−1 017|1|13|
|H1+H3+H4|15|26,67|−554|344|−168|5,81|−831|0|14|
|H2+H3+H4|15|26,67|−670|228|−249|6,97|−949|1|13|
|Fija90|15|33,33|−473|425|−338|8,61|−766,5|15|0|

[Aporte de los componentes](ANT/marginal.csv) · [Intervalos](ANT/intervalos.csv) · [Por año](ANT/anual.csv) · [Cobertura](ANT/cobertura.csv)

[Brecha frente al mejor bid observado](ANT/picos.csv) · [Estado al decidir en H1+H3](ANT/estado13.csv) · [Diferencia por operación](ANT/efecto.csv)

SHA256 de la cinta `f404d48b4d32adf01bc1f39c1f33995c5a59e10fa23b305b480e3ae531ac3f87`.

## Abril de 2016–2018

[QC 41958353 · 66df2e428186fcc1497a3a030a133fb1](https://www.quantconnect.com/project/41958353/66df2e428186fcc1497a3a030a133fb1) · 33 ventanas admitidas y 912 restantes en NVDA. [Operaciones](HIST/operaciones.csv) · [Comparación](HIST/comparacion.csv) · [Atribución](HIST/atribucion.csv) · [Predicción](HIST/prediccion.csv) · [Entrenamiento](HIST/entrenamiento.csv)

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|29|44,83|−22|0|−322|7,97|−402|0|0|
|H1|29|34,48|90|112|−227|7,64|−293|11|10|
|H3|29|41,38|235|257|−227|8,42|−169|19|2|
|H1+H3|29|34,48|−53|−31|−237|9,03|−428|14|7|
|H2|29|44,83|−101|−79|−227|7,10|−503|11|10|
|H4|29|34,48|−28|−6|−227|8,51|−402,5|14|7|
|H1+H2+H3+H4|29|44,83|−142|−120|−222|6,68|−551,5|6|15|
|Nucleo|29|37,93|−1|21|−247|8,66|−389,5|16|5|
|H1+H2|29|48,28|−51|−29|−227|6,50|−463,5|9|11|
|H2+H3|29|48,28|177|199|−207|5,46|−243,5|9|12|
|H1+H2+H3|29|48,28|−56|−34|−267|5,70|−463,5|5|16|
|H1+H4|29|34,48|71|93|−227|7,73|−314|10|11|
|H2+H4|29|41,38|−254|−232|−222|7,59|−648,5|10|11|
|H1+H2+H4|29|41,38|−104|−82|−227|6,25|−518,5|5|16|
|H3+H4|29|41,38|65|87|−307|9,24|−362|18|3|
|H1+H3+H4|29|34,48|−53|−31|−237|8,94|−428,5|14|7|
|H2+H3+H4|29|41,38|−174|−152|−227|6,90|−581,5|8|13|
|Fija90|29|44,83|331|353|−227|8,72|−58|29|0|

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ventas <60|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|23|43,48|−240|0|−282|7,73|−523|0|0|
|H1|23|34,78|−675|−435|−187|8,93|−940,5|12|4|
|H3|23|43,48|−225|15|−187|5,99|−494|9|7|
|H1+H3|23|43,48|−179|61|−187|5,70|−455,5|7|9|
|H2|23|39,13|−204|36|−182|5,66|−481|8|8|
|H4|23|34,78|−595|−355|−187|9,42|−852,5|9|7|
|H1+H2+H3+H4|23|34,78|−609|−369|−187|7,72|−877,5|6|10|
|Nucleo|23|34,78|−683|−443|−187|9,67|−941|13|3|
|H1+H2|23|34,78|−471|−231|−202|7,03|−743|6|10|
|H2+H3|23|47,83|242|482|−187|5,92|−46|9|7|
|H1+H2+H3|23|47,83|−157|83|−187|5,42|−438|7|9|
|H1+H4|23|39,13|−624|−384|−187|8,52|−890,5|8|8|
|H2+H4|23|34,78|−463|−223|−202|7,32|−728|7|9|
|H1+H2+H4|23|34,78|−500|−260|−187|6,65|−769|3|13|
|H3+H4|23|34,78|−456|−216|−187|8,08|−716,5|7|9|
|H1+H3+H4|23|39,13|−307|−67|−187|5,70|−583|7|9|
|H2+H3+H4|23|43,48|−173|67|−187|5,68|−447|7|9|
|Fija90|23|34,78|−396|−156|−187|8,35|−664|23|0|

[Aporte de los componentes](HIST/marginal.csv) · [Intervalos](HIST/intervalos.csv) · [Por año](HIST/anual.csv) · [Cobertura](HIST/cobertura.csv)

[Brecha frente al mejor bid observado](HIST/picos.csv) · [Estado al decidir en H1+H3](HIST/estado13.csv) · [Diferencia por operación](HIST/efecto.csv)

SHA256 de la cinta `45d18e14926076dfd167f8644c3d98af8c9bdb718627ddc9d4ccf725cb963198`.

## Generalización y decisión

En 2019–2021 las cuatro hipótesis juntas cambiaron el resultado en +2 USD sobre 19 compras demoradas, hasta −1.258 USD. En abril de 2016–2018 restaron 120 USD sobre 29 compras, hasta −142 USD. En el primer tramo histórico se excluyeron cuatro de 33 posibles compras demoradas por falta de una entrada admisible y en 2019–2021 se excluyeron dos de 21. Con la entrada original fueron diez y seis exclusiones. El comparador no gana en esos años y tampoco sería aceptable como sistema validado. [Resumen de los seis backtests con 234 libros de investigación y enlaces a QC](resumen_conjunto.csv). Las carteras se solapan.

En 2019–2021, vender antes con H1+H3 cuando todavía subía el bid benefició 5 de 7 casos, en abril de 2016–2018 benefició 2 de 2 y en 2022–2026 benefició 9 de 32. Las muestras de los dos primeros tramos son exiguas. No usar ese resultado para retocar una regla.

## Siguiente pregunta sin probar

¿Aporta una confirmación independiente del deterioro? Comparar en fechas intactas el aviso único con exigir que fallen a la vez el movimiento favorable de NVDA y el valor de liquidación de la opción, distinguiendo los retrocesos que provienen solo de una ampliación de horquilla. Para un strangle interesa el agotamiento del movimiento en valor absoluto y la volatilidad implícita de ambas patas. Fijar las definiciones antes de medir, exigir ventaja neta sobre +60 bajo costes duplicados y conservar el control de drawdown. El máximo futuro solo sirve para diagnóstico. No está validada ninguna nueva salida.

