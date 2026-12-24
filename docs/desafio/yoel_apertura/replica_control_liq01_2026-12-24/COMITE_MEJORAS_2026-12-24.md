# Comité expandido — mejoras Yoel tras réplica/LIQ-01, 2026-12-24

Base verificada: control 2026 neto −USD 98.934,02 (143 entradas); LIQ-01 spread 10 % neto −USD 16.665,76 (31 entradas, win 50 %, DD 20,6 %, esperanza −USD 537,61/entrada); señal al punto medio +USD 1.127,50 teórico, coste de horquilla USD 94.430,50. Informe SHA 9b6aabcc.

Pregunta: ¿qué mejora puede cambiar el signo, y cuál solo recorta la pérdida?

## Roles

### Proponente
La causa dominante es coste, no señal: 94.430 de horquilla contra 1.127 de señal. LIQ-01 recortó 82.268 de pérdida filtrando spread. Una guarda más estricta y coherente con TP10 (spread en dólares < TP en dólares), cierre pre-vencimiento y universo líquido atacan la causa medida. Evidencia que lo resolvería: una corrida 2026 con la guarda donde el coste de horquilla caiga a una fracción del TP agregado y la esperanza/op se acerque a cero o positiva.

### Escéptico
Incluso al punto medio, 2020–2025 pierde −USD 12.037,50 teórico: la señal no paga ni sin fricción. Filtrar selecciona subconjunto, no crea edge. Cada guarda nueva sobre 2026 reutilizado es multiplicidad. Evidencia que lo resolvería: esperanza positiva al punto medio en ventana no usada para diseñar la guarda, o prospectiva.

### Market maker
Comprar delta 0,70 0DTE pagando spread mediano 38 % del ask es pagar la prima dos veces; TP10 sobre bid exige un movimiento enorme solo para empatar. LIQ-01 al 10 % sigue laxo: spread 10 % del ask contra TP 10 % del bid deja el objetivo neto en ~cero antes de comisiones y theta. La guarda correcta es aritmética: (ask−bid) < 0,10×bid por contrato, idealmente con margen. Evidencia: distribución de spread/TP de las entradas que sobrevivan; si casi ninguna pasa, la familia es inoperable en ese universo, y eso también es veredicto.

### Quant
n=31 en LIQ-01, win 50 %, esperanza −538/op: ni cerca de puerta 85 % (media posterior ≥0,85, IC90 inferior ≥0,75, n≥30, esperanza >0 base y ×2). Con TP10 y pérdida media observada, el win rate de equilibrio supera 85–90 %. Ninguna guarda de coste cambia el payoff shape: ganancia truncada al 10 %, pérdida hasta la prima. Evidencia: payoff medio W/L tras guarda; si W/L no sube, no hay camino.

### Riesgo
10 % del efectivo por entrada, decenas de contratos, ejercicios y liquidaciones por margen, DD 99 % en control y 20,6 % en LIQ-01. A USD 10.000 el riesgo/op sería 7–10 % de la cuenta: ruina por racha, no por señal. Sizing por riesgo definido (≤1–2 % pérdida máxima) y cierre forzado pre-vencimiento son higiene obligatoria, no mejora de esperanza. Evidencia: pérdida máxima por operación acotada y cero ejercicios en la corrida.

### Ejecución
Fills LEAN con barras de minuto sobreestiman ejecutabilidad en spreads del 38 %; en real mandan cola, profundidad y quote age. Cierre forzado a hora fija en 0DTE puede cruzar la peor horquilla del día si se deja a última hora: fijarlo con antelación suficiente y registrar NBBO. Evidencia: shadow con NBBO real antes de cualquier paper; sin eso, ningún número QC es realizable.

### Microestructura
No aparece pagador: se paga convexidad cara a quien vende, y el ranking 09:25 no anticipa dirección (sorpresa −0,57/−5,50 pb). Universo líquido reduce coste pero la señal en seis ETF ya perdió −USD 22.851 en 2020–2026. La única mejora con mecanismo distinto es cambiar de familia: flujo forzado con pagador obligado (expiraciones, gamma de dealers, rebalanceos), que es lo que ya miden el VWAP shadow y el 85/15+BIL. Evidencia: pagador nombrado y por qué seguiría pagando.

### Auditor
Insumos en Object Store sin hashear: la réplica depende de objetos mutables. Umbrales 5 %/10 % elegidos tras ver pérdidas: exploratorios. Cualquier corrida nueva debe publicar hashes de insumos, spec congelada antes de correr y criterio de descarte escrito. Evidencia: hashes y prerregistro con fecha anterior a la corrida.

## Veredicto del juez, por mejora

1. **Guarda spread en dólares < TP en dólares: PROBAR como diagnóstico cerrado, una sola corrida.** Es la única con causa-efecto aritmético directo sobre el coste dominante. No es estrategia ni camino a paper por sí sola.
2. **Cierre forzado pre-vencimiento: ADOPTAR como guarda** en cualquier corrida futura de la familia. Elimina ejercicios/entregas/margen; no se mide por separado.
3. **Sizing por riesgo definido ≤2 % pérdida máxima: ADOPTAR como guarda.** Higiene; a USD 100.000 con prima típica puede dejar 1 contrato o ninguno, y eso se declara, no se relaja.
4. **Universo solo líquido ETF/mega-caps: DESCARTAR como mejora separada.** Ya medido en seis ETF: −USD 22.851 en 2020–2026. La guarda (1) ya selecciona liquidez por coste real, sin lista ex post.
5. **Cambiar de mecanismo a flujo forzado: ADOPTAR como dirección**, ya en curso (VWAP shadow, 85/15+BIL). No es una variante Yoel; es cerrar la familia direccional comprada si el diagnóstico (1) confirma.

Rechazado como minería: barrer umbral de spread, combinar guardas ganadoras ex post, retestear hasta que 2026 sonría, subir TP tras ver W/L.

## Spec congelada del diagnóstico (si Csar lo ordena)

- Base: control Yoel 2026 tal cual (143 entradas, USD 100.000, delta 0,70, TP10, controles M5/M15), única diferencia: guarda de no-entrada si (ask−bid) ≥ 0,10×bid por contrato en el momento de entrada; cierre forzado pre-vencimiento; sizing cap por riesgo ≤2 % declarado como desviación de comparabilidad.
- Primero conteo sin mirar P&L: entradas que sobreviven la guarda en 2026. Si <12, inoperable sin veredicto de dinero y familia cerrada.
- Si ≥12: una corrida QC 2026, costes base y ×2, esperanza/op, W/L medio, dependencia de 1 operación, coste de horquilla agregado vs TP agregado.
- Criterio de descarte escrito: esperanza/op ≤0 en base o ×2, o win rate sin camino a puerta 85 %, cierra la familia sin retocar. Nada a paper salvo cruzar puerta 85 % y estándar operativo, que no se espera.
- Expectativa del juez: sobreviven pocas entradas (el spread mediano era 38 %); probabilidad de esperanza positiva en 2026: ~15 %; de cruzar puerta 85 %: <2 %. Lo probable es confirmar inoperabilidad o pérdida menor, y cerrar con evidencia.

## Orden de prioridad
1. Diagnóstico guarda spread<TP con conteo previo (una corrida máximo).
2. Guardas (2)+(3) incorporadas a esa corrida.
3. Dirección flujo forzado: seguir VWAP shadow y 85/15+BIL, lo único en curso hacia paper.

Sin órdenes IBKR. Nada a paper sin cruzar puerta 85 % y estándar operativo.
