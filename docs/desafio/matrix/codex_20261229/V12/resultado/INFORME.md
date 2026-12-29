# Matrix V12 · Elección, tamaño y salida de opciones 0DTE

**QuantConnect LEAN · 29/12/2026 · Cuenta inicial de 10.000 USD**

**Dictamen. Rechazar V12 combinada.** Dejó −178 USD con NVDA y −700 al excluirla del ajuste y la competición. Frente a V4 perdió 1.248 y 531 USD respectivamente. Con NVDA se generaron 332 ejecuciones simuladas en 119 operaciones de 166 contratos. El saldo final fue 9.822 USD. El drawdown nativo de LEAN alcanzó 23,5 %. Sin órdenes inválidas ni exposición final. Ninguno de los 64 contrastes presentó un límite inferior simultáneo positivo.

**El ranking A no identificó la mejor opción con suficiente fiabilidad.** Sólo añadió cinco operaciones netas. En 72 sustituciones donde ambas eran comprables, el cambio costó 368 USD. La aparente cercanía del neto con V4 se explica en parte porque las oportunidades originales que dejaron de ejecutarse perdían 392 USD. La prima acumulada aumentó de 22.798 a 36.356 USD. El neto por cada 100 USD de prima cayó de 4,69 a 2,93. Un modelo que estima el beneficio en dólares de una posición individual no necesariamente ordena bien varias alternativas simultáneas. Esta última explicación es una hipótesis.

**El tamaño B obtuvo el mayor neto, pero su ventaja es incierta.** Con NVDA duplicó 27 veces y añadió 366 USD a V4. El intervalo mensual del 95 % va de −1.046 a +1.777. En el 24,76 % de los controles aleatorios se igualó o superó ese incremento. El peor resultado se amplió hasta −388 USD en SPY el 05/02/2026. Al retirar NVDA se duplicaron 23 operaciones y el efecto de la segunda unidad fue −236. De ellas, las siete de SPY restaron 627. El cambio sin NVDA incluye la modificación de otras decisiones al reentrenar.

**C sacrificó beneficios a cambio de limitar la peor pérdida.** V11 relativa con cierre H3 dejó +716 y +327, mientras C obtuvo +646 y +198. La peor pérdida pasó de −194 a −153 con NVDA y a −182 sin ella. En la cartera completa bajó de 31 a 28 ganadoras. C mantuvo positivo el resultado en ambos universos con costes normales. En el universo sin NVDA bajo estrés pasó a −84.

**D activó muy pocas veces.** Solamente cuatro disparos prolongados, con diferencias de +5, −112, −5 y −35 USD. El 04/03/2025 la operación de SPY pasó de +100 a −12. No hay una muestra suficiente para establecer que la extensión tenga valor. Prolongar sin condición también redujo el neto con NVDA, de +1.070 a +1.051.

**Implicación para las skills.** La carencia más clara es la comparación entre candidatas. La primera investigación sugerida en [SKILLS.md](../SKILLS.md) consiste en exigir evidencia de ruptura y volumen y evaluar, a igual presupuesto, si cambia de forma provechosa el orden de la lista. Se trataría de una hipótesis nueva. V12 no ejecutó los kits ni permite atribuirles beneficios.

## Qué cambió

Se conservaron las jornadas donde V4 tenía una elección a las 10:31 ET. A las 10:32 se revalidan precio y liquidez. Si falla la elegida, la cuenta queda en efectivo sin buscar otra ese día. Mismo límite original de prima. El efectivo rinde cero. Los importes son netos acumulados en USD durante 749 sesiones entre el 02/01/2024 y el 24/12/2026. Cada contrato se compra al ask y se vende al bid de barra de minuto con un dólar de comisión por lado. Las primas desplegadas suman las compras realizadas, por lo que pueden superar el saldo de la cuenta.

El [comité adversarial](../COMITE.md) cuestionó si una selección diferente, más exposición o esperar por sistema podrían explicar los resultados. Locke propuso probar todas las combinaciones. El [protocolo](../PROTOCOLO.md) fija la prueba y las diferencias respecto de las sugerencias. El ranking se evalúa como elección efectiva por pronóstico en dólares. El segundo contrato se somete al límite de prima y a la liquidez observada en dos barras. Se conserva la simulación de órdenes de mercado de V4. Un precio límite real tendría riesgo de no ejecución.

- **A · Ranking.** Ordenar el conjunto disponible a las 10:31 por beneficio neto previsto V11-R, incluida la candidata del selector original. Se permite elegir otra a esa hora. El signo se usa como veto solo cuando está C.
- **B · Tamaño.** Una unidad por defecto. Dos si V11-R es positivo y supera el percentil 75 de las 20 previsiones anteriores de la selección original, con límite de prima y tamaño y volumen suficientes.
- **C · Entrada y salida.** Comprar solo si V11-R es positivo. A las 10:47, cuando el subyacente no ha avanzado y H3 aún no se ha activado, salir desde 10:48 si V10 relativa estima que mantener no aporta.
- **D · Prolongación.** Ante el primer disparo favorable H3, con ganancia liquidable, bid creciente, aceleración de la prima media y volumen estrictamente creciente en tres barras, esperar cinco minutos adicionales, como máximo hasta las 11:32. H3 por defecto usa el primer bid válido de la barra posterior al desplazamiento favorable de una desviación horaria desde la entrada o desde 11:32.

Las letras se combinan sin cambiar umbrales. V4 es la referencia sin modificaciones. V10R y V10 representan salida relativa y conjunta. V11R y V11 representan entrada relativa y conjunta con salida H3. Cjoint sustituye la salida de C por V10 conjunta. Ext prolonga todos los disparos hasta cinco minutos con el mismo tope. Se conserva el universo histórico original. Sin NVDA se omiten los días en que el selector la había elegido a las 10:31. Se retira también de la competición, los umbrales y los ajustes adicionales de V10 y V11. Esta exclusión no rehace el universo base ni elimina exposición indirecta en índices.

## Predicción y resultado económico

Acierto de compras es el porcentaje de operaciones cerradas con neto positivo. La exactitud de entrada cuenta compras y rechazos correctos respecto del signo de H3 entre elecciones revalidadas. AUC mide si la estimación ordena una ganadora por delante de una no ganadora, con 0,50 como azar. Para los métodos que compran todo, el pronóstico V11-R se observa en paralelo y no se atribuye al método original. El tamaño cambia dólares y la salida cambia resultados, sin generar por sí mismos una nueva predicción de entrada. Cambiar de candidato modifica la muestra de AUC. La discriminación entre opciones del mismo día se informa aparte.

## Con NVDA

| Regla | Operaciones | Contratos | Ganan | Acierto | Neto | Peor | Activo y día | Por 100 de prima | DD al cierre |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 163 | 163 | 71 | 43,6 % | +1.070 | −204 | AVGO 2024-12-13 | +4,69 | 5,61 % |
| V10R | 163 | 163 | 66 | 40,5 % | +1.029 | −153 | QQQ 2026-04-30 | +4,51 | 5,48 % |
| V10 | 163 | 163 | 65 | 39,9 % | +969 | −153 | QQQ 2026-04-30 | +4,25 | 6,12 % |
| V11R | 65 | 65 | 31 | 47,7 % | +716 | −194 | SPY 2026-02-05 | +5,84 | 6,31 % |
| V11 | 81 | 81 | 38 | 46,9 % | +458 | −194 | SPY 2026-02-05 | +3,61 | 4,71 % |
| A | 168 | 168 | 70 | 41,7 % | +1.066 | −262 | TSLA 2025-11-21 | +2,93 | 12,95 % |
| B | 163 | 190 | 71 | 43,6 % | +1.436 | −388 | SPY 2026-02-05 | +5,06 | 8,11 % |
| C | 65 | 65 | 28 | 43,1 % | +646 | −153 | QQQ 2026-04-30 | +5,27 | 5,52 % |
| D | 163 | 163 | 70 | 42,9 % | +923 | −204 | AVGO 2024-12-13 | +4,05 | 5,56 % |
| ABCD | 119 | 166 | 45 | 37,8 % | −178 | −440 | TSLA 2026-08-14 | −0,46 | 23,47 % |


| Decisión | Válidas | Exactitud entrada | AUC del puntaje | Media error USD |
|---|---:|---:|---:|---:|
| V4 | 163 | 43,6 % | — | — |
| V11R | 163 | 54,6 % | 0,557 | 66,46 |
| V11 | 163 | 53,4 % | 0,534 | 68,86 |
| A | 168 | 41,7 % | 0,476 | 122,46 |
| ABCD | 168 | 44,6 % | 0,476 | 122,46 |


Frente a las referencias. IC bilateral del 95 % de la diferencia frente a V4, por remuestreo de meses. El estrés suma otra media horquilla y un dólar por lado y contrato. La demora retrasa cada salida una barra con bid admisible.

| Variante | Δ V4 | Δ V10R | Δ V10 | Δ V11R | Δ V11 | IC Δ V4 | Neto estrés | Demora |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | −4 | +37 | +97 | +350 | +608 | −3.065,03 a +3.113,03 | −53,50 | +791 |
| B | +366 | +407 | +467 | +720 | +978 | −1.046,03 a +1.777 | +527,50 | +1.493 |
| C | −424 | −383 | −323 | −70 | +188 | −1.845 a +1.012 | +331,50 | +820 |
| D | −147 | −106 | −46 | +207 | +465 | −406 a +5 | +157 | +978 |
| ABCD | −1.248 | −1.207 | −1.147 | −894 | −636 | −5.091 a +2.722,03 | −1.267 | −55 |


### Competencia efectiva

De 203 decisiones previas a la revalidación, A cambió 113. En 72 ambas opciones pasaron la revalidación. Los reemplazos en esos casos aportaron −368 USD. Las compras nuevas sumaron −28 y la pérdida de acceso a compras de V4 aportó +392.

En 131 días con la primera elección válida y al menos otra alternativa válida, el activo elegido venció en 144 comparaciones y perdió en 147. El diferencial medio respecto de la media diaria de las opciones admisibles fue +5,74 USD. Son comparaciones descriptivas que comparten día.

### Atribución y controles

| Factor | Contrastes favorables de 8 | Mediana Δ USD | Favorables con estrés | Límites positivos de 8 |
|---|---:|---:|---:|---:|
| A | 1 | −580 | 0 | 0 |
| B | 4 | +76,50 | 4 | 0 |
| C | 0 | −892,50 | 2 | 0 |
| D | 4 | +5,50 | 4 | 0 |


| Control | Casos | Variación real | Media aleatoria | P95 azar | Azar igual o superior |
|---|---:|---:|---:|---:|---:|
| B | 27 | +366 | +119,74 | +705 | 24,8 % |
| ABCD | 47 | −118 | +143,40 | +998 | 69,0 % |
| D | 4 | −147 | −2,65 | +211,05 | 92,2 % |
| A | 113 | −4 | −1.081,93 | +838 | 17,1 % |


Para A se sortea una candidata de la lista por día y una inválida obtiene efectivo. Para B y ABCD se sortea qué compras duplicar dentro de grupos de año, NVDA/resto, liquidez admisible y banda de prima de 50 USD. La cantidad de duplicaciones es idéntica. La prima se iguala por bandas y se contrasta además por dólar desplegado. D se compara contra prolongaciones aleatorias de igual frecuencia entre disparos con tiempo disponible. Si no hay activaciones, el control carece de potencia.

### Todas las combinaciones y referencias

| Regla | Operaciones | Contratos | 2024 | 2025 | 2026 | Neto | Peor | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 163 | 163 | −324 | +1.003 | +391 | +1.070 | −204 | +301,50 |
| A | 168 | 168 | +266 | −144 | +944 | +1.066 | −262 | −53,50 |
| B | 163 | 190 | −275 | +1.019 | +692 | +1.436 | −388 | +527,50 |
| AB | 168 | 215 | +157 | −509 | +1.227 | +875 | −458 | −553,50 |
| C | 65 | 65 | +98 | +453 | +95 | +646 | −153 | +331,50 |
| AC | 119 | 119 | −247 | −872 | +946 | −173 | −262 | −958,50 |
| BC | 65 | 92 | +207 | +511 | +172 | +890 | −306 | +443 |
| ABC | 119 | 166 | −296 | −1.105 | +1.010 | −391 | −440 | −1.479 |
| D | 163 | 163 | −319 | +886 | +356 | +923 | −204 | +157 |
| AD | 168 | 168 | +271 | −161 | +1.069 | +1.179 | −262 | +58,50 |
| BD | 163 | 190 | −265 | +902 | +657 | +1.294 | −388 | +388 |
| ABD | 168 | 215 | +167 | −431 | +1.352 | +1.088 | −458 | −341,50 |
| CD | 65 | 65 | +103 | +341 | +95 | +539 | −153 | +226 |
| ACD | 119 | 119 | −242 | −889 | +1.071 | −60 | −262 | −846,50 |
| BCD | 65 | 92 | +217 | +399 | +172 | +788 | −306 | +342,50 |
| ABCD | 119 | 166 | −286 | −1.027 | +1.135 | −178 | −440 | −1.267 |
| V10 | 163 | 163 | +27 | +1.020 | −78 | +969 | −153 | +208 |
| V10R | 163 | 163 | −15 | +1.047 | −3 | +1.029 | −153 | +267,50 |
| V11R | 65 | 65 | −60 | +411 | +365 | +716 | −194 | +394,50 |
| Cjoint | 65 | 65 | +44 | +411 | +91 | +546 | −153 | +232 |
| Ext | 163 | 163 | −336 | +621 | +766 | +1.051 | −204 | +279 |
| V11 | 81 | 81 | −325 | +298 | +485 | +458 | −194 | +71,50 |


## Sin NVDA

| Regla | Operaciones | Contratos | Ganan | Acierto | Neto | Peor | Activo y día | Por 100 de prima | DD al cierre |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 104 | 104 | 41 | 39,4 % | −169 | −204 | AVGO 2024-12-13 | −0,97 | 6,76 % |
| V10R | 104 | 104 | 37 | 35,6 % | −91 | −182 | QQQ 2024-11-21 | −0,52 | 6,01 % |
| V10 | 104 | 104 | 37 | 35,6 % | −96 | −153 | QQQ 2026-04-30 | −0,55 | 6,69 % |
| V11R | 59 | 59 | 27 | 45,8 % | +327 | −194 | SPY 2026-02-05 | +2,82 | 8,24 % |
| V11 | 50 | 50 | 21 | 42,0 % | −693 | −204 | AVGO 2024-12-13 | −7,15 | 9,23 % |
| A | 115 | 115 | 46 | 40,0 % | −1.084 | −220 | TSLA 2026-08-14 | −4,64 | 15,14 % |
| B | 104 | 127 | 41 | 39,4 % | −405 | −388 | SPY 2026-02-05 | −1,84 | 12,43 % |
| C | 59 | 59 | 24 | 40,7 % | +198 | −182 | QQQ 2024-11-21 | +1,71 | 6,39 % |
| D | 104 | 104 | 40 | 38,5 % | −281 | −204 | AVGO 2024-12-13 | −1,60 | 7,15 % |
| ABCD | 77 | 101 | 30 | 39,0 % | −700 | −440 | TSLA 2026-08-14 | −3,25 | 14,69 % |


| Decisión | Válidas | Exactitud entrada | AUC del puntaje | Media error USD |
|---|---:|---:|---:|---:|
| V4 | 104 | 39,4 % | — | — |
| V11R | 104 | 55,8 % | 0,640 | 72,67 |
| V11 | 104 | 52,9 % | 0,549 | 75,76 |
| A | 115 | 40,0 % | 0,573 | 107,10 |
| ABCD | 115 | 50,4 % | 0,573 | 107,10 |


Frente a las referencias. IC bilateral del 95 % de la diferencia frente a V4, por remuestreo de meses. El estrés suma otra media horquilla y un dólar por lado y contrato. La demora retrasa cada salida una barra con bid admisible.

| Variante | Δ V4 | Δ V10R | Δ V10 | Δ V11R | Δ V11 | IC Δ V4 | Neto estrés | Demora |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | −915 | −993 | −988 | −1.411 | −391 | −2.642,05 a +838,02 | −1.750 | −1.061 |
| B | −236 | −314 | −309 | −732 | +288 | −1.494,03 a +952,02 | −1.054 | −275 |
| C | +367 | +289 | +294 | −129 | +891 | −756 a +1.482,03 | −84 | +365 |
| D | −112 | −190 | −185 | −608 | +412 | −341 a +10 | −817 | −204 |
| ABCD | −531 | −609 | −604 | −1.027 | −7 | −3.106 a +1.602,08 | −1.246 | −707 |


### Competencia efectiva

De 144 decisiones previas a la revalidación, A cambió 50. En 27 ambas opciones pasaron la revalidación. Los reemplazos en esos casos aportaron −1.292 USD. Las compras nuevas sumaron +231 y la pérdida de acceso a compras de V4 aportó +146.

En 71 días con la primera elección válida y al menos otra alternativa válida, el activo elegido venció en 55 comparaciones y perdió en 53. El diferencial medio respecto de la media diaria de las opciones admisibles fue +0,04 USD. Son comparaciones descriptivas que comparten día.

### Atribución y controles

| Factor | Contrastes favorables de 8 | Mediana Δ USD | Favorables con estrés | Límites positivos de 8 |
|---|---:|---:|---:|---:|
| A | 0 | −762 | 0 | 0 |
| B | 0 | −396,50 | 0 | 0 |
| C | 8 | +672 | 8 | 0 |
| D | 0 | −89,50 | 0 | 0 |


| Control | Casos | Variación real | Media aleatoria | P95 azar | Azar igual o superior |
|---|---:|---:|---:|---:|---:|
| B | 23 | −236 | −74,89 | +469 | 68,4 % |
| ABCD | 24 | −557 | −124,29 | +603 | 83,9 % |
| D | 3 | −112 | +10,59 | +225 | 88,0 % |
| A | 50 | −915 | −994,35 | +222 | 45,7 % |


Para A se sortea una candidata de la lista por día y una inválida obtiene efectivo. Para B y ABCD se sortea qué compras duplicar dentro de grupos de año, NVDA/resto, liquidez admisible y banda de prima de 50 USD. La cantidad de duplicaciones es idéntica. La prima se iguala por bandas y se contrasta además por dólar desplegado. D se compara contra prolongaciones aleatorias de igual frecuencia entre disparos con tiempo disponible. Si no hay activaciones, el control carece de potencia.

### Todas las combinaciones y referencias

| Regla | Operaciones | Contratos | 2024 | 2025 | 2026 | Neto | Peor | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 104 | 104 | −440 | +389 | −118 | −169 | −204 | −707 |
| A | 115 | 115 | −500 | −866 | +282 | −1.084 | −220 | −1.750 |
| B | 104 | 127 | −391 | +244 | −258 | −405 | −388 | −1.054 |
| AB | 115 | 139 | −451 | −1.011 | −188 | −1.650 | −440 | −2.437,50 |
| C | 59 | 59 | +56 | +442 | −300 | +198 | −182 | −84 |
| AC | 77 | 77 | −74 | +155 | −197 | −116 | −220 | −545 |
| BC | 59 | 82 | +165 | +339 | −538 | −34 | −296 | −424 |
| ABC | 77 | 101 | +35 | +52 | −765 | −678 | −440 | −1.225,50 |
| D | 104 | 104 | −435 | +272 | −118 | −281 | −204 | −817 |
| AD | 115 | 115 | −545 | −978 | +362 | −1.161 | −220 | −1.826 |
| BD | 104 | 127 | −381 | +127 | −258 | −512 | −388 | −1.159 |
| ABD | 115 | 139 | −491 | −1.123 | −108 | −1.722 | −440 | −2.508,50 |
| CD | 59 | 59 | +61 | +330 | −300 | +91 | −182 | −189,50 |
| ACD | 77 | 77 | −69 | +43 | −117 | −143 | −220 | −570,50 |
| BCD | 59 | 82 | +175 | +227 | −538 | −136 | −296 | −524,50 |
| ABCD | 77 | 101 | +45 | −60 | −685 | −700 | −440 | −1.246 |
| V10 | 104 | 104 | −89 | +385 | −392 | −96 | −153 | −629,50 |
| V10R | 104 | 104 | −198 | +423 | −316 | −91 | −182 | −624 |
| V11R | 59 | 59 | −35 | +388 | −26 | +327 | −194 | +38 |
| Cjoint | 59 | 59 | +69 | +400 | −300 | +169 | −153 | −112,50 |
| Ext | 104 | 104 | −422 | +113 | +236 | −73 | −204 | −612 |
| V11 | 50 | 50 | −643 | +282 | −332 | −693 | −204 | −942,50 |


## Ejecución y límites

[V4](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) · [V10](https://www.quantconnect.com/project/41878193/7e7262ee16d165d3ff188dd2b52e86b3) · [V11](https://www.quantconnect.com/project/41879202/866397697494a1a5e0259543d8cbbcfd) · [V12](https://www.quantconnect.com/project/41880107/5f9ec0985d697afe9368a14a39d4257f)

La cartera nativa de V12 es ABCD con NVDA. Las 31 restantes se calcularon dentro de LEAN en paralelo sobre los mismos datos y se reconstruyeron a partir de resultados por sesión. El control de salida conjunta y las prolongaciones incondicionales se calcularon localmente sobre los desenlaces registrados en LEAN. Las operaciones excluidas por un veto aportan cero al saldo, sin imputar beneficios. La predicción de candidatura se contrastó con V11 y las decisiones de salida con V10 en la muestra original. Las etiquetas de formación se actualizan tras terminar las observaciones, incluidas alternativas.

Los controles estadísticos se calcularon localmente. Cada factor tiene ocho contrastes, uno por combinación de los demás. Se remuestrearon 20.000 veces las 749 sesiones emparejadas incluyendo la inactividad. Se exigió un límite inferior simultáneo positivo en mejora por dólar de prima con costes estresados, Bonferroni unilateral sobre 64 contrastes. También se remuestrearon 36 meses para evaluar incertidumbre del neto. Los años se usaron en estudios anteriores. No existe aquí validación prospectiva. Las barras de minuto no reproducen la cola de ejecución ni garantizan los precios en mercado real.

[Resultados](resumen.csv) · [Comparación](pares.csv) · [64 contrastes](factores.csv) · [Azar](azar.csv) · [Ranking](ranking.csv) · [Con NVDA](detalle_all.csv) · [Sin NVDA](detalle_ex.csv) · [Uso de skills](../SKILLS.md)

SHA256 del protocolo af2b4249aba685f2bd210165bbfa6b3688911e1c9c53c24fa20f74c7d82707c5

Verificación sin red con Python, NumPy y pandas. Desde la carpeta raíz ejecutar `python -B verificar.py`, `python -B test12.py`, `python -B analisis.py` y `python -B informe.py`. V12.py es el archivo principal de LEAN y los archivos mf_signals_*.py de la raíz son sus módulos.
