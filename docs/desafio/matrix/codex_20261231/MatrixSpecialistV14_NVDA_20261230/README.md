# Reproducción de Matrix Specialist V14
## Directorios
Esta carpeta recoge únicamente la investigación mediante simulación en QuantConnect de opciones sobre NVDA. El análisis local requiere Python con pandas y numpy, Node y el directorio hermano MatrixSpecialistV13_NVDA_20261230 con los archivos originales. No requiere activar cuentas de trading. Todas las referencias de los ficheros .datos se comprueban antes de calcular comparaciones.

## Orden
1. Leer COMITE.md y PROTOCOLO.md. Los ficheros V14.py y ANT.py son las respectivas entradas de LEAN y comparten mf_signals_*.py. El cargador lote.py ya ejecutó las corridas. Los .id.json incluyen hashes SHA256 de fuentes y protocolo. Los .qc.json incluyen proyecto, identificador de backtest y totales por cartera calculados dentro del algoritmo. La cuenta nativa de LEAN permanece en efectivo. Los importes del ensayo proceden de sus libros simulados en paralelo.
2. Para comprobar sin red, en esta carpeta ejecutar el bloque siguiente en PowerShell. Los ficheros .datos contienen la salida reconstruida por extraer.py desde los fragmentos de log MSNV numerados. extraer.py se comunica con la API de QC solo si falta el caché. No copiar ficheros de autenticación.
```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
python -B -m pytest -q -p no:cacheprovider test14.py test_audit.py
foreach ($tag in 'V14','ANT'){
  node verificar.js $tag
  if ($LASTEXITCODE) { throw 'Revisión de saldos' }
  python -B -X utf8 informe.py $tag
  if ($LASTEXITCODE) { throw 'Revisión estadística' }
  python -B detalle.py $tag
  if ($LASTEXITCODE) { throw 'Revisión estadística' }
}
python -B grafico.py
node checkvisual.js
python -B documento.py
```
3. Ver resultado/INFORME.md y resultado/NVDA_V14.html. En resultado/V14 y resultado/ANT, operaciones.csv incluye también abstenciones y compras fallidas, que deben excluirse para calcular acierto. La columna j indica minutos de espera desde el origen y vale -1 si se decidió abstención. Solo se discute la parte dinámica ya condicionada a V13-A.
4. prediccion.csv audita pronósticos en origen, bajo cobertura común y a horizonte común. Las diferencias de MAE se calculan frente a la predicción en USD del modelo V12-ABCD a 60 previo al filtro de V13-A. Las filas D miden el incremento a +75 sobre +60. No se deben mezclar estas dos muestras, ni confundir una señal correcta de beneficio con la dirección de la acción.
5. En comparacion.csv, las columnas lo e hi se refieren a las diferencias respecto a V13-A. Las columnas aj usan máximo desvío simultáneo sobre las quince variantes y 30.000 remuestreos por mes. No cubren la búsqueda de versiones previas. Drawdown porcentual entre operaciones cerradas y acierto porcentual. Estrés = neto menos otra vez comisiones y coste de cruce de la horquilla. La curva es nominal, sin remuneración de efectivo, intereses ni impuestos.
6. Cierres alternativos y esperas fijas son controles aritméticos sobre esos mismos registros de QC. Los objetivos +60 y +75 se cuentan desde la señal, la compra ocurre al minuto siguiente. Los quote bars no garantizan simultaneidad de patas ni llenado real. Una semana de expiración, coste o lag distintos pueden modificar los resultados. No se envían órdenes.

