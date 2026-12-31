## 2 auditoría selector

**Objeción.** El selector heredado puede concentrar ventanas sin cruce y excluir movimientos aprovechables. Comparar únicamente operaciones ejecutadas introduce sesgo de liquidez futura.

**Control.** Reconstruir por trimestre el embudo completo de candidatas amplias, admitidas, rechazadas y compras ejecutables a +1 y +6. Comparar frecuencia de cruce, magnitud, duración, prima, horquilla y neto contrafactual a +60, estratificando por horario, estructura y régimen. Mantener compras fallidas como efectivo. Separar efecto de selección y ejecución mediante cohortes comparables, sin reinterpretar disponibilidad futura como señal.

## 1 predicción de cruces raros

**Objeción.** V24 registró 25 cruces entre 92 admitidas frente a 1.089/2.538 amplias. La selección altera la prevalencia. Reevaluar cada minuto puede aparentar anticipación si la barrera ya fue cruzada.

**Control.** Congelar barrera y horizonte al origen. En cada decisión estimar primer cruce pendiente condicionado a supervivencia, separando cruces ya observados. Comparar contra frecuencia histórica por minuto y selector, con igual peso por ventana. Exigir mejora en Brier, precisión-recall, calibración y neto estresado frente a +6.

## 3 variables locales y pesos dinámicos

**Objeción.** Seis observaciones por ventana inflan artificialmente la muestra. Los pesos dinámicos pueden capturar únicamente el reloj, especialmente si se duplican retornos de NVDA como en V24.

**Control.** Congelar retorno, volatilidad realizada, distancia al VWAP, horquilla y desequilibrio de tamaños. Ridge trimestral con interacciones variable × minuto, peso total uno por ventana. Comparar contra pendientes constantes con idéntico reloj, entrada única decidida en +5 y espera5. Exigir mejora estresada pareada, resistente al mejor día y replicada temporalmente.

## 4 ejecución y jerarquía económica

**Objeción.** Anticipar el cruce no garantiza rentabilidad. La entrada secuencial multiplica oportunidades de error y puede aparentar ventaja por abstención o liquidez futura.

**Control.** Congelar contratos al origen. En minutos 0–5 comprar al siguiente ask ante la primera esperanza neta positiva, sin reintento, o efectivo. Jerarquía mediante probabilidades condicionales de cruce, dirección y continuación multiplicadas por pagos históricos. Comparar con espera5 y decisión única en +5, cierre común +60. Descomponer cobertura, timing y selección contractual bajo estrés.

## Juez

**Autorizar V25.** Auditar primero selección, prevalencia y ejecución. Congelar barrera, contratos y horizonte. Predecir únicamente antes del primer cruce, con peso unitario por ventana y variables sin duplicados.

Primera esperanza neta positiva entre minutos 0–5, ejecución siguiente, sin reintentos. Separar magnitud y duración como diagnósticos.

**Rechazo.** Exigir mejora de Brier y precisión-recall frente a frecuencia condicionada, superioridad económica estresada frente a pesos estáticos, decisión única +5, espera5 y V24. Aplicar intervalos simultáneos mensuales, resistencia sin mejor jornada, drawdown no agravado y réplica temporal.
