# Revisión de la auditoría independiente completa (f5ced20) — 2026-12-26

Auditoría revisada: `docs/desafio/auditoria_muse_20261226/AUDITORIA_MUSE.md`,
commit `f5ced203`, 16 archivos, verificador pasado según Csar. Corte auditado
`f63d20f8`. Esta revisión acepta o corrige con evidencia; no reabre familias
muertas ni retoca specs.

## Veredicto que acepto

**TODAVÍA NO.** No está demostrado que la misma política, con USD 10.000 e
información contemporánea, aprenda y gane tras costes en datos nuevos. El
85/15+BIL (P 0,8937/0,8813) es regla determinista rentable en histórico; el
aprendizaje puede aportar cero y aun así ganar. Faltan contrastes separados
política actualizada vs congelada. Probabilidad formal a 12 meses: 0 % por
calendario del protocolo (endpoint 24 meses); corte preliminar P>0,90
combinado: auditor estima 5 % plan actual / 10 % corregido, juicio subjetivo
declarado. Acepto el marco; los porcentajes son prior, no medición.

## Causas raíz que acepto, por gravedad

1. **Diseño/trazabilidad.** Matrix: 16 fechas comunes entre particiones 2024,
   solo 1 coincide en ambas patas; sorteo determinista por fecha explica la
   diferencia (+213 USD), no solo recuperar logs. Los «94 elegibles
   ejecutadas» regla=1 y «20» regla=0 son celdas contrafactuales, no órdenes:
   órdenes reales 21 entradas mensuales / 27 trimestrales, n<30, neto QC
   +1.733/+1.520 USD en bloques de USD 100.000 reinicializados, sin cuenta
   continua de 10.000. Corrijo mi lectura previa: +73,63 USD/op n=94 no es
   evidencia de ejecución; Matrix certera queda sensor, no predictor, y el
   pareado negativo sigue sin superarse.
2. **Overlay ≠ comité.** Se midió otra cosa: VRP 28-35 DTE δ25 crédito/ancho
   ≥0,10 frente a 14-21 DTE δ10-16 ≥0,30 con contango; term sin pata trasera
   ni calendario macro; earnings con proxy IV, no anuncios reales; mínimos
   12 usados frente a 30/20/30/20 del comité; prerregistro overlay ausente
   del repo; 15 backtests con cero órdenes, contabilidad interna, fracciones
   de spread y ×2 solo duplica tarifa. Acepto: descartes prudenciales de las
   implementaciones ensayadas sí; refutación universal de opciones no.
3. **Ejecución/captura.** VWAP 73/552 barras válidas, 8/8 combinaciones
   incompletas; shadow LLM 31 fallos Gateway seguidos, 59 HOLD vs 59
   NO_TRADE, diferencial cero: sin contraste informativo. Aumentar
   invocaciones no repone precios ausentes.
4. **Economía.** N250 pierde ya en bruto (−6,94 elegibles cerradas); F1/F2/F3
   pierden antes de fees; ELON SPCX deja +0,028R ×2 (≈3,5 pb/op) antes de
   fricciones omitidas, equilibrio empírico ×2 50,7 % no 40 %, y quitar las
   2 mejores R deja suma ×2 negativa. Selección 1 de 42 sobre la ventana de
   elección: sesgo declarado, shadow prospectivo es el contraste correcto.
5. **Medición 85/15.** Paridad QC sin BIL, banda 35.000-70.000 detecta
   errores grandes, no igualdad diaria; falta serie ×2 recalculada, puente
   64 vs 74 pb BIL, instantáneas y bootstrap ejecutable en repo; dispersión
   por bloque bootstrap (0,879-0,894) supera la distancia a 0,90; ~11 años
   no solapados no calibran P futura; pesos/era BTC ex post sin ajuste de
   selección identificable.
6. **Definición.** Maximizar dólares, acierto 85 % y P de signo pueden
   ordenar carteras al revés; puerta 85 % selecciona venta de cola si se usa
   fuera de arbitraje/eventos.

## Correcciones y matices

- «Diciembre pendiente» quedó desactualizado para la corrida Matrix (21
  sesiones, 1 entrada, +54 USD); el contraste de celdas de diciembre sigue
  sin reproducirse. Acepto.
- ELON: tabla repo 36 filas; los 6 restantes reconstruidos por auditor desde
  fills, todos negativos en % base y ×2. Único superviviente provisional
  SPCX se sostiene; «42/42» debe citarse con esa procedencia.
- Riesgo paper: ejecutor/ledger en hidden_files no están en el árbol;
  client ID 19762 compartido shadow LLM y ELON, verificar colisión; BIL
  objetivo exige ≥5 tickets al límite 2.000; desviación por unidades enteras
  a publicar. Antes del 04-01-2027: distinguir ledger simulado de orden al
  broker, cuenta PAPER exacta, bloqueo LIVE, idempotencia, reconciliación.
- Contraejemplos de código (serie económica, calendario BTC) son riesgos de
  integración, no prueba de look-ahead en backtests. Acepto como deuda.

## Ruta ofensiva propuesta por el auditor

Descuento transitorio de puts por rotación semanal de vendedores de
protección (convención WPUT PM): comprar concesión temporal solo si hay
ventas agresoras verificables y abaratamiento > coste estresado; vertical de
débito 1 unidad, control vecino, conteo 2026 ciego primero, muerte si
media ×2 ≤0, exceso pareado ≤0, depende de la mejor, o correlación adversa
>0,40. Es hipótesis [H] con pagador nombrable y lado contrario a VRP; no
está medida. Requiere dato de agresor/flujo verificable; si falta, detener
sin mirar dinero y cerrar evidencia de la base.

## Próximos pasos que adopto

1. 30 días: paridad exacta 85/15+BIL con serie ×2 y puente BIL publicados;
   restituir captura (VWAP/ELON/shadow) con denominador completo; dos brazos
   congelados determinista vs actualizado; censo ciego 2026 de la ruta WPUT
   solo si el dato de flujo es verificable, ≥12 ejecutables o se detiene.
2. Paper 04-01-2027 solo con salvaguardas del §5 verificadas por escrito;
   si algo falla, abortar sin ordenar y registrar.
3. Shadow ELON SPCX desde 28-12-2026 sin órdenes, 60 ops/6 meses, muerte
   esperanza ×2 ≤0; publicar captura_elon y registro en la rama.
4. Matrix: publicar snapshots por corrida y prueba invariante día/celda/
   strike/vencimiento antes de cualquier nueva afirmación; celdas ≠ órdenes
   en todo informe futuro.
5. Reglas futuras: maximizar cota inferior del incremento USD sobre BIL y
   mezcla pasiva a igual riesgo; P prospectiva separada; comités con
   predicciones fechadas y Brier al vencer. Umbrales actuales se mantienen
   para juzgar lo ya medido; nada a capital real.
