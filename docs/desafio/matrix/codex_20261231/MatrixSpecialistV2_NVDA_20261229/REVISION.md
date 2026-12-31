## H1
**Fallo bloqueante potencial.** `Y.py:48,98` comparte el estado de posiciones entre los 16 brazos. Una salida retrasada puede suprimir H1 y bloquear operaciones ajenas. Si se cierra entre t−2 y t, incluso podrían reutilizarse contratos anteriores. `mf_signals_econ.py:62` revierte a V1 cuando faltan 100 muestras, descartando también H2/H3 disponibles. Exigiría demostrar incidencia cero o corregir antes de validar.

**Limitación.** El escalado temporal presupone varianza uniforme. El straddle al medio incorpora primas de riesgo y no representa un movimiento ejecutable. No detecté anticipación explícita en el entrenamiento trimestral.

## H2
**Bloqueante H2.** `mf_signals_econ.py:6,13–17` codifica fechas de filings sin hora ni procedencia verificable y presupone cobertura continua hasta noviembre de 2025. `Y.py:131–138` registra recepción simulada de Tiingo, sin distinguir ausencia de noticias de falta de cobertura. `auditar.py` tampoco verifica disponibilidad individual. Incumple la trazabilidad temporal exigida. No certificaría resultados predictivos ni económicos atribuidos a H2.

**Limitación.** El retraso de quince minutos y la sesión adicional reducen anticipación, pero no demuestran disponibilidad histórica. Además, H2 mezcla noticias, filings y retornos sectoriales, impidiendo atribuir una mejora específicamente a eventos.

## H3
**Fallo bloqueante potencial.** `Y.py:48,98` comparte el estado de posiciones abiertas entre los 16 brazos. Una salida retrasada puede impedir nuevas entradas de otros brazos y alterar la disponibilidad de H1, contaminando los contrastes marginales de H3. Exigir demostrar que ningún retraso alcanzó la siguiente selección o independizar los libros.

**Señal y temporalidad.** H3 utiliza correctamente tres intervalos consecutivos sincronizados, sin fuga futura aparente.

**Limitación.** V1 ya incorpora retornos de NVDA, SMH y QQQ a 5 y 15 minutos. Duplicarlos modifica la penalización efectiva de ridge. Una mejora no demostraría adelanto informativo independiente.

## H4
**Fallo bloqueante potencial.** `Y.py:48,98` bloquea la selección de contratos y cotizaciones de todos los brazos si cualquiera mantiene una posición retrasada. Una salida tardía de H4 podría alterar señales H1 y operaciones del control V1. `auditar.py` no verifica esa interferencia. Exigir demostrar incidencia cero o aislar los estados antes de validar comparaciones.

**Limitación.** `mf_signals_econ.py:79–82,96–103` concentra toda la cola superior al 4 % en ese límite y supone volatilidad constante. Puede distorsionar la utilidad relativa de estructuras convexas. No detecté anticipación explícita de precios futuros en la selección.
