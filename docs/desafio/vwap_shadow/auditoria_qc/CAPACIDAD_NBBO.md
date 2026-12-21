# Disponibilidad de NBBO histórico por tick en QC

La resolución histórica más fina que QuantConnect ofrece para el dataset AlgoSeek US Equity Options es un minuto. AlgoSeek parte de la fuente consolidada OPRA y QC documenta la entrega en barras de minuto, hora y día. La matriz de suscripciones por contrato marca Quote Tick como no disponible en todas las resoluciones. Las barras de segundo corresponden al servicio en vivo. [Ficha técnica de AlgoSeek en QC](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/algoseek/us-equity-options) · [Matriz de resoluciones por contrato](https://www.quantconnect.com/docs/v2/research-environment/datasets/equity-options/key-concepts) · [Histórico en QC Cloud](https://www.quantconnect.com/docs/v2/cloud-platform/datasets/quantconnect/us-equity-options)

## Aplicación a las pérdidas de v2

| Fin de la barra (ET) | Pata larga | Pata corta | Cantidad de salida por pata |
|---|---|---|---:|
| 2026-04-08 09:31 | SPY put 655, vence 14 abr 2026 | SPY put 635, mismo vencimiento | 2 |
| 2026-06-17 14:01 | IWM call 295, vence 2 jul 2026 | IWM call 303, mismo vencimiento | 4 |

Para ambas ventanas, el conteo de Quote Ticks es **no disponible**. La auditoría de minuto verificó que el último tamaño bid de la larga y el último tamaño ask de la corta alcanzaban la cantidad de salida en sus respectivas barras. Cada barra resume un minuto. Para determinar si ambos tamaños estuvieron vigentes al mismo tiempo harían falta la secuencia de actualizaciones del NBBO por contrato, los tamaños por lado y sus marcas temporales. Esa simultaneidad queda indeterminada. [Evidencia agregada de la auditoría original](evidencia.json)

La verificación fue documental. Se cerró sin sonda ni backtest adicional.
