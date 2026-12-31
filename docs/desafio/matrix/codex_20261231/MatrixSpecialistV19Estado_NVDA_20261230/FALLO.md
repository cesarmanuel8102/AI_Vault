# Revisión adversarial de Matrix Specialist V19

El protocolo previo está en COMITE.md y PROTOCOLO.md. Esta nota contrasta los argumentos con los datos ya medidos. Los cuatro revisores y el juez son agentes de análisis. No representan cinco experimentos independientes. Las operaciones son simuladas con cotizaciones de QuantConnect.

## Argumentos después de medir en 2022–2026

* **H1, gestión del beneficio.** Se puede medir a cuánto liquidar y cuánto se ha devuelto. El revisor advierte que prolongar solo las ganadoras según H1 empeoró 869 USD con compra demorada. Evaluar continuamente H1 también reduce mucho el beneficio. No hubo bloqueo por solapamiento que lo explicase.
* **H3, aprendizaje entre compañías.** Hubo ejemplos auxiliares útiles para entrenar, con cobertura selectiva. En la prueba por variables añadir H3 a H1 aporta 167 USD con compra demorada y resta 142 con la compra inicial. En la prueba a +59 resta 867 USD con compra demorada. El efecto cambia según la regla de venta.
* **H2, valoración de opciones.** Las griegas describen sensibilidades contemporáneas. Falta evidencia de que anticipen el agotamiento. H2 sola restó 5.093 USD frente al control de compra demorada en la prueba por variables. Repetir una decisión expone a falsas alarmas.
* **H4, agotamiento.** El tiempo desde el máximo y la aceleración agregan valor en ciertas combinaciones. H4 sola restó 4.953 USD en la prueba por variables con compra demorada. La edad del máximo apenas ordenó el beneficio de vender temprano en el modelo prioritario.

## Cuestión central

Si una sola lectura apenas negativa basta para liquidar, una señal débil puede cerrar la posición aunque la caída prevista sea mucho menor que el error del modelo. La correlación medida solo en los avisos ejecutados no identifica el valor causal de cada variable. Es necesario medir decisiones en las que se mantuvo la posición y decisiones de venta en el mismo universo. La predicción de signo de la cartera y el acierto de esperar hasta el límite son magnitudes distintas.

## Dictamen del juez tras los seis backtests

**Fallo definitivo V19. Rechazar ambas políticas y mantener +60.**

La salida por estado H1+H3 pierde 4.917 y 5.158 USD frente a +60, respectivamente con compras +1 y +6. Ambas inferioridades son estadísticamente significativas incluso bajo estrés y ajuste por multiplicidad.

**El fallo decisivo aparece en la primera decisión.** Liquidar en +17 explica 4.640 y 4.580 USD del deterioro. La política sacrifica ganancias potenciales mucho mayores que las pérdidas evitadas.

**Utilidad de las variables.** Beneficio, pendiente, retroceso y edad del máximo muestran escasa capacidad discriminatoria. La aceleración ofrece una asociación débil (ρ≈0,157). Griegas y transferencia sectorial aportan mejoras marginales inconsistentes.

V19 fija también fracasa. H1+H3 resta 1.376 y 1.736 USD. ANT e HIST tampoco acreditan generalización.

**Conclusión.** El máximo retrospectivo cuantifica oportunidad teórica. Estas variables no permiten identificar rentablemente cuándo salir. Descartaría nuevas optimizaciones retrospectivas de esta arquitectura.

El alcance del dictamen estadístico es 2022–2026 bajo el remuestreo mensual del protocolo. La comparación de H1+H3 con +60 tiene límites superiores simultáneos al 95 % en estrés de −51,48 y −271,48 USD con compra original y demorada. Los periodos previos tienen muy pocas operaciones y el diseño no ajusta por todas las búsquedas históricas de versiones previas. Mantener +60 como referencia de investigación no acredita un plazo óptimo universal.
