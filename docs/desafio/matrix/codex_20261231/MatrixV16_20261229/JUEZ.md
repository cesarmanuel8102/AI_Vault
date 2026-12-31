# Fallo Matrix V16

Solo se vetan entradas directas V14-E de las 10:32 ET. Ningún veto genera rescates ni altera los de las 10:38. Usar exclusivamente datos cerrados hasta 10:31 ET. Barras de un minuto rotuladas por FIN, primera 09:31, última 10:31. Cinco barras abarcan 10:27–10:31.

**Primaria S.** Vetar calls si el cierre del subyacente a las 10:31 es inferior al cierre de las 10:28, puts si es superior. T se solapa con S.

**Secundaria B.** Vetar calls si SPY y QQQ cierran ambos a las 10:31 bajo sus respectivas aperturas regulares, puts si ambos cierran por encima.

**Secundaria M.** Vetar si (ask−bid)/punto medio a las 10:31 supera el P90 (54.º valor ascendente) de las últimas 60 candidatas V4 previas seleccionadas a las 10:31 antes de revalidar, agrupando subyacentes y lados. Sin NVDA, excluir sus fechas también del histórico. Exigir 60 cotizaciones bilaterales válidas y frescas y otra actual.

**Combinación única.** S y B simultáneas. Empates o faltantes no activan la regla afectada.

Refutar cada veto si la tasa de pérdidas netas H3 entre vetadas no supera la de admitidas.
