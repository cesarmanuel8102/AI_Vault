# Comité V12 · opiniones previas a la medición

## Ponencias

### Faraday

**Dictamen V12.** Preinscribir el percentil de fuerza relativa firmada V11 entre candidatos válidos V4 a las 10:31. Empates por rango medio. Con candidato único, señal neutral. Mantener selector original y utilizar el ranking como predictor del neto H3.

**Sesgo.** El ranking global puede capturar composición familiar y volatilidad, especialmente cuando domina NVDA. Comparar ranking global y ranking intrafamiliar regularizado, con respaldo global para familias escasas.

**Sin NVDA.** Excluirlo antes de calcular rangos, normalizar y entrenar. Evaluar las mismas entradas originales restantes, sin sustitución.

**Control decisivo.** Permutar rangos dentro de sesión y familia. Exigir mejora neta frente a V11 a igual aceptación, con remuestreo mensual pareado y corrección por las cinco pruebas.

### Harvey

**V12 — Dimensionamiento**

**Hipótesis:** duplicar exposición cuando V11-R anticipa mayor beneficio económico mejora el rendimiento ajustado por capital y riesgo.

**Regla congelada:** un contrato por defecto. Dos si el pronóstico neto V11-R supera el percentil 75 de pronósticos anteriores, con mínimo 20 sesiones, profundidad ask ≥2 y prima agregada dentro del límite monetario original. Revalidar 10:32 sin sustitución. Mantener H3 y cobrar fricción por contrato.

**Sesgo:** confundir mayor exposición con capacidad predictiva, especialmente por concentración en NVDA. Profundidad publicada tampoco garantiza ejecución.

**Control:** duplicaciones aleatorias equiparadas por frecuencia, prima, liquidez y año. Exigir superioridad en beneficio neto por dólar desplegado y drawdown, individualmente y en combinación, con y sin NVDA.

### Averroes

**Ejecución V12 — Aprobación condicionada.**

Congelar V11-R a las 10:31, revalidar a las 10:32 sin sustitución. Aplicar salida V10 relativa y conjunta por separado a las 10:47, ejecutando desde 10:48, con prioridad H3.

**Trampa crítica.** `Study.pre` solo predice para la primera candidata. Si alguna hipótesis reordena, exigir predicciones congeladas para todas a las 10:31. Nunca reclasificar con información de 10:32.

**Faltantes.** Mantener respaldo original V11-R y V10→V9→H3. Registrar cobertura y motivo.

**Control falsable.** Cuatro hipótesis individuales y combinación, con y sin NVDA. Comparar contra V11-R/H3 sobre oportunidades idénticas, incluyendo vetos a cero. Exigir mejora neta pareada bajo costes y retraso adicional de una barra.

### Epicurus

**V12 — Salidas extraordinarias**

- **Regla causal:** al activar H3 (+1σ favorable desde 10:32), prolongar cinco minutos, una sola vez, si el beneficio liquidable neto es positivo y tanto volumen contractual como prima ejecutable presentan incrementos positivos crecientes durante tres minutos cerrados consecutivos. Timeout absoluto 11:32.
- **Hipótesis falsable:** mejora la expectativa neta frente a V4 sin empeorar el drawdown máximo fuera de muestra.
- **Sesgos:** anticipación intrabar, spreads, supervivencia de ganadoras y dependencia de NVDA.
- **Control:** factorial completo de cuatro hipótesis (16 combinaciones × dos universos), parámetros congelados y validación temporal.
- **Auditoría:** registrar σ disponible, timestamps, volumen, bid/ask, disparador, salida contrafactual V4 y diferencial neto por operación.

## Réplicas

### Faraday

**Objeción a B.** Duplicar contratos puede inflar el beneficio por exposición adicional, sin demostrar capacidad de graduar la convicción. El P75 con veinte observaciones resulta inestable y la profundidad visible no garantiza ejecución.

**Prueba mínima.** Comparar contra duplicación aleatoria con igual frecuencia, capital y restricciones de liquidez. Exigir mejora neta incremental por dólar arriesgado, bajo costes estresados, con y sin NVDA, intervalo mensual pareado positivo y corrección por las 16 máscaras.

### Harvey

**Objeción a D.** La aceleración de prima y volumen puede reflejar agotamiento, ampliación de horquilla o el propio disparo H3. Prolongar cinco minutos añade exposición a reversión y theta.

**Prueba mínima:** comparar D contra H3 original, prolongación incondicional y prolongaciones aleatorias de igual frecuencia. Usar barras cerradas, volumen incremental y prima midpoint, ejecutando al siguiente bid válido. Exigir mejora neta pareada bajo estrés, con y sin NVDA, sin deteriorar la cola adversa.

### Averroes

**Objeción a D.** La aceleración de prima puede reflejar rebote bid-ask y operaciones aisladas, especialmente en 0DTE ilíquidas. Exigir tres barras cerradas consecutivas, volumen contractual estrictamente creciente y aceleración positiva del punto medio, sin relleno. Congelar decisión al disparo, vender al primer bid válido cinco minutos después. Control mínimo frente a H3 y prolongación incondicional equivalente. Aceptar solo si mejora ambos netos, con y sin NVDA, bajo estrés de horquilla y latencia.

### Epicurus

Objeción a D: tres barras crecientes pueden reflejar expansión del spread o un último impulso agotado. Exigir aceleración positiva de prima ejecutable y volumen, con barras cerradas y ejecución posterior.

Prueba mínima: comparar las ocho parejas de máscaras idénticas salvo D, con y sin NVDA, fuera de muestra. Aceptar únicamente si mejora la expectativa neta incremental, con límite inferior del IC95% bootstrap por día positivo y sin deteriorar el drawdown máximo.

## Juez Locke

**Dictamen.** Recomiendo las 16 combinaciones, incluida V4. A ordena todas las candidatas por V11-R neto en días con elección V4 a las 10:31. Invalidación 10:32 implica cero, sin reselección. C combina veto V11-R y salida V10-R. D prolonga cinco minutos con aceleración del midpoint y volumen creciente en tres barras cerradas. Excluir NVDA antes de entrenar y ordenar, omitiendo días originalmente NVDA.

**Réplica.** B puede confundir exposición adicional con capacidad predictiva. Duplicar únicamente con pronóstico positivo superior al P75 de veinte observaciones anteriores, profundidad mínima de dos y orden limitada. Comparar contra duplicación aleatoria equivalente en frecuencia, capital y liquidez. Para cada factor, evaluar ocho contrastes pareados fuera de muestra. Exigir límite inferior simultáneo del 95% positivo para mejora neta por dólar arriesgado, remuestreando sesiones bajo costes estresados, con y sin NVDA.
