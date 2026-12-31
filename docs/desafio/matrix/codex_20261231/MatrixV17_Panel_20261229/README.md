# Matrix V17 · audiencia adversarial del 29/12/2026

[Fallo independiente de Cicero](JUEZ.md) · [Resultados de V16](../MatrixV16_20261229/resultado/INFORME.md) · [Señales de origen](../MatrixV16_20261229/resultado/senales.csv)

Sesión de discusión y auditoría de resultados históricos. Sin corrida nueva en QC. Las cuatro tesis se prepararon de forma independiente y cada autor recibió una objeción para la fase de réplica. Son roles de análisis de agentes de IA. Los resultados con y sin NVDA se solapan. En el CSV de origen, S identifica entrada directa y vS identifica retroceso de 10:28 a 10:31 ET.

| Propuesta | Especialista | Discusión cruzada |
|---|---|---|
| [Modelos por lado](H1.md) | Ampere, estadística | [Objeción de Jason y revisión de H2](Replica_H2.md) |
| [Agotamiento en calls](H2.md) | Jason, impulso | [Objeción de Ampere](Replica_H1.md) |
| [Reanudación bajista en puts](H3.md) | Anscombe, estructura de precios | [Objeción de Lagrange](Replica_H4.md) |
| [Control de pérdidas en rescates](H4.md) | Lagrange, riesgo de ejecución | [Objeción de Anscombe](Replica_H3.md) |

## Auditoría de composición

De las 27 calls directas, 11 recibieron una alerta. Se habrían evitado 10 de 17 pérdidas. Una de 10 ganadoras habría quedado excluida. En 2024 y 2025 no hubo alarmas. Al separar por símbolo y año, AMD en 2023 es el único grupo que contiene tanto alertas como compras sin alerta. Sus cuatro compras cayeron en cuatro trimestres diferentes.

Para aislar la influencia de la composición se calculó el ahorro esperado al retirar al azar la misma cantidad de operaciones en cada grupo. En cada grupo se multiplica el número vetado por el negativo de la media de todas sus operaciones. Mantener los mismos recuentos por símbolo y año daría en promedio +208,50 USD frente a los +276 observados con el veto de calls. Los 67,50 adicionales proceden exclusivamente de las cuatro operaciones de AMD. Sin NVDA se obtienen +146,50 frente a +214, con la misma diferencia. En los grupos sin variación de alerta el control reproduce necesariamente la misma elección. Esta comparación retrospectiva describe la escasez de contrastes, no estima el efecto causal ni ofrece una regla que se pueda negociar.

## Contraste económico

Vetar únicamente los rescates alertados habría reducido la peor pérdida de 168 a 153 USD, pero el neto habría bajado de 1.404 a 1.013 y la caída máxima por cierres habría aumentado de 460 a 712. Sin NVDA el neto habría pasado de 902 a 580 y la caída máxima de 349 a 592. Estos cálculos usan una unidad fija sin reemplazo ni reinversión, sobre operaciones ya cerradas en V16.

Reproducción local con Python 3, sin red. Ejecutar `python -B contraste.py` y `python -B composicion.py` en esta carpeta. Ambos aceptan la ruta de senales.csv como argumento. [Resultados de composición](composicion.csv).
