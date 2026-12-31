# Revisión de las salidas de NVDA

Son simulaciones de investigación con libros paralelos sin envío de órdenes. Ver PROTOCOLO.md, COMITE.md y resultado/INFORME.md. Los tiempos se cuentan en minutos desde la señal y las horas corresponden a Nueva York. En operaciones.csv los precios de las patas se agregan en dólares por posición. El neto usa ask de compra y bid de venta e incluye 1 USD por contrato y lado. El DD ignora las oscilaciones intratrade. La columna de estrés descuenta de nuevo comisiones y semihorquillas. Ninguna simulación acredita prioridad en cola, profundidad histórica a nivel de tick ni sincronía exacta entre las patas.

## Comprobación local sin relanzar QC

Con Python, pandas, numpy y Node disponibles, desde la carpeta del experimento, ejecutar lo siguiente en PowerShell. El analizador usa también la carpeta de la versión anterior para verificar que se mantienen las compras. Conservar las rutas de referencia en analizar.py o trasladar solo esas referencias si cambia la unidad.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"
python -B -X utf8 -m pytest -q -p no:cacheprovider testestado.py
foreach ($tag in 'DYN','ANT','HIST') {
    node comprobar.cjs $tag
    if ($LASTEXITCODE) {throw "Error de conciliación"}
    python -B -X utf8 analizar.py $tag
    if ($LASTEXITCODE) {throw "Error de contraste"}
    python -B -X utf8 diagnostico.py $tag
    if ($LASTEXITCODE) {throw "Error de desglose"}
    python -B -X utf8 variables.py $tag
    python -B -X utf8 separar.py $tag
    python -B -X utf8 contraste.py $tag
}
python -B -X utf8 comparar.py
python -B -X utf8 visual.py
node panel.cjs
python -B -X utf8 informe.py
```

Los archivos .id.json vinculan proyecto, prueba, protocolo y código. Los .qc.json conservan el cierre del motor. La cinta .datos se extrae del registro de QC y su digest se compara con las estadísticas de ejecución. Cada periodo empieza de nuevo con 10.000 USD. No concatenar saldos como si fuese una cartera continua. Los datos de 2015 y el primer trimestre de 2016 no tienen historial suficiente para el diseño de la prueba. Consultar resultado/HIST/incidencias.json para los periodos omitidos y precios ausentes. Los identificadores de fila son la fecha y el minuto de la señal, compartidos por las variantes. Las estrategias se evalúan por separado sobre señales compartidas. No sumar sus beneficios.


