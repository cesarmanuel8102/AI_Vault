# Matrix V15 · decisión, predicción y ejecución de opciones 0DTE

29/12/2026. Histórico exploratorio reutilizado, 749 sesiones de evaluación de enero de 2024 al 24/12/2026. Una cuenta simulada de 10.000 USD por regla, una entrada diaria como máximo, un contrato. Efectivo sin intereses. Importes netos en USD sin anualizar. El entrenamiento anterior de V4 no entra en el P&L mostrado.

## Veredicto

Ninguna máscara supera el criterio conjunto de promoción en ambos universos. No hay validación prospectiva. Las mejoras históricas aisladas requieren una muestra sin explorar.

Las cuatro reglas juntas, RQAP, dejan +1.493 USD en 49 operaciones frente a +1.589 en 63 de V14-E. La tasa de acierto sube del 49,21 % al 55,10 % y la peor pérdida pasa de 168 a 188 USD. La caída máxima por cierres baja de 427 a 268 USD. Sin NVDA el neto se reduce de 951 a 797 USD. En 2026 RQAP mejora de +54 a +194 USD y sin NVDA pasa de −27 a +84. En 2025 pierde 160 USD de ventaja frente a la referencia en ambos universos.

QAP fue la mejor de las 15 variantes principales por neto con NVDA. Sobre V14-E aporta +221 USD con intervalo descriptivo del 95 % [−270, +667]. Las tres compras nuevas fueron calls de NVDA (+88, +69 y +60). Retirar otras operaciones restó 5 USD y los cambios de hora aportaron 9. Sin NVDA quedan +6 USD de ventaja [−406, +349]. La contribución cambia con el universo. En ese subconjunto QAP sacrifica 127 USD de calls y aporta 133 USD adicionales de puts.

El filtro R no vetó ninguna compra del Scanner original, donde se había localizado el principal deterioro. Usado solo, R eliminó siete rescates con saldo conjunto positivo de 387 USD. Usado sobre QAP bloqueó únicamente tres ganadoras por 317 USD, una put de QQQ el 10/03/2025 (+160) y dos calls de NVDA el 14/11/2025 y 06/02/2026 (+88 y +69). El diagnóstico de régimen queda abierto. Este diseño concreto no resolvió el deterioro de la base.

A38 fue el control de mayor neto de la comparación, +1.813 USD. Adelantar la decisión y conservar la ejecución a las 10:38 mejora en 256 USD la alternativa de comprar a las 10:36 con esa señal, y en 255 sin NVDA. Frente a V14-E la diferencia de A38 es +224 con NVDA y −4 sin ella. El control no acredita una mejora generalizable.

En dirección, RQAP mejora al clasificar puts y empeora al clasificar calls. Parte de la mejora de las puts se pierde al medir rentabilidad neta del contrato a las 10:41. El intervalo económico predictivo de puts abarca cero en ambos universos. No se recomienda sustituir todavía V14-E. Las filas QAP y A38 se resaltan después de medir y no constituyen nuevas reglas confirmadas.


## Qué se probó

V14-E compra las entradas técnicas del Scanner a las 10:32. Para las descartadas exige avance y volumen en cinco minutos, después compra a las 10:38 si se revalida. El universo V4 y el sentido de cada operación se mantienen. Al excluir NVDA se retiran los días de su selección y sus ejemplos de las regresiones nuevas. Los ETF pueden seguir expuestos indirectamente.

R exige previsión positiva con volatilidad histórica de SPY, sentido e interacción. Se estima con datos anteriores en dos grupos independientes, Scanner y rescates. Antes de reunir 20 ejemplos y cinco del lado pertinente se conserva la decisión de referencia. Q exige eficiencia direccional ≥0,50. A confirma en tres minutos y compra a las 10:36. P requiere que el ask mejore un centavo dentro de los dos minutos siguientes y omite la operación si no se cumple. Q, A y P se aplican solo a rescates. Cada máscara combina las letras presentes. Ver PROTOCOLO.md para las reglas y COMITE_V15.md para las objeciones.

Compras al ask y ventas al bid. Salida H3 por avance del subyacente de una desviación horaria respecto a la compra efectiva, bid desde el minuto siguiente o desde las 11:32. Se descuenta 1 USD por lado. Estrés descuenta otros 2 y media horquilla por cada lado. DD es la caída máxima por cierres. P detecta un precio admisible en cotizaciones de minuto. No simula prioridad de cola. La columna de acierto mide operaciones con P&L neto estrictamente positivo.

### Dos medidas de predicción

No se cambia de call a put. Se mide la selección de oportunidades con cada dirección. Cada política deja una decisión binaria de entrar o pasar antes de las 10:41. Sobre exactamente las mismas filas por objetivo, se contrasta con el avance firmado del subyacente entre las 10:41 y las 11:32 y, por separado, con el neto de la opción al ask común de las 10:41 con H3. Las etiquetas sin dato se excluyen por igual. El ejercicio mide información residual desde las 10:41, incluso si una entrada anterior ya salió. No mide el acierto de un pronóstico emitido a las 10:31 ni el beneficio de una compra a esa hora.

Exactitud equilibrada = promedio de la fracción de ganadoras admitidas y la fracción de no ganadoras descartadas, o sus equivalentes direccionales. Una política constante da 50 %. Se muestran variaciones en puntos porcentuales frente a V14-E. Las tasas de acierto de las compras reales del simulador se dan aparte. Intervalos predictivos descriptivos sin ajuste adicional de multiplicidad.

## Con NVDA

163 oportunidades V4. 42 del Scanner y 121 descartadas. De las descartadas, 7 confirman a tres minutos y no a cinco. 8 confirman solo a cinco. La señal tardía no constituye la etiqueta de rentabilidad.

| Cartera | Op. | Acierto | Neto | Δ vs V14-E | Peor | DD | Estrés | Scanner | Rescates |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V14-E | 63 | 49,21% | +1 589 | +0 | -168 | -427 | +1 291 | +1 117 | +472 |
| R | 56 | 48,21% | +1 202 | -387 | -168 | -353 | +933 | +1 117 | +85 |
| Q | 50 | 50,00% | +1 396 | -193 | -153 | -353 | +1 153 | +1 117 | +279 |
| A | 62 | 51,61% | +1 557 | -32 | -204 | -330 | +1 255,50 | +1 117 | +440 |
| P | 57 | 49,12% | +1 419 | -170 | -153 | -419 | +1 148 | +1 117 | +302 |
| RQAP | 49 | 55,10% | +1 493 | -96 | -188 | -268 | +1 246 | +1 117 | +376 |
| RQ | 47 | 48,94% | +1 236 | -353 | -153 | -353 | +1 005 | +1 117 | +119 |
| RA | 57 | 49,12% | +1 315 | -274 | -204 | -330 | +1 036,50 | +1 117 | +198 |
| QA | 55 | 52,73% | +1 523 | -66 | -204 | -268 | +1 253 | +1 117 | +406 |
| RQA | 52 | 51,92% | +1 390 | -199 | -204 | -268 | +1 133 | +1 117 | +273 |
| RP | 52 | 48,08% | +1 201 | -388 | -153 | -348 | +950,50 | +1 117 | +84 |
| QP | 48 | 50,00% | +1 388 | -201 | -153 | -348 | +1 154 | +1 117 | +271 |
| RQP | 45 | 48,89% | +1 254 | -335 | -153 | -348 | +1 032 | +1 117 | +137 |
| AP | 56 | 55,36% | +1 767 | +178 | -188 | -320 | +1 490,50 | +1 117 | +650 |
| RAP | 52 | 51,92% | +1 336 | -253 | -188 | -320 | +1 078,50 | +1 117 | +219 |
| QAP | 52 | 57,69% | +1 810 | +221 | -188 | -268 | +1 549 | +1 117 | +693 |

| Regla | Calls op. | Acierto | Neto | Puts op. | Acierto | Neto | 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V14-E | 21 | 42,86% | +432 | 42 | 52,38% | +1 157 | +356 | +1 179 | +54 |
| R | 17 | 35,29% | +131 | 39 | 53,85% | +1 071 | +206 | +1 019 | -23 |
| Q | 19 | 36,84% | +131 | 31 | 58,06% | +1 265 | +43 | +1 179 | +174 |
| A | 20 | 45,00% | +386 | 42 | 54,76% | +1 171 | +255 | +1 191 | +111 |
| P | 18 | 38,89% | +292 | 39 | 53,85% | +1 127 | +119 | +1 153 | +147 |
| RQAP | 17 | 41,18% | +211 | 32 | 62,50% | +1 282 | +280 | +1 019 | +194 |
| QAP | 19 | 47,37% | +368 | 33 | 63,64% | +1 442 | +280 | +1 267 | +263 |
| A38 | 21 | 47,62% | +556 | 40 | 55,00% | +1 257 | +252 | +1 446 | +115 |

### Avance direccional · exactitud equilibrada y diferencia

Cobertura común, 62 de 62 calls, 101 de 101 puts.

| Regla | Calls | Δ pp | IC 95% Δ | Puts | Δ pp | IC 95% Δ |
| --- | --- | --- | --- | --- | --- | --- |
| V14-E | 61,34% | +0 | [+0, +0] | 48,76% | +0 | [+0, +0] |
| R | 55,46% | -5,88 | [-12,07, -1,35] | 49,84% | +1,08 | [-2,13, +4,44] |
| Q | 58,40% | -2,94 | [-7,35, +0] | 50,08% | +1,31 | [-3,82, +6,58] |
| A | 59,87% | -1,47 | [-8,93, +4,69] | 52,73% | +3,96 | [-1,17, +9,92] |
| P | 60,19% | -1,16 | [-6,58, +4,35] | 49,84% | +1,08 | [-2,13, +4,76] |
| RQAP | 55,46% | -5,88 | [-13,33, +0] | 55,00% | +6,24 | [+0,12, +12,71] |
| QAP | 58,40% | -2,94 | [-10,87, +3,85] | 53,98% | +5,22 | [-0,72, +11,61] |
| A38 | 61,34% | +0 | [-6,45, +5,68] | 52,79% | +4,02 | [-0,23, +9,26] |

### Opción rentable a precio común · exactitud equilibrada y diferencia

Cobertura común, 51 de 62 calls, 90 de 101 puts.

| Regla | Calls | Δ pp | IC 95% Δ | Puts | Δ pp | IC 95% Δ |
| --- | --- | --- | --- | --- | --- | --- |
| V14-E | 53,21% | +0 | [+0, +0] | 49,19% | +0 | [+0, +0] |
| R | 44,12% | -9,09 | [-18,18, -2,17] | 47,52% | -1,67 | [-6,25, +1,92] |
| Q | 48,67% | -4,55 | [-10,87, +0] | 48,38% | -0,81 | [-6,44, +4,59] |
| A | 50,94% | -2,27 | [-14,29, +7,14] | 51,47% | +2,28 | [-3,06, +8,15] |
| P | 54,39% | +1,18 | [-5,88, +8] | 49,80% | +0,61 | [-3,32, +4,26] |
| RQAP | 48,12% | -5,09 | [-16,53, +5,08] | 51,97% | +2,78 | [-3,95, +9,32] |
| QAP | 52,66% | -0,55 | [-12,86, +10] | 53,29% | +4,10 | [-2,14, +10,26] |
| A38 | 53,21% | +0 | [-10,42, +8,70] | 53,39% | +4,20 | [+0, +9,48] |

| Regla | Nuevas | Retiradas | Cambio de hora | Δ por nuevas | Δ por retiro | Δ por hora | IC 95% Δ total | Límite simultáneo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R | 0 | 7 | 0 | +0 | -387 | +0 | [-935, +74] | -1 386,33 |
| Q | 0 | 13 | 0 | +0 | -193 | +0 | [-816, +317,02] | -1 283,67 |
| A | 7 | 8 | 13 | +389 | -253 | -168 | [-860, +747] | -1 401 |
| P | 0 | 6 | 15 | +0 | -203 | +33 | [-615, +173] | -953,67 |
| RQAP | 1 | 15 | 5 | +60 | -165 | +9 | [-719, +447] | -1 165,67 |
| QAP | 3 | 14 | 5 | +217 | -5 | +9 | [-270, +667] | -616,33 |
| A38 | 5 | 7 | 0 | +327 | -103 | +0 | [-239,03, +730] | -491,67 |

### Controles

D usa solo sentido y DV añade volatilidad sin interacción. W36 y W38 esperan sin confirmación. A38 y QA38 fijan la señal de tres minutos pero mantienen la compra a las 10:38. E39, E40, A37 y A38alt esperan uno o dos minutos tras la elegibilidad inicial. Un control puede omitir contratos sin revalidación.

| Control | Op. | Neto | Estrés | Peor |
| --- | --- | --- | --- | --- |
| D | 58 | +1 290 | +1 013 | -168 |
| DV | 56 | +1 202 | +933 | -168 |
| W36 | 146 | +1 779 | +1 099,50 | -204 |
| W38 | 143 | +1 367 | +710 | -187 |
| A38 | 61 | +1 813 | +1 518,50 | -168 |
| QA38 | 55 | +1 757 | +1 485,50 | -168 |
| E39 | 63 | +1 597 | +1 299 | -153 |
| E40 | 63 | +1 626 | +1 327,50 | -153 |
| A37 | 62 | +1 457 | +1 155,50 | -188 |
| A38alt | 60 | +1 663 | +1 373 | -168 |

## Sin NVDA

104 oportunidades V4. 28 del Scanner y 76 descartadas. De las descartadas, 4 confirman a tres minutos y no a cinco. 2 confirman solo a cinco. La señal tardía no constituye la etiqueta de rentabilidad.

| Cartera | Op. | Acierto | Neto | Δ vs V14-E | Peor | DD | Estrés | Scanner | Rescates |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V14-E | 40 | 45,00% | +951 | +0 | -168 | -245 | +748 | +648 | +303 |
| R | 39 | 43,59% | +791 | -160 | -168 | -245 | +593 | +648 | +143 |
| Q | 33 | 45,45% | +905 | -46 | -153 | -252 | +727,50 | +648 | +257 |
| A | 41 | 41,46% | +692 | -259 | -204 | -255 | +481 | +648 | +44 |
| P | 36 | 44,44% | +739 | -212 | -153 | -240 | +549,50 | +648 | +91 |
| RQAP | 31 | 48,39% | +797 | -154 | -188 | -205 | +627 | +648 | +149 |
| RQ | 32 | 43,75% | +745 | -206 | -153 | -252 | +572,50 | +648 | +97 |
| RA | 39 | 41,03% | +653 | -298 | -204 | -255 | +451 | +648 | +5 |
| QA | 35 | 42,86% | +662 | -289 | -204 | -205 | +477,50 | +648 | +14 |
| RQA | 34 | 44,12% | +728 | -223 | -204 | -205 | +547,50 | +648 | +80 |
| RP | 35 | 42,86% | +610 | -341 | -153 | -240 | +425,50 | +648 | -38 |
| QP | 32 | 46,88% | +914 | -37 | -153 | -240 | +739,50 | +648 | +266 |
| RQP | 31 | 45,16% | +785 | -166 | -153 | -240 | +615,50 | +648 | +137 |
| AP | 36 | 47,22% | +914 | -37 | -188 | -291 | +723,50 | +648 | +266 |
| RAP | 34 | 44,12% | +640 | -311 | -188 | -291 | +459,50 | +648 | -8 |
| QAP | 32 | 50,00% | +957 | +6 | -188 | -205 | +782 | +648 | +309 |

| Regla | Calls op. | Acierto | Neto | Puts op. | Acierto | Neto | 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V14-E | 10 | 40,00% | +335 | 30 | 46,67% | +616 | +327 | +651 | -27 |
| R | 10 | 40,00% | +335 | 29 | 44,83% | +456 | +327 | +491 | -27 |
| Q | 9 | 33,33% | +185 | 24 | 50,00% | +720 | +21 | +651 | +233 |
| A | 9 | 33,33% | +197 | 32 | 43,75% | +495 | +205 | +530 | -43 |
| P | 8 | 37,50% | +208 | 28 | 46,43% | +531 | +88 | +620 | +31 |
| RQAP | 8 | 37,50% | +208 | 23 | 52,17% | +589 | +222 | +491 | +84 |
| QAP | 8 | 37,50% | +208 | 24 | 54,17% | +749 | +222 | +651 | +84 |
| A38 | 10 | 40,00% | +335 | 30 | 46,67% | +612 | +191 | +783 | -27 |

### Avance direccional · exactitud equilibrada y diferencia

Cobertura común, 35 de 35 calls, 69 de 69 puts.

| Regla | Calls | Δ pp | IC 95% Δ | Puts | Δ pp | IC 95% Δ |
| --- | --- | --- | --- | --- | --- | --- |
| V14-E | 73,69% | +0 | [+0, +0] | 45,20% | +0 | [+0, +0] |
| R | 73,69% | +0 | [+0, +0] | 46,72% | +1,52 | [+0, +5] |
| Q | 70,75% | -2,94 | [-10, +0] | 48,48% | +3,28 | [-2,07, +8,75] |
| A | 70,75% | -2,94 | [-10, +0] | 47,98% | +2,78 | [-3,85, +10,51] |
| P | 67,81% | -5,88 | [-14,29, +0] | 48,23% | +3,03 | [+0, +7,81] |
| RQAP | 67,81% | -5,88 | [-14,29, +0] | 52,90% | +7,70 | [+0,22, +15,79] |
| QAP | 67,81% | -5,88 | [-14,29, +0] | 51,39% | +6,19 | [-0,93, +14,29] |
| A38 | 73,69% | +0 | [+0, +0] | 48,11% | +2,90 | [-2,56, +9,39] |

### Opción rentable a precio común · exactitud equilibrada y diferencia

Cobertura común, 24 de 35 calls, 58 de 69 puts.

| Regla | Calls | Δ pp | IC 95% Δ | Puts | Δ pp | IC 95% Δ |
| --- | --- | --- | --- | --- | --- | --- |
| V14-E | 62,50% | +0 | [+0, +0] | 43,79% | +0 | [+0, +0] |
| R | 62,50% | +0 | [+0, +0] | 41,61% | -2,17 | [-6,90, +0] |
| Q | 56,25% | -6,25 | [-20, +0] | 45,16% | +1,37 | [-4,75, +6,90] |
| A | 56,25% | -6,25 | [-20, +0] | 44,53% | +0,75 | [-6,35, +8,97] |
| P | 59,38% | -3,12 | [-18,75, +8,33] | 46,65% | +2,86 | [+0, +7,14] |
| RQAP | 59,38% | -3,12 | [-18,75, +8,33] | 46,58% | +2,80 | [-5,42, +11,25] |
| QAP | 59,38% | -3,12 | [-18,75, +8,33] | 48,76% | +4,97 | [-2,35, +12,77] |
| A38 | 62,50% | +0 | [+0, +0] | 47,39% | +3,60 | [-2,27, +10,94] |

| Regla | Nuevas | Retiradas | Cambio de hora | Δ por nuevas | Δ por retiro | Δ por hora | IC 95% Δ total | Límite simultáneo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R | 0 | 1 | 0 | +0 | -160 | +0 | [-480, +0] | -800 |
| Q | 0 | 7 | 0 | +0 | -46 | +0 | [-708, +564] | -1 190 |
| A | 4 | 3 | 9 | +138 | -206 | -191 | [-1 002, +423] | -1 492,33 |
| P | 0 | 4 | 8 | +0 | -183 | -29 | [-644, +102] | -974,33 |
| RQAP | 0 | 9 | 3 | +0 | -120 | -34 | [-682, +279] | -1 075,34 |
| QAP | 0 | 8 | 3 | +0 | +40 | -34 | [-406, +349,02] | -736 |
| A38 | 2 | 2 | 0 | +52 | -56 | +0 | [-312, +348] | -512 |

### Controles

D usa solo sentido y DV añade volatilidad sin interacción. W36 y W38 esperan sin confirmación. A38 y QA38 fijan la señal de tres minutos pero mantienen la compra a las 10:38. E39, E40, A37 y A38alt esperan uno o dos minutos tras la elegibilidad inicial. Un control puede omitir contratos sin revalidación.

| Control | Op. | Neto | Estrés | Peor |
| --- | --- | --- | --- | --- |
| D | 39 | +791 | +593 | -168 |
| DV | 39 | +791 | +593 | -168 |
| W36 | 89 | +437 | -18,50 | -204 |
| W38 | 87 | +371 | -67 | -187 |
| A38 | 40 | +947 | +743 | -168 |
| QA38 | 35 | +889 | +703,50 | -168 |
| E39 | 40 | +923 | +717 | -153 |
| E40 | 40 | +983 | +778 | -153 |
| A37 | 41 | +621 | +410,50 | -188 |
| A38alt | 39 | +797 | +597,50 | -168 |

## Procedencia y límites

[QC V15](https://www.quantconnect.com/project/41888488/43adeb9dd5c35a16ffa8bed853ce25b4) ejecutó la cartera completa RQAP con NVDA. 49 entradas y 49 cierres. Saldo $11,493.00, comisiones -$98.00, 0 pendientes y 0 inválidas. Las demás variantes son carteras paralelas calculadas dentro de LEAN con las mismas reglas de cotización. Se cotejaron los contratos de [V4](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) y [V14-E](https://www.quantconnect.com/project/41881844/0afc402abfe24f0196c726af96c63729), los flujos de V15, los pronósticos de régimen y los totales de 26 políticas en ambos universos.

Se remuestrean los mismos 36 meses completos o parciales en 50.000 réplicas emparejadas, incluyendo meses vacíos. Límite unilateral al 95 % con Bonferroni para 60 contrastes económicos. Esto no corrige la selección en versiones anteriores. La valoración depende de la calidad de las barras y del modelo de comisión. No se usó IBKR ni se cambió Day1.

Protocolo SHA-256 7124f0027d3f5fb569b157112a4131c5ba983dcfe8c2446c9475708bc71b74a2. Desde la raíz del paquete, ejecutar verificar.py, test15.py, auditar15.py, analisis15.py e informe15.py con Python 3.11, numpy y pandas. El paquete reproduce la auditoría y las tablas desde los datos derivados y órdenes. La regeneración desde datos originales requiere el entorno QC.
