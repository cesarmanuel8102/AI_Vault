# NVDA Matrix Specialist V16
## Entrega
- Leer PROTOCOLO.md, COMITE.md, FALLO.md y resultado/INFORME.md. Interactivo resultado/NVDA_V16.html, sin servicios externos.
- En QC cada proyecto contiene su entrada como main.py (aquí V16.py, ANT.py o HIST3.py) y módulos mf_signals_*.py. Se mantiene V13-A sobre V10-C mediante el modelo del módulo V12, índice 15 y cierre fijo. Los módulos V13 a V15 se conservan como antecedentes y no se ejecutan. El módulo mf_signals_v16.py gestiona el tiempo de V16. No se envían órdenes a broker ni se usan los fills nativos de LEAN. Los precios tienen granularidad de minuto.
- Los recibos id.json incluyen huellas SHA256 de fuentes, protocolo y proyecto. Los archivos qc.json contienen saldos resumidos arm0 a arm29. Extraer.py reconstruye los datos desde fragmentos numerados de logs MSNV y verifica el digest. Se guardan los fragmentos y las salidas .datos. No repetir los backtests para verificar.
## Qué significa la cinta
- El primer elemento de cada .datos contiene fecha, minuto NY, estructura, DTE, strikes, costes de compras posibles, bids de salidas, máscaras de decisión, etiquetas binarias y distancias a vecinos. Los precios dentro de .datos están en centavos, el ancho es la horquilla completa. El segundo elemento contiene libros antes y después del filtro, en el orden admitidas y resto. El tercero incluye recuentos predictivos y suma de Brier. El cuarto es cobertura. Siguen trimestres, saldos por mes de las políticas principales, conteos y controles anteriores. Los libros de no admitidas son sumas hipotéticas por una unidad, sin imponer un saldo disponible ni inferir rendimiento de una cuenta. No se suman con las admitidas.
- En cada subcarpeta, comparacion.csv incluye DD porcentual entre cierres, intervalos pareados y bandas simultáneas para 16 variantes y dos referencias. Las políticas denominadas AB_sin_* son ajustes nuevos sin una variable. Contexto usa solo las cuatro variables alternativas y el núcleo. AB_Contexto añade las cuatro a AB. C y D no forman parte de estos diagnósticos. Acierto en comparacion.csv es la fracción positiva de compras cerradas. En prediccion.csv es la clasificación correcta de los cuatro cambios. Brier menor es mejor. D decide con una prueba adicional de estabilidad y mantiene el Brier de la probabilidad original. No leer TOTAL como casos independientes. Se incluye el detalle por pregunta. Si falta una clase, acierto equilibrado sin definir.
- Los modelos se evalúan predictivamente en la intersección común. Se entrena cada especificación sobre la muestra disponible, por lo que una diferencia de resultado puede deberse también a la cobertura. Sin modelo se conserva la compra +1 o venta +60 en esa decisión. Un voto conservador temprano puede ir seguido de una decisión posterior si la política aún mantiene la posición. Las etiquetas de venta comparan alternativas con la misma base de coste. Su signo depende solo del bid relativo si la posición existe. Las etiquetas no imputan precios ausentes.
- Los diagnósticos de no admitidas usan sus propias etiquetas y no alteran el pasado. La cohorte entra en el ajuste futuro al vencer el trimestre al igual que las admitidas. No constituye un conjunto de validación intacto. La cinta ampliada conserva solo agregados para el resto, no sus operaciones individuales.
## Verificación sin red
Se requieren Python con numpy, pandas y pytest, Node y la carpeta hermana original MatrixSpecialistV15_NVDA_20261230. La comparación con V15 se hace para los dos periodos solapados. V16 usa una ventana histórica adicional.
```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
python -B -X utf8 -m pytest -q -p no:cacheprovider test16.py test_hist16.py
foreach ($tag in 'V16','ANT','HIST3'){
  node verificar.js $tag
  if ($LASTEXITCODE) {throw 'Revisar saldo'}
  python -B -X utf8 informe.py $tag
  if ($LASTEXITCODE) {throw 'Revisar conciliación'}
  python -B -X utf8 detalle.py $tag
  python -B -X utf8 impacto.py $tag
}
python -B comparar.py
python -B grafico.py
node checkvisual.js
python -B documento.py
```
El test del visual comprueba cada selección de periodo, variante y fricción contra la cifra agregada. No es una prueba visual en todos los dispositivos.
## Incidencias históricas
Los intentos HIST y HIST2 se guardan únicamente como evidencia del fallo. El primero se detuvo al faltar trimestres de ajuste. El segundo no pudo iniciar una nueva ventana mientras quedaba pendiente la cotización de otra anterior. HIST3 conserva hashes de los módulos comunes y añade un control de disponibilidad para exigir los ocho trimestres y las franjas requeridas. Las ventanas contrafactuales no admitidas que siguen sin bid al llegar el siguiente origen pasan a un seguimiento aparte al final del intervalo. Se registra recuperación tardía si aparece precio antes de cierre. Si termina la sesión sin precio válido se registran sin valoración y se excluyen de los resultados unitarios de la cohorte. Nunca se imputan salidas. Una ventana admitida pendiente sigue impidiendo otra entrada. Consultar resultado/HIST3/incidencias.json, huecos.csv y disponibilidad.csv. El test de regresión test_hist16.py reproduce la colisión y la falta de cotización.

