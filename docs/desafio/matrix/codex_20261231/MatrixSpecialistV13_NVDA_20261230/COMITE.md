# V13 · Comité previo

**Crítica al dueño.** Aprender de máximos históricos es legítimo como etiquetado supervisado. El peligro es seleccionar exclusivamente ventanas ganadoras, ignorar oportunidades perdedoras y confundir el máximo retrospectivo con un precio ejecutable.

**A · Regla congelada.** Reproducir exactamente V12-ABCD anclada, incluidos entrenamiento trimestral, ocho trimestres anteriores, mínimo 100 ejemplos y cobertura. Vetar únicamente cuando ninguna de sus predicciones económicas de +16, +60 y +90 sea positiva. Toda entrada aceptada conserva cierre +60. Sin modelo, mantener referencia.

En V10-C, los descartes aportaron 121 USD, pero cambiar horizontes destruyó 1.930 USD. Son siete descartes conocidos, evidencia exploratoria.

**Objeción a D.** Compararse con el máximo de dieciséis entradas favorece artificialmente esperar. Exigir ventanas completas de entrenamiento y contrastar también contra la espera media, conservando contrato y costes.

**Combinación.** Para cada subconjunto, exigir unanimidad de los vetos activos. C protege cuando la probabilidad de duplicar supera su frecuencia histórica. Medir ganancias sacrificadas, concentración, pérdidas evitadas y mejora estresada ajustada frente a ambas bases. Sin confirmación inédita, no adoptar.

**Crítica.** Aprender alrededor de máximos históricos introduce selección retrospectiva y privilegia episodios extremos. Es admisible usar máximos como etiquetas, nunca como criterio para seleccionar ejemplos o construir variables.

**B · Clasificación asimétrica.** Regresión logística ridge λ=0,1, variables V12 disponibles en t, objetivo neto positivo a +60, ponderando cada ejemplo por su neto absoluto dividido por la media absoluta del entrenamiento. Sin truncar ganadoras. Ocho trimestres anteriores, mínimo 100 ejemplos y ambas clases. Vetar si la puntuación es inferior a 0,5. Interpretarla como preferencia económica, no probabilidad calibrada.

**Objeción a D.** Comparar comprar ahora contra el máximo de quince esperas favorece artificialmente esperar. Exigir contraste contra espera media y disponibilidad contemporánea, sin excluir retrospectivamente candidatos ilíquidos.

**Combinación.** Vetar únicamente por unanimidad de factores activos con cobertura completa. C debe proteger oportunidades de gran pago.

**Falsación.** V12 directo sacrificó 5.091 USD en 22 ganadoras. Exigir mejora estresada ajustada, estabilidad sin mejor día y desglose monetario de ambos errores.

**Crítica al dueño y a D.** Aprender alrededor de máximos históricos selecciona trayectorias afortunadas. Incluso usando máximos únicamente como etiquetas, comparar contra quince alternativas introduce ventaja retrospectiva. Incluir todos los candidatos ejecutables y evaluar exclusivamente decisiones tomadas en t sobre fechas posteriores. V12 ya mostró que descartar 22 ganadoras sacrificó 5.091 USD.

**C · Protección de grandes ganadoras.** Evento: neto realizado a +60 estrictamente superior al desembolso de +1 incluyendo comisión. Regresión logística ridge λ=0,1, ocho trimestres anteriores, mínimo 100 ejemplos y 20 eventos. Variables en t: EV/prima, IV, vencimiento, horquilla relativa, probabilidad de movimiento ≥150 pb, confianza direccional y estructura. Entrenar también con candidatos rechazados ejecutables.

**Combinación.** A, B y D votan veto. Exigir mayoría estricta de los activos. C rescata si su probabilidad supera la frecuencia histórica de entrenamiento de su estructura. Sin cobertura, conservar decisión previa.

**Falsación.** Medir Brier, precisión, sensibilidad, porcentaje de ganancias extremas retenidas y beneficio marginal estresado. Rechazar sin mejora ajustada, resistente al mejor día y confirmación inédita.

**Crítica.** Aprender exclusivamente de máximos históricos introduce selección retrospectiva y confunde habilidad con extremos aleatorios. Con salida fija a +60, V13 identifica oportunidad de entrada, no venta óptima independiente.

**D — Regla congelada.** Para cada candidato histórico ejecutable de V12, reconstruir el neto del mismo contrato entrando desde t+1 hasta t+16 y liquidando 60 minutos desde cada señal correspondiente. Exigir las 16 alternativas completas. Etiquetar favorable si el neto original es positivo y supera la mediana de las alternativas demoradas.

Entrenar trimestralmente con ocho trimestres anteriores. Utilizar los 30 vecinos más próximos de la misma estructura, mínimo 100 ejemplos, distancia estandarizada sobre las variables V12 disponibles en t. Recomendar veto si menos de la mitad son favorables. Sin cobertura, conservar entrada.

**Objeción a C.** Duplicar prima favorece contratos baratos y puede ignorar grandes ganancias monetarias.

**Combinación.** Probar 16 subconjuntos. Exigir mayoría estricta de vetos activos y permitir que C rescate ante evidencia favorable. Medir ganancias sacrificadas, pérdidas evitadas y mejora estresada sin mejor día. Congelar reglas antes de medir.

## Juez

**Fallo vinculante V13.** Aprobar dieciséis subconjuntos por base V5-B y V10-C. Mantener contratos, horarios, capital y cierre +60. Decidir exclusivamente en t.

- **A.** Reproducir V12-ABCD anclada. Vetar si ninguna esperanza económica es positiva.
- **B.** Logística ridge λ=0,1 ponderada por magnitud absoluta del neto normalizada. Vetar puntuación <0,50. Interpretación económica, sin atribuir calibración probabilística.
- **C.** Logística propuesta para neto superior al desembolso. Mínimo 100 ejemplos y 20 eventos. Individualmente, vetar si la probabilidad no supera la frecuencia histórica de su estructura. Combinada, rescatar cuando la supera.
- **D.** Treinta vecinos de igual estructura, mínimo 100 ejemplos completos de esa clase. Patrón favorable si el neto inicial es positivo y supera la mediana de quince esperas. Vetar con menos de quince vecinos favorables.

Exigir mayoría estricta entre A/B/D activos, seguida del rescate C. Sin cobertura completa, conservar referencia. Entrenar también con rechazadas ejecutables. Máximo exclusivamente diagnóstico retrospectivo. Comparar espera media y mediana.

**Validación temporal.** Aprobar 2019–2021 con aprendizaje inicial 2017–2018 y ajustes económicos desde 2019. Mantener 2022–2026 independiente en contabilidad y entrenamiento económico. Reajuste trimestral exclusivamente pasado. Separar arranque sin cobertura. Ningún tramo constituye confirmación prospectiva.

**Aceptación.** ABCD frente a ambas bases y efectivo. Medir ocho aportes marginales, Brier pertinente, cobertura, ganancias sacrificadas, pérdidas evitadas, concentración y riesgo. Exigir mejora estresada ajustada al 95 %, sin mejor día, estabilidad temporal y confirmación inédita.

## Ampliación de salida

**Aprobado exclusivamente en sombra.** Mantener salida +60. Congelar las variables propuestas en +59, estandarizadas con entrenamiento histórico. Treinta vecinos euclídeos de igual estructura entre mínimo cien ejemplos completos de ocho trimestres anteriores.

Etiqueta positiva si el neto +60 supera estrictamente la mediana de +61…+75. Probabilidad estimada mediante frecuencia vecinal. Recomendar liquidación con probabilidad >0,50.

Medir Brier frente a frecuencia histórica, precisión, sensibilidad, cobertura, cuartil superior y diferencia monetaria frente a espera media y mediana.

**Objeción:** exigir trayectorias completas puede seleccionar liquidez favorable. Registrar exclusiones. Máximo exclusivamente retrospectivo. Ninguna promoción económica derivada de este diagnóstico.
