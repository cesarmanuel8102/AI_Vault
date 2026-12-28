# Selección dinámica y aprendizaje de las rechazadas
Paquete de trabajo local. Abrir resultado/INFORME.md y PROTOCOLO.md. Los archivos de órdenes son simulaciones LEAN para uso privado. No se necesitan credenciales para reproducir la contabilidad local. Las corridas nuevas de QC requieren acceso a sus datos.

Reproducir en la carpeta descomprimida con Python 3.11, pandas 3.0.2, NumPy 2.4.3 y pytest. Primero verificar el manifiesto de la entrega. Después regenerar las tablas.

```
python -B -X utf8 verificar_paquete.py
python -B -X utf8 -m pytest -q -p no:cacheprovider
python -B -X utf8 evaluar.py
python -B -X utf8 informar.py
```

BASE.py y MEM.py son selectores. SUB.py, ATM.py, ITM.py, SEM.py, DEB.py y CRE.py ejecutan cada instrumento independientemente como control. El algoritmo común cambia solo la constante ARM. El registro de cada backtest conserva en el archivo dec.json una fila por señal con selección, entrada, instrumentos con resultado y neto contrafactual. Los valores del estudio original de V3 están en referencia. Los resultados de esos controles no se suman entre sí y las alternativas rechazadas no entran en la rentabilidad de los selectores.
