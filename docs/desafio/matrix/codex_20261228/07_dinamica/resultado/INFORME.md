# Matrix · elección del instrumento y aprendizaje de las alternativas descartadas

**Resultado histórico 2022–2023 en USD por cuenta de 10.000.** Selección dinámica +93,14, con rechazadas −64,48. Frente a V3 + valoración las diferencias son +22,14 y −135,48. El efectivo tiene rendimiento cero por hipótesis. Peor pérdida significa el neto mínimo de una operación completa. El estrés duplica la comisión y añade otra media horquilla por ejecución. No es una nueva simulación del libro de órdenes.

| Método | N | Ganadas | 2022 | 2023 | Neto | Peor | Estrés | Sin la mejor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V3 | 11 | 7 | +90,00 | −102,00 | −12,00 | −97,00 | −93,00 | −70,00 |
| V3 + valoración | 8 | 6 | +91,00 | −20,00 | +71,00 | −62,00 | +8,50 | +13,00 |
| Selección dinámica | 19 | 10 | −141,00 | +234,14 | +93,14 | −97,00 | −27,40 | −59,86 |
| Dinámica + rechazadas | 14 | 3 | −20,24 | −44,24 | −64,48 | −97,00 | −126,13 | −217,48 |
| Efectivo | 0 | 0 | 0,00 | 0,00 | 0,00 | — | 0,00 | 0,00 |
| Solo exposición E | 54 | 23 | −581,00 | +94,00 | −487,00 | −135,00 | −809,50 | −640,00 |

Bajo la regla económica escrita en [el protocolo](../PROTOCOLO.md), BASE no cumple y MEM no cumple. Se exige rentabilidad superior a las tres referencias en cada año y escenario, al menos 12 operaciones y ganancia al quitar la mejor operación. El aprendizaje adicional no cumple el criterio de predicción y mejora económica conjunta.

### Lectura económica

* BASE ganó 22,14 USD más que V3 + valoración pero su peor operación perdió 35 USD más. De las cuatro fechas compartidas, tres tuvieron el mismo contrato y la sustitución restante añadió 3 USD. Operar 15 fechas adicionales aportó 71,14 USD y omitir otras cuatro restó 52 USD. El cambio de fechas explica 19,14 USD de la diferencia.
* Sin los 153 USD de META del 2 de febrero de 2023, BASE pierde 59,86 USD. La combinación de +234,14 USD en 2023 y −141 USD en 2022 no prueba estabilidad. Bajo estrés V3 + valoración conserva 8,50 USD y BASE pierde 27,40 USD.
* Frente a BASE, MEM evitó siete operaciones que en conjunto perdían 118 USD. Dos entradas añadidas restaron 97,24 USD y cuatro sustituciones restaron 178,38 USD. En QQQ el 26 de mayo y el 24 y 29 de agosto de 2023, se pasó de tres opciones semanales con +216 USD a tres operaciones de una acción con −1,92 USD. Una unidad de cada instrumento representa exposiciones distintas. Esto identifica la contribución observada, sin aislar causalmente el efecto del apalancamiento.
* MEM ya perdía 2,83 USD al punto medio antes de comisiones y horquillas. Frente a BASE ahorra 58,89 USD en costes, pero pierde 216,51 USD en el resultado previo a costes. No hay base aquí para usar el aprendizaje de descartadas en la selección operativa ni ampliar el tamaño.

## Qué se comparó

501 sesiones, 63 señales elegidas previamente por el método H123M y 54 que pasan el mismo control de exposición E. El término «ganadores» del protocolo significa primeros del ranking de señales, incluidas operaciones perdedoras. La cinta ya se había estudiado. Esto mide el efecto histórico condicionado a esas señales. No estima una probabilidad de éxito futuro.

Máximo una posición y una unidad a la vez. Selección a las 10:31 ET y revalidación a las 10:32. Se controla la prima original y el coste o riesgo contractual de la alternativa. El tope de la clase semanal ausente en 2022T4 se arrastra del trimestre anterior. Las exposiciones nominales y el apalancamiento difieren. Para SUB bajista se supone préstamo sin coste y el nocional no constituye una pérdida máxima. Excluyendo esos cortos, BASE deja +96,88 y MEM −60,05. La salida común es la barra posterior al desplazamiento favorable H3 del subyacente, o desde las 11:32. Compras al ask, ventas al bid del minuto, un dólar por pata y extremo. El simulador no garantiza profundidad ni ejecución real de una combinación.

V3 se contrasta con [la ejecución original](https://www.quantconnect.com/project/41772393/848c4ac970751fa85812cb925205b502). V3 + valoración corresponde a las ocho operaciones de V3 que pasan también [el filtro de valoración](https://www.quantconnect.com/project/41775993/7688369b281253288d6d75fbe0c1d158). Es la intersección de resultados previos, sin otra corrida independiente. BASE y MEM parten de E, con libertad para elegir efectivo. No están restringidos a las ocho fechas de esa intersección.

## De dónde sale la diferencia

En una fecha común se compara el contrato completo. Una fecha omitida aporta el negativo del resultado que habría tenido la referencia. Los cambios se pueden seguir en [cambios.csv](cambios.csv).

| Selector | Contra | Tipo | N | Neto selector | Neto referencia | Diferencia |
| --- | --- | --- | --- | --- | --- | --- |
| BASE | V3 | cambio | 2 | −49,00 | −46,00 | −3,00 |
| BASE | V3 | misma | 4 | −17,00 | −17,00 | 0,00 |
| BASE | V3 | nueva | 13 | +159,14 | 0,00 | +159,14 |
| BASE | V3 | omitida | 5 | 0,00 | +51,00 | −51,00 |
| BASE | V3B | cambio | 1 | −58,00 | −61,00 | +3,00 |
| BASE | V3B | misma | 3 | +80,00 | +80,00 | 0,00 |
| BASE | V3B | nueva | 15 | +71,14 | 0,00 | +71,14 |
| BASE | V3B | omitida | 4 | 0,00 | +52,00 | −52,00 |
| MEM | BASE | cambio | 4 | −4,38 | +174,00 | −178,38 |
| MEM | BASE | misma | 8 | +37,14 | +37,14 | 0,00 |
| MEM | BASE | nueva | 2 | −97,24 | 0,00 | −97,24 |
| MEM | BASE | omitida | 7 | 0,00 | −118,00 | +118,00 |
| MEM | V3 | cambio | 1 | −58,00 | −61,00 | +3,00 |
| MEM | V3 | misma | 2 | +42,00 | +42,00 | 0,00 |
| MEM | V3 | nueva | 11 | −48,48 | 0,00 | −48,48 |
| MEM | V3 | omitida | 8 | 0,00 | +7,00 | −7,00 |
| MEM | V3B | cambio | 1 | −58,00 | −61,00 | +3,00 |
| MEM | V3B | misma | 2 | +42,00 | +42,00 | 0,00 |
| MEM | V3B | nueva | 11 | −48,48 | 0,00 | −48,48 |
| MEM | V3B | omitida | 5 | 0,00 | +90,00 | −90,00 |

| Método | Punto medio | Coste de horquilla | Comisiones | Neto | Peor fecha | Subyacente |
| --- | --- | --- | --- | --- | --- | --- |
| V3 | +69,00 | −59,00 | −22,00 | −12,00 | 2023-07-05 | META |
| V3 + valoración | +133,50 | −46,50 | −16,00 | +71,00 | 2023-10-26 | META |
| Selección dinámica | +213,68 | −82,54 | −38,00 | +93,14 | 2023-07-05 | META |
| Dinámica + rechazadas | −2,83 | −33,65 | −28,00 | −64,48 | 2023-06-06 | META |

## Qué aprendió el modelo

Entrenamiento inicial común con 3607 observaciones de 2021. Ajustes trimestrales, sin resultados del trimestre en curso. BASE añade solo sus propias decisiones operadas. MEM registra también 249 resultados alternativos sin contabilizarlos como ganancias. Al último ajuste habían entrado 237 observaciones adicionales en MEM, incluidas las elegidas. Se pondera cada sesión por igual. En total hay 263 alternativas observables repartidas entre 54 fechas y 13 cambios de decisión efectiva.

| Año | Fechas | Alternativas | Error cuadrático BASE | Error MEM | Brier BASE | Brier MEM |
| --- | --- | --- | --- | --- | --- | --- |
| 2022 | 26 | 127 | 0.0467732 | 0.0452001 | 0.0445197 | 0.0447461 |
| 2023 | 28 | 136 | 0.0458089 | 0.0472240 | 0.0316500 | 0.0312320 |

Menor es mejor. El error corresponde a retorno neto sobre capital unitario y el Brier a pérdida de al menos el 50 % de ese capital. Diferencia MEM menos BASE de −157,62 USD, intervalo descriptivo del 95 % de −650,62 a +336,53. Son 10.000 remuestreos pareados de los 24 meses completos, con meses en cero. Los desenlaces dentro de un día están correlacionados.

| Método | Contra | Diferencia | Límite inferior | Límite superior |
| --- | --- | --- | --- | --- |
| BASE | V3 | +105,14 | −397,12 | +667,26 |
| BASE | V3B | +22,14 | −520,12 | +630,00 |
| BASE | CASH | +93,14 | −425,00 | +672,17 |
| BASE | E | +580,14 | −127,13 | +1344,03 |
| MEM | BASE | −157,62 | −650,62 | +336,53 |
| MEM | V3 | −52,48 | −515,90 | +444,17 |
| MEM | V3B | −135,48 | −556,44 | +337,88 |
| MEM | CASH | −64,48 | −432,52 | +357,23 |
| MEM | E | +422,52 | −452,22 | +1300,32 |

## Controles por instrumento

Corridas independientes de comprobación. No se suman ni se elige retrospectivamente al ganador. En tres fechas el contrato ATM coincidió con el ITM y el selector lo consideró una sola vez. Las 46 simulaciones sobre una acción dejaron 1,04 USD tras la horquilla y antes de 92 USD en comisiones. El supuesto de una unidad por instrumento limita la interpretación de la comparación.

| Método | N | Ganadas | 2022 | 2023 | Neto | Peor | Estrés | Sin la mejor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Una acción | 46 | 2 | −40,48 | −50,48 | −90,96 | −4,21 | −184,09 | −91,16 |
| 0DTE ATM | 36 | 13 | −454,00 | +55,00 | −399,00 | −135,00 | −583,50 | −522,00 |
| 0DTE ITM | 23 | 9 | −438,00 | −149,00 | −587,00 | −156,00 | −794,00 | −719,00 |
| Semanal ATM | 53 | 23 | −637,00 | −27,00 | −664,00 | −197,00 | −1057,50 | −817,00 |
| Vertical débito | 54 | 9 | −422,00 | −338,00 | −760,00 | −53,00 | −1506,00 | −779,00 |
| Vertical crédito | 54 | 11 | −405,00 | −318,00 | −723,00 | −60,00 | −1456,00 | −741,00 |

## Trazabilidad QC LEAN

| Prueba | Proyecto | Backtest | Órdenes | Unidades finales |
| --- | --- | --- | --- | --- |
| BASE | 41778065 | [b2977485f7ba1ce37ccc062540edd91a](https://www.quantconnect.com/project/41778065/b2977485f7ba1ce37ccc062540edd91a) | 38 | 0 |
| MEM | 41779533 | [51a2e08dd0bb7583644377da3e185f39](https://www.quantconnect.com/project/41779533/51a2e08dd0bb7583644377da3e185f39) | 28 | 0 |
| SUB | 41779617 | [686cb3c93884c73a978977afe1a209bc](https://www.quantconnect.com/project/41779617/686cb3c93884c73a978977afe1a209bc) | 92 | 0 |
| ATM | 41779657 | [193bd1da900ca637756c4b18825fe9a1](https://www.quantconnect.com/project/41779657/193bd1da900ca637756c4b18825fe9a1) | 72 | 0 |
| ITM | 41779704 | [4e30d31ba07d898a348a4423069ff9b6](https://www.quantconnect.com/project/41779704/4e30d31ba07d898a348a4423069ff9b6) | 46 | 0 |
| SEM | 41779750 | [5c0e4a0510ddc7c3f5a79e07a5c3e53e](https://www.quantconnect.com/project/41779750/5c0e4a0510ddc7c3f5a79e07a5c3e53e) | 106 | 0 |
| DEB | 41779816 | [11d2a2f7d7666df03137877c71a78cca](https://www.quantconnect.com/project/41779816/11d2a2f7d7666df03137877c71a78cca) | 216 | 0 |
| CRE | 41779865 | [ff63c1beec2ba4515d75f064ff6bdb69](https://www.quantconnect.com/project/41779865/ff63c1beec2ba4515d75f064ff6bdb69) | 216 | 0 |

Las 814 órdenes simuladas se reconstruyeron por pata, fecha, cantidad, cotización y comisión. Cero posiciones finales, sin imputar salidas. Ver [conciliación](conciliacion.csv), [operaciones](operaciones.csv), [resumen por instrumento](por_instrumento.csv), [series mensuales](mensual.csv) e [identificadores y hashes](corridas.csv).
