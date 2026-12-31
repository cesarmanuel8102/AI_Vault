## A
**Fallo bloqueante.** `V5.py:157` referencia `W.LEX`, atributo inexistente en `mf_signals_v5.py`. El primer titular válido provocaría `AttributeError`, impidiendo completar la simulación.

**A.** No detecté anticipación en la valoración. El EV utiliza cotizaciones de t, descuenta costes completos y se ejecuta en t+1 con revalidación. Las etiquetas futuras se incorporan posteriormente al entrenamiento.

**Limitación.** El EV positivo puede desaparecer entre decisión y ejecución. La IV constante y las colas truncadas limitan su interpretación económica.

## B
**Fallo bloqueante.** `V5.py:157` utiliza `W.LEX`, inexistente en `mf_signals_v5.py`. El primer titular válido provocará `AttributeError` y abortará la simulación.

**B temporal.** No detecté anticipación. La IV se normaliza correctamente, conserva strike y vencimiento, y entrena exclusivamente con ocho trimestres anteriores. El control unitario está implementado.

**Limitación.** Exigir cotizaciones válidas de ambas patas a t+60 puede excluir movimientos extremos y sesgar el MAE de IV. El MAE económico incluye operaciones con ratio unitario por falta de cobertura, diluyendo el efecto predictivo.

## C
**Fallo potencial.** `mf_signals_v5.py:76–79` dimensiona acciones con USD 1.000 sin consultar el saldo disponible de cada cartera. Si baja de ese importe, puede seleccionar una posición inadmisible y rechazarla posteriormente, omitiendo alternativas elegibles. Verificar incidencia antes de interpretar C.

**Anticipación.** No detecto fuga futura. Selección en t, revalidación en t+1 y liquidación inversa desde t+60 son coherentes.

**Limitación.** La valoración independiente de las patas puede generar valores teóricos de verticales fuera de sus límites económicos. Las cotizaciones simultáneas tampoco garantizan ejecución conjunta.

## D
**Sin fallo material aparente en D.** `V5.py:40–45` restringe los retornos empíricos a ocho trimestres anteriores y al mismo horario, sin truncamiento. `mf_signals_v5.py:57–65` aplica correctamente el doble coste, y `:100–102` exige además EV vigente positivo. La ejecución revalida ambas patas en t+1 sin anticipar la salida.

**Limitaciones.** La distribución histórica mezcla regímenes, la IV constante puede sobrevalorar rescates y la simultaneidad de barras minutales no garantiza ejecución conjunta real. Revisión estática, sin conciliación empírica.

## Correcciones anteriores a la medición
Se retiró el acceso a LEX de V4 conservando los dos conteos de V2 y se probó la llegada y deduplicación de titulares. Valor de liquidación teórico del vertical limitado entre cero y el ancho de strikes en cada escenario. Se registra el saldo mínimo antes de considerar la posible insuficiencia de capital para el límite de 1.000 USD. Sin cambiar señales tras la medición.
