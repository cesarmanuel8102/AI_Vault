# Matrix y ejecución de opciones 0DTE
Abrir resultado/INFORME.md y PROTOCOLO.md. Cada fila de resultado/corridas.csv corresponde a un backtest de LEAN en QuantConnect. AUD es un control retrospectivo con selección conocida, excluido del ranking. Los datos fuente del proveedor siguen en QC.

## Reproducción sin acceso al broker ni al modelo
Descomprimir en una carpeta aparte. Desde su raíz, con Python 3.11.9, pandas 3.0.2, numpy 2.4.3 y pytest, sin usar -O, ejecutar en orden

    python -B -X utf8 verificar.py
    python -B -X utf8 -m pytest -q -p no:cacheprovider
    python -B -X utf8 evaluar.py
    python -B -X utf8 informe.py

Las pruebas comprueban condiciones de frontera. El análisis usa las órdenes, trazas y estadísticas exportadas. Regenera los CSV y el informe. El manifiesto identifica los archivos entregados byte a byte. Con otros sistemas o versiones de Python pueden cambiar saltos de línea o redondeos. Los cálculos de dinero se expresan en dólares de la cuenta simulada, precios por acción y multiplicador 100. Los minutos de eventos y cotizaciones se cuentan desde la medianoche ET. En puntas.csv y ventanas.csv el ancho se expresa en centavos. En filtro.csv se anotan los precios en dólares. El índice i apunta al panel anterior incluido en ref. P identifica fechas principales y S fechas añadidas por el screener. No se suman saldos de estrategias alternativas.

## Réplica en la nube
Cada algoritmo usa su propio proyecto Python LEAN. En main.py va el contenido de AUD.py, LIQ.py, LIM.py, BOTH.py o ref/SCAN.py según corresponda. Copiar los cinco módulos mf_signals_*.py al mismo proyecto. Requiere acceso a los datos históricos de QC de acciones y opciones estadounidenses. Los archivos id.json contienen identificadores y hashes. Las trazas MLQ se extraen de los logs sin prefijo de plataforma. Los programas prep.py, liquidez.py y limites.py documentan la generación de las variantes. El ZIP excluye utilidades de conexión y credenciales. El código de auditoría presupone que los datos de referencia de SCAN ya existen.

