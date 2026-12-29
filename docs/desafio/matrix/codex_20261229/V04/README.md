# Matrix V4
Leer resultado/INFORME.md. Paquete de auditoría local. Solo backtesting. Reproducción del análisis desde los resultados guardados con Python 3.11 o superior, numpy y pandas. Ejecutar desde la carpeta extraída. Sin red. No usar -O.

    python -B verificar.py
    python -B -X utf8 evaluar.py
    python -B -X utf8 audit.py
    python -B -X utf8 -m pytest -q test_v4.py

Para QC cada proyecto independiente usa como main.py el archivo de su brazo y los seis módulos mf_signals_*.py. Se requieren los permisos de datos pertinentes. Los hashes de código y protocolo están en los archivos .id.json. Las trazas .datos fueron contrastadas con la huella corta emitida por QC. El archivo .qc.json guarda los saldos y estadísticas. Los datos de órdenes son de simulaciones, para auditoría local. No incluye conexión, credenciales ni scripts de envío.
