# Matrix Specialist V3 · Experimento NVDA y transferencia

[Backtest en QuantConnect](https://www.quantconnect.com/project/41904178/a04f55a5f81c6a128bc6e3fce8df31ec) · [Referencia V2](https://www.quantconnect.com/project/41900923/2629d041553bfb0595d841b2457abe28) · [Método fijado antes de medir](../PROTOCOLO.md) · [Comité adversarial](../COMITE.md) · [Revisión de implementación](../REVISION.md) · [Fuentes](../FUENTES.md)

## Veredicto

**Conservar V2 como control de investigación. Rechazar el reemplazo por V3.** Las cuatro ideas combinadas añadieron 753 operaciones y redujeron el neto en USD 8.851. De esa caída, USD 866 corresponden al cambio de resultado al precio medio y USD 7.985 a costes adicionales. Las mismas operaciones de ABCD produjeron USD 3.032,50 al medio, absorbidos por USD 6.405,50 en horquillas y USD 2.230 en comisiones. Una salida de ABCD se retrasó 16 minutos. Se cerraron todas las estructuras simuladas.

La variante D tuvo el mayor neto observado. Conservó las 77 entradas originales y añadió 41 strangles. Su aporte frente a V2 fue USD 944, o USD 466,50 con costes duplicados. El día de mayor ventaja explicó USD 1.239. Sin ese día la diferencia fue de −295 USD, o −727 USD en el contraste de estrés excluyendo su mejor día. El intervalo simultáneo al 95 % de la mejora base de D fue [−3.508,79, +5.396,79] USD. Su drawdown aumentó del 3,39 % al 5,27 %. Ni V2 ni D demuestran superioridad sobre efectivo.

**Predicción.** Los 14.920 pronósticos comparten fechas y factores. No son independientes. Las políticas cambian la selección. El pronóstico global de NVDA permanece idéntico al de V2. Frente a la referencia histórica por horario, el error de magnitud mejoró de forma estadísticamente distinguible en los cuatro activos. La mejora de duración solo se sostuvo en META, unos ocho segundos de error medio con barras de minuto. No hubo mejora demostrada del Brier direccional en ningún titular. La comparación específica de predicción y la ganancia de una estructura no son equivalentes.

**Transferencia.** C mantuvo las entradas de NVDA. En las 170 entradas adicionales AMD restó USD 1.402, META restó USD 2.380 y TSLA sumó USD 322 en ventanas libres. Cada una de las tres réplicas independientes de V2 perdió dinero. No se prueba que estas acciones sean intrínsecamente inoperables. Los factores de semiconductores, el modelo de coste y la selección entre señales son los de este experimento.


ABCD tuvo 830 operaciones, USD -5,603.00 netos, USD -570.00 de peor operación y 64.72 % de drawdown entre cierres. V2 tuvo 77 operaciones, USD 3,248.00 netos, USD -352.00 de peor operación y 3.39 % de drawdown entre cierres. El efectivo sin remunerar dejó USD 0, con cero operaciones y drawdown nulo. Horizonte completo, sin anualizar, entre enero de 2022 y el 28 de diciembre de 2026. Aprendizaje desde 2020. Muestra retrospectiva reutilizada, sin validación prospectiva.

## Cómo interpretar las 16 políticas

- V2 equivale a H1+H2+H3 de Specialist V2. El control debe replicar mensualmente sus resultados y predicciones. Las letras representan únicamente los cambios de V3.
- A reemplaza el filtro de movimiento implícito del straddle por una valoración de la posición exacta al cabo de una hora. Usa la distribución de V2 y mantiene la volatilidad implícita al origen. Se descuenta el precio de compra y la fricción estimada.
- B suprime las calls direccionales y mantiene las puts. No invierte una señal alcista. Con D pueden aparecer strangles.
- C amplía solo si NVDA deja el turno libre. Prioriza el suplente elegible con mayor distancia de la probabilidad de subida al 50 %, con desempate alfabético. Máximo una estructura abierta para toda la cartera. La comparación individual por activo usa tres réplicas adicionales sin mezclar su capital con C.
- D admite un strangle OTM adyacente con esperanza estimada positiva y probabilidad de subida entre 45 % y 55 %. Sin A conserva el veto de precio de V2.

## Economía · USD 10.000 por cartera

Cada cartera es un libro interno de LEAN con sus propias posiciones y saldo, sin órdenes al broker. El panel nativo de QC refleja cero transacciones. La ejecución hipotética usa puntas de minuto con tamaño y precios adversos, sin acreditar un fill de mercado. Límite USD 1.000 de entrada, una unidad por pata, señal a las 10:15, 12:15 y 14:15 ET, entrada al minuto siguiente, salida en el minuto 60 o primera cotización válida posterior. El estrés duplica el coste estimado de horquillas y comisiones manteniendo la misma secuencia de transacciones. Los resultados inferiores a −10.000 bajo estrés serían extrapolaciones sin freno de insolvencia. DD es el máximo descenso porcentual al cierre de operaciones. El peor resultado corresponde a una estructura cerrada, sin marcar pérdidas intraminuto.

| modelo | ops | extra | neto | dif | peor | DD | estres | exMejor | positivo | neto_op |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2 | 77 | 0 | 3248.0 | 0.0 | -352.0 | 3.391 | 2597.5 | 2470.0 | 0.468 | 42.182 |
| A | 603 | 526 | 2389.0 | -859.0 | -570.0 | 31.701 | -2079.0 | -19.0 | 0.395 | 3.962 |
| B | 40 | -37 | 2427.0 | -821.0 | -202.0 | 4.298 | 2062.5 | 1649.0 | 0.5 | 60.675 |
| AB | 244 | 167 | 3985.0 | 737.0 | -570.0 | 28.386 | 2093.5 | 1577.0 | 0.402 | 16.332 |
| C | 247 | 170 | -212.0 | -3460.0 | -489.0 | 25.317 | -2835.0 | -990.0 | 0.405 | -0.858 |
| AC | 1277 | 1200 | -5302.0 | -8550.0 | -570.0 | 70.173 | -16752.0 | -7670.0 | 0.395 | -4.152 |
| BC | 127 | 50 | -89.0 | -3337.0 | -489.0 | 22.968 | -1462.5 | -867.0 | 0.394 | -0.701 |
| ABC | 585 | 508 | -1459.0 | -4707.0 | -570.0 | 37.716 | -7072.0 | -3867.0 | 0.364 | -2.494 |
| D | 118 | 41 | 4192.0 | 944.0 | -352.0 | 5.268 | 3064.0 | 2953.0 | 0.424 | 35.525 |
| AD | 738 | 661 | 687.0 | -2561.0 | -570.0 | 39.375 | -5203.5 | -1721.0 | 0.369 | 0.931 |
| BD | 81 | 4 | 3371.0 | 123.0 | -202.0 | 6.146 | 2529.0 | 2132.0 | 0.42 | 41.617 |
| ABD | 379 | 302 | 2283.0 | -965.0 | -570.0 | 34.055 | -1031.0 | -125.0 | 0.348 | 6.024 |
| CD | 340 | 263 | 1622.0 | -1626.0 | -489.0 | 23.003 | -2412.5 | 383.0 | 0.388 | 4.771 |
| ACD | 1423 | 1346 | -7619.0 | -10867.0 | -570.0 | 85.184 | -20723.5 | -9987.0 | 0.372 | -5.354 |
| BCD | 244 | 167 | 465.0 | -2783.0 | -489.0 | 25.441 | -2590.5 | -774.0 | 0.357 | 1.906 |
| ABCD | 830 | 753 | -5603.0 | -8851.0 | -570.0 | 64.715 | -14238.5 | -8011.0 | 0.328 | -6.751 |

Extra y dif comparan operaciones y dólares con V2. ExMejor excluye el mejor día de cada cartera. Positivo es la fracción de cierres rentables. [Detalle con fecha y minuto del peor caso, estrés, retrasos y rechazos](comparacion.csv).

### Dónde se produce el cambio

| modelo | bruto | comision | spread | neto | capital_op | cierres_tarde | max_min | solapamiento | cotizacion | capital |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2 | 3898.5 | 154.0 | 496.5 | 3248.0 | 244.857 | 0 | 0 | 0 | 0 | 0 |
| A | 6857.0 | 1206.0 | 3262.0 | 2389.0 | 262.561 | 1 | 16 | 0 | 0 | 1 |
| B | 2791.5 | 80.0 | 284.5 | 2427.0 | 243.525 | 0 | 0 | 0 | 0 | 0 |
| C | 2411.0 | 494.0 | 2129.0 | -212.0 | 281.709 | 0 | 0 | 0 | 7 | 0 |
| D | 5320.0 | 318.0 | 810.0 | 4192.0 | 249.229 | 0 | 0 | 0 | 0 | 0 |
| ABCD | 3032.5 | 2230.0 | 6405.5 | -5603.0 | 302.952 | 1 | 16 | 0 | 12 | 3 |

Bruto representa valorar las mismas transacciones al medio. Capital_op es el desembolso medio, sin equiparar delta. Max_min son minutos adicionales sobre la hora prevista.

| year | V2 | A | B | C | D | ABCD |
| --- | --- | --- | --- | --- | --- | --- |
| 2022 | 715.0 | 2493.0 | -107.0 | 925.0 | 528.0 | 300.0 |
| 2023 | 1645.0 | -1434.0 | 1587.0 | 1553.0 | 1534.0 | -1828.0 |
| 2024 | 660.0 | 962.0 | 719.0 | -731.0 | 1818.0 | 752.0 |
| 2025 | -84.0 | 59.0 | 72.0 | -236.0 | -151.0 | -921.0 |
| 2026 | 312.0 | 309.0 | 156.0 | -1723.0 | 463.0 | -3906.0 |

### Vehículo y activo

| modelo | tipo | clave | ops | neto | estres |
| --- | --- | --- | --- | --- | --- |
| V2 | simbolo | NVDA | 77 | 3248.0 | 2597.5 |
| V2 | estructura | call | 37 | 821.0 | 535.0 |
| V2 | estructura | put | 40 | 2427.0 | 2062.5 |
| A | simbolo | NVDA | 603 | 2389.0 | -2079.0 |
| A | estructura | call | 359 | -1596.0 | -4172.5 |
| A | estructura | put | 244 | 3985.0 | 2093.5 |
| B | simbolo | NVDA | 40 | 2427.0 | 2062.5 |
| B | estructura | put | 40 | 2427.0 | 2062.5 |
| C | simbolo | NVDA | 77 | 3248.0 | 2597.5 |
| C | simbolo | AMD | 67 | -1402.0 | -1880.0 |
| C | simbolo | TSLA | 43 | 322.0 | -131.5 |
| C | simbolo | META | 60 | -2380.0 | -3421.0 |
| C | estructura | call | 127 | 415.0 | -930.5 |
| C | estructura | put | 120 | -627.0 | -1904.5 |
| D | simbolo | NVDA | 118 | 4192.0 | 3064.0 |
| D | estructura | call | 37 | 821.0 | 535.0 |
| D | estructura | put | 40 | 2427.0 | 2062.5 |
| D | estructura | strangle | 41 | 944.0 | 466.5 |
| ABCD | simbolo | NVDA | 379 | 2283.0 | -1031.0 |
| ABCD | simbolo | AMD | 94 | -1300.0 | -2040.0 |
| ABCD | simbolo | TSLA | 179 | -2687.0 | -4581.0 |
| ABCD | simbolo | META | 178 | -3899.0 | -6586.5 |
| ABCD | estructura | put | 545 | -1212.0 | -6357.5 |
| ABCD | estructura | strangle | 285 | -4391.0 | -7881.0 |

No sumar las filas de símbolos a las de estructuras. Son dos descomposiciones de las mismas operaciones. [Todas las variantes](desglose.csv).

## Transferencia y predicción

Al aplicar el mismo criterio de V2 a cada activo de forma independiente se obtiene lo siguiente.

| modelo | ops | neto | peor | DD | estres | capital_op | positivo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V2 | 77 | 3248.0 | -352.0 | 3.3909 | 2597.5 | 244.8571 | 0.4675 |
| AMD | 93 | -2186.0 | -474.0 | 21.86 | -2945.0 | 200.172 | 0.3656 |
| TSLA | 63 | -201.0 | -357.0 | 11.9508 | -863.0 | 361.6984 | 0.3492 |
| META | 77 | -768.0 | -489.0 | 23.8786 | -2103.5 | 342.4935 | 0.4286 |

El pronosticador de NVDA se conserva. La capacidad predictiva global se evalúa sobre todos los orígenes de cada titular, contra su frecuencia y distribución empíricas por hora. Un Brier inferior representa menor error de las probabilidades. Signo es el acierto de subida frente a no subida con umbral del 50 %. MAE_pb mide el error en puntos básicos del retorno absoluto a 60 minutos. MAE_min es el error de la duración restringida del primer desplazamiento de ±0,5 %, con cero si no se activa. Brier_cruce evalúa el evento sin considerar lado. El objetivo no mide el máximo intrahorario.

| simbolo | metodo | n | subidas | cruces | Brier | signo | MAE_pb | MAE_min | Brier_cruce |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | Matrix | 3730 | 0.516354 | 2675 | 0.252211 | 0.517962 | 37.768964 | 6.716622 | 0.157981 |
| NVDA | hora | 3730 | 0.516354 | 2675 | 0.250163 | 0.517426 | 40.05664 | 6.780697 | 0.188781 |
| AMD | Matrix | 3730 | 0.499196 | 2923 | 0.252569 | 0.50563 | 41.303618 | 7.659517 | 0.144134 |
| AMD | hora | 3730 | 0.499196 | 2923 | 0.250336 | 0.503485 | 42.965594 | 7.645308 | 0.160794 |
| TSLA | Matrix | 3730 | 0.506166 | 2986 | 0.253726 | 0.504826 | 42.87641 | 8.073727 | 0.137471 |
| TSLA | hora | 3730 | 0.506166 | 2986 | 0.250677 | 0.500536 | 44.239925 | 8.034584 | 0.147463 |
| META | Matrix | 3730 | 0.499732 | 2146 | 0.252881 | 0.50429 | 28.881699 | 5.298928 | 0.187604 |
| META | hora | 3730 | 0.499732 | 2146 | 0.25029 | 0.497855 | 30.293036 | 5.432708 | 0.223937 |

### Predicción condicionada a señales ejecutadas

Cada subconjunto contiene casos potencialmente distintos. El acierto de signo en strangles es puramente diagnóstico. No acredita que se haya elegido una dirección ni que la predicción subyacente haya mejorado.

| modelo | ops | n_eval | Brier | signo | MAE_pb | MAE_min | Brier_cruce |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V2 | 77 | 77 | 0.23723 | 0.61039 | 52.25914 | 8.5974 | 0.06184 |
| A | 603 | 603 | 0.25669 | 0.51575 | 44.56063 | 7.267 | 0.11158 |
| B | 40 | 40 | 0.23386 | 0.6 | 40.79337 | 7.75 | 0.07062 |
| AB | 244 | 244 | 0.26151 | 0.5 | 46.54377 | 7.34426 | 0.10375 |
| C | 247 | 247 | 0.26133 | 0.51012 | 53.42069 | 9.62348 | 0.07931 |
| AC | 1277 | 1277 | 0.25934 | 0.50901 | 44.58622 | 7.55051 | 0.11171 |
| BC | 127 | 127 | 0.26232 | 0.48819 | 51.55518 | 8.35433 | 0.09973 |
| ABC | 585 | 585 | 0.26762 | 0.47009 | 46.00309 | 8.07692 | 0.10754 |
| D | 118 | 118 | 0.24474 | 0.54237 | 55.09198 | 8.55932 | 0.06113 |
| AD | 738 | 738 | 0.25592 | 0.51084 | 43.81677 | 7.31978 | 0.11129 |
| BD | 81 | 81 | 0.24651 | 0.50617 | 50.72389 | 8.12346 | 0.06514 |
| ABD | 379 | 379 | 0.25828 | 0.49604 | 44.3889 | 7.41953 | 0.10599 |
| CD | 340 | 340 | 0.25604 | 0.52059 | 51.88295 | 9.27941 | 0.07604 |
| ACD | 1423 | 1423 | 0.2582 | 0.50808 | 43.69325 | 7.65636 | 0.11466 |
| BCD | 244 | 244 | 0.25472 | 0.5041 | 50.61253 | 8.47951 | 0.08781 |
| ABCD | 830 | 830 | 0.26177 | 0.48434 | 43.5252 | 8.35783 | 0.11361 |

## Incertidumbre y concentración

Incrementos positivos significan mejora. Intervalos simultáneos al 95 % con 50.000 réplicas emparejadas de 60 meses, último mes parcial, semilla 291226. Se ajustó por el máximo estandarizado de 150 contrastes de variación no nula. Los efectos marginales promedian ocho pares. Los periodos de ajuste solapados, la selección retrospectiva de empresas y las versiones anteriores evaluadas en este histórico siguen siendo fuentes de sesgo.

| contraste | metrica | cambio | inf95 | sup95 |
| --- | --- | --- | --- | --- |
| ABCD vs V2 | neto | -8851.0 | -21306.636 | 3604.636 |
| ABCD vs V2 | estres | -16836.0 | -29218.256 | -4453.744 |
| ABCD vs efectivo | neto | -5603.0 | -18290.798 | 7084.798 |
| ABCD vs efectivo | estres | -14238.5 | -26787.758 | -1689.242 |
| efecto A | neto | -3207.875 | -15068.138 | 8652.388 |
| efecto A | estres | -8244.812 | -19963.794 | 3474.169 |
| efecto B | neto | 796.875 | -6524.9 | 8118.65 |
| efecto B | estres | 3079.312 | -4132.658 | 10291.283 |
| efecto C | neto | -5097.375 | -11535.747 | 1340.997 |
| efecto C | estres | -9014.938 | -15743.355 | -2286.52 |
| efecto D | neto | -698.625 | -5034.037 | 3636.787 |
| efecto D | estres | -2144.938 | -6279.417 | 1989.542 |

| contraste | metrica | cambio | inf95 | sup95 |
| --- | --- | --- | --- | --- |
| NVDA vs hora | Brier | -0.002048 | -0.005399 | 0.001302 |
| NVDA vs hora | MAE_pb | 2.287676 | 0.76895 | 3.806402 |
| NVDA vs hora | MAE_min | 0.064075 | -0.049286 | 0.177436 |
| NVDA vs hora | Brier_cruce | 0.0308 | 0.016939 | 0.044661 |
| AMD vs hora | Brier | -0.002233 | -0.005216 | 0.000751 |
| AMD vs hora | MAE_pb | 1.661975 | 0.433097 | 2.890854 |
| AMD vs hora | MAE_min | -0.014209 | -0.094304 | 0.065886 |
| AMD vs hora | Brier_cruce | 0.01666 | 0.008361 | 0.02496 |
| TSLA vs hora | Brier | -0.003049 | -0.005794 | -0.000304 |
| TSLA vs hora | MAE_pb | 1.363515 | 0.013921 | 2.713109 |
| TSLA vs hora | MAE_min | -0.039142 | -0.158624 | 0.08034 |
| TSLA vs hora | Brier_cruce | 0.009992 | -0.001575 | 0.021559 |
| META vs hora | Brier | -0.002591 | -0.006861 | 0.00168 |
| META vs hora | MAE_pb | 1.411337 | 0.422227 | 2.400448 |
| META vs hora | MAE_min | 0.13378 | 0.055484 | 0.212077 |
| META vs hora | Brier_cruce | 0.036333 | 0.022492 | 0.050175 |

La exportación conserva el mejor resultado diferencial diario de cada variante frente a V2 y el mejor día de cada efecto marginal medio. Las columnas sin_mejor y sin_mejor_x2 restan esos valores calculados en LEAN sobre días emparejados. El día puede diferir entre escenarios. Se contrasta con pisos conservadores calculados a partir de extremos, operaciones y flujos mensuales. En pares individuales sin exportación exacta solo se muestra el piso.

| contraste | neto | sin_mejor | estres | sin_mejor_x2 |
| --- | --- | --- | --- | --- |
| A vs V2 | -859.0 | -3267.0 | -4676.5 | -7030.0 |
| B vs V2 | -821.0 | -1173.0 | -535.0 | -901.5 |
| AB vs V2 | 737.0 | -1671.0 | -504.0 | -2857.5 |
| C vs V2 | -3460.0 | -4150.0 | -5432.5 | -6099.0 |
| AC vs V2 | -8550.0 | -10918.0 | -19349.5 | -21655.5 |
| BC vs V2 | -3337.0 | -4192.0 | -4060.0 | -4888.5 |
| ABC vs V2 | -4707.0 | -7115.0 | -9669.5 | -12023.0 |
| D vs V2 | 944.0 | -295.0 | 466.5 | -727.0 |
| AD vs V2 | -2561.0 | -4969.0 | -7801.0 | -10154.5 |
| BD vs V2 | 123.0 | -1116.0 | -68.5 | -1262.0 |
| ABD vs V2 | -965.0 | -3373.0 | -3628.5 | -5982.0 |
| CD vs V2 | -1626.0 | -2865.0 | -5010.0 | -6203.5 |
| ACD vs V2 | -10867.0 | -13235.0 | -23321.0 | -25627.0 |
| BCD vs V2 | -2783.0 | -4022.0 | -5188.0 | -6381.5 |
| ABCD vs V2 | -8851.0 | -11259.0 | -16836.0 | -19189.5 |
| efecto A | -3207.88 | -5579.62 | -8244.81 | -10564.06 |
| efecto B | 796.88 | 312.88 | 3079.31 | 2606.31 |
| efecto C | -5097.38 | -5614.88 | -9014.94 | -9514.81 |
| efecto D | -698.62 | -1888.12 | -2144.94 | -3278.81 | [Cotas](diferencia.csv) · [Pares](pares.csv) · [Intervalos completos](intervalos.csv).

## Datos, integridad y limitaciones

[Primera corrida descartada para C](https://www.quantconnect.com/project/41904178/fee100b5bf81bdd1b7c2b81674b56402). La suscripción de Meta como FB no entregó historial. Se corrigió la identificación a META, se añadió validación de cobertura, reinicio defensivo de selecciones antes del origen y registro de máximos diferenciales diarios. [Segundo intento](https://www.quantconnect.com/project/41904178/a95c35fc936e46b8c20078dd26fc6497) detenido el 8/6/2022 a las 20 ET por una entrada sin objeto de noticias coincidiendo con el cambio de símbolo. El algoritmo final omite y cuenta ese tipo de entrada. Prueba local con dos emisores al mismo instante, uno sin contenido. Se preservaron las hipótesis, los módulos matemáticos y el protocolo. Se exigió coincidencia de predicciones agregadas mensuales para los otros tres activos y de la economía de las políticas sin C y las réplicas AMD y TSLA entre ambas corridas.

| symbol | H1 | H2 | H3 | atmchange | filings | news | news24 | orig | pair | full | empty |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMD | 3088 | 3730 | 3730 | 559 | 240 | 31333 | 3718 | 3730 | 3165 | 3088.0 | 0.0 |
| META | 3071 | 3730 | 3730 | 557 | 195 | 80042 | 3718 | 3730 | 3170 | 3071.0 | 1.0 |
| NVDA | 3215 | 3730 | 3730 | 497 | 203 | 411655 | 3718 | 3730 | 3227 | 3215.0 | 0.0 |
| TSLA | 3105 | 3730 | 3730 | 621 | 210 | 135723 | 3718 | 3730 | 3107 | 3105.0 | 0.0 |

News cuenta titulares únicos según el reloj de QC. News24 son instantes con actividad informativa retrasada, no anuncios verificados. Full marca los tres bloques disponibles para el especialista. H1, H2 y H3 en esta tabla se refieren a la base de V2. Se conserva la fuente de semiconductores también para Tesla y Meta. Los resultados no aíslan causalidad ni permiten tratar estas empresas como una selección representativa.

- Verificación por mes de los 3730 orígenes de NVDA, sus cinco medidas predictivas y sus operaciones, neto y estrés del control. [Conciliación](conciliacion.csv). La verificación trabaja sobre agregados y no certifica individualmente cada tick.
- [Cortes de entrenamiento](ajustes.csv) · [Cobertura](cobertura.csv) · [Predicciones mensuales](prediccion_mensual.csv) · [Pérdidas y ganancias por mes](mensual.csv) · [Años](anual.csv).
- [Algoritmo](../V3R.py) · [Reglas y contabilidad](../mf_signals_v3.py) · [Identificadores y hashes](../V3R.id.json). SHA-256 protocolo 1183e626d20d8756bbbe4cccdbdd0e385a6ced318395eae1b614f84cab2f5eb4. SHA-256 del agregado recuperado 177f25be6fb3f2505ec49d94a438767826782e1fce3e4adc366c07754f4c4cbc. Motor Completed..
- Para regenerar los cálculos desde el log guardado, ejecutar python -B -X utf8 informe.py V3R desde la carpeta padre. Las pruebas locales se ejecutan con python -B -m pytest -q -p no:cacheprovider test3.py.

## Dictamen independiente

**Rechazo adoptar V3.** Mantengo V2 como control experimental, sin superioridad demostrada frente al efectivo.

ABCD perdió 5.603 USD frente a los 3.248 ganados por V2. El drawdown pasó del 3,39 % al 64,72 %. Bajo estrés, ABCD fue significativamente inferior a V2 y al efectivo.

A restó 859 USD. B sacrificó 821 al excluir calls. C restó 3.460. D añadió 944, pero sin el mejor día diferencial perdió 295 frente a V2.

**Generalización.** En 3.730 orígenes por activo, la mejora de magnitud frente al referente horario se replicó en los cuatro. Solo META mejoró duración. Ninguno mejoró dirección. El Brier direccional de TSLA empeoró significativamente. Las réplicas individuales de AMD, TSLA y META perdieron dinero.

