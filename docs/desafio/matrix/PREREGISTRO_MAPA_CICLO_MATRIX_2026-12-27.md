# Prerregistro — Mapa mental causa-efecto / ciclo Matrix (2026-12-27)

Idea de Csar: modelar su pensamiento causa-efecto completo, ubicar la
información del mercado en la Matrix y decidir. El precio descuenta causas
conocidas, pero la fase del ciclo —expansión, saturación, ruptura— es
aprovechable mientras dura. Muse aporta investigación, algoritmo y
procesamiento; ningún peso se afirma sin acierto fuera de muestra.

## Mapa completo de cómo ganar (condiciones necesarias, ninguna suficiente)

1. **Pagador**: quién pierde/paga y por qué seguiría pagando (seguro,
   urgencia de evento, lotería, impaciencia, flujo forzado). Sin pagador,
   el pagador somos nosotros y cobra el market maker.
2. **Causa no descontada o fase aprovechable**: la causa existe, el precio
   aún no la cobra entera, o estamos en la fase del ciclo donde todavía paga.
3. **Saturación observable**: señal de que todos ya entraron (crédito/ancho
   cayendo, horquilla abriéndose, IV extrema girando) para salir antes de
   que el efecto se invierta.
4. **Ejecutabilidad**: NBBO, horquilla < beneficio esperado, tamaño mínimo
   compatible con USD 10.000, margen y préstamo verificados.
5. **Estructura definida**: pérdida máxima conocida antes de entrar.
6. **Salida por regla**: tiempo, objetivo o cambio de fase; nunca esperanza.
7. **Costes**: base y ×2 (tarifa duplicada en BT; horquilla en precio
   cruzado; declarado que ×2 no duplica deslizamiento no observado).
8. **Denominador completo**: intentadas, ejecutables, rechazadas por causa,
   inválidas y fallos de captura separados; ausencia nunca cero.
9. **Matrix registra**: fase, pagador, variables al decidir, NBBO, griegas,
   motivo, resultado pareado. Peso solo fuera de muestra con intervalo.
10. **Muerte sin retocar**: criterio escrito antes de medir.

## Fases del ciclo registradas en cada episodio

- **ruptura**: VIX ≥ 30.
- **saturacion**: IV30−RV20 ≥ 0,04 y VIX cayendo desde su máximo de 5 días.
- **expansion**: IV30−RV20 ≥ 0,02.
- **calma**: resto.

## Hipótesis medibles, 2026 primero, conteo ciego ≥12 antes de dinero

### H1 postshock — seguro caro tras el susto, en saturación
Pagador: coberturistas tardíos que siguen comprando protección cuando el
shock ya gira. Señal: máximo VIX 5d ≥24, VIX ≤90 % de ese máximo,
IV30−RV20 ≥0,03. Put spread SPY δ−0,16 DTE14-21 ancho USD5, salida +5
sesiones, crédito cruzado ≥8 % del ancho, horquilla ≤50 % del crédito.
Mecanismo nuevo frente a VRP muerto: entrada solo tras giro del shock,
no siempre que IV>RV.

### H2 skewsat — skew extremo girando
Pagador: hedgers bajistas / especuladores alcistas. Señal: skew δ25
≥0,05 y por debajo de su máximo de 5 días (saturación). Risk reversal
definido DTE28-35: venta put spread δ25 ancho5 + compra call spread δ25
ancho5, débito neto cruzado ≤USD1, horquilla total ≤0,45, salida +10.

### H3 pin — vencimiento mensual en calma
Pagador: compradores de lotería/protección corta que sobrepagan movimiento
antes del vencimiento. Señal: 2-4 días al tercer viernes, VIX ≤20,
RV20 ≤0,18. Iron condor δ0,16 DTE3-7 ancho5, crédito ≥8 % ancho,
salida +2 sesiones.

### H4 liquidez — impaciencia ajena, ejecución pasiva
Pagador: quien cruza la horquilla por urgencia. Señal lunes, VIX14-28,
IV30−RV20 ≥0,02, put spread δ−0,16 DTE14-21, horquilla total ≥0,12 y
≤50 % crédito, salida +5. Advertencia: el fill pasivo en BT es supuesto,
no demostrado; BT solo acota, shadow NBBO decide.

Común: entrada 10:30 ET, sin solapar, riesgo escalado USD100/op,
tarifa USD1,30/pata, pasivo = mid−25 % medio-spread, cruzado = NBBO.

## Secuencia y muerte

Conteo ciego 2026 (4 corridas) → dinero solo rutas ≥12 → ventana larga
solo si esperanza ×2 >0 y cruzada base >0 en 2026 → shadow prospectivo
≥60 ops o 6 meses → puerta 85 % (n≥30, posterior media ≥0,85, LI90 ≥0,75,
esperanza >0 base y ×2) antes de paper. Muere sin retocar si conteo <12
(inoperable), esperanza ×2 ≤0, o el beneficio solo existe en pasivo
supuesto y desaparece cruzando.

## Código BT preparado

`hidden_files/qc_lab/mapa_ciclo_matrix_qc.py` (compila, 10.947 bytes):
parámetros `ruta`/`fase`, agregados derivados JSON en Object Store
`mapa_ciclo_<ruta>_<fase>_2026.json`, una línea FIN, sin órdenes ni logs
por operación, agregados por fase del ciclo.
