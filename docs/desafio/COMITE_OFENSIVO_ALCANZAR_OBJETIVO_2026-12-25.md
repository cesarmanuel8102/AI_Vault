# Comité ofensivo: cómo alcanzar el objetivo — 2026-12-25

Orden de Csar: el comité anterior fue defensivo y pobre para el objetivo.
Este comité propone cómo alcanzarlo: sistema que aprende y opera con
ganancias sostenidas, mayor dinero posible con riesgo controlado, sin
presentarlo válido hasta P > 0,90 neto de costes y con costes ×2.

Roles: proponente, escéptico constructivo, juez, market maker, quant,
riesgo, ejecución, microestructura y auditor.

## Tesis central

No falta otra estrategia completa: falta **un overlay de opciones pequeño,
definido en riesgo y descorrelacionado** sobre lo ya ganado, más higiene
que suma sin consumir riesgo.

- Núcleo: 85/15 + BIL, P 0,8937/0,8813, CAGR ~16,3 % (~USD 1.630/año
  sobre USD 10.000), Sharpe 1,37, DD −14,9 %. Opera en paper.
- Cruzar 0,90 exige solo +2,5 % de retorno por unidad de riesgo, pero eso
  puede ser ruido de bootstrap. Meta seria del comité: **P ≥ 0,92 base y
  P > 0,90 con costes ×2**, también en exceso sobre BIL. Diluir con cash
  para subir P sacrificando dinero es gaming y queda prohibido.
- Un overlay con Sharpe 0,5–0,7 y correlación ~0, a ~30 % de la
  volatilidad del núcleo, llevaría P a ~0,91–0,92 y sumaría
  ~USD 180–250/año. Con correlación 0,30 apenas llega a 0,90: **la
  correlación en meses malos importa más que el Sharpe**.
- Presupuesto de riesgo del overlay: pérdida máxima por operación
  ≤ USD 150–250 (1–2,5 %), riesgo definido total abierto
  ≤ USD 1.000–1.500, arrastre anual máximo 2,5 % de cartera.

## Rutas ofensivas (priors del comité, no mediciones)

Probabilidad = juicio previo de cruzar la puerta/estándar en 12 meses.
Dinero = incremental neto esperado sobre USD 10.000 si funciona;
ponderado incluye fracaso con pérdida acotada.

| # | Ruta | Mecanismo / quién paga | P ≥0,85 | P cartera ≥0,90 | USD/año si funciona | USD/año ponderado |
|---|---|---|---:|---:|---:|---:|
| 1 | VRP condicional: put spread/condor SPY-QQQ 14–21 DTE, delta 10–16, crédito/ancho ≥0,30, solo IV30−RV20 en tercil alto y VIX en contango | Coberturistas que sobrepagan seguro bajista; vendemos solo cuando la prima es rica, no siempre (no resucita el put spread incondicional muerto) | 35 % | 22 % | +400 a +900 | ~+140 |
| 2 | Term structure/eventos macro: calendar/condor vender IV frontal rica vs trasera ~28 DTE ante CPI/FOMC/NFP | Hedgers urgentes de evento programado; prima fechada y conocida | 30 % | 18 % | +300 a +700 | ~+90 |
| 3 | Skew relativo: vender put spread rico / comprar call spread barato, skew 25Δ percentil ≥80, normalizado por delta | Demanda estructural de puts OTM y notas estructuradas | 28 % | 16 % | +300 a +700 | ~+80 |
| 4 | Earnings IV crush definido: calendar/diagonal mega-caps líquidas, débito ≤USD 200, movimiento implícito ≥1,25× mediana histórica | Especuladores de earnings que compran movimiento (lo contrario del straddle comprado descartado); riesgo = gap | 25 % | 15 % | +500 a +1.100 | ~+75 |
| 5 | Dispersión implícita índice vs componentes | Correlación implícita > realizada; pagan compradores de puts del índice | 15 % a USD 10k | 10 % | +800 teórico | ~0 capturable: demasiadas patas, spread y margen a este tamaño |
| 6 | Gamma/pinning 0–2 DTE | Flujos de dealers y lotería 0DTE | 15 % | 8 % | +900 teórico | ~0: selección adversa máxima, somos el lado lento; solo medición |

Orden ofensivo: **1 → 2 → 3 → 4**. VRP condicional y term structure se
miden rápido en SPY/QQQ líquidos; skew aporta descorrelación; earnings
diversifica por evento. Dispersión y gamma quedan como exploración barata
con muerte rápida si la fricción mata el crédito ejecutable.

## Palancas de cartera (suman sin nueva familia)

| Palanca | Efecto plausible | USD/año | Probabilidad de aportar |
|---|---|---:|---:|
| Sizing por volatilidad realizada 60d, escala 0,70–1,15×, solo rebalanceo mensual, una regla prerregistrada | Sharpe +0,05 a +0,15, DD −12/−14 %, P +0,01 a +0,02 | +50 a +150 | 45 % |
| JAAA sobre BIL (shadow en curso, adopción solo a 12 meses con sí de Csar) | +20 a +40 pb, P +0,002 a +0,005 | +20 a +40 | 55 % |
| Small-value cubierto (shadow ≥12 meses) | +20 a +60 pb si el efecto es real | +20 a +60 | 40 % |
| Histéresis/bandas de rebalanceo anti-whipsaw | +10 a +30 pb, P +0,002 a +0,006 | +10 a +30 | 50 % |
| Put spread de cola, presupuesto ≤1,5–2 %/año (no collar permanente: vender calls ataca la cola derecha del TSMOM) | DD −11/−13 %, P 0,90–0,915, a costa de CAGR | −30 a −130 | Solo si cada 100 pb de arrastre compra ≥20 % menos DD estresado |
| Provisión de liquidez pasiva: combo límite a mid, escalera paciente | Multiplicador de ejecución de toda ruta | +200 a +600 vs cruzar spread | 80–90 % de que mejora cualquier ruta |

Kelly/apalancamiento no crea P: multiplica media y volatilidad. Escalar
1,10–1,20× solo después de validar P ≥0,92 base y >0,90 ×2.

## Escenario combinado honesto

| Escenario | CAGR neto | USD/año | DD | P base/×2 |
|---|---:|---:|---:|---:|
| Actual 85/15+BIL | 16,3 % | 1.630 | −14,9 % | 0,894/0,881 |
| + JAAA, rebalanceo, histéresis | 16,6–17,0 % | 1.660–1.700 | −14/−15 % | 0,900–0,908 / 0,888–0,898 |
| + sizing por volatilidad validado | 16,8–17,6 % | 1.680–1.760 | −12/−14 % | 0,908–0,918 / 0,896–0,908 |
| + overlay opciones descorrelacionado | 18,0–19,5 % | 1.800–1.950 | −12/−15 % | 0,918–0,930 / 0,905–0,920 |

Probabilidad del comité de alcanzar P ≥0,92 base y >0,90 ×2 en 12 meses
ejecutando esta secuencia: **30–40 %**. De cruzar 0,90/0,90: **45–55 %**.
De que al menos una ruta de opciones cruce la puerta del 85 %: **50 %**.

## Qué falta construir

1. **Logger NBBO IBKR paper**: bid/ask/size/timestamp por pata y combo,
   mid, natural, IV/griegas, crédito/ancho, spread como % del crédito.
   Sin esto, todo backtest a mid es ficción. (Diseñado 2026-12-25, falta
   validar en sesión real.)
2. **Motor de límite paciente**: combo a mid, pasos de 0,01 hacia natural,
   cancelar si el subyacente invalida la tesis. Meta: fill a mid o mejor
   en ≥60 % de entradas.
3. **Markouts de selección adversa**: precio del combo 1 min, 5 min y al
   cierre tras el fill. Si nos llenan solo contra nosotros, la prima es
   veneno.
4. **Guardas duras**: rechazar si spread natural−mid >15–20 % del crédito;
   nada naked; cerrar antes de expiración; calendario de
   dividendos/asignación americana.
5. **Matrix como veto/sensor ofensivo**: reducir tamaño o vetar en estados
   prerregistrados adversos; registrar predicción/invalidación/resultado
   por familia. El shadow LLM solo cuenta si supera al determinista en
   decisiones ejecutables tras costes.

## Secuencia priorizada medible

### 30 días
- Congelar spec 85/15+BIL en paper; tabla única de atribución (retorno,
  exceso sobre BIL, costes ×1/×2, turnover, DD, correlaciones).
- Prerregistrar rutas 1–4 y palancas sizing/histéresis/cola: señal,
  pagador, predicción, tamaño, muerte, antes de mirar P&L.
- Conteo 2026 primero, sin mirar dinero: VRP ≥30 entradas no solapadas,
  term/eventos ≥20, skew ≥30 días, earnings ≥20. Debajo del mínimo,
  inoperable y sin retocar umbrales (regla de Csar; mínimo general ≥12,
  estos conteos son el mínimo prerregistrado de cada familia).
- Validar logger NBBO en sesión real IBKR.

### 90 días
- Medir una vez cada familia que pase conteo: ejecutable a bid/ask,
  comisiones IBKR, base y ×2, intentadas vs ejecutadas, dirección y
  movimiento vs equilibrio cuando aplique.
- Juzgar como overlay: incremento neto sobre 85/15+BIL, correlación total
  y en peores deciles del núcleo, DD añadido, P combinada base/×2.
- Familia que cruce puerta 85 % entra a shadow/paper con 25 % de su
  riesgo objetivo, no a tamaño completo.
- Decisión ELON/SPCX: shadow prospectivo ≥60 ops/6 meses o cierre.

### 365 días
- Adopción o muerte de JAAA y small-value tras ventana completa.
- Escalar overlay por escalones trimestrales del 25 % si mantiene
  correlación baja y esperanza ×2 positiva.
- Considerar 1,10–1,20× solo con P ≥0,92 base, >0,90 ×2, DD estresado
  compatible y financiación medida.
- Reauditoría con datos no usados para elegir componentes; si P cae bajo
  0,90 se declara, no se cambia la ventana.

## Matar o escalar

Matar si: mejora P base pero empeora ×2; correlación en meses malos
>0,40; arrastre >2,5 %/año; esperanza ×2 ≤0; n <30 en familia de
eventos; fills no realizables a mid con haircut; sizing sube turnover sin
Sharpe fuera de muestra +0,05. Sin retoque de umbrales.

Escalar solo si: mecanismo declarado antes de medir, P combinada
≥0,92 base y >0,90 ×2, dinero esperado sube sin DD estresado
proporcional, correlación adversa baja con datos prospectivos.

## Conclusión del juez

La ruta al objetivo no es defender lo ganado ni buscar un decimal
favorable: es **atacar con un overlay de opciones que cobra a un pagador
forzado, medido ejecutable, descorrelacionado en el crash**, mientras la
higiene (carry, sizing, anti-whipsaw, ejecución pasiva) suma pb reales.
Si funciona: de ~USD 1.630 a ~USD 1.800–1.950/año sobre USD 10.000 con
DD −12/−15 % y P 0,92+. Probabilidad honesta de lograrlo en 12 meses:
30–40 %. Es la mejor apuesta ofensiva disponible sin inventar edge.
