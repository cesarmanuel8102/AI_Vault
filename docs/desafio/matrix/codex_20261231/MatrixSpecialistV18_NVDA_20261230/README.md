# Matrix Specialist V18 · NVDA
## Entrega
Ver PROTOCOLO.md, COMITE.md, FALLO.md, resultado/INFORME.md y resultado/NVDA_V18.html. Las carteras se calculan en QuantConnect con históricos reales de cotizaciones por minuto y supuestos de negociación. Ninguna orden nativa, prueba en broker ni dato de resultados futuros. El contraste histórico utiliza periodos ya investigados.
## Archivos y reproducción
Cada tramo tiene un archivo principal, V18.py, ANT.py o HIST.py además de los módulos mf_signals. mf_signals_v18.py contiene los modelos nuevos, con la admisión y referencias heredadas de V16. Cada recibo .id.json contiene identificadores y hashes de proyecto. .qc.json almacena estadísticas y suma de control corta. El log original MSNV se conserva por fragmentos y su ensamblado en .datos, con SHA256 en .sha256. codigo.csv identifica los archivos previos al envío. El script lote.py es el lanzador que subió y cotejó el código en proyectos nuevos. Evitar duplicar corridas. El análisis utiliza el directorio hermano MatrixSpecialistV17_NVDA_20261230 para comparar entradas, precios, señales y predicciones originales.
 
Desde esta carpeta con PowerShell, Node y Python con NumPy, pandas y pytest.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
python -B -X utf8 -m pytest -q -p no:cacheprovider test18.py
foreach ($tag in 'V18','ANT','HIST') {
    node comprobar.cjs $tag
    python -B -X utf8 analizar.py $tag
    python -B -X utf8 diagnostico.py $tag
}
python -B -X utf8 visual.py
node panel.cjs
python -B -X utf8 informe.py
```

## Datos
El primer elemento JSON de .datos registra por ventana admitida fecha, minuto, tipo, DTE, strikes, dos compras y cuatro cotizaciones de salida, decisiones V16, dos máscaras de venta V18 y puntuaciones seleccionadas. Precios y anchos en centavos por posición. En cada máscara el bit en índice 0 es el núcleo. Los demás índices suman 1 (trayectoria), 2 (magnitud), 4 (presión) y 8 (transferencia). El 16 es el control directo de 1+2. Se guardan las puntuaciones de los índices 0, 1, 2, 3, 4, 8, 15 y 16, redondeadas a cinco decimales después de decidir. El umbral de los índices con magnitud y del 16 es cero. Para los demás es 0,50.
Los elementos siguientes de .datos incluyen los libros de Compra1, Compra6 y Compra16, las referencias V16, los recuentos de admisión, los agregados de predicción y cobertura, el entrenamiento, el embudo AMD y el control de conteos. HIST incluye incidencias de precios y calentamiento. Los índices 17 a 24 de predicción corresponden a modelos entrenados en el otro activo. En AMD los ocho propios y los ocho cruzados solo se evalúan cuando ambos activos permiten ajuste.
## Tablas por tramo
- comparacion.csv, operaciones.csv y atribucion.csv informan neto y riesgo según compra y regla de salida. Compra1 intenta comprar al minuto siguiente a la señal y Compra6 espera cinco minutos adicionales. Compra16 es un control auxiliar. V13-A y Espera5 salen en +60 respecto a la señal. Efectivo sin interés ante falta de compra. Las filas sin operación tienen saldo incremental cero.
- prediccion.csv usa dos preguntas por ventana como máximo, cobertura de datos comunes y disponibilidad de modelo. Cada horizonte tiene su propia etiqueta. El error de probabilidad (Brier) y el de magnitud (MSE normalizado) tienen escalas diferentes. Ganar más por anticipar una venta y concluir una operación en ganancia son objetivos distintos. La suma diagnóstica puede incluir dos salidas hipotéticas por caso y jamás se suma a una cuenta.
- mensual.csv y anual.csv incluyen meses sin operaciones. Los controles se repiten para cada compra. Filtrar una compra antes de agregar. intervalos.csv cubre las dos compras principales, 16 políticas y tres comparaciones. Un resultado favorable en un modelo elegido a posteriori sigue siendo exploratorio.
- marginal.csv contiene los ocho pares con y sin cada componente. desglose.csv separa alertas de V16, estructura y horario. operaciones12.csv detalla las ventas principales. ordenacion.csv es un diagnóstico adicional por horizonte sobre ocho puntuaciones guardadas.
- embudo.csv conserva el paso de candidatos NVDA a opciones AMD. Se exige la misma banda y minutos a vencimiento. La transferencia estudia el patrón de venta con pares contemporáneos, sin construir una cartera autónoma de AMD ni demostrar independencia sectorial. Las observaciones con bid posterior faltante se excluyen de las etiquetas y se informan. 

