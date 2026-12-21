# Contexto para Codex — desafío «sistema que aprende y opera» (2026-12-17)

**Ranking de las 09:25 y señal original de Yoel.** [Resultados por período y operación, corridas QC y estado del universo ampliado](yoel_apertura/README.md).

**Actualización para Muse, 21/12/2026.** [Resultados finales de Yoel 0DTE, historial de pruebas y evidencia por operación](yoel_0dte_20261221/README.md).

Documento de traspaso. Si estás leyendo esto al volver, empieza por aquí,
después `AGENTS.md` de la raíz y los tres documentos compañeros en esta
misma carpeta. Todo lo afirmado aquí distingue lo verificado de lo
inferido y de lo no verificable sin la base canónica ni el Windows de
Csar. Sin secretos: este documento no contiene credenciales ni debe
añadírselas.

---

## 1. Qué pasó y por qué existe esta rama

- El 2026-12-17 Csar lanzó un **desafío**: evaluar la estructura de todo
  AI_Vault, recursiva y profundamente, y demostrar que con lo desarrollado
  más lo necesario se puede crear un sistema que **aprenda y opere
  distintos instrumentos en IBKR con ganancias sostenidas**, obteniendo
  el mayor dinero posible. Csar deja de guiar paso a paso: avance
  autónomo, actualizaciones ante logros o cambios significativos, y el
  modelo **no se entrega como válido hasta superar el 90 % de seguridad**
  (su criterio de §4). El uso del LLM de Codex como operador y la
  autonomía del agente quedaron expresamente cuestionados por los pocos
  resultados: había que decidir con datos si el LLM se mantiene y en qué
  rol.
- Csar se quedó **sin tokens en Codex** y el 2026-12-17 **autorizó
  implementar en el repo** para que, al volver, Codex no pierda contexto
  ni haya que rehacer el trabajo. Esa autorización es la razón de esta
  rama; no es una autorización general permanente ni cambia los límites
  de §4.
- Rama: **`muse/desafio-sistema-aprende-opera`**, basada en
  **`ec15779b`** («Recover filled credit combos from broker evidence and
  reconcile their legs», punta de `codex/day1-paper-gap-followup` el
  2026-12-17). **El push está pendiente de acceso**: si estás leyendo
  esto en el repo remoto, el push ya ocurrió; si lo lees en un worktree
  local, verifica con `git status` / `git log` qué hay commiteado y qué
  no antes de asumir nada. Publicación y sincronización local son
  estados distintos (ver `AGENTS.md`): nada de esta rama está desplegado
  en el Windows de Csar ni validado allí hasta que exista evidencia de
  esa máquina.
- El trabajo de medición previo (Fases 1–3, §2) se hizo fuera del repo,
  en el workspace de Muse; esta rama trae al repo los documentos
  implementables y los módulos mínimos que de ellos se derivan (§5). Los
  informes completos de Fase 1/2 (auditoría, evaluación del LLM,
  familias) no están en el repo: sus conclusiones y cifras clave están
  resumidas aquí con sus cautelas, y los documentos que sí viajan son la
  ficha 85/15, el protocolo paper y la spec de verdad económica.

## 2. Estado del desafío: Fases 1–3 (y una medición posterior)

### Fase 1 — Auditoría profunda + evaluación del LLM

- **El sistema que puede ganar dinero no existe todavía en el repo;
  existe el esqueleto para operarlo y medirlo.** Day1
  (`ibkr_paper_30d/`, ~121 módulos / ~71k líneas en la punta auditada)
  es una máquina de autoridad/procedencia seria — escritor único,
  ledger de sleeves, reconciliación, aprendizaje por familia — sin
  ninguna señal con edge demostrado dentro: la única fuente de señal
  era el LLM operador, con producción económica indemostrada.
- **Brain/Chat Brain, el motor financiero autónomo y las estrategias
  históricas son archivo, no base.** Brain es andamiaje conversacional
  muerto desde mayo–septiembre de 2026; el motor nunca operó nada
  verificable; las estrategias históricas son una campaña de minería en
  QuantConnect cuyos resultados fuera de muestra colapsan o están
  contaminados por selección. Day1 es independiente de todo eso (cero
  imports verificado) y no debe empezar a heredarlo.
- Proporción invertida en Day1: research+LLM ~13,2k líneas y ejecución
  ~6,9k frente a ~30k de lanzamiento/épocas/continuidad/validación/
  auditoría/canarios. Se construyó el juzgado antes que el acusado:
  sobra procedimiento, falta la estrategia.
- **La ejecución es la pieza más sólida; la salida autónoma, la deuda
  crítica.** `ec15779b` reconoce combos llenados al instante (el credit
  vertical canario del 17-dic: 2 patas de entrada + 2 de salida
  **asistida por el propietario**, −21,75 $ con comisiones,
  reconciliación e inventario plano correctos, 0 posiciones). Pero no
  hay stops nativos en broker, la única salida real fue asistida y la
  cualificación de salida autónoma sigue sin demostrar. Prioridades
  acordadas con Csar el 17-dic, en orden: 1) entrada y salida
  completamente autónomas, 2) eliminar rechazos recurrentes/latencia,
  3) tokens por decisión aceptada, 4) benchmarks cash/SPY/BTC,
  5) screener V3 controlado, 6) revisar la cuarentena n=5
  (penalización progresiva), 7) costo de oportunidad de la inacción.
- Dos ledgers económicos vivos (sleeve autoritativo declarado vs
  experimento legado que aún proyecta equity/posiciones): la dualidad
  es la deuda contable central. Benchmarks y reporte diario de 4
  categorías no estaban implementados (`reporting.py` devolvía
  `UNAVAILABLE_NOT_FABRICATED` para el benchmark gap).

### Fase 1 — Veredicto sobre el LLM (operador vs investigador)

**Acotar el LLM a investigador-supervisor en shadow y retirarlo como
operador en tiempo real hasta que supere el protocolo pre-registrado**
(§5, `llm_shadow.py`; protocolo en `Protocolo_Validacion_Paper.md` §9).
Esto evalúa al LLM **dentro del loop** (Codex CLI como operador), no a
Codex como programador del sistema: ese rol produjo el código y no está
en cuestión aquí.

Evidencia versionada que sostiene el veredicto:

- Hasta el 2026-11-15 (canónico de Csar): 4.095 resultados, 4.044
  ciclos aceptados, 111 `PROPOSE_TRADE` (2,7 %), 71 fills (41 canarios +
  30 del modelo). El PnL de esos 30 fills no consta: su calidad
  económica es **desconocida, no refutada**.
- Diciembre: cero órdenes en cada intento registrado. Noche 11→12-dic
  (piloto de selección obligatoria): **283 intentos, 122 rechazados
  (43 %), 38 timeouts, 0 órdenes, 0 fills, 35,7 M tokens de entrada**
  (+797k de salida; ≥126k de entrada por intento, ratio entrada/salida
  ≈45:1 — el costo es contexto reenviado, no razonamiento). El 10-dic:
  1 invocación aceptada frente a 37 rechazadas y 15 timeouts en 2 h
  20 min. El 11-dic el turno del modelo agotó el objetivo de 30 s en
  5/5 casos frente a sondas de broker de 0,14–0,81 s. Las tres
  cualificaciones del 13-dic murieron antes del envío en obligaciones
  de evidencia.
- El cuello se movió de «no propone» (noviembre) a «muere en validación
  antes de enviar» (diciembre). Matiz de equidad: esos rechazos miden
  la interfaz modelo↔host, no la calidad del juicio de mercado; parte
  del estorbo es del host (contratos que crecen con cada fallo, prompt
  reconstruido de ~480 KB, 86 % historia de decisiones previas).
- Valor añadido demostrado frente a un determinista: **ninguno** en la
  evidencia versionada (ninguna hipótesis de familia registrada y
  validada prospectivamente, ninguna detección de anomalía atribuible
  al modelo). Valor investigador: plausible, potencial, no demostrado.
  De ahí shadow con carga de la prueba sobre el LLM, no retirada total
  ni continuidad como operador.

### Fase 2 — Familias y combinaciones: ninguna cruza el 90 %

- **Combinación 85/15** (85 % TSMOM multiactivo en 9 ETFs + 15 % TSMOM
  BTC, señal mensual, rebalanceo mensual; spec congelada en
  `Ficha_Medicion_Combinacion_85_15.md`): **P_éxito 0,882 base /
  0,874 con costos ×2**, CAGR neto 15,7 %, Sharpe 1,32, max DD −15,5 %,
  vol 11,5 %, correlación diaria entre componentes 0,15. Cifras
  corregidas el 2026-12-17 (el código original tenía pesos «pegajosos»
  que hacían que lo medido no coincidiera con la spec escrita; paquete
  v2). **Es un techo optimista**: ventana 2015–2026 = era BTC y
  componentes elegidos a posteriori; la P verdadera fuera de muestra es
  probablemente menor, y el CAGR no es una promesa.
- Añadir venta de volatilidad (proxy PUT) sube la P base tres milésimas
  en el mejor punto (85/15+PUT15: 0,885/0,874) dejando la ×2 igual:
  ruido de bootstrap, no una mejora. Las opciones no son palanca hacia
  el 90 % con datos públicos; su familia solo se puede medir con
  cadenas bid/ask o fills paper propios.
- Candidatos históricos revalidados (`ibkr_10k_growth`, dual momentum
  táctico): medidos, descartados, con la minería documentada. Añadirlos
  **baja** la P. No reabrirlos sin evidencia nueva.
- **Ninguna combinación medida supera el 90 % en base y ×2.** Presentar
  ventanas cortas benignas elegidas a posteriori (p. ej. bootstrap solo
  2023–2026) como cruce del 90 % sería exactamente la minería que el
  criterio de Csar prohíbe.
- Medición posterior (Fase 4, tercera fuente): 21 candidatas nuevas
  (carry con hurdle, tendencia en universos no solapados, primas
  factoriales/estacionalidad/crédito) con specs declaradas antes de
  medir; ninguna cruza el 90 % en base y ×2 al combinarse. Lo más
  cercano es diluir con T-bills/quality (sube la P bajando volatilidad,
  no añadiendo prima, y ni así pasa el ×2). Conclusión: el techo ~0,88
  es estructural para este capital e instrumentos con datos públicos;
  P=0,90 exigiría Sharpe de cartera ~1,44–1,48. La palanca que queda
  no es otra cesta: es cerrar el bucle operativo y acumular evidencia
  en vivo en paper.

### Fase 3 — Paquete de medición en paper (documentos en esta carpeta)

- `Protocolo_Validacion_Paper.md`: validación **pre-registrada** de la
  familia 85/15 — 12 meses mínimo antes de juicio económico, endpoint
  primario 24 meses, extensión única a 36; P combinada con backtest
  descontado (α=0,25 propuesto, pendiente de confirmación de Csar);
  tabla honesta de qué haría falta para declarar >90 % (replicar el
  CAGR del backtest dos años deja la familia en ~0,90/0,87: suspenso,
  no declaración; cruzar exige vivo ~+25 %/año sostenido o evidencia de
  otra familia poco correlacionada); reglas de parada e invalidación;
  brazo shadow LLM con etapas A/B (§9).
- `Verdad_Economica_Spec.md`: spec implementable sobre Day1 —
  cualificación de salida autónoma como requisito previo, benchmarks
  congelados + colector de precios, reporte diario con 4 categorías
  separadas, atribución en el fill, un solo ledger económico, resumen
  por familia con incertidumbre, cuarentena progresiva en lugar del
  corte n=5. Cada punto con estado actual, cambio mínimo y criterio de
  aceptación.
- Nada de Fase 3 se ha ejecutado como validación viva: son documentos
  implementables pendientes de las decisiones de §6.

## 3. Documentos compañeros en `docs/desafio/`

| Archivo | Qué es |
|---|---|
| `CONTEXTO_PARA_CODEX.md` | Este traspaso. |
| `Ficha_Medicion_Combinacion_85_15.md` | Spec congelada de la familia `COMBO_85_15_TSMOM` v1, evidencia 0,882/0,874 con cautelas, predicción/invalidación y las tres decisiones de Csar. Copia del paquete v2. |
| `Protocolo_Validacion_Paper.md` | Protocolo pre-registrado de validación paper + brazo shadow LLM. |
| `Verdad_Economica_Spec.md` | Spec de verdad económica única y salida autónoma cualificada. |

## 4. Decisiones de Csar que NO se reabren

Estas decisiones sobreviven a la pérdida de contexto; no las reviertas
silenciosamente ni las «mejores» sin su aprobación explícita.

1. **Mandato PAPER (2026-12-01):** se retiene el prompt agresivo actual
   y la prioridad de multiplicar capital. El objetivo sigue siendo
   *«Maximize terminal experimental PAPER equity over the remaining
   experiment horizon»*. No sustituirlo por preservación de capital ni
   reglas fijas de riesgo porcentual. El aprendizaje mejora la verdad
   de la evidencia; no elige la estrategia ni autoriza órdenes.
2. **Selección obligatoria (2026-12-11):** en ciclos Day1 PAPER
   elegibles ordinarios se selecciona y justifica la mejor alternativa
   ejecutable entre las variantes evaluadas y se propone para
   ejecución; la abstención pasiva está bloqueada en un ciclo elegible.
   El modelo conserva elección de mercado, instrumento, setup, tamaño,
   investigación y salida. Se mantienen gates de broker/seguridad,
   pausas genuinas de seguridad, gestión de exposición y reglas
   físicas de canario. (En el brazo **shadow** el LLM sí puede decir
   `NO_TRADE`: allí se mide juicio, no obediencia; eso no contradice
   esta regla, que rige el camino vivo.)
3. **Criterio 90 % (vigente desde 2026-11-21):** solo se propone una
   estrategia como válida si P_éxito > 90 % — bootstrap por bloques de
   que la esperanza neta y el retorno neto a 12 meses tras costos IBKR
   sean positivos, **también con costos ×2**, specs fijas sin minería
   de parámetros. Los USD 10.000 son capital de medición para validar
   un edge, no una apuesta. Que la ficha 85/15 se preparara conociendo
   su 0,882 fue una excepción expresa de Csar (2026-12-16), **no** un
   abandono general del umbral.
4. **Tres decisiones 85/15 (2026-12-16):** asignación **real** en paper
   (fills económicos, no shadow), contabilidad **overlay** sin mover
   capital entre sleeves (el costo de transferencia es cero por
   construcción: un pequeño optimismo que debe seguir nombrándose al
   leer resultados) y BTC en paper por **IBKR/Paxos**.
5. **Benchmarks congelados:** REGULAR = cash y SPY; CONTINUOUS = cash y
   BTC. La diferencia contra benchmark es *gap/regret*, nunca PnL
   perdido real.
6. **Aprendizaje mínimo primero (veredicto 2026-11-15, con las dos
   ampliaciones autorizadas después):** cada operación enlazada a
   familia/método, tesis, predicción cuantificada, horizonte,
   invalidación, costos previstos y resultado neto real; resumen por
   familia con incertidumbre; cartera shadow de oportunidades
   rechazadas separada de fills reales; reporte diario por sleeve con
   4 categorías separadas. Las ampliaciones que Csar autorizó y ya
   están en el código: feedback forzado (2026-11-27: cuarentena de
   familia tras ≥5 cierres con esperanza negativa — en revisión hacia
   penalización progresiva, prioridad 6 — y obligación de adaptar tras
   6 ciclos sin candidato) y selección obligatoria (punto 2).
   Rechazados expresamente y no reintroducir: nuevos caminos de
   autoridad, autoajuste de umbrales, presupuesto obligatorio de
   exploración, cuota de operaciones, reinicio automático de la
   medición, tratar el costo de oportunidad como pérdida real. Los
   valores numéricos de aquel documento v1 eran propuestas no
   validadas, no umbrales aprobados: no codificarlos como límites.
7. **Fuente económica autoritativa:** `sleeve_ledger_events`, no los
   campos legados de orders/fills. Al auditar el experimento hay que
   revisar también las ramas, no solo `main` (el repo tiene cientos de
   ramas remotas y `main` no lo contiene todo).
8. **Límites de la autonomía concedida:** nada de dinero real, nada de
   tocar el Windows de Csar ni la base canónica, nada de cambiar
   credenciales/seguridad (hilo separado), nada de gastar dinero, sin
   aprobación explícita. Decisiones reservadas a Csar: capital real,
   cambios de specs ya decididas, abandonar el 90 %.

## 5. Metodología (cómo se mide aquí)

- **Specs fijas y pre-registro:** cualquier cambio de parámetro =
  familia nueva con historial propio; los criterios de éxito/parada se
  fijan antes de correr y cambiarlos reinicia el reloj de medición.
- **Bootstrap por bloques** (21 días, 10.000 réplicas en la evidencia
  85/15) de esperanza neta anualizada > 0 **y** retorno neto a 12
  meses > 0, en base y con **costos ×2** (comisiones IBKR modeladas:
  ETF mín. USD 1/orden/instrumento + 5 pb/lado; cripto 0,18 %, mín.
  USD 1,75 + 5 pb/lado, a nocional USD 10.000).
- **Sin minería:** rejillas de pesos pre-declaradas, ventanas no
  elegidas a posteriori, resultados negativos publicados igual que los
  positivos. Un número sin su ventana y sus cautelas no es evidencia.
- **PAPER only.** Paper no prueba rentabilidad con dinero real ni
  escalabilidad; no presentarlo como si lo hiciera.
- **Fail-closed:** dato corrupto o no verificable = rechazo o
  observación indeterminada contada y reportada, nunca fabricada.
  Precio no verificable no se rellena; fill no reconocido al cierre
  pausa y genera incidencia, no se ignora.
- **Un solo escritor** autorizado hacia el broker; shadow sin autoridad
  de broker y sin contaminar categorías reales (categoría separada,
  excluida de PnL real, cuarentena y estadísticas inyectadas al brazo
  determinista; resultados shadow no se inyectan al LLM hasta cerrar el
  bloque; el brazo determinista no ve las propuestas del LLM antes de
  decidir).
- **Manifiesto y procedencia:** cada despliegue regenera el manifiesto
  del kernel y exige `ApprovedHead`/recertificación para el HEAD real,
  como ya hace el sistema. Nunca editar aprobaciones, bindings,
  recibos protegidos, época/reloj ni estado de broker para que un gate
  pase. No arrancar/armar/reiniciar servicios solo porque vuelvan los
  créditos.
- **Etiquetar la evidencia:** verificado en código/git, inferido, o no
  verificable sin la base canónica/Windows. Cocientes derivados,
  marcados como derivados.

## 6. Qué se implementa en esta rama (intención por módulo)

Módulos nuevos en `ibkr_paper_30d/` derivados de Fase 3. Esto describe
la **intención** de cada pieza; el detalle exacto lo ajusta el
coordinador commit a commit — verifica siempre contra `git log` y el
código presente antes de dar un módulo por hecho, completo o cableado.
Ninguno de estos módulos, por sí solo, arranca la validación viva ni
autoriza órdenes: la integración viva es trabajo posterior (§7).

| Módulo | Intención |
|---|---|
| `combo_85_15_tsmom.py` | Señal determinista de la familia `COMBO_85_15_TSMOM` v1 según la ficha: pesos objetivo mensuales de los 9 ETFs (fracción de retornos 63/126/252 positivos ÷ 9, vol targeting 10 % con tope 1) y BTC largo/flat (retorno 252 días calendario), combinación 85/15. Puro y testeable; no envía órdenes. |
| `benchmark_series.py` | Series de benchmarks congelados (cash/SPY para REGULAR, cash/BTC para CONTINUOUS) y cálculo de gap/regret contra la cartera, sustituyendo el `UNAVAILABLE_NOT_FABRICATED`. Gap/regret nunca es PnL real. |
| `daily_economic_report.py` | Reporte diario con las 4 categorías separadas (real, shadow/rechazadas, benchmarks/gap, incidencias según la spec) desde el ledger único, sin mezclar categorías. |
| `progressive_quarantine.py` | Penalización progresiva por familia (factor de tamaño según evidencia e intervalo, con reevaluación automática) en lugar del corte binario n=5, con suelo/techo solo por seguridad. |
| `autonomous_exit.py` | Piezas para la cualificación de salida autónoma: reconocimiento generalizado de fills (parciales inmediatos, no-BAG), protección nativa en broker y watchdog verificado sin proveedor LLM, según `Verdad_Economica_Spec.md` §1. |
| `llm_shadow.py` | Registro de decisiones pareadas determinista vs LLM sin órdenes: dataclasses de decisión (ciclo, sleeve, instrumento, lado, tamaño, precio de referencia, timestamp, latencia, tokens, aceptación/timeout/reparaciones), puntuación a precios ejecutables bid/ask según lado con costos ×1 y ×2 (comisión mínima/proporcional parametrizada), `NO_TRADE` puntuado 0 con regret opcional, categoría `SHADOW_LLM` separada que nunca suma a PnL real, agregados por brazo (n, esperanza neta, win rate, tokens por decisión aceptada, supervivencia/timeouts, latencia) y valor añadido por ciclo pareado, y criterios de etapas A/B como funciones puras. Fail-closed ante datos corruptos; duplicados por id idempotentes si el payload es idéntico y rechazados si difiere. |
| `docs/desafio/*.md` | Este traspaso + ficha 85/15 + protocolo paper + spec de verdad económica. |

Etapas del brazo shadow (pre-registradas, implementadas como gates en
`llm_shadow.py`):

- **Etapa A — viabilidad:** ≥100 ciclos elegibles, supervivencia
  (válidas con ≤1 reparación) ≥90 %, timeouts ≤5 %. Solo
  supervivencia/latencia/costo; si no pasa, no se gasta en economía.
- **Etapa B — economía:** ≥60 operaciones shadow cerradas **por brazo**
  (el gate de código comprueba el tamaño muestral; el juicio económico
  P(esperanza neta shadow > 0 con costos ×2) ≥0,90 **y**
  P(valor añadido vs determinista > 0) ≥0,90 por bootstrap por bloques
  es posterior y separado). Reinstaurar al LLM como operador exige
  pasar A, presupuesto de tokens y ese doble listón en B. Retirarlo
  del loop si falla A dos bloques seguidos, valor añadido negativo con
  P≥0,90 en B, o costo por decisión >2× presupuesto.

## 7. Qué falta y en qué orden

1. **Integración viva de los módulos de §6** en el loop Day1 sin romper
   el escritor único ni el manifiesto: cablear señal 85/15, colector de
   precios para benchmarks, reporte diario, cuarentena progresiva y
   registro shadow con su persistencia y presupuesto de tokens. Cada
   paso con su criterio de aceptación de la spec en verde antes del
   siguiente; manifiesto regenerado y recertificación por despliegue.
2. **Cualificación de salida autónoma en el Windows de Csar**
   (prioridad 1, requisito previo): ensayo documentado con evidencia de
   broker — entrada y salida completas sin intervención en ETF con fill
   parcial, BTC y (si se van a operar opciones) combo de 2 patas;
   matar el proceso de research con posición abierta y comprobar que
   stop nativo/watchdog protege y el ledger reconcilia al volver. Sin
   esto, ningún ciclo cuenta como económico.
3. **Benchmarks en vivo durante 20 días** de mercado con colector
   funcionando y gap/regret reportado a diario, como prueba de la
   regla de medir antes de juzgar familias con ella.
4. **Protocolo paper:** arranque solo tras el veredicto de Codex sobre
   el paquete v2 del 85/15, los requisitos previos de la spec y las
   decisiones pendientes de Csar (abajo). Reloj de 12/24/36 meses según
   el protocolo; miradas trimestrales solo de seguridad/invalidación.
5. **Decisiones pendientes de Csar** (no asumirlas): arrancar o no y
   cuándo; presupuesto semanal duro de tokens/intentos del brazo
   shadow; confirmar α=0,25 y endpoint de 24 meses (o fijar otros
   **antes** de arrancar); umbral duro de pérdida acumulada por familia
   para la parada de seguridad; benchmark cash 0 % o T-bill; alcance
   del ensayo de cualificación (¿combo de opciones ahora o solo
   ETF+BTC?); si se gasta medición en la familia de opciones o todo va
   al 85/15 y a cerrar el bucle operativo; cadencia de actualización
   que quiere recibir.
6. Después, y solo con evidencia: aprendizaje calibrado completo
   (resumen por familia con incertidumbre en la ruta viva, shadow de
   inacción), screener V3 controlado como trial prospectivo, y
   cualquier tercera fuente medida en vivo, no en backtest.

## 8. Cómo continuar y verificar

- Lee primero `AGENTS.md` (decisiones del dueño y contrato de
  aprendizaje) y el runbook que allí se indica; inspecciona rama, HEAD
  y estado del worktree. Reanuda desde la evidencia commiteada; no
  repitas implementación ya hecha porque una conversación se
  compactara.
- Tests de un módulo nuevo, por ejemplo el shadow:

  ```bash
  python -m pytest tests/ibkr_paper_30d/test_llm_shadow.py -q -p no:cacheprovider
  ```

  Y la suite Day1 afectada por cualquier cambio antes de darlo por
  bueno; en Windows, la suite completa y la recertificación del HEAD
  real según el runbook de despliegue. Registra archivos cambiados,
  tests significativos, identidades de manifiesto y acciones locales
  pendientes en el runbook antes de cerrar trabajo sustancial.
- Manifiesto: regenerar y verificar el manifiesto del kernel para el
  HEAD exacto en cada despliegue (identidad y conteo de archivos en el
  recibo); un manifiesto viejo no certifica código nuevo.
- Si un número de este documento y el código discrepan, gana el código
  verificado — y corrige este documento en el mismo cambio.

## 9. Riesgos y qué no hacer

- **Complejidad autoalimentada:** cada fallo ha añadido un contrato que
  puede rechazar. No añadir contratos de validación nuevos para el LLM
  en la ruta de las familias deterministas: su peaje no debe contaminar
  la medición. No reescribir el paquete ni traer código del
  Brain/motor financiero.
- **No borrar** el ledger legado ni ramas como «limpieza» sin decisión
  de Csar; la dualidad de ledgers se resuelve migrando la autoridad,
  no destruyendo evidencia.
- **No mover la portería:** ni declarar >90 % antes del endpoint, ni
  parar por «ya va bien», ni extender por «casi llega» fuera de la
  extensión única, ni ajustar la spec para rescatar una familia
  descartada (eso sería otra familia y otro protocolo).
- **No contaminar:** shadow nunca suma a PnL real, cuarentena ni
  estadísticas del brazo determinista; el determinista no ve propuestas
  del LLM antes de decidir; resultados shadow no se inyectan al LLM
  hasta cerrar el bloque. Cambiar modelo/prompt/universo/elegibilidad
  del brazo shadow reinicia el bloque.
- **SPOFs conocidos:** Windows único, escritor único, proveedor Codex,
  SQLite única. El manifiesto inmutable convierte cada fix en
  ceremonia: asumirlo y planificar despliegues, no saltárselo.
- **Seguridad:** hilo separado y prioritario cuando Csar lo active; no
  tocar credenciales ni publicar nada sensible en esta rama. Este
  documento y los módulos de §6 no contienen secretos y deben seguir
  sin contenerlos.
- **Honestidad de estado:** no afirmar que el Windows está actualizado,
  validado u operativo sin evidencia de esa máquina; no afirmar edge,
  PnL o P_éxito que la evidencia no sostenga; un suspenso se reporta
  como suspenso.

---

*Preparado el 2026-12-17 durante la ausencia de tokens de Codex, con
autorización de Csar de implementar en el repo. Al volver: verifica,
corrige lo que el código contradiga y sigue por §7.*

## 10. Commits de esta rama (añadido por el coordinador, 2026-12-17)

Base: `ec15779b` (punta de `codex/day1-paper-gap-followup`). En orden:

1. `37ba79e3` docs(desafio): contexto completo para Codex y documentos de medición.
2. `4c55c85f` feat(day1): señal pura COMBO_85_15_TSMOM según spec congelada v2.
3. `2b4bab89` feat(day1): benchmarks congelados con gap/regret sin fabricar
   (incluye `reporting.py` aceptando el gap calculado; sin datos sigue
   `UNAVAILABLE_NOT_FABRICATED`).
4. `f5e840f4` feat(day1): reporte diario de 4 categorías nunca sumadas.
5. `21cd812d` feat(day1): cuarentena progresiva por factor de tamaño
   (tras interfaz; `economic_feedback.py` vivo intacto, cableado pendiente).
6. `a66539e4` feat(day1): reconocimiento generalizado y protección de salida
   autónoma (lógica pura + dobles; ensayo físico en Windows pendiente).
7. `f2183a26` feat(day1): registro shadow pareado determinista vs LLM.
8. Commit de manifiesto: `IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json`
   regenerado con la CLI de `kernel_manifest.py` porque `reporting.py`
   (raíz del kernel) cambió; los módulos nuevos no están importados por
   ninguna raíz y por eso no entran en el cierre (109 archivos, igual que
   la base). Si al cablearlos pasan a ser dependencia de una raíz,
   regenerar el manifiesto en el mismo cambio y recertificar en Windows.

Tests de lo nuevo: 305 passed (292 nuevos + 13 de reporting), cobertura
97–100 % por módulo nuevo (99 % total). Suite completa en Linux antes de
los cambios: 2.970 passed / 176 failed / 196 skipped, con 7 archivos
Windows-only no coleccionables (`pywintypes`/`win32ts`); los fallos son
preexistentes del entorno Linux y la lista quedó registrada por el
coordinador fuera del repo. Nada de esto está desplegado ni validado en
el Windows de Csar.

## 11. Avances del 2026-12-18 (añadido por Muse)

Resumen completo en `docs/desafio/avances_2026-12-18.md`, con documentos
fuente en la misma carpeta. En corto:

- Opciones `OPT_PUTSPREAD_SPY_25D_MENSUAL` medidas en QuantConnect con
  cadenas reales: CAGR 1,98 %, Sharpe −0,063, drawdown 21,7 %.
  Descartadas sin retocar; no son tercera fuente.
- Paridad del 85/15 confirmada en QC dentro del rango pre-registrado
  (equity USD 51.754 vs USD 50.545 local; CAGR 15,84 % vs 15,60 %).
  P honesta sin cambio: 0,8814/0,8703 < 0,90. Pendiente fijar la
  definición de la señal BTC (252 días calendario en la ficha vs 252
  observaciones alineadas en el código) y re-medir el impacto.
- Tanda de familias 2 medida en QC y descartada entera por el criterio
  pre-registrado: overnight SPY (Sharpe 0,098), pares Gatev (−0,105) y
  PEAD (0,156). Diez candidatas más descartadas en diseño, contadas en
  la multiplicidad.
- Inventario del hive completo (420 ramas): 0 candidatas con evidencia
  económica vinculada; shortlist de 3 hipótesis re-especificadas como
  falsificaciones baratas (MR intradía microfuturos linaje PF100, ORB
  con relative volume publicado, momentum cross-sectional baja rotación).
- Conexión IBKR de solo lectura operativa vía Tailscale hacia el Gateway
  paper (puerto 4002, client ID 19762 separado del 19761, sin capacidad
  de enviar órdenes en el código). Datos de acciones/ETF en tiempo real
  suscritos; futuros e índice VIX solo retrasados. El único escritor
  sigue siendo el agente Day1 en el Windows de Csar.
- Brazo shadow: primer día completo el 2026-12-18, Etapa A 13/100
  (resumen en `docs/desafio/shadow/`).

## 12. Tanda de familias 3 medida (2026-12-18, noche)

Pre-registro y resultado en `docs/desafio/TANDA_FAMILIAS_3_PREREGISTRO.md`
y `docs/desafio/RESULTADO_TANDA_FAMILIAS_3_2026-12-18.md`. Cuatro
familias medidas en QuantConnect con spec congelada y criterio de
descarte previo (Sharpe neto < 0,6): **las cuatro descartadas**.

- PUTSPREAD_IVR (venta de volatilidad solo con IV rank alto): CAGR
  0,80 %, Sharpe −0,273. Condicionar no rescata la familia.
- MR_INTRADIA_MES (RSI(2) intradía en microfuturo): −65,11 % acumulado,
  Sharpe −0,468, DD 72,4 %.
- MOMENTUM_XS_MENSUAL: CAGR 10,52 % / Sharpe 0,453 sin screener y
  8,98 % / 0,419 con screener mecánico punto-en-el-tiempo. El screener
  no se ganó su sitio en la comparación controlada; descartado sin
  retocar umbrales. La familia no llega ni a «positiva».
- ORB_RVOL: −25,37 % neto, Sharpe −0,855; en bruto +USD 1.379 y fees
  USD 3.916 a USD 10.000. La fricción mata el intradía amplio.

El 85/15 sigue siendo la única estrategia positiva (P honesta
0,8814/0,8703) y ninguna está validada al 90 %. El espacio de
backtests de esta clase queda cerrado; el siguiente valor está en
evidencia en vivo (protocolo paper del 85/15, shadow Etapa A) y en
asignación aprendida entre fuentes débiles, no en otra familia del
mismo tipo. Roll yield quedó aparcada sin falsificar, con pre-registro
propio pendiente si se retoma.
