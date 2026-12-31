## A
**Fallo material de comparación.** `mf_signals_v6.py:24` intercambia las frecuencias históricas de 12:15 y 14:15. Corregir con `2-2*x[:,2]-x[:,3]`. Invalida el contraste Brier frente a referencia horaria, aunque no altera las probabilidades logísticas ni las operaciones.

**Ejecución.** `V6.py:144` exige pronóstico incluso si faltan 100 muestras de entrenamiento, contradiciendo la abstención prevista.

**Unidades.** `co[3]` mide sensibilidad a cambios relativos de IV, no vega convencional. Puede cambiar el signo neto en verticales y alterar el veto A.

No detecté anticipación explícita.

## B
**Fallo potencialmente bloqueante.** `V6.py:32` utiliza `log` sin importación explícita. Si `AlgorithmImports` no lo exporta, abortará al procesar la segunda sesión.

**B.** No detecté anticipación ni errores de unidades. Delta, media gamma, theta y vega relativa incorporan correctamente multiplicador y horizonte. El contraste con revaloración completa comparte candidatos y costes.

**Limitación material.** `mf_signals_v6.py:190–192` compara probabilidades a 60 minutos contra pérdidas incluso de cierres retrasados. Además, la atribución comienza en t y la ejecución en t+1. El residuo mezcla error de aproximación y desplazamiento previo al fill.

## C
**Fallo material de comparación.** `mf_signals_v6.py:125–133,157–165` activa los controles equivalentes 19/20 cuando V5-B es elegible en t, sin exigir que su compra original se ejecute en t+1. Además, exige IV estimable para ambas verticales, restringiendo indebidamente el control mecánico. Los saldos se validan individualmente, pudiendo romper el emparejamiento.

**Ejecución.** Signos, multiplicador 100, pérdida máxima contractual, comisiones y liquidación inversa son correctos. No detecto anticipación.

**Limitación.** La ejecución conjunta es sintética. Corregir el control antes de atribuir ventaja económica específica a vender prima.

## D
**Riesgo de ejecución.** `V6.py:32` utiliza `log` sin importación explícita. Si `AlgorithmImports` no lo exporta, falla al procesar la segunda sesión. Usar `np.log`.

**Fallo de comparación.** `mf_signals_v6.py:24` invierte las franjas segunda y tercera al calcular la frecuencia histórica de expansión. Afecta al benchmark de A, no directamente a D.

**Limitación material de D.** El choque SMH superior al percentil 95 producirá aproximadamente 75 activaciones en ocho trimestres, insuficientes para las 100 exigidas. Esa interacción quedará inactiva.

No detecto anticipación ni incoherencia de unidades en D.
## Resolución previa a medir
Se corrigen las franjas, el logaritmo, la cobertura de A y el uso de vega absoluta para el signo, conservando la vega relativa al valorar. Controles mecánicos independientes de disponibilidad de IV, sincronizados con compra de V5-B y entre sí. Se excluyen de Brier de pérdida y atribución los cierres demorados y se declara residuo por latencia. Se informa de los trimestres con activación efectiva de cada indicador a través de alguna máscara. Se conserva el mínimo de 100 por máscara aunque limite el uso de shocks. El indicador textual no implica calendario real.
## Corrección de ejecución
La [corrida inicial](https://www.quantconnect.com/project/41908772/26378d1651484aa1fc432c440d67ba9f) insertó los controles mecánicos antes que la referencia y comprobaron incorrectamente la ausencia de su entrada. Quedaron cero pares de 69 cotizables en t. Se conserva en inicial. La prueba test_pair_original_insertion falló con ese código. En V6R se ordenan las carteras por índice para evaluar primero la referencia. Es el único cambio del motor. Se exige igualdad de los 19 brazos restantes y de todos los pronósticos antes de aceptar la corrección.
