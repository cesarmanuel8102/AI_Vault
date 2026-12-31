## A

**A · Calibración residual del EV**

**Regla.** En cada reajuste trimestral, reunir los ocho trimestres anteriores con pronósticos históricos emitidos fuera de muestra desde 2022. Incluir todos los orígenes valorables con ejecución y cierre válidos, incluso EV negativo. Objetivo en USD por contrato, PnL realizado neto menos EV crudo calculado en t. Ajustar ridge estandarizada λ=0,1, intercepto libre, con EV, prima ask, horquilla monetaria, minutos restantes e indicadores de put y strangle. Mínimo 100 ejemplos. EV calibrado = EV crudo + residuo previsto. Sin cobertura, conservar crudo. Admitir únicamente EV calibrado positivo dentro de la unión original.

**Objeción.** Unas pocas ganancias extremas pueden dominar el ajuste y las operaciones ejecutables inducen selección.

**Salvaguarda.** Congelar coeficientes trimestralmente. Comparar ambos pronósticos sobre idénticos casos mediante MAE, sesgo y calibración por signo. Exigir mejora económica pareada bajo estrés frente a ambos controles, resistente sin mejor día diferencial y con confirmación inédita.

## B

**Regla B.** Predecir directamente el bid conjunto a +60 dividido por el ask conjunto en t. Ridge estandarizada λ=0,1, intercepto libre, mínimo 100 etiquetas históricas válidas y ocho trimestres anteriores con pronósticos fuera de muestra. Variables congeladas: dirección, magnitud prevista, probabilidad de movimiento ≥150 pb, IV ATM, cambio de IV previsto, logaritmo de minutos restantes, horquilla relativa y tipo de estructura. Entrenar incluyendo EV negativo. Combinar 50:50 el bid estimado y la revaloración estructural descontada media horquilla. Admitir si supera ask actual más comisiones completas. Sin cobertura, conservar valoración estructural.

**Objeción.** Primas pequeñas generan ratios extremos. Excluir salidas ilíquidas puede fabricar precisión.

**Salvaguarda.** Medir MAE en dólares contra bid observado, cobertura y errores por estructura. Comparar carteras completas contra V5-B y control amplio, incluyendo abstenciones. Rechazar sin mejora predictiva y económica estresada ajustada, resistente sin mejor día diferencial.

## C

**Regla C.** Especializar la corrección del EV neto por call, put y strangle. Cada trimestre, calcular residuos históricos realizados menos EV pronosticado, exclusivamente fuera de muestra, durante los ocho trimestres anteriores. Incluir todos los orígenes ejecutables, incluso EV negativo.

Para cada estructura con ≥50 observaciones y ≥6 meses distintos, aplicar:

\[
EV_C=EV+\frac{n}{n+100}(\bar r_{\text{estructura}}-\bar r_{\text{conjunto}})
\]

Sin cobertura, conservar EV. Admitir si EV corregido >0.

**Efecto propio.** Calcular residuos respecto al pronóstico histórico de cada brazo sin C, incluyendo A, B o AB según corresponda. Así C corrige únicamente diferencias específicas entre estructuras.

**Objeción.** Pocas ganancias extremas pueden dominar las medias; la mezcla temporal puede aparentar especialización.

**Salvaguarda.** Congelar contracción y cobertura. Contrastar ocho pares mensuales, error económico por estructura, estrés y exclusión del mejor día diferencial. Sin mejora robusta frente a ambas referencias, rechazar.

## D

**D — Corrección residual por régimen de volatilidad.** Mantener señal, instrumento y probabilidades. Clasificar cada origen según IV ATM superior o inferior a la mediana histórica de su horario, calculada con ocho trimestres anteriores. Sin IV válida, omitir D.

**Regla.** Para cada combinación sin D, conservar sus pronósticos económicos históricos emitidos fuera de entrenamiento. Calcular el error neto realizado menos EV previsto, incluyendo candidatos rechazados ejecutables. Añadir al EV actual la mitad de la diferencia entre error medio del régimen y error medio global del mismo vehículo. Exigir 50 observaciones por régimen y vehículo. Admitir únicamente EV corregido positivo.

**Objeción.** El régimen puede capturar composición, costes o sesgos ya corregidos por A/C.

**Salvaguarda.** Aplicar D al residuo posterior a A/C, nunca sumar correcciones independientes del mismo error. Medir ocho contrastes marginales, interacción factorial, MAE económico y neto estresado frente a ambas referencias. Rechazar sin mejora ajustada y resistente al mejor día.

## Árbitro

**Fallo previo vinculante V9.** Admitir dieciséis políticas. Reconstruir la unión en t, nunca seleccionarla por ejecuciones futuras. Mantener controles V5-B, C_media y EV crudo sobre la unión. Las 227 adicionales son exploratorias.

- **A.** Ridge del residuo neto realizado respecto al EV crudo, usando EV, prima y horquilla contemporáneos.
- **B.** Predecir bid conjunto +60 mediante ridge sobre IV, vencimiento, prima y movimiento previsto. Promediar 50:50 con valoración estructural antes de A.
- **C.** Corregir residuos por estructura, contracción n/(n+100), mínimo 50 casos.
- **D.** Corregir residuos restantes por volatilidad realizada superior al percentil 75 horario histórico. Centrar correcciones para evitar duplicidad.

Entrenar trimestralmente con ocho trimestres anteriores, etiquetas ejecutables y residuos secuenciales fuera de muestra. Sin cobertura, conservar etapa previa. Admitir EV positivo.

Rechazar sin mejora ajustada del error monetario y neto estresado frente a ambos controles, resistencia sin mejor día, riesgo no agravado y confirmación inédita.

## Resolución

**Aprobado con cuatro precisiones vinculantes.** B utilizará exclusivamente cambio de IV pronosticado en t. D centrará la corrección dentro de cada tipo, sin duplicar C. Congelar penalización ridge y conservar etapa previa ante cobertura insuficiente. La unión se determina antes de ejecutar, incluyendo rechazos posteriores como efectivo. Evaluar MAE sobre contratos comunes y beneficio sobre carteras completas. B puro será diagnóstico. Mantener multiplicidad, estrés, exclusión del mejor día y validación inédita.

Se adopta el bid en dólares por estructura en lugar del cociente con una prima pequeña. Se utiliza régimen de volatilidad realizada para D. Las reglas numéricas definitivas se fijan en PROTOCOLO.md.
