# Ensayo en sombra del screener para Day1 PAPER — Diseño

Fecha: 2026-12-05. Rama: `opus/day1-screener-trial` (worktree `D:\AI_VAULT_IBKR_WORKTREES\day1-screener-trial`, base `0c54190`).
Mandato de origen: "Mandato para Opus — Day1 PAPER · Validar el valor económico del screener" (conversación del propietario, 2026-12-05).
Auditoría de referencia: `D:\Day1_Auditoria_Independiente_20261204` (H04, H07, H11, H14, H15).

## 1. Intención

Responder con un ensayo controlado, en sombra y sin órdenes:

1. ¿Darle al agente un ranking inicial de candidatos (screener) aumenta las oportunidades ejecutables o mejora el neto después de costes?
2. ¿Cuánto valor aporta el modelo frente a seguir mecánicamente ese mismo ranking?

El mandato económico de Day1 no cambia ("Maximize terminal experimental PAPER equity…"). El ranking es asesor: el agente puede ignorarlo y `NO_TRADE` sigue siendo válido.

## 2. Objetivos, no objetivos y antiobjetivos

**Objetivos**
- Runner de sombra reutilizando `AutonomousResearchLoop` y el validador autónomo real.
- Brazos A (control), B (control + ranking asesor), C (referencia mecánica determinista) y A/A (control repetido en un subconjunto).
- Protocolo congelado y versionado (universo, ranking, costes, horizontes, criterios, hash).
- Sonda de cotizaciones que acredite, o descarte, un timestamp de origen verificable por familia.
- Pruebas: validador independiente del ranking, bloqueo sin evidencia, ausencia de ruta de transmisión, aislamiento de escritura, reconstrucción del resumen desde los registros.
- Piloto pequeño con tope de coste escrito antes de empezar.

**No objetivos**
- Conclusión económica definitiva (el piloto valida el instrumento de medida, no la rentabilidad).
- Cambiar Day1, su prompt de producción, su scheduler, sus validadores o sus bases.
- Servicio recurrente o segundo modelo permanente.

**Antiobjetivos (el ensayo fracasa aunque "funcione" si…)**
- Envía cualquier orden, o escribe en la base, el ledger, la memoria o el workspace de Day1.
- Degrada a Day1 (más fallos de proveedor, pacing de IBKR, disco C:).
- B difiere de A en algo más que el ranking.
- Etiqueta como "ejecutable" una oportunidad sin timestamp de origen verificable.

## 3. Restricciones verificadas (2026-12-05 08:30 ET)

| Restricción | Evidencia | Consecuencia de diseño |
|---|---|---|
| Day1 está corriendo (`day1_launch` pid 48968; `codex exec` en curso; IB Gateway escuchando en 4002). | `Get-CimInstance Win32_Process`, `Get-NetTCPConnection`. | El ensayo comparte gateway y cuenta del modelo con producción; necesita límites y criterios de parada. |
| C: tiene 3 GB libres; ahí viven `autonomous.sqlite3` (4,77 GB + WAL) y `autonomy_workspace` (415 MB). | `Get-PSDrive`. | Todo lo del ensayo (worktree, copias de workspace, TEMP, salidas) va en D:. El runner fija `TEMP/TMP` en D:. Parada si C: < 2 GB. |
| ClientIds de Day1: 19739, 19761, 19762, 19791, 19800–19899 (aleatorio, investigación), 19897. | `grep clientId` en `ibkr_paper_30d`. | El ensayo usa un bloque propio **19950–19959**, fuera de todos los anteriores. |
| `AutonomousResearchLoop.run` no persiste ni ejecuta. Persistencia y órdenes ocurren en `run_autonomous_cycle` (`autonomous_runtime.py:442–551`) solo con `database` y `executor`. | Lectura de código. | El runner llama al loop directamente; nunca a `run_autonomous_cycle`, nunca con `database` ni `executor`. |
| `validate_proposal` (`ibkr_research_tools.py:535–621`) exige un what-if real de IBKR (`whatIfOrder`, `whatIf=True`, `transmit=True`; IBKR lo simula). | `ibkr_research_tools.py:2443–2460`. | Ver pregunta abierta Q1. |
| Construir el bundle (`AutonomousStateBuilder.build`) escribe en la base y relee ejecuciones de IBKR (la operación que más falla, H04). | `autonomous_state.py:565, 1182, 1029, 2526`; `persistence.py:381`. | El ensayo no construye bundles: reutiliza el último bundle persistido por Day1 (lectura `mode=ro`). |
| Nada en la ruta autónoma lee `candidate_screen_results`; solo el adaptador de CLI (`trader_invocation.py:636`). | Código y `test_autonomous_architecture_contract.py:42–47`. | El ranking no se escribe en ese campo (ver 5.2). |
| `build_request` exige `gpt-5.6-sol` y `max`; el loop usa 4 rondas, 8 solicitudes por ronda, timeout ≤ 600 s. | `autonomous_runtime.py:58–60`; `autonomous_research.py:367–368, 3075`. | Mismos valores en todos los brazos. |
| Hoy es sábado: sesión regular cerrada hasta el lunes 7-dic 09:30 ET; PAXOS abierto 24x7. | Calendario NYSE. | Sonda y piloto cripto hoy; acciones/opciones/BAG el lunes. |

## 4. Arquitectura

```
Day1 (producción, sin cambios)                Ensayo (D:\AI_VAULT_IBKR_WORKTREES\trial_runs\<run_id>)
autonomous.sqlite3 ──(lectura mode=ro)──► SnapshotSource ──► PairPlanner (elegibilidad, A/A, orden A/B)
autonomy_workspace ──(copia por brazo)──►           │
                                                    ├─► Screener v1 (congelado) ──► ranking + entradas capturadas
                                                    ├─► Brazo A: AutonomousResearchLoop(provider, ShadowToolbox(A))
                                                    ├─► Brazo B: igual + workspace_context["advisory_candidate_screen"]
                                                    ├─► Brazo A/A (subconjunto): segundo A
                                                    └─► Brazo C: reglas deterministas sobre el ranking
ShadowToolbox = PairMarketCache ∘ IBKRResearchToolbox(clientIds 19950–19959) ∘ guardas de solo lectura
Evaluador ex post ──► métricas a horizonte ──► resumen reconstruible desde los JSONL
```

### 4.1 Fuente del snapshot (mi decisión)

- El par parte del **último `TraderInputBundle` persistido por Day1** (`trader_input_bundles`, lectura `mode=ro`, sin `immutable` porque la base está viva).
- Ambos brazos reciben **exactamente** ese bundle (mismo `sha256`, mismo `decision_cycle_id`); solo cambia el `invocation_id` (prefijo `shadow-`).
- Elegibilidad del par, decidida sobre el bundle **antes** de invocar: `reconciliation.status=PASS`, `kill_switch=CLEAR`, `market_context_available`, al menos un sleeve con `entry_eligibility=PASS`, y antigüedad del bundle ≤ 15 min al iniciar el par.
- Alternativa descartada: construir bundles propios (escribe en base, añade lecturas `EXECUTIONS` que son la principal fuente de fallos, y exige copiar 4,8 GB).
- Coste: el par hereda el retraso entre el bundle y la invocación; se registra y es igual en ambos brazos.

### 4.2 Canal del ranking (mi decisión)

- El ranking va en `provider.workspace_context["advisory_candidate_screen"]` **solo en B**. El bundle no cambia.
- Los validadores (`validate_proposal`, `validate_position_action`, `validate_open_order_action`, `_validate_continuity_turn`, `validate_multi_sleeve_payload`, host bindings) reciben `bundle`, no `workspace_context`.
- **Excepción verificada** (revisión de constructor): `validate_economic_feedback_turn` (`autonomous_research.py:3229`, definido en `economic_feedback.py:288`) lee `provider.workspace_context["economic_feedback_policy"]` y `provider.learning_method_definitions`. Por tanto la independencia no es puramente estructural: la prueba 3 (§7) enumera las claves de `workspace_context` que un validador puede leer y verifica que `advisory_candidate_screen` no está entre ellas y que mutarla no cambia ninguna validación.
- Texto fijo que acompaña al ranking: "Advisory starting point produced by a frozen deterministic screener at <capture_utc>. It is not a constraint, a recommendation to trade, or a complete opportunity set. You may ignore it, research other instruments, or choose NO_TRADE."

### 4.3 Contexto del modelo igual en A y B

- `workspace_context` base idéntico: `toolbox.workspace_summary()` sobre una copia del workspace de Day1 tomada al inicio del par (una copia por brazo, en D:, con manifiesto de hashes).
- Contexto derivado de la base (aprendizaje económico, evaluación, priors): ver pregunta abierta Q3.
- Mismo `CodexAutonomousCLIProvider`, modelo, esfuerzo, rondas, solicitudes y timeout. El provider se instancia nuevo por brazo (sin estado compartido).

### 4.4 ShadowToolbox

- Envuelve `AutonomyToolbox(IBKRResearchToolbox(client_id_min=19950, client_id_max=19959, persistent_session=True), AutonomyWorkspace(<copia del brazo>, sandbox=WSL))`.
- **Guardas**: lista blanca de herramientas de lectura (`ACCOUNT_STATE, POSITIONS, OPEN_ORDERS, EXECUTIONS, MARKET_SCANNER, RESOLVE_CONTRACT, QUOTE, HISTORICAL_BARS, OPTION_CHAIN, NEWS_SEARCH, BROKER_FEASIBILITY, WORKSPACE, RUN_RESEARCH_SCRIPT, QUANTCONNECT`). El runner no importa ni instancia `autonomous_execution`, `authoritative_broker_writer`, `broker_writer_capability`, ni ningún executor. Un tripwire en el objeto IB bloquea `placeOrder`/`cancelOrder` y cualquier orden con `whatIf != True`.
- **PairMarketCache** (por par): clave = `(herramienta, argumentos normalizados JSON canónico, ámbito)`; ámbito = par. Se cachean QUOTE, HISTORICAL_BARS, MARKET_SCANNER, OPTION_CHAIN, RESOLVE_CONTRACT, NEWS_SEARCH, ACCOUNT_STATE, POSITIONS, OPEN_ORDERS y BROKER_FEASIBILITY. No se cachean WORKSPACE, RUN_RESEARCH_SCRIPT ni QUANTCONNECT (efectos locales del brazo).
  - Ventana de reutilización: desde el inicio del par hasta inicio + 25 min. Un dato capturado después del cierre de la ventana no se reutiliza.
  - Cada evento registra: hora de la primera observación, edad del dato al usarlo, acierto/fallo y motivo (`HIT`, `MISS_FIRST`, `MISS_WINDOW_CLOSED`, `MISS_ERROR_NOT_CACHED`).
  - Los errores y timeouts **no** se cachean: cada brazo vuelve a llamar, y cada llamada real se registra con latencia y resultado. Así los timeouts del proveedor se miden por separado.

### 4.5 Orden y aislamiento

- Orden A/B: `sha256(run_salt || decision_cycle_id)` par/impar, con `run_salt` fijado en el protocolo. Secuencial (no concurrente) para no duplicar la carga instantánea sobre el gateway y la cuenta del modelo; se registra la diferencia real de tiempo.
- A/A: `sha256(aa_salt || decision_cycle_id) mod 3 == 0`.
- Cada brazo tiene su copia de workspace, su TEMP, su provider y su registro. Nada de un brazo es visible para otro, salvo las respuestas de mercado cacheadas.
- Par no comparable para el análisis económico: diferencia de inicio entre brazos > 20 min, o ventana de caché cerrada antes de que el segundo brazo termine su primera ronda. Cuenta en disponibilidad y se etiqueta.

## 5. Screener v1 y referencia mecánica C (se congelan antes del piloto)

### 5.1 Universo (representación del mandato del propietario)

- **REGULAR**: la instrucción vive en `autonomous_research.py:2281–2305` y `global_opportunity_policy.py:14–58`. Proxy broker-nativo que el propio código prescribe: `MARKET_SCANNER MOST_ACTIVE`, `STK.US.MAJOR`, 50 filas, `market_cap_above=100000`, `stock_type_filter=CORP`; y ETFs con `MOST_ACTIVE`, `stock_type_filter=ETF`, 50 filas.
  - Ambigüedad documentada: el código etiqueta esto como "high-cap/liquidity proxy", no un ranking exacto por capitalización; las ETFs no se ordenan por AUM (IBKR no lo expone en el escáner). Se registra tal cual.
  - Presupuesto (mi decisión, revisión de constructor): 2 solicitudes de escáner (100 filas) + cotización de los **25 primeros STK y 15 primeros ETF** por rango del escáner = 42 solicitudes. El cierre previo sale del campo `close` de la misma cotización (sin barras históricas). Las 60 filas restantes del escáner quedan registradas como universo observado, no puntuado.
- **CONTINUOUS**: contratos PAXOS certificados en `product_capability_snapshot` del bundle (familia `a82d8a2e…`); se excluyen los que no resolvieron en la historia (DOGE: 45/45 fallos). Hasta 8 contratos: 1 cotización + 1 HISTORICAL_BARS (1 h, 2 días) cada uno = ≤ 16 solicitudes.
- Tope del screener por par: **60 solicitudes** (sustituye al "40" anterior).

### 5.2 Ranking

- Datos: solo los capturados en el corte del par (escáner, cotización y barras ≤ corte). Se guarda cada entrada con hora de captura, hash y corte.
- Filtros: precio ≥ 5 USD (REGULAR), bid y ask > 0, spread ≤ 15 pb (REGULAR) / ≤ 20 pb (CONTINUOUS), dato en vivo (`marketDataType=1`).
- Puntuación: retorno desde el cierre previo (REGULAR) o retorno de las últimas 24 h con barras horarias completas (CONTINUOUS), ajustado por spread: `score = ret − spread`. Desempate: menor spread, después símbolo alfabético.
- Tamaño: 10 por sleeve para B. Hash del screener = sha256 del código + parámetros.

### 5.3 Brazo C

- Toma los 3 primeros con `score > 0` (solo largos, instrumento directo). Las opciones quedan fuera de C v1: su precio ejecutable de estructura depende de la sonda (§6); se documenta como límite.
- Tamaño (corregido por el propietario): **nocional normalizado de 1.000 USD por entrada para A, B y C**, con las mismas comisiones, el mismo estándar de evidencia y las mismas reglas de puntuación. El tamaño propio de cada propuesta del agente se reporta como métrica secundaria.
- Entrada y salida: lado ejecutable de una cotización con dato en vivo y hora de origen verificable (§6), al instante de decisión y a 1 h, 4 h, 24 h y cierre de sesión (REGULAR). El cierre de una barra solo sirve para sensibilidad (INFERENCIA); no acredita el precio de salida. Comisiones: IBKR acciones `max(1, 0,005×qty)` con tope 1 % del valor; PAXOS `max(1,75, 0,18 % del nocional)` por lado.
- Comparación modelo frente a C: solo en el **universo común** de instrumentos directos (STK/ETF/CRYPTO). Las propuestas de opciones de A/B entran en A frente a B, no en A/B frente a C.
- Evaluación determinista ex post; ninguna llamada al modelo.

## 6. Cotizaciones: sonda previa y estándar de "ejecutable"

**Sonda** (`trial/probe_quotes.py`, clientId 19950, `readonly=True`, solo lecturas):

- Familias: STK/ETF (SPY, AAPL), OPT simple (SPY call/put cercano a ATM), BAG (vertical SPY), CRYPTO PAXOS (BTC, ETH).
- Por contrato y durante 20 s: `reqMarketDataType(1)`; `reqMktData` en streaming; `reqTickByTickData("BidAsk")`; tick 48 (`RT_VOLUME`) si aplica.
- Registra: contrato exacto (conId, localSymbol), bid/ask/tamaños, **valor crudo del campo `time` en el callback** (`Wrapper.tickByTickBidAsk`, entero epoch), el valor que conserva ib_insync, hora de recepción UTC local, `marketDataType` recibido, códigos de error (354, 10089, 10167, 10197, 162, 200…).
- Clasifica cada caso: sesión cerrada, sin permisos, canal no disponible, sin ticks en la muestra.
- El campo crudo **no** se llama "hora de exchange" hasta acreditar su procedencia (comparación con la hora local de recepción y con `RT_VOLUME`).

**Estándar** (igual para A, B y C):

- **Cotización de verificación** (mi decisión, revisión de constructor): en cuanto un brazo devuelve una propuesta, el runner pide una cotización del contrato exacto con el mismo procedimiento para A, B y C (C la pide en su instante de decisión). Cuenta contra el presupuesto, no la ve el modelo y se registra con su latencia. La edad de la última cotización que vio el modelo se registra aparte como métrica de vigencia (puede venir de la caché del par).
- **Ejecutable** = dato en vivo (`marketDataType=1`) + timestamp de origen verificable para el bid/ask del contrato exacto en la cotización de verificación + límite de la propuesta compatible con ese bid/ask (BUY: ask ≤ límite; SELL: bid ≥ límite) + verificación tomada ≤ 5 s después del retorno del brazo.
- Si solo se acredita la hora de recepción: métrica principal económica **pendiente**; análisis de sensibilidad etiquetado INFERENCIA con tolerancia pre-registrada: recepción ≤ 2 s y edad ≤ 5 s.
- Multileg: precio de estructura = suma de lados ejecutables de cada pata observadas en la misma ventana de 2 s; si no hay patas sincronizadas acreditadas → INDETERMINADO.

## 7. Pruebas (TDD, antes del piloto)

1. **Validador independiente del ranking** (punto de entrada real del runner, proveedor y broker simulados): propuesta NVDA válida, ranking = [SPY] → pasa `validate_proposal` real (con `FakeIB` que responde al what-if) y la comprobación de continuidad; igual con ranking vacío.
2. **Bloqueo sin evidencia**: la misma propuesta sin evidencia de what-if / con advertencia bloqueante / sin plan de continuidad requerido → bloqueada con el código existente.
3. **Los validadores no leen el campo asesor**: mutar `workspace_context["advisory_candidate_screen"]` no cambia ningún resultado de validación (prueba de propiedad sobre varias propuestas).
4. **Sin ruta de transmisión**: (a) análisis estático: el paquete `trial` no importa módulos de ejecución; (b) tripwire: llamar `placeOrder` o un `whatIfOrder` sin `whatIf=True` lanza excepción; (c) el runner no acepta `executor`.
5. **Sin escritura fuera de D:\…\trial_runs**: el runner abre la base de Day1 solo con URI `mode=ro`; prueba con una base temporal y un monitor de rutas escritas.
6. **Comparabilidad**: A y B reciben el mismo bundle (mismo sha), mismo request salvo `invocation_id`, mismo prompt salvo la clave asesora (diff del payload).
7. **Caché**: claves normalizadas, ventana, no cachea errores, registra motivo.
8. **Reconstrucción**: el resumen se regenera idéntico (hash) desde los JSONL.
9. **Smoke simulado** de los cuatro brazos de punta a punta con `SequenceProvider` y `FakeIB`.

## 8. Métricas

Métricas del mandato, congeladas en el protocolo:

1. **Propuesta y oportunidad ejecutable**: propuestas; propuestas que pasan el host (validador autónomo completo); propuestas con evidencia de ejecución (§6). Tasa sobre todos los pares elegibles; pares que favorecen solo a A o solo a B; por sleeve y sesión.
2. **Valor económico** (mi decisión sobre la puntuación, revisión de constructor):
   - Propuestas de entrada de A, B y C se puntúan con la **misma regla**: entrada al lado ejecutable de la cotización de verificación si el límite es compatible; si no, "sin fill" (neto 0, contado). Salida al lado ejecutable a 1 h, 4 h, 24 h y, además, al horizonte declarado por la propuesta (`expected_holding_period` cuando sea parseable; si no, "no declarado"). Comisiones IBKR por lado (§5.3).
   - El valor esperado escrito por el modelo se registra y se contrasta con el realizado.
   - Acciones sobre posiciones u órdenes existentes (CLOSE/REDUCE/CANCEL/MODIFY) se registran y se cuentan aparte; no entran en el neto comparativo, porque C no las genera.
   - Neto por propuesta con cobertura verificable y neto por ciclo elegible; ciclos sin propuesta y valoración indeterminada, por separado.
   - Las lecturas ex post (precios a horizonte) usan HISTORICAL_BARS fuera de la ventana del par y cuentan contra el tope de IBKR.
3. **Latencia**: inicio = `payload.utc_timestamp` del bundle; fases medidas con `time.monotonic()` en el runner (adquisición = suma de llamadas reales; deliberación = tiempo dentro de `provider.next_turn`; validación = tiempo en validadores). El resultado efectivo del brazo es el retorno de `run` (reloj monotónico + UTC). No se usa `created_at_utc`. El runner no escribe eventos `COMPLETED_*`; si se comparan con producción, se documenta que el runtime los escribe después de persistir el resultado.
4. **Fiabilidad y coste**: timeout = sin propuesta en el análisis principal; repetición con pares donde ambos brazos terminaron. Intentos y timeouts en llamadas reales, solicitudes y aciertos de caché, tokens (si el CLI los reporta), símbolos distintos, ciclos sin investigación.
5. **Incertidumbre**: pares válidos, indeterminados y cobertura por horizonte; pares discordantes con intervalo por bootstrap agrupado por sesión/día; 30 propuestas puntuables por brazo = mínimo descriptivo, no prueba de rentabilidad.

## 9. Piloto: tope y estimación (escritos antes de empezar)

- **Tope duro**: 6 pares (12 invocaciones A/B) + 2 invocaciones A/A = **14 invocaciones del modelo**; cada una ≤ 4 rondas, ≤ 8 solicitudes por ronda, timeout 600 s.
- **Reparto** (mi decisión): hasta 3 pares CONTINUOUS el sábado tras la sonda cripto; los otros 3 se reservan para la sesión regular del lunes tras la sonda de acciones/opciones/BAG. Le informo al cerrar cada etapa (sonda, smoke, piloto cripto) antes de seguir.
- **Descarte de pares** (mi decisión): si Day1 actuó sobre el mismo bundle (decisión distinta de NO_TRADE/MONITOR), el par se descarta para el análisis económico, porque el estado de la cuenta ya no coincide con el bundle.
- **Solicitudes a IBKR**: ≤ 60 por par para el screener + ≤ 32 reales por invocación + lecturas ex post → tope **800** en el piloto; HISTORICAL_BARS limitado a 20 por 10 min en el ensayo (IBKR permite ~60 por 10 min por cuenta y Day1 también las usa).
- **Estimación**: ~0,3–0,5 M tokens de entrada por turno (bundle ~340 KB, payload hasta 700 KB) → hasta ~2 M por invocación → **≤ 28 M tokens de entrada** (gran parte en caché del proveedor), **≤ 2,5 h** de reloj.
- **Criterios de parada** (monitor de solo lectura sobre `alerts`/`state_events` de Day1 y del sistema):
  - nuevos `RecoverableProviderInvocationError` o `TransientBrokerStateBuildError` de Day1 durante el ensayo por encima de su tasa de las 24 h previas;
  - `KILL_SWITCH_TRIGGERED` de Day1;
  - error de pacing (162/420) en clientIds del ensayo;
  - C: < 2 GB libres;
  - superar cualquier tope.
  Al parar se registra el motivo y se cierra el run.

## 10. Entregables

SHA y diff de la rama; `trial/PROTOCOL_v1.json` (congelado, con hash); resultados de pruebas; JSONL por brazo; tabla comparativa; resultado de la sonda; comandos de reproducción; qué quedó medido, qué queda pendiente y coste de ampliar.

## 11. Preguntas abiertas para el propietario

- **Q1 — What-if.** El validador autónomo real (`validate_proposal`) exige `whatIfOrder` de IBKR (`whatIf=True`, `transmit=True`; IBKR lo simula y no crea orden). ¿Se considera lectura autorizada para el ensayo? Si no: los brazos usan un stub que devuelve `NOT_EVALUATED`, la métrica "pasa el host" se limita a las comprobaciones estructurales y de continuidad, y la factibilidad del broker queda pendiente.
- **Q2 — Concurrencia con Day1 vivo.** El ensayo comparte IB Gateway 4002 y la cuenta del modelo con producción, y depende de que Day1 siga generando bundles (sin bundles frescos no hay pares). Opciones: (a) correr en paralelo con los criterios de parada de §9; (b) solo en ventanas que usted indique.
- **Q3 — Contexto derivado de la base.** En producción el prompt incluye aprendizaje económico, evaluación, política de feedback económico (que un validador del loop sí aplica), priors y `first_process_bootstrap`, todo construido desde la base (algunos constructores escriben). Opciones: (a) una copia única y limitada de `autonomous.sqlite3` a D: con la API de backup (≈4,8 GB de lectura, una vez por día de piloto) y construir el contexto sobre la copia, igual para ambos brazos; (b) omitirlo en ambos brazos y etiquetar el ensayo como "A ≡ B, contexto no productivo".

Las decisiones marcadas "mi decisión" quedan a su revisión.

## 12. Decisiones del propietario (2026-12-05)

- **Q1 What-if**: broker en solo lectura en este piloto; factibilidad de margen y comisiones = `NOT_EVALUATED`. El validador completo se prueba de punta a punta con FakeIB. Se registran por separado las propuestas que pasan las comprobaciones estructurales y de continuidad. `whatIfOrder` (ib_insync lo envía con `client.placeOrder`) requiere autorización explícita para una fase posterior.
- **Q2 Concurrencia**: sonda acotada y smoke simulado ya. Con un bundle fresco y elegible tras ciclos aceptados de Day1, un solo par A/B secuencial con orden sorteado; verificar impacto en Day1 antes de ampliar. 14 invocaciones y 800 solicitudes son techos. Cuentan la sonda, las calificaciones de contratos, la verificación y las lecturas posteriores. Parada según §9.
- **Q3 Contexto**: contexto efectivo de producción en ambos brazos, congelado con hash (incluida `economic_feedback_policy`). Resultado del intento de exportar solo lo necesario: los constructores escriben (`learning_cache.py:58,77`; `learning_evaluation.py:42-44`), exigen rowids, secuencias y metadatos de esquema preservados, y leen todos los resultados aceptados con sus bundles. Por eso se usa un respaldo consistente a D: por tanda y los constructores corren sobre la copia. Si solo se pudiera medir con contexto reducido, el resultado se etiqueta como prueba de instrumentación.
- **Correcciones a 951df28**: P&L principal con bid/ask verificable al horizonte; el cierre de barra solo como sensibilidad. C con las mismas reglas de costes, evidencia y tamaño comparable; comparación del valor del modelo frente a C en el universo común de instrumentos directos. Las 25 acciones y 15 ETFs se registran como cobertura parcial frente al mandato de explorar las 50 de mayor capitalización e incluir ETFs.
- **Hecho verificado para §6**: en ib_insync 0.9.86, `Wrapper.tickByTickBidAsk` recibe `time` (entero) pero guarda `self.lastTime` (hora local de recepción). La sonda debe capturar el valor crudo envolviendo el callback en su propia instancia.
