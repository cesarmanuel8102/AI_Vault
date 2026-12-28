# Matrix · ¿aprende a elegir en instrumentos distintos?

**No hay evidencia de mejora generalizable.** Las cuatro variantes pierden frente a la Matrix actual y frente al efectivo. El resultado más cercano a equilibrio fue excluir el símbolo evaluado del entrenamiento. La cartera perdió 214 USD, el error de predicción subió y las operaciones añadidas perdieron en cada año.

## Resultado nativo de QuantConnect LEAN

Cada cuenta empieza con 10.000 USD. Importes acumulados en USD entre el 2 de enero de 2024 y el 24 de diciembre de 2026. Un contrato de opción 0DTE y una entrada como máximo por día. Las alternativas conservan las 55 operaciones originales. Los enlaces abren cada corrida en QC.

| Cartera | Operaciones | Añade | Neto vs efectivo | Cambio vs AMP | Peor cierre | Neto en estrés |
|---|---:|---:|---:|---:|---:|---:|
| Efectivo al 0 % | 0 | 0 | 0 | −470 | — | 0 |
| [Matrix AMP](https://www.quantconnect.com/project/41809114/5b1c8ad918d84b4b3bf42e4b1baa9d24) | 55 | 0 | +470 | 0 | −194 | +205 |
| [1. Probabilidad y magnitud EV](https://www.quantconnect.com/project/41815999/8a161930d8a634cddc0eac6a58d482dc) | 152 | 97 | −1.010 | −1.480 | −283 | −1.960 |
| [2. Escenario ESC](https://www.quantconnect.com/project/41816385/f9b1f866cd21027c00091e9c8dc85676) | 166 | 111 | −389 | −859 | −283 | −1.441,50 |
| [3. Veto de cola COL](https://www.quantconnect.com/project/41816793/c7ccf5c990b7afec0163ac455151beae) | 141 | 86 | −1.256 | −1.726 | −283 | −2.100,50 |
| [4. Símbolo excluido EXT](https://www.quantconnect.com/project/41817189/26c0461e3c2c40425b8651d32f4045a8) | 144 | 89 | −214 | −684 | −283 | −1.109 |

Se conciliaron 1.206 órdenes de las cuatro corridas, dos por operación, con las comisiones, los saldos nativos y las posiciones cerradas. Se cotejaron los 55 contratos comunes con sus precios y horarios. Cero órdenes inválidas y cero remanentes. Compra al ask y venta al bid de barras de minuto con tamaño, volumen y límite de prima, más 1 USD por extremo. El estrés añade otro dólar y media horquilla por ejecución sobre las mismas operaciones. No se ha simulado la cola del libro ni verificado una tarifa personal. El escenario de estrés es un recálculo. La peor operación común a las cuatro variantes fue el put ATM de TSLA con strike 427,50 el 26/05/2026 de 10:32 a 11:32 ET. Los cuatro filtros admitieron esa pérdida.

## Qué explica la diferencia

| Solo altas | Punto medio | Horquillas | Comisiones | Neto | 2024 | 2025 | 2026 parcial |
|---|---:|---:|---:|---:|---:|---:|---:|
| EV | −795 | 491 | 194 | −1.480 | −191 | −158 | −1.131 |
| ESC | −71,50 | 565,50 | 222 | −859 | +350 | +13 | −1.222 |
| COL | −1.146,50 | 407,50 | 172 | −1.726 | −32 | −358 | −1.336 |
| EXT | −54 | 452 | 178 | −684 | −253 | −345 | −86 |

El punto medio ya era negativo en las cuatro extensiones. En EXT el cruce y las comisiones consumieron otros 630 USD. La selección por escenario recuperó 621 USD frente a EV. El veto posterior retiró 32 operaciones de ESC que juntas ganaban 792 USD, incluidas 18 ganadoras y una de +673 USD en TSLA el 22/11/2024. Entraron siete alternativas que perdieron 75 USD. El resultado empeoró 867 USD respecto a ESC.

## Predicción en las mismas candidatas

De 2.217 registros activo-día, 706 cumplen el primer filtro y 582 se revalidan. Al exigir historial previo para todas las variantes quedan **536 casos en 222 sesiones y 15 símbolos**, con 182 sesiones en que se pudieron comparar pares. Los 46 sin historia común se excluyen solo del diagnóstico emparejado. Cada cuenta usa toda su historia disponible. El signo mide si la estimación neta en USD y el resultado coinciden en ser positivos o no positivos. El orden mide qué fracción de pares de la misma fecha quedó bien clasificada, promediando primero por sesión. No es la tasa de acierto de una cartera.

| Estimador | Error absoluto USD | Signo | Orden entre pares |
|---|---:|---:|---:|
| AMP | 78,37 | 62,13 % | 58,05 % |
| Pronosticar cero siempre | 81,84 | 62,31 % | 50,00 % |
| EV | 80,13 | 57,09 % | 48,12 % |
| ESC y COL | 81,55 | 56,72 % | 50,86 % |
| EXT | 83,05 | 55,22 % | 43,95 % |

AMP pronosticó positivo solo tres veces en esos 536 casos, con 202 ganadoras observadas. Su acierto de signo es compatible con la abundancia de pérdidas. La clasificación relativa es más informativa, aunque la [prueba anterior de comprar el mejor clasificado](../../12_rechazos/resultado/INFORME.md) perdió dinero. ESC y COL comparten pronóstico. COL veta una pérdida prevista de al menos media prima si su probabilidad supera la frecuencia del entrenamiento. El 29,71 % de sus 276 alertas fueron pérdidas de esa magnitud, frente al 29,10 % en el conjunto. La puntuación Brier de cola empeoró de 0,2066 con frecuencia previa a 0,2156 con modelo. Menor Brier es mejor.

## Generalización

- **Excluir el ticker** dejó 79 entradas nuevas sobre acciones por −643 USD y 10 sobre ETF por −41 USD. De las 89, 47 fueron TSLA y las 10 de ETF fueron TLT. Las ATM perdieron 584 USD y las seis ITM 100 USD. La exclusión se aplica a todas las etiquetas, normalización y tasas del selector adicional. Las 55 compras heredadas, la construcción del universo y la historia de precios del activo se mantienen. Por tanto, se mide transferencia del selector adicional, no de todo el sistema.
- **Excluir la clase completa**, solo predicción en sombra, deja 327 resultados evaluables. De ETF a acciones, 286 casos, el error baja de 84,29 a 83,33 USD y el signo empata en 60,14 %. De acciones a ETF, 41 casos, el error aumenta de 28,93 a 35,35 USD y el signo cae de 65,85 % a 53,66 %. No hay pares ETF dentro de un mismo día en esa muestra. En conjunto el signo pasa de 60,86 % a 59,33 %. No se puede atribuir a esta comprobación un P&L ejecutado. Tampoco se probó aquí transferencia a futuros, cripto o vencimientos más largos.

Los intervalos descriptivos del 95 % por 10.000 remuestreos emparejados de los 36 meses para EXT frente a AMP muestran 4,68 USD más de error absoluto [0,31 a 9,50], una caída de 6,90 puntos de signo [−13,59 a −1,42] y 14,10 puntos de orden [−21,87 a −6,99]. La diferencia económica presenta mucha dispersión [−4.076 a +3.012 USD]. La referencia AMP también tiene un intervalo frente al efectivo que cruza cero [−1.403 a +2.367 USD] y conserva solo +55 USD sin su mejor operación. Son fechas ya exploradas y no se corrige por todas las selecciones anteriores. No se alcanza el criterio económico del protocolo. Ninguna variante se promueve.

## Evidencia para auditoría

[Protocolo](../PROTOCOLO.md) · [Corridas](corridas.csv) · [Cartera](cartera.csv) · [Economía](economia.csv) · [Diagnóstico](diagnostico.csv) · [Intervalos](intervalos.csv) · [Predicciones](comparables.csv). En diagnóstico, A indica acción y F indica ETF. Los prefijos comun, todo y transferencia distinguen denominadores. Los recuentos de entrenamiento se comprobaron por trimestre y símbolo. El indicador observado de pérdida de media prima se guardó en las trazas desde ESC y se cotejó entre ESC, COL y EXT para los mismos desenlaces. EV comparte las etiquetas por activo, fecha y tipo. No se alteraron las reglas de entrada, aprendizaje o salida durante el lote. Se corrigió la lectura del año como entero en la tabla de atribución y se contrastaron las sumas anuales contra los cierres.

Para revisar la publicación, desde codex_20261228 ejecutar python verificar_publicacion.py y luego python 13_transferencia/replicar.py con pandas y NumPy. El segundo script verifica métricas, elegibilidad, selección y conteos desde las tablas derivadas. No reproduce los datos de mercado ni entrena de nuevo los modelos. Para ejecutar en LEAN se requiere el algoritmo de cada brazo con los cinco módulos de señales y mf_signals_model.py. El protocolo local tiene SHA-256 1ee466e7a0c4cd7135689eb78957d2c93c1d6d9673f764ba501da9e58fbebf81.
