# Verdad económica única — especificación implementable sobre Day1

**Fecha:** 2026-12-17 · **Base:** punta `codex/day1-paper-gap-followup`
(`ec15779b`) de `ibkr_paper_30d/`, auditoría Fase 1 y evaluación del LLM.
**Propósito:** que exista una sola verdad económica medible — un ledger,
benchmarks congelados, atribución en el fill, reporte diario — y que la
salida autónoma esté cualificada antes de que cualquier familia opere con
asignación real en paper. Es requisito previo del
`Protocolo_Validacion_Paper.md`: sin esto, los ciclos no cuentan como
económicos.

**Principio:** reutilizar lo existente, cambios mínimos, sin arquitectura
nueva. Cada punto lleva estado actual con `archivo:línea`, cambio mínimo
propuesto y criterio de aceptación verificable. Nada de esto se ha
implementado; es la spec para que Csar se la proponga a Codex cuando quiera.

---

## 1. Cualificación de salida autónoma (requisito previo, prioridad 1)

### Estado actual
- Reconocimiento post-send sólido tras `ec15779b`: une orden completada +
  ejecuciones padre BAG con validación estricta fail-closed, suprime el
  resumen BAG solo si las patas explican unidades/fees, clasifica agregados
  viejos sin doble conteo (`autonomous_execution.py`, `autonomous_state.py`,
  `continuity_binding.py`, `sleeve_ledger.py` en el commit). No cubre fill
  parcial inmediato que desaparece del snapshot ni el mismo patrón fuera de
  BAG [auditoría §2.3].
- Salida: código presente (`CLOSE/REDUCE` vía LLM con re-chequeo de tamaño;
  planes de continuidad + `continuity_watchdog.py`), **no demostrada en
  vivo**. La única salida real (17-dic, credit vertical) fue asistida por el
  propietario; la cualificación definida en el runbook exige exit del agente
  verificado por pata, sin posiciones ni órdenes vivas, piloto pausado.
- Protección solo software: sin bracket/OCA/stop nativos en broker — no hay
  `stopPrice`/`auxPrice`/`ocaGroup`/`parentId` en el paquete; las órdenes
  vivas son `LMT` (`authoritative_broker_writer.py:494,601,832,1819`). Si el
  host muere, la posición queda desnuda salvo órdenes vivas.

### Cambio mínimo
1. **Reconocimiento generalizado:** extender la unión orden-completada +
   ejecuciones a fills parciales inmediatos y a instrumentos no-BAG con el
   mismo patrón de desaparición del primer snapshot. Todo fill no reconocido
   al cierre del día genera evento de incidencia y pausa (§7 del protocolo),
   nunca se ignora ni se fabrica.
2. **Stops nativos en broker:** para posiciones de familias deterministas,
   orden de protección nativa (STP o bracket según instrumento) colocada por
   el único escritor 19761 en el mismo acto que la entrada o inmediatamente
   tras el reconocimiento, con orderRef atribuido a la familia. El watchdog
   de continuidad queda como segunda red, no como única.
3. **Watchdog verificado:** el plan de continuidad debe demostrar en ensayo
   que cierra sin proveedor LLM y sin intervención, con el host de research
   detenido.
4. **Ensayo de cualificación** (antes de contar ciclos económicos): entrada
   y salida completas sin intervención en al menos: (a) ETF con fill parcial,
   (b) BTC, (c) combo de opciones de 2 patas si se va a operar opciones.
   Incluye matar el proceso de research con posición abierta y comprobar
   que stop nativo/watchdog protege y el ledger reconcilia al volver.

### Criterio de aceptación
- Ensayo documentado con evidencia de broker: 0 intervenciones, 0 posiciones
  y 0 órdenes vivas al final, reconciliación e inventario plano correctos,
  cada fill reconocido y atribuido en el ledger único.
- Test de regresión en la suite para fill parcial inmediato y no-BAG
  desaparecido del snapshot (con fakes del patrón del 17-dic).
- Si el ensayo falla, no arranca la validación paper. Sin excepciones.

## 2. Benchmarks congelados + colector de precios

### Estado actual
`reporting.py:375` devuelve literalmente
`"benchmark_gap": "UNAVAILABLE_NOT_FABRICATED"` y
`"capital_utilization": "UNAVAILABLE_FROM_CLOSED_FILL_PROJECTION"`. Falta el
colector de precios benchmark, no solo el cálculo [auditoría §2.3]. Existe
infraestructura de observación de mercado (`market_observation.py`,
`market_observation_collector.py` con `ObservationConfig.symbols/cadence`,
`market_observation_ledger.py`) pensada para evidencia de decisión, no para
series benchmark diarias persistidas.

### Cambio mínimo
1. **Colector benchmark:** reutilizar el colector de observaciones en modo
   lectura para registrar, cada día de mercado y con timestamp/fuente:
   cierre SPY (ajustado por dividendos cuando la fuente lo dé; si no, se
   declara precio sin ajustar y se usa siempre el mismo), cierre BTC
   (IBKR/Paxos, misma fuente que opera el sleeve continuo), y cash = 0 %
   (o T-bill si Csar lo fija antes de arrancar; por defecto 0, declarado).
   Persistir en tabla propia append-only con hash, como el resto del sistema.
2. **Benchmarks congelados** (decisión de Csar 2026-11-15, no se reabren):
   REGULAR = cash y SPY; CONTINUOUS = cash y BTC; combinado overlay =
   mezcla 85/15 SPY/BTC buy-and-hold con rebalanceo contable mensual,
   fijada antes de arrancar. La diferencia se reporta como **benchmark
   gap/regret, nunca como PnL perdido**.
3. `build_economic_learning_report` (`reporting.py:338`) sustituye el
   `UNAVAILABLE_NOT_FABRICATED` por el gap calculado desde el colector; si
   falta un precio, el reporte lo marca ausente con código, no interpola en
   silencio.

### Criterio de aceptación
- 20 días de mercado consecutivos de serie benchmark completa y reconciliable
  contra una fuente externa (p. ej. cierre oficial SPY) dentro de tolerancia
  declarada.
- Reporte diario muestra gap/regret por sleeve y combinado; un día sin
  precio aparece como ausente, no como cero.

## 3. Reporte diario con las 4 categorías separadas

### Estado actual
Hay proyección de aprendizaje económico con familias y shadow separado
(`reporting.py:338-379`, `shadow.included_in_actual_pnl = False`), pero no
consta reporte diario con las 4 categorías del veredicto de Csar ni
utilización de capital (`capital_utilization` no disponible, arriba). No hay
`build_daily` en el paquete.

### Cambio mínimo
Reporte diario automático (tras el cierre, generado desde el ledger único +
colector benchmark), por sleeve y combinado overlay:
- **Categoría 1 — fills económicos:** PnL neto realizado/no realizado,
  comisiones, posiciones, utilización de capital, por familia.
- **Categoría 2 — canarios técnicos:** fills, costo neto del día y acumulado
  (el canario del 17-dic costó 21,75 $: eso es costo de cualificación, no
  PnL de estrategia, y debe verse como tal).
- **Categoría 3 — shadow:** resultado shadow del día y acumulado, incluido
  `SHADOW_LLM`, marcado siempre como no real.
- **Categoría 4 — propuestas sin ejecutar:** conteo y motivos (expiración,
  validación, NO_TRADE), para medir el peaje sin contaminar el PnL.
- Benchmarks del día y gap/regret acumulado; estado de reconciliación,
  incidencias, intervenciones humanas.
Las categorías nunca se suman entre sí; el total económico es solo la 1.

### Criterio de aceptación
- Reporte generado sin intervención durante 20 días de mercado, cifras
  trazables a eventos del ledger (cada número con su fuente), y un día con
  canario + shadow + propuesta rechazada muestra las 4 categorías separadas
  y el PnL económico sin contaminar.

## 4. Atribución en el fill (no por unión posterior)

### Estado actual
`method_family` existe en los esquemas de propuesta
(`autonomous_research.py:855,926,954`) y la proyección agrupa por familia,
pero la atribución fill→familia se hace por unión posterior en diagnósticos
(`decision_diagnostics.py:759,772` lee `sleeve_ledger_events` y une), sin
lot accounting: frágil ante parciales, patas BAG y renombrados [auditoría
§2.3]. El break-even se calcula a `FULL_SLEEVE_NOTIONAL`
(`execution_economics.py:54`), no al tamaño real.

### Cambio mínimo
1. La orden nace con `family_id` + `family_version` + tesis/predicción/
   horizonte/invalidación (para familias deterministas, la predicción de la
   ficha) y esos campos viajan: propuesta → orden (orderRef) → fill →
   evento del ledger. El fill hereda la atribución; nadie la reconstruye.
2. Lotes: cada fill de entrada abre lote con familia, cantidad, precio y
   comisión; cada salida cierra lote(s) FIFO dentro de la misma familia e
   instrumento y produce PnL neto del lote. Parciales y patas BAG son lotes
   por pata con enlace al combo.
3. Break-even y costos previstos se calculan y registran **al tamaño real de
   la posición**, con costos fijos y proporcionales separados (la corrección
   aceptada el 17-dic: al 10 % del sleeve no es automáticamente ~10×).

### Criterio de aceptación
- En el ensayo de §1, cada fill (incluido parcial y pata de combo) aparece
  en el ledger con familia/versión/lote sin ninguna unión posterior, y el
  PnL por familia del reporte cuadra con la suma de lotes al céntimo.

## 5. Un solo ledger económico

### Estado actual
Dos ledgers vivos: `sleeve_ledger_events` (hash-chain, semántica en
`payload_json`; esquema en `multi_universe_schema.py:30,82-83`) es la verdad
declarada de capital por sleeve, pero servicio y ciclo aún proyectan
equity/posiciones desde el legado `autonomous_ledger_events`
(`experiment_ledger.py:81,124,132`; `cli.py:207`; `persistence.py:13,54`).
Verdad partida = aprendizaje narrativo [auditoría §5.5].

### Cambio mínimo
1. `sleeve_ledger_events` queda como **único** ledger económico: toda
   proyección de equity/posiciones/PnL por sleeve y familia lee de ahí.
2. `autonomous_ledger_events` pasa a solo-lectura histórica: se deja de
   escribir en él en la ruta viva; se conserva para auditoría de épocas
   pasadas. Sin migración destructiva ni borrado.
3. Reconciliación diaria ledger↔broker por sleeve como gate del reporte: si
   no cuadra, el reporte lo dice y el protocolo pausa (§7 del protocolo).
4. La semántica en `payload_json` se mantiene (no reescribir el esquema),
   pero los campos económicos críticos (familia, lote, comisión, categoría)
   se validan al escribir con el contrato existente de aprendizaje
   (`learning_contracts.py`).

### Criterio de aceptación
- Grep de la ruta viva: ninguna proyección económica lee
  `autonomous_ledger_events`; ningún evento nuevo se escribe en él durante
  20 días de mercado.
- Equity por sleeve del reporte = proyección del ledger único =
  reconciliación con broker, tres cifras iguales o incidencia documentada.

## 6. Resumen por familia con incertidumbre

### Estado actual
La capa de aprendizaje existe y el resumen por familia se inyecta cada ciclo
sobreviviendo a la compactación (`economic_feedback.py`,
`autonomous_research.py:842,2159,2193`; caché en `learning_cache.py:16`
sobre `MODEL_FILL_IMPORTED`/`MODEL_FILL_COMMISSION_ADJUSTED`). Sin n no
aprende, y no consta intervalo de incertidumbre en lo inyectado.

### Cambio mínimo
El resumen por familia (inyectado y en reporte) incluye siempre: n de lotes
cerrados, PnL neto medio por lote, win rate, ganancia/pérdida media,
esperanza neta, **intervalo de incertidumbre** (bootstrap por bloques o
intervalo t con n declarado; con n < 10 se marca «sin evidencia» en vez de
dar un número), régimen y antigüedad de la evidencia, y P_éxito de la
familia si aplica. Lo que se inyecta al LLM shadow es este resumen, no
historia cruda.

### Criterio de aceptación
- Con datos sintéticos de n conocido, el resumen reproduce n, esperanza e
  intervalo calculados a mano; con n < 10 muestra «sin evidencia».

## 7. Cuarentena progresiva (sustituye el corte n=5)

### Estado actual
`economic_feedback.py:24`: `MINIMUM_CLOSED_TRADES_FOR_QUARANTINE = 5`;
`:114` cuarentena si n ≥ 5 y neto agregado < 0; `:408` rechazo
`ECONOMIC_FEEDBACK_METHOD_QUARANTINED`. Cinco cierres con esperanza negativa
es ruido: la probabilidad de cuarentenar una familia con esperanza verdadera
positiva pero varianza alta es grande, y el corte binario no reevalúa.
Csar ya compartió esta preocupación el 17-dic y recomendó penalización
progresiva con reevaluación.

### Cambio mínimo
Sustituir el corte por penalización progresiva basada en evidencia:
1. **Factor de tamaño** por familia: `f = clamp(0,25; 1; P_esperanza>0)`
   estimado con el intervalo de §6 (con n < 10, f = 1: sin evidencia no se
   penaliza ni se premia). La familia sigue operando reducida, generando la
   evidencia que el corte binario le negaba.
2. **Reevaluación automática** en cada cierre: si la evidencia mejora, f
   sube solo; no hace falta intervención ni «descuarentenar» a mano.
3. **Suelo y techo duros solo por seguridad**, no por estadística: pérdida
   acumulada de familia > umbral fijado por Csar antes de arrancar, o
   invalidación de la ficha, sí paran la familia (eso es gestión de riesgo,
   no inferencia con n=5).
4. Todo cambio de f queda registrado con su n e intervalo: auditable.
Para la familia 85/15 del protocolo, f se aplica al nocional overlay; si f
< 1 durante la validación, se declara en el reporte porque altera la serie
medida (la P se calcula sobre lo realmente operado, y se anota el f medio).

### Criterio de aceptación
- Simulación con familia sintética de esperanza positiva y varianza alta:
  nunca queda bloqueada del todo por ruido; con esperanza negativa
  sostenida, f cae al suelo en un número de cierres declarado.
- Ningún rechazo `ECONOMIC_FEEDBACK_METHOD_QUARANTINED` por n=5 en la ruta
  viva tras el cambio.

## 8. Orden de implementación y qué no hacer

1. §1 cualificación de salida (sin esto, nada cuenta).
2. §5 un solo ledger + §4 atribución en el fill (la verdad).
3. §2 benchmarks/colector + §3 reporte diario (el juicio).
4. §6 resumen con incertidumbre + §7 cuarentena progresiva (el aprendizaje).
Cada paso con su criterio de aceptación verde antes del siguiente; manifiesto
regenerado y `ApprovedHead` por despliegue, como exige el sistema actual.

**Qué no hacer:** no reescribir el paquete ni traer código del Brain/motor
financiero; no borrar el ledger legado ni ramas; no añadir contratos de
validación nuevos para el LLM en la ruta de las familias deterministas (su
peaje no debe contaminar la medición); no codificar los valores rechazados
de la v1 (25 pb, 2×, 0,5 %, 1,5 %, 6 %, cuotas) como límites.

## 9. Decisiones que quedan para Csar

1. Umbral duro de pérdida acumulada por familia para la parada de seguridad
   de §7.3 (antes de arrancar).
2. Cash benchmark: 0 % o T-bill.
3. Si el ensayo de cualificación de §1 incluye combo de opciones ahora o se
   limita a ETF+BTC (lo que la familia 85/15 necesita) y opciones se
   cualifica cuando exista familia de opciones que medir.
