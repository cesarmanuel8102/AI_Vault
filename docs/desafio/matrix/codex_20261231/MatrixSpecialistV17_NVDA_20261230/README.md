# Matrix Specialist V17 · NVDA
Leer PROTOCOLO.md, COMITE.md y resultado/INFORME.md. La página resultado/NVDA_V17.html funciona sin servicios externos. Cada tramo tiene su propio directorio en resultado. Leer la tabla comparacion.csv filtrando por compra. Control identifica las cuatro referencias, Compra16 usa la política de compra de V16, Compra1 siempre intenta comprar al minuto 1 y Compra6 al minuto 6. Los importes están en USD y los porcentajes en puntos de 0 a 100. DD positivo expresa profundidad.
## Reproducir sin lanzar nuevos backtests
Desde esta carpeta, con Python, NumPy, pandas y Node. Los datos descargados se mantienen separados para cada proyecto. Un ejemplo para V17, repetir para ANT e HIST.

```powershell
node comprobar.cjs V17
python -B -X utf8 analizar.py V17
python -B -X utf8 diagnostico.py V17
python -B -X utf8 visual.py
node panel.cjs
```

La verificación Python requiere la carpeta hermana de V16 y contrasta operaciones, fechas, strikes, precios, máscaras, huellas de módulos y predicciones anteriores. La verificación JS usa los archivos locales de cada tramo exclusivamente, en centavos. El lote.py se conserva por trazabilidad. Para extraer de QC con Lean configurado se usó extraer.py con el nombre de cada tramo. Los recibos .id.json guardan proyecto, backtest y hashes. Los resúmenes .qc.json incluyen el digest corto de los logs MSNV, longitud y 16 series de control al cierre. Los datos .datos tienen hash SHA256 en .sha256. Se guardan los fragmentos originales del log y codigo.csv contiene las huellas anteriores al lanzamiento. El código principal de cada proyecto es V17.py, ANT.py o HIST.py. Los módulos mf_signals_*.py contienen la lógica compartida.
## Datos
- .datos es un arreglo JSON. El primer elemento identifica las ventanas admitidas. En cada una se guardan fecha, minuto ET, tipo (1 call, 2 put, 4 strangle), días y strikes, dos pares [ask, ancho total] en centavos por posición, cuatro cotizaciones [minuto relativo, bid, ancho total], decisiones de V16 en máscaras, primera alerta, máscara V17 y probabilidades en +29/+44. Los valores de los clasificadores se redondean a cinco decimales después de decidir. La máscara de la decisión conserva el resultado sin redondear. El índice de cada variante es la suma de A=1, B=2, C=4 y D=8. Cero identifica el núcleo. 
- Siguen los 48 libros V17 (tres compras por 16 salidas), controles V16, tamaños de muestra, métricas agregadas predictivas sobre la intersección de las 16 coberturas, cobertura anterior a la intersección, entrenamiento y embudo. HIST agrega incidencias. Los libros V17 guardan operaciones, neto base y estresado, ganadoras, anticipadas, DD en fracción, peor, retrasos y sin compra.
- prediccion.csv mide si vender antes mejora el bid respecto al minuto 60. Alertas es la primera alerta V16, Todas incluye ambas preguntas por ventana aun sin alerta. Resto se calcula sobre ventanas no admitidas, sin atribuir beneficios de cartera. El acierto de comparacion.csv es el porcentaje de operaciones cerradas positivas. atribucion.csv separa importes ganados y perdidos frente a cada control. mensual.csv y anual.csv incluyen meses operables sin señales. El histórico antiguo carece de todo el calentamiento necesario hasta abril de 2016. Las ventanas históricas no acreditan rentabilidad futura.
- La variable B usa precios medios de opciones y una inversión de volatilidad aproximada. No se ha demostrado que represente por sí sola un cambio causal de IV. Sus componentes suman otra variable del núcleo. La regularización puede por ello producir diferencias incluso con información redundante. D usa el mismo ajuste sin interacción si no alcanza la cobertura de ambos regímenes.

Después de procesar los tres tramos, ejecutar `python -B -X utf8 informe.py`. Las referencias históricas de FUENTES.md a otras versiones corresponden al trabajo previo. La revisión de V17 se encuentra en FALLO.md.

