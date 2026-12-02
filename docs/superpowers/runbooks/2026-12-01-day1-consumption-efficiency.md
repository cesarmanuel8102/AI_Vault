# Day1: entrega de eficiencia de consumo

## Entrega y alcance

Rama de entrega: `codex/day1-consumption-efficiency`. Publicada en el PR en borrador [#405](https://github.com/cesarmanuel8102/AI_Vault/pull/405).

Base revisada: `codex/day1-fast-activation`, commit `2ab93554c3b7b223795b86802e2ab8ad79615c58`.
El SHA completo de la entrega se obtiene del PR y de la confirmación de publicación; debe fijarse antes de sincronizar. Este documento no concede autorización para operar ni reemplaza los recibos locales de Day1.

| Cambio | Comportamiento |
| --- | --- |
| Contabilidad por intento | Cada proceso de Codex deja un recibo independiente, incluso si falla, agota el tiempo o requiere una reparación. Se guardan tamaños, configuración efectiva, duración, resultado y contadores que el proveedor realmente reportó. |
| Referencias a duplicados exactos | El prompt conserva una sola copia de estructuras idénticas y referencias a esa copia. Mantiene el paquete original del host, sus hashes, los datos económicos y los calificadores de los informes. |
| Reparación conjunta | Los errores independientes de continuidad y responsabilidad económica se entregan juntos al modelo. Se conservan los validadores, límites de reparación y plazos existentes. |
| Límite final del prompt | El límite existente de 700.000 bytes se comprueba también después de adjuntar una reparación. Si no cabe, falla antes de iniciar otro proceso. |
| Pausa por error persistente | Los errores explícitos de cuota agotada, autenticación o configuración omiten los reintentos internos cortos. El servicio espera 900 segundos antes de volver a intentar invocar el modelo. |

Durante la pausa siguen funcionando la observación permitida por los controles del servicio, las comprobaciones de capital y el watchdog independiente. La pausa queda ligada al epoch y al reloj del experimento y se restaura al reiniciar. Su vencimiento habilita un nuevo intento; no confirma que ya existan créditos. Un fallo persistente nuevo inicia otra pausa.

El modelo, el razonamiento por fase, las cadencias normales, la cobertura de investigación, el modo PAPER y los controles de escritura permanecen como en la base. Los errores desconocidos y los límites de frecuencia transitorios conservan su tratamiento anterior.

## Lo que se puede afirmar sobre el ahorro

Las pruebas con runners inyectados verifican menos bytes cuando existen duplicados, una reparación conjunta para errores simultáneos y la ausencia de los dos reintentos internos ante errores persistentes reconocidos. No se realizaron llamadas reales a Codex ni órdenes al broker para esta validación.

Los bytes no son tokens. Los contadores ausentes quedan en `null`, nunca en cero. Si hay turnos fallidos o sin terminar, `usage.coverage` indica `INCOMPLETE` y `usage.unreported_turns` cuenta los turnos sin reporte: los contadores disponibles son subtotales conocidos. Los tokens en caché y de razonamiento se guardan por separado y no se suman otra vez a los totales de entrada o salida. Estos datos no permiten convertir automáticamente el consumo a créditos del plan, dólares ni un porcentaje de ahorro.

Las pruebas verifican conservación de información y de controles. No demuestran que el modelo decida exactamente igual al recibir referencias ni que el experimento vaya a ser rentable. La comparación económica debe continuar con la evidencia PAPER y los criterios existentes.

## Sincronización local en PowerShell 5.1

Raíz admitida por el script existente: **`C:\AI_VAULT_IBKR`**.

Realizar la actualización en una ventana de mantenimiento del procedimiento vigente, con el servicio y sus procesos fuera del checkout que se va a cambiar. Si hay obligaciones abiertas, su supervisión y transición requieren el procedimiento local existente. Este paquete no detiene procesos, arma el experimento ni cambia autorizaciones.

El script de sincronización tiene otra rama predeterminada: especificar siempre `-Branch`.

### 1. Fijar y verificar la entrega

Sustituir el marcador por el SHA completo publicado. El bloque falla si sigue siendo un marcador, el remoto no corresponde, hay cambios locales o la rama remota avanzó respecto a la entrega revisada.

```powershell
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ReleaseHead = '<SHA_COMPLETO_DE_LA_ENTREGA>'
$DeliveryBranch = 'codex/day1-consumption-efficiency'
$RepoRoot = 'C:\AI_VAULT_IBKR'
if ($ReleaseHead -notmatch '^[0-9a-fA-F]{40}$') { throw 'RELEASE_SHA_REQUIRED' }
$ReleaseHead = $ReleaseHead.ToLowerInvariant()
Set-Location -LiteralPath $RepoRoot

$Origin = [string](& git remote get-url origin)
if ($LASTEXITCODE -ne 0) { throw 'ORIGIN_READ_FAILED' }
$ApprovedOrigins = @(
    'https://github.com/cesarmanuel8102/AI_Vault.git',
    'https://github.com/cesarmanuel8102/AI_Vault',
    'git@github.com:cesarmanuel8102/AI_Vault.git'
)
if ($ApprovedOrigins -notcontains $Origin.Trim()) { throw 'UNEXPECTED_ORIGIN' }
$Dirty = @(& git status --porcelain=v1)
if ($LASTEXITCODE -ne 0 -or $Dirty.Count -ne 0) { throw 'WORKTREE_NOT_CLEAN' }
$RemoteLines = @(& git ls-remote --exit-code origin ('refs/heads/' + $DeliveryBranch))
if ($LASTEXITCODE -ne 0 -or $RemoteLines.Count -ne 1) { throw 'DELIVERY_REF_UNAVAILABLE' }
$RemoteSha = ([string]$RemoteLines[0] -split '\s+')[0].ToLowerInvariant()
if ($RemoteSha -ne $ReleaseHead) { throw 'REVIEWED_RELEASE_HEAD_MISMATCH' }
```

### 2. Sincronizar y ejecutar las pruebas locales

```powershell
.\SYNC_LOCAL_CODEX_IBKR.ps1 -RepoRoot $RepoRoot -Branch $DeliveryBranch
```

No usar `-SkipTests` para declarar esta entrega validada. El script protege un árbol con cambios, usa `pull --ff-only` y comprueba que HEAD local coincide con la rama remota. Si las pruebas fallan, Git puede haber actualizado ya los archivos; ese fallo no prueba que se haya revertido la sincronización. Tampoco debe reutilizarse un recibo anterior como evidencia de éxito.

### 3. Comprobar recibo, HEAD y manifiesto

```powershell
$CurrentHead = [string](& git rev-parse HEAD)
if ($LASTEXITCODE -ne 0 -or $CurrentHead.Trim() -ne $ReleaseHead) {
    throw 'LOCAL_RELEASE_HEAD_MISMATCH'
}
$ReceiptPath = 'C:\ProgramData\CodexIBKR\local_repository_sync_receipt.json'
$Receipt = Get-Content -LiteralPath $ReceiptPath -Raw | ConvertFrom-Json
if ($Receipt.branch -ne $DeliveryBranch -or
    $Receipt.local_head -ne $ReleaseHead -or
    $Receipt.remote_head -ne $ReleaseHead -or
    $Receipt.synchronized -ne $true -or
    $Receipt.local_validation_executed -ne $true -or
    $Receipt.dirty_tree_after_sync -ne $false) {
    throw 'LOCAL_SYNC_RECEIPT_NOT_VALIDATED'
}

@'
import json
from pathlib import Path
from ibkr_paper_30d.kernel_manifest import verify_kernel_manifest
root = Path.cwd()
manifest = json.loads((root / "IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json").read_text(encoding="utf-8"))
result = verify_kernel_manifest(root, manifest)
print(json.dumps(result, sort_keys=True))
raise SystemExit(0 if result["verified"] else 1)
'@ | python -
if ($LASTEXITCODE -ne 0) { throw 'KERNEL_MANIFEST_VERIFICATION_FAILED' }

$Dirty = @(& git status --porcelain=v1)
if ($LASTEXITCODE -ne 0 -or $Dirty.Count -ne 0) { throw 'POST_VALIDATION_WORKTREE_NOT_CLEAN' }
```

El manifiesto regenerado incluye el módulo nuevo `ibkr_paper_30d/provider_consumption.py` dentro del cierre de dependencias del kernel. El recibo antiguo de sincronización usa una lista fija de archivos; la verificación del manifiesto anterior cubre también este módulo.

## Condiciones para que Day1 consuma el cambio

Después de una sincronización validada, el código queda integrado en los proveedores ordinario y canary y en el servicio. No requiere instalar otra skill ni modificar instrucciones del modelo para activar estas cuatro mejoras.

La ejecución local todavía debe superar los controles existentes de HEAD aprobado, manifiesto de epoch, identidad PAPER, propietario, recertificación y single-writer que correspondan al estado real del experimento. En el flujo successor, la base de datos compara `effective_approved_git_head` con el HEAD del checkout. Cambiar únicamente `-ApprovedHead` no satisface esa autorización.

No editar manualmente la base de datos, hashes, recibos ni pines para hacer coincidir el nuevo código. No usar el diagnóstico `ValidateOnly` de otro flujo como prueba de que successor ya está autorizado. El procedimiento de recertificación vigente debe producir evidencia válida antes del arranque. La disponibilidad de créditos por sí sola no reemplaza esos requisitos.

## Consultar el consumo observado

Los recibos se guardan en `autonomous_research_events`, con `event_type = 'provider_attempt'` y esquema `CODEX_PROVIDER_ATTEMPT_V1`. No se incorporan al historial que recibe el modelo ni al PnL económico. Se pueden consultar con una conexión SQLite de solo lectura a la base que utiliza el servicio; el lanzador multi-universe usa `state/ibkr_paper_30d/autonomous.sqlite3`.

Ejemplo de consulta por fase. Los subtotales suman únicamente contadores conocidos; las columnas `unknown_*` impiden interpretar ese subtotal como consumo completo cuando hay datos ausentes.

```sql
SELECT json_extract(payload_json, '$.phase') AS phase,
       COUNT(*) AS attempts,
       SUM(json_extract(payload_json, '$.payload_bytes')) AS prompt_bytes,
       SUM(json_extract(payload_json, '$.usage.input_tokens')) AS known_input_tokens,
       SUM(json_extract(payload_json, '$.usage.output_tokens')) AS known_output_tokens,
       SUM(json_extract(payload_json, '$.usage.input_tokens') IS NULL
           OR COALESCE(json_extract(payload_json, '$.usage.unreported_turns'), 0) > 0) AS unknown_input_attempts,
       SUM(json_extract(payload_json, '$.usage.output_tokens') IS NULL
           OR COALESCE(json_extract(payload_json, '$.usage.unreported_turns'), 0) > 0) AS unknown_output_attempts
FROM autonomous_research_events
WHERE event_type = 'provider_attempt'
GROUP BY json_extract(payload_json, '$.phase');
```

Para revisar fallos y reparaciones, agrupar además por `$.outcome`, `$.failure_code`, `$.semantic_attempt` y `$.process_attempt`. Para las pausas, consultar los eventos `AUTONOMOUS_PROVIDER_COOLDOWN` y `AUTONOMOUS_PROVIDER_COOLDOWN_EXPIRED` de `state_events`.

## Reversión y límites de la entrega

El proveedor admite `deduplicate_context=False` para una comparación controlada en pruebas. No se cambia el código de una instancia armada para activar esa opción. Una reversión de la entrega requiere el mismo flujo de mantenimiento y autorización del HEAD correspondiente; conservar los eventos históricos de consumo y las pausas registradas.

Desde esta sesión se preparó y verificó la rama en un executor Linux. La sincronización con Windows y la recertificación local deben constar como pendientes hasta contar con evidencia del equipo local. Los resultados completos de validación y la revisión independiente quedan registrados en la descripción del PR.

## Evidencia de verificación y revisión

Snapshot local revisado y corregido: `26552ecfe1e338d8a0cf0a4b71a21aeab92f65f3`. La publicación inicial en GitHub es `a8065eab7446aedcc37984532007f493c5c2d9b2`; se comprobó igualdad exacta con el árbol Git revisado `440bac3a35f94b0f13f9a52653614debeb425eae`. Los commits posteriores de cierre documental no cambian ese código. Para sincronizar y autorizar el lanzamiento se utiliza el HEAD completo de la entrega publicada, incluidos sus documentos.

| Comprobación | Resultado |
| --- | --- |
| Regresión de componentes afectados, loop real, procedencia y cierre del kernel | 396 aprobadas, 1 omitida, 1 excluida por requerir `taskkill` de Windows; ningún fallo. |
| Revisión independiente: reproducción de los siete hallazgos y confirmación de sus correcciones | 17 regresiones específicas aprobadas por el revisor. Sin hallazgos pendientes dentro del alcance revisado. |
| Suite IBKR completa final, con todos los módulos solicitados | 2.745 aprobadas, 177 omitidas, 6 fallos y 7 errores de carga vinculados al entorno Windows. |
| Manifiesto determinista | `verified: true`, 105 archivos; SHA-256 `5792d3b1b61f762920660a6eb814351ecfe298dca4e9a0c844648c9c5e5cab1c`. |

Los seis fallos de la suite completa corresponden al comportamiento `taskkill`, la variable `SystemRoot`, tres pruebas de rutas Windows/WSL y una junction creada con `cmd`. Los siete errores de carga proceden de importaciones Windows `win32api`. Estas limitaciones ya afectaban a la base. La suite completa no se declara aprobada: falta ejecutarla satisfactoriamente en el Windows de destino.

La revisión corrigió estos casos concretos:

1. El último intento inválido de continuidad o responsabilidad económica se registra como rechazado, con el motivo de ese intento. El host conserva su rechazo financiero existente.
2. Un error terminal transitorio del protocolo prevalece sobre texto ambiguo en stderr; los diagnósticos mezclados no activan una pausa de autenticación.
3. Los campos JSON malformados no interrumpen la medición ni eliminan los reintentos existentes.
4. Solo las ubicaciones enumeradas por el host adquieren semántica de referencia; los campos `$ref` propios de los datos conservan su significado.
5. Los turnos fallidos o inconclusos se reflejan como cobertura incompleta y se cuentan como consumo parcialmente desconocido en la consulta SQL.
6. Cada intento comienza con un archivo de respuesta limpio; no hereda los bytes del intento anterior.
7. La decisión de compactar incluye el tamaño serializado final de los propios metadatos de tamaño.

Comando de la regresión de componentes afectados:

```text
python -m pytest -q tests/ibkr_paper_30d/test_provider_consumption.py tests/ibkr_paper_30d/test_autonomous_codex_provider.py tests/ibkr_paper_30d/test_autonomous_service.py tests/ibkr_paper_30d/test_autonomous_runtime.py tests/ibkr_paper_30d/test_autonomous_research.py tests/ibkr_paper_30d/test_canary_candidate.py tests/ibkr_paper_30d/test_fast_activation.py tests/ibkr_paper_30d/test_economic_feedback.py tests/ibkr_paper_30d/test_kernel_manifest_closure.py tests/ibkr_paper_30d/test_source_provenance.py -k "not default_codex_runner_direct_kills_when_taskkill_times_out" -o asyncio_default_fixture_loop_scope=function --disable-warnings --tb=short
```

Comando de la suite completa ejecutada en Linux, conservando los errores de carga:

```text
python -m pytest -q tests/ibkr_paper_30d --continue-on-collection-errors -o asyncio_default_fixture_loop_scope=function --disable-warnings --tb=short
```
