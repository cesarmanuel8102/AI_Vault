## A
**Defensa.** A compara directamente el beneficio esperado del contrato elegido con su coste ejecutable. El straddle aproxima movimiento bilateral, aunque se compre una sola pata.

**Refutación.** IV constante ignora cambios de volatilidad y sonrisa. La independencia entre signo y magnitud puede sobrevalorar puts. V2 trunca magnitudes en 400 pb.

**Regla congelada.** Mantener umbrales direccionales V2. Revalorizar a 60 minutos con IV inicial por pata. Exigir esperanza positiva descontando ask, media horquilla de salida y ambas comisiones. Sin IV válida, abstenerse.

**Veto.** Rechazar sin mejora marginal robusta bajo estrés, sin mejor día y sin agravar drawdown.

## B
**Defensa.** B puede explotar asimetrías bajistas si las puts capturan movimientos más rápidos que compensan su prima.

**Refutación.** Elegir puts tras observar 77 operaciones introduce selección retrospectiva. El resultado puede depender de pocas caídas extremas o del régimen de NVDA.

**Regla congelada.** Mantener umbrales V2. Admitir puts con p(subida)<0,45. Cancelar calls sin invertirlas ni convertirlas en strangles. Registrar separadamente llamadas descartadas, efectivo y sustituciones de C.

**Veto.** Rechazar B si su mejora marginal ajustada por multiplicidad desaparece bajo estrés, excluyendo el mejor día o en fechas inéditas, o agrava el drawdown.

## C
**Defensa.** C permite comprobar si la ventaja sobrevive fuera de NVDA y aprovechar ventanas ociosas sin aumentar capital.

**Refutación.** AMD, TSLA y META comparten exposición tecnológica. Más operaciones pueden incrementar beneficios por exposición, sin demostrar transferencia predictiva.

**Regla.** Entrenar especialistas independientes con idénticas ventanas y variables disponibles al origen. Priorizar NVDA. Si queda libre, elegir mayor |p−0,5| entre suplentes elegibles, desempate alfabético, sin reemplazar ejecuciones fallidas. Informar réplicas individuales y cartera.

**Veto.** Rechazar adopción si el incremento desaparece bajo estrés, excluyendo el mejor suplente, agrava drawdown o carece de confirmación prospectiva.

## D
**Defensa.** El strangle permite capturar movimientos amplios sin acertar dirección.

**Refutación.** Dos horquillas, cuatro comisiones, pérdida temporal y volatilidad implícita variable pueden consumir la ventaja. La distribución V2 truncada al 4 % infravalora las colas.

**Regla congelada.** Solo con 0,45≤p≤0,55, comprar call y put OTM adyacentes del mismo vencimiento si esperanza neta positiva, incluso sin A. Congelar strikes al origen. Exigir ambas puntas válidas simultáneas y tamaño suficiente. Entrada indivisible a +1, salida conjunta desde +60, sin sustitución.

**Veto.** Rechazar si la mejora marginal desaparece bajo estrés o aumenta drawdown.

## Dictamen previo
**Fallo previo vinculante V3**

Congelar V2 H1+H2+H3, 3.730 orígenes, dieciséis políticas, capital único y reloj original. Contraste principal ABCD frente a V2 y efectivo.

- **A.** Sustituir veto implícito por esperanza neta positiva por estructura, IV constante por pata y costes completos. Sin IV válida, abstenerse.
- **B.** Admitir únicamente puts direccionales con p<0,45. Cancelar calls sin reinterpretarlas como indecisión.
- **C.** Especialistas independientes, generalista común y factores adaptados según propuesta. Prioridad NVDA, después máxima confianza absoluta y desempate alfabético. Sin reemplazar fallos. Reportar réplicas separadas.
- **D.** Strangle exclusivamente con 0,45≤p≤0,55 y esperanza positiva. Sin A, exigir además veto implícito superado. Ejecución indivisible.

Corregir multiplicidad mediante bloques mensuales emparejados. Exigir mejora marginal bajo estrés, sin mejor día, drawdown no agravado y confirmación inédita. Separar transferencia predictiva de mayor exposición.
