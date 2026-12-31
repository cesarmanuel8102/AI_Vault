**Objeción.** Un minuto ausente puede ocultar tanto el primer cruce del ±0,5 % como el reingreso. Confundir ausencia con precio estable sesga duración y probabilidad. Además, seleccionar retrospectivamente siete tecnológicas supervivientes limita la generalización.

**Mejora.** Auditar por símbolo, año y hora la fuente, cobertura, duplicados, barras sintéticas, ajustes por splits y sincronización ET. Exigir barras cerradas disponibles al pronosticar. Definir cruces mediante cierres, nunca extremos intraminuto. Marcar horizontes incompletos como indeterminados, registrar exclusiones y comparar modelos sobre idénticos orígenes NVDA. Distinguir duración censurada al finalizar la hora de reingreso observado. Excluir sesiones abreviadas incompatibles.

**Refutación.** Descartar superioridad si desaparece al exigir cobertura íntegra sincronizada, depende de periodos con datos deficientes o no supera referentes empíricos mediante contrastes pareados por bloques temporales.

**Objeción.** Tres instantáneas del mismo día comparten régimen. Los modelos comparten entrenamiento y el híbrido depende de ambos. Tratar observaciones o pronósticos como independientes inflaría la evidencia. La duración condicional puede favorecer modelos que ignoran la frecuencia del evento.

**Mejora.** Congelar como métricas principales Brier direccional, MAE de magnitud y MAE de duración incluyendo ceros. Informar separadamente Brier del evento, duración condicional y acierto. Evaluar exclusivamente NVDA sobre idénticos instantes válidos. Auditar cobertura, ajustes corporativos, procedencia y disponibilidad temporal. Remuestrear conjuntamente bloques de meses completos con diferencias emparejadas, ajustando multiplicidad entre modelos y objetivos.

**Refutación.** Rechazar superioridad por objetivo si el intervalo simultáneo del 95 % de mejora incluye cero frente al generalista o al benchmark. Sin ganador global retrospectivo.

**Defensa.** El especialista puede capturar la sensibilidad particular de NVDA a SMH, su volatilidad y la persistencia intradía. Compartir coeficientes con otros activos puede diluir esas relaciones.

**Objeción.** El generalista dispone de hasta siete veces más observaciones, parcialmente correlacionadas. Una victoria suya podría reflejar menor varianza de estimación; una del especialista, un régimen excepcional de NVDA.

**Mejora.** Evaluar exclusivamente las mismas instantáneas válidas de NVDA. Mantener el generalista completo y añadir un control generalista con igual número de observaciones, muestreo determinista equilibrado por activo y trimestre. Estandarizar exclusivamente con entrenamiento. Auditar splits, horarios y barras ausentes.

**Refutación.** Descartar superioridad especializada si no supera al generalista y al benchmark horario mediante diferencias emparejadas por bloques mensuales, ajustadas por multiplicidad. Dictaminar cada objetivo separadamente.

**Objeción.** La duración observada está censurada a los 60 minutos. Un movimiento iniciado tarde parecerá menos persistente aunque continúe después. Puntuar únicamente eventos también oculta fallos de detección.

**Mejora.** Congelar el origen en el cierre de cada instantánea. Definir inicio como primer cierre posterior con retorno absoluto ≥50 pb. Finalizar en el primer cierre estrictamente dentro de la banda o al minuto 60. Medir minutos transcurridos, registrar censura y tiempo hasta activación. Un salto directo al extremo contrario termina el movimiento inicial. Exigir secuencia completa sin relleno. Pronosticar desde el origen, sin conocer la activación futura.

**Refutación.** Descartar superioridad si no mejora frente al benchmark horario el Brier del evento y el error absoluto de duración incondicional, con comparación emparejada por días. Informar aparte duración condicional y censura.

**Fallo vinculante.** Una activación tardía acorta la duración observable. Medir duración restringida, registrar censura y asignar cero sin evento. Cerrar al reingreso o salto al extremo contrario.

Evaluar idénticos orígenes NVDA con 60 cierres completos, sin relleno. Auditar fuentes, ajustes, duplicados y disponibilidad temporal. Entrenar y estandarizar exclusivamente con pasado. Añadir generalista equiparado por tamaño, determinista y equilibrado por activo y trimestre.

Acotar probabilidades ridge a [0,1], imponer supervivencias decrecientes y promediar curvas antes de extraer medianas. Registrar excedencias de 400 pb.

Priorizar Brier direccional y errores absolutos medios de magnitud y duración incondicional. Informar acierto, Brier del evento y duración condicional aparte.

Exigir superioridad por objetivo frente al referente horario y ambos rivales mediante intervalos simultáneos del 95 % por bloques mensuales emparejados. Sin límite inferior positivo, superioridad indemostrada.
