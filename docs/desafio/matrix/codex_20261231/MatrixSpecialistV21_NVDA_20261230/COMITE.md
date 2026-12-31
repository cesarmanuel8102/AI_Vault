**Objeción.** Modelar cada variable y añadir todos sus residuos multiplica dimensiones correlacionadas. Con 148 ventanas, los vecinos pueden parecer cercanos sin compartir mecanismo económico.

**H4.** V19Estado y V20 omiten como combinación explícita presión bilateral de tamaños, volumen firmado de NVDA, fortaleza relativa frente a SMH y curvatura del movimiento de prima. Congelar estos cuatro descriptores.

Para cada variable ajustar trimestralmente \(x_t=\alpha+\beta x_{t-5}+\gamma'Z_{t-5}+\varepsilon_t\), con contexto previo de volatilidad, horario y vencimiento. Usar residuos estandarizados generados históricamente fuera de entrenamiento.

Buscar 30 vecinos de igual estructura entre candidatas amplias de ocho trimestres anteriores. Vender si esperar presenta diferencial medio negativo.

**Falsación.** Comparar residuos frente a variables originales, venta inmediata y +60. Exigir mejora estresada replicada y resistente al mejor día.

**Objeción.** Con 148 ventanas, modelar cada variable y sus residuos multiplica la incertidumbre. V19 ya incorporaba retroceso desde máximos e impulso. V20 H1+H4 sacrificó 7.905 USD entre ganadoras recientes. Falta distinguir agotamiento de recuperación incipiente.

**H1 mínimo.** Añadir volumen NVDA relativo al habitual del mismo horario, recuperación del bid desde el mínimo intratramo y eficiencia del desplazamiento del spot (cambio absoluto dividido por recorrido acumulado). Estimar cada variable mediante ridge con su valor cinco minutos antes y contexto horario. Generar residuos exclusivamente con modelos trimestrales anteriores.

**Falsación.** Comparar variables originales frente a originales más residuos, una observación por operación al primer retroceso. Exigir mejora neta frente a +60 bajo estrés, sin mejor día y con estabilidad temporal.

**Objeción.** Modelar cada variable y sus residuos multiplica grados de libertad sobre 148 ventanas conocidas. V19 Estado incorporó AMD/AVGO como entrenamiento auxiliar, pero omitió liderazgo contemporáneo. V20 solo suscribe NVDA.

**Omisiones H2.** Beta intradía, dispersión sectorial, volumen relativo y desfase entre activos. QQQ y SMH contienen NVDA, introduciendo dependencia mecánica.

**Mínimo falsable.** Estimar trimestralmente, con ocho trimestres anteriores de barras sincronizadas, el retorno quinquenal en minutos de NVDA mediante su retorno previo y la mediana previa de los cuatro referentes. Incorporar únicamente residuo estandarizado y cambio del residuo frente al intervalo anterior, orientados por estructura.

Al primer retroceso, comparar H4+H2 contra H4 y +60, misma cobertura. Rechazar sin mejora predictiva y económica estresada o si invertir el liderazgo reproduce la ventaja.

V19Estado ya incorpora vega × cambio de IV a 15 minutos. V20 comprueba tamaños mínimos, pero descarta su información cuantitativa. Faltan desequilibrio de tamaños, volumen negociado por pata y desplazamiento de IV respecto a strikes vecinos.

**H3 mínimo.** Estimar por separado IV, horquilla relativa y desequilibrio `(bidSize−askSize)/(bidSize+askSize)` mediante ridge sobre su valor cinco minutos antes, vencimiento, distancia al strike y hora. Agregar residuos por estructura, ponderando IV por vega. Entrenar exclusivamente con trimestres anteriores y generar residuos históricos fuera de muestra.

**Objeción.** Modelar cada variable multiplica errores con 148 ventanas. Los tamaños publicados tampoco identifican demanda ejecutada.

**Falsación.** Exigir mejora marginal pareada bajo estrés frente a variables originales y +60, resistente al mejor día.

## Juez

**Fallo vinculante V21.** Apruebo H4 principal con sus cuatro residuos. H1, H2 y H3 independientes, sin acumular dimensiones.

Ajustar trimestralmente cada indicador mediante ridge λ=0,1, nivel previo y contexto exclusivamente anterior. Generar residuos históricos fuera de muestra y estandarizarlos con entrenamiento. Comparar error contra persistencia.

Primer retroceso simultáneo de bid y medio entre +16 y +58. Treinta vecinos de idéntica estructura, mínimo 100 ventanas históricas. Vender al minuto siguiente únicamente si el diferencial medio de esperar es negativo. Sin cobertura, +60.

**Objeción.** Una anomalía estadística puede carecer de relevancia económica.

**Falsación.** Exigir mejora predictiva y neta estresada frente a H4 crudo, venta inmediata y +60, ajustada por multiplicidad, resistente sin mejor jornada y replicada temporalmente.
