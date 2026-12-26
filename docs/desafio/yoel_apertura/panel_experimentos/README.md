# Panel adversarial de investigación Yoel

**Estado: código y auditoría ejecutados localmente; nuevas variantes económicas pendientes de ejecución en QuantConnect.** Base remota fijada: `8bd3474df8bedb62048de0ca12ddc55a54c5e508`, 21 de diciembre de 2026. Este directorio contiene investigación separada del runtime Day1.

## Resultado que ya existe

`accounting.py` reconstruyó ocho carteras, 164 operaciones y 400 eventos del registro publicado: **cero diferencias**. Incluye 392 eventos de opciones, ocho de acciones, cinco vencimientos y tres entregas sin bid/ask. Esas ocho observaciones sin cotización conservan el efectivo registrado; no se les inventa un spread. El detalle está en `evidence/accounting/audit.json` y `fill_ledger.csv`.

Se ejecutaron 32 escenarios contables, manteniendo fills, contratos, cantidades y horas. Para la cartera amplia de 2026:

| Multiplicador del spread observado | Neto condicional USD |
|---|---:|
| 0,75 | -75.326,395 |
| 1,00 | -98.934,020 |
| 1,25 | -122.541,645 |
| 1,50 | -146.149,270 |

Esto es sensibilidad contable, no una nueva cartera ejecutable. No recalcula entradas, salidas, capital ni margen. Los importes inferiores al capital inicial de 100.000 USD no prueban que se pudiera ejecutar esa trayectoria.

La atribución observada es: referencia al punto medio y ejercicios conservados +1.127,50; spread -94.430,50; diferencia adicional de ejecución -3.736,92; comisiones -1.894,10; neto -98.934,02. De 143 entradas, 127 tuvieron spread mayor que el 10% del ask; mediana 38,2353%. El umbral del experimento de liquidez se registra como exploratorio porque ya fue observado.

## Mandato y trabajo del panel

El mandato es aumentar el rendimiento económico medido, investigando captura del movimiento, reducción de pérdidas y ampliación de selección, con un parámetro por comparación primaria. La revisión adversarial incluye contabilidad, lógica de ejecución, causalidad temporal y reproducibilidad. La evidencia negativa se conserva. Ninguna conclusión de investigación modifica por sí misma las reglas operativas de Day1.

| Frente | Única diferencia contra su control | Evidencia necesaria |
|---|---|---|
| LIQ-01 | `max_entry_spread_pct`: disabled → 0.10 | Prioridad: control ampliado de 143 entradas; también dos controles Top-1 |
| PER-01 | `m5_requires_underlying_adverse`: true → false | M5 exacto, pérdida bid -25%; M15 intacto |
| CAP-01 | `tp_basis`: gross_bid → net_liquidation_estimate | Débito real y estimación causal de fees/slippage por bloque; TP 10% |
| SEL-02 | `rank_k`: 1 → 2 | Universo y score iguales; ranking nuevo con paridad histórica Top-1 |

CAP-01 congela bid, profundidad y estado del modelo de costes actuales para estimar bloques hipotéticos. No pronostica la liquidez futura. Una vez iniciado un cierre, se conserva la ejecución original por bloques; el neto realizado puede terminar por debajo del objetivo estimado.

SEL-02 habilita los dos primeros desde el corte 09:25: cada uno necesita su señal y contrato. No sustituye retrospectivamente al favorito. LIQ-01 rechaza una entrada sin elegir otra. Las comparaciones primarias no combinan estas variaciones.

```mermaid
flowchart TD
    A["Fuentes y datos fijados"] --> B["Control y conciliación"]
    A --> F["Ranking histórico 09:25"]
    B --> C["LIQ-01: liquidez"]
    B --> D["PER-01: pérdidas M5"]
    B --> E["CAP-01: salida neta"]
    F --> G["SEL-02: Top-2"]
    C -. "oportunidades ejecutables" .-> G
    D <--> E
    C --> H["Comparaciones aisladas"]
    D --> H
    E --> H
    G --> H
    H --> I["Costes, periodos y concentración"]
    I --> J["Combinaciones posteriores verificadas"]
```

## Archivos y contratos

- `EXITS.md` y `SELECTION.md`: especificaciones, supuestos y fuentes exactas.
- `build_exit_variants.py` y `build_selection_variants.py`: generadores que rechazan fuentes diferentes a las registradas.
- `generated/exits/manifest.json`: original, control instrumentado, PER-01 y CAP-01.
- `generated/selection/cases.json`: tres trabajos de ranking y cinco pares de comparación.
- `prepare_qc_plans.py`: ocho planes ejecutables o explícitamente bloqueados por el ranking pendiente.
- `cloud_runner.py`: inspección offline, proyectos QC nuevos, ejecuciones simuladas, estado durable y reanudación acotada.
- `capture_ibkr.py`, `IBKR_CAPTURE.md`: captura de mercado desde el Gateway de Windows, con finalización/frescura desconocidas explícitas.
- `compare_fill_ledgers.py`: compara libros normalizados conservando comisiones, ejercicios, acciones y duplicados.
- `collect_qc_evidence.py`: conserva logs y órdenes crudas para la posterior normalización y conciliación.

Las dependencias originales de salidas se conservaron con bytes y hash en `evidence/exits/dependency_sources.json`. El generador de selección puede usar `../ampliacion_en_curso` como directorio de dependencias en un checkout completo del repositorio.

## Verificación local

Desde este directorio:

```powershell
python -m unittest discover -s . -p "test_*.py" -v
python accounting.py
python build_exit_variants.py
python build_selection_variants.py --dependencies-dir ../ampliacion_en_curso
python prepare_qc_plans.py
python cloud_runner.py inspect --spec generated/qc_plans/exit_original.json
```

Los tests usan casos locales y dobles para fronteras externas. Una prueba funcional aprobada o `compile()` de Python no acredita compilación ni ejecución LEAN. `evidence/verification.json` registra la última verificación del conjunto.

## Ejecución en el entorno QC ya autenticado

El runner usa el cliente LEAN instalado y su autenticación normal. No lee ni imprime tokens y no instala dependencias automáticamente. Si LEAN no está instalado, informa `BLOCKED_DEPENDENCY`; si faltan permisos/datos, conserva el fallo. No cambia proyectos ajenos ni elimina objetos para liberar espacio.

Primera corrida de prioridad económica:

```powershell
python cloud_runner.py run --spec generated/qc_plans/liq_01_all-20260101-20261218.json --state runs/liq_01_all-20260101-20261218.state.json --variant control
```

Repetir el mismo comando reanuda los IDs registrados. El presupuesto de espera es finito; una salida con `RUNNING` significa que la simulación externa continúa, no que haya terminado. Nunca borrar el recibo para "reintentar" una solicitud de resultado incierto. El nombre y la intención quedan guardados para conciliarla en QC.

Después de completar el control y recuperar sus datos, debe conciliarse con las 143 entradas y los eventos de ejercicios/acciones publicados. La asociación de `control_amplio_v2.py` a esa corrida fue inferida de la continuidad: la reproducción es una condición material, no un trámite. Solo entonces se interpreta LIQ-01:

```powershell
python cloud_runner.py run --spec generated/qc_plans/liq_01_all-20260101-20261218.json --state runs/liq_01_all-20260101-20261218.state.json --variant LIQ-01
```

El runner exige primero coincidencia de estadísticas y comprueba parámetros y claves/hashes `PANELDATA` entre control y candidata. Ese gate permite generar una candidata **exploratoria**, pero deja `baseline_fill_by_fill_parity=NOT_YET_VERIFIED`. No autoriza promoción ni certifica la reproducción completa. El comparador de libros es una comprobación adicional obligatoria para esa interpretación.

Para salidas: ejecutar primero `exit_original`/control, luego `exits`/control y después PER-01 y CAP-01 por separado. Los recibos deben conservar los nombres `runs/exit_original.state.json` y `runs/exits.state.json` utilizados por el plan. Los valores efectivos son delta 0,70, 0DTE, TP 10%, asignación 10% y M5; no los valores predeterminados históricos de main.py.

Para selección: ejecutar los tres trabajos del mismo plan `rank_cap.json` con un único estado `runs/rank_cap.state.json` (variantes `control`, `rank-prefix-cap-20230101-20251231`, `rank-prefix-cap-20260101-20261218`). Después:

```powershell
python prepare_qc_plans.py --rank-state runs/rank_cap.state.json
```

Esto exige que los tres jobs hayan terminado y aprobado paridad Top-1, y vincula los planes SEL-02 al proyecto realmente creado. Ejecutar cada control k=1 antes de su k=2. Sin estos recibos, la plantilla `__NEW_RANK_PROJECT_ID__` impide iniciar una simulación.

## Criterio para continuar el debate

Registrar neto, comisiones, spread, número de entradas, pérdidas extremas, excursión favorable/adversa cuando existan las series, dependencia de pocas operaciones, días sin ejecución, liquidaciones y sensibilidad a costes. Comparar periodos 2020–2025 y 2026 por separado y también carteras continuas cuando corresponda. Las ventanas ya examinadas son investigación exploratoria; un cambio favorable necesita evaluación temporal posterior o prospectiva antes de presentarse como robusto.

Solo después de los efectos individuales se comparan combinaciones, empezando por liquidez con selección y pérdidas con salida neta. Cada combinación recibe identidad y control propios; no se conserva únicamente la mejor corrida.

## Acceso y pendientes observados

En esta sesión el sandbox no alcanzó la IP Tailscale del Gateway. Las pruebas de Windows compartidas por César sí acreditan su conexión local. El conector IBKR entregó datos de QQQ utilizados antes para QA estructural; esas barras no reconstruyen todo el histórico de opciones.

La consulta de cotizaciones históricas de una opción TGT a Massive devolvió `NOT_ENTITLED`. El navegador QC mostró la página sin sesión iniciada y el intento del runner local informó que falta `lean`. Por tanto no hay IDs de backtests nuevos ni rentabilidad medida de PER/CAP/SEL/LIQ. El directorio histórico de ETF y sus corridas de largo plazo que figuran en la continuidad de Muse no se han vuelto a lanzar ni se han verificado como completados aquí.

Toda la evidencia disponible, el código y los resultados negativos permanecen conservados para continuar desde ese punto exacto.
