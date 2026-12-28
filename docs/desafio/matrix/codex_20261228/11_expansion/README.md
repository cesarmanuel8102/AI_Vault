# Matrix 0DTE. Experimentos del 28 de diciembre
Abrir resultado/INFORME.md. El protocolo establece la comparación antes de medir los tres brazos. Para reconstruir sin conexión, descomprimir y ejecutar desde esta carpeta con Python 3.11, numpy y pandas, sin desactivar assertions.

    python -B -X utf8 verificar.py
    python -B -X utf8 -m pytest -q -p no:cacheprovider
    python -B -X utf8 reconstruir.py
    python -B -X utf8 balance.py
    python -B -X utf8 informe.py

Para reproducir en QC, cada algoritmo AMP.py, MAG.py o HIB.py va por separado como main.py con los cinco módulos mf_signals. Se necesitan datos de opciones, de acciones y para la ampliación el universo fundamental estadounidense. Las trazas corresponden a logs con prefijo MXE, exportadas sin ese prefijo. Las fechas e índices están en ref/panel.csv. Los minutos corresponden a ET desde medianoche. Los JSON son exportaciones de las órdenes y resúmenes de backtest. La reproducción local valida las exportaciones y no requiere credenciales. Los generadores amp.py.in y generar.py documentan los cambios frente a ref/LIQ.py y ref/BOTH.py. La valoración preliminar reconstruida es únicamente una comprobación cruzada de HIB.

La primera ejecución de AMP (proyecto 41804685, backtest 1076d39bb17ca206d03d7b2c08df7518) se detuvo antes de ejecutar ninguna orden al intentar acceder a las 09:31 a un candidato que se construye a las 10:30. Se conserva el código y fallo en incidencia1. El único cambio de la recuperación fue acotar esa sección al horario de trabajo definido desde las 10:30 hasta las 12:59 ET.
La segunda AMP (41808539, 2b54e5caa272d13b7749a24fe4c27ca4) completó el periodo pero le faltó el universo adicional del 2 de enero de 2024. Se preservan datos en incidencia2. Se normalizó la fecha de disponibilidad al siguiente día de mercado abierto y se registraron fechas originales y efectivas, motivos de rechazo y correspondencia de las listas previas. La primera MAG (41808934, 17a19681fe92acdc75bf224c52e21dab) se detuvo en la primera revalidación por no guardar en una variable el ancho de la segunda barra. La corrección conserva la fórmula y añade test_recheck. Los fallos no aportan rentabilidades.
