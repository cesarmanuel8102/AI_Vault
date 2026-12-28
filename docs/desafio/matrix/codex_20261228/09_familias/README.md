# Matrix en 2024–2026

Abrir resultado/INFORME.md. El protocolo se escribió antes de medir. El archivo ref/anteriores.csv es una proyección de ticker, fecha y conteo de la cinta de Matrix V2 utilizada para identificar solapamiento conocido. Cada variante conserva los identificadores, órdenes simuladas, resumen y registros de decisión de QC. Uso local para auditoría.

Con Python 3.11, NumPy, pandas y pytest, en esta carpeta sin credenciales:

    python -B -X utf8 verificar.py
    python -B -X utf8 -m pytest -q -p no:cacheprovider
    python -B -X utf8 evaluar.py
    python -B -X utf8 costes.py
    python -B -X utf8 informe.py

Para reproducir en QC se necesita acceso a sus históricos. Usar VB.py como main.py para generar la referencia y los registros de clasificación. FAM.py, ZERO.py y SCAN.py son tres main.py independientes, cada uno requiere los cinco módulos mf_signals_*.py en el mismo proyecto. Las señales se calculan en VB a las 10:31 y se usan en los tres modelos para decidir en ese minuto, nunca para enviar una orden anterior. La suscripción previa a los contratos en las simulaciones condicionadas sirve para tener su cotización al decidir. Es una reproducción con cinta precomputada y requiere recálculo de las señales en tiempo de mercado para otro periodo.

El primer intento de guardar FAM en QC se rechazó antes de compilar por empaquetar datos comprimidos. Se sustituyó la representación por listas legibles por año, con cotejo de todas las filas y registro de hashes. No hubo un backtest anterior de FAM en esta extensión. Las 63 señales de 2022–23 coinciden en fecha, instrumento, lado, vencimiento y strike. En esos dos años se usan los topes históricos congelados de la entrega anterior y solo se entrena.

