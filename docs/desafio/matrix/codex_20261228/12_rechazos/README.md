# Matrix 0DTE · Revisión de candidatos rechazados
Abrir resultado/INFORME.md. PROTOCOLO.md fija las reglas y GENERALIZACION.md el análisis de transferencia. Todas las cifras son simuladas. La referencia original está en ref. Se reproducen tres variantes independientes y una auditoría con repetición técnica de salida. Los algoritmos se guardan como archivos independientes, uno por proyecto QC.

## Reproducción local
Descomprimir en una carpeta de trabajo. En la raíz, Python 3.11 con pandas, numpy y pytest, sin -O. No se necesitan claves para ejecutar el análisis local.

    python -B -X utf8 verificar.py
    python -B -X utf8 -m pytest -q -p no:cacheprovider
    python -B -X utf8 economia.py
    python -B -X utf8 transferencia.py
    python -B -X utf8 informe.py

La comprobación inicial usa los hashes de los archivos entregados. Cada brazo concilia sus eventos contra el saldo nativo. La referencia de efectivo es saldo constante de USD 10.000. Los archivos de actuaciones del selector registran sesión, candidato y opción elegida o ausencia de ejecución. Los resultados de casos.txt proceden del resumen en REG. El control SIN es una reconstrucción sobre esos mismos casos, no un backtest nativo adicional. cinta.py recupera las observaciones, cuentas.py verifica órdenes, economia.py contrasta propuestas y saldos, transferencia.py estudia dirección relativa, coste y concentración.

## Correspondencia con QuantConnect
Para reproducir en la nube, usar cada uno de AMP (anterior), AUD, MEC, APR, ORD y REG como main.py de un proyecto nuevo Python en LEAN y copiar los cinco módulos mf_signals_*.py. Requiere datos históricos de acciones estadounidenses, opciones y fundamentales. Los archivos .id.json y .qc.json registran identificadores y versiones. Cada hora de mercado es ET. El calendario de señales incluye precalentamiento. La cuenta solo opera en el tramo evaluado 2024–2026.

La primera subida fue rechazada antes del backtest por el uso de una librería de compresión para la salida. Se retiró. La ejecución de AUD reprodujo los saldos, pero su registro de investigación quedó truncado. La cuenta no permite descargar el Object Store y no se escribió en él para esta recuperación. REG conserva el mismo algoritmo de AUD hasta la sección de informe y devuelve estadísticas de simulación en texto. Los resúmenes QC de los primeros brazos no mostraron los hashes largos de las cintas. Se contrastan las decisiones por sesión, motivos, contratos y dinero contra la repetición técnica y las órdenes. La exportación REG se contrastó mediante dos lecturas con paginación diferente y el tamaño reportado por QC. El hash se calculó localmente. QC no devolvió los hashes de REG. No se afirma identidad binaria de todas las cotizaciones observadas en distintas corridas.

## Convenciones y límites
En casos_2217.csv cada fila representa un activo y una sesión, con el desenlace de una compra teórica ATM si constan los precios. Los valores que faltan no son ceros. Si se elige un ITM se incluye además una fila separada en alternativas.csv. Los registros de revalidaciones.csv son alternativas simultáneas, no posiciones de una sola cuenta. En las métricas del selector mecánico, impulso representa el negativo del puesto en el ranking de su sesión, con desempate alfabético. En casos.txt los costes de cruce se guardan en medios dólares. La codificación del veto suma uno al superar la regla a las 10:31 y dos al superarla a las 10:32. Los resultados de candidatos se calculan antes de redondear las predicciones de diagnóstico.
Los operadores de la matriz pueden producir predicciones distintas de lo que sugiere el término ganadora. Signo es el de la predicción neta frente al resultado de la opción, un cero cuenta como no acierto. Los intervalos de las métricas del diagnóstico remuestrean meses completos conjuntamente. Los comparadores por activo o año no reentrenan. Los periodos han sido investigados varias veces.

