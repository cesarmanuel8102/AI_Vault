# Revisión adversarial de 2022–2026 y 2019–2021

**Veredicto: rechazar A como mejora generalizable.** En 2022–26 cubrió 92 de 94 decisiones de compra. Sobre 83 comparables mejoró el acierto equilibrado del 55,29 % al 61,99 %, pero el Brier agregado empeoró de 0,24490 a 0,24505. Ganó 2.582 USD frente a 2.806 del núcleo y 5.107 de V13-A.

Retirar vega de AB mejoró el neto en 207 USD recientes y 75 antiguos. Retirar desplazamiento mejoró ambos en 223 y 290 USD. Evidencia descriptiva, insuficiente para seleccionar variables.

**Objeción a B.** Su acierto equilibrado del 61,27 % reciente cae al 49,34 % antiguo. La secuencia tampoco demuestra transferencia.

**Veredicto: B no generaliza.** En 2022–26, el acierto equilibrado de compra mejora del 55,29 % al 65,61 % sobre 83/94 ventanas, pero empeora el Brier. En 2019–21, apenas cubre 12/21 compras y acierta equilibradamente el 33,33 %.

El efecto económico marginal medio de B pasa de +130,63 USD a −178,75 USD. Retirar la pendiente de la prima de AB cuesta 59 USD recientes, pero recupera 258 antiguos.

**Objeción a C.** Los vecinos elevan el acierto equilibrado de BC al 62,43 % reciente, pero el Brier empeora frente al núcleo en ambas cohortes descartadas. La similitud histórica no demuestra transferencia.

**Veredicto: rechazar C como mejora generalizable.** Su aportación marginal media en ocho pares fue +116,88 USD en 2022–26 y −69,25 en 2019–21. En las ventanas descartadas también cambia de signo: +734,25 frente a −584,38 USD.

El vecino más próximo entre resultados opuestos acertó 122/267 decisiones recientes y 26/47 antiguas. La cobertura es insuficiente para establecer estabilidad.

**Objeción a B.** BC eleva el acierto equilibrado reciente al 62,43 %, pero alcanza solo 54,59 % entre descartadas. La secuencia aporta información condicionada a la selección. Su transferencia económica sigue sin demostrarse. Ninguna variante reciente supera esperar cinco minutos.

**Veredicto: D amortigua errores, pero no demuestra generalización.** Añadir D a ABC recupera 1.516 USD en 2022–26 y 108 en 2019–21. Sin embargo, ABCD queda 687 USD por debajo de V13-A recientemente y pierde 759 USD anteriormente.

En +75, ABCD no recomienda ninguna extensión entre 92 casos recientes y falla su única recomendación entre 19 antiguos. Su Brier permanece idéntico al de ABC.

**Objeción a A.** Las griegas no acreditan información incremental estable. Retirar vega de AB mejora el neto en ambos periodos, 207 y 75 USD respectivamente.

Con solo 21 ventanas antiguas, conservaría V13-A y exigiría validación prospectiva.

## Juez tras los tres tramos

**Fallo definitivo V16. Rechazar adopción.** ABCD obtiene 4.420 USD frente a 5.107 de V13-A y 5.721 de espera fija. En ANT pierde 759 USD y en HIST3 pierde 199. Ninguna variante acredita superioridad económica ajustada.

**Prioridad predictiva:** el núcleo común de estructura, horario, prima y horquilla relativa. En descartadas alcanza aciertos equilibrados del 55,35 %, 57,04 % y 53,12 %. Es la evidencia descriptiva más consistente, todavía sin traducción rentable.

A merece investigación secundaria por su aporte económico marginal positivo en los tres periodos. B, C y D carecen de estabilidad transversal. Las ablaciones de vega y desplazamiento invierten su resultado en HIST3.

**Muestra recomendada:** utilizar las 4.629 ventanas descartadas para estudiar transferencia, separadas de las 148 admitidas. Validar cronológicamente por decisión y estructura, agrupando por jornada. Documentar cobertura incompleta histórica. Mantener V13-A hasta confirmación prospectiva inédita.

Nota de verificación. En el código, el núcleo común incluye tipo, franja horaria, minutos al vencimiento y prima relativa al subyacente. La horquilla relativa se incorpora en A, no en el núcleo. Esta precisión corrige la descripción del juez.
