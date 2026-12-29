# Matrix V15 · Q y la calidad del movimiento

**Descartaría Q como filtro general.** Exigir que el avance firmado alcance el 50 % del recorrido entre cierres, desde la apertura inicial, mide rectitud pasada. Un avance pequeño y uniforme puede pasar aunque la continuación no cubra los costes de la opción 0DTE.

Resultados emparejados en USD, 2024–24/12/2026. Cada fila muestra la cartera con Q y su aporte frente al control. Sin NVDA se omiten sus días sin reasignarlos.

| Control → cartera | NVDA | Neto / peor operación | Estrés | Δ calls / puts | Δ neto / estrés | Ganadoras / vetos | Ganancia sacrificada |
|---|---|---:|---:|---:|---:|---:|---:|
| V14-E → Q | Sí | 1396 / −153 | 1153 | −301 / +108 | −193 / −138 | 6/13 | 611 |
| V14-E → Q | No | 905 / −153 | 727,5 | −150 / +104 | −46 / −20,5 | 3/7 | 358 |
| A → QA | Sí | 1523 / −204 | 1253 | 0 / −34 | −34 / −2,5 | 3/7 | 276 |
| A → QA | No | 662 / −204 | 477,5 | 0 / −30 | −30 / −3,5 | 2/6 | 272 |
| AP → QAP | Sí | 1810 / −188 | 1549 | 0 / +43 | +43 / +58,5 | 1/4 | 114 |
| AP → QAP | No | 957 / −188 | 782 | 0 / +43 | +43 / +58,5 | 1/4 | 114 |

Frente a V14-E, Q evitó 418 en pérdidas, pero rechazó dos calls ganadoras, SPY (+150) y NVDA (+151). Sin NVDA mejoró la peor operación de −168 a −153, aunque la caída máxima empeoró de −245 a −252.

Con A, todos los vetos fueron puts. Con AP quedaron los mismos cuatro en ambos universos. Q evitó 157 y sacrificó 114 en SPY. Sin el 16/02/2024, cuando evitó perder 98 en QQQ, aporta −55 y −43 bajo estrés. El intervalo descriptivo del 95 % para esos +43 abarca [−283, +352].

En 50 000 remuestreos de 36 meses, los límites inferiores Bonferroni de Q frente a V14-E fueron −1284/−1201 con NVDA y −1190/−1139 sin ella (neto/estrés, redondeados). La muestra reutilizada impide validar la regla.

**Prueba falsadora.** Durante 36 meses nuevos, congelar AP, QAP y el umbral de 0,50. Rechazar la ventaja si el aporte bajo estrés sin su mejor día es ≤ 0 en cualquiera de los dos universos.

Reproducción con NumPy mediante `python Q.py resultado`.
