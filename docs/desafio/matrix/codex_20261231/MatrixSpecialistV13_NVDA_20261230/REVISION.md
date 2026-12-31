# Revisión V13 antes de la medición

**A conforme.** `mf_signals_v13.py:101` recupera exactamente el veto anclado ABCD de V12. La decisión queda congelada en t y el resultado utiliza exclusivamente la salida de referencia +60. ANT modifica únicamente fechas, arranque y nombre de clase. No detecté fuga temporal ni doble contabilización.

**Riesgo material condicional.** `complete13()` exige disponer del cierre al llegar a +75, aunque el protocolo permite una punta posterior. Además, la dependencia heredada de V12 exige completar horizontes contrafactuales. Ambas circunstancias pueden abortar la corrida.

**Sesgo.** A conserva entrenamiento condicionado a tres salidas puntuales. ANT mide transferencia retrospectiva, sin constituir validación prospectiva.

**B conforme.** `mf_signals_v13.py:18–36,52–57` implementa logística ponderada por neto absoluto, pesos normalizados, intercepto libre y mínimo 100 etiquetas puntuales. El veto utiliza estrictamente puntuación inferior a 0,50. No detecté fuga temporal en V13 ni ANT.

**Riesgo material.** `complete13()` exige disponer del cierre ordinario al minuto +75. Si la primera punta válida aparece después, abortará pese a que el protocolo permite esperar hasta cierre. También hereda exigencias contrafactuales de V12.

**Sesgo.** Pocas ganancias extraordinarias pueden dominar el entrenamiento ponderado. La puntuación monetaria no representa probabilidad calibrada. ANT tampoco constituye validación prospectiva.

**C conforme al protocolo.** Ambos periodos entrenan independientemente con ocho trimestres anteriores. La etiqueta compara correctamente neto y desembolso en centavos, incluyendo comisiones. Cobertura, penalización, frecuencia por estructura y rescate son correctos. No detecto fuga temporal.

**Fallo material potencial.** `mf_signals_v13.py:136–155` exige disponer del cierre al completar el diagnóstico en +75. Si la primera venta válida llega después, aborta pese a estar permitida.

**Sesgo de atribución.** `decide` conserva la entrada cuando falta cualquier factor combinado. C podría aparentar rescates simplemente por falta de cobertura. Separar esos casos de los rescates probabilísticos efectivos.

**Sin fuga temporal aparente en D.** V13 y ANT separan periodos y reajustan únicamente con trimestres anteriores. Los 30 vecinos, desempate cronológico, etiqueta frente a la mediana y veto con menos de 15 votos respetan el protocolo.

**Fallo material condicionado.** `mf_signals_v13.py:136–155` exige disponer del cierre económico al completar la parrilla en +75. Si la primera salida válida de +60 llega después, abortaría pese a estar permitida.

**Sesgo de selección.** Exigir las 16 alternativas completas favorece contratos persistentemente líquidos. Además, D requiere cobertura informativa de B por construcción. Exigir desglose de cobertura antes de atribuir capacidad predictiva.

## Resolución

Se corrigió la espera de una punta posterior a +75 antes del primer backtest. La rejilla de diagnóstico permanece limitada a +75. El primer intento de carga fue rechazado por la biblioteca de compresión del resultado. Se adoptó texto plano, con el mismo protocolo y sin crear otra prueba. Revisar V13.preflight.log solo localmente.
