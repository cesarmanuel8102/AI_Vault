# SEL-02 y LIQ-01: selección y liquidez

## Estado y fuentes

Implementación generada y probada con Python local. **No hay compilación ni backtest nuevo ejecutado en QuantConnect** en este paquete. Las pruebas usan datos sintéticos y dobles para comprobar comportamiento; no acreditan ganancias.

Base publicada: `8bd3474df8bedb62048de0ca12ddc55a54c5e508`. El generador comprueba los bytes de cada fuente contra su Git blob antes de modificar una copia:

| Fuente | Git blob |
|---|---|
| `ampliacion_en_curso/rank_tramo.py` | `e49f1e133d56b7ed7813b04517b0d8bd3555ea31` |
| `ampliacion_en_curso/trades_tramo.py` | `29e629f050eb7b283d824f30c651019a23054ef4` |
| `ampliacion_en_curso/control_amplio_v2.py` | `a73c0d46ae5c87b3e22f7fca2e2c697f37d1dd73` |
| `first_rebound_core.py` | `919d3259f578dd8a2401ed1c1fb16ddb88ca2a34` |
| `zero_dte_core.py` | `27d9da6237a250a1b9199bab089eb1b388fcca38` |

`generated/selection/manifest.json` contiene hashes de todos los archivos emitidos y las sustituciones realizadas. Las fuentes originales no se editan. `original_trades` y `original_all_cap` son copias de control con finales de línea normalizados.

## Prioridad de ejecución

1. **LIQ-01 sobre todo el universo accionario 2026**, replicando el control publicado de 143 entradas, backtest `340703350e7a768005a9e7aa28b9b01d`, proyecto `41385219`. Esta es la población que origina la observación de grandes costes de spread. Mantiene `arm=todos`, directorio histórico, señales, capital, tamaños, salidas, fechas y costes. Cambia únicamente `max_entry_spread_pct` de `disabled` a `0.10`.
2. Producir los tres tramos de rankings top-2 y comprobar su primer puesto contra los rankings originales completos.
3. **SEL-02**: dos comparaciones separadas (2020–2025; 2026 al 18 de diciembre), `rank_k=1` frente a `rank_k=2`.
4. LIQ-01 sobre las carteras top-1 de esos mismos períodos, como controles complementarios. Sus muestras publicadas son muy pequeñas (2 y 1 entradas); no deben sustentar una conclusión estadística fuerte.

El enlace entre `control_amplio_v2.py` y la corrida de 143 entradas se infiere de `CONTINUIDAD.md`; no se recibió el manifiesto de aquella compilación. Por ello, antes de interpretar diferencias, el control repetido debe conciliar fills, ejercicios, entregas de acciones y comisiones con la evidencia publicada. Coincidir solo en número de entradas o ganancia total no demuestra equivalencia de todas las operaciones.

## SEL-02: significado exacto del cambio

El ranking original publica solo un ganador por familia. No es posible reconstruir el segundo con ese archivo. `rank_prefix/main.py` rehace el mismo cálculo y guarda los dos primeros elegibles en un nuevo objeto, con versión `yoel-ranked-prefix/v1`.

Se conservan la consulta de barras de premercado y su filtro de tiempos, elegibilidad histórica, score, ajuste por dirección de SPY, orden por score descendente y ticker ascendente en empates, identidad histórica y exclusión por splits. No se usa disponibilidad de opciones, bid/ask futuro ni resultados de las operaciones para ordenar.

El corte se registra a las **09:25, hora de Nueva York**. Los tiempos son los tiempos ingenuos del algoritmo LEAN, con zona declarada en el archivo. `max_input_end` es el límite superior permitido por la consulta; no afirma una hora de última transacción independiente para cada candidato. El lector rechaza registros con tiempos posteriores al corte, orden incoherente, identidades duplicadas, versión desconocida o familia incorrecta. Al utilizar la selección en una señal se comprueba además que ya se haya alcanzado ese corte.

La extensión consulta splits de más candidatos para poder obtener un segundo elegible; no cambia la regla aplicada al primer puesto. Antes de guardar, exige igualdad del calendario completo, ticker/SID del ganador y score (tolerancia numérica de 1e-12) contra el objeto original de cada tramo. Una revisión de datos que cambie el primer puesto detiene la producción y debe investigarse.

`rank_k=2` habilita los dos candidatos desde el principio de la sesión. Cada uno necesita su propia señal de Yoel y contrato. **No significa sustituir retrospectivamente un primer candidato perdedor ni buscar el segundo solo después de un rechazo.** El capital y límite de posiciones siguen las reglas originales. Si hay señales simultáneas, se conserva el orden de procesamiento del motor; no se añade prioridad de ejecución por ranking.

La variante k=1 también lee el formato original para hacer comparaciones de paridad. Un archivo original de ganador único se rechaza si se solicita k=2. Las suscripciones usan únicamente los miembros del prefijo escogido; la selección del primer nombre por SID conserva el comportamiento del control ante cambios de ticker.

## LIQ-01: significado exacto del cambio

Con el filtro activado, al intentar comprar el contrato que ya seleccionó la estrategia se comprueba:

`spread_pct = (ask - bid) / ask <= 0.10`

Se usa la barra de cotizaciones contemporánea que ya utiliza `_depth`: fin de barra igual al tiempo actual, sin fill-forward, bid y ask válidos y tamaños positivos. Se rechazan cotizaciones ausentes, atrasadas o futuras. La igualdad en el límite se acepta, con tolerancia numérica de 1e-12.

Un rechazo elimina esa señal pendiente y sus suscripciones de contratos; deja el efectivo disponible y registra `LIQUIDITY_REJECT`. No selecciona otro strike ni otro ticker como sustituto. Una nueva señal posterior sigue las reglas originales de reintento. El filtro desactivado conserva la ruta original de dimensionamiento y profundidad; no añade rechazos.

El valor de 10% es **exploratorio**, porque el análisis previo ya observó ese umbral en la muestra. Se debe conservar el resultado aunque elimine ganadoras o empeore el neto. No se asume que retirar fills con spread grande reproduzca la cartera: el cambio de efectivo puede alterar tamaños, entradas y salidas posteriores, por lo que se necesita la corrida completa.

## Paquetes y contratos de ejecución

| Carpeta generada | Uso |
|---|---|
| `rank_prefix` | Crear rankings top-2; parámetros `family=cap`, `first`, `last`, `rank_reference_key` obligatorio |
| `selection_trades` | Par SEL-02; cambia solo `rank_k` |
| `liquidity_all_cap` | Par LIQ-01 prioritario sobre todas las acciones elegibles |
| `liquidity_trades` | Par LIQ-01 complementario sobre top-1 |
| `original_trades`, `original_all_cap` | Fuentes de control sin políticas nuevas |

`cases.json` contiene los parámetros completos de los recibos publicados y cinco pares. Los tres trabajos de ranking cubren 2020–2022, 2023–2025 y 2026. El productor escribe claves nuevas bajo su propio proyecto:

`<new_project_id>/panel-ranked-cap-<first>-<last>-v1.json`

No sobreescribe los objetos originales. Los pares SEL-02 contienen `__NEW_RANK_PROJECT_ID__`, que debe resolverse con el ID real después de verificar los tres rankings. Un lanzador debe rechazar ese marcador sin resolver. LIQ-01 puede usar los objetos originales sin esperar top-2. Los proyectos no eliminan objetos para liberar cuota.

Cada lectura de Object Store registra `PANELDATA|{"key":...,"sha256":...}` del mismo string que luego se consume, sin una segunda consulta para hashear. Esto incluye membresías, tramos y referencias del productor. Control y candidata deben consumir idénticos hashes. La identidad de datos que consumieron las corridas históricas publicadas sigue siendo desconocida si no se conserva su propio recibo; el nuevo registro no puede certificar retroactivamente esa identidad.

El productor registra también `RANK_PREFIX` con clave, hash y paridad completa; selección registra `SELECT`; liquidez registra `LIQUIDITY`. Conservar estos logs junto a `BOOK`, ejercicios, órdenes, fees y resultado QC.

## Reconstrucción y comprobación local

Desde la raíz de un checkout completo de la revisión fijada:

```powershell
python docs/desafio/yoel_apertura/panel_experimentos/build_selection_variants.py --dependencies-dir docs/desafio/yoel_apertura/ampliacion_en_curso
python -m unittest discover -s docs/desafio/yoel_apertura/panel_experimentos -p "test_*selection*.py" -v
```

La instantánea parcial de desarrollo usa un directorio externo de dependencias verificado. Los paquetes generados ya contienen los dos cores necesarios. Un checkout futuro con fuentes modificadas se rechazará al regenerar; deberá revisarse y fijarse una nueva versión deliberadamente.

## Validación y límites

Se comprueban empates, exclusión por split, lectura de k1 y rechazo de k2 sin datos, corte temporal, identidades, inválidos de cotización, límite bid/ask, y rechazo sin sustitución. Los métodos de señal, salida, sizing y liquidación se comparan por AST contra el control. Dobles locales ejecutan las ramas generadas de suscripción y entrada: k1 mantiene la conducta original; LIQ desactivado mantiene sizing y limpieza; LIQ activado rechaza antes del tamaño.

Falta verificar la integración bajo la versión real de LEAN/QC, reconstruir los rankings, repetir controles completos y ejecutar las candidatas. No hay aquí un resultado económico nuevo de SEL-02 o LIQ-01.
