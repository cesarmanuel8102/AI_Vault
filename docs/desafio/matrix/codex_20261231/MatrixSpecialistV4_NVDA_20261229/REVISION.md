## A
**Fallo material.** No detecté errores invalidantes en A. El índice 152 corresponde correctamente a ≥150 pb terminales. La referencia utiliza ocho trimestres anteriores por franja. El filtro estricto afecta únicamente a strangles y conserva los requisitos originales.

**Limitaciones.** `mf_signals_v4.py:64–69` mide el pase del filtro sobre todos los orígenes, sin aislar los strangles previamente elegibles. Esto limita la atribución predictiva. Con C, la frecuencia histórica pertenece al horario más cercano. Exigiría conciliación mensual V2/V3-D antes de interpretar resultados.

## B
**Fallo material.** No detecté errores invalidantes en B mediante revisión estática. `mf_signals_v4.py:14–51` respeta el retraso informativo, los ocho trimestres anteriores, el mínimo de 100 muestras y la mezcla 50:50. Modifica únicamente la probabilidad direccional y conserva V2 ante faltantes.

**Limitaciones.** Actividad informativa reciente no garantiza cobertura completa ni titulares originales. El vocabulario retrospectivo puede incorporar sesgo histórico. B también modifica la muestra de entrenamiento al exigir datos completos, dificultando atribuir cualquier mejora exclusivamente a las nuevas variables.

## C
**Fallo material.** No detecto errores invalidantes en C. `mf_signals_v4.py:7–13,52–60` implementa correctamente las 19 ventanas, ruptura estricta, volumen 5/5, desempate horario y control sin disparador. `V4.py:129,167–178` restringe entrenamiento al reloj original y procesa salidas antes de nuevas señales, sin anticipación aparente.

**Limitaciones.** Las curvas extrapolan a horarios no entrenados. Las etiquetas de 60 minutos se solapan y el bloqueo modifica oportunidades posteriores. Exigir superioridad bajo estrés frente a ambos controles, sin mejor día diferencial.

## D
**Fallo material.** No detecto errores que invaliden D en la revisión estática. La protección comienza en t+2, respeta la salida posterior al disparo y condiciona la extensión a +54/+59, con vencimiento máximo +90. Se preservan las patas y los bloqueos por cartera.

**Limitaciones.** El contador de pérdidas protegidas (`mf_signals_v4.py:123`) solo incluye cierres por stop, omitiendo posibles pérdidas al vencimiento con protección armada. Las cotizaciones simultáneas de minuto tampoco garantizan ejecución conjunta real. Sin verificar resultados empíricos.

## Incidencia técnica
[Primera ejecución](https://www.quantconnect.com/project/41907128/551bd3a86a79aab9b68a102ac0b16dc0) interrumpida en el primer ajuste de 2022, antes de la evaluación. El entrenamiento compartido esperaba tres campos opcionales aun para los activos auxiliares. V4R sustituye únicamente el None de esos campos por una terna de valores ausentes. Se añadió test_sparse. Sin cambios de hipótesis, parámetros o protocolo.

