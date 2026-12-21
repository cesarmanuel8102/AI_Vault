# Acciones de gran capitalización, control de 2026

La [cuenta de referencia en QC](https://www.quantconnect.com/project/41385219/340703350e7a768005a9e7aa28b9b01d) partió de 100.000 USD en enero y terminó el 18 de diciembre con 1.065,98 USD. Pudo comprar cualquier acción del universo diario que cumpliera las reglas de Yoel y contara con opción 0DTE. Cerró 143 operaciones, de las que 29 fueron ganadoras. Las 142 operaciones fuera del primer puesto sumaron −99.077,52 USD. Entre ellas hubo 28 ganadoras y 114 perdedoras.

La operación que ambas carteras compartieron fue AAOI. La cuenta amplia compró un contrato y ganó 143,50 USD. La [cuenta limitada al favorito](https://www.quantconnect.com/project/41383632/433c5b4abb6d9228d3527a1427d0a23b) compró 15 contratos y ganó 2.163 USD. Sus saldos y la comisión mínima por orden explican por qué difieren los resultados. Una entrada ofrece poca información sobre la repetibilidad del ranking.

## Costes

Con las mismas cantidades y horas de la simulación, valorar al punto medio da +1.127,50 USD teóricos. El coste de cruzar las horquillas es 94.430,50 USD, la diferencia adicional entre los lados cotizados y los fills es 3.736,92 USD y las comisiones suman 1.894,10 USD. El neto resulta en −98.934,02 USD. Los importes incluyen las liquidaciones de acciones. La valoración al punto medio es una referencia de atribución y supone las mismas decisiones de salida.

La mediana de (ask − bid) / ask al enviar la compra fue 38,24 %. En 127 de las 143 entradas superó el 10 %. El filtro `friction_within_target` estima un coste fijo de 0,033 USD por unidad de prima. La selección de contrato prioriza la proximidad a delta 0,70 y usa la horquilla para desempatar. El límite de cantidad comprueba profundidad en ambos lados. Ninguno establece una horquilla máxima relativa al objetivo. Esta combinación permitió comprar opciones caras de liquidar.

## Vencimientos

Se conciliaron 335 órdenes. En TGT, ALNY y DXCM quedaron contratos que se ejercieron y generaron acciones. QC liquidó parte de TGT y ALNY por margen. WDC venció sin entrega. La peor operación fue TGT el 9 de enero, con una pérdida de 7.114,13 USD. El control terminó sin posiciones. Una cartera 0DTE puede arrastrar exposición al subyacente tras el vencimiento.

Para reproducir las cuentas desde las tablas publicadas, ejecutar `python verificar_publicacion.py`. [Órdenes y eventos de ejecución](fills_qc.csv) · [Operaciones](operaciones.csv) · [Comparativo](RESULTADOS_NATIVOS.md).
