# V11 · Debate previo de las salidas

**A · Deterioro temprano de la estructura**

En t+5, t+10 y t+15 calcular el PnL liquidable conjunto al bid, descontando prima efectivamente pagada y ambas comisiones. Si los tres valores son negativos y estrictamente decrecientes, ordenar salida completa en t+16, primera punta simultánea válida. Sin cobertura íntegra, conservar t+60. D solo puede extender posiciones supervivientes. Sin entrenamiento ni optimización.

**Fundamento.** V5-B ganó 4.886 USD en 103 operaciones. V10-C alcanzó 4.986 eliminando dos pérdidas, con intervalo incremental ajustado de −193 a +393 USD. A observa deterioro posterior a la compra, aunque podría liquidar recuperaciones rentables.

**Objeción a B.** La dirección favorable del subyacente puede coexistir con pérdidas por theta, contracción de IV y horquilla. En strangles tampoco existe tesis direccional única.

**Falsación.** Contrastar A separadamente sobre ambas bases, emparejando cada salida anticipada con su cierre ordinario. Exigir mejora estresada ajustada, resistente sin mejor día, sin agravar drawdown ni pérdida máxima.

**B · Confirmación del subyacente.** Mantener entradas V5-B y V10-C por separado. En t+15 calcular retorno desde el cierre t. Salir de calls si es ≤0 y puts si es ≥0. Para strangles, salir si el desplazamiento absoluto en puntos básicos es inferior a la mitad de la mediana prevista a 60 minutos, siguiendo escalado de raíz temporal. Sin datos completos, conservar posición. Ejecutar al bid conjunto t+16 o primera punta válida posterior. Sin reentrada.

**Objeción a D.** Prolongar ganadoras puede devolver beneficios por reversión, caída de IV y theta. Exigir comparación emparejada contra liquidación ordinaria de las mismas estructuras.

**Falsación.** V5-B ganó 4.886 USD en 103 operaciones. V10-C añadió 100 USD eliminando dos, con intervalo ajustado [−193,+393]. Exigir mejora marginal estresada ajustada, sin mejor día diferencial ni deterioro del drawdown. Separar pérdidas recortadas, recuperaciones sacrificadas y costes adicionales.

**C · Persistencia de volatilidad.** V5-B ganó 4.886 USD. V10-C alcanzó 4.986, pero su incremento ajustado abarca −193 a +393 USD. Conviene evaluar información posterior a la entrada.

**Regla.** En t+15 calcular volatilidad realizada como raíz de la suma de cuadrados de los quince retornos logarítmicos de minuto, antes y después del origen. Comparar también IV ATM del mismo contrato y vencimiento, normalizada por tiempo restante. Si ambas disminuyen estrictamente, liquidar la estructura completa al bid en t+16. Sin cobertura, mantener t+60. Aplicar a calls, puts y strangles.

**Objeción a B.** Confirmar dirección ignora que una opción puede perder pese al desplazamiento favorable por contracción de IV. En strangles carece de dirección inicial inequívoca.

**Falsación.** Comparar contra V5-B, V10-C y salida incondicional t+16. Separar pérdidas reducidas y ganancias truncadas. Rechazar sin ventaja estresada ajustada, resistente al mejor día diferencial y sin deteriorar drawdown.

**D — Persistencia del beneficio liquidable.** V5-B obtuvo 4.886 USD en 103 operaciones. V10-C añadió 100 USD eliminando dos pérdidas, con intervalo ajustado de −193 a +393 USD. Conviene investigar cuánto beneficio adicional conservan las ganadoras.

**Regla.** Cualquier veto en +15 obliga a liquidar desde +16. En las restantes, calcular beneficio neto liquidable al bid conjunto, incluidas comisiones. En +59 extender únicamente si el beneficio actual supera la mediana de +45 a +59, esta supera la mediana de +30 a +44 y ambas son positivas. Exigir cotizaciones completas y +90 anterior al cierre. En otro caso, mantener +60. Sin reajustes posteriores.

**Objeción a B.** Confirmar dirección del subyacente puede coexistir con pérdidas por theta y contracción de IV.

**Falsación.** Comparar +60 y +90 sobre idénticas entradas de ambas referencias. Medir ganancias devueltas y ocho efectos marginales. Rechazar sin mejora estresada ajustada, resistente al mejor día y sin mayor drawdown.

## Juez

**Fallo previo vinculante V11.** Aprobar dieciséis políticas sobre V5-B y V10-C separadamente, congelando entradas, contratos y costes. Contraste principal ABCD frente a cada base y efectivo.

- **A.** Exigir beneficios liquidables netos al bid conjunto estrictamente negativos y decrecientes en +5, +10 y +15.
- **B.** En +15, salir de calls con retorno ≤0, puts con retorno ≥0 y strangles con movimiento absoluto inferior a media mediana prevista.
- **C.** Exigir caída simultánea estricta de volatilidad realizada y de IV. Comparar quince retornos logarítmicos consecutivos anteriores y posteriores al origen mediante raíz de suma cuadrática. Usar `W.iv` normalizada sobre pareja ATM original, idéntico strike y vencimiento, en t y +15.
- **D.** Solo supervivientes. Exigir PnL(+59) > mediana(+45…+59) > mediana(+30…+44) > 0. Extender hasta +90 si precede al cierre.

Cualquier veto activa salida desde +16. Datos incompletos desactivan exclusivamente su regla. Exigir puntas simultáneas, sin reentrada.

Controles fijos +16, +60 y +90 factible. Distinguir protección de recuperación sacrificada. Exigir mejora marginal estresada simultánea al 95 %, sin mejor día diferencial, riesgo no agravado y confirmación inédita.
