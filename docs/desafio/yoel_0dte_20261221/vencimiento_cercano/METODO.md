# Yoel: vencimiento siguiente si falta 0DTE

Comparación simulada de enero de 2025 al 25 de octubre de 2026, USD 100.000 iniciales por cuenta. Los tres controles son los backtests originales de ETF, TOP50 y VOL10. Cada nueva cuenta partió de la instantánea de código del control correspondiente en QuantConnect y usó sus mismos parámetros.

La única línea de comportamiento modificada está en select_expiry. Para las señales con objetivo 0DTE, se usa la primera fecha listada igual o posterior al día de la señal, entre los contratos de la dirección correspondiente. Se preservan selección por delta absoluta 0,70, comprobación de bid y ask, TP del 10 %, control único al minuto 15 y cierre intradía. Un contrato ausente o una cotización inválida siguen siendo motivos válidos para descartar una entrada. Los vencimientos sin cotización no se resuelven saltando a otra fecha. El protocolo no incluye por ahora un filtro adicional de calidad de señal ni un límite artificial de días al vencimiento.

En comparacion.csv, fallback_neto es el P&L independiente de los contratos de vencimiento posterior, reconstruido con sus fills menos comisiones. diferencia es el cambio del patrimonio final de las dos cuentas, incluyendo cambios de tamaño en los 0DTE y posibles señales desplazadas. No se suman los universos, porque las diez acciones volátiles forman parte del de cincuenta. Cada subcarpeta conserva código, identificador, resultado de LEAN y operaciones individuales en CSV.

Desde esta carpeta, python conciliar.py y python desglose.py reconstruyen los resultados sin repetir backtests. El experimento midió un cambio en fechas ya examinadas. El resultado informa el comportamiento de esta estrategia congelada y su modelo de ejecución.
