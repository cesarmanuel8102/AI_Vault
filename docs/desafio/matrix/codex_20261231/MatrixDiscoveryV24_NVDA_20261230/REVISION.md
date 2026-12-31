**Sin fallo invalidante evidente.** Barrera calculada con pasado, etiquetas completas a +60, selección trimestral previa y separación del diagnóstico con verdad futura correctas.

**Limitaciones.** «Sostenido» solo verifica el cierre, aunque existan múltiples reversiones intermedias. El tiempo al primer cruce no mide duración efectiva y asignar cero al rango significa ausencia de evento. Magnitud y tiempo se resumen mediante medianas retrospectivas por clase, sin pronóstico independiente ni evaluación de sus errores. La clasificación no acredita capacidad de anticipar ambos.

**Fallo material de inferencia.** `pathsummary.py` remuestrea diferencias Brier divididas por el número original de ventanas, sin recalcular el denominador de cada réplica mensual. Puede distorsionar las bandas simultáneas con meses desiguales.

**Limitación.** `info()` duplica los retornos NVDA de cinco y quince minutos mediante `vec` y `u[:5]`, sobreponderándolos dentro del bloque. Las ablaciones miden asociación predictiva, sin demostrar liderazgo causal.

No detecté anticipación directa ni contaminación de las decisiones por la clase futura.

**Sin fuga temporal ni fallo invalidante en la selección mínima.** Usa predicciones anteriores, seis meses mínimos y desempate por complejidad.

**Limitación inferencial material.** `mf_signals_pathsummary.py:41` remuestrea sumas mensuales de diferencias Brier divididas por el número original de observaciones. Al variar el tamaño mensual, debería recalcular el denominador en cada réplica para contrastar medias. Las bandas económicas sí corresponden a sumas. La multiplicidad se controla por familia y tramo, sin corrección conjunta entre poblaciones ni versiones anteriores.

**Sin fallo invalidante evidente.** Especialistas, pagos históricos, costes y estrés respetan el protocolo. No detecto anticipación.

**Límites.** `info()` duplica los retornos NVDA de 5 y 15 minutos, sobreponderándolos dentro del grupo. `pathsummary` descompone cobertura únicamente frente a espera5, impidiendo atribuir directamente la ventaja del especialista frente al global. Además, el remuestreo del Brier mantiene fijo el denominador pese a variar las observaciones mensuales, distorsionando potencialmente la incertidumbre.
