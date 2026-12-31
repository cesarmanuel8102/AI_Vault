
## Verificación en el tramo antiguo

Entre 2019 y 2021 hubo una observación sin etiqueta completa del subyacente, también ausente en V13. En seis de las 21 ventanas de V13-A falló la compra bajo las condiciones fijadas. El resultado reproduce las 15 operaciones originales. En B y BD el peor quebranto fue cero porque solo se ejecutó una ganadora de 29 USD. De los 14 pronósticos comunes solo dos acabaron positivos. Predecir siempre pérdida habría acertado el 85,71%. El 78,57% de B+C no supera esa regla trivial. La muestra impide extrapolar.

D sobre la referencia mejora seis de ocho extensiones y aporta 985 USD. Termina en +87 USD con costes base y −223,50 con costes dobles. Esperar incondicionalmente hasta +75 obtiene +322 USD en el mismo tramo. En 2022–2026, D sobre la referencia mejora cuatro de 27 y empeora 23. Sobre ABC mejora dos de tres en el tramo antiguo y tres de 17 en el reciente. Las diferencias entre periodos desaconsejan elegir retrospectivamente el que favorezca una hipótesis.

## Dictamen y siguiente prueba

[Revisión adversarial completa](../FALLO.md). No hay señal suficiente para ajustar el tamaño ni para sustituir V13-A. La propia referencia pierde en el periodo antiguo. El único contraste propuesto para datos inéditos es separar la mejora del precio de compra de la eliminación de oportunidades. Sobre el mismo contrato y las mismas ventanas, evaluar compra inmediata, espera decidida con información contemporánea y abstención. Cerrar siempre a t+60. Congelar reglas antes del periodo nuevo. Medir el beneficio por ventana incluyendo las abstenciones, la fricción doble y el efecto de retirar la mejor jornada. Es una propuesta pendiente.

## Trazabilidad

Los controles de V13-A se conciliaron operación por operación en ambos tramos. El código Python verificó los archivos y los totales del algoritmo. Una segunda implementación en JavaScript reconstruyó los 16 saldos por tramo desde los registros, incluyendo comisiones, estrés y drawdown. No hubo cierres demorados en las carteras comparadas. Ocho pruebas locales superadas. [Guía de reproducción](../README.md) y [gráfico interactivo](NVDA_V14.html). Las dos ventanas ya habían sido exploradas. El ajuste usa solo trimestres anteriores y no equivale a validación prospectiva independiente.

