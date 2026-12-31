# NVDA V19 · ¿Conviene mantener las ganadoras más tiempo?

**Descartar la extensión automática.** Con compra demorada cinco minutos, la política principal H1+H3 retuvo 25 de las 48 posiciones positivas al minuto 59. Tres extensiones aportaron 691 USD y 22 restaron 2.427 USD. Se perdieron siete ganadoras. Frente al cierre a +60, la pérdida incremental de 1.736 USD se distribuyó entre los cinco años de 2022–2026. El DD pasó de 3,58 % a 6,23 %. El intervalo simultáneo del diferencial estresado comprende de −5.608 a +2.147 USD. La muestra permite rechazar la adopción bajo el protocolo, sin demostrar que toda extensión sea dañina.

Entre las 16 políticas, la de mayor neto con compra demorada fue H1+H2+H4 con 5.574 USD, por debajo de los 5.721 USD del control. En la decisión a +59, H1+H3 acertó el signo del valor de prolongar hasta +75 en 39,47 % de 38 observaciones comparables, hasta +90 en 47,37 % de 38 y hasta +120 en 51,61 % de 31. El error cuadrático solo mejoró frente al núcleo en el último plazo. La transferencia a otros periodos tampoco se sostiene. En 2019–2021 perdió 510 USD adicionales y en el tramo anterior recuperó 117 USD, aunque el saldo de este último a doble coste fue negativo.

[Panel interactivo](NVDA_V19.html) · [Regla congelada](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Atribución de ventas](V19/desglose.csv) · [Reproducir](../README.md)


## Tablas de QuantConnect por periodo

Las carteras son libros de investigación dentro de LEAN. Todas empiezan con 10.000 USD. El drawdown (DD) mide profundidad en porcentaje de cierre a cierre. Estrés duplica semihorquillas y comisiones. Las dos entradas intentan comprar un contrato por pata. Fija60 equivale a V13-A en la compra original y a la espera de cinco minutos en la demorada. Δ +60 compara la venta manteniendo fija la compra. Efectivo sin interés equivale a cero.

## 2022 al 28 de diciembre de 2026

[QC 41956740 · 458b6a057e338ac3f7dd28395be52e13](https://www.quantconnect.com/project/41956740/458b6a057e338ac3f7dd28395be52e13) · 94 ventanas admitidas y 2557 restantes en NVDA. [Operaciones](V19/operaciones.csv) · [Comparación](V19/comparacion.csv) · [Atribución](V19/atribucion.csv) · [Predicción](V19/prediccion.csv) · [Entrenamiento](V19/entrenamiento.csv)

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ganancia devuelta completa¹|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|94|52,13|5 721|0|−183|3,58|4 780|0|0|
|H1|94|45,74|4 852|−869|−183|6,22|3 924,5|24|6|
|H3|94|46,81|5 221|−500|−183|6,19|4 281,5|20|5|
|H1+H3|94|44,68|3 985|−1 736|−183|6,23|3 049,5|25|7|
|H2|94|46,81|5 205|−516|−183|5,16|4 272,5|25|5|
|H4|94|47,87|4 459|−1 262|−183|4,29|3 504,5|26|4|
|H1+H2+H3+H4|94|44,68|4 451|−1 270|−183|4,68|3 506|29|7|
|Nucleo|94|47,87|4 333|−1 388|−183|5,13|3 371,5|22|4|
|H1+H2|94|46,81|5 162|−559|−183|5,18|4 229,5|25|5|
|H2+H3|94|44,68|4 777|−944|−183|6,20|3 859|27|7|
|H1+H2+H3|94|43,62|4 056|−1 665|−183|6,26|3 116|30|8|
|H1+H4|94|46,81|5 069|−652|−183|4,64|4 129|23|5|
|H2+H4|94|46,81|5 316|−405|−183|4,31|4 376,5|25|5|
|H1+H2+H4|94|46,81|5 574|−147|−183|4,31|4 637|23|5|
|H3+H4|94|46,81|4 877|−844|−183|3,94|3 935|24|5|
|H1+H3+H4|94|45,74|4 305|−1 416|−183|4,66|3 366,5|24|6|
|H2+H3+H4|94|44,68|5 023|−698|−183|5,84|4 101,5|25|7|
|H1externa|94|45,74|4 684|−1 037|−183|4,27|3 744,5|28|6|
|G75|94|44,68|4 430|−1 291|−183|5,20|3 480,5|48|7|
|G90|94|39,36|4 811|−910|−183|4,53|3 880|48|12|
|G120|94|40,43|3 405|−2 316|−183|4,48|2 472|45|11|

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ganancia devuelta completa¹|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|94|47,87|5 107|0|−202|3,70|4 163|0|0|
|H1|94|44,68|4 517|−590|−202|4,78|3 583,5|24|5|
|H3|94|42,55|3 868|−1 239|−202|5,30|2 916|20|5|
|H1+H3|94|41,49|3 731|−1 376|−202|5,37|2 782|24|6|
|H2|94|43,62|4 420|−687|−202|5,22|3 477,5|26|5|
|H4|94|45,74|4 166|−941|−202|3,91|3 206|25|4|
|H1+H2+H3+H4|94|42,55|4 211|−896|−202|4,69|3 258|25|5|
|Nucleo|94|45,74|4 067|−1 040|−202|4,02|3 101,5|25|4|
|H1+H2|94|43,62|4 679|−428|−202|5,65|3 738,5|27|6|
|H2+H3|94|41,49|4 676|−431|−202|4,15|3 748|26|6|
|H1+H2+H3|94|41,49|3 759|−1 348|−202|5,12|2 810,5|25|6|
|H1+H4|94|45,74|4 982|−125|−202|4,78|4 043,5|23|4|
|H2+H4|94|43,62|4 785|−322|−202|4,86|3 846,5|26|5|
|H1+H2+H4|94|44,68|4 887|−220|−202|4,86|3 947,5|25|5|
|H3+H4|94|43,62|4 640|−467|−202|3,82|3 679|21|4|
|H1+H3+H4|94|43,62|4 247|−860|−202|4,26|3 293,5|24|4|
|H2+H3+H4|94|41,49|5 043|−64|−202|4,00|4 108|27|6|
|H1externa|94|43,62|5 152|45|−202|3,34|4 190|22|4|
|G75|94|42,55|3 977|−1 130|−202|4,73|3 022|46|7|
|G90|94|39,36|4 360|−747|−202|3,71|3 421|46|10|
|G120|94|39,36|2 893|−2 214|−202|5,29|1 955,5|43|9|

[Aporte de los componentes](V19/marginal.csv) · [Intervalos](V19/intervalos.csv) · [Por año](V19/anual.csv) · [Cobertura](V19/cobertura.csv)

¹ Número de extensiones de posiciones ganadoras a +59 que terminaron con neto cero o negativo.

SHA256 de la cinta `e2e19be078242db258409a59a475b64307b9a1c30cb6b9db741c8ade834e0eba`.

## 2019–2021

[QC 41957179 · a9abd04678c27c902093945fac1c6972](https://www.quantconnect.com/project/41957179/a9abd04678c27c902093945fac1c6972) · 21 ventanas admitidas y 1160 restantes en NVDA. [Operaciones](ANT/operaciones.csv) · [Comparación](ANT/comparacion.csv) · [Atribución](ANT/atribucion.csv) · [Predicción](ANT/prediccion.csv) · [Entrenamiento](ANT/entrenamiento.csv)

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ganancia devuelta completa¹|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|19|15,79|−1 260|0|−294|12,86|−1 629,5|0|0|
|H1|19|15,79|−1 640|−380|−294|16,65|−2 014,5|1|0|
|H3|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H1+H3|19|15,79|−1 770|−510|−294|17,95|−2 154,5|2|0|
|H2|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H4|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H1+H2+H3+H4|19|15,79|−1 390|−130|−294|14,16|−1 764,5|1|0|
|Nucleo|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H1+H2|19|15,79|−1 390|−130|−294|14,16|−1 764,5|1|0|
|H2+H3|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H1+H2+H3|19|15,79|−1 390|−130|−294|14,16|−1 764,5|1|0|
|H1+H4|19|15,79|−1 765|−505|−294|17,90|−2 147|2|0|
|H2+H4|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H1+H2+H4|19|15,79|−1 390|−130|−294|14,16|−1 764,5|1|0|
|H3+H4|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H1+H3+H4|19|15,79|−1 765|−505|−294|17,90|−2 147|2|0|
|H2+H3+H4|19|15,79|−1 770|−510|−294|17,95|−2 149,5|2|0|
|H1externa|19|15,79|−1 390|−130|−294|14,16|−1 769,5|1|0|
|G75|19|15,79|−1 501|−241|−294|15,21|−1 889|3|0|
|G90|19|15,79|−1 775|−515|−294|17,96|−2 153,5|3|0|
|G120|19|10,53|−1 885|−625|−294|19,09|−2 262|2|1|

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ganancia devuelta completa¹|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H1|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H3|15|20,00|−768|130|−344|11,49|−1 033|1|0|
|H1+H3|15|20,00|−768|130|−344|11,49|−1 033|1|0|
|H2|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H4|15|20,00|−768|130|−344|11,49|−1 033|1|0|
|H1+H2+H3+H4|15|20,00|−938|−40|−344|11,69|−1 210,5|1|0|
|Nucleo|15|20,00|−768|130|−344|11,49|−1 033|1|0|
|H1+H2|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H2+H3|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H1+H2+H3|15|20,00|−768|130|−344|11,49|−1 033|1|0|
|H1+H4|15|20,00|−938|−40|−344|11,69|−1 210,5|1|0|
|H2+H4|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H1+H2+H4|15|20,00|−938|−40|−344|11,69|−1 210,5|1|0|
|H3+H4|15|20,00|−768|130|−344|11,49|−1 033|1|0|
|H1+H3+H4|15|20,00|−938|−40|−344|11,69|−1 210,5|1|0|
|H2+H3+H4|15|20,00|−898|0|−344|11,64|−1 163|0|0|
|H1externa|15|20,00|−768|130|−344|11,49|−1 033|1|0|
|G75|15|20,00|−634|264|−344|11,35|−912,5|3|0|
|G90|15|20,00|−1 153|−255|−344|11,94|−1 422|3|0|
|G120|15|13,33|−1 438|−540|−344|14,63|−1 710,5|2|1|

[Aporte de los componentes](ANT/marginal.csv) · [Intervalos](ANT/intervalos.csv) · [Por año](ANT/anual.csv) · [Cobertura](ANT/cobertura.csv)

¹ Número de extensiones de posiciones ganadoras a +59 que terminaron con neto cero o negativo.

SHA256 de la cinta `273bad814d6a837df003e9c7e9aaee7978dbb8afbcfa5fe6e0db3c461bd22a99`.

## Abril de 2016–2018

[QC 41957418 · df3cd35b86b13d07e0fdd89fdadf5504](https://www.quantconnect.com/project/41957418/df3cd35b86b13d07e0fdd89fdadf5504) · 33 ventanas admitidas y 912 restantes en NVDA. [Operaciones](HIST/operaciones.csv) · [Comparación](HIST/comparacion.csv) · [Atribución](HIST/atribucion.csv) · [Predicción](HIST/prediccion.csv) · [Entrenamiento](HIST/entrenamiento.csv)

### Espera de cinco minutos

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ganancia devuelta completa¹|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|29|44,83|−22|0|−322|7,97|−402|0|0|
|H1|29|41,38|95|117|−322|7,22|−305|5|1|
|H3|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1+H3|29|41,38|95|117|−322|7,22|−305|5|1|
|H2|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1+H2+H3+H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|Nucleo|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1+H2|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H2+H3|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1+H2+H3|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1+H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H2+H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1+H2+H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H3+H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1+H3+H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H2+H3+H4|29|41,38|155|177|−322|7,22|−237,5|5|1|
|H1externa|29|44,83|−22|0|−322|7,97|−402|0|0|
|G75|29|37,93|220|242|−322|7,56|−201|13|2|
|G90|29|34,48|320|342|−322|8,05|−74,5|13|3|
|G120|29|37,93|−384|−362|−322|8,77|−775|10|2|

### Entrada original

|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|Ganancia devuelta completa¹|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Fija60|23|43,48|−240|0|−282|7,73|−523|0|0|
|H1|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|H3|23|39,13|−735|−495|−282|8,88|−1 011|3|2|
|H1+H3|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|H2|23|43,48|−630|−390|−282|7,85|−908|3|1|
|H4|23|39,13|−735|−495|−282|8,88|−1 011|3|2|
|H1+H2+H3+H4|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|Nucleo|23|39,13|−735|−495|−282|8,88|−1 011|3|2|
|H1+H2|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|H2+H3|23|43,48|−630|−390|−282|7,85|−908|3|1|
|H1+H2+H3|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|H1+H4|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|H2+H4|23|39,13|−650|−410|−282|8,88|−931|4|2|
|H1+H2+H4|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|H3+H4|23|39,13|−735|−495|−282|8,88|−1 011|3|2|
|H1+H3+H4|23|43,48|−255|−15|−282|7,88|−533,5|2|1|
|H2+H3+H4|23|39,13|−650|−410|−282|8,88|−931|4|2|
|H1externa|23|43,48|−240|0|−282|7,73|−523|0|0|
|G75|23|43,48|−201|39|−282|7,30|−490|10|1|
|G90|23|34,78|−388|−148|−282|8,41|−663,5|10|3|
|G120|23|39,13|−689|−449|−282|8,21|−971|9|2|

[Aporte de los componentes](HIST/marginal.csv) · [Intervalos](HIST/intervalos.csv) · [Por año](HIST/anual.csv) · [Cobertura](HIST/cobertura.csv)

¹ Número de extensiones de posiciones ganadoras a +59 que terminaron con neto cero o negativo.

SHA256 de la cinta `8c97518102b2b7186c7cdc37842013acc5dad025a0d96be6309cc44f8b58fdf8`.

## Decisión

Conservar la espera de cinco minutos como control de investigación. H1 recoge el recorrido del precio de liquidación, H2 aproxima las contribuciones de las griegas, H3 incorpora ejemplos comparables de AMD y AVGO al ajuste y H4 mide pérdida de impulso y edad del máximo observado. H1externa entrena sin los ejemplos de NVDA. G75, G90 y G120 prolongan las ganadoras que pueden permanecer hasta cada plazo. El protocolo independiente V19 Estado estudia avisos antes de +59 y posiciones negativas. Estos periodos ya se han estudiado en versiones previas.

