# Corrección salvaguardas ejecutor paper + denominador en crons — 2026-12-26

Orden de Csar: «resuélvelo». Sin órdenes, sin Gateway, prueba seca sintética.

## Ejecutor (`hidden_files/paper/ejecutor_paper_85_15.py`)
Corregidos los 5 hallazgos de la auditoría + 3 afines:
1. **Fail-closed sin precio**: símbolo necesario SIN_PRECIO, errores de
   lectura IBKR y lecturas incompletas entran en `problemas` y bloquean
   TODAS las órdenes. Nunca rebalanceo parcial silencioso.
2. **Frescura de señal**: `--ejecutar` exige
   `--fecha-senal-esperada=YYYY-MM-DD` y `fecha_senal` del ledger debe
   coincidir exactamente; si no, aborta antes de conectar. El cron del
   2027-01-04 pasa `2026-12-31`.
3. **Salidas objetivo 0**: se pide precio y se planifica venta total de
   cualquier ETF/BIL con posición previa y objetivo 0.
4. **Ajenas por secType**: posición con secType != STK (p. ej. opción
   sobre SPY) o símbolo fuera de universo bloquea; corto preexistente
   en el universo también bloquea.
5. **Kill switch re-chequeado** justo antes de cada `placeOrder`
   (y guardas de universo/rol/máx. por orden sin `assert`).
Afines: `next_id` válido exigido al ejecutar; máx. USD 2.000/orden
medido al precio límite; BTC objetivo >0 bloquea todo (sin camino
Paxos implementado, antes era nota y parcial); plan con nombre
timestamped, nunca sobrescribe otra corrida del día.
Plan extraído a función pura `construir_plan()` para prueba sin Gateway.

## Prueba seca
`hidden_files/paper/test_ejecutor_salvaguardas.py`: 13/13 OK
(salida objetivo 0, sin precio bloquea/no bloquea según necesidad,
tramos ≤2.000 al límite, frescura, BTC>0, opción ajena, corto,
errores, next_id, app limpia). Sin órdenes enviadas.

## Denominador completo adoptado por crons
Actualizados con instrucción de sello en
`correccion_auditoria/denominador_registro.jsonl` (SPEC_DENOMINADOR,
validador obligatorio, ausencia nunca cero):
- `elon-shadow-spcx-sello-sesion` (sistema=elon_shadow)
- `vwap-shadow-sello-sesion` (sistema=vwap_shadow)
- `shadow-muse-llm-ciclos` (sistema=shadow_llm, sello diario)
- `primer-rebalanceo-paper-85-15-2027-01-04` (sistema=paper +
  fecha esperada 2026-12-31 + prueba sintética previa)

## Pendiente honesto
- Dry-run real contra Gateway antes del 04-01 (dry-run del 31-dic con
  la señal nueva) — no se conectó hoy.
- Si la señal 31-dic trae BTC>0, el ejecutor abortará: hace falta
  camino Paxos o decisión de Csar antes del 04-01.
- NetLiquidation se registra en el plan (`resumen_cuenta`) pero no
  bloquea: la cuenta paper puede tener saldo distinto del overlay
  USD 10.000; el límite duro sigue siendo nocional objetivo ≤10.000.
