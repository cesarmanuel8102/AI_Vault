# Matrix V15 · ¿Compensa anticiparse?

**Descartaría la entrada temprana.** El aviso merece otra prueba. Su ventaja frente a V14-E desaparece al excluir NVDA.

Simulación en USD desde 2024 hasta el 24/12/2026. Orden **con NVDA / sin NVDA** directa, sin reasignar días. El estrés añade 2 USD por operación y media horquilla por lado.

| Regla | Neto | Peor operación | Neto bajo estrés |
|---|---:|---:|---:|
| V14-E | 1589 / 951 | −168 / −168 | 1291 / 748 |
| A38 | 1813 / 947 | −168 / −168 | 1518,5 / 743 |
| A | 1557 / 692 | −204 / −204 | 1255,5 / 481 |
| W36 | 1779 / 437 | −204 / −204 | 1099,5 / −18,5 |
| W38 | 1367 / 371 | −187 / −187 | 710 / −67 |

**Aviso.** En descartes de S, comprar a las 10:38 con aviso de tres minutos (A38) en vez de cinco (V14-E) aporta +224 / −4. Frente a esperar sin señal, A38 supera a W38 en +446 / +576. A las 10:36, A frente a W36 da −222 / +255.

**Ejecución.** Adelantar dos minutos el mismo aviso cuesta 256 / 255, bajo estrés 263 / 262. Sin filtro, W36 supera a W38 en 412 / 66. H3 recalcula su objetivo al entrar. De los 18 rescates comunes en la muestra completa, cinco cambian de hora de salida y suman −255 de diferencia. Los otros trece aportan +2 y las ejecuciones exclusivas, −3. Un solo día explica −226.

**Falsos positivos.** De 22 / 15 avisos, 7 / 4 quedaron sin confirmar. A ejecutó 6 / 3 de estos, perdió en 2 / 2 y sumó +222 / −29. Con confirmación perdió en 7 de 14 / 7 de 10. A38 omitió 7 / 2 entradas de V14-E por falta de aviso temprano (+103 / +56).

**Límites y falsación.** Muestra reutilizada. Los intervalos del 95 % para A38 menos V14-E y A menos A38 incluyen cero en ambos universos (50 000 remuestreos por meses emparejados). En los próximos 36 meses inéditos, congelar reglas y costes. Exigir que A38 supere a V14-E bajo estrés en ambos universos o descartar el aviso.

Para reproducir con Python y NumPy, ejecutar `python A.py resultado`.
