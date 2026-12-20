# Exportaciones: qué hay, qué falta y licencia de datos

Fuente: 6 logs de backtest QC descargados el 2026-12-20
(`browser_downloads/sess-2279982331/*.txt`, identificados por backtest_id
en su primera línea). Parseo: `../exportar_logs.py`.

## Archivos

| Archivo | Contenido |
|---|---|
| `eventos.csv/.json` | Todas las líneas del log parseadas (889): timestamp, tipo, operación, símbolo, qty/px/fee, detalle original |
| `senales.csv` | ENTRY por operación: score, spot, strikes, vencimiento, débito, ancho, pares, spreads de pata, BB |
| `ordenes_eventos.csv` | ORDER_EVENT INVALID, Order Error (duplica al anterior), EXIT/EXIT_INTENTO/VERIFICADA, ENTRY_OK, POS_CERRADA_EXTERNA, ASSIGNMENT_CLEANUP, margin calls |
| `fills.csv` | Fill por pata (386): símbolo OCC/sub-yacente, qty, px, fee, cashflow bruto, clase (opción/sub-yacente/vencimiento sin valor/asignación QCC), `operacion_id` y tipo de atribución |
| `operaciones.csv/.json` | Una fila por operación (75) con salidas, externa sí/no y P&L teórico registrado |
| `posiciones.csv` | Cantidad neta del símbolo tras cada fill + cash y fees acumuladas |
| `equity_diaria.csv` | Cash al cierre de cada día con fills (sin MTM), fees acumuladas, nº posiciones abiertas, equity QC conocida al final |

Atribución a operación: por símbolo de pata (última operación con ese
símbolo); fills de subyacente por asignación se atribuyen a la última
operación abierta (`atribucion=heuristica_subyacente_ultima_op`) — es la
única atribución no demostrable fila a fila; no afecta totales por corrida.

## Faltantes declarados (no están en los logs)

1. **Equity diaria marcada a mercado (MTM) y DD intradía**: el log solo
   trae equity en ENTRY v2 y en FIN_DINERO. `equity_diaria.csv` es cash
   tras fills, no equity MTM. El DD de QC (v2: 29,9/27,4/21,3 %) no es
   reconstruible al centavo desde el log; `reconstruir.py` da el DD sobre
   puntos planos como cota reconstruible, etiquetado como tal.
2. **Cadenas de opciones completas** (bid/ask/delta de todos los strikes
   cada minuto): no exportadas; solo constan los contratos elegidos,
   débito y spreads de pata en ENTRY y el bid del spread en EXIT.
   Sin la cadena no se puede re-simular la selección de strikes fuera de QC.
3. **Órdenes enviadas sin fill con su ID y hora exacta de envío**: constan
   los rechazos INVALID y los margin calls, no el libro de órdenes completo.
   Los `Order Error` duplican al `ORDER_EVENT` INVALID: no contar dos veces.
   Los margin calls duplican fills ya registrados como `FILL`: no sumar.
4. **Precio MTM del residual F1-original** (1 contrato
   SPY260402P00657000): implícito USD 964,00 por diferencia contra equity
   QC; no hay línea de valoración ni de cierre en el log.
5. **Fee de USD 1,00 en F1-original** (QC 98,95 vs 97,95 en fills) y
   USD 0,01 en F3-original: sin línea en el log que lo explique.
6. **Sub-yacente minuto a minuto y greeks**: solo spot en ENTRY.
7. **Vetos por día**: solo el conteo agregado en FIN_DINERO, no la serie.

## Licencia / cómo obtener los datos legalmente

- Lo exportado aquí es **salida del algoritmo propio** (logs de las
  corridas de la cuenta) y cifras agregadas del backtest: se puede
  versionar como evidencia propia. No contiene credenciales, tokens ni
  datos de cuenta.
- Las **cadenas históricas de opciones** subyacentes son datos de mercado
  licenciados por QuantConnect a la cuenta suscriptora para uso dentro de
  su plataforma; no se redistribuyen en este paquete y no deben extraerse
  en masa fuera de los términos de QC. Para reproducir: correr el código
  de `codigo/` en la propia cuenta QC (proyectos enlazados en
  `../registro_corridas.json`) o con Lean local + datos con licencia
  propia (p.ej. OPRA vía proveedor autorizado: Cboe DataShop, Polygon/
  Massive, Theta Data, ORATS — cada uno con su licencia; verificar
  términos vigentes antes de redistribuir cualquier extracto).
- Los precios puntuales que aparecen en los logs (fills, débito, spreads
  de las patas operadas) son el registro de ejecución de la propia
  corrida, necesarios para auditarla; no son una base de datos de mercado.
