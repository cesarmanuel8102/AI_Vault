# Matrix V10 · ¿cuándo merece la pena esperar?

**29/12/2026 · Investigación histórica sobre opciones 0DTE**

**Veredicto. V10 no supera los criterios de avance.** La fortaleza relativa es la mejor adición individual. Su neto de +1.029 USD supera a V9 por 94 y a V8 por 3, queda 41 por debajo de V4 y conserva la peor pérdida de V9, −153 USD. El error absoluto medio al estimar el beneficio de esperar bajó de 46,04 a 45,79 USD, con 43 de 74 decisiones correctas frente a 40. La combinación baja a 38 y termina en +969 USD. Ninguna variante de V10 recupera una nueva ganadora frente a V9.

**De dónde salen los 94 USD.** Con NVDA la fortaleza relativa cambió solo cinco salidas frente a V9. Ahorra 121 en cuatro operaciones que igualmente pierden y entrega 27 al sacrificar una ganadora de SLV.

| Día | Símbolo | Neto V9 | Neto con fortaleza relativa | Diferencia USD |
|---|---|---:|---:|---:|
| 20/11/2024 | QQQ | −89 | −50 | +39 |
| 28/03/2025 | TLT | −23 | −11 | +12 |
| 17/10/2025 | SLV | +13 | −14 | −27 |
| 28/11/2025 | NVDA | −56 | −28 | +28 |
| 15/12/2025 | QQQ | −110 | −68 | +42 |

Con fortaleza relativa, NVDA aporta +1.121 y el resto pierde 92. Al retirar también NVDA del entrenamiento de salida, quedan −91. Además, 2025 aporta +1.047 mientras 2024 y 2026 suman −18. El intervalo por meses de la mejora sobre V9 va de −27 a +240 y el 57,27 % de los sorteos de igual frecuencia iguala o supera el neto. Al excluir del entrenamiento de salida cada instrumento evaluado se obtienen +882 frente a +933 de V9.

**Decisión.** Conservar V4 y V8 como referencias. La fuerza relativa justifica observación prospectiva con regla fija. La combinación, la amplitud y la persistencia carecen de evidencia para sustituirlas. Ninguna variante V10 gana sin NVDA. En ese universo V8 termina en +243, pero baja a −296 con costes estresados.

**Límite de verificación.** La respuesta de QC omitió el campo auxiliar v9check. Queda sin confirmar directamente la huella conjunta de los cinco factores antiguos recalculados en V10. Se contrastaron la fórmula original, el hash de los datos exportados de ambas versiones, los 887 identificadores con sus dos desenlaces y los 738 pronósticos usando los factores originales de V9 y los tres nuevos de V10. Todos coincidieron dentro del redondeo.

## Qué se midió

Cuenta inicial de 10.000 USD por variante. Resultados acumulados del 2 de enero de 2024 al 24 de diciembre de 2026, 749 sesiones. Las compras son las mismas de V4, una opción por operación a las 10:32 ET. Se compra al ask y se vende al bid con un dólar adicional por lado. Peor significa la peor operación cerrada. El efectivo sin interés deja cero. Las barras de minuto no garantizan que se obtengan esos precios en mercado.

De las 163 compras, a las 10:47 ya habían cerrado 12 y otras 3 tenían una salida prioritaria. De las 148 restantes, 75 no habían avanzado en la dirección favorable y V7 las vendería desde las 10:48. Esperar la salida de V4 habría hecho ganadoras 16 de ellas. Sin NVDA se revisan 48 y las recuperables son 7. Las demás entradas permanecen iguales.

V4 mantiene hasta su umbral de movimiento favorable y sale al siguiente bid admisible, o sale desde las 11:32. V8 solo revierte el corte de V7 si se recuperan el subyacente y el precio ejecutable de la opción en los últimos cinco minutos. V9 estima la diferencia en dólares entre esperar y vender antes. Sus cinco variables son los movimientos firmados de 15 y 5 minutos, la recuperación de la prima, la horquilla y la distancia al strike. V10 añade por separado y juntas las tres variables siguientes.

1. **Persistencia.** Dos tramos favorables consecutivos de cinco minutos desde las 10:37.
2. **Fortaleza relativa.** Retorno de cinco minutos frente al SPY, o frente al QQQ para SPY, orientado según call o put.
3. **Amplitud.** Promedio con signo de los movimientos de los once ETF sectoriales de EE. UU. en cinco minutos, excluyendo el propio sector si corresponde.

Se estiman primero las variantes individuales y después la combinación en cada fecha, sin seleccionar por los resultados. Regresión ridge con penalización 20, un peso total por sesión, solo días previos cerrados, mínimo 20. Predicción estrictamente positiva implica mantener V4. Las variantes sin NVDA eliminan también su historial directo del ajuste de salida y la normalización. Las señales previas siguen fijas y los índices pueden contener NVDA. No se sustituyen entradas.

Conjunto de aprendizaje ampliado con 887 registros únicos por día y símbolo en 497 fechas, incluidos los tres ETF de calentamiento de 2022 y 2023, las candidatas alternativas y las operaciones evaluadas a medida que cierran. De ellos, 887 tienen contexto completo y 75 de los 75 casos operados lo tienen. Si falta contexto se conserva V9. V9 de cobertura común usa exactamente las filas aptas para entrenar V10.

## Con NVDA

Rescates cuenta las ganadoras originales que V7 cerraba sin beneficio. Las columnas frente a V8 y V9 cuentan ganadoras nuevas / ganadoras que se pierden en todas las operaciones. Espera cuenta las que siguen con V4 entre los cortes propuestos.

| Método | Espera | Ganan | Rescates | Frente a V8 | Frente a V9 | Neto USD | Peor USD | Peor caso |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 75 | 71 | 16 | 10 / 0 | 4 / 0 | +1.070 | −204 | AVGO 2024-12-13 |
| V7 | 0 | 56 | 0 | 1 / 6 | 1 / 12 | +725 | −148 | SPY 2026-03-05 |
| V8 | 20 | 61 | 6 | 0 / 0 | 2 / 8 | +1.026 | −204 | AVGO 2024-12-13 |
| V9 | 51 | 67 | 12 | 8 / 2 | 0 / 0 | +935 | −153 | QQQ 2026-04-30 |
| V9 cobertura común | 51 | 67 | 12 | 8 / 2 | 0 / 0 | +935 | −153 | QQQ 2026-04-30 |
| Persistencia | 50 | 66 | 11 | 8 / 3 | 0 / 1 | +941 | −153 | QQQ 2026-04-30 |
| Fortaleza relativa | 50 | 66 | 11 | 7 / 2 | 0 / 1 | +1.029 | −153 | QQQ 2026-04-30 |
| Amplitud | 48 | 66 | 11 | 8 / 3 | 0 / 1 | +835 | −153 | QQQ 2026-04-30 |
| Las tres | 45 | 65 | 10 | 7 / 3 | 0 / 2 | +969 | −153 | QQQ 2026-04-30 |


Estrés añade otro dólar y media horquilla en cada extremo. Demora espera otra barra válida para cerrar. Sin activo vuelve a entrenar la regla de salida excluyendo el propio símbolo de cada decisión. Los años son componentes del neto acumulado.

| Método | 2024 | 2025 | 2026 | Estrés | Demora | Ambos | Sin activo |
|---|---:|---:|---:|---:|---:|---:|---:|
| V4 | −324 | +1.003 | +391 | +301,50 | +1.096 | +322 | +1.070 |
| V7 | −76 | +528 | +273 | −31 | +923 | +161 | +725 |
| V8 | −350 | +715 | +661 | +263,50 | +1.125 | +358 | +1.026 |
| V9 | −54 | +992 | −3 | +174,50 | +1.023 | +253 | +933 |
| V9 cobertura común | −54 | +992 | −3 | +174,50 | +1.023 | +253 | +933 |
| Persistencia | −22 | +1.049 | −86 | +181 | +1.031 | +263 | +908 |
| Fortaleza relativa | −15 | +1.047 | −3 | +267,50 | +1.106 | +334,50 | +882 |
| Amplitud | −5 | +918 | −78 | +76 | +978 | +210,50 | +837 |
| Las tres | +27 | +1.020 | −78 | +208 | +1.091 | +323,50 | +938 |


Diferenciales netos pareados. IC 95 % mediante 10.000 remuestreos de 36 meses con reemplazo, incluyendo meses sin operaciones. Sin mejor día quita la mayor mejora diaria respecto de V9. Error absoluto medio en dólares al estimar cuánto aporta esperar. Aciertos cuenta decisiones de mayor neto, excluye empates.

| Método | Δ V4 | Δ V8 | Δ V9 | IC Δ V9 | Sin mejor día | Error | Aciertos |
|---|---:|---:|---:|---:|---:|---:|---:|
| V9 | −135 | −91 | 0 | 0 a 0 | 0 | 46.04 | 40 de 74 |
| V9 cobertura común | −135 | −91 | 0 | 0 a 0 | 0 | 46.04 | 40 de 74 |
| Persistencia | −129 | −85 | +6 | −196 a +202 | −36 | 46.04 | 39 de 74 |
| Fortaleza relativa | −41 | +3 | +94 | −27 a +240 | +52 | 45.79 | 43 de 74 |
| Amplitud | −235 | −191 | −100 | −392 a +175 | −176 | 46.40 | 35 de 74 |
| Las tres | −101 | −57 | +34 | −275 a +322,02 | −42 | 46.19 | 38 de 74 |


Azar conserva el mismo número por año y NVDA/resto en 10.000 sorteos. El segundo placebo permuta solo las nuevas variables en sesiones anteriores del mismo tamaño, 200 repeticiones por ajuste. Se muestran las frecuencias con que el placebo igualó o superó el neto. Son controles históricos condicionados.

| Método | Neto azar | Rescates azar | Azar igual o mejor | Permutación igual o mejor |
|---|---:|---:|---:|---:|
| V9 | +1.140,37 | 12.06 | 77.64 % | — |
| V9 cobertura común | +1.140,37 | 12.06 | 77.64 % | — |
| Persistencia | +1.139,39 | 11.84 | 77.17 % | 37.5 % |
| Fortaleza relativa | +1.071,76 | 11.54 | 57.27 % | 9.0 % |
| Amplitud | +1.157,53 | 11.68 | 87.81 % | 43.0 % |
| Las tres | +1.137,48 | 10.96 | 73.40 % | 24.5 % |


## Sin NVDA

Rescates cuenta las ganadoras originales que V7 cerraba sin beneficio. Las columnas frente a V8 y V9 cuentan ganadoras nuevas / ganadoras que se pierden en todas las operaciones. Espera cuenta las que siguen con V4 entre los cortes propuestos.

| Método | Espera | Ganan | Rescates | Frente a V8 | Frente a V9 | Neto USD | Peor USD | Peor caso |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V4 | 48 | 41 | 7 | 4 / 0 | 3 / 0 | −169 | −204 | AVGO 2024-12-13 |
| V7 | 0 | 35 | 0 | 1 / 3 | 1 / 4 | +38 | −148 | SPY 2026-03-05 |
| V8 | 15 | 37 | 3 | 0 / 0 | 2 / 3 | +243 | −204 | AVGO 2024-12-13 |
| V9 | 30 | 38 | 4 | 3 / 2 | 0 / 0 | −130 | −153 | QQQ 2026-04-30 |
| V9 cobertura común | 30 | 38 | 4 | 3 / 2 | 0 / 0 | −130 | −153 | QQQ 2026-04-30 |
| Persistencia | 28 | 38 | 4 | 3 / 2 | 0 / 0 | −102 | −153 | QQQ 2026-04-30 |
| Fortaleza relativa | 30 | 37 | 3 | 2 / 2 | 0 / 1 | −91 | −182 | QQQ 2024-11-21 |
| Amplitud | 27 | 38 | 4 | 3 / 2 | 0 / 0 | −103 | −153 | QQQ 2026-04-30 |
| Las tres | 26 | 37 | 3 | 2 / 2 | 0 / 1 | −96 | −153 | QQQ 2026-04-30 |


Estrés añade otro dólar y media horquilla en cada extremo. Demora espera otra barra válida para cerrar. Sin activo vuelve a entrenar la regla de salida excluyendo el propio símbolo de cada decisión. Los años son componentes del neto acumulado.

| Método | 2024 | 2025 | 2026 | Estrés | Demora | Ambos | Sin activo |
|---|---:|---:|---:|---:|---:|---:|---:|
| V4 | −440 | +389 | −118 | −707 | −72 | −616 | −169 |
| V7 | −37 | +162 | −87 | −496 | +195 | −343,50 | +38 |
| V8 | −311 | +324 | +230 | −296 | +323 | −218 | +243 |
| V9 | −170 | +438 | −398 | −662 | +33 | −509,50 | −71 |
| V9 cobertura común | −170 | +438 | −398 | −662 | +33 | −509,50 | −71 |
| Persistencia | −138 | +434 | −398 | −634,50 | +65 | −477,50 | −28 |
| Fortaleza relativa | −198 | +423 | −316 | −624 | +45 | −498,50 | −114 |
| Amplitud | −45 | +334 | −392 | −635,50 | +72 | −470,50 | −194 |
| Las tres | −89 | +385 | −392 | −629,50 | +82 | −459 | −225 |


Diferenciales netos pareados. IC 95 % mediante 10.000 remuestreos de 36 meses con reemplazo, incluyendo meses sin operaciones. Sin mejor día quita la mayor mejora diaria respecto de V9. Error absoluto medio en dólares al estimar cuánto aporta esperar. Aciertos cuenta decisiones de mayor neto, excluye empates.

| Método | Δ V4 | Δ V8 | Δ V9 | IC Δ V9 | Sin mejor día | Error | Aciertos |
|---|---:|---:|---:|---:|---:|---:|---:|
| V9 | +39 | −373 | 0 | 0 a 0 | 0 | 49.20 | 27 de 48 |
| V9 cobertura común | +39 | −373 | 0 | 0 a 0 | 0 | 49.20 | 27 de 48 |
| Persistencia | +67 | −345 | +28 | −12 a +96 | −4 | 49.17 | 27 de 48 |
| Fortaleza relativa | +78 | −334 | +39 | −110 a +246 | −37 | 48.37 | 29 de 48 |
| Amplitud | +66 | −346 | +27 | −184,03 a +256,02 | −49 | 49.35 | 26 de 48 |
| Las tres | +73 | −339 | +34 | −237 a +294 | −42 | 48.63 | 27 de 48 |


Azar conserva el mismo número por año y NVDA/resto en 10.000 sorteos. El segundo placebo permuta solo las nuevas variables en sesiones anteriores del mismo tamaño, 200 repeticiones por ajuste. Se muestran las frecuencias con que el placebo igualó o superó el neto. Son controles históricos condicionados.

| Método | Neto azar | Rescates azar | Azar igual o mejor | Permutación igual o mejor |
|---|---:|---:|---:|---:|
| V9 | +7,25 | 4.92 | 71.65 % | — |
| V9 cobertura común | +7,25 | 4.92 | 71.65 % | — |
| Persistencia | +6,43 | 4.57 | 67.46 % | 42.5 % |
| Fortaleza relativa | −79,22 | 4.42 | 53.13 % | 24.0 % |
| Amplitud | +48,70 | 4.62 | 74.51 % | 22.0 % |
| Las tres | +25,80 | 4.32 | 70.25 % | 35.5 % |


## Trazabilidad

[V4](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) · [V7](https://www.quantconnect.com/project/41876298/742ebbf9f2cdf66c1267786f59a68311) · [V8](https://www.quantconnect.com/project/41876671/4f6e1a79b5ccdf222529ce25b3f999d3) · [V9](https://www.quantconnect.com/project/41877208/3be9b07505b49aa1099dd39e96be68ed) · [V10](https://www.quantconnect.com/project/41878193/7e7262ee16d165d3ff188dd2b52e86b3)

Un backtest nuevo en QuantConnect, con órdenes nativas para la combinación con NVDA. Las variantes individuales y las exclusiones corrieron dentro de LEAN como carteras paralelas valoradas con cotizaciones de salida. Se contrastaron con los dos desenlaces de las órdenes originales de V4 y V7. Se conciliaron 1.630 ejecuciones simuladas de cinco versiones, sin órdenes inválidas ni posiciones abiertas al final. El contador de universo desactualizado no figura en los datos de V9. Se contrastó el selector con V8 y las compras con las otras versiones.

La evaluación separada recalculó los 738 pronósticos con mínimos cuadrados aumentados. Se verificaron las compras y sus comisiones, horas de entrada y salida, las etiquetas anteriores, los saldos y las huellas de los archivos. Los mismos años se han usado repetidamente. Los intervalos no corrigen esa selección ni constituyen prueba prospectiva.

[Protocolo](../PROTOCOLO.md) · SHA256 945668cef2b53c98496d44cabff22eca9b875a75e73a32733e3aa642a099305d

[Resumen](resumen.csv) · [Comparaciones](pareadas.csv) · [Decisiones](decisiones.csv) · [Operaciones](detalle.csv) · [Placebos](placebos.csv) · [Aprendizaje](aprendizaje.csv) · [Por mes](mensual.csv)

Desde la carpeta superior con Python, NumPy y pandas, verificar primero con `python -B verificar.py`. Para regenerar las tablas sin conexión usar `python -B test10.py`, `python -B evaluacion.py` y `python -B pruebas.py`. En LEAN, usar V10.py como main y los módulos mf_signals_*.py de la raíz.
