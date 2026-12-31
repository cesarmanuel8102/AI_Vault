**A · Pronóstico de expansión de IV**

**Regla.** Mantener V5-B intacta. Entrenar trimestralmente una ridge logística con sus mismas variables, ocho trimestres previos y mínimo 100 etiquetas válidas. Objetivo binario IV ATM normalizada en t+60 superior a t, mismo strike y vencimiento. Exigir P(expansión)>0,50 para admitir estructuras con vega neta positiva, conservando EV positivo de B. Sin pronóstico válido, mantener B. No sustituir candidatos rechazados.

**Crítica.** La expansión puede estar descontada en la prima. Una contracción leve tampoco impide beneficios direccionales. El veto puede sacrificar operaciones rentables y duplicar información de B.

**Métrica.** Comparar Brier, sensibilidad y especificidad frente a siempre caída, frecuencia histórica por franja y signo del pronóstico B. Medir ocho contrastes económicos pareados, ganadoras sacrificadas, pérdidas evitadas y cobertura.

**Muerte.** Rechazar sin mejora predictiva frente a frecuencia histórica y económica incremental significativa bajo estrés, sin mejor día, sin agravar drawdown y con confirmación inédita.

**Regla.** Mantener V5-B intacta. Calcular griegas por pata al origen, agregadas con signo y multiplicador. Descomponer cada escenario a 60 minutos mediante Δ·ΔS + ½Γ·ΔS² + Θ·Δt + Vega·ΔIV, usando distribución, IV pronosticada y costes de V5-B. Vetar si la probabilidad de pérdida neta supera 50 %. Congelar umbral. Registrar atribución realizada con los mismos coeficientes iniciales, cambios observados, costes efectivos y residuo contra PnL ejecutado.

**Crítica.** La aproximación local falla cerca del vencimiento y ante grandes desplazamientos. El veto puede eliminar operaciones convexas rentables con baja frecuencia de acierto. Las griegas transforman información existente.

**Métrica.** Comparar Brier de pérdida contra revaloración completa V5-B y su veto equivalente. Medir residuo absoluto, pérdidas evitadas y ganancias sacrificadas.

**Muerte.** Descartar sin ventaja incremental frente al veto equivalente, mejora marginal estresada ajustada por multiplicidad, resistencia sin mejor día y drawdown no agravado.

**Regla C.** Conservar señales, veto y pronósticos V5-B. Para dirección alcista comparar call ATM con bull put de crédito; bajista, put ATM con bear call. Vender ATM y comprar protección OTM adyacente del mismo vencimiento. Mantener strangles intactos. Elegir mayor EV neto positivo dividido por pérdida máxima contractual, incluidas comisiones. Empate favorece compra. Riesgo máximo USD 1.000, efectivo reservado íntegramente. Congelar en t, ejecutar conjuntamente en t+1, liquidar inversamente en t+60. Sin sustitución.

**Crítica.** Una vertical de crédito puede aparentar superioridad por limitar exposición direccional, sin demostrar prima de volatilidad. Añadir control de vertical de débito sintéticamente equivalente, mismos strikes y vencimiento. Auditar asignación anticipada, dividendos y cotizaciones incoherentes.

**Métrica.** Ocho contrastes marginales emparejados, neto estresado por dólar arriesgado, pérdidas extremas, abstenciones y concentración.

**Muerte.** Rechazar si desaparece la mejora ajustada bajo estrés, sin mejor día diferencial, aumenta drawdown o depende de ejecuciones inviables.

**D — Especialización parcial por régimen.** Mantener V5-B y modificar únicamente el especialista NVDA mediante interacciones ridge entre variables originales y cinco indicadores simultáneos:

- Tendencia: retorno absoluto de 20 sesiones superior a una desviación histórica de dichos retornos.
- Consolidación: rango relativo de 30 minutos inferior al percentil 25 horario.
- Shock sectorial: retorno absoluto de SMH en 15 minutos superior al percentil 95 horario.
- Volatilidad alta: volatilidad realizada de NVDA en 30 minutos superior al percentil 75 horario.
- Resultados: titular NVDA de resultados durante las últimas 24 horas, retrasado 15 minutos.

Calcular umbrales trimestralmente con ocho trimestres anteriores. Omitir interacciones con menos de 100 activaciones históricas. Mantener regularización, generalista y mezcla originales.

**Crítica.** Regímenes solapados, dimensionalidad y escasez pueden amplificar sobreajuste.

**Métrica y muerte.** Exigir mejora marginal en Brier, MAE de magnitud y neto estresado mediante ocho contrastes emparejados, sin dependencia del mejor día ni mayor drawdown.

**Fallo previo vinculante V6.** Admitir dieciséis políticas sobre V5-B. Controles V2, V3-D, veto por revaloración completa y verticales equivalentes. Contraste principal ABCD frente a V5-B y efectivo.

- **D.** Modificar exclusivamente especialista mediante cinco interacciones propuestas. Tendencia acumulada apertura-cierre de veinte sesiones previas. Umbrales históricos trimestrales, mínimo cien activaciones.
- **C.** Tras veto de magnitud, exigir compra original cotizable. Comparar compra y crédito independientemente por EV positivo sobre pérdida máxima. Reservar riesgo íntegro. Contrastar crédito y débito equivalentes por señal factible.
- **A.** Exigir expansión probable superior al 50 % exclusivamente con vega positiva. Sin cobertura, conservar decisión.
- **B.** Vetar probabilidad de pérdida superior al 50 % mediante griegas. Contrastar revaloración completa.

Aplicar A y B después de seleccionar, sin sustitución. Auditar asignación, dividendos, costes y residuos. Las griegas no aportan información independiente. Exigir mejoras predictivas pertinentes y económicas marginales ajustadas, bajo estrés, sin mejor día, drawdown no agravado y confirmación prospectiva.
