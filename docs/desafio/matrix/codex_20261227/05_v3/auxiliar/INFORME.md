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
