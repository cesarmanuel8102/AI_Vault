# Protocolo de validación en paper — familia 85/15 + brazo shadow LLM (pre-registrado)

**Fecha de pre-registro:** 2026-12-17 · **Arranque ordenado por Csar el
2026-12-19** (estándar operativo P ≥0,85; ver
`Arranque_Protocolo_Paper_85_15_2026-12-19.md`). **Enmendado el
2026-12-20, antes del inicio** (señal 2026-12-31), sobre la versión del
commit anterior `d21b96a5`: medición íntegra (recuadro siguiente). Ningún
criterio económico puede cambiarse después de arrancar sin crear una
versión nueva del protocolo; la serie ya iniciada, en cualquier caso, se
sigue registrando hasta su endpoint y nunca se reinicia ni se acorta.

**Decisiones ya tomadas por Csar (2026-12-16, no reabribles aquí):**
asignación real en paper (fills económicos, no shadow), contabilidad overlay
sin mover capital entre sleeves, BTC en paper por IBKR/Paxos, spec congelada
del paquete v2 (`~/workspace/paquete_codex_combinacion_85_15_v2/`, ficha §2).
Cualquier cambio de parámetro = familia nueva con historial propio.

**Requisitos previos para operar** (spec en `Verdad_Economica_Spec.md`):
cualificación de salida autónoma demostrada, benchmarks congelados
implementados con colector de precios, un solo ledger económico, atribución
en el fill y reporte diario de categorías. Su ausencia no excluye ningún
día de la serie económica: se registra como incidencia en la vista de
calidad operativa (§8) y, si impide operar con seguridad, se pausan las
órdenes — pero el calendario, las posiciones/efectivo reales y los
benchmarks siguen avanzando hasta el endpoint.

> **Enmienda 2026-12-20 — serie económica principal íntegra.** Motivo: la
> redacción anterior detenía el reloj en pausa y no contaba los meses con
> fallo operativo, excluyendo de la medición justo los periodos malos
> (sesgo de supervivencia / parada opcional). Corrección, sin tocar
> capital (USD 10.000), inicio (señal 2026-12-31, primer rebalanceo
> programado 2027-01-04), benchmarks (BIL/SPY/BTC), costos ×1/×2 ni
> umbrales: **todos los días y meses desde el inicio fijado hasta el
> endpoint están en la serie principal**; la pausa impide órdenes, no la
> medición; posiciones y efectivo reales, intervenciones, costos y
> pérdidas permanecen en la curva; el rebalanceo omitido queda registrado;
> el primer fallo no desplaza el inicio. Test ejecutable:
> `tests_85_15/test_serie_economica_integra.py`.

---

## 1. Hipótesis y qué se está probando exactamente

**Familia:** `COMBO_85_15_TSMOM` v1. 85 % TSMOM multiactivo en 9 ETFs
(SPY, QQQ, IWM, EFA, EEM, TLT, IEF, GLD, DBC; señal mensual fracción de
retornos 63/126/252 días positivos ÷ 9; vol targeting 10 %, tope 1) +
15 % TSMOM BTC (largo si retorno de 252 días calendario > 0, flat si no;
señal mensual), rebalanceo contable mensual a 85/15, overlay sobre los
sleeves existentes.

**Hipótesis H1 (económica):** la esperanza neta diaria de la cartera overlay,
tras comisiones y slippage reales de IBKR paper, es positiva, y el retorno
neto a 12 meses es positivo con probabilidad > 90 % también con costos ×2 —
el criterio de Csar. El backtest dice P = 0,882 / 0,874 (techo optimista:
era BTC, componentes elegidos a posteriori). Este protocolo no asume que H1
sea cierta; define qué evidencia en vivo la confirmaría, la refutaría o la
dejaría en suspenso.

**Hipótesis H2 (operativa, en paralelo a H1, no previa):** el sistema
ejecuta la familia sin intervención humana durante todo el periodo:
señales mensuales generadas, órdenes enviadas por el único escritor
autorizado, fills reconocidos (incluidos inmediatos y parciales),
contabilizados en el ledger único, reconciliados contra el broker y
salidas gestionadas autónomamente. Si H2 falla, H1 **se sigue midiendo**
sobre la serie íntegra — con las posiciones, el efectivo, las
intervenciones y las pérdidas reales que el fallo haya producido — y el
fallo se juzga en la vista operativa separada (§8). Pausar órdenes (§7)
nunca pausa el calendario ni excluye el periodo.

**Lo que este protocolo NO prueba:** rentabilidad con dinero real (paper no
tiene impacto de mercado ni fills garantizados), escalabilidad a capital
mayor, ni que 85/15 sea el peso óptimo. Tampoco prueba al LLM como operador:
eso es el brazo shadow de §9, con sus propios criterios.

## 2. Duración, n y unidad de evidencia

La familia decide **una vez al mes**: ~12 rebalanceos/año, hasta ~10 órdenes
por rebalanceo. La unidad de evidencia económica es el **retorno neto diario
de la cartera overlay** (252/año), no la operación suelta; la unidad de
evidencia operativa es el rebalanceo mensual y cada orden.

- **Duración mínima:** 12 meses calendario completos antes de cualquier
  juicio económico. Antes, solo se juzga H2 y las reglas de parada de
  órdenes.
- **Endpoint primario:** 24 meses calendario desde el inicio fijado. Ahí
  se aplica la regla de declaración de §6.
- **Extensión pre-registrada:** si a los 24 meses el resultado cae en la zona
  de suspenso de §6, se extiende una sola vez a 36 meses calendario con
  los mismos criterios. No hay segunda extensión: a los 36 meses se
  declara o se descarta.
- **Reloj (calendario, no de rebalanceos exitosos):** el inicio está
  fijado — señal al cierre del 2026-12-31 y primer rebalanceo programado
  el 2027-01-04 — se ejecute ese rebalanceo o no, y el primer fallo no
  lo desplaza. Los meses con pausa operativa (§7) **cuentan** como meses
  de medición: la pausa impide órdenes, pero el calendario, las
  posiciones/efectivo reales y los benchmarks avanzan, y cada rebalanceo
  omitido queda registrado con su causa.

**Potencia honesta (calculada antes de correr, código en
`hidden_files/fase3/potencia_protocolo.py`):** con vol ~11,5 % y Sharpe
realista 0,8–1,3, 12–24 meses en vivo **no bastan para certificar** P > 90 %
salvo rendimiento excepcional (tabla en §6). El valor principal del paper es
falsar, medir costos/slippage reales, cerrar el bucle operativo y añadir una
muestra de régimen que ningún backtest tiene. Quien prometa que un año de
paper «demuestra» el 90 % está vendiendo ruido.

## 3. Qué se registra

### Por rebalanceo mensual (decisión)
- Fecha/hora de señal, precios de cierre usados por instrumento (fuente y
  timestamp), retornos trailing 63/126/252 por ETF, fracción y peso objetivo
  por ETF, escala de vol targeting y vol realizada que la produjo, señal BTC
  (retorno 252 días y precios extremos), pesos overlay objetivo 85/15 y
  nocional overlay en USD por instrumento.
- Hash de la spec y del código que generó la señal (versión de familia).
- Predicción registrada de la familia (ficha §4) sin editar a posteriori.

### Por orden y fill
- Orden: instrumento, lado, cantidad, tipo, precio límite si aplica,
  orderRef, timestamp de envío, sleeve y familia atribuidos **en el momento
  del envío** (no por unión posterior).
- Fill: cantidad, precio, comisión real, timestamp, reconocimiento
  (inmediato/parcial/tardío, vía qué registro), slippage frente al precio de
  decisión (cierre de señal y bid/ask al enviar).
- Salida: motivo (rebalanceo, señal, stop nativo, watchdog, intervención),
  y si hubo intervención humana, quién y por qué. Toda intervención marca el
  ciclo como no autónomo a efectos de H2.

### Por día (ciclo)
- Equity overlay y por sleeve desde el ledger único, posiciones, cash,
  utilización de capital, PnL neto del día y acumulado, comisiones del día.
- Precios benchmark del día (BIL, SPY, BTC y mezcla pasiva 85/15 SPY/BTC)
  del colector, con timestamp y fuente, en las mismas fechas que la
  serie principal también en pausa; gap/regret acumulado contra cada
  benchmark congelado.
- Estado de reconciliación contra broker (pasa/falla, diferencias), estado
  del kill switch, órdenes vivas, incidencias operativas.
- Categoría contable de cada evento: fill económico / canario técnico /
  shadow / propuesta sin ejecutar. Nunca se suman entre categorías.

Todo queda en el ledger único y en el reporte diario por categorías
(`Verdad_Economica_Spec.md` §3), con la serie `PAPER_SIMULADO_MUSE`
siempre separada de los fills IBKR reales: curvas distintas, ninguna
sustituye huecos de la otra ni se suman o promedian. Si un dato no se
puede registrar, se registra su ausencia con código de razón; no se
fabrica. **Valoración ausente** es dato ausente: se anota la última
valoración válida y su antigüedad en días, el periodo queda
**provisional** y pasa a **definitivo** cuando la valoración que lo
cierra llega, incorporando íntegro el retorno del intervalo. Nunca se
imputa retorno cero ni se elimina el día o el mes. El cash solo devenga
como BIL por el mecanismo documentado antes de usarlo (posición BIL
real/simulada registrada, o devengo con fuente, fecha y precio/yield
declarados); sin mecanismo o sin dato, valoración ausente/provisional,
no un yield inventado. En pausa se registra igualmente cada día:
posiciones y efectivo reales, benchmarks del día y rebalanceos omitidos.

## 4. Costos: qué cuenta como neto

- **Neto real:** comisiones efectivamente cobradas en paper + slippage
  realizado frente a precio de decisión. Es la serie principal.
- **Neto ×2:** la misma serie diaria recalculada duplicando comisiones y
  slippage realizados (no el modelo del backtest). Si el slippage realizado
  es cero o negativo por artefacto de paper, se aplica un suelo de 5 pb por
  lado sobre el nocional operado, como en el backtest, y se declara.
- El costo de transferencia entre sleeves es cero por construcción (overlay);
  se anota como optimismo conocido en cada reporte, no se inventa un costo.
- Comisiones y slippage de intervenciones, cierres forzados y salidas tras
  fallo operativo cuentan igual que los de la operativa normal, en ×1 y
  duplicados en ×2: el costo de que algo salga mal es parte de la serie.

## 5. Cómo se calcula P_éxito en vivo y se combina con el backtest

Tres cifras, siempre juntas, ninguna sola:

1. **P_backtest** = 0,882 / 0,874 (fija, del paquete v2). No se recalcula
   con datos nuevos: es la evidencia previa, con su sesgo declarado.
2. **P_vivo:** bootstrap por bloques de 21 días (10.000 réplicas de 252 días,
   misma definición: esperanza neta anualizada > 0 **y** retorno compuesto
   12 meses > 0) sobre la serie diaria neta en vivo **íntegra** — todos
   los días del calendario de inicio a endpoint, incluidos pausa, fallos
   e intervenciones —, base y ×2. Los días con valoración ausente no
   aportan retorno cero fabricado: mientras el hueco está abierto la
   cifra es provisional y se declara; al cerrarse, el retorno del
   intervalo completo entra íntegro (marcado con su longitud) y la cifra
   pasa a definitiva. Con 12 meses es muy ancha; se reporta con su n y
   sin maquillar.
3. **P_combinada (métrica de decisión):** bootstrap por bloques sobre la
   serie concatenada backtest + vivo, donde cada día de backtest entra con
   **peso α = 0,25** y cada día en vivo con peso 1 (muestreo ponderado de
   inicios de bloque). Justificación pre-registrada: el backtest tiene sesgo
   de selección y de era; descontarlo a ~700 días efectivos (~2,8 años)
   evita que 11 años optimistas ahoguen la evidencia real, sin tirar la
   información previa. Sensibilidad obligatoria en cada reporte: α ∈
   {0,1; 0,25; 0,5; 1,0}. La declaración de §6 usa α = 0,25; si la conclusión
   cambia con α, se dice.

Sin doble conteo: los días en vivo no entran en el backtest (la serie del
paquete v2 termina el 2026-12-15 y queda congelada), y el backtest no se
re-optimiza con datos en vivo. Si la spec cambiara, familia nueva y este
protocolo deja de aplicar.

## 6. Criterios de éxito, suspenso y descarte (fijados antes de correr)

Umbrales sin cambio por la enmienda 2026-12-20: estándar operativo
P ≥0,85 base y ×2 (esperanza neta >0, Sharpe neto ≥0,8; orden de Csar
2026-12-19, documento de arranque) y 0,90 como meta de excelencia /
declaración de validación, que es la regla detallada a continuación.
Todos se evalúan sobre la serie íntegra de §2.

**Declarar >90 % (éxito)** solo en el endpoint primario (24 meses) o en la
extensión (36), y solo si se cumplen **todas**:
- P_combinada (α = 0,25) ≥ 0,90 en base **y** en ×2.
- Vista operativa íntegra para declarar además autonomía demostrada:
  cero intervenciones humanas en ejecución/salida durante el periodo y
  reconciliación diaria sin fallos sin resolver. Si la vista operativa
  falla, la declaración económica se hace igual sobre la serie íntegra
  (con el fallo y sus costos dentro) y lo que no se declara es la
  operativa íntegra; el fallo nunca excluye días ni pérdidas.
- Drawdown realizado ≤ 25 % y correlación diaria entre sleeves ≤ 0,5 en
  cualquier trimestre (invalidaciones de la ficha §4 no disparadas).
- Costos reales dentro de lo modelado: comisión+slippage medio por
  rebalanceo ≤ 2× lo previsto por el modelo del backtest a igual nocional.

**Qué haría falta en la práctica** (simulación previa, vol 11,5 %, retorno
vivo constante; el ×2 real será algo peor que el sintético porque sus costos
también se duplican en vivo):

| Vivo | Retorno anual | P_comb base (α=0,25) | P_comb ×2 (α=0,25) |
|---|---|---|---|
| 12 meses | 0 % | 0,825 | 0,812 |
| 12 meses | +15,7 % (= CAGR backtest) | 0,898 | 0,852 |
| 12 meses | +25 % | 0,905 | 0,897 |
| 24 meses | 0 % | 0,767 | 0,707 |
| 24 meses | +15,7 % | 0,899 | 0,865 |
| 24 meses | +25 % | 0,922 | 0,940 |

Lectura honesta: replicar el CAGR del backtest durante dos años deja la
familia en ~0,90/0,87 — **suspenso, no declaración**. Cruzar el 90 % en base
y ×2 exige un vivo claramente mejor que el backtest (~+25 %/año sostenido)
o añadir evidencia de otra familia poco correlacionada. Esto se escribe
ahora para que nadie mueva la portería después.

**Suspenso:** P_combinada entre 0,70 y 0,90 en alguna de las dos series a los
24 meses, sin invalidación disparada → extensión única a 36 meses (§2).

**Descartar la familia** si ocurre cualquiera:
- P_combinada (α = 0,25) < 0,70 en base o ×2 en el endpoint primario.
- Drawdown realizado > 25 %, o correlación entre sleeves > 0,5 sostenida un
  trimestre, o P_combinada < 0,70 en cualquier revisión trimestral tras el
  mes 12 (invalidaciones de la ficha).
- Retorno neto vivo acumulado negativo a los 24 meses con P_vivo < 0,5.
- H2 rota de forma no reparable: salida no autónoma repetida, fills no
  reconocidos sin resolver, reconciliación fallida > 5 días de mercado
  (descarta la autonomía, no la medición).
Descartar = la familia deja de enviar órdenes en paper y se publica el
resultado completo, incluido el negativo; la serie económica (posiciones
y efectivo reales que queden, benchmarks) se sigue registrando hasta el
endpoint fijado. No se «ajusta» la spec para rescatarla: eso sería otra
familia y otro protocolo.

## 7. Reglas de parada y miradas intermedias

- **Pausa operativa inmediata de órdenes** (el calendario y la medición
  siguen; el mes cuenta): fill no reconocido al cierre del día,
  reconciliación fallida, orden viva no atribuida, kill switch activado,
  intervención humana en una salida. Durante la pausa se registran cada
  día posiciones y efectivo reales, benchmarks y rebalanceos omitidos
  con su causa. Se reanudan las órdenes solo con causa raíz documentada
  y, si el fallo es de reconocimiento/salida, nueva cualificación de
  salida autónoma; reanudar no desplaza el inicio ni el endpoint.
- **Miradas trimestrales:** solo seguridad e invalidación (§6) y calidad de
  datos. Está prohibido declarar éxito antes del endpoint primario, parar
  por «ya va bien» o extender por «casi llega» fuera de la extensión única.
  Esto evita el sesgo de parada opcional.
- **Parada por futilidad:** si a los 12 meses P_combinada < 0,60 en base y
  ×2, se pueden cesar las órdenes y descartar la familia sin esperar a
  los 24; la serie se sigue registrando hasta el endpoint para que el
  resultado publicado sea el íntegro, no el truncado.
- Todo cambio de código en la ruta de ejecución durante el periodo exige
  regenerar manifiesto, registrar el cambio y justificar que no altera la
  spec; si altera señales, tamaños o salidas, es familia nueva con su
  propia serie desde su propio inicio, y la serie de esta versión
  continúa hasta su endpoint. Ningún cambio reinicia este reloj.

## 8. Reporte y cadencia

Reporte diario automático por categorías y resumen mensual tras cada
rebalanceo programado (ejecutado u omitido), en **dos vistas separadas**:
(a) **económica íntegra** — curva principal neta ×1 y ×2 de inicio a la
fecha contra BIL y contra la mezcla pasiva 85/15 SPY/BTC rebalanceada
mensualmente en las mismas fechas (gap/regret, nunca PnL perdido),
retorno neto vivo acumulado, DD, costos realizados vs modelo, P_vivo y
P_combinada con sensibilidad α, marcando provisional lo que dependa de
valoración pendiente; (b) **calidad operativa** — disponibilidad de
registro, rebalanceos programados/ejecutados/omitidos, incidencias,
intervenciones y valoración pendiente (días y antigüedad). Actualización
a Csar solo ante logro, invalidación, pausa o endpoint — no ruido
mensual, salvo que él pida otra cadencia.

## 9. Brazo shadow del LLM (medición paralela, sin órdenes)

Del protocolo de `Evaluacion_LLM_Fase1.md` §6, integrado aquí para que corra
en el mismo periodo y con la misma verdad económica. El LLM no tiene
autoridad de broker en este brazo; las familias deterministas no esperan por
él ni ven sus propuestas antes de decidir.

- **Brazos pareados por ciclo elegible:** (A) determinista — la familia 85/15
  en paper (y cash como referencia); (B) LLM shadow con bundle acotado y
  congelado (resúmenes por familia y evidencia citada, no 297 KB de
  historia), emite propuesta completa o `NO_TRADE` con familia, tesis,
  predicción, horizonte e invalidación. En shadow puede decir `NO_TRADE`:
  si no, se mide obediencia, no juicio.
- **Congelación:** modelo, prompt, razonamiento, universo y elegibilidad
  hasheados al inicio; cualquier cambio reinicia el bloque. Presupuesto duro
  semanal de tokens e intentos fijado por Csar antes de arrancar, medido con
  `provider_consumption.py`.
- **Puntuación ejecutable:** bid/ask según lado en el instante de decisión
  más la latencia real del turno, fees IBKR ×1 y ×2; precio no verificable =
  observación indeterminada, con su tasa reportada. Categoría contable
  `SHADOW_LLM` separada: excluida de PnL real, cuarentena y estadísticas
  inyectadas al brazo determinista; resultados shadow no se inyectan al LLM
  hasta cerrar el bloque.
- **Etapa A — viabilidad:** 4 semanas y ≥100 ciclos elegibles. Solo
  supervivencia/latencia/costo: % válidas al primer intento y con ≤1
  reparación, % timeouts, rechazos por código, tokens por decisión aceptada
  y por propuesta válida, latencia p50/p95 del turno terminal. Si no pasa,
  no se gasta en economía.
- **Etapa B — economía:** ≥12 semanas y ≥60 operaciones shadow cerradas por
  brazo, lo que ocurra más tarde. Si en 12 semanas no genera 60 propuestas
  cerrables, eso es un resultado y se reporta, no se prorroga en silencio.
  Métricas: valor añadido neto por ciclo elegible (shadow − determinista,
  ×1 y ×2), esperanza neta shadow vs cash, calibración Brier cuando aplique.
- **Umbrales (fijados antes de correr):**
  - *Reinstaurar como operador* solo si supervivencia ≥90 % con ≤1
    reparación y timeouts ≤5 % (etapa A), tokens/decisión dentro de
    presupuesto, y en etapa B P(esperanza neta shadow >0 con costos ×2) ≥0,90
    **y** P(valor añadido neto vs determinista >0) ≥0,90 por bootstrap por
    bloques.
  - *Mantener como investigador-supervisor* si sus hipótesis producen ≥1
    familia que supera el mismo listón en trial prospectivo, o sus
    predicciones de degradación puntúan mejor que la base determinista.
  - *Retirar del loop* si falla la etapa A dos bloques seguidos, o valor
    añadido negativo con P ≥0,90 en etapa B, o costo por decisión >2×
    presupuesto. Retirar al LLM del loop no decide nada sobre Codex como
    programador: es otra decisión.
- **Nota de comparabilidad:** la familia 85/15 decide mensualmente y el LLM
  shadow por ciclo; el valor añadido se mide por ciclo elegible contra la
  cartera determinista vigente ese día, no contra una decisión mensual que
  el LLM no tuvo oportunidad de tomar. La asimetría se declara en el
  reporte, no se esconde.

## 10. Decisiones que quedan para Csar

1. ~~Arrancar o no, y cuándo~~ — decidido por Csar el 2026-12-19:
   arranca, señal 2026-12-31 y primer rebalanceo programado 2027-01-04,
   capital USD 10.000 (ver documento de arranque).
2. Presupuesto semanal duro de tokens/intentos para el brazo shadow LLM.
3. Confirmar α = 0,25 como descuento del backtest y el endpoint primario de
   24 meses (o fijar otros valores **antes** de arrancar).
4. Cadencia de actualización que quiere recibir.
