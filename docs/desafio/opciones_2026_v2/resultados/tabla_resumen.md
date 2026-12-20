# Tabla reconstruida F1/F2/F3 — desde exportaciones/

Generada por `python3 reconstruir.py` (clon limpio, sin red).
Bruto a precios ejecutados (spread dentro, no se resta otra vez);
fees explicitas una vez. Teorico = EXIT (bid-debito) - fees totales.

| Corrida | Ops int./QC | Cerrados limpios | Externas | Rechazos | Bruto | Fees rec/QC | Neto cash | Equity rec/QC | Dif. | Ret. QC % | DD QC % | DD planos % | Teorico neto rec/registro |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F1-ORIGINAL | 16/16 | 13 | 2 | 18 | -9826.10 | 97.95/98.95 | -9924.05 | 75.95/1039.95 | 964.00 | -89.6 |  | 0.0 | -1058.95/-1059 |
| F2-ORIGINAL | 16/16 | 11 | 5 | 45 | -9080.83 | 89.50/89.50 | -9170.33 | 829.67/829.67 | 0.00 | -91.7 |  | -91.7 | -2487.5/-2488 |
| F3-ORIGINAL | 10/10 | 9 | 1 | 12 | -6160.00 | 67.12/67.13 | -6227.13 | 3772.87/3772.88 | 0.01 | -62.27 |  | -62.27 | 571.88/572 |
| F1-V2 | 10/10 | 10 | 0 | 0 | -2136.00 | 56.20/56.20 | -2192.20 | 7807.80/7807.80 | 0.00 | -21.922 | 29.9 | -28.9 | / |
| F2-V2 | 14/14 | 14 | 0 | 0 | -2481.00 | 113.40/113.40 | -2594.40 | 7405.60/7405.60 | 0.00 | -25.944 | 27.4 | -25.94 | / |
| F3-V2 | 9/9 | 9 | 0 | 0 | -351.00 | 59.00/59.00 | -410.00 | 9590.00/9590.00 | 0.00 | -4.1 | 21.3 | -19.48 | / |

## Diferencias > USD 0,01 y sin explicar (visibles)

- **F1-ORIGINAL equity**: residual final {'SPY260402P00657000': 1.0} sin fill de cierre en el log; QC lo valora a MTM: diferencia implicita USD 964.00 (= precio 9.64 x 100 si es 1 contrato). FIN_DINERO declara residuales=[]: inconsistencia del log, visible.
- **F1-ORIGINAL fees**: QC +1.00 vs suma de fills del log; sin explicacion en el log (posible fee de un evento no logueado como FILL).
- DD: el de QC usa MTM intradia; el reconstruido solo puntos planos (cash sin posiciones). No son la misma magnitud: diferencia esperada, no error.
- Teorico redondeado en el registro (-1059/-2488/+572) vs reconstruido con fees exactas del log: ver tabla (diferencia de redondeo < USD 1).

## Atribucion teorico -> v2 (demostrable)

Detalle por operacion en `atribucion_teorico_vs_v2.csv`. Causas con evidencia:
1. **Sizing**: original presupuesto fijo USD 1.500; v2 15 % del equity corriente -> pares menores tras perdidas y vetos `presupuesto_pares` (FIN_DINERO v2) -> menos ops (F1 16->10, F2 16->14, F3 10->9) y senales distintas por ocupacion de posicion.
2. **Ejecucion combo v2**: 0 rechazos INVALID y 0 externas en v2 frente a rechazos/externas/margin calls del original (tabla); fills completos de ambas patas.
3. **Precios**: en v2 bruto de fills = pnl_aprox EXIT al centavo (spread ya en bid/ask); la brecha teorico->v2 no es slippage extra, es tamano + conjunto de senales + fees.
4. **F3**: 10 ops original, 9 con cierre no externo en el teorico (1 externa, 2026-11-20, con TP parcial +319 registrado y resto sin registrar), 9 ops v2.
Lo no atribuible operacion a operacion (senales solo en un lado) queda en la columna `clase` del CSV, sin forzar emparejamiento.
