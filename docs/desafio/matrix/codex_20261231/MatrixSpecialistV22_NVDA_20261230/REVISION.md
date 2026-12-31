# Observaciones sobre la implementación

**Fallo invalidante:** ninguno detectado en selección. Conserva sentido y vencimiento, filtra liquidez y presupuesto al origen, congela la elección antes de ejecutar y respeta efectivo sin sustitución.

**Limitación material:** delta y gamma se calculan al origen, no al precio efectivo de entrada. El techo de 1.000 USD tampoco iguala exposición. Además, `mf_signals_eval.py` separa cobertura únicamente frente al control +6, insuficiente para atribuir diferencias entre R y A exclusivamente a selección de contrato.

**Sin fallo invalidante detectado en E.** La elección se congela al origen, el entrenamiento usa trimestres anteriores y `trade` asigna efectivo cero ante compra inválida, sin sustitución. Se mantienen las señales sin ejecución.

**Limitación material.** `mf_signals_eval.py` calcula `matched` y `coverage` exclusivamente frente al control original +6. En combinaciones con cambio de contrato o salida, mezcla efectos. Para atribuir ventaja a E, comparar cada política con su equivalente sin E, separando disponibilidad y ahorro entre compras ejecutables.

**Sin fallo invalidante detectado en S.** El retroceso se calcula sobre el contrato elegido, con datos disponibles, venta posterior y diferencial correctamente orientado frente a +60.

**Limitación material.** `mf_signals_eval.py:35–43` calcula cola, ahorro y sacrificio contra el contrato original +6. En combinaciones mezcla efectos de contrato, entrada y salida. Para aislar S debe comparar cada brazo con su equivalente sin S, manteniendo contrato y compra, también bajo estrés.

**Fallo de atribución.** `mf_signals_eval.py` separa cobertura y rendimiento emparejado únicamente frente a +6. El contraste principal R frente a A puede confundir mejores decisiones con distinta ejecutabilidad. Invalida atribuir la mejora exclusivamente al régimen.

**Limitación.** `weights()` informa pendientes por régimen evaluadas en el contexto fijo medio. Omite las contribuciones específicas de las interacciones por contrato al interpretar esos pesos. No detecto fuga temporal ni errores en la ponderación por ventana.
