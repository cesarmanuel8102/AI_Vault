# Ampliación del universo estadounidense

**Cierre · 26 de diciembre de 2026.** Ranking y carteras finalizados, con 1.508 sesiones en 2020–2025 y 243 en 2026 hasta el 18 de diciembre. [Comparación final](RESULTADOS_NATIVOS.md) · [Verificación](CONTINUIDAD.md). Las notas inferiores son históricas.

**Seguimiento de QC.** [Ranking nativo, carteras cerradas y recibos de QC](RESULTADOS_NATIVOS.md). Este seguimiento sustituye el estado preliminar de datos que figura a continuación.

Período solicitado de enero de 2020 al último cierre semanal disponible, 18 de diciembre de 2026. El universo accionario propuesto toma acciones ordinarias de empresas de EE. UU. de al menos 10.000 millones USD de capitalización en cada fecha, con una clase líquida por emisor. cap2.py genera la pertenencia histórica con Morningstar en LEAN; la insuficiencia de espacio al guardar la primera versión íntegra motivó producir diferencias diarias. Esta etapa mide cobertura.

Para ETF se están contrastando listados históricos con fecha efectiva. La primera extracción mensual de prueba logró recuperar los ETF activos a diciembre de 2019; el conector Massive limitó las solicitudes sucesivas. extrae.py investiga la cobertura de barras extendidas de una fuente auxiliar hasta marzo de 2026. Antes de calcular rendimientos hay que verificar las marcas de tiempo y el cierre anterior contra QC, completar las sesiones restantes, congelar el ranking diario amplio y ejecutar y conciliar la señal en opciones. Esta fuente auxiliar no participa en ninguna de las doce corridas terminadas.

Ningún resultado de los seis ETF ni del antiguo Top 50 se atribuye al universo ampliado.

La segunda corrida de pertenencia terminó en QC, pero la API truncó las estadísticas mensuales a 200 caracteres y limitó el número de métricas. Esas estadísticas no reconstruyen la pertenencia completa. La tercera versión (cap3.py) guarda las diferencias en Object Store y publica por separado el resultado de la relectura.

## Cobertura accionaria verificada

La [tercera corrida de QC](https://www.quantconnect.com/project/41381690/0e0ed6188137254f21a91a4dd68c4cb7) completó 1.751 sesiones entre enero de 2020 y el 18 de diciembre de 2026. El universo incluyó 1.060 identificadores distintos; hubo entre 357 y 695 por sesión. QC confirmó la escritura y relectura del archivo de diferencias de pertenencia, de 227.979 caracteres, en la clave privada de investigación `41381690/cap-deltas.json`. La métrica de cartera de esta corrida de universo no mide rendimiento de la estrategia. El ranking ampliado de las 09:25 y sus fills de opciones siguen pendientes.
