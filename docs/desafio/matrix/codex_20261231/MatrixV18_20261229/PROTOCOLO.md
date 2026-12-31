# V18 · Protocolo previo 29/12/2026 ET

Muestra ORI de V17, enero 2022 a 28 diciembre 2026, 1.251 sesiones y 1.174 señales. V14-E y V17 Cancelar son referencias simultáneas congeladas. V17 cancela la call directa cuando el subyacente retrocede entre cierres 10:28 y 10:31 ET. Mantener los rescates de las 10:38 con volumen y movimiento de E, control de liquidez, revalidaciones, salida H3 al primer bid válido tras el disparo o desde las 11:32. Cuenta de 10.000 USD. Efectivo 0. Una unidad por activo. Compra al ask, venta al bid, 1 USD por lado. Estrés adicional de 1 USD más media horquilla por lado. Sin reemplazar vetos ni fallos. Misma exposición máxima, no necesariamente misma prima usada. Sin NVDA elimina al titular y su par si titular NVDA, o solo al segundo si este es NVDA. ETF con exposición indirecta permitidos. Universo previo congelado de V4 TRES con 5+5 suplementarios.
    
**Fallo previo vinculante V18**

Solo ORI. Mantener V14-E y V17 Cancelar intactos. Evaluar los quince subconjuntos sobre Cancelar, con y sin NVDA, sin sustituciones.

A las 10:31 ET congelar datos cerrados y ranking TRES original.

- **H1.** Rehabilitar calls directas alertadas únicamente con gap, avance intradía y pendiente lineal de veinte cierres previos positivos.
- **H2.** Vetar con ambos retornos contrarios, 240 y 15 minutos regulares consecutivos, sin solapamiento ni salto nocturno.
- **H3.** Vetar con SPY y seis sectores contrarios. Exigir datos completos. Su correlación limita la independencia.
- **H4.** Aplicar H1 antes de ambos vetos individualmente. Segundo TRES de distinto símbolo, cualquier sentido, idéntica validación, un contrato por símbolo. Ambos directos 10:32 o rescates 10:38. Si divergen, solo primero. Nunca promover segundo. Prima conjunta limitada por `signal[5]`.

Medir concentración y pérdidas simultáneas. Comparar marginalmente cada hipótesis. Descartar adopción sin mejora ajustada por multiplicidad, estrés, exclusión del mejor día, drawdown no agravado y confirmación inédita.

H1 pendiente sobre los últimos veinte cierres diarios disponibles, avanzando en el tiempo. H2 compara el retorno compuesto de la última franja de 194 minutos regulares de la sesión previa y los 46 minutos de hoy hasta 10:16, luego el retorno de cierre 10:16 a cierre 10:31. Sin secuencia de barras completa, abstenerse de vetar. H3 exige apertura y cierre 10:31 de SPY y los 11 selectores sectoriales. Si faltan datos, mantener original y registrar. Solo se recuperan calls H1 con datos completos. H4 solo en días de ranking suplementario con tres o más representantes, sin segunda entrada en días de núcleo sin ranking. Prioridad al primer clasificado. Entrada en el mismo minuto o ninguna adicional, sumando ambas primas a precios ask dentro de signal[5]. Cero sustitución. Registrar concordancia de sentido y pérdidas conjuntas.

Referencia para subconjuntos V17 sin cambios (máscara 0). H1=1, H2=2, H3=4 y H4=8. Contraste principal 15 frente a 0. LEAN nativo 15 incluyendo NVDA, restantes libros paralelos en el mismo motor. Controlar cálculos cruzando todas las referencias y órdenes. DD desde pico por cierres diarios sobre capital inicial, peor operación por contrato y peor día por separado. Ganadora sacrificada si desaparece la misma entrada positiva de referencia. Reportar los 8 contrastes marginales por idea. Contabilizar gasto, pérdida de ganadoras, peores episodios y retorno incremental. Máximo absoluto de desviaciones estandarizadas frente a V17 sobre los 15 subconjuntos, ambos universos y dos escenarios de coste. 50.000 réplicas pareadas de 60 meses con ceros, semilla 172912. Si la dispersión es cero no se reclama evidencia. No ajustar reglas según resultados. Falta un periodo independiente aunque el histórico mejore.

