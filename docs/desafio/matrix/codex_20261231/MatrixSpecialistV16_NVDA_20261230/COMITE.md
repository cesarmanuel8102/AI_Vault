**A · Huella instantánea.** Congelar seis variables por estructura en cada decisión, usando exclusivamente información contemporánea:

- Delta monetaria absoluta sobre prima.
- Gamma monetaria para movimiento del 1 % sobre prima.
- Vega por punto de IV sobre prima.
- Theta de quince minutos sobre prima.
- Horquilla conjunta relativa.
- Desplazamiento absoluto de NVDA en quince minutos dividido por movimiento implícito equivalente.

Usar prima al medio, multiplicador 100 y griegas agregadas por pata. Verificar unidades mediante diferencias finitas, vencimiento, frescura, tamaños e IV válida. Estandarizar con entrenamiento trimestral anterior. Sin cobertura, conservar control.

**Regla.** Logística ridge por decisión, λ=0,1, mínimo 100 ventanas y 20 ejemplos por clase. Cambiar únicamente con probabilidad superior a 0,50.

**Objeción a C.** Buscar vecinos opuestos en seis dimensiones puede fabricar similitud. Las 94 entradas originales y 91 comparaciones sin empate difícilmente acreditan variables óptimas. Exigir transferencia separada, acierto equilibrado y neto estresado incremental.

**B · Secuencia causal.** En cada decisión calcular tres retornos logarítmicos consecutivos de cinco minutos de NVDA y del precio medio de la estructura congelada. Orientar NVDA por call, put o desplazamiento absoluto del strangle. Añadir únicamente cuatro variables: pendiente y número de tramos favorables de cada serie. Exigir barras completas y suscripción anticipada suficiente. Sin cobertura conservar referencia.

Entrenar logística ridge trimestral separada por decisión, ocho trimestres anteriores, objetivo binario de mejora ejecutable frente a la alternativa fija. Cambiar únicamente con probabilidad superior a 0,5.

**Objeción a C.** Forzar vecinos con resultados opuestos altera las frecuencias naturales y puede fabricar discriminación.

**Suficiencia.** Las 94 entradas no permiten declarar variables óptimas. V15-B acertó 34/63 cambios y perdió 757 USD. Exigir transferencia, mejora de acierto ajustada, cobertura y ausencia de deterioro económico bajo estrés. Separar decisiones correlacionadas por ventana.

**C · Vecinos contrastivos.** Para cada decisión, etiquetar si cambiar supera estrictamente la alternativa de referencia tras costes. Ajustar trimestralmente con ocho trimestres anteriores y precios ejecutables de ambas alternativas. Estandarizar variables disponibles al decidir. Seleccionar los 30 vecinos euclídeos más próximos de igual estructura y decisión, mínimo 100 ejemplos históricos. Estimar probabilidad local de mejora y promediarla 50:50 con la logística común. Cambiar únicamente si supera 0,50. Sin cobertura, conservar el clasificador común.

**Contraste.** Registrar distancia al vecino favorable y desfavorable más próximo. Medir Brier, acierto y transferencia separadamente en ventanas admitidas y descartadas, sin mezclar cohortes.

**Objeción a A.** Más griegas y variables correlacionadas pueden dominar artificialmente las distancias. Ninguna selección garantiza optimalidad.

**Falsación.** V15-C acertó seis de doce cambios y perdió 1.055 USD. Exigir mejora predictiva y económica ajustada, resistente a jornadas extremas.

**D — Decidir únicamente con evidencia suficiente.** Entrenar trimestralmente una logística ridge por decisión, con ocho trimestres anteriores, todas las ventanas ejecutables y etiquetas binarias de mejora neta frente a la acción de referencia. Una observación por ventana y decisión. Variables comunes: estructura, horario, prima y horquilla relativas.

D exige que el límite inferior del 95 % de la probabilidad estimada, mediante remuestreo mensual del entrenamiento, supere 0,50. Sin evidencia, comprar inmediatamente o mantener +60. Primera salida irrevocable. Comparar también contra espera fija.

**Objeción a C.** Vecinos parecidos con resultados opuestos pueden revelar incertidumbre irreducible. Más observaciones correlacionadas no garantizan representatividad ni variables óptimas.

**Validación.** V15-D empeoró 17 de 22 extensiones. Las 94 entradas originales son insuficientes para atribuir robustez a subgrupos. Exigir mejora de acierto y neto estresado ajustado, sin peor drawdown. Separar transferencia a descartadas y replicación temporal inédita.

**Fallo previo vinculante V16.** Aprobar dieciséis políticas, incluida logística común sin factores. Referencias V13-A y demora fija +6, ambas con salida +60.

Cuatro clasificadores independientes. En t decidir +1/+6; en +29, +44 y +59 comparar +30, +45 y +75 respectivamente contra +60. Primera salida irrevocable. Etiqueta positiva únicamente si cambiar mejora estrictamente el neto ejecutable.

- **A.** Seis variables propuestas, verificando griegas y eliminando duplicidades con variables comunes.
- **B.** Cuatro descriptores secuenciales. Suscripción anticipada, estructura idéntica y barras completas.
- **C.** Treinta vecinos naturales de igual estructura, mínimo cien ejemplos. Mezcla 50:50 con logística. Sin cobertura, conservar logística.
- **D.** Cien remuestreos mensuales compartidos, vecinos fijos reponderados. Mínimo doce meses. Exigir percentil quinto superior a 0,50.

Logística ridge trimestral λ=0,1, ocho trimestres anteriores, mínimo cien ventanas y veinte ejemplos por clase. Sin modelo, mantener referencia.

Separar 2015–2018, 2019–2021 y 2022–2026. Descartadas como contraste independiente de selección. Ablaciones individuales de A/B y bloque alternativo prefijado de retornos relativos, volumen y VWAP aproximado.

Exigir Brier y acierto equilibrado incrementales, mejora económica estresada ajustada al 95 %, resistencia sin mejor día, riesgo no agravado y confirmación prospectiva.
