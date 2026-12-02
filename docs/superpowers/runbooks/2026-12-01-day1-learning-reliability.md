# Day1: aprendizaje fiable, evaluación dual y reanudación

## Estado y decisión del propietario

Rama de entrega: `codex/day1-learning-reliability`. Base: `056fc920b05ba73c2af8afa8d3cb1ee1619af521`, que incluye la optimización de consumo de PR #405. Publicada como PR #406 en borrador contra `codex/day1-consumption-efficiency`. La comprobación del remoto y la ruta local constan al final de esta guía.

César autorizó implementar el análisis completo y conservar el prompt actual. La prioridad sigue siendo maximizar el capital terminal PAPER y buscar multiplicarlo. No se introducen objetivos de preservación excesiva, porcentajes fijos de riesgo, estrategias preseleccionadas ni una obligación de operar.

Diseño: `docs/superpowers/specs/2026-12-01-day1-learning-reliability-design.md`.
Plan y progreso: `docs/superpowers/plans/2026-12-01-day1-learning-reliability.md`.
Punto de entrada persistente: `AGENTS.md` en la raíz.

## Qué recibirá el modelo

Al siguiente ciclo ordinario autorizado, el runtime reconstruye `workspace_context.learning_evaluation` desde eventos verificados y el workspace. Incluye protocolo, definiciones recientes, comparaciones vigentes, presupuesto observado, resultados congelados y memoria pertinente. El texto de `_prompt_payload` y su mandato se conservan; se amplían datos, esquemas opcionales y herramientas disponibles.

Los cálculos se ejecutan localmente con Python/SQLite. No se añade otra invocación LLM para medir resultados, revisar métricas, registrar planes o reconstruir memoria. Los ciclos operativos conservan su cadencia y sus comprobaciones. Los créditos deben estar disponibles para que el modelo pueda volver a razonar; esta entrega no los repone ni simula su disponibilidad.

### Evidencia

- Cantidad e inventario siempre incluyen fills válidos, aunque sus comisiones estén pendientes. Cierre completo y costos conocidos son requisitos para puntuar un round trip.
- Fills parciales de una misma orden/propuesta se acumulan. Las vinculaciones ambiguas se excluyen explícitamente.
- Las comisiones tardías se incorporan a la interpretación efectiva y se distinguen de la fecha del movimiento de caja. La importación conserva los bytes iniciales del fill; el costo confirmado se reconcilia por separado, incluso si es cero. No se mezclan los libros legacy y sleeve.
- Shadow conserva contrato, evidencia citada, tiempo y ventana de scoring. Evidencia incompleta queda pendiente. Un cambio bruto observado no se trata como ganancia ejecutable.
- `actual.closed_trades` conserva hechos individuales completos en la proyección local. El contexto limita a veinte los detalles cerrados/pending más recientes, manteniendo todos los agregados, cobertura e inventario abierto.
- Las horas de apertura/cierre son horas de registro en el ledger, etiquetadas `LEDGER_RECORDED_AT`; no se inventa la hora de ejecución del broker.
- El snapshot actual de `ib_insync` solo acredita la hora local de recepción: no demuestra cuándo se formó cada precio. Se conserva `transport_received_at_utc` y se declara `source_price_time_status=UNKNOWN`. Scoring shadow V3 y una afirmación EXECUTABLE basada en quotes requieren evidencia explícita que vincule precio y tiempo de fuente; no se inventa esa evidencia ni se hacen consultas adicionales. Combinaciones BAG se distinguen por todas sus patas canónicas, además de conservar el vencimiento.

### Disciplina

La cuarentena existente agrega alias antes de evaluar cinco cierres con expectativa neta negativa. La ausencia de candidatos se calcula por sleeve desde elegibilidad histórica del host. Un scanner, un contrato resuelto o un quote fallido no demuestra haber evaluado una oportunidad.

ADAPT requiere texto y `methodology_revision` verificable: artefacto, contenido, padre y reglas diferentes. Cambiar nombre, ID de request o referencias no prueba adaptación. Las obligaciones informativas conservan su necesidad original y exigen evidencia pertinente. Históricos se verifican por fechas y resolución de las barras, no por la hora de descarga; una necesidad compuesta debe acreditar todos sus componentes. La semántica libre que no pueda verificarse queda pendiente; no se presume resuelta. La atribución de progreso/EXECUTABLE a un sleeve usa las familias y sesiones autenticadas del host: ambigüedad conserva estado desconocido, sin suposiciones fijas para futuros o FX.

## Cómo proponer y comparar métodos

Usar WORKSPACE `write` en `experiments/learning/`. Las definiciones y planes se registran al inicio del siguiente ciclo. Elegir un inicio suficientemente posterior a ese ciclo; un plan llegado tarde se rechaza y debe proponerse con un nuevo ID y ventana futura. No modificar un ID previamente registrado.

### 1. Definición inmutable

Documento JSON con todos estos campos:

```json
{
  "schema": "DAY1_METHOD_DEFINITION_V1",
  "method_id": "mi-metodo",
  "version": 1,
  "parent_version_sha256": null,
  "capital_sleeve": "REGULAR_SLEEVE",
  "method_family": "FAMILIA_ELEGIDA_POR_EL_MODELO",
  "thesis": "Hipótesis económica verificable elegida por el modelo",
  "instrument_scope": ["TIPO:INSTRUMENTO"],
  "holding_horizon_seconds": 3600,
  "entry_rule": "Regla de entrada concreta",
  "exit_rule": "Regla de salida concreta",
  "invalidation_rule": "Condición de invalidación concreta",
  "cost_assumptions": {"fees_usd": "2.00", "slippage_bps": "1.0"},
  "evidence_refs": ["referencia-observada"]
}
```

Es un ejemplo de formato, no una estrategia ni una estimación de costos recomendada. Los valores reales son responsabilidad del modelo con evidencia actual. El identificador de versión es `sha256_json(documento)` con el serializador canónico del repositorio; no confundirlo con el hash de los bytes del archivo. La versión siguiente incrementa `version`, referencia el hash de su padre y mantiene identidad y familia canónica. Modificar solo etiquetas no acredita una revisión.

Para ADAPT, `methodology_revision` declara `method_id`, `version`, `definition_sha256`, `parent_version_sha256`, `artifact_path`, `artifact_sha256`, `change_summary` y `validation_plan`. El padre debe estar registrado o leído de forma verificable, y la nueva definición debe leerse/escribirse con éxito en el ciclo.

### 2. Contrato prospectivo

Escribir otro JSON con `schema=DAY1_LEARNING_TRIAL_V1`, `trial_id`, `capital_sleeve`, `incumbent_version_sha256`, `candidate_version_sha256`, `hypothesis`, `start_at_utc`, `end_at_utc`, `minimum_observations_per_arm`, `required_expectancy_improvement_usd`, `maximum_provider_attempts`, `maximum_known_tokens`.

Las fechas incluyen zona horaria. Los tres contadores/límites son enteros positivos; la mejora requerida es un decimal finito no negativo. Ambos hashes identifican definiciones registradas del mismo sleeve. No puede haber ventanas superpuestas en un sleeve/ámbito. No se crea ni cambia automáticamente una estrategia por registrar este contrato.

Al proponer una entrada, incluir el `method_version_sha256` registrado. Los trades históricos sin ese dato siguen aportando contexto y política de familia, pero no entran retroactivamente en un ensayo nuevo. Una orden aceptada antes del ensayo tampoco puede incorporarse por llenarse después: se verifican secuencia/hora de la aceptación y scope del bundle, además de la apertura posterior al registro.

Un JSON mal formado se rechaza individualmente y queda identificado por hash; no borra la evidencia económica válida del ciclo. Los rechazos terminales no se vuelven a procesar sin un contenido nuevo. Dependencias ausentes pueden reintentarse, dando prioridad a archivos nuevos para no bloquear la cola.

### 3. Evaluación y calibración

Antes del final fijado, el estado es PENDING. Después es INSUFFICIENT_EVIDENCE, CANDIDATE_SUPPORTED o CANDIDATE_NOT_SUPPORTED. Solo cuentan cierres actuales atribuibles, abiertos después del registro y dentro del intervalo. La evaluación final usa los datos conocidos al final del intervalo y se congela; comisiones registradas después no reescriben el ganador. Los reportes actuales sí muestran esas correcciones posteriores.

Las muestras pueden diferir en exposición y oportunidades; la comparación es descriptiva y no demuestra causalidad ni rentabilidad sostenida. No hay promoción automática, levantamiento de cuarentena o bypass de gates.

Declarar `proposal.forecast_basis=REALIZED_NET_PNL_AT_POSITION_CLOSE` únicamente cuando `expected_value` y `probability_profit` predigan ese resultado neto al cierre. Solo entonces se calculan error de pronóstico y Brier. `confidence` nunca se transforma en probabilidad; los pronósticos legacy ambiguos no se puntúan. Se informa duración observada según registro del ledger y fees reales.

### 4. Presupuesto y eficiencia

Cada intento del proveedor se registra antes de lanzar el proceso (`provider_attempt_started`) y su cierre usa el mismo `attempt_id` (`provider_attempt`). Un inicio sin cierre tras una interrupción cuenta una vez, con costo desconocido. Se suman input/output conocidos sin duplicar cached/reasoning; faltantes permanecen visibles. Los intentos de un ciclo compartido pueden atribuirse conservadoramente a ambos trials: sus totales no se suman para calcular gasto global. Estos límites acotan el trabajo opcional del ensayo; no son una estimación de créditos del plan ni un interruptor de gestión operativa.

Antes de cada proceso, incluidos reintentos y reparaciones, se actualiza el presupuesto usando recibos duraderos. Al agotarse un límite, `next_action=STOP_OPTIONAL_TRIAL_WORK_BUDGET` y las llamadas operativas siguientes dejan de atribuirse al ensayo agotado. Mientras falten resultados maduros, `WAIT_FOR_MATURE_NEW_EVIDENCE`. No repetir hipótesis/datos sin nueva evidencia. Las observaciones y la gestión de posiciones siguen bajo el circuito existente. Este es un límite contable y una instrucción para el trabajo opcional; no cancela una llamada ya iniciada ni limita todo el gasto operativo.

Las métricas locales reutilizan una caché por versión de cálculo y watermarks; fills, fees, bindings o hipótesis nuevos invalidan la caché. Un NO_TRADE aceptado o un evento de sleeve no económico no obliga a reproducir los fills. La tabla derivada `learning_projection_cache` conserva una sola proyección reemplazable; no acumula snapshots completos en el ledger. Su ausencia solo obliga a reconstruir; un hash incorrecto se rechaza. El watermark de todas las decisiones aceptadas se conserva aparte al registrar un ensayo.

## Memoria que sobrevive a otra sesión

El registro conserva versiones inmutables por hash antes de actualizar/eliminar artefactos. Una escritura preparada sin commit puede recuperarse al reiniciar restaurando la versión previa. La corrupción ajena a una transacción preparada falla; no se acepta por regenerar hashes. Un registro truncado sigue requiriendo diagnóstico de integridad, aunque el contenido anterior esté retenido.

Los scripts de investigación reciben una copia temporal de los artefactos registrados dentro del mismo sandbox del sistema operativo. Si fallan o se interrumpen antes de publicar, la memoria activa no cambia. Solo una ejecución completada publica su delta validado mediante el protocolo recuperable de cada artefacto, reteniendo también archivos nuevos y bytes binarios. La atomicidad es por artefacto: una interrupción durante la publicación de varios puede conservar los ya comprometidos y recuperar el que estaba pendiente; no se promete una transacción única para todo el script.

WORKSPACE `read_version` acepta `path` y `sha256` y devuelve una versión históricamente registrada. Los contenidos del modelo siguen siendo datos no confiables y no adquieren autoridad de ejecución. La selección de memoria combina términos de métodos/posiciones con artefactos de aprendizaje y recencia; los demás archivos siguen disponibles.

Al retomar desarrollo: leer `AGENTS.md`, este runbook, el estado Git y los recibos reales. Cargar las skills pertinentes del entorno (Superpowers; ECC cuando esté instalado; priors trader/day-trader auditados para investigación). No suponer que la lista cloud está instalada en Windows. No rehacer trabajo ya cerrado por pérdida de contexto.

## Sincronización local y vuelta al servicio

Usar la misma ruta de validación documentada en `2026-12-01-day1-consumption-efficiency.md`, sustituyendo la rama por `codex/day1-learning-reliability` y el SHA por el de la entrega final. La rama nueva ya contiene la optimización de consumo; no es necesario combinar manualmente archivos de ambas entregas.

En el checkout autorizado `C:\AI_VAULT_IBKR`, durante el mantenimiento permitido, usar `SYNC_LOCAL_CODEX_IBKR.ps1` con la rama explícita y sin omitir tests. El script protege cambios locales, actualiza por fast-forward, valida y emite su recibo. Verificar que HEAD, remoto, árbol limpio y recibo coincidan. Después ejecutar la recertificación existente para ese HEAD y comprobar el manifest del kernel. No editar recibos, approvals, clock, epoch ni `effective_approved_git_head` para hacer pasar un control.

El retorno de créditos no sincroniza Windows ni autoriza por sí solo un reinicio. Desde este entorno no hay un executor conectado al equipo Windows: la publicación se puede preparar y verificar; la sincronización y recertificación locales requieren evidencia del equipo. Esta entrega no inicia servicios ni envía órdenes.

## Validación de la entrega

Las regresiones se ejecutaron primero en RED y después en GREEN. No se usaron llamadas reales al modelo ni al broker. Una revisión independiente detectó diez hallazgos materiales (uno crítico y nueve importantes); se corrigieron en una pasada integrada con pruebas específicas.

- Batería integrada de 27 módulos pertinentes: **649 passed, 8 skipped, 1 deselected**, 7 warnings, 13.30s. La exclusión corresponde al test Windows de `taskkill`, que vuelve a ejecutarse en la suite completa sin exclusiones.
- Fuente de `_prompt_payload` idéntica a la base: SHA256 `998118e911fa5636df2142401d60b35b75f17bc6757604cf2683e6ea44055006`. Esto acredita conservación de texto e instrucciones existentes; los nuevos datos y esquemas cambian deliberadamente el contexto recibido.
- Manifiesto verificado: **109 archivos**, identidad `bb100ea468cb5541950fb5142c416d03a5f57b76f1220b7369ab182dca0392c8`; SHA256 del archivo completo `360a46bab26d01695b594426a794a0c68a984682e92b9249113cb3f977fd2976`.

La suite completa inicial después de los fixes tuvo 2918 aprobados y un fixture adicional que aún esperaba que el sandbox recibiera la memoria activa. Se actualizó para exigir una copia aislada con los mismos bytes y limpieza posterior, conservando la prohibición de ejecutar en contexto Owner. La compatibilidad de sandbox y memoria pasó después con **36 passed, 7 skipped**. La suite completa final produjo **2919 passed, 177 skipped, 6 failed, 7 collection errors**, 8 warnings, 86.16s. Se compararon los identificadores de cada fallo/error con la base: son exactamente los mismos. Los seis dependen de `taskkill`, `SystemRoot`, tres rutas Windows/WSL y `cmd /c mklink`; los siete módulos no cargan sin `win32api`. Esta es evidencia de Linux, no una validación Windows completa.

Comando completo, sin ocultar incompatibilidades de plataforma:

```bash
python -m pytest tests/ibkr_paper_30d -q --continue-on-collection-errors -o asyncio_default_fixture_loop_scope=function --disable-warnings --tb=short
```

Comprobación del manifiesto:

```bash
python -c "import json; from pathlib import Path; from ibkr_paper_30d.kernel_manifest import verify_kernel_manifest; result=verify_kernel_manifest(Path.cwd(),json.loads(Path('IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json').read_text())); print(json.dumps(result)); assert result['verified']"
```

## Cierre de publicación y reanudación

- PR: https://github.com/cesarmanuel8102/AI_Vault/pull/406, abierto en borrador; no se fusionó ni se cambió PR #405.
- Rama única de entrega: `codex/day1-learning-reliability`.
- Commit publicado que fija código, tests, manifiesto e instrucciones: `b37e65ac308d37b7c4f12d5354c3686b66018f68`.
- Árbol de esa revisión: `e5c7e9dc9bd04a542fc420619a840668e824497b`, idéntico al snapshot local validado `ca300cbd50562bf4dfa6f305ca150be60d1cf5ce`.
- Se recuperó la rama desde el remoto y se verificaron SHA, igualdad exacta del árbol y checkout limpio. El commit de cierre posterior modifica únicamente este runbook y el plan; el HEAD de entrega exacto se publica en el cuerpo de PR #406 y en el mensaje de entrega.

En PowerShell 5.1, desde el checkout local autorizado y durante su mantenimiento permitido:

```powershell
Set-Location 'C:\AI_VAULT_IBKR'
.\SYNC_LOCAL_CODEX_IBKR.ps1 -RepoRoot 'C:\AI_VAULT_IBKR' -Branch 'codex/day1-learning-reliability'
if ($LASTEXITCODE -ne 0) { throw 'La sincronización no terminó correctamente; revisar su salida y el recibo.' }
git rev-parse HEAD
git status --short
```

Contrastar el HEAD resultante con el HEAD de entrega de PR #406; verificar el recibo protegido real en `C:\ProgramData\CodexIBKR\local_repository_sync_receipt.json`, la suite Windows y el manifiesto. Si el script encuentra cambios locales o falla una prueba, resolver ese estado real antes de continuar: no usar `-SkipTests` ni copiar un recibo anterior. La revisión de código fijada arriba debe ser ancestro del HEAD y ningún commit de cierre documental debe cambiar los archivos runtime, tests o manifiesto.

Después de la sincronización validada, realizar la recertificación que ya exige Day1 para el HEAD efectivo. La disponibilidad de créditos se gestiona por el circuito existente; al siguiente ciclo autorizado, el modelo recibe el protocolo y estado reconstruidos. No hace falta volver a desarrollar esta mejora ni volver a registrar ensayos ya duraderos. Los trials nuevos los propone el modelo con hipótesis/ventanas futuras y evidencia actual.

No existe evidencia de sincronización, recertificación o arranque en el Windows del propietario desde esta sesión. El estado de entrega es **código publicado y verificado en este entorno; validación y adopción local pendientes**.
