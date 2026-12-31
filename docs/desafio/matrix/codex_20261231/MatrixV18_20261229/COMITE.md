**H4 · Riesgo y ejecución**

**Crítica.** V17.py guarda `runner` del universo ampliado. Usarlo en el original contaminaría la comparación. Dos símbolos tampoco garantizan diversificación, incluso con sentidos opuestos.

**Regla.** Congelar a las 10:31 ET los dos primeros TRES de cada universo, con idéntico desempate y mínimo de tres representantes. Aplicar H1 antes de H2/H3 individualmente. Revalidar ambos contratos según V17. Prioridad presupuestaria al primero. Admitir el segundo únicamente si ambos son elegibles y la suma de primas al ask cabe en `signal[5]`. Sin sustitución, reciclaje ni ampliación presupuestaria. Separar pares concordantes y opuestos.

**Falsación.** Comparar cada subconjunto con su gemelo sin H4. Medir prima utilizada, concentración sectorial, pérdidas simultáneas, peor día y drawdown. Descartar si empeora la cola o desaparece el incremento neto bajo estrés sin el mejor día, con o sin NVDA.

**Objeción a H3.** SPY y sectores comparten componentes. Su coincidencia no constituye confirmación independiente.

**Fiscal estadístico H3**

**Crítica.** SPY y los once sectores comparten componentes y exposición sistemática. Siete señales concordantes pueden reflejar un único movimiento. Excluir NVDA tampoco elimina su influencia indirecta.

**Regla.** A las 10:31 ET, vetar calls si SPY y al menos seis sectores presentan retorno estrictamente negativo desde la apertura. Simétricamente para puts. Exigir las doce observaciones completas. Sin datos, conservar la decisión original y registrar la incidencia.

**Falsación.** Comparar H3 contra Cancelar y su contribución marginal en los ocho pares de configuraciones con y sin H3. Remuestrear meses completos conjuntamente, incluyendo ceros. Corregir multiplicidad mediante máximo estadístico sobre los quince subconjuntos, ambos universos y métricas neta y estresada. Rechazar adopción si desaparece la mejora ajustada, depende del mejor día o empeora el drawdown. Exigir fechas inéditas.

**Objeción a H4.** Dos símbolos distintos pueden duplicar exposición al mismo factor. Medir concentración de pérdidas simultáneas y prima agregada por jornada.

**Defensa H1.** P62 aporta una hipótesis plausible. Una caída de tres minutos dentro de una subida sostenida puede representar una pausa. Su código acredita el mecanismo, pero los cierres recientes de GLD pertenecen a TF y no validan esta señal.

**Regla.** A las 10:31 ET, rehabilitar la call directa alertada únicamente si apertura > cierre previo, cierre 10:31 > apertura y pendiente lineal de los 20 cierres diarios anteriores > 0. Datos incompletos mantienen la cancelación. Conservar ejecución original y aplicar después los vetos activos a cada candidato.

**Refutación.** El gap ya figura entre las variables de V17. H1 podría duplicar información y seleccionar compras tardías con prima elevada. Comparar cada subconjunto con su equivalente sin H1. Descartarla si no mejora neto y estrés frente a Cancelar en fechas inéditas, con y sin NVDA, excluyendo el mejor día diferencial.

**Objeción a H3.** SPY y los sectores comparten componentes. Su concordancia puede exagerar la confirmación independiente.

**H2 — Admitir con condiciones.** HIVE declara cero operaciones del módulo ETF de 4 h/15 min. Su arquitectura inspira la hipótesis, pero no acredita eficacia. Además, incluir los últimos 15 minutos dentro de los 240 duplicaría parcialmente la señal.

**Regla causal.** A las 10:31 ET, calcular dos retornos del subyacente en ventanas consecutivas, sin solapamiento: 240 minutos regulares terminados a las 10:16 y 15 minutos hasta las 10:31. Acumular retornos intrasesión sin incorporar el salto nocturno. Usar barras reales cerradas, calendario bursátil y precios comparables. Sin historial completo, abstenerse de vetar y registrar incidencia. Bloquear únicamente si ambos retornos son estrictamente contrarios al lado.

**Descarte.** Comparar cada subconjunto con su equivalente sin H2. Rechazar si no mejora neto y estrés en ambos universos o depende del mejor día.

**Objeción a H4.** Distinto ticker no implica diversificación. Medir exposición común a índices, prima simultánea y pérdidas conjuntas.

**Fallo previo vinculante V18**

Solo ORI. Mantener V14-E y V17 Cancelar intactos. Evaluar los quince subconjuntos sobre Cancelar, con y sin NVDA, sin sustituciones.

A las 10:31 ET congelar datos cerrados y ranking TRES original.

- **H1.** Rehabilitar calls directas alertadas únicamente con gap, avance intradía y pendiente lineal de veinte cierres previos positivos.
- **H2.** Vetar con ambos retornos contrarios, 240 y 15 minutos regulares consecutivos, sin solapamiento ni salto nocturno.
- **H3.** Vetar con SPY y seis sectores contrarios. Exigir datos completos. Su correlación limita la independencia.
- **H4.** Aplicar H1 antes de ambos vetos individualmente. Segundo TRES de distinto símbolo, cualquier sentido, idéntica validación, un contrato por símbolo. Ambos directos 10:32 o rescates 10:38. Si divergen, solo primero. Nunca promover segundo. Prima conjunta limitada por `signal[5]`.

Medir concentración y pérdidas simultáneas. Comparar marginalmente cada hipótesis. Descartar adopción sin mejora ajustada por multiplicidad, estrés, exclusión del mejor día, drawdown no agravado y confirmación inédita.
