## A

**A.** Sin contaminación futura aparente. Los residuos emplean pronósticos históricos realmente emitidos, separados con y sin B, ocho trimestres anteriores y cierres exactos a +60. Comisiones y estrés son coherentes.

**Objeción material condicional.** `mf_signals_v9.py:110` comparte inventario entre todas las políticas y ejemplos de entrenamiento. Una salida retrasada hasta la entrada siguiente abortaría toda la simulación, incluso para brazos libres. Además, el saldo se comprueba al cierre mediante `assert`, no antes de entrar.

**Limitación.** La calibración excluye salidas demoradas, potencialmente más adversas. Exigiría cuantificar su incidencia y conciliar ambas referencias.

## B

**B sin anticipación aparente.** Respeta los ocho trimestres previos, mínimo 100 ejemplos, bid conjunto en dólares, mezcla 50:50 y comisiones completas. Las salidas tardías no entrenan.

**Objeción material de ejecución.** `mf_signals_v9.py:108–110` comparte inventario simulado entre todas las políticas y ejemplos de entrenamiento. Si una salida se retrasa hasta la siguiente entrada, aborta incluso para brazos que permanecieron en efectivo. Además, verifica saldo individual al cierre mediante aserción, en lugar de bloquear la compra al entrar.

**Limitación.** El B puro reutiliza EV original sin cobertura. Separar esas observaciones al medir su precisión específica.

## C

**C correctamente implementada.** `mf_signals_v9.py:22–47,61–63` calcula residuos históricos específicos de cada combinación previa, contracción y cobertura conforme al protocolo. Excluye el trimestre presente y los cierres retrasados del entrenamiento. No detecto contaminación futura.

**Objeción material potencial.** `Ledger.enter` utiliza inventario global y lanza una excepción si una salida retrasada alcanza la siguiente entrada, incluso para oportunidades exclusivamente formativas. El saldo individual también se comprueba al cierre mediante `assert`, en lugar de validar disponibilidad al entrar. Ambos riesgos pueden abortar la simulación, aunque no generan beneficios ficticios si finaliza correctamente.

## D

**D sin fallo material aparente.** `mf_signals_v9.py:24–47,64–68` utiliza exclusivamente ocho trimestres anteriores, percentiles por horario y residuos históricos de cada combinación previa. Respeta las 50 observaciones por celda y evita duplicar correcciones de A/C. No detecto anticipación.

**Riesgo contable.** `Ledger.enter()` mantiene inventario compartido incluso para oportunidades exclusivamente formativas. Una salida pendiente al siguiente ingreso abortaría la simulación. Además, el saldo individual se comprueba al cerrar mediante `assert`, en lugar de vetar la entrada insuficiente. Exigir conciliación de saldos y ausencia de solapamientos antes de validar.

## Criterio de auditoría

La simulación compartida se admite solo si se confirma que no hubo solapamiento, toda operación se puede financiar a la entrada y todo inventario tiene cierre. La comparación de B directo tiene una fila de cobertura activa separada. Las trayectorias se vuelven a calcular desde los importes de entrada y salida, con conciliación por identificador, contrato y fecha contra V8.
