# Prerregistro Matrix V3 pagador-primero — 2026-12-27

**Orden de Csar:** «Ok, hazlo» sobre el panel de expertos Matrix V2/V3
(`PANEL_EXPERTOS_MATRIX_V2_V3_2026-12-27.md`). Matrix en el centro como
sensor/filtro; deficiencias corregidas dentro: denominador completo,
NBBO ejecutable, riesgo igualado, pagador identificado, fuera DIR/Yoel.
Nada a paper por «casi»; nunca dinero real sin cruzar el estándar.

## Orden de lectura (congelado)

Pagador → edge bruto → Matrix filtra → tamaño. Una interacción
declarada por ruta. Sin minería de pesos ni de umbrales: cambiar un
umbral tras ver resultados = familia nueva con prerregistro nuevo.

## Ruta 1 — Seguro caro, spec corregida del comité

- **Pagador:** compradores de cobertura (puts SPY).
- **Estructura:** put spread definido SPY, pata corta δ −0,10 a −0,16
  (objetivo −0,13), DTE 14–21, pata larga USD 5 por debajo de la corta.
  Es la spec del comité que el overlay midió mal (δ25, 28–35 DTE);
  no retoca la VRP δ25 muerta.
- **Interacción única:** IV30 ATM − RV20 ≥ 0,04 y VIX 14–32.
- **Guardas de fricción (antes que señal):** crédito cruzando spread
  ≥ 8 % del ancho; horquilla total ≤ 50 % del crédito cruzado.
- **Entrada/salida:** decisión 10:30 ET, sin solapar episodios;
  salida mecánica a +5 sesiones.
- **Riesgo igualado:** escala a pérdida máxima USD 100/op (1 % de
  10.000); factor de escala registrado, nunca «una unidad».

## Ruta 2 — Term structure real con pata trasera

- **Pagador:** demanda de protección/evento que encarece el frente.
- **Estructura:** calendar de puts SPY definido: corta frontal
  δ −0,40 (banda −0,35 a −0,45), DTE 7–14; larga trasera mismo
  strike, DTE 28–42. Riesgo = débito pagado.
- **Interacción única:** IV frontal ATM − IV trasera ATM ≥ 0,03
  y VIX ≥ 16.
- **Guardas:** débito cruzando spread ≤ USD 3,00; horquilla total
  ≤ 50 % del débito cruzado.
- **Entrada/salida:** 10:30 ET, sin solapar; salida a +3 sesiones.
- **Riesgo igualado:** escala a débito USD 100/op.

## Medición por fases (guardarraíl de Csar)

1. **Conteo ciego 2026 primero** (`fase=conteo`): solo sesiones,
   días sin señal, intentadas, ejecutables, motivos de rechazo y
   cobertura de cadena. El JSON de conteo no contiene ningún campo
   de dinero: nadie mira PnL antes del mínimo.
2. **Dinero solo si ejecutables ≥ 12** en 2026 (`fase=dinero`):
   esperanza neta/op pasiva (mid −25 % medio-spread) y cruzada
   (comprar ask, vender bid), costes USD 1,30/pata base y ×2
   (×2 duplica tarifa y se declara parcial: la horquilla ya va en
   el precio cruzado), win, total escalado a riesgo USD 100,
   pareado contra abstenerse (efectivo 0).
3. Debajo de 12: inoperable, sin veredicto de dinero, sin retocar.

## Captura prospectiva NBBO IBKR (sensor, sin órdenes)

`captura_matrix_v3.py`: solo lectura (client ID 19764, Gateway paper
4002, cuenta DU verificada, `placeOrder` prohibido en código).
Cada sesión laborable a las 10:30 ET registra en append-only
(`registro_matrix_v3.jsonl`) el denominador completo de ambas rutas:
candidatos, señal sí/no, patas con bid/ask/tamaño/edad, IV y griegas
del modelo IBKR, VIX, RV20, crédito/débito ejecutable, guardas y
motivo exacto de cada no-ejecución. Día sin captura =
`capture_failure`, nunca cero; anti-duplicado por fecha+ruta.
Éxito del sensor a 30 días: ≥95 % de candidatos con NBBO y costes
observables. La captura no envía órdenes ni toca Day1.

## Criterios de muerte / éxito (panel, sin retocar)

- Ruta muere si n≥30 y esperanza neta ×2 ≤ 0, o bruto ≤ 0, o no
  supera abstenerse pareado; o tras 60 ops P(esperanza>0)<20 %;
  o pérdida shadow acumulada USD 300.
- Paper solo si cruza puerta 85 % / estándar operativo (esperanza
  neta >0 base y ×2, n suficiente, pareada), riesgo ≤1 %/op,
  kill de overlay −5 %.
- Cobertura NBBO/costes <90 % o denominador incompleto → la corrida
  no cuenta como evidencia.
- 365 días sin familia en puerta → Matrix descubridora se cierra;
  queda sensor/veto + calendario corregido. Capital en 85/15+BIL.

## Predicción registrada (panel)

P cruzar puerta 12 m: ruta 1 ≈12 % (+400 a +840 USD/año si
funciona), ruta 2 ≈8 % (+240 a +750). Conjunto ~15 %; validación
P>0,90 ~3 %. El resultado puede probar esto equivocado en ambos
sentidos; se registra antes de correr.

## Código

- QC: `qc_lab/matrix_v3_pagador_primero_qc.py` — parámetros
  `ruta=seguro|term`, `fase=conteo|dinero`; agregados derivados
  JSON en Object Store (`matrix_v3_<ruta>_<fase>_2026.json`), una
  línea FIN, sin logs por operación, sin órdenes LEAN, sin
  exportar dataset.
- Captura: `matrix_v3/captura_matrix_v3.py` + test sintético.
