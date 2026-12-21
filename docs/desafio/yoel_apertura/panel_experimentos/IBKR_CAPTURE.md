# Captura IBKR de datos para investigar Yoel

El recolector está preparado para el Python de Windows donde César ya probó `ib_insync` e IB Gateway. **En este sandbox solo se ejecutaron pruebas offline con datos sintéticos e inspección de configuración. No se ha descargado información del Gateway con este archivo.** Los datos sintéticos de pruebas no se publican como datos de mercado.

## Uso en Windows

Ejecutar desde una copia de esta rama de investigación. El script funciona sin iniciar Day1 ni cambiar servicios.

```powershell
$panel = '.\docs\desafio\yoel_apertura\panel_experimentos'

# Solo inspección. No importa ib_insync, no conecta y no crea la carpeta de captura.
python "$panel\capture_ibkr.py" inspect --symbols QQQ

# Captura explícita de las últimas 5 jornadas solicitadas, barras de un minuto.
python "$panel\capture_ibkr.py" capture --symbols QQQ --output '.\yoel_data\qqq_capture_01'

# Añadir un año de barras horarias y diarias para estudiar el calentamiento.
python "$panel\capture_ibkr.py" capture --symbols QQQ --warmup --output '.\yoel_data\qqq_warmup_01'
```

El modo predeterminado, si se omite `inspect` o `capture`, es `inspect`. El modo `capture` importa `ib_insync` de forma diferida. Usa `127.0.0.1`, puerto `4002`, `clientId=19863` y `readonly=True`, evitando el identificador 19862 utilizado en las pruebas anteriores de César.

Para cotizaciones de opciones se necesita un archivo con contratos exactos. El ejemplo contiene los QQQ call/put 675 que César calificó el 21 de diciembre de 2026, **con vencimiento ese mismo día**. No es una selección automática válida para otras fechas: al usarlos después de su vencimiento hay que sustituir el archivo por contratos vigentes decididos explícitamente.

```powershell
python "$panel\capture_ibkr.py" inspect --contracts "$panel\contracts_example.json"
python "$panel\capture_ibkr.py" capture --symbols QQQ --contracts "$panel\contracts_example.json" --quote-seconds 60 --output '.\yoel_data\qqq_options_01'
```

Los comandos de opciones solo deben ejecutarse con las identidades de contrato correspondientes a la fecha de captura. El recolector no desplaza vencimientos, no selecciona strikes y no cambia el contrato si la calificación falla.

## Qué produce

Cada captura exige una carpeta nueva. Si ya existe, termina antes de conectar y no sobrescribe nada.

- Barras históricas en JSONL y CSV: minuto/5 días y, con `--warmup`, hora/año y día/año. Se solicita `TRADES`, mercado extendido incluido y `formatDate=2`.
- Cotizaciones de opciones en `option_snapshots.jsonl`: bid, ask, tamaños, último precio, volumen y Greeks disponibles para bid/ask/last/model.
- `manifest.json`: configuración, contratos calificados, versión del servidor, solicitudes, errores del API, problemas de calidad, cantidades recibidas y SHA-256 de todos los archivos de datos y del código.

El estado `CAPTURED` significa que se recibieron datos y no se detectaron errores de captura o de los controles estructurales incluidos. **No certifica precisión contra otro proveedor, cobertura completa, barras cerradas ni aptitud para un backtest económico.** `PARTIAL` conserva lo recibido y el error; `FAILED` significa que no se obtuvo ninguna fila. El proceso devuelve código 2 en los dos últimos casos.

Hay límites explícitos: entre uno y seis símbolos, hasta 16 contratos de opciones, entre uno y 60 segundos de muestreo de cotizaciones. El presupuesto predeterminado para solicitudes es 600 segundos; puede ajustarse con `--max-seconds` hasta 1800. Las solicitudes históricas tienen timeout individual de hasta 60 segundos, limitado por el presupuesto restante. Al terminar o fallar se intenta cancelar cada suscripción y desconectar. La escritura final y la limpieza pueden añadir tiempo al presupuesto de solicitudes.

El código no invoca métodos de órdenes, posiciones ni `managedAccounts`. Usa la conexión habitual `IB.connect(..., readonly=True)`; la biblioteca puede realizar su sincronización interna durante esa conexión. `readonly=True` no modifica los permisos configurados en Gateway.

## Interpretación de tiempo y calidad

`received_at_utc` es el reloj local al registrar los datos. El timestamp original de cada barra queda en `source_timestamp_raw`; solo se genera `timestamp_utc` si el dato fuente ya incluye una zona horaria. Las barras diarias pueden devolver una fecha sin hora: no se les inventa una hora UTC.

En cada cotización se conserva `ticker.time` por separado. Ese dato de `ib_insync` no se transforma en un timestamp certificado del exchange. El campo `exchange_timestamp` queda vacío y `exchange_freshness` se conserva como `UNKNOWN`. El tipo de mercado solicitado y el realmente observado se guardan por separado; solicitar tipo 1 no prueba que todos los registros sean datos en tiempo real.

Las unidades de volumen, el ajuste por acciones corporativas, si el timestamp de barra marca inicio o fin y la condición de barra completa permanecen en `UNKNOWN`. La última barra se marca `is_last_returned`, **sin declararla cerrada**. Los duplicados se conservan y se señalan; no se eliminan silenciosamente. NaN e infinitos se escriben como `null`.

El muestreo guarda una foto por segundo de cada ticker suscrito, aproximadamente. No garantiza registrar cada tick ni sincronizar perfectamente bid, ask, tamaños y Greeks. Una foto que no cambió puede repetirse. Estos registros necesitan validación y una definición de replay antes de utilizarse para juzgar una salida distinta de la original.

## Pruebas ejecutadas aquí

```bash
python -m unittest discover -s docs/desafio/yoel_apertura/panel_experimentos -p test_capture_ibkr.py -v
python docs/desafio/yoel_apertura/panel_experimentos/capture_ibkr.py inspect --contracts docs/desafio/yoel_apertura/panel_experimentos/contracts_example.json
```

Nueve pruebas offline pasan: NaN/inf, duplicados, timestamps sin zona, separación de tiempo local/exchange, límites, directorio existente, errores de suscripción, errores del API y cancelación/desconexión. Los falsos clientes se limitan a la frontera externa de IBKR; los normalizadores, validadores, escritores y manifiestos ejecutados son los reales.

Esta captura no reemplaza los históricos de opciones y universos usados por QC. Tampoco genera fills, comisiones, posiciones ni resultados económicos.
