# V26 NVDA · antes de QC
**Autorizar V26.** Principal H1+H2+H3+H4, 16 combinaciones, selector inalterado y referencia espera5.

H1 reconstruirá pagos +6 sobre todas las candidatas históricas, incluidos cruces tempranos y compras fallidas. Máximo único, referencia ante empate o insuficiencia.

H2 comparará ambas entradas sobre idénticas ventanas supervivientes al minuto actual. Exigir diferencial y pago inmediato positivos. Sin anticipación, comprar +6.

H3 utilizará idéntica tabla de pagos para probabilidades originales y actuales. Exigir deterioro estricto y doble pronóstico negativo. Reconocer su redundancia estructural en compras anticipadas por H2.

H4 según propuesta, con diferencial neto ejecutable, entrenamiento trimestral y primera venta irrevocable. Sin soporte, +60.

**Objeción decisiva.** La selección histórica por supervivencia y los cambios de cobertura pueden fabricar ventajas aparentes.

**Rechazo.** Exigir mejora estresada frente a espera5, V24 y V25, límites inferiores simultáneos del 95 %, resistencia sin mejor jornada, drawdown no agravado y réplica temporal. Medir ocho efectos marginales por hipótesis, exposición y cobertura.

**Objeción.** V25 estima pagos de +6 únicamente entre ventanas que alcanzaron +5 sin cruzar la barrera. Aplicarlos al origen introduce sesgo de supervivencia y excluye movimientos tempranos potencialmente decisivos.

**Regla.** Reconstruir pagos +6→+60 en todas las candidatas amplias anteriores, incluidos cruces tempranos y compras fallidas como efectivo. Ocho trimestres previos, 30 casos mínimos por estructura y variante, diez pseudocasos. Ponderar por probabilidades dinámicas al origen. Elegir máximo único entre contratos admisibles, conservando referencia ante empate o soporte insuficiente. Sin sustitución.

**Falsación.** Comparar H1 aislada con espera5 y sus ocho contrastes marginales, separando cobertura, prima, delta y gamma. Descartar si desaparece la ventaja estresada sin mejor jornada, aumenta drawdown o falla la réplica temporal.

**Objeción.** V25 estima pagos por minuto únicamente mientras sobrevive la barrera. Comparar directamente sus tablas introduce selección histórica distinta entre comprar ahora y esperar. Además, mejorar el pronóstico de cruce no garantiza comprar más barato.

**Regla.** En cada j=0…4 anterior al cruce, estimar ambos pagos sobre idénticas ventanas históricas supervivientes hasta j, incluyendo las que cruzaron después antes de +6. Mismo contrato congelado, distribución actual, ocho trimestres anteriores, mínimo 30 pares. Anticipar al primer diferencial estrictamente positivo con pago inmediato positivo. Sin soporte o cruce, conservar +6. Compra fallida implica efectivo definitivo.

**Falsación.** Comparar cada combinación con su equivalente sin H2. Separar ahorro de prima entre compras comunes y efecto cobertura. Rechazar sin ventaja estresada, resistencia sin mejor día y réplica temporal.

**Objeción.** V25 perdió 3.885 USD por cobertura frente a espera5. El deterioro estimado puede reflejar únicamente el reloj. Además, H2 exige esperanza positiva al anticipar, por lo que H3 nunca vetará esas compras.

**Regla.** Congelar al origen los pagos históricos por clase, contrato y minuto. En la decisión j, valorar la misma compra j+1 con probabilidades originales y actuales. Vetar únicamente si la esperanza dinámica disminuye estrictamente y tanto dinámica como prior actuales son negativos. Sin soporte o tras cruce, conservar la compra prevista.

**Prueba.** Comparar los ocho pares con y sin H3, manteniendo contrato, entrada y salida contrafactuales. Separar pérdidas evitadas y ganancias sacrificadas.

**Muerte.** Rechazar sin ventaja estresada simultánea frente al equivalente sin veto, resistente al mejor día y replicada temporalmente.

**H4.** El deterioro puede anticipar recuperación y cristalizar pérdidas. V25 predice cruces desde el origen, insuficientes para justificar una venta posterior.

Desde +11 hasta +58, vender al siguiente bid válido si simultáneamente caen bid y medio frente a cinco minutos antes, retrocede NVDA favorablemente orientada (invertir puts, distancia absoluta logarítmica al origen para strangles) y ridge predice negativo el diferencial bid +60 menos bid siguiente. Entrenar trimestralmente con ocho trimestres amplios previos, mínimo 100 ventanas, peso unitario por ventana, reloj e interacciones con esos cambios. Sin soporte, conservar +60.

**Falsación.** Comparar cada combinación con y sin H4 y contra deterioro sin modelo, mismas compras. Descartar si no mejora neto estresado con banda simultánea positiva, sin mejor jornada y réplica temporal.

## Especificación de ejecución

Las cuatro reglas son los bits 1,2,4,8. Comparar 0 a 15, 15 primario. Extra 16 V24, 17 V25, 18 salida por deterioro sin modelo sobre espera5, 19 efectivo. Mismas 148 ventanas y referencia, horarios y tramos de V25. Una unidad, un intento. Controles íntegros, sin cambiar V25. Coste base y estrés heredados. H1 requiere todas las tablas. H2 y H3 probabilidades de V25 en tiempo real, sin actuar si falta vector o después del primer cruce. H3 compara al mismo reloj con idéntica tabla. H4 ridge 0,1 con variables estandarizadas, reloj, cambios de bid y medio en USD y retorno logarítmico orientado de cinco minutos, e interacciones con reloj sobre estados deteriorados, agrupando contratos y dando peso total uno por ventana. Variable dependiente bid de salida normal menos bid de salida anticipada, comisiones idénticas. Sin datos completos no se inventan precios. Ejecución desde el minuto siguiente a decidir. Sin entrenamiento de la política con datos del trimestre en curso. 

Contrastes simultáneos por tramo sobre diferencia de neto estresado en USD, 30.000 remuestreos de meses incluyendo vacíos, banda máxima absoluta sobre 32 marginales, combinación principal frente a tres controles y H4 frente a deterioro simple. Además desglose sobre comunes y diferentes y peor DD de saldo cerrado con 10.000 USD por tramo. Uso repetido, sin OOS virgen. No adoptar ganadores alternativos tras mirar.
