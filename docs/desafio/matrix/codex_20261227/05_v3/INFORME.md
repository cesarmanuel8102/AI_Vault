# Matrix V3 · exposición frente a predicción

V3 **no supera** los criterios del protocolo. Aprobación económica False. Aprobación predictiva False. Trabajo histórico exploratorio. Las fechas y los resultados de las referencias ya se habían visto. Ninguna validación prospectiva ni uso de broker.

## Lectura del resultado

La pérdida baja de 3.145 a 12 USD. De los 3.133 USD recuperados frente a H123M, 2.658 proceden de limitar la prima y 475 de la selección posterior. El orden importa. Sin controlar la prima, R habría conservado AMZN del 21 de enero de 2022, con pérdida de 1.267 USD. La mejora incremental del filtro tras E fue de 671 USD en 2022 y −196 en 2023. Las 11 operaciones no alcanzan el mínimo de 12 y los costes estresados convierten el resultado en −93 USD.

Al ponderar los dos años por sus 7.208 observaciones de opciones, R empeoró frente a S en dirección (10,40 % más error), magnitud (21,06 %), pérdida extrema (8,65 %) y retorno (18,11 %). Las observaciones de una misma sesión no son independientes. La definición de pérdida extrema es relativa al precio de la prima y puede pasar por alto pérdidas muy grandes en dólares. Las 2.069 observaciones 0DTE registraron 582 pérdidas extremas y las 5.139 semanales solo seis. Son poblaciones distintas y sus primas no son equivalentes. Los 11 casos de diferencia entre candidatas y evaluables se concentran en semanales.

La salida anticipada aportó 107 USD en V3. IWM del 28 de enero de 2022 explica 116 y SPY del 24 de enero restó 9. Una única sesión sostiene el beneficio incremental de la salida. No se recomienda adoptar la puntuación por régimen con estos datos. El límite por prima merece estudio independiente como control de exposición.

## Cuenta principal · USD

|Método|Entradas|Δ N|Gana|2022|2023|Neto|Peor|Tensión|Sin mejor|
|---|---|---|---|---|---|---|---|---|---|
|H123|63|0|27|−3.160,00|15,00|−3.145,00|−1.352,00|−4.108,00|−3.298,00|
|E|54|-9|23|−581,00|94,00|−487,00|−135,00|−809,50|−640,00|
|cola|39|-24|15|−1.744,00|−488,00|−2.232,00|−1.267,00|−2.821,50|−2.343,00|
|retorno|16|-47|9|−1.558,00|−102,00|−1.660,00|−1.267,00|−2.126,50|−1.748,00|
|S|0|-63|0|0,00|0,00|0,00|—|0,00|0,00|
|G|4|-59|3|58,00|−15,00|43,00|−62,00|7,00|−15,00|
|R|14|-49|8|−1.511,00|−102,00|−1.613,00|−1.267,00|−2.065,00|−1.701,00|
|ES|0|-63|0|0,00|0,00|0,00|—|0,00|0,00|
|EG|4|-59|3|58,00|−15,00|43,00|−62,00|7,00|−15,00|
|V3|11|-52|7|90,00|−102,00|−12,00|−97,00|−93,00|−70,00|
|MOV|27|-36|12|−153,00|193,00|40,00|−85,00|−85,00|−107,00|
|H3|27|-36|13|−48,00|130,00|82,00|−85,00|−36,00|−29,00|
|V2|187|124|23|−1.056,62|−296,31|−1.352,93|−205,00|−1.810,51|−1.427,93|
|SIM|0|-63|0|0,00|0,00|0,00|—|0,00|0,00|
|CASH|0|-63|0|0,00|0,00|0,00|—|0,00|0,00|

[V3](https://www.quantconnect.com/project/41772393/848c4ac970751fa85812cb925205b502) es el backtest nativo principal. QC omitió diagnósticos del resumen. Se repitió con salida legible en [V3T](https://www.quantconnect.com/project/41775234/ea1749b3360b6fa26b1c4b6fc368b0db) sin tocar la lógica económica y con los mismos 22 fills. Solo se cuenta V3. [H123M](https://www.quantconnect.com/project/41769424/e4335fad2b534eddf515d7b629251e22) es la selección corregida de 63 contratos. Se verifican fecha, lado, ticker, vencimiento, strike y precio de entrada de las 63 decisiones, y los fills de V3 emparejados con sus originales. Las otras referencias nativas son [H3](https://www.quantconnect.com/project/41766205/161a1136dbc80bfea6a38c1e90fcdecb), [MOV](https://www.quantconnect.com/project/41761055/5f2ac92d399238494ea8c9b780f50778), [V2](https://www.quantconnect.com/project/41761215/acfdfba9e3dcee317f1585e094b1bbea) y [SIM](https://www.quantconnect.com/project/41761133/0cb0c9b9229c342d9289e2ba78925a55). El efectivo estático es cero. El resto son subconjuntos reconstruidos con fills de H123M, sin sustituciones. S usa dos variables, G todas las observadas sin interacciones y R añade escenario. Los filtros exigen retorno previsto positivo y probabilidad de pérdida de al menos media prima no superior a la frecuencia de entrenamiento del plazo. Las filas retorno y cola aíslan cada condición de R. E exige que la prima al decidir y al ejecutar esté dentro del máximo aprendido con los ETF del mismo tipo de vencimiento. ES, EG y V3 aplican E junto a S, G y R respectivamente.

## Atribución económica

- E excluye 9 entradas, entre ellas 4 ganadoras. Suma de los resultados retirados −2.658,00 USD.
- Sobre E, la puntuación R excluye 43 entradas, entre ellas 16 ganadoras. Mejora incremental de V3 frente a E de 475,00 USD. Intervalo de 95 % por meses emparejados [−507,00, 1.452,00] sobre 24 meses. La selección previa de hipótesis no está cubierta por este intervalo.
- La salida anticipada frente a 60 minutos en las mismas entradas V3 aporta 107,00 USD. La columna de 60 minutos usa bid de QC para vender, sin otra orden. El resultado de H123 a ese horizonte es −3.800,00 USD.
- Para V3 el P&L a precios medios es 69,00 USD, el cruce cuesta 59,00 y las comisiones 22,00. Tensión añade una comisión de 1 USD y media horquilla por extremo. Los precios de minuto con tamaño visible no acreditan profundidad ni ejecución real futura.

## Predicción de los candidatos a horizonte fijo

|Grupo|Modelo|N|Brier dirección|ECM magnitud|Brier cola|ECM retorno|Cola prevista|Cola observada|
|---|---|---|---|---|---|---|---|---|
|2022|S|3530|0,249954|0,041982|0,052506|0,093336|nan|0,073371|
|2022|G|3530|0,259700|0,043432|0,054191|0,098143|nan|0,073371|
|2022|R|3530|0,300163|0,062904|0,062604|0,133214|0,105712|0,073371|
|2023|S|3678|0,249099|0,047986|0,060674|0,130617|nan|0,089451|
|2023|G|3678|0,248692|0,046666|0,060461|0,130179|nan|0,089451|
|2023|R|3678|0,251787|0,046494|0,060591|0,132226|0,094077|0,089451|
|0|S|1986|0,248187|0,039840|0,049413|0,130227|nan|0,066969|
|0|G|1986|0,248428|0,040873|0,048910|0,130307|nan|0,066969|
|0|R|1986|0,255256|0,040029|0,050572|0,147768|0,096225|0,066969|
|1|S|2289|0,249666|0,041299|0,060321|0,096410|nan|0,089996|
|1|G|2289|0,257300|0,042544|0,061137|0,098849|nan|0,089996|
|1|R|2289|0,284919|0,056200|0,064000|0,122102|0,090918|0,089996|
|2|S|1383|0,250572|0,056590|0,053095|0,114442|nan|0,073030|
|2|G|1383|0,259124|0,053490|0,054672|0,118808|nan|0,073030|
|2|R|1383|0,283991|0,056934|0,054324|0,124806|0,082217|0,073030|
|3|S|1550|0,250064|0,046947|0,063785|0,111162|nan|0,095484|
|3|G|1550|0,252080|0,046723|0,065149|0,113467|nan|0,095484|
|3|R|1550|0,279852|0,068502|0,078570|0,136134|0,133071|0,095484|
|D|S|2069|0,249488|0,042787|0,193758|0,327146|nan|0,281295|
|D|G|2069|0,252923|0,042282|0,194766|0,327937|nan|0,281295|
|D|R|2069|0,276523|0,054109|0,202583|0,351382|0,289424|0,281295|
|W|S|5139|0,249530|0,045955|0,001483|0,025885|nan|0,001168|
|W|G|5139|0,254550|0,046210|0,002082|0,028554|nan|0,001168|
|W|R|5139|0,275058|0,054700|0,004807|0,044671|0,023421|0,001168|

Menor error es mejor. Solo se registró la probabilidad media de pérdida extrema para R. Las filas por año, escenario y vencimiento representan cortes del mismo total de 7208 contratos con resultado y referencia. D indica vencimiento ese día y W entre 5 y 10 días. Los escenarios 0 y 1 corresponden a volatilidad SPY de 7 días no superior a 28 días. Los escenarios 2 y 3 tienen volatilidad corta superior. Los impares indican alineación de la señal con el retorno semanal de SPY. Magnitud es movimiento absoluto en unidades de volatilidad diaria previa. En variables.csv los porcentajes positivos indican reducción de error al incluir cada bloque. C corresponde a contrato, I a impulso, M a mercado y L a liquidez. Al retirar mercado las etiquetas del régimen siguen disponibles. No se incorporaron IV, griegas, noticias, préstamo o libro profundo. Volumen y precio ponderado se construyen con barras de un minuto.

## Integridad

501 sesiones, 8 ajustes trimestrales, 2069 opciones 0DTE y 5150 semanales candidatas. Entre todos los instrumentos y entrenamiento incluidos hubo 61 ausencias de punta al decidir, 16 ausencias o excesos de capital a la entrada, 8 salidas demoradas, 0 sin salida y 0 casos sin referencia completa. 22 órdenes nativas V3. Saldo final 9988 USD. Residuo de posiciones y órdenes 0. Hash de código 65566fde82a3ef64c3dae4de51c4c5af43120fb44fefbdbf0dc1e60b439a24c7. Protocolo 31dd8e0ec01d1b49ef2775261111def085a8c711131b0cebed80a50076dff450. El archivo decisiones.csv desglosa elecciones, precios y puntuaciones. La cartera es de una unidad, sin transferencias entre cuentas.

## Anexo independiente · señales multifamilia 2025 a 18 de diciembre de 2026

Relectura local de 563 episodios coincidentes con el estudio previo de [ORI](https://www.quantconnect.com/project/41727936/0f721c69c9b0023979be00a574c63706). Los modelos se reentrenan por trimestre con cierres anteriores desde 2024. Precios originales y simulación contable de 10.000 USD sin solapamiento. Se evalúa un subconjunto de variables porque faltan datos de la primera hora y de profundidad. Sin el límite de prima del ensayo principal. El modelo utiliza la cotización al entrar, de modo que el análisis es contrafactual. Las estructuras, periodos, precios y universo difieren de V3. No sumar las cuentas.

|Filtro|N|Gana|Punto medio|Coste de cruce|Comisión|Neto|Peor|
|---|---|---|---|---|---|---|---|
|todas|343|137|1.488,50|6.691,50|700,00|−5.903,00|−490,00|
|S|0|0|0,00|0,00|0,00|0,00|—|
|G|45|14|−353,00|643,00|90,00|−1.086,00|−183,00|
|R|54|16|−908,50|661,50|110,00|−1.680,00|−267,00|
|R_solo_cola|207|72|−1.492,00|3.272,00|428,00|−5.192,00|−490,00|
|R_solo_retorno|92|34|571,50|1.096,50|186,00|−711,00|−267,00|

S usa fricción y vencimiento. G usa 13 variables. R añade interacciones con los escenarios. R solo cola y R solo retorno aplican por separado las condiciones de R. El precio medio se reconstruye orden por orden. Los importes de ejecución y comisión se restan del resultado a precio medio. Los episodios que no caben en la cuenta o coinciden con una posición se saltan. La tensión sobre los mismos fills es una sensibilidad de costes sin volver a evaluar la solvencia. En 26 de los 563 episodios el cierre supera los 60 minutos. Ninguno pertenece a las 54 operaciones R.

|Muestra|Modelo|N|ECM retorno|Brier pérdida|Brier extrema|Prob. media extrema|Tasa extrema|
|---|---|---|---|---|---|---|---|
|total|S|563|0,050790|0,192831|0,069055|0,155217|0,186501|
|total|G|563|0,055202|0,204634|0,065163|0,169261|0,186501|
|total|R|563|0,085439|0,218035|0,104738|0,147465|0,186501|
|2025|S|151|0,022404|0,238948|0,006814|0,002979|0,006623|
|2025|G|151|0,025023|0,259002|0,007183|0,008233|0,006623|
|2025|R|151|0,026122|0,269710|0,006636|0,000967|0,006623|
|2026|S|412|0,061194|0,175929|0,091867|0,211014|0,252427|
|2026|G|412|0,066263|0,184708|0,086414|0,228279|0,252427|
|2026|R|412|0,107180|0,199096|0,140692|0,201158|0,252427|

De las 54 operaciones R, 16 fueron ganadoras y ninguna alcanzó la pérdida extrema. Aun así, la dirección del precio de la estructura ya generaba una pérdida agregada antes del cruce y de las comisiones. La selección R resta 594 USD frente a G. La señal sin filtro tenía 1.488,50 USD a punto medio, insuficientes para absorber 6.691,50 de ejecución y 700 de comisiones. La comparación de variables en auxiliar/variables.csv mantiene fijas las etiquetas de escenario y quita las interacciones de cada variable. Los valores positivos indican menor error al incluirla. No miden causalidad.
