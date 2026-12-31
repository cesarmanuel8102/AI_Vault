# Revisión independiente de la implementación V10

## A

**A conforme.** No detecté anticipación ni desviación material. La revaloración por escenario concilia el EV original, incorpora costes completos y aplica el veto logarítmico sin redondear antes de ejecutar.

**Riesgos técnicos.** El inventario compartido heredado de V9 abortaría ante una salida pendiente cuando llegue otra entrada. `mf_signals_v10.py:109–110` reconstruye el cierre desde importes redondeados a centavos, posible diferencia subcentésima respecto al libro original.

Ninguno invalida por sí mismo una corrida completada y conciliada. Exigiría verificar ambos controles sin vetos.

## B

**B conforme al protocolo.** `mf_signals_v10.py:89–94` utiliza la predicción directa de V9 sin redondear, exige cobertura efectiva y veta únicamente valores negativos. Respeta los ocho trimestres anteriores y excluye cierres demorados del entrenamiento. No detecté anticipación.

**Riesgo material heredado.** El inventario compartido de V9 abortaría la simulación ante una entrada concurrente con una salida retrasada, incluso entre políticas independientes. La insuficiencia de saldo también provoca una aserción. Son riesgos de interrupción, sin evidencia de corrupción contable si la simulación finaliza correctamente.

## C

**Sin desviación material en C.** `mf_signals_v10.py:32–71` respeta el evento de pérdida ≥50 % incluyendo comisión, logística ridge, cobertura mínima, umbral ≥25 % y entrenamiento exclusivamente con ocho trimestres anteriores. Las salidas demoradas quedan excluidas del aprendizaje. No detecto anticipación ni errores de signo o unidades.

**Riesgo técnico heredado.** El inventario global de V9 abortaría la simulación ante una salida retrasada que solape otra entrada. No sesga una corrida completada correctamente. Verificar que el Brier posterior excluya observaciones sin cobertura y cierres demorados.

## D

**Sin desviación material aparente en D.** `mf_signals_v10.py:46–74` respeta los 30 vecinos por estructura, cinco descriptores, estandarización histórica, desempate cronológico y veto estrictamente negativo. Excluye cierres demorados del aprendizaje. No detecto anticipación.

**Riesgo contable menor.** Las líneas 109–110 reconstruyen el cierre desde importes redondeados, mientras V9 utiliza precisión interna. Exigir conciliación exacta de ambos controles y sus costes estresados. El inventario compartido abortaría ante solapamientos, evitando contabilizarlos silenciosamente. Sin ejecución, queda pendiente verificar esas condiciones.
