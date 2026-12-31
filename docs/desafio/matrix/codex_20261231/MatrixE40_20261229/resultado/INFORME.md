# E40 frente a V14-E · contraste en fechas adicionales

[CINTA · 41889637 / 1fbff5edbed4e7af8e712b49c404cebe](https://www.quantconnect.com/project/41889637/1fbff5edbed4e7af8e712b49c404cebe) · [E40 · 41890180 / 17ec8887a5ae867aa59b51bc27430050](https://www.quantconnect.com/project/41890180/17ec8887a5ae867aa59b51bc27430050) · [Reglas fijadas](../PROTOCOLO.md)

Investigación retrospectiva en QuantConnect LEAN. Cuentas comparables de 10.000 USD por periodo y alternativa, máximo una compra de un contrato 0DTE al día. El escenario sin NVDA descarta sus días, sin elegir un sustituto. Los ETF pueden contenerla. Efectivo sin remuneración. Los resultados son acumulados y las carteras se solapan.

V14-E compra los rescates a las 10:38 ET. E40 solo espera en los rescates, comprueba la disponibilidad a las 10:38 y revalida a las 10:40. Las entradas del Scanner conservan las 10:32. H3 recalcula la salida desde la referencia efectiva. Se compra al ask, se vende al bid y se descuenta 1 USD por lado. El estrés añade 1 USD y media horquilla por lado. La caída máxima se mide sobre el saldo tras los cierres desde su máximo anterior, incluyendo el capital inicial. No mide el riesgo intradía.

## 2022–2023 · 501 sesiones

Se obtuvieron 424 fechas candidatas, 63 originales y 361 suplementarias. Estos años no figuraban en el contraste de reglas de V15. Sí se utilizaron en el desarrollo y aprendizaje de la Matrix. El ajuste trimestral usa solo trimestres anteriores. Las señales suplementarias no alimentan el predictor. No es validación prospectiva.

| NVDA | Método | Operaciones | Rescates | Neto USD | Adicional | Peor cierre | DD USD | DD % | Estrés |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sí | V14-E | 31 | 9 | −185 | — | −120 | −460 | −4,54 | −348 |
| Sí | E40 | 30 | 8 | −243 | −58 | −120 | −414 | −4,07 | −396 |
| Sin | V14-E | 29 | 8 | −49 | — | −105 | −349 | −3,44 | −199,50 |
| Sin | E40 | 28 | 7 | −111 | −62 | −105 | −306 | −3,01 | −251 |

Con NVDA cambian 9 decisiones de ejecución, con 1 sin compra posterior. Mejoran 6 días y empeoran 3. Diferencia neta sin el mejor día −96 USD. Bajo estrés, con todos los días, −48 USD. Intervalo descriptivo del 95 % por remuestreo de los 24 meses completos [−410, +164] USD, incluidas las mensualidades sin compras. 50.000 réplicas con semilla 152912.

Sin NVDA cambian 8 decisiones de ejecución, con 1 sin compra posterior. Mejoran 5 días y empeoran 3. Diferencia neta sin el mejor día −100 USD. Bajo estrés, con todos los días, −51,50 USD. Intervalo descriptivo del 95 % por remuestreo de los 24 meses completos [−411, +160] USD, incluidas las mensualidades sin compras. 50.000 réplicas con semilla 152912.

## 2022 · saldo inicial reiniciado

| NVDA | Método | Operaciones | Rescates | Neto USD | Adicional | Peor cierre | DD USD | DD % | Estrés |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sí | V14-E | 9 | 1 | −186 | — | −66 | −228 | −2,27 | −233 |
| Sí | E40 | 9 | 1 | −148 | +38 | −56 | −190 | −1,89 | −195 |
| Sin | V14-E | 9 | 1 | −186 | — | −66 | −228 | −2,27 | −233 |
| Sin | E40 | 9 | 1 | −148 | +38 | −56 | −190 | −1,89 | −195 |

## 2023 · saldo inicial reiniciado

| NVDA | Método | Operaciones | Rescates | Neto USD | Adicional | Peor cierre | DD USD | DD % | Estrés |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sí | V14-E | 22 | 8 | +1 | — | −120 | −460 | −4,46 | −115 |
| Sí | E40 | 21 | 7 | −95 | −96 | −120 | −414 | −4,01 | −201 |
| Sin | V14-E | 20 | 7 | +137 | — | −105 | −349 | −3,38 | +33,50 |
| Sin | E40 | 19 | 6 | +37 | −100 | −105 | −306 | −2,96 | −56 |

## 28/12/2026 · sesión posterior al corte de V15

| NVDA | Método | Operaciones | Rescates | Neto USD | Adicional | Peor cierre | DD USD | DD % | Estrés |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sí | V14-E | 0 | 0 | +0 | — | — | +0 | +0 | +0 |
| Sí | E40 | 0 | 0 | +0 | +0 | — | +0 | +0 | +0 |
| Sin | V14-E | 0 | 0 | +0 | — | — | +0 | +0 | +0 |
| Sin | E40 | 0 | 0 | +0 | +0 | — | +0 | +0 | +0 |

## Sesiones con cambios

| Fecha | Símbolo | Tipo | V14-E | E40 | Diferencia |
|---|---|---|---:|---:|---:|
| 2022-06-10 | MSFT | put | −66 | −28 | +38 |
| 2023-05-02 | SPY | put | +86 | +89 | +3 |
| 2023-05-12 | NVDA | put | −16 | −12 | +4 |
| 2023-06-09 | AMD | call | −38 | −21 | +17 |
| 2023-08-15 | SPY | put | −74 | −52 | +22 |
| 2023-08-22 | SPY | put | −39 | −41 | −2 |
| 2023-09-22 | AMD | call | −6 | +4 | +10 |
| 2023-10-06 | AMD | call | +76 | +75 | −1 |
| 2023-12-29 | TSLA | put | +149 | efectivo | −149 |

## Diagnóstico de ejecución

Con NVDA, las 22 entradas directas sumaron −257 USD en ambos métodos. Los 8 rescates comunes aportaron +91 USD de diferencia al esperar. El cambio por omisiones fue −149 USD.

Sin NVDA, las 21 entradas directas sumaron −137 USD en ambos métodos. Los 7 rescates comunes aportaron +87 USD de diferencia al esperar. El cambio por omisiones fue −149 USD.

La put de TSLA del 29/12/2023 pasó a las 10:38. El registro de LEAN carece de entrada admisible a las 10:40 y no discrimina el control exacto que falló. No se imputó ejecución. La peor pérdida corresponde a una entrada directa en NVDA el 24/11/2023 y, al excluirla, a META (clave histórica FB) el 01/12/2023. El 28/12/2026 la selección final de SPCX no superó la revalidación de las 10:32. No fue una observación de rescate.

La caída máxima mejoró, pero el neto empeoró en ambos universos, incluso con costes agravados. E40 no sustituye a V14-E. Ambas carteras perdieron frente al efectivo en 2022–2023. No hay evidencia para extender la espera como regla general.

## Conciliación

El libro nativo de E40 con NVDA abarca los dos tramos adicionales y cierra con $9,757.00, -$60.00 de comisiones, 0 órdenes inválidas y 0 posiciones u órdenes pendientes. V14-E y la exclusión directa de NVDA son libros paralelos de LEAN. Se contrastaron los resúmenes del motor y las ejecuciones nativas. Cada fill se verificó por contrato, lado, vencimiento, precio de punta, hora, cantidad y coste. Los resultados en 2024–24/12/2026 se usaron únicamente para controlar la réplica de V15 y se excluyeron de la comparación nueva.

[Operaciones y oportunidades](operaciones.csv) · [Resumen](resumen.csv) · [Diferencias](diferencias.csv). La disponibilidad de una cotización de minuto no garantiza ejecución real. El corte posterior aporta como máximo una sesión y no alcanza el requisito de 36 meses futuros.
