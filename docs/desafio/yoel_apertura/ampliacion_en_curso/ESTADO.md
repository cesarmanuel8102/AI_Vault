# Ampliación del universo estadounidense

Período solicitado de enero de 2020 al último cierre semanal disponible, 18 de diciembre de 2026. El universo accionario propuesto toma acciones ordinarias de empresas de EE. UU. de al menos 10.000 millones USD de capitalización en cada fecha, con una clase líquida por emisor. cap2.py genera la pertenencia histórica con Morningstar en LEAN; la insuficiencia de espacio al guardar la primera versión íntegra motivó producir diferencias diarias. Esta etapa mide cobertura.

Para ETF se están contrastando listados históricos con fecha efectiva. La primera extracción mensual de prueba logró recuperar los ETF activos a diciembre de 2019; el conector Massive limitó las solicitudes sucesivas. extrae.py investiga la cobertura de barras extendidas de una fuente auxiliar hasta marzo de 2026. Antes de calcular rendimientos hay que verificar las marcas de tiempo y el cierre anterior contra QC, completar las sesiones restantes, congelar el ranking diario amplio y ejecutar y conciliar la señal en opciones. Esta fuente auxiliar no participa en ninguna de las doce corridas terminadas.

Ningún resultado de los seis ETF ni del antiguo Top 50 se atribuye al universo ampliado.

La segunda corrida de pertenencia terminó en QC, pero la API truncó las estadísticas mensuales a 200 caracteres y limitó el número de métricas. Esas estadísticas no reconstruyen la pertenencia completa. La tercera versión (cap3.py) guarda las diferencias en Object Store y publica por separado el resultado de la relectura.
