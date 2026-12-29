# Matrix V15 · P, retroceso en prima

**Descarto P como regla general.** Reduce la peor pérdida, pero resta 170 / 212 USD frente a V14-E. Cada par muestra el resultado con / sin NVDA directa, sin reasignación (2024–24/12/2026).

| Cartera (USD) | Neto | Peor operación | Neto bajo estrés |
|---|---:|---:|---:|
| V14-E | 1589 / 951 | −168 / −168 | 1291 / 748 |
| P | 1419 / 739 | −153 / −153 | 1148 / 549,5 |
| Esperar 1 min | 1597 / 923 | −153 / −153 | 1299 / 717 |
| Esperar 2 min | 1626 / 983 | −153 / −153 | 1327,5 / 778 |

P toma el primer ask revalidado al menos un centavo inferior al de las 10:38 en los dos cierres siguientes. Ejecuta 15 de 21 rescates / 8 de 12. Exige tamaño, volumen, horquilla y límite admisibles. Solo RQAP simula órdenes de mercado. Ni los mínimos intraminuto ni el tamaño observado garantizan ejecución tras latencia o prioridad en cola.

En operaciones comunes, el ahorro de entrada (+201 / +112) queda erosionado por salidas H3 adelantadas (−168 / −141). Ambos componentes son solo locales. Quedan +33 / −29. Las omitidas habrían ganado 203 / 183. Frente a esperar un minuto, P añade apenas 4 / 4 en comunes y deja escapar 182 / 188.

¿Selección adversa? A las 10:38 las omitidas rinden más en promedio que las ejecutadas (33,83 frente a 17,93 / 45,75 frente a 15). Al comprar ambas a las 10:41, el orden se invierte. La desventaja depende del momento.

P aporta +103 / +69 sobre RQA con apenas 7 / 3 rescates ejecutados. Frente a V14-E, los límites inferiores Bonferroni de P son −954 / −974 y bajo estrés −897 / −930.

**Prueba falsadora.** Congelar P y H3 durante 36 meses inéditos. Rechazar la ventaja si P no supera la entrada inmediata y ambas esperas bajo estrés en ambos universos, contando omisiones a cero.

Reproducir con NumPy y `python P.py resultado --publico`. Sin esa opción, el desglose local se activa si hay cotizaciones.
