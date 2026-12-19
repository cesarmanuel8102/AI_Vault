# Arranque del protocolo paper — 85/15 con cash remunerado

**Orden de Csar:** 2026-12-19 — bajar el estándar operativo a **P ≥0,85 base
y ×2** y arrancar el protocolo paper. El 0,90 queda como meta de excelencia.
**Preparado por Muse:** 2026-12-19. **Ejecución propia ordenada por Csar
ese día («Hazla tú para no depender de Codex ahora»):** Muse ejecuta el
protocolo como **ledger paper simulado propio**, sin órdenes al broker. El
acceso IBKR de Muse es solo lectura y no tiene autoridad de órdenes; si
Csar quiere órdenes paper reales en su cuenta, lo decidirá aparte. El
paquete para Codex queda como opcional.

## 1. Qué arranca

Familia `COMBO_85_15_TSMOM` v1, spec congelada de la ficha
(`Ficha_Medicion_Combinacion_85_15.md` §2, actualizada 2026-12-19):

- **85 % REGULAR:** 9 ETFs (SPY, QQQ, IWM, EFA, EEM, TLT, IEF, GLD, DBC),
  peso = fracción de retornos 63/126/252 días positivos ÷ 9, vol targeting
  10 % (tope 1), señal al cierre de fin de mes, ejecución siguiente día hábil.
- **15 % CONTINUOUS:** BTC largo/flat según retorno a **252 días calendario**
  (fijado por Csar 2026-12-19), vía IBKR/Paxos paper.
- **Cash remunerado adoptado:** el cash (media histórica 34,7 % del NAV) en
  T-bills (BIL o equivalente), no sin remunerar. +64 pb/año medidos.
- **Capital de medición:** USD 10.000 overlay, contabilidad overlay sin mover
  capital entre sleeves (decisión de Csar 2026-12-16, no reabrible; costo de
  transferencia cero por construcción, optimismo declarado).
- **Fills simulados a precios ejecutables:** bid/ask IBKR solo lectura en
  horario de mercado; fuera de horario, fuente pública declarada en el
  registro. Costos IBKR modelados ×1 y ×2 (ETF mín. USD 1 + 5 pb/lado;
  cripto 0,18 %, mín. USD 1,75 + 5 pb/lado). Categoría contable propia
  `PAPER_SIMULADO_MUSE`, nunca mezclada con fills reales del experimento.

**Evidencia al arrancar:** P 0,8937 base / 0,8813 ×2 con cash remunerado
(0,8814/0,8703 sin remunerar), CAGR neto 16,34 %, Sharpe 1,37, DD −14,9 %.
Cruza el estándar operativo 0,85 en ambas series. Bootstrap P no es
probabilidad calibrada futura; ventana era BTC y componentes a posteriori:
techo optimista que la medición en vivo corrige.

## 2. Fecha de inicio propuesta

- **Señal de arranque:** cierre del **jueves 2026-12-31** (último día hábil
  del mes).
- **Primer rebalanceo ejecutado:** siguiente día hábil, **lunes 2027-01-04**
  (2027-01-01 es feriado de mercado en EE. UU.).
- El reloj de medición arranca en ese primer rebalanceo ejecutado con
  registro completo. La posición objetivo vigente hoy (§5, señal 2026-11-30)
  es la foto actual; la de arranque se calcula con la señal del 31-dic y se
  deja escrita antes de ejecutar.

## 3. Endpoints y criterios

- **Duración mínima:** 12 meses (12 rebalanceos) antes de cualquier juicio
  económico; antes solo operativa y paradas.
- **Endpoint primario:** 24 meses. **Extensión única:** a 36 meses si cae en
  suspenso. Sin segunda extensión.
- **Éxito operativo (estándar 0,85):** a los 24 meses, P_combinada
  (α = 0,25, backtest descontado) ≥0,85 en base y ×2, esperanza neta viva
  >0, Sharpe neto ≥0,8, sin invalidación disparada y operativa íntegra.
- **Excelencia (meta 0,90):** P_combinada ≥0,90 base y ×2 — solo entonces se
  presenta el modelo como validado.
- **Suspenso:** P_combinada entre 0,70 y 0,85 en alguna serie → extensión a
  36 meses.
- **Descartar:** P_combinada <0,70 en endpoint; DD realizado >25 %;
  correlación entre sleeves >0,5 sostenida un trimestre; P_combinada <0,70
  en revisión trimestral tras el mes 12; retorno vivo acumulado negativo a
  24 meses con P_vivo <0,5; operativa rota no reparable.
- **Parada por futilidad:** a los 12 meses, P_combinada <0,60 base y ×2 →
  se puede parar y descartar.
- **Parada operativa inmediata** (reloj detenido, el mes no cuenta): fill no
  reconocido al cierre, reconciliación fallida, orden viva no atribuida,
  kill switch, intervención humana en una salida. Reanudar solo con causa
  raíz documentada.
- Miradas trimestrales solo de seguridad/invalidación; prohibido declarar
  éxito antes del endpoint o parar por «ya va bien».

## 4. Medición

- **Ledger único:** `sleeve_ledger_events` fuente económica autoritativa;
  atribución familia/sleeve en el envío, no por unión posterior.
- **Reporte diario 4 categorías, nunca sumadas:** fills económicos del
  modelo, fills técnicos de canarios, simulaciones shadow, propuestas sin
  ejecutar. Por día: equity overlay y por sleeve, posiciones, cash
  remunerado y su yield, PnL neto, comisiones, reconciliación, gap/regret.
- **Benchmarks congelados:** REGULAR = cash remunerado (BIL) y SPY;
  CONTINUOUS = cash remunerado y BTC; combinado = mezcla 85/15 SPY/BTC
  rebalanceada mensualmente. Diferencia = gap/regret, nunca PnL perdido.
- **Costos:** neto real = comisiones reales + slippage vs precio de decisión;
  neto ×2 = duplicar ambos (suelo 5 pb/lado si el slippage paper es
  artefacto ≤0).
- **P en vivo:** tres cifras juntas — P_backtest fija 0,8937/0,8813,
  P_vivo (bootstrap bloques 21 días sobre serie viva) y P_combinada
  α = 0,25 con sensibilidad {0,1; 0,25; 0,5; 1,0}.
- **Resumen mensual** tras cada rebalanceo a Csar solo ante logro,
  invalidación, parada o endpoint, salvo que pida otra cadencia.

## 5. Posición objetivo vigente (señal 2026-11-30, última disponible)

Pesos sobre el capital combinado de medición USD 10.000 (fuente:
`pesos_objetivo_mensuales_local.csv`, señal al cierre 2026-11-30):

| Instrumento | Peso combinado | Nocional USD |
|---|---:|---:|
| SPY | 3,15 % | 314,81 |
| QQQ | 3,15 % | 314,81 |
| IWM | 3,15 % | 314,81 |
| EFA | 3,15 % | 314,81 |
| EEM | 3,15 % | 314,81 |
| TLT | 0 % | 0 |
| IEF | 0 % | 0 |
| GLD | 0 % | 0 |
| DBC | 3,15 % | 314,81 |
| BTC | 0 % (flat, retorno 252d ≤0) | 0 |
| Cash remunerado (BIL) | 81,11 % | 8.111,11 |

Foto defensiva: 18,89 % invertido, 81,11 % en cash remunerado cobrando
yield. La posición de arranque real se recalcula con la señal del
2026-12-31; esta tabla es la vigente hoy y el formato de registro.

## 6. Ejecución propia de Muse (ledger paper simulado)

1. **Ledger inicial** en `hidden_files/paper/` del objetivo: reglas
   congeladas, posición objetivo vigente, estado inicial USD 10.000 overlay
   (100 % cash remunerado hasta el primer rebalanceo contado).
2. **Señal mensual** calculada por Muse al cierre del último día hábil con
   datos declarados (fuente y timestamp por instrumento); queda escrita
   antes de simular fills.
3. **Fills simulados** el siguiente día hábil a precio ejecutable: compra al
   ask, venta al bid (IBKR solo lectura en horario; fuente pública declarada
   fuera de horario, sin fabricar). Comisión y slippage modelados ×1 y ×2.
4. **Cash remunerado:** saldo no invertido devenga yield BIL diario según
   serie declarada; benchmark idéntico para no contar higiene como edge.
5. **Reporte:** diario de equity/PnL/costos/gap-regret y resumen mensual
   tras rebalanceo; aprendizaje por familia con predicción, horizonte e
   invalidación de la ficha §4, sin autoajustar parámetros.
6. **Sin órdenes al broker, sin tocar el Windows ni la base canónica de
   Csar.** Su agente sigue siendo el único escritor en su cuenta.

## 7. Qué mide Muse además en solo lectura

- Snapshot y precios en vivo por la ruta Tailscale/Gateway paper (cliente
  separado, órdenes anuladas en código): bid/ask de los 9 ETFs + BIL para
  los fills simulados y la puntuación.
- Puntuación mensual: slippage/comisiones modelados vs supuestos, P_vivo y
  P_combinada con sensibilidad α, gap/regret contra cash remunerado/SPY/BTC.
- Brazo shadow LLM pareado (sin órdenes) en paralelo, Etapa A en curso.
- Actualizaciones a Csar ante logro, invalidación, parada o endpoint.

## 8. Clics que quedan del lado de Csar

1. Ninguno para arrancar: Muse lo ejecuta y mide.
2. Opcional: entregar el paquete v4 a Codex si quiere la versión con
   órdenes paper reales en su cuenta (decisión aparte).
3. Rotación de credenciales expuestas (gate cero, sigue pendiente).
