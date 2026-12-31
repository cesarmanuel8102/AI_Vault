**Regla.** Conservar señales, dirección y filtros V5-B. En t comparar ATM, ITM y OTM adyacentes del mismo lado, o strangles simétricos a uno y dos pasos. Exigir EV positivo por revaloración completa y liquidez V6. Elegir máximo de

\[
\frac{\frac12\Gamma_{\$}E[(\Delta S)^2]+\Theta_{60,\$}-costes}{prima_{\text{ask},\$}}
\]

con gamma por dólar de movimiento al cuadrado, theta firmado, distribución V5-B y costes de ida y vuelta desde el medio. Empate favorece original. Un contrato por pata, sin sustitución.

**Crítica.** Una prima pequeña infla el cociente. Gamma local aproxima mal saltos y vencimientos próximos. V6 atribuyó prácticamente 605 USD de diferencia entre verticales equivalentes a horquillas.

**Medición.** Ocho pares marginales, PnL absoluto, retorno por prima, delta nocional, gamma, vega y costes.

**Muerte.** Rechazar sin incremento significativo estresado, positivo sin mejor día, sin agravar drawdown ni peor pérdida y con confirmación inédita.

**Regla B.** En cada origen t calcular retornos logarítmicos consecutivos de tres minutos, \(r_1=\ln(P_{t-3}/P_{t-6})\), \(r_2=\ln(P_t/P_{t-3})\). Confirmar call si \(r_2>\max(0,r_1)\), put si \(r_2<\min(0,r_1)\), strangle si \(|r_2|>|r_1|\). Exigir siete cierres reales consecutivos. Ante faltantes conservar V5-B. Decidir en t, ejecutar en t+1 sin sustitución.

**Crítica.** La aceleración puede señalar agotamiento o primas ya encarecidas. V6-B sacrificó 5.526 USD para evitar pérdidas de 2.224. Mejorar acierto puede destruir convexidad.

**Medición.** Sobre las 35 calls, 38 puts y 30 strangles originales, separar ganancias sacrificadas, pérdidas evitadas, desplazamiento posterior y expansión absoluta. Comparar ocho pares marginales por meses.

**Muerte.** Rechazar sin mejora estresada ajustada por multiplicidad, resistencia sin mejor día diferencial, drawdown no agravado y confirmación inédita.

**Regla C.** Congelar señal, dirección y estructura de V5-B en t. Para cada intervalo de DTE naturales (0, 1–3, 4–7, 8–14), reservar en t−2 el vencimiento listado más próximo y strikes equivalentes por posición relativa al ATM. Revalidar ATM en t. Elegir máximo EV neto positivo sobre desembolso, IV constante por pata, desempate menor DTE. Un contrato por pata, máximo USD 1.000. Ejecutar en t+1 sin sustitución, liquidar en t+60.

**Crítica.** Diferentes vencimientos alteran gamma, theta, exposición y liquidez. V6 mostró que las horquillas explicaban prácticamente los 605 USD de ventaja entre verticales equivalentes.

**Medición.** Cuatro controles mecánicos por vencimiento, sin seleccionar retrospectivamente. Comparar operaciones conjuntamente ejecutables y carteras completas, separando abstenciones, costes y exposición.

**Muerte.** Rechazar sin mejora marginal ajustada bajo estrés en ocho pares, resistente al mejor día diferencial, sin agravar drawdown ni pérdida extrema.

**D — Persistencia de aceleración del subyacente.** V5-B ganó 4.886 USD con 103 operaciones y 44,66 % de acierto. Interesa prolongar ganancias excepcionales sin alterar entradas.

**Regla.** Decidir en t+59. Calcular tres retornos consecutivos de NVDA de cinco minutos desde t+44. Orientarlos según call (+), put (−) o desplazamiento acumulado desde el origen para strangles. Exigir 0 < r₁ < r₂ < r₃ y beneficio liquidable positivo al bid conjunto tras comisiones. Extender hasta t+90, sin protección intermedia. Datos incompletos, desplazamiento nulo en strangle o cierre incompatible mantienen t+60.

**Crítica.** La aceleración puede preceder agotamiento. Theta y contracción de IV pueden destruir ganancias incluso acertando dirección.

**Medición y muerte.** Comparar cierres contrafactuales +60/+90, ganancias devueltas, pérdidas sobrevenidas y ocho efectos marginales. Rechazar sin mejora estresada ajustada al 95 %, resistente al mejor día, o si empeoran drawdown o pérdida extrema.

**Fallo vinculante V7.** Admitir dieciséis políticas tras reproducir íntegramente V5-B. Contraste principal ABCD frente a V5-B y efectivo.

- **A.** Seleccionar strike por vencimiento con IV prevista, EV positivo y cociente gamma–theta propuesto. Empate favorece original. Auditar distorsión por primas pequeñas.
- **B.** Aplicar aceleración según panel, siete cierres reales. Sin datos, conservar decisión previa.
- **C.** Comparar ganadores de A mediante IV constante, incluso en AC. Maximizar EV neto positivo sobre desembolso. Desempatar por menor vencimiento. Exigir cuatro controles mecánicos, C restringido al vencimiento original y C con IV prevista.
- **D.** Autorizar extensión exclusivamente con aceleración estrictamente creciente, beneficio liquidable positivo y horizonte compatible. Decidir en +59.

Congelar selección antes de ejecutar, sin sustitución. Mantener límites de capital. Separar selección, abstención, exposición y fricción. La aceleración puede anticipar agotamiento.

Exigir ocho contrastes marginales mensuales emparejados, mejora estresada ajustada al 95 %, resistencia sin mejor día, drawdown y pérdida extrema no agravados, y confirmación inédita.
