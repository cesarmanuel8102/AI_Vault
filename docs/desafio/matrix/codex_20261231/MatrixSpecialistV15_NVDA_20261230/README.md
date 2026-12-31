# Specialist V15 para NVDA
Esta carpeta separa cálculo en QuantConnect y auditoría posterior. No activa ningún piloto. Los importes corresponden a libros paralelos en LEAN con precios históricos. No hay órdenes nativas. Protocolo y discusión previa en PROTOCOLO.md y COMITE.md.

## Archivos
- V15.py y ANT.py son las entradas de cada proyecto en la nube. mf_signals_v15.py contiene el gestor de tiempos y el libro de 16 variantes. El resto de módulos preserva los modelos de referencia y sus entrenamientos. Los ficheros id.json verifican código y protocolo por SHA256. Los qc.json guardan cifras agregadas entregadas por LEAN. Los datos del gráfico proceden exclusivamente de la reconstrucción de las trazas.
- V15.datos y ANT.datos contienen la salida de cada corrida. Elemento 0, ventanas con instantánea de +0, ask de −5, ejecuciones de +1/+6 con disparos de B, C y D, salidas por objetivo y extremos. Elemento 1, libros V15. Resto, mismo esquema que el registro V14. Los importes se almacenan en centavos. Spread en centavos completos del ancho bid/ask. Para estrés se carga otra mitad en cada lado además de las comisiones.
- En resultado/V15 y resultado/ANT, operaciones.csv incluye fallos y decisiones sin compra. j mide espera adicional respecto a compra en +1. objetivo indica minutos desde t y salida es el minuto real de NY. Las columnas ask y bid son el importe en USD del conjunto de contratos de la estructura. Comparacion.csv contiene métricas por cartera, diferencias vs V13-A e intervalos sobre diferencias. Sufijo aj corresponde a bandas simultáneas para las 15 variantes. Marginales.csv enfrenta cada regla a su ausencia en ocho contextos. No son ocho muestras independientes.
- En timing.csv, total compara resultados de acciones distintas incluyendo abstenciones. Pareadas exige compra de ambos. ABCD_B, ABCD_C y ABCD_D aíslan si la venta cambió favorablemente el resultado de esa misma entrada frente a liquidar a +60. En clasificacion.csv se evalúa una decisión binaria sobre dos horarios alternativos entre operaciones emparejadas con precios distintos. En la venta se evalúa el primer voto de D contra la alternativa pura +75 para poder compararlo con V14-D. El resultado de ejecutar la revalidación a +64 y +69 está en timing.csv. Prevision_original.csv contiene las previsiones históricas de beneficio en origen conciliadas contra la cinta recalculada.
- Extremos.csv contiene máximos posteriores al hecho solo si están presentes todos los minutos indicados. El intervalo 2–60 sirve para compra +1, el 7–60 es común a ambas entradas y 60–75 cubre la prolongación. Cedido mide diferencia frente al bid +60. Las tres cifras no se suman. No se emplean como señal, beneficio realizado ni objetivo de rentabilidad.

## Auditoría local sin repetir QC
Requiere Python con pandas, numpy y pytest, Node y la carpeta hermana original MatrixSpecialistV14_NVDA_20261230. Trabajar desde esta carpeta. No hace falta repetir lote.py ni acceder a credenciales. Los archivos .datos ya se extrajeron de los logs MSNV numerados de cada proyecto con extraer.py.
```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
python -B -m pytest -q -p no:cacheprovider test15.py
foreach ($tag in 'V15','ANT'){
    node verificar.js $tag
    if ($LASTEXITCODE) {throw 'Falla verificación'}
    python -B -X utf8 informe.py $tag
    if ($LASTEXITCODE) {throw 'Falla conciliación'}
    python -B detalle.py $tag
    python -B patrones.py $tag
    python -B repeticion.py $tag
}
python -B grafico.py
node checkvisual.js
python -B documento.py
```
La revisión del interactivo aplica cada opción de periodo, modelo y costes a los datos embebidos y coteja el último punto con su saldo. No equivale a revisar el aspecto visual en todos los navegadores.
