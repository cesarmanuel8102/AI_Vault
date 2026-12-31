## A

**A · Asimetría económica**

**Regla.** En t, revalorizar cada escenario V5-B a +60 con IV prevista, descontando ask, media horquilla de salida y comisiones completas. Calcular probabilidad de beneficio, ganancia media condicional y pérdida media condicional. Conservar EV positivo y vetar si el crecimiento logarítmico esperado sobre los 10.000 USD iniciales es no positivo:

\[
\sum_i p_i\log(1+PnL_i/10000)\leq0.
\]

Usar la distribución completa, sin aproximar mediante medias condicionales. Sin cobertura, conservar decisión. Mantener instrumento, horarios y ejecución.

**Objeción.** La penalización puede resultar insignificante con un contrato. Las colas truncadas a 400 pb y la independencia signo-magnitud distorsionan la asimetría. Informar cuántas decisiones cambia realmente.

**Falsación.** Exigir mejora marginal ajustada bajo estrés en ambos universos, resistente sin mejor día diferencial, sin agravar drawdown ni peor pérdida. Contrastar asimetría prevista y realizada sobre oportunidades comunes. Sin decisiones distintas, declarar ausencia de evidencia incremental.

## B

**B · Desacuerdo de valoración.** Mantener intacta la admisión original de cada universo. Vetar únicamente si el modelo directo de V9, entrenado con al menos 100 ejemplos completos de los ocho trimestres anteriores, pronostica bid conjunto a +60 inferior al ask en t más comisiones de ida y vuelta. Usar `y[16] < 0` con cobertura efectiva `bits & 2`, antes del redondeo. Sin cobertura o empate, conservar señal. Sin sustituciones.

**Objeción.** Ambos modelos comparten variables, datos y errores. La regresión directa puede infravalorar pagos convexos infrecuentes. Su desacuerdo tampoco constituye evidencia independiente.

**Falsación.** Separar cubiertas aceptadas, cubiertas vetadas y descubiertas. Medir MAE, sesgo, pérdidas evitadas y ganancias sacrificadas sobre oportunidades ejecutables comunes. Exigir mejora marginal estresada ajustada por multiplicidad, resistente sin mejor día diferencial, sin deteriorar drawdown ni peor pérdida. Los universos solapados no son réplicas independientes.

## C

**C · Riesgo de pérdida severa.** Definir evento como pérdida neta a 60 minutos ≥50 % del desembolso inicial, incluidas comisiones. Umbral económico fijo, independiente de episodios observados.

Cada trimestre entrenar regresión logística ridge λ=0,1 con los ocho trimestres anteriores de pronósticos históricos ejecutables, incluidos EV negativos. Variables disponibles en t: EV/prima, horquilla relativa, IV, minutos restantes, volatilidad realizada, confianza direccional y estructura. Mínimo 100 ejemplos, 20 eventos y 20 no eventos. Vetar si la probabilidad estimada supera dos veces la frecuencia histórica de la estructura. Sin cobertura, conservar decisión.

**Objeción.** Una pérdida frecuente puede coexistir con esperanza positiva por ganancias asimétricas.

**Falsación.** Exigir mejor Brier que la frecuencia histórica, informar calibración, sensibilidad, precisión, pérdidas evitadas y ganancias sacrificadas. Rechazar sin mejora marginal ajustada bajo estrés en ambos universos, resistente al mejor día diferencial y sin agravar drawdown.

## D

**D — Veto por similitud histórica.** Congelar k=50. Cada trimestre, utilizar los ocho anteriores con pronósticos históricos emitidos desde 2022, incluyendo oportunidades descartadas y EV negativo con ejecución factible y salida exacta a +60.

Separar call, put y strangle. Descriptores observables en t: EV original, prima ask, horquilla relativa, IV ATM, minutos restantes en logaritmo, probabilidad alcista, magnitud prevista y volatilidad realizada de 30 minutos. Estandarizar por clase con estadísticas de entrenamiento. Distancia euclídea, desempate cronológico.

Exigir 100 ejemplos completos por clase. Sumar al EV original la mitad del error medio realizado menos previsto de los 50 vecinos. Vetar si el resultado es ≤0. Sin cobertura, conservar decisión.

**Objeción.** La proximidad multidimensional puede ser espuria y concentrar episodios correlacionados.

**Falsación.** Exigir menor MAE, mejora marginal estresada ajustada en ambos universos, resistencia sin mejor día y drawdown no agravado. Informar cobertura y concentración temporal.

## Juez previo

**Fallo vinculante V10.** Dieciséis políticas por universo. Contraste principal ABCD frente a V5-B, crudo y efectivo. Reconstruir candidatos antes de ejecutar.

- **A.** Vetar si el crecimiento logarítmico esperado del capital de 10.000 USD es no positivo, incorporando costes. Reportar probabilidad y ganancias/pérdidas condicionales.
- **B.** Vetar si B puro pronostica neto negativo. Separar cobertura, aceptadas y rechazadas.
- **C.** Ridge logística trimestral, mínimo 100 ejemplos y 20 eventos. Evento: perder al menos 50 % del desembolso. Vetar con probabilidad ≥25 %. Comparar Brier contra frecuencia histórica.
- **D.** Treinta vecinos de igual estructura, ocho trimestres anteriores, distancia estandarizada en IV, plazo, prima, horquilla y magnitud prevista. Vetar si su neto medio es negativo.

Sin cobertura, conservar decisión previa. Los vetos pueden destruir convexidad. Exigir mejora marginal estresada simultánea al 95 %, sin mejor día, riesgo no agravado y confirmación inédita.

Se adopta el umbral absoluto del juez en C. Para D se adopta el neto de 30 vecinos, sin corrección indirecta del EV. Prevalecen las reglas definitivas del protocolo.
