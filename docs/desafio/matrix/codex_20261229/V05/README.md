# Matrix V5
[Informe](resultado/INFORME.md) y [protocolo](PROTOCOLO.md). Paquete local de investigación retrospectiva para el titular de los datos QC. Mantener los extractos de órdenes y cotizaciones en el entorno de investigación. No se incluyen conectores ni credenciales.

Desde la carpeta descomprimida, en Python 3.11 o posterior con NumPy, pandas y pytest, sin -O, verificar primero la integridad y después regenerar los informes cuantitativos desde las evidencias guardadas.

    python -B verificar.py
    python -B -m pytest -q -p no:cacheprovider test_v5.py
    python -B evaluar.py
    python -B audit.py

Una repetición nueva en QC requiere los permisos de datos. Usar CTRL.py, RV.py e HIST.py en proyectos independientes como main.py con los módulos mf_signals_*.py. Cada recibo .id.json vincula los hashes de fuentes y protocolo con el ID de QC. Los .datos contienen trazas derivadas con huella de integridad corta verificada contra el runtime, los .orders.json son simulaciones. dirH y dir60 son diferencias en la dirección de la posición multiplicadas por 100, no el P&L de 100 acciones. El campo terminal es la diferencia con signo a strike por 100. En exceso.csv la parte H3 se refiere al resultado de V4 de las entradas incluidas en cada segmento. Los filtros no se usan para modificar el valor de las posiciones excluidas en el diagnóstico comparado.
