# NVDA Matrix Specialist V29 · 31 diciembre 2026

**Rechazar la combinación principal.** Los cuatro bloques juntos dejan 5.130 USD. El núcleo sin bloques deja 5.547. V27 H1 y V27 H1+H2 reproducen 5.322 y 5.365 USD. La mejor variante observada usa H3 y H4 con la regla de rescate V27 y deja 5.706 USD. Su selección es retrospectiva y se mantienen las referencias previas.

[Protocolo y comité](../PROTOCOLO.md) · [Revisión previa](../REVISION.md) · [Juez](../FALLO.md) · [Resumen](resumen.csv) · [Tramos](carteras.csv) · [Cobertura](cobertura.csv) · [Errores](predictivo.csv) · [Pares](pares.csv) · [Contrastes](contrastes.csv) · [Marginales](marginales.csv)

## Qué se puso a prueba

La modificación es un veto de entrada. El modelo deja pasar la compra prevista salvo previsión de pérdida. Nunca cambia contrato, cantidad, minuto de compra ni salida. Las compras comunes tienen diferencia económica cero, comprobada en los 57 pares de cada tramo. Los modelos con prefijo Rescate repiten el filtro sobre V27 H1+H2. Ese rescate pertenece a la versión anterior. No hubo búsqueda de nuevos tickers ni optimización de umbrales.

4.777 ventanas amplias con una rechazada sin resolución. 148 admitidas. Sobre la base V27 H1, 83 intentos elegibles incluidos dos sin ejecución. Entrenamiento trimestral de ridge sobre etiquetas netas de compras contrafactuales previas de referencia. Mínimo 100 casos de los ocho trimestres anteriores. La ausencia de un bloque devuelve el subconjunto observable, o la compra heredada si falta modelo. Las métricas predictivas comunes cubren 70 intentos de 83. El MAE mide error de neto por intento en USD. El acierto es la fracción de compras cerradas en positivo, sujeto a selección.

## Resultados

1. H2, liderazgo de QQQ, SMH, AMD y AVGO rezagado cinco minutos. Pierde 717 USD frente al núcleo y 778 frente al orden temporal inverso usando exclusivamente pasado. Perjudica ocho de ocho contrastes marginales. Las series contienen exposición compartida con NVDA. No hay respaldo para atribuir causalidad ni para invertir la señal.
2. H4, cambios y divergencia de volumen frente a las veinte sesiones anteriores al mismo minuto. Aporta 30 USD al núcleo al evitar una pérdida. Combinada con H2 deja 4.605, 717 menos que V27 H1. No se observan absorción real ni agresores. Los horarios incompletos reducen cobertura.
3. H1, desequilibrio en tamaños de opciones y presión aproximada por cuerpos de velas de NVDA. Igual neto que el núcleo aislado. Estas barras de minuto no identifican órdenes individuales ni cancelaciones.
4. H3, IV entre strikes y sus cambios en cuatro contratos fijos. Aporta 33 USD sobre el núcleo y mejora en ocho de ocho comparaciones agregadas que comparten observaciones. La segunda banda de vencimiento con par ATM deja 5.580 USD, sin incremento. Añadir concentración del interés abierto de las cuatro opciones deja 5.550. Solo 63 decisiones con soporte completo para esta extensión. Se exigió misma marca temporal en las cuatro observaciones, sin relleno y con antigüedad máxima cinco días. Los registros Interest29.json por tramo muestran antigüedades de cero a dos días a nivel de captura. No representan la cadena completa. La IV emplea aproximación sin dividendos ni tipos y reloj de negociación.

## Qué explica el resultado

V29 completa excluyó 14 compras de V27 H1. Once pérdidas evitadas ahorraron 953 USD y tres ganadoras excluidas costaron 1.145. El error cae de 152,37 a 152,05 frente al núcleo, con un deterioro económico de 417 USD. El resultado bajo estrés es 4.420 frente a 4.400,50 de V27 H1 y 4.426,50 de V27 H1+H2. Frente a V27 H1, límites inferiores simultáneos por tramo de −47,50, −212 y −2.113,03 USD.

**H3+H4** deja 5.689 frente a 5.322 de V27 H1. Las diferencias por periodo son +30, +353 y −16. De los 367 USD, 225 se consiguen con el núcleo y 142 corresponden a los bloques adicionales. Añadir H4 a H3 evita una sola pérdida de 109 USD. Error absoluto 151,38 frente a 152,37 sobre 70 intentos. Con rescate suma una compra por 17 USD. Esta variante deja 38, −157 y 5.825 frente a 34, −510 y 5.841 de V27 H1+H2. Solo tres compras en 2019–21 frente a ocho. No se programó un contraste simultáneo directo del máximo retrospectivo con V27. Congelar una hipótesis para medición futura y evitar interpretar el máximo como una mejora confirmada.

## Reproducción y límites

Resultados de libros internos de LEAN con cero órdenes nativas. Una unidad por pata, compra al ask siguiente, cierre al bid disponible según V26. Un dólar por pata y sentido. Estrés duplica comisión y resta media horquilla adicional al entrar y salir. No acredita fills, simultaneidad ni capacidad de escalar. Suma sin capitalización de tres cuentas independientes de 10.000 USD. Drawdown máximo por tramo sobre saldos cerrados. Efectivo al 0 %. Histórico reutilizado sin validación prospectiva.

Banda por tramo sobre 57 contrastes estresados, máximo absoluto centrado de 30.000 remuestreos mensuales, sin corrección entre versiones. En pares.csv lower es el límite inferior y drop retira la mejor jornada del diferencial. En contrastes.csv esas dos columnas muestran mínimos entre tramos. En predictivo.csv mae solo para las 16 combinaciones sobre muestra común. En cobertura.csv e es minuto relativo de ejecución prevista, ty 1 call, 2 put, 4 doble. En pares.csv both se aplica solo al contraste entre modelos con datos completos, no a las referencias originales.

42 pruebas locales. El lector verifica hashes, IDs, finalización y nueve métricas de los dos controles contra cada periodo de V27. Ejecutar python -B analizar.py con HIST, ANT y DYN por separado, después python -B agregar.py y python -B informe.py. Los archivos *.id.json conservan las identidades de código y protocolo. No se requiere relanzar los backtests para consultar los agregados.

## Totales y enlaces a QC

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|núcleo|70|57.14|5547.00|-143.00|2.94|4794.50|
|H1|70|57.14|5547.00|-143.00|2.94|4794.50|
|H2|70|55.71|4830.00|-143.00|3.74|4095.00|
|H1+H2|69|56.52|4870.00|-143.00|3.74|4139.50|
|H3|70|58.57|5580.00|-143.00|3.50|4841.00|
|H1+H3|67|59.70|5631.00|-143.00|2.94|4908.00|
|H2+H3|68|57.35|4884.00|-143.00|3.74|4161.00|
|H1+H2+H3|68|57.35|4884.00|-143.00|3.74|4161.00|
|H4|69|57.97|5577.00|-143.00|2.94|4842.00|
|H1+H4|69|57.97|5577.00|-143.00|2.94|4842.00|
|H2+H4|68|55.88|4605.00|-143.00|3.74|3895.50|
|H1+H2+H4|69|56.52|4860.00|-143.00|3.74|4142.50|
|H3+H4|69|59.42|5689.00|-143.00|2.92|4954.50|
|H1+H3+H4|66|59.09|5626.00|-143.00|2.94|4911.00|
|H2+H3+H4|65|58.46|4802.00|-112.00|3.74|4114.50|
|H1+H2+H3+H4|67|59.70|5130.00|-112.00|3.71|4420.00|
|V27 H1|81|53.09|5322.00|-172.00|5.38|4400.50|
|V27 H1+H2|83|54.22|5365.00|-172.00|5.38|4426.50|
|retardo inverso|67|56.72|5608.00|-143.00|2.63|4877.00|
|H3 plazo|70|58.57|5580.00|-143.00|3.50|4841.00|
|H3 plazo OI|71|57.75|5550.00|-143.00|3.50|4793.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Rescate núcleo|72|58.33|5590.00|-143.00|2.94|4820.50|
|Rescate H1|72|58.33|5590.00|-143.00|2.94|4820.50|
|Rescate H2|72|56.94|4873.00|-143.00|3.74|4121.00|
|Rescate H1+H2|71|57.75|4913.00|-143.00|3.74|4165.50|
|Rescate H3|72|59.72|5623.00|-143.00|3.50|4867.00|
|Rescate H1+H3|68|60.29|5648.00|-143.00|2.94|4919.50|
|Rescate H2+H3|70|58.57|4927.00|-143.00|3.74|4187.00|
|Rescate H1+H2+H3|70|58.57|4927.00|-143.00|3.74|4187.00|
|Rescate H4|71|59.15|5620.00|-143.00|2.94|4868.00|
|Rescate H1+H4|71|59.15|5620.00|-143.00|2.94|4868.00|
|Rescate H2+H4|70|57.14|4648.00|-143.00|3.74|3921.50|
|Rescate H1+H2+H4|71|57.75|4903.00|-143.00|3.74|4168.50|
|Rescate H3+H4|70|60.00|5706.00|-143.00|2.92|4966.00|
|Rescate H1+H3+H4|67|59.70|5643.00|-143.00|2.94|4922.50|
|Rescate H2+H3+H4|67|59.70|4845.00|-112.00|3.74|4140.50|
|Rescate H1+H2+H3+H4|68|60.29|5147.00|-112.00|3.71|4431.50|

## 2016–18 · [QC 41990399 / 17e8735abb082ee622ee0b365d5855a1](https://www.quantconnect.com/project/41990399/17e8735abb082ee622ee0b365d5855a1)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|núcleo|14|50.00|8.00|-87.00|1.60|-121.50|
|H1|14|50.00|8.00|-87.00|1.60|-121.50|
|H2|14|50.00|8.00|-87.00|1.60|-121.50|
|H1+H2|13|53.85|48.00|-87.00|1.41|-77.00|
|H3|13|53.85|38.00|-87.00|1.31|-74.00|
|H1+H3|12|58.33|78.00|-87.00|1.12|-29.50|
|H2+H3|13|53.85|48.00|-87.00|1.41|-77.00|
|H1+H2+H3|13|53.85|48.00|-87.00|1.41|-77.00|
|H4|13|53.85|38.00|-87.00|1.31|-74.00|
|H1+H4|13|53.85|38.00|-87.00|1.31|-74.00|
|H2+H4|13|53.85|38.00|-87.00|1.31|-74.00|
|H1+H2+H4|13|53.85|38.00|-87.00|1.31|-74.00|
|H3+H4|13|53.85|38.00|-87.00|1.31|-74.00|
|H1+H3+H4|11|54.55|73.00|-87.00|1.12|-26.50|
|H2+H3+H4|12|58.33|78.00|-87.00|1.12|-29.50|
|H1+H2+H3+H4|12|58.33|78.00|-87.00|1.12|-29.50|
|V27 H1|14|50.00|8.00|-87.00|1.60|-121.50|
|V27 H1+H2|15|53.33|34.00|-87.00|1.60|-107.00|
|retardo inverso|14|50.00|8.00|-87.00|1.60|-121.50|
|H3 plazo|13|53.85|38.00|-87.00|1.31|-74.00|
|H3 plazo OI|14|50.00|8.00|-87.00|1.60|-121.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Rescate núcleo|15|53.33|34.00|-87.00|1.60|-107.00|
|Rescate H1|15|53.33|34.00|-87.00|1.60|-107.00|
|Rescate H2|15|53.33|34.00|-87.00|1.60|-107.00|
|Rescate H1+H2|14|57.14|74.00|-87.00|1.41|-62.50|
|Rescate H3|14|57.14|64.00|-87.00|1.31|-59.50|
|Rescate H1+H3|12|58.33|78.00|-87.00|1.12|-29.50|
|Rescate H2+H3|14|57.14|74.00|-87.00|1.41|-62.50|
|Rescate H1+H2+H3|14|57.14|74.00|-87.00|1.41|-62.50|
|Rescate H4|14|57.14|64.00|-87.00|1.31|-59.50|
|Rescate H1+H4|14|57.14|64.00|-87.00|1.31|-59.50|
|Rescate H2+H4|14|57.14|64.00|-87.00|1.31|-59.50|
|Rescate H1+H2+H4|14|57.14|64.00|-87.00|1.31|-59.50|
|Rescate H3+H4|13|53.85|38.00|-87.00|1.31|-74.00|
|Rescate H1+H3+H4|11|54.55|73.00|-87.00|1.12|-26.50|
|Rescate H2+H3+H4|13|61.54|104.00|-87.00|1.12|-15.00|
|Rescate H1+H2+H3+H4|12|58.33|78.00|-87.00|1.12|-29.50|

## 2019–21 · [QC 41990108 / 31672ac709923669aa1a057c3548ebc9](https://www.quantconnect.com/project/41990108/31672ac709923669aa1a057c3548ebc9)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|núcleo|3|33.33|-157.00|-143.00|1.86|-183.00|
|H1|3|33.33|-157.00|-143.00|1.86|-183.00|
|H2|3|33.33|-157.00|-143.00|1.86|-183.00|
|H1+H2|3|33.33|-157.00|-143.00|1.86|-183.00|
|H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|H1+H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|H2+H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|H1+H2+H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|H1+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|H2+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|H1+H2+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|H3+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|H1+H3+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|H2+H3+H4|2|50.00|-14.00|-44.00|0.44|-30.00|
|H1+H2+H3+H4|2|50.00|-14.00|-44.00|0.44|-30.00|
|V27 H1|8|25.00|-510.00|-172.00|5.38|-665.00|
|V27 H1+H2|8|25.00|-510.00|-172.00|5.38|-665.00|
|retardo inverso|3|33.33|-157.00|-143.00|1.86|-183.00|
|H3 plazo|3|33.33|-157.00|-143.00|1.86|-183.00|
|H3 plazo OI|3|33.33|-157.00|-143.00|1.86|-183.00|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Rescate núcleo|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H1|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H2|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H1+H2|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H1+H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H2+H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H1+H2+H3|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H1+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H2+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H1+H2+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H3+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H1+H3+H4|3|33.33|-157.00|-143.00|1.86|-183.00|
|Rescate H2+H3+H4|2|50.00|-14.00|-44.00|0.44|-30.00|
|Rescate H1+H2+H3+H4|2|50.00|-14.00|-44.00|0.44|-30.00|

## 2022–28 dic 2026 · [QC 41989646 / ad24755915c9140804b366acbafddc0b](https://www.quantconnect.com/project/41989646/ad24755915c9140804b366acbafddc0b)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|núcleo|53|60.38|5696.00|-112.00|2.94|5099.00|
|H1|53|60.38|5696.00|-112.00|2.94|5099.00|
|H2|53|58.49|4979.00|-112.00|3.74|4399.50|
|H1+H2|53|58.49|4979.00|-112.00|3.74|4399.50|
|H3|54|61.11|5699.00|-112.00|3.50|5098.00|
|H1+H3|52|61.54|5710.00|-112.00|2.94|5120.50|
|H2+H3|52|59.62|4993.00|-112.00|3.74|4421.00|
|H1+H2+H3|52|59.62|4993.00|-112.00|3.74|4421.00|
|H4|53|60.38|5696.00|-112.00|2.94|5099.00|
|H1+H4|53|60.38|5696.00|-112.00|2.94|5099.00|
|H2+H4|52|57.69|4724.00|-112.00|3.74|4152.50|
|H1+H2+H4|53|58.49|4979.00|-112.00|3.74|4399.50|
|H3+H4|53|62.26|5808.00|-112.00|2.92|5211.50|
|H1+H3+H4|52|61.54|5710.00|-112.00|2.94|5120.50|
|H2+H3+H4|51|58.82|4738.00|-112.00|3.74|4174.00|
|H1+H2+H3+H4|53|60.38|5066.00|-112.00|3.71|4479.50|
|V27 H1|59|57.63|5824.00|-112.00|3.50|5187.00|
|V27 H1+H2|60|58.33|5841.00|-112.00|3.50|5198.50|
|retardo inverso|50|60.00|5757.00|-112.00|2.63|5181.50|
|H3 plazo|54|61.11|5699.00|-112.00|3.50|5098.00|
|H3 plazo OI|54|61.11|5699.00|-112.00|3.50|5098.00|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Rescate núcleo|54|61.11|5713.00|-112.00|2.94|5110.50|
|Rescate H1|54|61.11|5713.00|-112.00|2.94|5110.50|
|Rescate H2|54|59.26|4996.00|-112.00|3.74|4411.00|
|Rescate H1+H2|54|59.26|4996.00|-112.00|3.74|4411.00|
|Rescate H3|55|61.82|5716.00|-112.00|3.50|5109.50|
|Rescate H1+H3|53|62.26|5727.00|-112.00|2.94|5132.00|
|Rescate H2+H3|53|60.38|5010.00|-112.00|3.74|4432.50|
|Rescate H1+H2+H3|53|60.38|5010.00|-112.00|3.74|4432.50|
|Rescate H4|54|61.11|5713.00|-112.00|2.94|5110.50|
|Rescate H1+H4|54|61.11|5713.00|-112.00|2.94|5110.50|
|Rescate H2+H4|53|58.49|4741.00|-112.00|3.74|4164.00|
|Rescate H1+H2+H4|54|59.26|4996.00|-112.00|3.74|4411.00|
|Rescate H3+H4|54|62.96|5825.00|-112.00|2.92|5223.00|
|Rescate H1+H3+H4|53|62.26|5727.00|-112.00|2.94|5132.00|
|Rescate H2+H3+H4|52|59.62|4755.00|-112.00|3.74|4185.50|
|Rescate H1+H2+H3+H4|54|61.11|5083.00|-112.00|3.71|4491.00|
