# Economía por evento del shadow VWAP

Desde `docs/desafio/vwap_shadow`, con Python 3.9+ y datos de zona IANA para America/New_York, la lectura de los archivos fuente se ejecuta así:

```sh
python -B codigo/economia.py tabla --snapshots snapshots.jsonl --resultados resultados.jsonl
python -B codigo/economia.py tabla --snapshots snapshots.jsonl --resultados resultados.jsonl --formato json --salida informe_nuevo.json
python -B -m unittest discover -s codigo -p test_economia.py
```

Cada argumento de entrada admite varias rutas. La salida predeterminada es Markdown en stdout. El modo JSON incluye detalle, resumen y atribución. La opción `--salida` exige un archivo nuevo. El CSV histórico y su tabla siguen teniendo el esquema descrito en `DICCIONARIO_DATOS.md`. El commit base `87dd79b` tiene cero eventos prospectivos y carece de observaciones NBBO en esta carpeta.

## Contrato con el capturador

Cada línea UTF-8 es un objeto JSON. Ambos archivos se unen por `id`, independientemente del orden de llegada. Incluya los archivos de todas las sesiones de las señales y sus controles en cada lectura. Las dos listas pueden estar vacías. Un resultado huérfano o dos versiones del mismo ID en una entrada se rechazan. El productor debe seleccionar explícitamente la versión vigente al preparar una lectura con correcciones archivadas.

| Snapshot de entrada | Significado |
|---|---|
| `id`, `rol`, `periodo` | ID único de la observación, `evento` o `control`, y `diagnostico` o `prospectivo`. |
| `E`, `etf`, `direccion` | Instante ISO con offset, símbolo SPY/IWM, entero +1/−1. |
| `event_id` | En un control asignado, ID de su evento. Un candidato sin asignación lleva null u omite el campo. En una señal, puede repetirse su ID. |
| `cubeta_rv60` | Cubeta §7 calculada al registrar cada candidato y señal. Se contrasta entre los dos miembros del par. |
| `etf_nbbo` | Lista de NBBO del ETF. `etf` siempre contiene el símbolo. |
| `cadena` | Objeto de vencimientos YYYY-MM-DD. Cada vencimiento contiene un objeto de todos los strikes listados para el tipo direccional (call en largo, put en corto). Cada clave de strike apunta a una lista de NBBO. Cadena completa observada vacía = {}. Cadena desconocida = null u omitida. Un strike listado sin cotizaciones se conserva con []. |
| `bil`, `sesiones_previas` | Lista de observaciones del yield SEC a 30 días con `ts` de disponibilidad y `tasa` anual fraccional. Para respaldo se adjunta la lista cronológica de las cinco sesiones bursátiles anteriores (o las disponibles al iniciar el archivo). Se usa el valor más reciente disponible hasta E y se marca `stale_yield` cuando corresponde. |
| `prestamo` | Para cortos, objeto con `ts`, `prestable` booleano, `acciones` disponibles y `tasa` anual fraccional. Debe estar disponible antes de E en la misma sesión. |
| `modo_etf`, `barra` | Por defecto `nbbo`. Solo en diagnóstico, `bar_proxy` usa `{"ts": "...", "open": 100}` por extremo y modela el medio spread §10. |

Una NBBO contiene `ts`, `bid`, `ask`, `bid_size`, `ask_size`. Por pata en la entrada se incluye `oi` de la sesión y opcionalmente `delta` firmada del contrato. Para la trazabilidad pueden conservarse IDs, volúmenes, IV, datos del proveedor y NBBO de BIL en los originales. En la salida se archiva un objeto con el mismo `id`, `etf_nbbo` y `cadena` (bastan los strikes del spread seleccionado), o `barra` en diagnóstico. La tasa de BIL sale de la entrada. Un resultado de salida ausente se trata por brazo.

Ejemplo mínimo sintético de las dos líneas, una en cada archivo:

```json
{"id":"SINTETICO-1","rol":"evento","periodo":"diagnostico","E":"2026-12-18T10:25:00-05:00","etf":"SPY","direccion":1,"etf_nbbo":[{"ts":"2026-12-18T10:25:01-05:00","bid":601.24,"ask":601.26,"bid_size":20,"ask_size":20}],"cadena":{},"bil":[{"ts":"2026-12-18T10:00:00-05:00","tasa":0.04}]}
```

```json
{"id":"SINTETICO-1","etf_nbbo":[{"ts":"2026-12-18T11:25:00-05:00","bid":602.44,"ask":602.46,"bid_size":30,"ask_size":24}]}
```

Con datos del capturador, `bil[].as_of` identifica la sesión del dato del emisor y `bil[].ts` indica cuándo estuvo disponible en el archivo. Un yield del viernes archivado el domingo puede servir para el lunes si el viernes está entre las cinco sesiones anteriores. Sin `as_of`, la fecha ET de `ts` identifica la sesión del valor. Una observación posterior a E queda fuera de la lectura.

## API y contabilidad

`calcular(snapshots, resultados)` acepta iterables de objetos y devuelve filas de detalle identificadas por `(id, brazo, x)`. `leer(rutas)` entrega esos objetos desde JSONL. Los importes por evento conservan precisión decimal en Python. `tabla(filas)` entrega un diccionario con cinco colecciones.

| Colección | Unidad de lectura |
|---|---|
| `detalle` | Una señal produce ETF ×1/×2, VERTICAL ×1/×2 y BIL. Cada control produce ETF ×1/×2 y conserva su propio horizonte. Cada fila identifica el evento/control, periodo, ETF, dirección, grupo de solape y estado. |
| `pares_senal` | Por señal, retorno direccional mid→mid en pb de la señal y de su control, diferencia y motivo si falta. La comparación puede medirse aunque el corto haya carecido de préstamo. |
| `resumen` | Por periodo y corte marginal (total, SPY, IWM, largo, corto), con universo elegible, tamaño del subconjunto, conocidos, días y causas. Incluye todos los eventos, ejecutables de cada brazo y diferencia vertical menos ETF en la intersección del mismo evento y escenario. |
| `atribucion` | Por par ambos-ejecutables y escenario, diferencia neta, diferencia mid, contribuciones de spread, comisiones, préstamo y diferencia del devengo residual. Con delta firmada, incluye exposición respecto del ETF, residuo y ratio de nocionales. |
| `medias_atribucion` | Media de cada componente con número de pares y número de valores conocidos. |

El detalle reproduce las reglas de las secciones 5, 6 y 10 del prerregistro. Se toma la primera NBBO válida en la ventana semiabierta de cada extremo. Una entrada ancha, una vertical cara o un préstamo corto sin verificar hacen devengar BIL al capital completo. Una salida ausente tras una entrada ejecutable deja el neto en `null`. Un yield ausente también deja el neto en `null`, incluso si la entrada ya tenía una causa observada de rechazo, que se conserva en `rechazo_observado`.

En ×2 se mantienen las acciones o contratos dimensionados a ×1. Por cada lado se empeora el ejecutable en otro medio spread y se duplican las comisiones y el coste base del préstamo. `bruto = pnl_mid − spread`. El neto descuenta comisiones y préstamo de ese bruto y añade `devengo_bil`. El detalle conserva los precios de entrada y salida del escenario. Para la vertical son el débito y el crédito del spread completo. El cierre de una vertical bajista liquida el put largo al bid y recompra el put corto al ask. La delta opcional se recibe con signo de mercado y se multiplica por el movimiento firmado del spot una sola vez.

Cada medición dispone de USD 10.000 y R de USD 200. `capital_comprometido` usa el precio del escenario, con la comisión de entrada en la vertical. Para el ETF, el residual sigue la convención de nocional de §5. Si el estrés agota el efectivo, se conserva el saldo firmado y solo el efectivo positivo devenga BIL. `nocional` documenta el dimensionado base ×1. Los pb sobre nocional usan `nocional_escenario`, que refleja el precio efectivo de entrada con la misma cantidad de acciones o contratos. `pb_capital`, `R`, `pb_nocional` y `pb_delta` describen el neto. `bruto_pb_capital`, `bruto_R` y `bruto_pb_nocional` describen el bruto. Los eventos con horizontes que se cruzan se agrupan por componentes conexas en intervalos [E,E+60 min), dentro del mismo periodo y día ET. Dos horizontes contiguos pertenecen a grupos diferentes.

## Denominadores y alcance

La media usa los importes conocidos e incluye efectivo por rechazo. Cada suma íntegra, incluido `total` del neto, vale NA si falta algún componente de esa serie o si el conjunto está vacío. `total_conocido` identifica expresamente la suma parcial del neto junto con `n_conocido`. En `importes`, cada coste y saldo lleva su propio recuento. La tabla presenta capital medio por evento. Los dólares acumulados miden la suma de resultados hipotéticos individuales. El solapamiento impide interpretarlos como capital o equity de cartera.

Los contrastes en pb usan señal y control asignado sobre la misma fila lógica, y el IC remuestrea el día ET de la señal junto con su control. El bootstrap usa 10.000 réplicas, semilla 20261220 e intervalo percentil 90 %. Las réplicas sin observaciones conocidas carecen de media. El informe JSON incluye concentración en el mejor día, media al retirarlo, medias leave-one-day-out, fracción de días positivos con dato y alerta de fragilidad (§12). `inconcluso_captura` marca más del 20 % de fallos en la serie o, para señal−control, menos del 50 % de asignaciones. La falta de asignación figura como `control_missing` con su recuento independiente. Los cortes son descriptivos.

La contabilidad consume la señal, la completitud del catálogo, el calendario de sesiones y la asignación FIFO archivados por el productor. Contrasta identidad, unicidad, dirección, periodo, franja, cubeta y distancia del par, además del enfriamiento y tope diario de señales por ETF. Para validar controles a más de cinco días calendario se necesita `sesiones_previas`. Los sellos de tiempo de captura, la procedencia, las correcciones del archivo y los días sin señales corresponden a la auditoría del productor. La presencia de cotización y tamaño positivo sigue el criterio NBBO congelado. La profundidad real y la ejecución de un combo siguen fuera de esta medición shadow. La ausencia de delta limita la atribución. Los casos de prueba y el ejemplo anterior son sintéticos y locales.
