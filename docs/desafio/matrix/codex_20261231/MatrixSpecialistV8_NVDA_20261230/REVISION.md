## A
**Fallo bloqueante.** `V8.py:64` usa `J.BANDS`, pero `mf_signals_v8.py` no define ni exporta `BANDS`. La primera construcción de cadena provocaría `AttributeError`. Corregir mediante `BANDS=J.BANDS` dentro del módulo auxiliar, donde J representa V7.

**Factor A.** Sin anticipación aparente. Respeta 50 vecinos, horario, ocho trimestres previos, desempate cronológico, residuos originales y renormalización.

**Limitación.** Los rangos utilizan 16 cierres por intervalo, compartiendo el extremo central. Es coherente con quince minutos transcurridos, pero introduce dependencia entre ambos rangos. El volumen firmado sigue siendo una aproximación al desequilibrio.

## B
**Sin fallo material de anticipación.** B utiliza residuos de pronósticos históricos emitidos desde 2022, ocho trimestres anteriores, mínimo 100 casos y etiquetas conocidas a t+60. La regresión, orientación y normalización coinciden con el protocolo.

**Riesgo relevante.** `mf_signals_v8.py:54–56,110` permite que la corrección transforme una call en put o strangle. Es conforme al protocolo, pero excede mi propuesta original de veto. El efecto económico mezcla agotamiento y reasignación direccional.

**Limitación.** El contador de cobertura incluye casos sin corrección efectiva por falta de soporte probabilístico.

## C
**Sin fallo material evidente.** `mf_signals_v8.py:97–121` implementa C según protocolo: mediana estrictamente superior al straddle ATM al ask, escalado a 60 minutos. El control C_media compara esperanza frente al medio. Ambos se evalúan antes del veto original, sin anticipación aparente.

**Limitación de auditoría.** No se exportan el umbral ask ni la magnitud media por origen, dificultando verificar independientemente las exclusiones.

**Riesgo económico.** C endurece un filtro existente y puede seleccionar menor horquilla mientras el EV ya descuenta fricciones. Separar mejora por liquidez de capacidad predictiva residual.

## D
**Desviación potencial.** `mf_signals_v8.py:72–80` omite el saldo disponible al seleccionar en t. Solo lo comprueba en t+1 (línea 147). Si baja de 1.000 USD, podría rechazar una elección cuando existía otra admisible. Verificar saldo mínimo antes de invalidar resultados.

**Correcto.** D maximiza EV neto en dólares, conserva estructura y signo, revalida el límite relativo de prima y aplica los controles ratio y pareado. Sin anticipación aparente.

**Limitación.** D_pareado controla delta únicamente al decidir. Gamma, vega y exposición efectiva pueden divergir al ejecutar. La IV extrapolada entre vencimientos sigue sin validación.

## Cambios de implementación

V8 se interrumpió al construir la primera cadena en el entrenamiento. V8R toma la referencia a BANDS de V7 directamente, con los mismos módulos y el mismo protocolo. Se agregaron pruebas de enlaces y de cadena y se exportaron el ask escalado y la media para auditar la elegibilidad en las señales candidatas. Para D se comprueba el mínimo de caja durante el período. En B las cifras de cobertura indican disponibilidad de modelo y variables, aunque la corrección sea nula. El ajuste B puede cambiar el lado cuando se cruza el umbral. Cada comparación informa los cambios de tipo en operaciones comunes.
