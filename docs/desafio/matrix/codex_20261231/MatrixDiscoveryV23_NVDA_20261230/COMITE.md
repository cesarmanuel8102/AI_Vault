## Oráculo ex post y nulo por aleatorización del signo de cambios de valoración descontando costes

**Objeción.** El oráculo favorece contratos de mayor dispersión y ventanas con más alternativas. Aleatorizar signos independientemente destruye dependencia entre strikes, entradas y salidas, inflando artificialmente la oportunidad. El arrepentimiento incorpora además un máximo futuro común que puede dominar el aprendizaje.

**Control.** Aplicar un signo común por sesión a cambios de valoración antes de costes, preservando dependencias y efectivo. Comparar el máximo observado con su distribución nula. Entrenar E3 exclusivamente sobre errores temporales fuera de muestra. Exigir mejora económica pareada bajo estrés.

## Reconstrucción inversa y selección de política por mínimo arrepentimiento histórico

**Objeción.** El arrepentimiento comparte un máximo retrospectivo entre acciones. Restar el arrepentimiento del efectivo al de cada acción devuelve exactamente su neto con signo invertido. Con idéntico diseño y soporte, ridge puede reproducir V22 sin aprendizaje adicional.

**Control.** Comparar contra ridge directo por acción, mismas ventanas y ponderación. Congelar alternativas al origen, contabilizar compra fallida como efectivo y conservarla en entrenamiento. E3 debe aprender exclusivamente errores fuera de muestra anteriores. Rechazar sin mejora económica estresada y estabilidad temporal.

## Variables omitidas y aprendizaje de residuos previos

**Objeción.** Restar el arrepentimiento de cada acción al del efectivo reproduce exactamente su neto. Con idénticas muestras y ridge, E2 puede equivaler a predecir dólares directamente. E3 podría aprender ruido o información posterior al origen.

**Control.** Incluir ridge directo como referencia algebraica. Entrenar E3 exclusivamente con residuos generados fuera de muestra temporal y variables conocidas al origen. Comparar E3 contra E2 por ventana, incluyendo efectivo, estrés, peor 5 % de diferenciales y resultado sin mejor jornada.

## Generalización temporal e inferencia económica

**Objeción.** El arrepentimiento comparte un máximo retrospectivo entre acciones. Predecirlo directamente puede penalizar ventanas volátiles sin mejorar la elección. El azar uniforme tampoco representa acciones intercambiables. Los tres tramos ya explorados permiten comprobar estabilidad, nunca validación prospectiva.

**Control.** Restar el arrepentimiento del efectivo para recuperar ventajas monetarias. Entrenar E3 exclusivamente con errores de predicciones trimestrales anteriores fuera de muestra. Exigir mejora incremental sobre E2 y controles, con cobertura descompuesta, costes estresados, intervalos simultáneos mensuales y resistencia sin mejor jornada.

## Juez

**Autorizar V23 como diagnóstico retrospectivo.** E1 exclusivamente descriptivo, con signo común por sesión y costes intactos. E2 equivale a maximizar neto local esperado. Exigir 30 vecinos comparables y control ridge directo. E3 corregirá únicamente residuos históricos fuera de muestra. E4 congelará memoria antes del último año, comparándola con aprendizaje rodante.

Empates o soporte insuficiente implican efectivo. Conservar compras fallidas.

**Rechazo.** Exigir mejora incremental estresada frente a controles, intervalos simultáneos mensuales al 95 %, resistencia sin mejor jornada, drawdown no agravado y estabilidad entre tramos.
