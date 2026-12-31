# Matrix Specialist V28 para NVDA · 30 diciembre 2026

**No promover V28.** El modelo completo produce 4.856 USD frente a 5.322 de V27 H1 y 5.365 de V27 H1+H2. Las 81 compras de V27 H1 se repiten por contrato y minuto en las 16 políticas, incluidas las 16 réplicas de intervención única. La otra referencia añade dos operaciones por 43 USD. V27 se conserva sin cambios.

[Protocolo con comité previo](../PROTOCOLO.md) · [Revisión técnica](../REVISION.md) · [Fallo del juez](../FALLO.md) · [Resumen](resumen.csv) · [Carteras](carteras.csv) · [Predicción conjunta](predictivo.csv) · [Error por régimen](error.csv) · [Error pareado](pareado.csv) · [Contrastes por periodo](pares.csv) · [Contrastes agregados](contrastes.csv) · [Marginales](marginales.csv)

## Prueba

La referencia de entrada es V27 H1. Su regla de liquidación es la de V26. El modelo puente usa las variables de deterioro originales y aprende una etiqueta distinta. Compara vender al primer bid desde el minuto siguiente con dejar pasar el aviso y retomar la política V26 vigente entonces. Entre +11 y +58 puede revisar en cada deterioro. El control de intervención única vuelve a V26 tras la primera discrepancia. La decisión usa únicamente variables disponibles en ese minuto. Los precios posteriores entran en las etiquetas históricas y en la liquidación. Se estimó cada trimestre con hasta ocho trimestres anteriores. Para cada variante la falta de soporte devuelve la decisión heredada, o el modelo conjunto si falta un especialista. H1 y H4 se evaluaron antes de los demás factores dentro de las mismas ventanas en QC.

## Atribución

- H1. Diferencia entre prima media y valoración con IV de cinco minutos antes, corregida por reloj, por pata. Reprecio con tipos y dividendos cero. Incluye posibles variaciones de IV, asincronía y horquilla. Aislada pierde 365 USD ante el puente. Sus 14 mejoras suman 274 y sus 13 deterioros cuestan 639. El precio medio se usa como característica y la liquidación se calcula al bid.
- H4. Modelo multinomial de signo y magnitudes condicionales. Aislada reduce el error de 80,15 a 80,03 USD, pero pierde 366 frente al puente. Seis mejoras suman 97 y once empeoramientos cuestan 463. Las mismas 43 ganadoras que el puente dejan menos dinero en total. H1+H4 pierde 439 frente a V27 H1.
- H2. Retroceso, edad del máximo y recuperación desde el mínimo posterior al máximo. Pierde 285 frente al puente. Marginal positivo en cuatro de ocho comparaciones.
- H3. Especialización por expansión o contracción de volatilidad intradía al origen. Aporta 127 frente al puente, con diferencias de +60, +16 y +51. Frente a V27 H1 aporta +45, +56 y −83. Solo 18 USD en total. En la primera ventana una sola operación explica los 45 USD. La ventaja bajo estrés frente a V27 H1 es 19,50 USD en total y negativa en 2022–26. La comparación de una sola intervención H3 empata a V27 H1. No hay evidencia suficiente de superioridad.
- V28 completa. 39 resultados cambian frente a V27 H1. Mejora 21 por 595 y empeora 18 por 1.061. Se pierden seis ganadoras y se recupera una. Frente a intervenir una vez, solo cinco resultados cambian, cuatro mejoras por 20 y una pérdida relativa de 7. La repetición del análisis no explica el déficit observado.

## Capacidad predictiva

Error absoluto de la ventaja de mantener frente a vender en USD. En las posiciones admitidas hay 1.481 estados de deterioro hasta la salida heredada, incluyendo su disparador. De ellos 1.285 son evaluables por todos los modelos en 70 operaciones, con peso unitario por operación. No son 1.285 operaciones independientes. H3 usó un especialista en 1.062 de esos estados. Error del puente 80,15, H1 81,08, H4 80,03, H1+H4 80,57, H2 80,82, H3 82,38, completa 82,34. El error no cubre estados posteriores a la salida heredada. El acierto de las tablas mide compras con beneficio neto positivo.

## Evidencia y límites

4.777 ventanas amplias, una rechazada sin resolución, 148 admitidas. El contraste económico primario es la máscara 15 frente a 16, 17 y 0. En pares.csv, lower es el límite inferior del diferencial estresado con banda simultánea sobre 56 contrastes mediante 30.000 remuestreos de meses por tramo. drop retira la jornada más favorable al diferencial estresado. En contrastes.csv ambos campos muestran el mínimo entre tramos. Frente a V27 H1 los límites son −79, −513 y −1.637 USD. No se corrige por haber reutilizado la historia entre versiones. H3 destaca tras conocer los resultados y permanece exploratoria.

Carteras simuladas dentro de LEAN sin órdenes nativas de QC ni ejecuciones de broker. Una unidad por pata, entrada al ask siguiente y salida al siguiente bid válido o desde +60. Un dólar por pata y sentido. Estrés duplica comisiones y descuenta media horquilla adicional en cada extremo. No se ha demostrado ejecución simultánea de patas ni liquidez intraminuto. Tres tramos con 10.000 USD iniciales cada uno. Los dólares se suman sin componer. DD es la peor caída de saldos cerrados dentro de un tramo. Efectivo al 0 %.

44 pruebas locales. La lectura verifica hashes, IDs, terminación y coincidencia por periodo de compras, ganadoras, neto, estrés, pérdida extrema, DD, prima, retrasos y cierres anticipados con V27. Para reproducir desde los agregados, ejecutar python -B analizar.py con HIST, ANT y DYN por separado, después python -B agregar.py y python -B informe.py. No relanzar lote.py para consultar. Máscaras binarias 1, 2, 4 y 8 para H1 a H4. Los modelos con prefijo Una intervienen una vez.

## Total y enlaces a cada backtest

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|puente|81|53.09|5213.00|-172.00|4.99|4277.50|
|H1|81|48.15|4848.00|-256.00|4.68|3899.50|
|H2|81|48.15|4928.00|-172.00|5.74|3993.50|
|H1+H2|81|46.91|4906.00|-256.00|4.64|3957.00|
|H3|81|53.09|5340.00|-172.00|4.83|4420.00|
|H1+H3|81|51.85|5189.00|-256.00|5.06|4237.50|
|H2+H3|81|46.91|5039.00|-172.00|4.95|4110.00|
|H1+H2+H3|81|46.91|5095.00|-150.00|4.65|4139.50|
|H4|81|53.09|4847.00|-172.00|4.87|3904.50|
|H1+H4|81|50.62|4883.00|-256.00|5.45|3949.00|
|H2+H4|81|50.62|5129.00|-172.00|6.04|4180.00|
|H1+H2+H4|81|48.15|4916.00|-172.00|3.62|3972.50|
|H3+H4|81|53.09|5152.00|-172.00|4.83|4230.50|
|H1+H3+H4|81|51.85|4808.00|-256.00|8.05|3884.00|
|H2+H3+H4|81|48.15|5032.00|-172.00|6.07|4105.50|
|H1+H2+H3+H4|81|46.91|4856.00|-256.00|5.15|3913.50|
|V27 H1|81|53.09|5322.00|-172.00|5.38|4400.50|
|V27 H1+H2|83|54.22|5365.00|-172.00|5.38|4426.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Una puente|81|53.09|5287.00|-172.00|4.99|4349.00|
|Una H1|81|49.38|4902.00|-256.00|4.68|3952.50|
|Una H2|81|49.38|5031.00|-172.00|5.74|4094.00|
|Una H1+H2|81|48.15|4932.00|-256.00|4.64|3982.00|
|Una H3|81|53.09|5322.00|-172.00|4.82|4397.00|
|Una H1+H3|81|51.85|5189.00|-256.00|5.05|4240.00|
|Una H2+H3|81|46.91|5024.00|-172.00|4.94|4095.00|
|Una H1+H2+H3|81|46.91|5073.00|-150.00|4.70|4117.50|
|Una H4|81|53.09|5108.00|-172.00|4.87|4174.50|
|Una H1+H4|81|50.62|4952.00|-256.00|5.45|4020.00|
|Una H2+H4|81|50.62|5324.00|-172.00|6.04|4380.50|
|Una H1+H2+H4|81|48.15|4977.00|-172.00|3.62|4036.50|
|Una H3+H4|81|53.09|5213.00|-172.00|4.82|4283.50|
|Una H1+H3+H4|81|51.85|4813.00|-256.00|8.05|3892.50|
|Una H2+H3+H4|81|48.15|5045.00|-172.00|6.06|4114.50|
|Una H1+H2+H3+H4|81|46.91|4843.00|-256.00|5.15|3901.50|

## 2016–18 · [QC 41972692 / 26c236c222db2a1a05d6d6a1a2b4fbaf](https://www.quantconnect.com/project/41972692/26c236c222db2a1a05d6d6a1a2b4fbaf)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|puente|14|50.00|-7.00|-87.00|1.75|-139.00|
|H1|14|50.00|-2.00|-87.00|1.70|-130.50|
|H2|14|50.00|-2.00|-87.00|1.70|-134.00|
|H1+H2|14|50.00|14.00|-87.00|1.54|-115.50|
|H3|14|57.14|53.00|-87.00|1.16|-76.50|
|H1+H3|14|64.29|88.00|-87.00|0.86|-40.50|
|H2+H3|14|50.00|13.00|-87.00|1.55|-116.50|
|H1+H2+H3|14|57.14|49.00|-87.00|1.20|-80.50|
|H4|14|50.00|-7.00|-87.00|1.75|-138.00|
|H1+H4|14|50.00|-7.00|-87.00|1.75|-138.00|
|H2+H4|14|50.00|15.00|-87.00|1.56|-117.00|
|H1+H2+H4|14|50.00|15.00|-87.00|1.56|-117.00|
|H3+H4|14|50.00|-7.00|-87.00|1.75|-138.00|
|H1+H3+H4|14|57.14|43.00|-87.00|1.26|-85.50|
|H2+H3+H4|14|50.00|30.00|-87.00|1.42|-99.50|
|H1+H2+H3+H4|14|57.14|55.00|-87.00|1.17|-74.50|
|V27 H1|14|50.00|8.00|-87.00|1.60|-121.50|
|V27 H1+H2|15|53.33|34.00|-87.00|1.60|-107.00|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Una puente|14|50.00|-7.00|-87.00|1.75|-139.00|
|Una H1|14|50.00|-2.00|-87.00|1.70|-130.50|
|Una H2|14|50.00|-2.00|-87.00|1.70|-134.00|
|Una H1+H2|14|50.00|14.00|-87.00|1.54|-115.50|
|Una H3|14|57.14|53.00|-87.00|1.16|-76.50|
|Una H1+H3|14|64.29|88.00|-87.00|0.86|-40.50|
|Una H2+H3|14|50.00|13.00|-87.00|1.55|-116.50|
|Una H1+H2+H3|14|57.14|49.00|-87.00|1.20|-80.50|
|Una H4|14|50.00|-7.00|-87.00|1.75|-138.00|
|Una H1+H4|14|50.00|-7.00|-87.00|1.75|-138.00|
|Una H2+H4|14|50.00|15.00|-87.00|1.56|-117.00|
|Una H1+H2+H4|14|50.00|15.00|-87.00|1.56|-117.00|
|Una H3+H4|14|50.00|-7.00|-87.00|1.75|-138.00|
|Una H1+H3+H4|14|57.14|43.00|-87.00|1.26|-85.50|
|Una H2+H3+H4|14|50.00|30.00|-87.00|1.42|-99.50|
|Una H1+H2+H3+H4|14|57.14|55.00|-87.00|1.17|-74.50|

## 2019–21 · [QC 41972457 / 87cc31c68ff2bd5494e8bf7931dfca63](https://www.quantconnect.com/project/41972457/87cc31c68ff2bd5494e8bf7931dfca63)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|puente|8|25.00|-470.00|-172.00|4.99|-632.50|
|H1|8|25.00|-439.00|-256.00|4.68|-626.50|
|H2|8|25.00|-546.00|-172.00|5.74|-703.50|
|H1+H2|8|25.00|-435.00|-256.00|4.64|-623.50|
|H3|8|25.00|-454.00|-172.00|4.83|-617.00|
|H1+H3|8|25.00|-478.00|-256.00|5.06|-665.00|
|H2+H3|8|25.00|-466.00|-172.00|4.95|-628.50|
|H1+H2+H3|8|25.00|-333.00|-150.00|3.62|-515.00|
|H4|8|25.00|-458.00|-172.00|4.87|-621.00|
|H1+H4|8|25.00|-517.00|-256.00|5.45|-680.00|
|H2+H4|8|25.00|-576.00|-172.00|6.04|-738.50|
|H1+H2+H4|8|25.00|-333.00|-172.00|3.62|-501.00|
|H3+H4|8|25.00|-454.00|-172.00|4.83|-617.00|
|H1+H3+H4|8|25.00|-777.00|-256.00|8.05|-934.00|
|H2+H3+H4|8|25.00|-579.00|-172.00|6.07|-736.50|
|H1+H2+H3+H4|8|25.00|-487.00|-256.00|5.15|-658.00|
|V27 H1|8|25.00|-510.00|-172.00|5.38|-665.00|
|V27 H1+H2|8|25.00|-510.00|-172.00|5.38|-665.00|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Una puente|8|25.00|-470.00|-172.00|4.99|-632.50|
|Una H1|8|25.00|-439.00|-256.00|4.68|-626.50|
|Una H2|8|25.00|-546.00|-172.00|5.74|-703.50|
|Una H1+H2|8|25.00|-435.00|-256.00|4.64|-623.50|
|Una H3|8|25.00|-453.00|-172.00|4.82|-616.00|
|Una H1+H3|8|25.00|-477.00|-256.00|5.05|-664.00|
|Una H2+H3|8|25.00|-465.00|-172.00|4.94|-627.50|
|Una H1+H2+H3|8|25.00|-333.00|-150.00|3.62|-515.00|
|Una H4|8|25.00|-458.00|-172.00|4.87|-621.00|
|Una H1+H4|8|25.00|-517.00|-256.00|5.45|-680.00|
|Una H2+H4|8|25.00|-576.00|-172.00|6.04|-738.50|
|Una H1+H2+H4|8|25.00|-333.00|-172.00|3.62|-501.00|
|Una H3+H4|8|25.00|-453.00|-172.00|4.82|-616.00|
|Una H1+H3+H4|8|25.00|-777.00|-256.00|8.05|-934.00|
|Una H2+H3+H4|8|25.00|-578.00|-172.00|6.06|-735.50|
|Una H1+H2+H3+H4|8|25.00|-487.00|-256.00|5.15|-658.00|

## 2022–28 dic 2026 · [QC 41971971 / 7eec204656a94074083977209454f4a5](https://www.quantconnect.com/project/41971971/7eec204656a94074083977209454f4a5)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|puente|59|57.63|5690.00|-154.00|3.11|5049.00|
|H1|59|50.85|5289.00|-154.00|3.26|4656.50|
|H2|59|50.85|5476.00|-154.00|3.03|4831.00|
|H1+H2|59|49.15|5327.00|-154.00|2.88|4696.00|
|H3|59|55.93|5741.00|-113.00|2.84|5113.50|
|H1+H3|59|52.54|5579.00|-113.00|3.56|4943.00|
|H2+H3|59|49.15|5492.00|-108.00|4.12|4855.00|
|H1+H2+H3|59|47.46|5379.00|-108.00|4.65|4735.00|
|H4|59|57.63|5312.00|-159.00|3.55|4663.50|
|H1+H4|59|54.24|5407.00|-159.00|3.79|4767.00|
|H2+H4|59|54.24|5690.00|-135.00|3.90|5035.50|
|H1+H2+H4|59|50.85|5234.00|-159.00|3.29|4590.50|
|H3+H4|59|57.63|5613.00|-135.00|3.34|4985.50|
|H1+H3+H4|59|54.24|5542.00|-113.00|3.63|4903.50|
|H2+H3+H4|59|50.85|5581.00|-109.00|4.32|4941.50|
|H1+H2+H3+H4|59|47.46|5288.00|-104.00|4.19|4646.00|
|V27 H1|59|57.63|5824.00|-112.00|3.50|5187.00|
|V27 H1+H2|60|58.33|5841.00|-112.00|3.50|5198.50|
|efectivo|0|—|0.00|0.00|0.00|0.00|
|Una puente|59|57.63|5764.00|-112.00|3.11|5120.50|
|Una H1|59|52.54|5343.00|-109.00|3.30|4709.50|
|Una H2|59|52.54|5579.00|-108.00|3.01|4931.50|
|Una H1+H2|59|50.85|5353.00|-108.00|2.91|4721.00|
|Una H3|59|55.93|5722.00|-112.00|2.80|5089.50|
|Una H1+H3|59|52.54|5578.00|-112.00|3.52|4944.50|
|Una H2+H3|59|49.15|5476.00|-108.00|4.12|4839.00|
|Una H1+H2+H3|59|47.46|5357.00|-108.00|4.70|4713.00|
|Una H4|59|57.63|5573.00|-113.00|3.51|4933.50|
|Una H1+H4|59|54.24|5476.00|-113.00|3.71|4838.00|
|Una H2+H4|59|54.24|5885.00|-108.00|3.83|5236.00|
|Una H1+H2+H4|59|50.85|5295.00|-108.00|3.28|4654.50|
|Una H3+H4|59|57.63|5673.00|-113.00|3.22|5037.50|
|Una H1+H3+H4|59|54.24|5547.00|-113.00|3.55|4912.00|
|Una H2+H3+H4|59|50.85|5593.00|-109.00|4.32|4949.50|
|Una H1+H2+H3+H4|59|47.46|5275.00|-104.00|4.23|4634.00|
