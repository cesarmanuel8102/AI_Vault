**A · Primer disparo causal.** Congelar en t las ventanas admitidas por V13-A sobre V10-C, antes de conocer el fill original. Mantener contrato, estructura y presupuesto. Puntuar cada minuto hasta +15 con datos contemporáneos. Primer EV neto estrictamente positivo y liquidez válida activa compra al ask siguiente. Si falla, efectivo definitivo. Sin modelo, conservar entrada original. Cerrar a +60 desde el disparo.

Entrenar ridge trimestral λ=0,1 con ocho trimestres anteriores, mínimo 100 ventanas, etiquetas ejecutables por minuto y peso total unitario por ventana. No exigir rejillas futuras completas.

**Objeción a B.** Las interacciones pueden memorizar trayectorias correlacionadas. V13-D rechazó las 75 candidatas cubiertas. Multiplicar minutos no multiplica observaciones independientes.

**Falsación.** Comparar contra V13-A, ridge solo en t y escaneo con cierre fijo desde origen, aislando desplazamiento de venta. Exigir mejora estresada ajustada, resistente sin mejor día, sin agravar drawdown ni sacrificar desproporcionadamente grandes ganadoras.

**B · Patrón no lineal.** Mantener ridge λ=0,1 y añadir cuatro interacciones prefijadas entre variables estandarizadas contemporáneas:

- Retorno NVDA orientado a 15 minutos × desequilibrio de volumen.
- Fortaleza relativa frente a SMH × retorno orientado.
- Volatilidad realizada × IV.
- Extrínseco relativo × tiempo restante.

Para strangles usar desplazamiento absoluto y orientar por el movimiento observado. Recalcular en cada minuto permitido. Entrenar con ocho trimestres anteriores, mínimo 100 ventanas distintas, ponderando cada ventana por igual. Objetivo neto ejecutable desde cada señal. Sin modelo, conservar referencia.

**Objeción a A.** V13-D rechazó las 75 candidatas cubiertas y obtuvo AUC 0,532. Escanear dieciséis veces puede convertir ruido correlacionado en disparos aparentemente favorables. Comparar también contra ridge sin interacciones y espera fija, separando desplazamiento de compra y venta.

**Falsación.** Exigir menor MAE y mejora estresada marginal ajustada, sin mejor día diferencial ni mayor drawdown.

**C · Evolución multiescala.** En cada instante elegible s, calcular sobre cierres reales anteriores de 5, 10, 15 y 30 minutos:

- Retorno de NVDA orientado por estructura, absoluto para strangle.
- Retorno relativo frente a SMH con igual orientación.
- Volatilidad realizada mediante raíz de suma de retornos logarítmicos cuadrados.
- Volumen firmado por variación del cierre dividido por volumen total.

Añadir estas 16 variables al ridge común. Estandarizar exclusivamente con entrenamiento trimestral anterior. Etiquetar cada s mediante ask de s+1 y bid de s+60. Ponderar cada ventana histórica por igual, evitando multiplicar su influencia por dieciséis.

**Objeción a A.** El primer disparo positivo puede seleccionar ruido al repetir evaluaciones. V13-D obtuvo AUC 0,532 pese a disponer de información contextual.

**Falsación.** Comparar C contra idéntico escaneo sin C y cierre adicional fijo t+60 para aislar la entrada. Exigir mejora estresada ajustada sin depender del mejor día.

**D — Agotamiento económico.** V13 obtuvo AUC 0,549 frente a la espera mediana y 0,490 para identificar el mejor cuartil. Propongo aprender directamente el valor incremental de prolongar.

En +59 relativo a la señal elegida, calcular beneficio liquidable sobre desembolso en +15, +30, +45 y +59, retroceso desde el máximo liquidable observado, cambio de pendiente del beneficio y horquilla relativa conjunta.

Entrenar ridge estandarizada λ=0,1 por trimestre, con ocho trimestres anteriores y mínimo 100 ejemplos completos. Objetivo en USD: neto +75 menos neto +60, mismas patas y entrada. Extender en sombra únicamente si predicción positiva, cobertura completa y calendario compatible. Mantener +60 como ejecución principal.

**Objeción a A.** Dieciséis oportunidades correlacionadas aumentan falsos positivos y confunden selección de entrada con desplazamiento de salida.

**Falsación.** Comparar contra +60 y +75 incondicionales. Exigir mejora estresada ajustada, sin mejor día ni deterioro del drawdown.

**Fallo previo vinculante V14.** Admitir quince combinaciones sobre V13-A de V10-C, referencia intacta. Congelar candidatas en t antes del fill. Sin sustituciones.

- **A.** Escanear t…t+15. Primer EV positivo con liquidez válida, compra al ask siguiente. Fallo definitivo. Sin A, evaluar exclusivamente t.
- **B.** Incorporar las cuatro interacciones propuestas, sin selección posterior.
- **C.** Incorporar dieciséis variables multiescala prefijadas. Evitar duplicar columnas comunes.
- **D.** Exclusivamente en sombra. En s+59 pronosticar incremento neto +75 menos +60. Extender si positivo, con cobertura y calendario compatibles.

Ridge trimestral λ=0,1, ocho trimestres anteriores, mínimo cien ventanas distintas, incluyendo candidatas históricas rechazadas ejecutables. Peso unitario por ventana. Sin modelo, conservar referencia. Etiquetas individuales, sin exigir rejillas futuras completas.

**Controles:** ridge común solo en t, espera fija +15, escaneo con cierre t+60, cierre s+60 y extensión incondicional s+75.

**Contraste principal:** ABC frente a V13-A. ABCD será diagnóstico separado. Los minutos correlacionados no multiplican evidencia.

Exigir menor MAE, mejora estresada ajustada al 95 % por bloques mensuales, resistencia sin mejor día, riesgo no agravado y confirmación inédita.
