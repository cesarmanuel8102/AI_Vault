# Matrix V16 · decisión tras la revisión adversarial

[Fallo del juez tras ver los datos](JUEZ_POST.md) · [Resultados y fuentes](resultado/INFORME.md) · [Prerregistro](PROTOCOLO.md)

Mantener V14-E como referencia. La alerta S señala deterioro, pero no justifica vetar todas las compras. Se activó en 26 de 64 entradas directas. Identificó 17 de las 34 pérdidas y rechazó 9 de las 30 ganancias. El ahorro fue 709 USD frente a 666 de beneficio omitido. Sin NVDA ahorró 574 frente a los mismos 666. La diferencia entre universos proviene de tres pérdidas en NVDA evitadas por 135 USD. El beneficio sin el mejor día diferencial es negativo en ambos universos. El principal riesgo de cola observado fue una put SPY del 05/02/2026 con pérdida de 168 USD. Entró por rescate, fuera del alcance del veto.

Raman defendió predefinir una ventana corta y limitó la búsqueda de parámetros. Noether planteó comparar el impulso con VWAP. Feynman consideró la confirmación conjunta de SPY y QQQ y su concentración en las mismas compañías. Hubble objetó la profundidad histórica y el uso de precios que aún no se habían formado. Hooke resolvió las objeciones antes de medir, y después mantuvo la referencia. Las 10 pruebas locales verifican el cálculo del veto, sus límites temporales, los rescates y la contabilidad. No prueban el valor predictivo futuro.

## Diagnóstico posterior a la corrida · solo calls

[Desglose por lado](resultado/diagnostico.csv) · [Carteras reconstruidas](resultado/solo_calls_exploratorio.csv) · [Código](calls.py)

Se reconstruyó una regla posterior a los resultados a partir de las filas individuales de V14-E y S en QC. Se aplicó S solo a calls directas y se mantuvieron todas las puts y rescates. No hubo otra corrida de QC para esta restricción. La equivalencia contable requiere el tamaño fijo de un contrato, sin solapamientos ni reinversión.

| Universo | Operaciones | Neto USD | Adicional | Peor | DD de cierres | Pérdidas evitadas | Ganadoras sacrificadas | Neto estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Con NVDA | 83 | 1680 | +276 | −168 | −367 (3,62 %) | 10 | 1 | 1258,50 |
| Sin NVDA | 60 | 1116 | +214 | −168 | −256 (2,52 %) | 8 | 1 | 796,50 |

La única ganadora sacrificada fue AAPL el 03/02/2023 por 51 USD. Las otras 10 sumaban pérdidas de 327 USD, u 8 por 265 sin NVDA. En cambio el veto en puts redujo el neto 233 USD, o 306 sin NVDA. En 2024 y 2025 no hubo vetos en calls. En 2026 sin NVDA solo intervinieron TLT y SPCX. El intervalo descriptivo sin NVDA [−14, +472] incluye cero. El análisis por lado se eligió al observar la divergencia de resultados y los intervalos no corrigen esa selección. La recomendación es medir esta hipótesis congelada en sombra con observaciones nuevas. No declarar una mejora validada.

