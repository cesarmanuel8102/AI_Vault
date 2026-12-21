# Recoger evidencia QC después de una corrida

`collect_qc_evidence.py` recoge la evidencia de una corrida que el runner ya registró como `COMPLETED`. Es un lector: no crea proyectos, no envía backtests, no modifica Object Store ni cambia el archivo de estado. No declara rentabilidad, aceptación de una variante ni paridad de fills.

## Uso

Desde `docs/desafio/yoel_apertura/panel_experimentos`, en el entorno LEAN ya autenticado:

```powershell
python collect_qc_evidence.py --spec generated/qc_plans/liq_01_all-20260101-20261218.json --state runs/liq_all.state.json --variant control --out evidence/qc/liq_all_control_attempt_01 --max-pages 80
```

`--state` debe identificar el archivo que realmente se usó al lanzar esa corrida. La carpeta `--out` debe ser **nueva**; el exportador rechaza una existente. Para repetir una lectura incompleta, conserva el intento anterior y usa otro nombre de salida. La repetición consulta los mismos IDs; no vuelve a ejecutar el experimento.

Antes de cualquier petición se exige correspondencia exacta del SHA del plan, variante, parámetros, estado `COMPLETED` y los IDs de proyecto/backtest registrados. El plan y estado se leen completos una sola vez para vincular el intento y se guardan copias en la salida. No se exige que las fuentes locales sigan disponibles para recuperar una corrida histórica ya completada; la identidad usada es la del plan registrado.

## Qué se recoge

- Respuestas JSON de órdenes, incluidos los eventos que devuelva QC, sin transformar comisiones o ejercicios en un CSV supuesto.
- Los tags de auditoría `BOOK`, `CHECK`, `PANELDATA`, `PANELENTRY`, `PANELEXIT`, `TPNET`, `EXPIRY`, `LIQUIDITY`, `RANK_PREFIX` y `SELECT`.
- Cada página recibida, incluso respuestas `loading`, errores estructurados y páginas que no superen la validación.
- `collected.json` por grupo, con los elementos recibidos y aceptados estructuralmente hasta ese momento.
- `manifest.json`, con IDs, SHA del plan, hashes de todos los archivos de evidencia, número de peticiones y completitud por grupo.

Aquí **raw** significa conservar la estructura JSON que entregó el SDK y serializarla como UTF-8. No significa disponer de los bytes HTTP originales. Los logs se usan para auditar el comportamiento del experimento; este lector no convierte los logs en una fuente de historia de mercado.

## Paginación y presupuesto

Las órdenes se consultan en `/backtests/orders/read`; el intervalo solicitado cumple `end-start < 100`. Si la API devuelve `status=loading`, se conserva esa respuesta y se vuelve a consultar el mismo intervalo mientras quede presupuesto. La estructura documentada de respuesta contiene `orders` y `length`. [Referencia oficial de órdenes](https://www.quantconnect.com/docs/v2/cloud-platform/api-reference/backtest-management/read-backtest/orders).

La semántica resumida de `length` de órdenes no se usa para declarar terminada una página no vacía: se continúa hasta una página vacía coherente. Si el servicio rechaza la consulta terminal, la colección permanece incompleta para revisión; no se supone que se recibieron todas las órdenes. Se detectan IDs de orden repetidos entre páginas.

Los logs se leen filtrados por tag y se contrastan con el total declarado para ese filtro. Un total cambiante o una página vacía antes de ese final conserva estado incompleto. [Referencia oficial de logs](https://www.quantconnect.com/docs/v2/cloud-platform/api-reference/backtest-management/read-backtest/logs).

`--max-pages` es un límite **global** de peticiones para órdenes y todos los tags, incluidas las respuestas `loading` y los intentos fallidos. Se admiten entre 1 y 500, con valor predeterminado 80. No hay pausas automáticas ni un ciclo infinito de polling. Los timeouts de una petición individual corresponden al cliente LEAN existente. Cada intento queda registrado antes de la llamada para conservar evidencia si el proceso se interrumpe.

## Interpretación

`COLLECTED` significa que todos los grupos alcanzaron su condición de finalización de lectura. Un tag con cero líneas queda registrado explícitamente; no demuestra por sí solo que esa instrumentación debiera existir o que la estrategia sea correcta. `INCOMPLETE` identifica el grupo, número de páginas y causa, y conserva los archivos parciales. El proceso devuelve código 0 para colección completa y 2 para incompleta.

Las propiedades `baseline_fill_by_fill_parity` y `economic_result` del manifiesto permanecen `NOT_ASSESSED`. El archivo de estado del runner no se modifica. Una conciliación posterior debe reconstruir los eventos reales de compra/venta, expiración, ejercicio, entrega de acciones y comisiones, manteniendo sus monedas y multiplicadores. Una respuesta de órdenes completa y un conjunto de logs completo todavía no equivalen a un libro económico conciliado.

## Pruebas

Cinco pruebas con una API falsa comprueban paginación tras `loading`, límites globales, conservación de respuestas incompletas, vinculación del plan, rechazo de corridas pendientes, prohibición de sobreescritura, hashes de archivos y ausencia de modificación del estado. No se contactó QC para estas pruebas.
