# Selección dinámica · exposición equivalente y familias

Abrir resultado/INFORME.md y PROTOCOLO.md. Material privado de investigación con órdenes simuladas. Para reproducir la auditoría desde la carpeta de trabajo con Python 3.11, pandas, NumPy y pytest, ejecutar en este orden.

    python -B -X utf8 verificar.py
    python -B -X utf8 -m pytest -q -p no:cacheprovider
    python -B -X utf8 evaluar.py
    python -B -X utf8 informe.py

Los archivos EQ.py, FAM.py y MIX.py son los algoritmos enviados a LEAN. La referencia conserva solo el subconjunto pertinente de la entrega anterior y su manifiesto original. No requiere credenciales para reconstruir los resultados locales. Los datos y acceso QC se requieren para lanzar nuevas simulaciones.
