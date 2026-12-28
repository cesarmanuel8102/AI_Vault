# Matrix · igualar la exposición y separar el aprendizaje

Ensayo retrospectivo 2022–2023, 501 sesiones, 63 señales H123M, 54 que pasan el filtro original E. Cada cartera comienza con 10.000 USD. Todos los importes son dólares acumulados en dos años. El efectivo rinde cero por supuesto y no tiene operación perdedora. Los costes son simulados. No corresponde a una cuenta real ni a una validación en fechas nuevas.

| Método | Operaciones | Ganadas | 2022 | 2023 | Neto | Peor | Δ vs V3+B | Estrés | Estrés por contrato | Sin mejor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V3 | 11 | 7 | +90,00 | −102,00 | −12,00 | −97,00 | −83,00 | −93,00 | −93,00 | −70,00 |
| V3B | 8 | 6 | +91,00 | −20,00 | +71,00 | −62,00 | 0,00 | +8,50 | +8,50 | +13,00 |
| BASE | 19 | 10 | −141,00 | +234,14 | +93,14 | −97,00 | +22,14 | −27,40 | −27,40 | −59,86 |
| MEM | 14 | 3 | −20,24 | −44,24 | −64,48 | −97,00 | −135,48 | −126,13 | −126,13 | −217,48 |
| CASH | 0 | 0 | 0,00 | 0,00 | 0,00 | — | −71,00 | 0,00 | 0,00 | 0,00 |
| EQ | 10 | 5 | −20,00 | −21,00 | −41,00 | −108,00 | −112,00 | −120,00 | −128,00 | −194,00 |
| FAM | 15 | 10 | +38,00 | +104,00 | +142,00 | −97,00 | +71,00 | +41,50 | +41,50 | −11,00 |
| MIX | 15 | 10 | +38,00 | +70,00 | +108,00 | −108,00 | +37,00 | +2,50 | −5,50 | −45,00 |

V3B es la intersección de las ocho operaciones de V3 que pasaron el filtro de valoración, reconstruida a partir de pruebas anteriores. BASE corresponde al antiguo selector que aprendía solo de operaciones ejecutadas. MEM es el control del experimento factorial y aprende también de las rechazadas. EQ cambia respecto de MEM el tamaño y la factibilidad, FAM separa el modelo en seis familias y MIX aplica ambos cambios. Mismos datos y objetivo de predicción en los tres casos. Ver [protocolo previo](../PROTOCOLO.md).

Cumplen todos los criterios económicos escritos antes de correr las pruebas: ninguna variante nueva. El protocolo exige superar V3, V3B y efectivo en cada año y bajo estrés, al menos 12 entradas y beneficio sin la mejor operación.

## Lectura de los resultados

La separación por familia con una unidad (FAM) mejora el neto frente al aprendizaje conjunto en 206,48 USD. De los 142 USD finales, 123 proceden de siete opciones ATM del día y 19 de ocho semanales. En estrés esos grupos dejan 94 USD y −52,50 USD. Son desgloses posteriores a la medición. La operación del 2 de febrero de 2023 en META aportó 153 USD por sí sola. La mayor pérdida individual fue de 97 USD tanto el 6 de junio como el 5 de julio de 2023 en META.

El modelo por familia reduce el error cuadrático del retorno unitario frente a MEM en un 5,54 % en 2022 y un 2,67 % en 2023. El Brier para pérdidas grandes disminuye un 4,52 % y un 2,87 %, respectivamente. Son reducciones relativas de error, no puntos de acierto ni probabilidades de ganar dinero.

La variante de exposición equivalente con modelo conjunto (EQ) obtuvo 38 USD al punto medio. La horquilla consumió 57 y las comisiones otros 22. El vertical de crédito de SPY del 10 de agosto de 2023, con dos unidades, perdió 108 USD netos. Las otras nueve entradas fueron de una unidad cada una.

En la combinación MIX, 14 operaciones son idénticas a FAM. La única diferencia fue SPY el 10 de agosto de 2023. Una call ATM 0DTE de 98 USD de prima perdió 74 USD. Dos verticales semanales de crédito con 686 USD de pérdida contractual máxima conjunta perdieron 108 USD. La sensibilidad inicial era 48,34 frente a 45,75 acciones equivalentes. La similitud de delta no igualó el riesgo de pérdida. La comparación entre ambas variantes depende de esa única sustitución.

FAM obtuvo 71 USD más que V3B y sufrió una peor pérdida individual 35 USD mayor. El intervalo pareado mensual de esa diferencia económica va de aproximadamente −406 a +636 USD. La incertidumbre abarca ambos signos. La evidencia permite priorizar FAM para una prueba fuera de muestra, manteniendo V3B como control y sin sustituirlo en operación.

## ¿Qué exposición se consiguió?

La delta firmada agregada equivale aproximadamente al número de acciones sensibles al mismo movimiento pequeño. Se usa el punto medio para estimarla y las puntas para operar. El objetivo es la opción original en cada fecha. La banda relativa ±20 % se exige al seleccionar y al ejecutar. No iguala gamma, vega, pérdida extrema o liquidez. En acciones el techo nominal anterior puede impedir el tamaño equivalente y en opciones la indivisibilidad puede eliminar alternativas enteras.

A las 10:31 hay 264 alternativas con datos y coste unitario admisible en fechas que superaron E a las 10:31. De ellas 161 caben en la banda y los límites. En las 54 fechas confirmadas de E, 54 tienen al menos una alternativa dimensionable a las 10:31. La cantidad se congela y se comprueba de nuevo a las 10:32. Las 46 alternativas en acciones habrían requerido al menos 3.760,78 USD de nocional para entrar en la banda, frente a un tope máximo de 942 USD. Las 21 alternativas ITM restantes no entraron en la banda con contratos enteros. Por eso se prueba a la vez un cambio de tamaño y de elegibilidad. La tabla de disponibilidad cuenta opciones de elección, no operaciones independientes. La columna band indica imposibilidad por indivisibilidad, cap por capital o exposición, depth por tamaño de cotización, delta y target por sensibilidad no verificable, ok por admisibilidad.

| inst | band | cap | depth | ok |
| --- | --- | --- | --- | --- |
| ATM | 0 | 0 | 0 | 36 |
| CRE | 0 | 15 | 4 | 35 |
| DEB | 0 | 10 | 7 | 37 |
| ITM | 21 | 0 | 0 | 0 |
| SEM | 0 | 0 | 0 | 53 |
| SUB | 0 | 46 | 0 | 0 |

| Método | Entradas | Varias unidades | Selecciones | Fallos al entrar | Retrasos | Órdenes | Unidades finales |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EQ | 10 | 1 | 10 | 0 | 0 | 22 | 0 |
| FAM | 15 | 0 | 15 | 0 | 0 | 30 | 0 |
| MIX | 15 | 1 | 15 | 0 | 0 | 32 | 0 |

| metodo | inst | entradas | unidades | neto | peor |
| --- | --- | --- | --- | --- | --- |
| EQ | ATM | 1 | 1 | +38,00 | +38,00 |
| EQ | CRE | 1 | 2 | −108,00 | −108,00 |
| EQ | SEM | 8 | 8 | +29,00 | −97,00 |
| FAM | ATM | 7 | 7 | +123,00 | −74,00 |
| FAM | SEM | 8 | 8 | +19,00 | −97,00 |
| MIX | ATM | 6 | 6 | +197,00 | −65,00 |
| MIX | CRE | 1 | 2 | −108,00 | −108,00 |
| MIX | SEM | 8 | 8 | +19,00 | −97,00 |

Compras al ask y ventas al bid del minuto, con un dólar por orden y pata. El estrés añade otra comisión y media horquilla en cada extremo. La columna adicional de estrés cobra dos dólares por contrato por pata y extremo en vez de dos por orden, con la misma penalización de horquilla. La simulación no garantiza ejecución simultánea ni préstamo de títulos para cortos. Peor significa el mínimo neto de una posición cerrada completa, no drawdown de cartera.

## Aprendizaje y atribución

El error cuadrático (mse) se refiere al retorno neto por capital unitario y el Brier a la probabilidad de perder al menos la mitad. Menor es mejor. Se entrena en 2021 y se reajusta trimestralmente con observaciones ya cerradas, dando igual peso a cada fecha. Los desenlaces de las rechazadas no son ganancias. Se contrasta sobre 263 alternativas que comparten solo 54 fechas. FAM y MIX tienen el mismo pronóstico por unidad, al igual que MEM y EQ.

| metodo | anio | dias | n | mse | brier |
| --- | --- | --- | --- | --- | --- |
| BASE | 2022 | 26 | 127 | 0.0467732 | 0.0445197 |
| BASE | 2023 | 28 | 136 | 0.0458089 | 0.03165 |
| MEM | 2022 | 26 | 127 | 0.0452001 | 0.0447461 |
| MEM | 2023 | 28 | 136 | 0.047224 | 0.031232 |
| EQ | 2022 | 26 | 127 | 0.0452001 | 0.0447461 |
| EQ | 2023 | 28 | 136 | 0.047224 | 0.031232 |
| FAM | 2022 | 26 | 127 | 0.0426966 | 0.0427233 |
| FAM | 2023 | 28 | 136 | 0.0459617 | 0.0303343 |
| MIX | 2022 | 26 | 127 | 0.0426966 | 0.0427233 |
| MIX | 2023 | 28 | 136 | 0.0459617 | 0.0303343 |

Se cumple la mejora simultánea exigida en ambos errores y años: sí. Para medir el aprendizaje familiar a igual tamaño se compara FAM con MEM y MIX con EQ. Para medir el tamaño, EQ con MEM y MIX con FAM. Diferencias netas e intervalos descriptivos del 95 % por 10.000 remuestreos emparejados de los 24 meses completos.

| metodo | contra | delta | inf | sup |
| --- | --- | --- | --- | --- |
| EQ | V3B | −112,00 | −497,00 | +340,02 |
| EQ | MEM | +23,48 | −110,84 | +176,57 |
| EQ | CASH | −41,00 | −370,00 | +363,00 |
| EQ | BASE | −134,14 | −557,54 | +317,60 |
| FAM | V3B | +71,00 | −406,02 | +636,02 |
| FAM | MEM | +206,48 | −125,22 | +515,20 |
| FAM | CASH | +142,00 | −333,02 | +693,02 |
| FAM | BASE | +48,86 | −302,42 | +413,88 |
| MIX | V3B | +37,00 | −448,00 | +603,00 |
| MIX | MEM | +172,48 | −135,76 | +439,99 |
| MIX | CASH | +108,00 | −369,00 | +669,02 |
| MIX | BASE | +14,86 | −363,14 | +402,77 |
| MIX | EQ | +149,00 | −151,00 | +404,00 |
| MIX | FAM | −34,00 | −102,00 | 0,00 |

| metodo | contra | tipo | n | delta |
| --- | --- | --- | --- | --- |
| EQ | MEM | igual | 5 | 0,00 |
| EQ | MEM | omision | 4 | +3,83 |
| EQ | MEM | sustitucion | 5 | +19,65 |
| EQ | V3B | adicion | 7 | −25,00 |
| EQ | V3B | igual | 2 | 0,00 |
| EQ | V3B | omision | 5 | −90,00 |
| EQ | V3B | sustitucion | 1 | +3,00 |
| FAM | MEM | adicion | 6 | +83,00 |
| FAM | MEM | igual | 5 | 0,00 |
| FAM | MEM | omision | 5 | +6,29 |
| FAM | MEM | sustitucion | 4 | +117,19 |
| FAM | V3B | adicion | 11 | +100,00 |
| FAM | V3B | igual | 3 | 0,00 |
| FAM | V3B | omision | 4 | −32,00 |
| FAM | V3B | sustitucion | 1 | +3,00 |
| MIX | EQ | adicion | 6 | +83,00 |
| MIX | EQ | igual | 6 | 0,00 |
| MIX | EQ | omision | 1 | +42,00 |
| MIX | EQ | sustitucion | 3 | +24,00 |
| MIX | FAM | igual | 14 | 0,00 |
| MIX | FAM | sustitucion | 1 | −34,00 |
| MIX | MEM | adicion | 6 | +83,00 |
| MIX | MEM | igual | 5 | 0,00 |
| MIX | MEM | omision | 5 | +6,29 |
| MIX | MEM | sustitucion | 4 | +83,19 |
| MIX | V3B | adicion | 11 | +66,00 |
| MIX | V3B | igual | 3 | 0,00 |
| MIX | V3B | omision | 4 | −32,00 |
| MIX | V3B | sustitucion | 1 | +3,00 |

## Evidencia

* EQ · proyecto 41781368 · [27d3f06570b36d37673a4b86dce3605e](https://www.quantconnect.com/project/41781368/27d3f06570b36d37673a4b86dce3605e)
* FAM · proyecto 41782474 · [b8eb15f5d5bb9818c5884f82cd3338c4](https://www.quantconnect.com/project/41782474/b8eb15f5d5bb9818c5884f82cd3338c4)
* MIX · proyecto 41782542 · [e0829da91ccd4cc7936a40a09d0267f4](https://www.quantconnect.com/project/41782542/e0829da91ccd4cc7936a40a09d0267f4)
* MEM · proyecto 41779533 · [51a2e08dd0bb7583644377da3e185f39](https://www.quantconnect.com/project/41779533/51a2e08dd0bb7583644377da3e185f39)
* BASE · proyecto 41778065 · [b2977485f7ba1ce37ccc062540edd91a](https://www.quantconnect.com/project/41778065/b2977485f7ba1ce37ccc062540edd91a)
* V3 · proyecto 41772393 · [848c4ac970751fa85812cb925205b502](https://www.quantconnect.com/project/41772393/848c4ac970751fa85812cb925205b502)
* VAL · proyecto 41775993 · [7688369b281253288d6d75fbe0c1d158](https://www.quantconnect.com/project/41775993/7688369b281253288d6d75fbe0c1d158)

[Órdenes agrupadas por operación](operaciones.csv) · [Decisiones y delta](decisiones.csv) · [Alternativas](equivalencia.csv) · [Atribución](cambios.csv) · [Meses](mensual.csv) · [Ejecuciones y hashes](corridas.csv)
