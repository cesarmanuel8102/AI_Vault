# Salidas: PER-01 y CAP-01

## Estado verificable

Implementación y generación local completas. **17 pruebas funcionales pasan**; se compilan los archivos como Python, sin importar LEAN. Esto no acredita compilación QC, disponibilidad de datos de opciones ni rentabilidad de las candidatas. `generated/exits/manifest.json` conserva el estado `BUILT_ONLY_NOT_QC_COMPILED_OR_BACKTESTED` hasta que un ejecutor registre evidencia externa por separado.

Las fuentes proceden de `8bd3474df8bedb62048de0ca12ddc55a54c5e508`. El generador valida sus bytes contra los identificadores Git del `main.py`, los dos módulos de señales/contratos y el registro de corridas. No modifica las fuentes publicadas. En `generated/exits/original/` conserva el algoritmo original; en `generated/exits/common/` escribe un único algoritmo instrumentado para control y ambas candidatas.

## Comparación registrada

| Corrida | Código | Diferencia respecto al control instrumentado |
|---|---|---|
| EXIT-BASE | Original exacto | Reproduce la corrida publicada |
| EXIT-CTRL | Instrumentado | Ninguna regla económica nueva activada |
| PER-01 | Mismo instrumentado | `m5_requires_underlying_adverse`: `true` → `false` |
| CAP-01 | Mismo instrumentado | `tp_basis`: `gross_bid` → `net_liquidation_estimate` |

Se usan los parámetros **efectivos del recibo publicado**, no los valores predeterminados del archivo: delta 0,70; 0DTE; TP 10%; asignación 10%; modo fill; checkpoint M5; pérdida M15 −40% con subyacente adverso; `economics_gate=true`; los seis ETF; ventana continua 2020-01-01 a 2026-12-18; capital inicial $100.000. No se cambia el tamaño, horario, señal, selección de contrato, prioridad del TP, ejecución parcial ni tratamiento de expiraciones.

Referencia: proyecto QC `41381429`, backtest `66438d92d1dbf528c2952f4d2edcb401`. El registro publicado indica 72 entradas, 72 cierres, comisiones $2.474,90 y resultado neto −$22.851,35 redondeado. El archivo `corridas_qc.json` conserva los parámetros y el enlace al backtest.

Antes de interpretar PER-01/CAP-01 deben concordar EXIT-BASE y EXIT-CTRL: no basta igual beneficio final; comparar contratos, horas, cantidades y precios de todos los `BOOK`, cierres, expiraciones y comisiones del registro QC. Después, cada candidata se compara separadamente con EXIT-CTRL. La conciliación por períodos debe usar los fills de cada nueva corrida, porque el capital disponible y el tamaño de operaciones posteriores pueden cambiar.

## PER-01: pérdida a los cinco minutos

El control exige simultáneamente una pérdida del precio bid de al menos 25% y un movimiento adverso del subyacente. La candidata elimina únicamente esa condición direccional en el checkpoint **exacto de cinco minutos**. El umbral sigue siendo −25%; no se incorpora un stop continuo ni recuperación tardía del checkpoint. Si llega una observación a los 5,5 minutos, este cambio no la convierte en la observación de M5. La regla M15 y su parámetro `failure_underlying_adverse` permanecen intactos.

Hipótesis: cortar antes pérdidas que aparecen aun cuando el subyacente no se mueve contra la posición. Objeción del panel: el deterioro puede provenir del spread o de ruido transitorio, y una salida temprana puede eliminar recuperaciones. Las pruebas funcionales verifican lo que hace la regla; solo una nueva simulación completa puede medir su efecto económico.

## CAP-01: objetivo después de costes estimados

El control compara `bid / entry_price - 1` con 10%. La candidata compara una **estimación del retorno de liquidación neta** con el mismo 10%:

```
(cobros de venta ya realizados + cobro estimado de contratos restantes − débito real de entrada)
/ débito real de entrada
```

El débito de entrada es la disminución de efectivo observada alrededor del fill síncrono, ya calculada por el algoritmo original para verificar el presupuesto. Incluye el precio ejecutado y los costes contabilizados en ese momento. Los cobros posteriores se registran de la misma forma. Para estimar contratos restantes se usa exclusivamente la cotización actual válida que acepta `_depth`: quote de esta barra, sin fill-forward, bid/ask válidos y capacidad disponible después del consumo previo de esa barra.

La posición se divide hipotéticamente en bloques del tamaño de la profundidad actual. Para cada tamaño de bloque se consulta el modelo de comisiones existente con una orden **sell** y el modelo de slippage existente. Se cobra la comisión de cada orden hipotética, incluidos mínimos por orden. El multiplicador procede del contrato. Se exige moneda USD, que corresponde a este experimento; una comisión de moneda distinta no se asume convertible ni igual a cero. Un coste no disponible, una cotización insuficiente o un resultado no finito produce `UNAVAILABLE` y no dispara el TP neto.

**Supuesto explícito:** precio bid, profundidad y estado de los modelos de costes se mantienen constantes para estimar esos bloques. El programa no afirma que esa liquidez exista en las barras futuras. Tampoco vende todos los bloques inmediatamente ni modifica el modelo de ejecución.

Una vez que el algoritmo inicia el cierre, conserva la conducta original: continúa cerrando en bloques disponibles sin reevaluar la señal de salida. El precio posterior puede empeorar. Por eso un TP neto estimado de 10% **no garantiza** un retorno realizado de 10%. La prueba funcional de cierre parcial usa precios sintéticos sucesivos peores para comprobar que el registro final conserva el menor retorno realmente recibido, en vez de reemplazarlo por la estimación inicial.

Hipótesis: evitar cierres que aparentan alcanzar el TP bruto pero dejan menos después de costes. Objeción del panel: esperar el umbral neto más alto puede devolver ganancias o convertir posiciones en pérdidas. También aumenta la dependencia de una estimación de liquidez futura. Se debe medir retorno neto, pérdida máxima, ganancias devueltas, tiempo adicional, expiraciones y entregas de acciones, además del porcentaje de aciertos.

## Trazabilidad

- `PANELDATA`: clave de Object Store y SHA-256 del texto recibido. La clave histórica es `41381396/yoel-frozen-0925.json`. La identidad del contenido es desconocida en este sandbox hasta leer ese registro de una corrida QC. Debe coincidir entre control instrumentado y candidatas.
- `PANELENTRY`: contrato, hora UTC, order ID, débito real de entrada, precio, cantidad, multiplicador y moneda.
- `TPNET`: observación de umbral bruto o neto, entradas del estimador, bloques, costes, resultado estimado y decisión. Los rechazos por cotización insuficiente al alcanzarse el TP bruto también quedan registrados.
- `PANELEXIT`: cobro real acumulado de ventas por mercado, cantidad que queda y retorno realizado solo al acabar esos cierres por venta.
- `BOOK`, `CHECK` y `EXPIRY`: se conservan los registros originales.

`PANELEXIT` no sustituye el libro completo de fills. Si hay expiración, ejercicio, entrega de acciones o liquidación de margen, la conciliación económica debe seguir esos movimientos hasta su cierre en el registro QC. Tampoco un timestamp de recepción de IBKR prueba que una cotización esté actualizada.

## Ejecución local

Desde este directorio:

```bash
python -m unittest test_exit_policy test_build_exit_variants -v
python build_exit_variants.py
```

La segunda orden genera archivos y manifiestos; **no inicia ninguna corrida**. `manifest.json` contiene `code_packages`, `runs`, dependencias, parámetros, hashes y tags de log para un ejecutor QC. Antes de lanzar se debe verificar acceso al Object Store histórico y usar proyectos de investigación separados de los que trabajan Muse/Codex.

Las pruebas cubren umbrales, costes por bloques, multiplicador, datos desconocidos, desbordamiento numérico, copia exacta de fuentes, rechazo de una fuente alterada, una sola variación de parámetros, decisiones del control original frente al instrumentado, M5/M15 y cierres parciales. El motor LEAN y sus fills no se simulan con precisión económica en estas pruebas; las dependencias del motor son sustitutos de frontera. No se ha ejecutado aquí la suite operativa completa de Day1.

## Evaluación pendiente

El período 2020–2026 ya fue examinado y motivó estas hipótesis: sus nuevas corridas serán exploratorias. Una mejora allí no constituye validación fuera de muestra. El panel debe conservar los resultados desfavorables, analizar concentración por fecha/símbolo, separar 2020–2025 de 2026 y registrar una validación posterior con datos aún no examinados antes de proponer adopción.
