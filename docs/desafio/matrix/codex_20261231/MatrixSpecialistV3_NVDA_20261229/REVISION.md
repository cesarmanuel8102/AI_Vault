## A
**Fallo material.** No detecto incumplimiento directo de A en `mf_signals_v3.py:42–75`. Exige IV válida por pata, revaloriza a 60 minutos y descuenta ask, dos comisiones y media horquilla. Sustituye correctamente el veto anterior. Riesgo condicional en `V3.py:160–164` si falta el evento del origen y persisten decisiones anteriores.

**Limitaciones.** IV constante, magnitud truncada a 400 pb e independencia signo-magnitud distorsionan las colas. La esperanza positiva al origen puede desaparecer al ejecutar un minuto después. Exigiría cuantificar ese deterioro.

## B
**Fallo material.** Ninguno en la lógica B. `mf_signals_v3.py:57,73–75` exige p<0,45 para puts, cancela calls y reserva strangles exclusivamente para indecisión. C puede admitir otro ticker elegible conforme al protocolo.

**Limitaciones.** No se registran explícitamente calls vetadas, efectivo resultante ni sustituciones atribuibles a B. Además, `stats():124` conserva el mejor día absoluto por cartera, insuficiente para excluir el mejor día **diferencial** de cada contraste. Esto impide verificar íntegramente el criterio de adopción con las salidas disponibles.

## C
**Fallo material de auditoría.** `mf_signals_v3.py:120–124` conserva el mejor día absoluto de cada cartera, pero no el mejor día diferencial frente al control. `V3.py:177–180` tampoco exporta resultados diarios. No puede verificarse el veto de concentración incremental de C.

**Implementación.** Prioridad NVDA, confianza, desempate alfabético, capital independiente por política, ausencia de sustitución tras fallo y réplicas individuales son correctos.

**Limitación.** La confianza absoluta entre especialistas puede estar desigualmente calibrada. Elegir la mayor no garantiza superioridad económica ni transferencia predictiva.

## D
**Fallo material de auditoría.** `mf_signals_v3.py:120–124` conserva máximos diarios individuales por cartera, pero no exporta diferencias diarias emparejadas. Resulta imposible verificar correctamente la mejora marginal de D excluyendo su mejor día diferencial.

**Implementación.** No detecto fallo directo en el umbral, esperanza positiva, strikes adyacentes ni ejecución indivisible.

**Limitaciones.** Cotizaciones del mismo minuto no garantizan simultaneidad ejecutable. La IV constante y la distribución truncada al 4 % condicionan la valoración del strangle.
