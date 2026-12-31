# Revisión del programa V11R

**A conforme.** Calcula correctamente el PnL liquidable al bid en +5, +10 y +15, descontando ask efectivo y ambas comisiones. Exige tres pérdidas estrictamente crecientes en magnitud, decide en +15 y ejecuta desde +16. No detecté anticipación ni doble contabilización.

**Riesgo material condicional.** `mf_signals_v11.py:53,68` exige completar todos los horizontes contrafactuales. Una salida +90 sin cobertura abortaría incluso comparaciones independientes de A. `V11R.py:194` además permite retirar contratos desde las 15:55 con el ensayo todavía activo. Una corrida completa y conciliada mitigaría ambas objeciones.

**B conforme.** `mf_signals_v11.py:8–12,24–27` mide el desplazamiento desde t hasta +15, aplica correctamente los signos y la mitad de la mediana para strangles. Ejecuta desde +16, con prioridad sobre D. No detecté anticipación ni doble contabilización de costes.

**Riesgo material.** `Trial` exige completar todos los horizontes contrafactuales, incluso los descartados. Una cotización ausente hasta el cierre abortaría toda la simulación, aunque B hubiera liquidado correctamente. Además, `V11R.py:194` puede retirar suscripciones mientras sigue activo un contrafactual retrasado. Sin incidencia demostrada, no invalidaría resultados reconciliados.

**C correctamente implementada.** `mf_signals_v11.py:21–27,59–67` compara dos ventanas consecutivas de quince retornos, conserva la pareja ATM original y normaliza IV por tiempo restante. Exige ambas caídas estrictas en +15 y vende desde +16, sin anticipación. Comisiones y estrés son coherentes.

**Desviación operativa.** `V11R.py:194` retira contratos desde las 15:55 si V10 está cerrado, aunque V11 siga pendiente. Además, `watch` aborta al cierre ante cualquier horizonte incompleto, incluso contrafactual. Esto podría impedir la simulación, aunque no sesga una corrida completada correctamente.

**D correctamente implementada.** Exige 30 observaciones consecutivas, beneficio neto positivo y medianas crecientes hasta +59. Respeta prioridad de A/B/C y salida posterior. No detecto anticipación.

**Riesgo material condicionado.** `V11R.py:194–196` elimina suscripciones desde las 15:55 cuando V10 está cerrado, aunque V11 siga pendiente de una salida demorada. Además, `mf_signals_v11.py:53` aborta toda la simulación ante cualquier horizonte sin cotización, en lugar de bloquear únicamente la comparación afectada. Si la corrida completa y concilia todos los cierres, estos riesgos no invalidarían los resultados.
