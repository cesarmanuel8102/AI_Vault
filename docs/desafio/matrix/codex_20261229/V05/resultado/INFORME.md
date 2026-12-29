# Matrix V5 · ¿podemos anticipar movimientos superiores a la prima?

**Dictamen del comité. Mantener V4 como referencia de investigación.** La volatilidad de apertura elevó el neto de la opción direccional en 107 USD en la ventana conocida. No mostró una capacidad fiable de distinguir los movimientos que superarían el coste del straddle. El control histórico perdió 654 USD respecto a V4. Ninguno cumplió los criterios para avanzar.

## 1. Tres corridas nativas de QuantConnect LEAN

Cuenta simulada de 10.000 USD, efectivo sin remunerar. Del 2 de enero de 2024 al 24 de diciembre de 2026, 749 sesiones. Se reconstruyeron 203 elecciones de V4 a las 10:31 ET. La revalidación física a las 10:32 dejó 163 entradas. Se comprobó que los 163 cierres del control coinciden por contrato, hora, cantidad, precio y coste con [V4 TRES](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3). RV e HIST solo pueden excluir entradas. Los algoritmos recalculan V4 en el momento de decidir. No se aporta al modelo una lista de resultados futuros.

| Backtest | Cierres | Gana / pierde | Neto USD | Cambio vs V4 | Peor operación | Neto estrés | Saldo |
|---|---:|---:|---:|---:|---:|---:|---:|
| [V4 control](https://www.quantconnect.com/project/41845519/05fa61c480ec4cce39e7586bf1f409d1) | 163 | 71 / 92 | +1.070 | 0 | −204 | +301,50 | 11.070 |
| [V5 RV apertura](https://www.quantconnect.com/project/41845844/745fdc7ec5c3c8c19d7063b84afbeee1) | 149 | 65 / 84 | +1.177 | +107 | −204 | +466,50 | 11.177 |
| [V5 HIST 20 días](https://www.quantconnect.com/project/41846155/cd38d9b2a5a98d6a69d4cdbbd76f74ae) | 115 | 43 / 72 | +416 | −654 | −182 | −125 | 10.416 |

Todos compran una opción direccional 0DTE al ask y venden al bid, con 1 USD por orden. H3 sale en la primera barra válida posterior al umbral favorable o desde las 11:32. Las 854 órdenes quedaron conciliadas, sin posiciones ni órdenes remanentes. La simulación de estrés suma otro dólar y media horquilla por ejecución sobre los mismos cierres. No garantiza fills ni tarifas de cuenta en el broker.

RV excluyó 8 pérdidas por 265 USD y 6 ganancias por 158 USD. La peor operación siguió siendo la call de AVGO del 13/12/2024. El retroceso máximo entre saldos de cierre pasó de 582 USD a 584. HIST excluyó 20 pérdidas y 28 ganancias.

| Neto USD | 2024 | 2025 | 2026 parcial |
|---|---:|---:|---:|
| V4 | −324 | +1.003 | +391 |
| RV | −201 | +995 | +383 |
| HIST | −624 | +301 | +739 |
| Diferencia RV − V4 | +123 | −8 | −8 |

El intervalo descriptivo del 95 % del incremento de RV, con 10.000 remuestreos de los 36 meses emparejados, va de −156 a +365 USD. El placebo conserva el número de entradas por símbolo y día de semana. La media aleatoria fue +1.240,63 USD, y 66,24 % de los sorteos igualaron o superaron el resultado. Solo 15 entradas de 149 pertenecían a grupos con libertad para permutar. Es un control limitado. Con estrés, su media fue +529,32. El criterio de mejora falló incluso antes de pedir fechas futuras.

## 2. Qué significa superar el precio de una opción

Una call y una put sobre el mismo subyacente, strike y vencimiento forman un straddle largo. Al vencimiento su valor intrínseco conjunto es la distancia absoluta entre el subyacente y el strike, multiplicada por 100 en estos contratos. El precio de la pareja tampoco equivale a una desviación estándar ni garantiza una probabilidad. Ver [Options Industry Council, Long Straddle](https://www.optionseducation.org/strategies/all-strategies/long-straddle).

A las 10:31 se midió la suma de ambas ofertas de venta más 2 USD de apertura. El strike ATM se fijó un minuto antes. Se comparó con el valor intrínseco teórico usando la barra del cierre regular del subyacente. Se incorporaron tres jornadas cortas. No hubo ejercicio ni se usó el máximo del día. Este umbral se refiere a la pareja comprada, no al punto de equilibrio de una sola call o put. Las opciones de la cartera real del backtest se revendieron antes del cierre.

El modelo RV extrapola las 12 variaciones de cinco minutos de la primera hora a los minutos restantes. HIST utiliza la volatilidad de los últimos 20 retornos diarios, que incluye el tramo nocturno. Ambos convierten la desviación prevista en distancia absoluta esperada incorporando la diferencia actual entre spot y strike. El filtro se activa si esa esperanza supera el precio de la pareja. Se evalúan magnitud y frecuencia por separado. El umbral sobre una esperanza no exige un acierto superior al 50 %.

| Pronóstico | Pasa el filtro y excede | Rechazada y excede | Diferencia de tasas | Exceso medio al pasar |
|---|---:|---:|---:|---:|
| RV | 47/149 (31,54 %) | 4/14 (28,57 %) | +2,97 puntos | −43,04 USD |
| HIST | 34/115 (29,57 %) | 17/48 (35,42 %) | −5,85 puntos | −43,65 USD |

De los 163 casos, 51 (31,29 %) superaron el coste y 51 superaron la suma de puntos medios. El intervalo descriptivo de la diferencia de tasas de RV va de −25,00 a +26,88 puntos. La pareja costaba en promedio 283,26 USD, frente a 237,75 USD de valor intrínseco al cierre. RV proyectó 503,13 y el control histórico 350,48. El error absoluto medio fue 308,93 con RV, 213,59 con HIST y 151,29 usando la propia prima a punto medio. La extrapolación sobreestimó mucho la magnitud. No se demostró que la causa única fuera la estacionalidad intradiaria.

## 3. La dirección y el dinero

- En 98 de 163 casos el precio medio del subyacente se movió en sentido favorable entre la entrada y la salida H3. Ganaron 71 opciones. Las otras 27 perdieron 371 USD. En 25 de ellas el cambio de valor a puntos medios ya era cero o negativo. Las 27 acumularon −246 a punto medio, −71 por horquillas y −54 por comisiones. En las 65 sin movimiento favorable se perdieron 4.469 USD. La salida H3 depende de la evolución del subyacente, por lo que el 60,12 % favorable no equivale a precisión predictiva a plazo fijo.
- Ejemplo del 22/08/2025. El subyacente TSLA avanzó 0,945 USD entre las cotizaciones medias de entrada y salida. La call de strike 335 se compró a 2,75 y se vendió a 2,41. Resultado neto −36 USD, incluidos dos dólares de comisiones. El experimento no separó cuánto corresponde a tiempo, volatilidad implícita o cambios de sensibilidad.
- De los 51 excesos al cierre, en 27 la operación direccional intradía perdió. En cambio, 47 de sus 71 ganancias ocurrieron sin que el movimiento de cierre cubriese la pareja. La predicción de final de sesión y el contrato que se revende una hora después tienen horizontes y pagos diferentes.

## 4. La pareja en sombra y el debate adversarial

Se observó la venta hipotética de call y put a sus bids de las 11:32, tras comprarlas a sus asks de las 10:32, con 4 USD totales en comisiones. Las 163 parejas tienen datos de precios, pero solo 130 cabían en el techo de prima y filtros de liquidez de entrada. En esas 130 hubo 39 ganancias, −1.043 USD netos y peor −165. La opción direccional H3 en las mismas fechas sumó +820 USD. En el subconjunto RV con ambas patas admisibles (121 casos), la pareja dejó −813 USD y H3 +827. Es una comparación en sombra de vehículos, exposición y horarios de salida distintos. No se enviaron órdenes combinadas ni se presupone fill simultáneo.

Defensa propuso reducir la prima con raíz del tiempo. La revisión de ejecución objetó que sigue existiendo valor temporal a la reventa y exigió cotizaciones directas. Estadística exigió comparar la misma frecuencia y vigilar la concentración de volatilidad en la apertura. El juez mantuvo H3 como criterio económico y rechazó adoptar RV tras el contraste. En una siguiente hipótesis habría que pronosticar el bid de salida del contrato elegido al horizonte de la operación, con una distribución de movimientos del subyacente y del valor temporal restante. No se ensayó ese modelo en este lote.

## Evidencia

[Protocolo previo](../PROTOCOLO.md) · [IDs de QC](corridas.csv) · [Economía](economia.csv) · [Años](anual.csv) · [Exceso](exceso.csv) · [Placebo](placebo.csv) · [Contraste](contraste.csv) · [Operaciones favorables perdedoras](direccion_favorable_perdidas.csv).

Prueba retrospectiva sobre el universo ya seleccionado de V4. La unidad de análisis es la entrada ejecutable de V4. No permite conclusiones sobre instrumentos sin estas condiciones, todos los vencimientos, la capacidad de operar a mayor escala ni rentabilidad futura. La barra de minuto valida contemporaneidad a esa resolución. No se comprobó el instante de intercambio de cada punta.
