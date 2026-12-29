# Matrix V15 · R y el régimen de mercado

**Dictamen: descartaría R sobre QAP.** R solo puede vetar el sentido elegido por V4. El control DV usa sentido y volatilidad de SPY. Añadir su interacción dejó intactas las operaciones de DV.

En Scanner, R puntuó 7/15 calls y 15/27 puts con NVDA, y 3/8 y 4/20 sin ella. No vetó ninguna. Durante el arranque acepta por defecto.

En los rescates de V14-E que pudo puntuar, R vetó 4/4 calls y 3/8 puts con NVDA (−301 y −86 USD). Sin NVDA, ninguna call tuvo modelo y vetó 1/5 puts (−160). R y DV discreparon en 19 y 5 candidatas, respectivamente, todas fuera de las operaciones de V14-E y QAP. Además, R aprende del neto a las 10:38 aunque QAP puede entrar a las 10:37.

| Universo | Estrategia | Neto USD | Peor operación | Estrés | Drawdown |
|---|---|---:|---:|---:|---:|
| Con NVDA | V14-E | 1589 | −168 | 1291 | −427 |
| Con NVDA | R | 1202 | −168 | 933 | −353 |
| Con NVDA | QAP | 1810 | −188 | 1549 | −268 |
| Con NVDA | RQAP | 1493 | −188 | 1246 | −268 |
| Sin NVDA | V14-E | 951 | −168 | 748 | −245 |
| Sin NVDA | R | 791 | −168 | 593 | −245 |
| Sin NVDA | QAP | 957 | −188 | 782 | −205 |
| Sin NVDA | RQAP | 797 | −188 | 627 | −205 |

Sobre QAP, R eliminó dos calls ganadoras de NVDA (+88, +69) y una put de QQQ (+160). Al excluir NVDA también del aprendizaje, solo vetó la put. El efecto incremental fue −317 y −160 USD (−303 y −155 bajo estrés). El remuestreo de 36 meses dio intervalos descriptivos del 95 % para el efecto neto de [−725, 0] y [−480, 0]. Solo tres vetos sobre QAP en una muestra reutilizada (2024–2026) limitan la inferencia.

**Prueba falsadora.** En los próximos 36 meses inéditos, congelar reglas y mantener la actualización prevista. Rechazar la utilidad de la interacción si RQAP no supera a QAP con DV en neto y estrés en ambos universos.

Reproducción con NumPy mediante `python R.py resultado`.
