# Resultado — ELON ORB10 en portafolio de acciones USD 10.000

Fecha: 2026-12-24. Orden de Csar: testear un portafolio de acciones
para operar con USD 10.000 y obtener la mayor rentabilidad con la
estrategia ELON. Pre-registro congelado antes de medir:
`PREREGISTRO_ELON_PORTAFOLIO_10K_2026-12-24.md` (goal, hidden_files/panel).
Proyecto QC 41608321. Ventana 2026-08-17 a 2026-12-23, la misma OOS
del control SPCX. Universo: SPCX + NVDA, TSLA, AMD, META, AMZN, AAPL,
MSFT, GOOGL, AVGO (sesgo declarado: lista elegida hoy, no point-in-time).
Spec ELON intacta: rango 09:30–09:40 ET, entradas stop OCO hasta
10:25, TP 0,60×rango, SL 0,40×rango, una operación por símbolo y día,
cierre forzado 15:30. Sizing: riesgo 0,5 % del equity, máximo 4
posiciones, nocional ≤50 % por posición, bruto ≤150 %.

## Conteo previo (guardarraíl de Csar)

805 señales ejecutables en conteo (≥12: se midió dinero). Por símbolo:
SPCX 79, NVDA 83, TSLA 79, AMD 82, META 80, AMZN 83, AAPL 75,
MSFT 80, GOOGL 84, AVGO 80. Rango mediano 0,98 %–2,08 % del precio
(SPCX el mayor, 2,08 %).

## Resultado QC y reconstrucción desde órdenes

QC (modo dinero): retorno −1,46 %, equity final USD 9.853,77,
DD 9,9 %, win rate 40 %. El log se truncó a 100 KB (llega al
2026-10-09); la reconstrucción se hizo desde el CSV completo de
órdenes (2.531 filas: 788 filled, 727 canceled, 1.016 invalid).

- Bruto reconstruido: **−USD 146,23**, que reconcilia al céntimo con
  la equity QC (10.000 − 146,23 = 9.853,77). Fees de plataforma a
  cero; costes analíticos 5 pb/lado base, 10 pb/lado ×2.
- Intentadas: 805 señales en conteo. Ejecutadas reales: **326**
  operaciones cerradas. Además 68 entradas llenadas y revertidas al
  instante por límite de bruto/posiciones (RECHAZO, bruto +USD 13,41,
  no cuentan como operaciones) y 35 salidas por tiempo.
- Acierto neto: **36,2 %** (bruto 39,3 %), contra equilibrio 40 %.
- Esperanza: **−USD 5,24/op base, −USD 10,00/op ×2**. En R sobre el
  presupuesto de riesgo de USD 50: −0,105R base / −0,200R ×2. El
  riesgo real por operación fue menor (~USD 20–25, porque el tope de
  nocional 50 % ató antes que el riesgo 0,5 % con rangos ~1 %), así
  que la R verdadera es unas 2–2,5 veces más negativa.
- Equity neta analítica: USD 7.982 base / USD 6.110 ×2 (incluye
  costes de las 68 reversiones). El coste base medio fue ~USD 4,75/op
  sobre nocional ~USD 4.800: la fricción sola es ~19 % del riesgo
  real por operación.
- Peor operación: SPCX short 2026-10-15, −USD 56,52 neto.

## SPCX contra ex-SPCX y por lado

| Segmento | n | Acierto neto | Bruto | Neto base | Neto ×2 | Esp. USD/op base | Esp. USD/op ×2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Total | 326 | 36,2 % | −146,23 | −1.709,16 | −3.258,68 | −5,24 | −10,00 |
| SPCX | 29 | 48,3 % | +324,37 | +189,71 | +55,06 | +6,54 | +1,90 |
| ex-SPCX | 297 | 35,0 % | −484,01 | −1.898,87 | −3.313,74 | −6,39 | −11,16 |
| Long | 170 | 36,5 % | +146,55 | −658,42 | −1.463,40 | −3,87 | −8,61 |
| Short | 156 | 35,9 % | −306,19 | −1.050,74 | −1.795,28 | −6,74 | −11,51 |

Por símbolo, solo SPCX y GOOGL son positivos en base; ninguno
ex-SPCX lo es en ×2. Peores: AMZN −USD 13,87/op, MSFT −11,03/op.

## Artefactos declarados

1. **Buying power / margen:** las dos órdenes stop OCO de los 10
   símbolos se colocan cada día con nocional ~50 % cada una; LEAN
   reserva margen por todas y rechaza como Invalid gran parte
   (1.016 órdenes invalid, 508 símbolo-días afectados, errores
   «Insufficient buying power» en todo el log). Por eso solo 326 de
   805 señales se ejecutaron y la selección de qué símbolo entra
   depende del orden de colocación y del margen libre, no de la
   señal. Es un artefacto de implementación del portafolio, no de la
   señal; pero la medición válida es la del portafolio tal como se
   operaría con USD 10.000, y ahí el artefacto es parte del coste
   real de operar 10 nombres con ese sizing.
2. **Sizing:** el tope de nocional ató casi siempre; riesgo real
   ~USD 20–25/op frente a coste ~USD 4,75/op. Con rangos de ~1 % en
   mega-caps, TP bruto típico ~USD 29 y la fricción se come ~16 %.
3. **SPCX en portafolio ≠ control:** solo 29 de sus 79 señales se
   ejecutaron (margen/límites), así que su +USD 6,54/op no es
   comparable con el +0,160R del control aislado; confirma dirección,
   no magnitud.
4. Préstamo de shorts no verificado ni cobrado, fills LEAN al precio
   exacto sin slippage de ruptura: ambos sesgan a favor, y aun así
   pierde.

## Veredicto

Por el criterio de muerte pre-escrito —esperanza neta ×2 ≤0— **la
generalización muere sin retocar** universo ni parámetros:
−USD 10,00/op ×2 en total y −USD 11,16/op ex-SPCX. La señal ELON no
se generaliza a mega-caps líquidas con USD 10.000; era, con la
evidencia disponible, un fenómeno del régimen post-IPO de SPCX
(rango mediano 2,08 % contra ~1 % del resto). Queda solo el shadow
prospectivo de SPCX en acciones aprobado por el comité el
2026-12-24. Nada a paper.
