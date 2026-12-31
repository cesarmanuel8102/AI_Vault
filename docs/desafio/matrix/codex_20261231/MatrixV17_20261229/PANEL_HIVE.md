## Riesgo

**Dictamen H4 — Riesgo y ejecución**

Salvaría de HIVE la reserva agregada de riesgo, los límites por estrategia, el bloqueo por drawdown y la telemetría de órdenes inválidas. Transferiría su arquitectura a Matrix, recalculando la exposición por prima máxima y costes del 0DTE.

Rechazaría importar automáticamente el umbral del 6 % o los filtros BPE de 5–21 DTE. Los cuatro cierres GLD posteriores al redeploy suman −253,60 USD netos, conciliando el runtime. Los 19 acumulados arrojan −1.780,91 USD. Ninguna cifra acredita eficacia protectora.

El código inicializa el máximo patrimonial con el saldo corriente. Exigiría verificar su persistencia entre redeploys, reconciliar posiciones y órdenes pendientes, probar ejecuciones parciales y cancelaciones OCO, y garantizar salidas durante el bloqueo.

Mantendría Matrix en simulación. La doble validación dentro del mismo minuto no demuestra ejecución causal. Exigiría el contraste de latencia de las 10:33 y registrar salidas demoradas.

## Fiscal

**Dictamen fiscal: bloquear la migración.** Salvaría de HIVE el presupuesto compartido de riesgo, el freno por drawdown y la telemetría, sujetos a verificar su integración con Matrix.

Los 19 cierres acumulan −1.780,91 USD netos. GLD explica −1.055,47 USD (59,3 %). Los cuatro cierres posteriores al redespliegue suman −253,60 USD, coincidentes con el runtime. Sin el peor, quedarían +250,63 USD. Cuatro observaciones de un único activo son insuficientes para atribuir eficacia al despliegue.

Matrix reutiliza 60 meses históricos y universos solapados. Exigiría cumplir íntegramente el protocolo V17, confirmar en fechas inéditas y demostrar que la ventaja sobre cancelar sobrevive al retraso de ejecución.

Impedirían migrar además una conciliación incompleta de órdenes y posiciones, o carecer de evidencia de que Matrix reserva riesgo compartido y conserva los límites tras reinicios. Los extractos parciales no permiten certificarlo.

## Defensa

**Salvaría la alineación direccional de HIVE como hipótesis para Matrix.** En `revisado_p62_core.py`, líneas 450–453, las entradas combinan dirección del gap, impulso intradía y tendencia. Una caída de tres minutos contraria a una tendencia alcista podría ser una pausa comprable. Si coincide con debilidad desde la apertura y tendencia bajista, la put tendría mayor fundamento.

**Rechazaría trasladar la estrategia completa.** Los 19 cierres acumulan −1.780,91 USD. Los cuatro GLD posteriores al redeploy tampoco acreditan ventaja intradía en opciones 0DTE. Los extractos no permiten atribuir resultados a esa señal.

**Control para Matrix.** Mantener intacto V17 y registrar en sombra la alineación disponible a las 10:31. Comparar Invertir, Esperar y Cancelar dentro de cada régimen, controlando activo y periodo. Exigir mejora incremental tras costes y estrés en fechas inéditas. Sin suficientes casos comparables, declarar evidencia insuficiente.

## Arquitectura

**Dictamen: aislar Matrix y conservar HIVE como referencia.** Rechazo reemplazarlo ahora. Los cuatro cierres GLD posteriores al redespliegue suman −253,60 USD con comisiones, coherentes con el runtime. Los −1.780,91 acumulados mezclan etapas y no identifican el rendimiento de la arquitectura vigente.

Salvaría el gobernador de riesgo, los límites por estrategia y la atribución de órdenes de HIVE. Rechazo insertar Matrix directamente: comparte cartera, eventos y parada global por drawdown del 6 %. Además, BPE selecciona vencimientos de 5–21 días, incompatibles con reutilizar ese filtro para 0DTE.

**Contraste sin otro nodo:** reproducir Matrix localmente sobre datos históricos disponibles, con libros virtuales independientes y reglas V17 congeladas. Comparar HIVE, Matrix y combinación simulada en fechas comunes, igual capital, costes, estrés y límites agregados. Exigir confirmación prospectiva antes de plantear la integración.
