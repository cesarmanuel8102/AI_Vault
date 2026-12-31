**H2 sin fuga temporal detectada.** Retardos j−10→j−5, respuesta NVDA j−5→j y control inverso correctamente implementados con barras reales sincronizadas.

**Limitación material:** `mf_signals_esummary.py:27–33` excluye el control inverso 18 del MAE común y compara económicamente 2 contra 18 incluyendo posibles repliegues al núcleo. La diferencia puede reflejar cobertura desigual. Exigir comparación adicional sobre ventanas donde ambos modelos dispongan de datos y entrenamiento completos antes de atribuir liderazgo temporal.

**Sin fuga temporal detectada en H4.** `roll()` incorpora exclusivamente sesiones anteriores y `volume()` utiliza barras hasta la decisión.

**Limitación material.** `entry.py:59,82` incorpora NaN cuando falta el intervalo histórico y exige veinte observaciones finitas. Una sesión abreviada inutiliza H4 de las 14:15 durante las veinte sesiones siguientes. El repliegue respeta el protocolo, pero genera cobertura estacional selectiva. Verificar los ocho marginales sobre ventanas con H4 efectivamente disponible, separando decisiones heredadas.

**Riesgo de ejecución.** `mf_signals_entry.py:73–74` accede directamente a `legs27[j]` y `legs27[j−1]`. Si falta un minuto completo, puede producir `KeyError` antes de aplicar el repliegue previsto. Usar `.get(...,{})`.

**H1 sin anticipación evidente.** Los tamaños y cuerpos de vela corresponden al instante decisorio. La presión sigue siendo aproximada. `Audit29` identifica cobertura por estructura y minuto, pero agrega admitidas independientemente de su elegibilidad efectiva para comprar.

**Sin fuga temporal evidente en H3 principal.** La IV utiliza cuatro contratos fijos y cotizaciones contemporáneas.

**Limitaciones materiales.** `DYN.py` admite interés abierto de hasta cinco días de antigüedad. `mf_signals_esummary.py` compara 20 contra 4, mezclando vencimiento y concentración OI. Falta 20 contra 19 para aislar el aporte del interés abierto. Además, sin segundo vencimiento válido tampoco se evalúa OI. Exigir cobertura efectiva y antigüedad observada antes de interpretar la extensión.
