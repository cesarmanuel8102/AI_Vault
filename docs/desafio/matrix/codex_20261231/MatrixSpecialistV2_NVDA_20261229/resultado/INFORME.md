# Matrix Specialist V2 · NVDA

[Backtest LEAN Y](https://www.quantconnect.com/project/41900923/2629d041553bfb0595d841b2457abe28) · [Protocolo previo](../PROTOCOLO.md) · [Debate y fallo previo](../COMITE.md) · [Fuentes](../FUENTES.md) · [Auditoría del comité](../REVISION.md)

**V2 mejora el saldo histórico. No acredita superioridad predictiva ni ganancias sostenidas frente al efectivo.** La combinación con mejor neto observado, H1+H2+H3 sin H4, es una candidata exploratoria seleccionada entre 16. En cinco años acumuló USD 3.248, con 77 operaciones, una pérdida máxima de USD 352 y 3,39 % de drawdown entre cierres. Con costes duplicados dejó USD 2.597,50. De los USD 7.738 de mejora frente al control, USD 6.667,50 corresponden a menores costes (86,17 %), y USD 1.070,50 a la diferencia de P&L al medio. Es una descomposición contable. Las operaciones difieren.

H1+H2+H3 tuvo 37 calls (+821) y 40 puts (+2.427). Sus tres mejores meses acumularon USD 2.479 y sin ellos quedarían USD 769. La combinación completa acumuló USD 2.762 en sus tres mejores meses y sin ellos quedarían USD 364,49. Restando esos mismos meses a los resultados con costes duplicados quedan respectivamente USD 250,50 y −957,30. Es una sensibilidad descriptiva, no un nuevo filtro. En ambas carteras 2025 fue negativo. Añadir H4 aumentó el número de operaciones en 141 y redujo el beneficio en USD 121,51. En la selección dinámica las verticales de débito eran elegibles, pero no se registró ninguna ejecución. Ni los escenarios de estrés negativos por encima del capital ni los netos a cinco años constituyen pronósticos. El estrés mantiene fija la cinta y no simula insolvencia.

El límite de interferencia entre carteras quedó verificado por los agregados. El máximo de minutos extra acumulados por cualquier configuración fue 29, inferior a los 58 necesarios para alcanzar la selección siguiente. No hubo bloqueos cruzados ni posiciones sin salida. La combinación completa tuvo una sola salida con 13 minutos de retraso. El número de ejemplos por ajuste siempre permitió entrenar los subconjuntos. Se conciliaron los 20 identificadores de presentación con fecha y hora disponibles. La completitud de noticias, versiones y tiempo de recepción real no se puede certificar. H2 solo mide el conjunto disponible. H3 no prueba causalidad y H4 recorta la distribución pronosticada en 4 %. El neto de H1+H2+H3 frente a efectivo tiene intervalo simultáneo de −2.255,80 a +8.751,80 USD.


## Pregunta principal

La combinación de las cuatro hipótesis produjo 218 cierres, USD 3,126.49 netos y una peor operación de USD -352.00. Su diferencia frente al control fue de USD 7,616.49. El efectivo sin remunerar tuvo cero operaciones, resultado y drawdown cero.

V1 carecía de operaciones. Para medir un diferencial económico se congeló una regla nueva para V1 y para los demás brazos sin H4. Se compra una call ATM si p(subida)>55 % o una put si es inferior al 45 %. Sin señal se conserva efectivo. El pronóstico V1 reproduce sus seis cifras por mes en los 60 meses (tolerancia 0,000001). No se trata del rendimiento de una cartera histórica de V1.

* 1 = información del straddle y veto de precio. El pronóstico de magnitud debe superar la referencia implícita para comprar opciones si hay H1 válida.
* 2 = titulares, resultados ya publicados y contexto sectorial.
* 3 = retardos de AMD, SMH, QQQ y NVDA.
* 4 = elección de instrumento por utilidad estimada, incluyendo efectivo. Sustituye la regla del 55 % y puede elegir una exposición distinta. Por construcción mantiene las mismas predicciones del subyacente.

## Pronósticos

3.730 pronósticos de 60 minutos, 2022 a 28/12/2026, entrenamiento inicial 2020–2021, reajuste trimestral usando solo los ocho trimestres anteriores. A las 10:15, 12:15 y 14:15 ET. Mismo historial utilizado en V1, retrospectivo. La columna acierto es la fracción de predicciones correctas del signo terminal al umbral de 50 %, no el acierto de las operaciones. En los errores y Brier, menor es mejor. MAE_pb se refiere a la magnitud del retorno final absoluto, 100 pb equivalen a 1 %. MAE_min mide la duración desde el primer cierre fuera de ±0,5 % hasta el reingreso, cruce al otro lado o fin del horizonte, con cero si no hubo cruce. MAE_cond solo sobre cruces. Brier_cruce mide la probabilidad de cruzar, no su signo.

| modelo | Brier | acierto | MAE_pb | MAE_min | Brier_cruce | MAE_cond |
| --- | --- | --- | --- | --- | --- | --- |
| V1 | 0.25117 | 0.51287 | 37.86141 | 6.70054 | 0.15995 | 8.74393 |
| 1 | 0.25155 | 0.50885 | 37.8197 | 6.7059 | 0.15813 | 8.77495 |
| 2 | 0.2515 | 0.51984 | 37.84492 | 6.70536 | 0.15968 | 8.76897 |
| 1+2 | 0.25204 | 0.51823 | 37.7605 | 6.71072 | 0.158 | 8.78206 |
| 3 | 0.2515 | 0.50804 | 37.87692 | 6.72359 | 0.15983 | 8.77047 |
| 1+3 | 0.25187 | 0.51019 | 37.83265 | 6.71903 | 0.15805 | 8.80187 |
| 2+3 | 0.25164 | 0.5134 | 37.88887 | 6.71769 | 0.1596 | 8.78131 |
| 1+2+3 | 0.25221 | 0.51796 | 37.76896 | 6.71662 | 0.15798 | 8.80112 |

## Economía simulada en QC

USD 10.000 por cuenta independiente, un contrato por pata o acciones enteras y USD 1.000 máximos por entrada. Compras al ask y ventas al bid en t+1 y t+60. Costes por lado y pata. Estrés por duplicación del coste de spread y comisión sobre la misma cinta. DD_pct entre cierres. El motor de LEAN calculó carteras paralelas internas sin enviar órdenes. Los fills son hipótesis basadas en puntas de minuto, sin garantía de ejecución real o simultánea. El P&L de la cuenta nativa de QC es cero. No hubo conexión a IBKR.

| modelo | ops | neto | delta | peor | estres | DD_pct | acierto_trades | desembolso_medio | retrasos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | 951 | -4490.0 | 0.0 | -570.0 | -11808.0 | 58.16104 | 0.39642 | 305.57518 | 0 |
| 1 | 57 | 526.0 | 5016.0 | -352.0 | 57.5 | 6.87 | 0.38596 | 237.14035 | 0 |
| 2 | 1058 | -3228.0 | 1262.0 | -570.0 | -11167.0 | 52.67373 | 0.3913 | 291.9225 | 0 |
| 1+2 | 65 | 691.0 | 5181.0 | -352.0 | 179.5 | 7.61 | 0.4 | 232.47692 | 0 |
| 3 | 1033 | -3201.0 | 1289.0 | -570.0 | -11231.0 | 51.28071 | 0.40077 | 309.60503 | 1 |
| 1+3 | 74 | 485.0 | 4975.0 | -484.0 | -156.0 | 9.48763 | 0.35135 | 256.2027 | 0 |
| 2+3 | 1097 | -3651.0 | 839.0 | -570.0 | -11968.0 | 52.1811 | 0.40109 | 296.14221 | 1 |
| 1+2+3 | 77 | 3248.0 | 7738.0 | -352.0 | 2597.5 | 3.39093 | 0.46753 | 244.85714 | 0 |
| 4 | 811 | -1773.56 | 2716.44 | -570.0 | -8096.37 | 32.67818 | 0.37485 | 272.64878 | 0 |
| 1+4 | 212 | 1153.4 | 5643.4 | -352.0 | -324.925 | 9.36405 | 0.41981 | 512.29189 | 0 |
| 2+4 | 870 | -4945.46 | -455.46 | -570.0 | -11761.33 | 67.10847 | 0.35402 | 276.35144 | 0 |
| 1+2+4 | 206 | -836.15 | 3653.85 | -352.0 | -2149.195 | 14.86419 | 0.39806 | 521.33388 | 0 |
| 3+4 | 849 | -6047.48 | -1557.48 | -570.0 | -12499.825 | 68.1118 | 0.36514 | 271.37054 | 1 |
| 1+3+4 | 218 | 1216.83 | 5706.83 | -352.0 | -311.605 | 12.21472 | 0.40367 | 527.18853 | 1 |
| 2+3+4 | 896 | -3674.91 | 815.09 | -570.0 | -10696.12 | 56.55876 | 0.37277 | 274.38722 | 2 |
| 1+2+3+4 | 218 | 3126.49 | 7616.49 | -352.0 | 1640.2 | 7.37775 | 0.43578 | 526.69431 | 1 |

### Dónde se pierde valor

medio_bruto valora las mismas operaciones al punto medio antes de costes. Se restan horquilla y comisiones. No equivale a precios realizables. La exposición media corresponde al desembolso, no a delta equivalente. Un menor número de entradas puede explicar una caída de pérdidas.

| modelo | medio_bruto | horquilla | comision | neto | faltante | capital | fecha | hora_min | vehiculo | unidades |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | 2828.0 | 5416.0 | 1902.0 | -4490.0 | 0 | 0 | 20230525 | 615 | put | 1 |
| 1 | 994.5 | 354.5 | 114.0 | 526.0 | 0 | 0 | 20231003 | 615 | call | 1 |
| 2 | 4711.0 | 5823.0 | 2116.0 | -3228.0 | 0 | 1 | 20230525 | 615 | put | 1 |
| 1+2 | 1202.5 | 381.5 | 130.0 | 691.0 | 0 | 0 | 20231003 | 615 | call | 1 |
| 3 | 4829.0 | 5964.0 | 2066.0 | -3201.0 | 0 | 2 | 20230525 | 615 | put | 1 |
| 1+3 | 1126.0 | 493.0 | 148.0 | 485.0 | 0 | 0 | 20240216 | 615 | put | 1 |
| 2+3 | 4666.0 | 6123.0 | 2194.0 | -3651.0 | 0 | 1 | 20230525 | 615 | put | 1 |
| 1+2+3 | 3898.5 | 496.5 | 154.0 | 3248.0 | 0 | 0 | 20231003 | 615 | call | 1 |
| 4 | 4549.25 | 4320.81 | 2002.0 | -1773.56 | 1 | 2 | 20230525 | 615 | put | 1 |
| 1+4 | 2631.725 | 942.325 | 536.0 | 1153.4 | 0 | 0 | 20231003 | 615 | call | 1 |
| 2+4 | 1870.41 | 4691.87 | 2124.0 | -4945.46 | 1 | 1 | 20230525 | 615 | put | 1 |
| 1+2+4 | 476.895 | 809.045 | 504.0 | -836.15 | 0 | 0 | 20231003 | 615 | call | 1 |
| 3+4 | 404.865 | 4394.345 | 2058.0 | -6047.48 | 0 | 1 | 20230525 | 615 | put | 1 |
| 1+3+4 | 2745.265 | 990.435 | 538.0 | 1216.83 | 0 | 0 | 20231003 | 615 | call | 1 |
| 2+3+4 | 3346.3 | 4863.21 | 2158.0 | -3674.91 | 1 | 1 | 20230525 | 615 | put | 1 |
| 1+2+3+4 | 4612.78 | 956.29 | 530.0 | 3126.49 | 0 | 0 | 20231003 | 615 | call | 1 |

Las tres últimas columnas y fecha identifican el origen ET en minutos desde medianoche, instrumento y unidades de la peor operación, no el instante de ejecución. Los ceros en fecha indican que no se registró pérdida. El redondeo puede afectar a la última cifra decimal.

| modelo | vehiculo | ops | neto |
| --- | --- | --- | --- |
| V1 | call | 727 | -5362.0 |
| V1 | put | 224 | 872.0 |
| V1 | straddle | 0 | 0.0 |
| V1 | strangle | 0 | 0.0 |
| V1 | bull_call | 0 | 0.0 |
| V1 | bear_put | 0 | 0.0 |
| V1 | accion | 0 | 0.0 |
| 4 | call | 385 | -2963.0 |
| 4 | put | 204 | 1854.0 |
| 4 | straddle | 131 | -1066.0 |
| 4 | strangle | 57 | 278.0 |
| 4 | bull_call | 0 | 0.0 |
| 4 | bear_put | 2 | 100.0 |
| 4 | accion | 32 | 23.44 |
| 1+2+3+4 | call | 43 | 392.0 |
| 1+2+3+4 | put | 43 | 905.0 |
| 1+2+3+4 | straddle | 28 | 406.0 |
| 1+2+3+4 | strangle | 19 | 1508.0 |
| 1+2+3+4 | bull_call | 0 | 0.0 |
| 1+2+3+4 | bear_put | 0 | 0.0 |
| 1+2+3+4 | accion | 85 | -84.51 |

### Por año

| year | modelo | ops | neto | estres | Brier | MAE_pb | MAE_min |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2022 | V1 | 245 | -3077.0 | -5671.0 | 0.24796 | 53.13089 | 8.45406 |
| 2022 | 4 | 118 | 140.56 | -1008.01 | 0.24796 | 53.13089 | 8.45406 |
| 2022 | 1+2+3+4 | 77 | 149.95 | -301.82 | 0.24804 | 52.6535 | 8.47936 |
| 2023 | V1 | 171 | -951.0 | -2854.0 | 0.24924 | 34.24302 | 7.18926 |
| 2023 | 4 | 149 | -1345.94 | -3120.24 | 0.24924 | 34.24302 | 7.18926 |
| 2023 | 1+2+3+4 | 38 | 1193.52 | 794.87 | 0.25027 | 34.40947 | 7.20134 |
| 2024 | V1 | 112 | 967.0 | 95.5 | 0.25368 | 38.30831 | 6.56667 |
| 2024 | 4 | 112 | 1962.95 | 775.135 | 0.25368 | 38.30831 | 6.56667 |
| 2024 | 1+2+3+4 | 25 | 1535.5 | 1278.185 | 0.25555 | 38.27437 | 6.59333 |
| 2025 | V1 | 262 | -1318.0 | -2520.5 | 0.25326 | 32.2901 | 5.51747 |
| 2025 | 4 | 183 | -1014.21 | -1807.775 | 0.25326 | 32.2901 | 5.51747 |
| 2025 | 1+2+3+4 | 38 | -283.77 | -411.275 | 0.25443 | 32.12201 | 5.52419 |
| 2026 | V1 | 161 | -111.0 | -858.0 | 0.25171 | 31.15627 | 5.75405 |
| 2026 | 4 | 249 | -1516.92 | -2935.48 | 0.25171 | 31.15627 | 5.75405 |
| 2026 | 1+2+3+4 | 40 | 531.29 | 280.24 | 0.25279 | 31.2106 | 5.76351 |

## Contraste del conjunto frente a V1

Positivo siempre expresa mejora. Los signos de los errores se invierten al comparar. Intervalos simultáneos del 95 % mediante 50.000 réplicas mensuales emparejadas. Sesenta meses, diciembre final parcial, semilla 291226. Los contrastes monetarios son sumas para el periodo completo, con tamaños históricos fijos. No se reinvierten los resultados remuestreados.

| contraste | metrica | cambio | inf95 | sup95 |
| --- | --- | --- | --- | --- |
| 1+2+3+4 vs V1 | Brier | -0.00104 | -0.00271 | 0.00062 |
| 1+2+3+4 vs V1 | MAE_pb | 0.09244 | -0.20066 | 0.38555 |
| 1+2+3+4 vs V1 | MAE_min | -0.01609 | -0.05328 | 0.02111 |
| 1+2+3+4 vs V1 | Brier_cruce | 0.00197 | -0.00034 | 0.00427 |
| 1+2+3+4 vs V1 | neto | 7616.49 | -5464.45798 | 20697.43798 |
| 1+2+3+4 vs V1 | estres | 13448.2 | -145.25958 | 27041.65958 |
| 1+2+3+4 vs efectivo | neto | 3126.49 | -3669.10375 | 9922.08375 |
| 1+2+3+4 vs efectivo | estres | 1640.2 | -4927.66318 | 8208.06318 |

### Aporte marginal de cada hipótesis

Cada cambio promedia los ocho pares con y sin ese componente, manteniendo los otros tres constantes. H4 tiene efecto predictivo exactamente cero por diseño. Se excluyen del ajuste los contrastes de diferencia idénticamente nula.

| contraste | metrica | cambio | inf95 | sup95 |
| --- | --- | --- | --- | --- |
| H1 marginal | Brier | -0.00047 | -0.00154 | 0.00061 |
| H1 marginal | MAE_pb | 0.07258 | -0.09442 | 0.23957 |
| H1 marginal | MAE_min | -0.00127 | -0.0254 | 0.02285 |
| H1 marginal | Brier_cruce | 0.00173 | 0.00023 | 0.00323 |
| H1 marginal | neto | 5077.7475 | -6291.59702 | 16447.09202 |
| H1 marginal | estres | 11345.0775 | -194.01707 | 22884.17207 |
| H2 marginal | Brier | -0.00033 | -0.00131 | 0.00066 |
| H2 marginal | MAE_pb | 0.03186 | -0.11513 | 0.17884 |
| H2 marginal | MAE_min | -0.00034 | -0.0166 | 0.01593 |
| H2 marginal | Brier_cruce | 0.00017 | -0.00105 | 0.0014 |
| H2 marginal | neto | 357.5975 | -2906.22418 | 3621.41918 |
| H2 marginal | estres | 130.7225 | -3085.03347 | 3346.47847 |
| H3 marginal | Brier | -0.00024 | -0.00101 | 0.00053 |
| H3 marginal | MAE_pb | -0.02022 | -0.1363 | 0.09586 |
| H3 marginal | MAE_min | -0.01361 | -0.03255 | 0.00534 |
| H3 marginal | Brier_cruce | 7e-05 | -0.00034 | 0.00048 |
| H3 marginal | neto | 550.5875 | -2672.52096 | 3773.69596 |
| H3 marginal | estres | 305.62125 | -2871.09172 | 3482.33422 |
| H4 marginal | neto | -270.105 | -6135.78363 | 5595.57363 |
| H4 marginal | estres | -87.95875 | -6245.61986 | 6069.70236 |

## Cobertura

En evaluación hubo 3730 instantes antes de comprobar la hora posterior. 497 cambios de strike ATM entre preparación y decisión. H1 disponible en 3215, H2 en 3730 y H3 en 3730. Las tres ampliaciones estuvieron activas en 3215. En 3718 instantes hubo alguna noticia en la ventana retrasada, y en 203 estaba activa la variable posterior a presentaciones de resultados. Disponibilidad del bloque H2 significa que se observaron sus variables de sector, no que las noticias o los registros estuvieran completos.

| year | days | orig | news | news24 | filings | pair | atmchange | H1 | H2 | H3 | full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | 253 | 750 | 14545 | 750 | 57 | 623 | 127 | 532 | 750 | 750 | 0 |
| 2021 | 252 | 754 | 17619 | 754 | 30 | 612 | 138 | 548 | 754 | 754 | 0 |
| 2022 | 251 | 751 | 19002 | 745 | 43 | 635 | 113 | 634 | 751 | 751 | 634 |
| 2023 | 250 | 745 | 26884 | 745 | 57 | 653 | 92 | 651 | 745 | 745 | 651 |
| 2024 | 252 | 750 | 82196 | 750 | 45 | 595 | 152 | 595 | 750 | 750 | 595 |
| 2025 | 250 | 744 | 104551 | 744 | 58 | 664 | 80 | 663 | 744 | 744 | 663 |
| 2026 | 248 | 740 | 179022 | 734 | 0 | 680 | 60 | 672 | 740 | 740 | 672 |

## Juez tras los resultados

**Fallo final. Ninguna variante merece adopción.** V1 perdió 4.490 USD en 951 operaciones. La combinación completa ganó 3.126,49 en 218, pero el contraste principal frente a V1 sigue inconcluso tanto en neto como bajo estrés.

Validaría únicamente **1+2+3** en fechas inéditas. Ganó 3.248 USD en 77 operaciones. Añadir H4 redujo el beneficio y elevó el drawdown del 3,39 % al 7,38 %. Ambas perdieron en 2025. Sus tres mejores meses respectivos concentraron el 76 % y el 88 % del neto.

La ventaja ajustada de 1+2+3 frente a V1 bajo estrés puede reflejar menores costes por operar menos. Ninguna combinación demuestra superioridad frente al efectivo ni mejora predictiva en dirección, magnitud o duración. El Brier del cruce sigue siendo secundario.


## Evidencia

- [Motor en QC](../Y.py) y [selección y contabilidad](../mf_signals_econ.py). [Identificadores y hashes](../Y.id.json).
- [Mensual](mensual.csv), [anual](anual.csv), [instrumentos](instrumentos.csv), [16 carteras](comparacion.csv), [ajustes](ajustes.csv), [32 pares](marginales.csv) e [intervalos](contrastes.csv).
- SHA-256 protocolo 2638e753c24405482d00e97ffeb129aca8588f8574091e473274281cbd22a225. SHA-256 de agregados QC af6d9f6437e33b72cf9b0ba392de22cdbe28390b804f3d8cda80c3afdd10e1ac. La huella abreviada de la exportación se contrasta con QC. El archivo conserva sumas mensuales, extremos y contadores, no un archivo tick a tick de operaciones.
- Desde la carpeta padre se puede repetir la conciliación con python -B -X utf8 auditar.py Y y el informe con python -B -X utf8 informe.py Y. Pruebas locales mediante python -B -m pytest -q -p no:cacheprovider test2.py.
- La primera corrida completa [X](https://www.quantconnect.com/project/41900923/060a9e07e8a58c518253ad15308c5611) falló el 1 de enero de 2020 por un conflicto de zona horaria. Se preservó el fallo y se normalizó el reloj UTC sin variar el protocolo.
