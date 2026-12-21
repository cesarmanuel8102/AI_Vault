# Recorder VWAP de una sesión PAPER

Ejecutar desde `docs/desafio/vwap_shadow` en la laptop. El intérprete operativo es `D:/Day1_VWAP_Shadow/venv/Scripts/python.exe`. Los ejemplos usan PowerShell.

```powershell
$py = 'D:/Day1_VWAP_Shadow/venv/Scripts/python.exe'
$datos = 'D:/Day1_VWAP_Shadow/datos'
& $py -B codigo/recorder.py --private-dir $datos --session 2026-12-21 --preflight
& $py -B codigo/recorder.py --private-dir $datos
```

El segundo comando captura el día actual en Nueva York. Arrancar a las **09:20 ET** con la laptop despierta hasta el cierre XNYS. Se puede arrancar antes. El archivo del yield BIL debe estar preparado en `datos/bil` antes de iniciar. Gateway PAPER local con API habilitada, permisos de lectura de históricos y datos de opciones, puerto fijo 4002 y client ID de ensayo 28372 libre. El observador comparte Gateway con Day1 y utiliza únicamente operaciones de consulta. Conserva la configuración existente del Gateway compartido. El cliente usa `readonly=True` y comprueba que las cuentas administradas sean PAPER con prefijo DU. La aplicación sólo pide información de mercado.

`--preflight` carga las dependencias, consulta el calendario, inspecciona la ruta y lee la evidencia BIL disponible. Termina sin abrir una conexión ni crear la sesión. Un domingo el comando normal también termina sin crear una sesión. La captura sólo admite el día corriente. El commit del prerregistro, confirmado con `git rev-parse '87dd79b^{commit}'`, es `87dd79b9031ba8c2f05b68a9a02db94fad6c1e75` del 20-dic-2026 a las 19:14:14 ET. El primer día prospectivo es el lunes 21. El diagnóstico histórico usa un flujo separado.

### Disponibilidad del equipo

Se hacen hasta cinco intentos de conexión desde las 09:20, separados por hasta dos minutos. Un fallo tras la apertura termina los reintentos. Con Gateway inaccesible se archiva el fallo por sesión y ETF, con `senales=null`. La salida 0 indica sesión de barras completa o día sin sesión. La salida 2 indica sesión incompleta. La completitud de barras y la disponibilidad de las cotizaciones de cada brazo son mediciones independientes.

Un hueco, barra inválida o un cierre observado con un minuto o más de retraso inhibe decisiones posteriores de ese ETF. Las barras restantes todavía se archivan, con la marca de oportunidad. Cada carpeta diaria se crea de manera exclusiva y se conserva al interrumpir la ejecución. Un segundo arranque el mismo día rechaza la colisión. Si la laptop se apaga abruptamente, la falta de cierre en `sesion.jsonl` indica cobertura desconocida. Cada aviso sellado cuenta incluso si falta su snapshot. Un día con la laptop apagada puede carecer por completo de carpeta.

### Archivo privado y contrato de lectura

`datos/vwap/YYYY-MM-DD/` usa archivos JSONL append-only. En Windows la carpeta diaria concede acceso al usuario ejecutor y a SYSTEM. Cada línea contiene hora UTC de escritura, SHA-256 canónico y hash anterior de su flujo. Se hace flush y fsync por línea. Los sellos permiten comprobar consistencia local mediante `recorder.read_stream(carpeta, flujo)`. No constituyen un servicio de certificación horaria externo. Los relojes del laptop y del proveedor deben estar sincronizados para interpretar latencias pequeñas.

| Flujo | Contenido |
| --- | --- |
| `barras` | Barras TRADES RTH SPY/IWM de 5 minutos, etiquetadas al inicio ET, OHLCV, VWAP, sigma y z cuando existen. La parrilla termina en el cierre XNYS real. |
| `insumos`, `cadenas` | Yield con fuente, fecha y hash de `bil.load_yield(private_dir, at)`. Vencimientos SMART y strikes con conId por derecho del vencimiento elegido, observados por `reqContractDetails`. |
| `avisos`, `suprimidas`, `controles_vencidos` | Registro de `senales.Sesion.ingerir`, `E`, dirección, RV60, secuencia o candidato y asignación de `Controles.registrar`. Los avisos de sesiones anteriores restauran la FIFO. Cada sesión XNYS consume un día del plazo, incluso cuando falta su carpeta. |
| `snapshots`, `resultados` | Entrada y salida de `economia.calcular`, enlazadas por `id`. El ETF está en `etf_nbbo`, BIL en `bil_quote`. La cadena incluye los strikes del derecho elegido y las NBBO de las patas deterministas §6. En controles se captura ETF y BIL. |
| `incidencias`, `sesion` | Errores de transporte, cierre por ETF, conteos observados y esperados, primer fallo y sellos finales. Un flujo de incidencias o avisos puede carecer de archivo cuando no tuvo filas. |

La consulta de strikes usa la clase estándar del ETF, multiplicador 100 y el subyacente cualificado. La lista agregada de strikes de `reqSecDefOptParams` no acredita que un contrato exista en el vencimiento. Se eligen las dos patas sobre contratos listados y se archivan los mismos strikes a la salida. El interés abierto se consulta con generic tick 101 y se conserva su hora de recepción. Volumen, delta e IV son opcionales. La delta/IV de atribución requiere recepción en la ventana de entrada. Una disponibilidad corta recibida antes de E puede archivarse, pero sin localización y tasa verificadas el brazo corto queda `borrow_unverified`. El yield proviene del archivo del emisor. La cotización BIL es un dato de auditoría independiente. [Cadena de opciones IBKR](https://www.interactivebrokers.com/docs/tws-api/doc/contracts/option-chains) · [Interés abierto IBKR](https://www.interactivebrokers.com/support/faq/content/open-interest-data-available-tws-41562612)

### Tiempos y sensibilidad

El recorder espera el cierre de la barra y solicita su histórico desde E+2 segundos. Antes de solicitar precios del evento escribe y sella el aviso de señal/control, su asignación y los brazos previstos. `notice_ts` es el tiempo local UTC al formar el sello y `close_to_notice_ms` mide su retraso respecto de E. La definición del aviso depende del cierre, por lo que el sello de este proceso es posterior a E. No acredita el requisito literal «antes de E» de §13.

La medición primaria usa la primera NBBO válida según el reloj histórico IB en las ventanas semiabiertas de un minuto desde E y E+60 minutos. Se conservan el orden IB dentro del segundo y los tamaños. Las etapas se consultan a partir de su cuarto segundo. Ante una primera consulta sin dato mientras la ventana estaba abierta, se hace un segundo intento tras el minuto completo. Las entradas que llegan al horizonte sin haberse archivado quedan como fallo. [Histórico BID_ASK de IBKR](https://www.interactivebrokers.com/docs/tws-api/doc/md/historical-ticks)

Cada etapa lleva `quote_before_notice` por instrumento. Cada NBBO conserva `source_ts_before_notice` y `same_second_as_notice`. Una marca anterior al sello sirve para medir el criterio prerregistrado. La alcanzabilidad por el proceso queda sin acreditar. Si ambos caen en el mismo segundo, la resolución de IB impide ordenar con precisión los dos instantes. `post_notice_quote` contiene la primera NBBO válida con timestamp estrictamente posterior al sello en la página recibida, dentro de la misma ventana. Si no se verificó, se guarda null y `sensitivity_status=no_comprobado`. La sensibilidad mantiene los contratos primarios y no entra en el PnL principal.

### Lectura y pruebas

Para reconstruir las mediciones con controles entre sesiones, incluir entradas y resultados de todos los días del periodo en la misma lectura. El contrato completo de economía figura en [ECONOMIA.md](../ECONOMIA.md).

```powershell
$entradas = @(Get-ChildItem "$datos/vwap/*/snapshots.jsonl" | ForEach-Object FullName)
$salidas = @(Get-ChildItem "$datos/vwap/*/resultados.jsonl" | ForEach-Object FullName)
& $py -B codigo/economia.py tabla --snapshots @entradas --resultados @salidas
& $py -B -m unittest discover -s codigo -p test_recorder.py -v
```

La lectura directa de economía requiere snapshots materializados. Tras un apagado abrupto, usar la lectura de cobertura de `jornada.report`, que incluye avisos huérfanos como entradas con datos ausentes. Las pruebas del recorder usan dobles de Gateway y carpetas temporales. No requieren conexión al broker.
