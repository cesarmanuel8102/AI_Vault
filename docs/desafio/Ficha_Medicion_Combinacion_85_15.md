# Ficha de medición — Combinación 85/15 (TSMOM ETFs + TSMOM BTC)

**Preparada:** 2026-12-16, a petición de Csar. **Actualizada:** 2026-12-19.
**Enmendada:** 2026-12-20 (medición íntegra, ver recuadro siguiente).
**Estado:** **arranque del protocolo paper ordenado por Csar el 2026-12-19.**
Estándar operativo vigente desde ese día: **P_éxito ≥0,85 en base y con
costos ×2**, esperanza neta positiva y Sharpe neto ≥0,8. El 0,90 queda como
meta de excelencia, no bloquea operar en paper. Con cash remunerado adoptado
(§2), la cifra honesta es **P 0,8937 base / 0,8813 ×2**, CAGR neto 16,34 %,
Sharpe 1,37 — cruza el estándar operativo con margen en ambas series.
Bootstrap P no es probabilidad calibrada de ganar dinero futuro; es la
métrica de decisión acordada.

> **Enmienda 2026-12-20 — serie económica principal íntegra (antes del
> arranque, sobre la versión del commit anterior `d21b96a5`).** Motivo: la
> redacción anterior permitía pausar el reloj y no contar los meses con
> fallo operativo, lo que excluiría de la medición justo los periodos
> malos (sesgo de supervivencia / parada opcional) e inflaría el
> resultado. Corrección, sin tocar capital (USD 10.000), inicio (señal
> 2026-12-31, primer rebalanceo programado 2027-01-04), benchmarks
> (BIL/SPY/BTC), costos ×1/×2 ni umbrales: **la serie económica principal
> incluye todos los días y meses desde el inicio fijado hasta el
> endpoint**; la pausa impide órdenes pero el calendario y los benchmarks
> avanzan; posiciones y efectivo reales, intervenciones, costos y
> pérdidas permanecen en la curva; todo rebalanceo omitido queda
> registrado; el primer fallo no desplaza el inicio. Detalle en §5.7–§5.10
> y test ejecutable en `tests_85_15/test_serie_economica_integra.py`.

## 1. Qué se mide, en una frase

El capital total del experimento como **una sola cartera**: 85 % en momentum
temporal multiactivo sobre ETFs (sleeve REGULAR) y 15 % en momentum temporal
sobre BTC (sleeve CONTINUOUS), con **rebalanceo mensual** entre sleeves para
volver al 85/15. La tesis no es que cada pieza sea excepcional — por separado
dan P 0,79 y 0,81 — sino que su correlación diaria es **0,15**, y la
diversificación con rebalanceo sube el Sharpe a ~1,32 y recorta el drawdown
máximo de −69 % (BTC solo) a −15,5 %.

## 2. Especificación exacta (congelada; cualquier cambio = familia nueva)

### Componente A — REGULAR (85 % del capital combinado)

- **Universo (9 ETFs):** SPY, QQQ, IWM, EFA, EEM, TLT, IEF, GLD, DBC.
- **Señal, al cierre del último día hábil del mes:** para cada ETF, fracción de
  los retornos trailing de 3, 6 y 12 meses (63, 126 y 252 días hábiles) que
  son positivos. Peso objetivo del ETF = esa fracción ÷ 9. Un ETF con las tres
  ventanas positivas pesa 1/9; con ninguna, 0. El resto queda en cash.
- **Volatility targeting 10 %:** el conjunto de pesos se escala por
  `min(1, 0,10 / vol realizada de la cartera, ventana 60 días, anualizada)`,
  recalculado a fin de mes. Sin apalancamiento (tope 1); el excedente, cash.
- **Ejecución:** señal con datos hasta el cierre t; órdenes efectivas en t+1.
- **Cash remunerado (adoptado 2026-12-19):** el cash del sleeve (media
  histórica 34,7 % del NAV combinado) se mantiene en instrumento de
  T-bills remunerado (p. ej. BIL o equivalente en IBKR paper), no en cash
  sin remunerar. Aportación medida: +64 pb/año netos, ΔP +0,0123/+0,0110.
  Es higiene de implementación, no edge. El benchmark de cash pasa a ser
  **cash remunerado** (§5.5).

### Componente B — CONTINUOUS (15 % del capital combinado)

- **Activo:** BTC únicamente (vía IBKR/Paxos en paper; ver §7, decisión abierta).
- **Señal fijada (decisión de Csar, 2026-12-19): retorno BTC a 252 días
  calendario (observaciones diarias cripto), señal al cierre de mes, efecto
  siguiente día hábil.** Si ese retorno es positivo → largo con el 100 % del
  sleeve cripto; si no → flat, todo en cash. Es la señal tipo
  Moskowitz–Ooi–Pedersen de 12 meses tal como se implementó y midió.
  Nota de medición de impacto (2026-12-19): la variante alternativa de 252
  observaciones alineadas a días ETF (≈365 días calendario) sale peor —
  P_éxito 0,8654/0,8523 y DD −23,3 % — frente a la cifra honesta vigente de
  esta definición calendario, P 0,8814/0,8703 y DD −15,7 %. Implementar la
  variante ETF sería operar otra estrategia, no la medida; queda descartada
  como definición de la spec.
- **Ejecución:** señal al cierre de mes; efecto el siguiente día hábil.

### Combinación

- Reparto inicial 85/15 del capital combinado. Dentro del mes, cada sleeve
  deriva con su resultado; **al cierre del último día del mes se rebalancea**
  de vuelta a 85/15 (transferencia entre sleeves).
- El rebalanceo no es decorativo: sin él, el peso de BTC deriva hasta dominar
  y la P_éxito cae a 0,79 con DD −68 %. Con rebalanceo anual, P 0,86–0,87.
- El costo de la transferencia entre sleeves no está modelado en el backtest
  (pequeño a esta escala, pero debe registrarse el real, §5).

## 3. Evidencia (backtest 2026-12-16, datos Yahoo hasta 2026-12-15)

Mismo motor y definición de siempre: costos IBKR del propio experimento
(ETF: comisión mínima USD 1/orden/instrumento + 5 pb/lado; cripto: 0,18 %,
mínimo USD 1,75 + 5 pb/lado), P_éxito = bootstrap por bloques de 21 días,
10.000 réplicas, fracción con esperanza neta anualizada > 0 **y** retorno
neto a 12 meses > 0, exigida en base y con costos ×2. Ventana común obligada
por BTC: 2015-10-02 → 2026-12-15.

| Cartera (rebalanceo mensual) | P_éxito base / ×2 | CAGR neto | Sharpe | Max DD | Vol |
|---|---|---|---|---|---|
| **85/15 + cash remunerado (vigente)** | **0,8937 / 0,8813** | 16,34 % | 1,37 | −14,9 % | 11,5 % |
| 85/15 sin remunerar (nocional real overlay) | 0,8814 / 0,8703 | 15,60 % | 1,32 | −15,7 % | 11,5 % |
| 90/10 | 0,882 / 0,868 | 12,1 % | 1,26 | −13,4 % | 9,5 % |
| 80/20 | 0,878 / 0,869 | 19,2 % | 1,34 | −19,6 % | 13,8 % |
| 75/25 | 0,873 / 0,866 | 22,8 % | 1,34 | −24,0 % | 16,3 % |
| Solo ETFs (misma ventana) | 0,793 | 5,0 % | 0,70 | −13,3 % | — |
| Solo BTC MOP (misma ventana) | 0,806 | 71,4 % | 1,24 | −69,1 % | — |

- No es un pico de filo de navaja: todo el tramo 10–30 % en BTC vive entre
  0,868 y 0,882 en base. El 85/15 comparte la mejor P del tramo con un DD
  contenido.
- Subperiodos (75/25 mensual, base): 2015–2019 CAGR 32,2 %, Sharpe 1,60 ·
  2020–2021 38,5 %, 1,77 · 2022 −6,6 % · 2023–2026 14,3 %, Sharpe 1,05,
  DD −12,3 %. Bootstrap solo con 2023–2026: P 0,857.
- Años negativos (75/25): 2018 −13,4 %, 2022 −6,6 %, y 2026 va −5,0 % al
  15-dic. Esto no gana siempre; es una cartera con mejor Sharpe que sus piezas.
- **Nota de corrección (2026-12-17):** las cifras de esta sección sustituyen a
  las del paquete v1 (0,880/0,871). El código original tenía un error de
  construcción de pesos («pegajosos»: un ETF nunca salía del todo) que hacía
  que lo medido no coincidiera con la spec de §2. Corregido solo eso, la
  conclusión no cambia y la P sube dos milésimas. Detalle en la adenda del
  paquete v2 (`02_evidencia/Adenda_Correccion_85_15_2026-12-17.md`).

### Cautelas que forman parte de la ficha

1. **0,8937/0,8813 cruza el estándar operativo 0,85, no el 0,90.** Csar bajó
   el estándar operativo el 2026-12-19 y ordenó arrancar el protocolo paper;
   el 0,90 sigue como meta de excelencia y listón para presentar el modelo
   como validado.
2. **Ventana 2015–2026 = era BTC.** Los CAGR están inflados por esa década y
   la P_éxito hereda ese régimen. El CAGR del 15,7 % no es una promesa; la
   magnitud defendible es el Sharpe ~1,3 y el DD contenido.
3. **Sesgo de selección:** los componentes son los mejores de la búsqueda
   previa, elegidos a posteriori. 0,88 es un techo optimista, no una
   estimación limpia. La medición en vivo es precisamente lo que lo corrige.
4. Costos recalculados a nocional real overlay (ETF USD 8.500 / BTC
   USD 1.500) tras auditoría externa del 2026-12-18: P 0,8814/0,8703 sin
   remunerar; con transferencia mensual entre sleeves pagada, 0,8759/0,8538.
   La contabilidad overlay hace ese costo cero por construcción (§7.2).

Código y datos: `~/workspace/proactivity/2026-12-16-combinacion/`
(`combinacion.py`, `robustez.py`, `resultados_*.json`, datos Yahoo).

## 4. Predicción cuantificada e invalidación (para la capa de aprendizaje)

- **Familia:** `COMBO_85_15_TSMOM` (versión 1, spec de §2 congelada).
- **Tesis:** dos fuentes de momentum poco correlacionadas (0,15), rebalanceadas
  mensualmente, producen esperanza neta positiva tras costos IBKR con
  volatilidad ~12 % anual y drawdowns del orden del −16 %.
- **Predicción:** retorno neto a 12 meses > 0 con probabilidad ~0,89 según el
  backtest (techo optimista, cautela 3); Sharpe realizado en el entorno de
  1,0–1,3 si el régimen se parece al medido.
- **Horizonte de juicio:** mínimo 12 meses de medición antes de concluir nada;
  con vol ~12 %, un trimestre negativo no invalida ni confirma.
- **Invalidación de la tesis (revisar, no auto-apagar):** correlación diaria
  entre sleeves sostenida > 0,5 durante un trimestre; o drawdown realizado
  peor que −25 %; o P_éxito re-estimada con datos en vivo cayendo por debajo
  de 0,70. Cualquiera de las tres obliga a reexaminar la familia con Csar,
  no a ajustar parámetros sobre la marcha.

## 5. Cómo se mide dentro del experimento (veredicto de Csar, 2026-11-15)

Sin arquitectura nueva: reutilizar el ledger existente
(`sleeve_ledger_events` como fuente económica autoritativa).

1. Cada operación de la familia se enlaza a: familia `COMBO_85_15_TSMOM`,
   tesis y predicción de §4, horizonte, invalidación, costos y break-even
   previstos **al tamaño real de la posición** (no a nocional completo del
   sleeve), y resultado neto real con costos reales al cierre.
2. Resumen por familia mantenido y superviviente a la compactación del
   prompt: n, PnL neto medio, win rate, ganancia/pérdida media, esperanza,
   intervalo de incertidumbre, régimen y antigüedad de la evidencia.
3. Las categorías, siempre separadas y nunca sumadas: fills económicos
   del modelo, fills técnicos de canarios, simulaciones shadow, propuestas
   que nunca llegaron al broker, y dentro de lo económico la serie
   `PAPER_SIMULADO_MUSE` separada de los fills IBKR (§5.9). Si la familia
   se mide primero en shadow (§7), sus resultados viven en la categoría
   shadow, con bid/ask observables, y jamás se mezclan con fills reales
   ni con la serie simulada.
4. Reporte diario por sleeve y combinado: PnL neto real, comisiones y costos
   (incluido el costo real de la transferencia mensual entre sleeves),
   utilización de capital, y diferencia contra benchmarks congelados.
5. **Benchmarks congelados** (decisión de Csar; cash remunerado desde
   2026-12-19): REGULAR = cash remunerado (BIL) y SPY;
   CONTINUOUS = cash remunerado y BTC. Para el combinado, el benchmark natural es la
   mezcla 85/15 de SPY/BTC buy-and-hold rebalanceada mensualmente, fijada
   antes de empezar. La diferencia se reporta como **benchmark gap/regret,
   nunca como PnL perdido**.
6. Al principio todo es informativo: la medición no bloquea métodos, no
   fuerza operaciones fuera de las reglas de la propia familia y no autoajusta
   límites ni parámetros. Cambiar cualquier parámetro de §2 crea una versión
   nueva de la familia, con su propio historial; la serie de esta versión
   sigue registrándose hasta su endpoint con las posiciones y el efectivo
   reales que queden, no se borra ni se acorta.
7. **Serie económica principal íntegra (enmienda 2026-12-20):** todos los
   días y meses desde el inicio fijado (señal 2026-12-31; primer
   rebalanceo programado 2027-01-04, se ejecute o no) hasta el endpoint
   forman la curva principal, sin excluir ninguno por pausa, fallo
   operativo, intervención o rebalanceo omitido. La pausa impide órdenes;
   el calendario, las posiciones y el efectivo reales y los benchmarks
   siguen avanzando y valorándose. Intervenciones, cierres forzados,
   costos y pérdidas entran en la serie con su costo real (y su réplica
   ×2). Cada rebalanceo omitido se registra como tal, con causa; el
   primer fallo no desplaza el inicio ni reinicia el reloj.
8. **Valoración ausente:** es dato ausente, no cero. Se registra la
   última valoración válida y su antigüedad en días; el periodo queda
   marcado **provisional** hasta que llega la valoración que lo cierra,
   y entonces el retorno del intervalo completo entra íntegro como
   **definitivo**. Nunca se imputa retorno cero ni se elimina el día o
   el mes. El cash solo devenga como BIL por el mecanismo documentado
   antes de usarlo (posición BIL real/simulada registrada, o devengo con
   fuente, fecha y precio/yield declarados); sin ese mecanismo o sin
   dato, la valoración es ausente/provisional, no un yield inventado.
9. **Categorías separadas, nunca fusionadas:** la serie
   `PAPER_SIMULADO_MUSE` (fills simulados de Muse) y la de fills IBKR
   reales en paper son curvas distintas, cada una íntegra en su
   categoría. Ninguna sustituye huecos de la otra ni se suman o promedian.
10. **Dos vistas, siempre juntas y nunca mezcladas:** (a) **económica
    íntegra** — curva principal neta ×1 y ×2 contra BIL y contra la
    mezcla pasiva 85/15 SPY/BTC rebalanceada mensualmente, en las mismas
    fechas de inicio a endpoint (gap/regret, nunca PnL perdido); (b)
    **calidad operativa** — disponibilidad de registro, rebalanceos
    programados/ejecutados/omitidos, incidencias, intervenciones y
    valoración pendiente (días y antigüedad). Que la vista (b) falle no
    retira días, meses ni pérdidas de la vista (a); solo impide declarar
    la operativa íntegra/autónoma.

## 6. Qué NO es esta ficha

- No es una orden de operar ni una promesa de rentabilidad: es una propuesta
  de medición con la evidencia y las cautelas de §3.
- No revive los valores rechazados de la v1 (25 pb, 2×, 0,5 %, 1,5 %, 6 %,
  presupuesto de exploración, cuotas de operaciones): ninguno se codifica
  como límite, cuota o disparador.
- No toca la autonomía del agente fuera de esta familia: si se adopta, la
  familia opera con sus reglas fijas como una fuente más de evidencia
  medida, no como sustituto del mandato del experimento.

## 7. Decisiones de Csar (las tres, tomadas el 2026-12-16)

1. **Modo de medición — DECIDIDO por Csar el 2026-12-16: asignación real en
   paper.** La familia opera con capital del experimento y sus fills cuentan
   como económicos (categoría 1 de §5.3), no como shadow.
2. **Capital — DECIDIDO por Csar el 2026-12-16: contabilidad overlay, sin
   mover capital entre sleeves.** Cada sleeve conserva su asignación actual;
   la familia se mide como una cartera contable 85/15 sobre el capital
   combinado, con las órdenes dimensionadas a los pesos overlay y el
   rebalanceo mensual como reseteo contable. Implicación honesta: al no haber
   transferencia real entre sleeves, el costo de transferencia es cero por
   construcción — una pequeña optimismo frente a operar el reparto con
   capital real, que debe recordarse al leer los resultados.
3. **Vía de ejecución cripto — CONFIRMADO por Csar el 2026-12-16: BTC en
   paper por IBKR/Paxos** es la ruta del experimento para el componente B.
4. **Señal BTC — FIJADA por Csar el 2026-12-19: 252 días calendario**
   (observaciones diarias cripto), §2 componente B.
5. **Cash remunerado — ADOPTADO el 2026-12-19** (§2): el cash cobra yield
   de T-bills; benchmark de cash = cash remunerado.
6. **Estándar operativo — BAJADO por Csar el 2026-12-19 a P ≥0,85 base y
   ×2** (esperanza neta >0, Sharpe neto ≥0,8) y **arranque del protocolo
   paper ordenado** ese día. El 0,90 queda como meta de excelencia.
