# Tanda de familias 3 — pre-registro para QuantConnect (2026-12-18)

Autorización: Csar, 2026-12-18 — avanzar autónomamente analizando y
probando todo lo que contribuya al objetivo; incorporar estrategias con
libertad bajo la disciplina acordada (hipótesis y expectativa escritas
antes de correr, spec congelada, una medición por familia, descarte sin
retocar parámetros). Añadido del mismo día: screener de selección de
activos como parte de la spec del momentum cross-sectional, con
comparación controlada con/sin screener. QC valida implementación y
mecánica con datos ejecutables; no crea edge. IBKR solo lectura
disponible si hace falta (no se usa en esta tanda).

Listones vigentes: **validada** = P_éxito > 0,90 base y con costos ×2;
**positiva** (nivel nuevo, 2026-12-18) = esperanza neta positiva en base
y ×2, P ≥ 0,80 y Sharpe neto ≥ 0,8. Solo el 85/15 cumple hoy el nivel
positiva (0,8814/0,8703, CAGR 15,6 %, Sharpe 1,32, DD −15,7 %).

Contexto que esta tanda no repite: Fases 2/4 descartaron 21+ candidatas;
opciones put-spread mensual medida en QC y descartada (CAGR 1,98 %,
Sharpe −0,063); tanda 2 medida y descartada entera (overnight Sharpe
0,098, pares Gatev −0,105, PEAD 0,156); inventario del hive
(`hive/INVENTARIO_HIVE_AI_VAULT.md`): ~25 familias, 18/21 con Sharpe
negativo en QC, shortlist de 3 hipótesis re-especificadas. Esta tanda
mide esa shortlist más una idea nueva de Muse. La aritmética de la
Fase 4 sigue vigente: tercera fuente a peso 20–25 % y corr ≤ 0,2
necesita Sharpe neto ~0,9–1,2. **Expectativa global escrita antes de
correr: ninguna de las cuatro alcanza ese perfil ni el nivel positiva;
son falsificaciones baratas y bien ordenadas. Si alguna sorprende por
encima de su expectativa, se trata como sospechosa de
artefacto/selección hasta demostrar lo contrario.**

Filtro de diseño a USD 10.000 (heredado de la tanda 2): la comisión
mínima USD 1/orden mata la rotación diaria amplia; toda familia
superviviente tiene nocional por orden ≥ ~USD 500 o instrumento con
comisión por contrato pequeña (microfuturo) y rotación acotada.

Ventana común: 2016-01-01 → 2026-12-01, capital USD 10.000, fees QC por
defecto registrados aparte y fricción del experimento aplicada en el
análisis posterior sobre logs (acciones: mín. USD 1 + 5 pb/lado;
microfuturo: ~USD 0,62/contrato/lado todo incluido + 1 tick de
slippage/lado; opciones: la de la medición anterior). ×2 = doble
fricción en ese análisis. Una corrida por familia (más la corrida
control sin screener, declarada abajo). Correlación con el 85/15 sobre
retornos diarios contra `equity_diaria_local_overlay.csv` en ventana
común.

**Criterio de descarte común:** Sharpe neto < 0,6, o corr con 85/15
> 0,4, o CAGR neto ×2 ≤ 0 → descartada como tercera fuente, sin
variantes. Pasar solo gana medirse combinada con el 85/15 en la rejilla
pre-declarada 10/15/20/25/30 %, no desplegarse. Ningún resultado se
presenta como válido por debajo de P > 0,90 base y ×2.

---

## Familia A — MR_INTRADIA_MES: reversión intradía en microfuturo

**Hipótesis.** Linaje PF100 del hive (única familia del repo con OOS
+14,09 % y stress 2020 +0,15 %, DD 2,9 %, aunque superviviente de
stages/grids y con 2/5 años sin pasar). Se re-especifica limpia desde
literatura publicada — RSI(2) de Connors, solo largo, salida el mismo
día — sin tocar ningún parámetro del PF100 original. Intradía y plano
cada noche ⇒ descorrelación plausible con el 85/15 (corr objetivo
< 0,25). MES es medible en QC y operable en la cuenta paper (contrato
resoluble verificado 2026-12-18; datos de futuros en IBKR solo
retrasados, irrelevante para QC).

**Expectativa numérica antes de correr.** Ventana efectiva desde
2019-05 (lanzamiento de MES; antes no hay datos y no se sustituye por
ES: a USD 10.000 el ES tiene nocional ~USD 350k y margen > capital).
Trades 60–140/año, 1 contrato (nocional ~USD 25–35k, apalancamiento
efectivo ~3× sobre el capital de medición, declarado). CAGR neto
−2 % a +6 %, Sharpe neto −0,2 a 0,5, vol 4–9 %, DD −6 % a −15 %,
corr −0,1 a 0,25. La fricción (comisión + 1 tick/lado ≈ USD 3,7 ida y
vuelta ≈ 0,74 puntos de MES) exige que la reversión media supere ~1
punto por trade; la literatura RSI2 intradía post-2015 es escéptica.
Esperado: descarte.

**Spec congelada** (`mr_intradia_mes_qc.py`, minuto):
- MES continuo para señal (backwards ratio, open interest), órdenes al
  contrato mapeado. Barras de 30 min agregadas manualmente; RSI(2)
  clásico sobre cierres de 30 min del día (sin arrastrar días).
- Entrada 10:00–15:00 ET, máximo 1 trade/día, 1 contrato largo si
  RSI(2) < 10 al cierre de una barra de 30 min. Salida si RSI(2) > 70
  o cierre forzado 15:55 ET. Sin stops, sin lado corto, sin re-entrada.
- Logs: ENTRADA/SALIDA_RSI/CIERRE_EOD con RSI, precio, equity, fees.

**Costos.** ~100 trades/año × ~USD 3,7 ≈ USD 370/año ≈ 3,7 % del
capital en base, 7,4 % en ×2. Es el riesgo principal y está en la
expectativa.

## Familia B — ORB_RVOL: opening range breakout con relative volume

**Hipótesis.** «Stocks in play» (Zarattini & Aziz 2023): el breakout
del rango de los primeros 5 minutos solo tiene edge en nombres con
volumen relativo anormal ese día. No es la versión del hive
(intraday_momentum −44 % sin RVOL ni selección). La réplica exacta
publicada usa universo amplio y riesgo 1 % por trade; a USD 10.000 eso
es inmedible (mínimos de comisión), así que se declara la adaptación:
universo fijo de 30 mega-líquidas, máximo 2 nombres/día.

**Expectativa numérica antes de correr.** Días con candidato RVOL ≥ 2
en 30 nombres: frecuentes pero concentrados en earnings/eventos;
trades efectivos 80–200/año. CAGR neto −6 % a +4 %, Sharpe neto −0,4 a
0,3, vol 8–15 %, DD −15 % a −35 %, corr 0,1–0,35. Bruto puede ser
positivo (la literatura reporta Sharpe bruto ~1 en universo amplio con
costos institucionales); a USD 500–2.500 por orden con mínimo USD 1 y
slippage de breakout, lo esperado es que la fricción se lo coma.
Sesgo de supervivencia del universo fijo declarado y descontado.

**Spec congelada** (`orb_rvol_qc.py`, minuto, 30 nombres):
- Rango = máximo/mínimo 9:30–9:34 ET. RVOL = volumen de esos 5 min /
  media de los 14 días previos en el mismo intervalo (historia
  acumulada en la corrida; 15 días de calentamiento sin operar).
- Candidatos RVOL ≥ 2,0; se toman los 2 de mayor RVOL. Entrada a
  mercado si el cierre de minuto cruza el máximo del rango antes de
  las 12:00, USD 2.500 por nombre. Stop a mercado si cae bajo el
  mínimo del rango. Cierre forzado 15:55. Solo largo, sin re-entrada.
- Logs: CANDIDATO con RVOL y rango; ENTRADA/STOP/CIERRE_EOD con fees.

**Costos.** ~150 trades/año × 2 órdenes × (USD 1 + spread/slippage de
breakout ~5–15 pb sobre USD 2.500) ≈ USD 450–750/año ≈ 4,5–7,5 % en
base. Principal sospechoso de matar la familia, declarado antes.

## Familia C — MOMENTUM_XS_MENSUAL con screener (+ control sin screener)

**Hipótesis.** Momentum cross-sectional 12-1 (Jegadeesh & Titman 1993)
en nombres líquidos, rebalanceo mensual y baja rotación: complemento
natural del TSMOM del 85/15. Tensión declarada: la tanda 2 descartó en
diseño esta familia por adyacencia al sectorial top-3 de Fase 4
(P 0,792/0,783, corr 0,469, rinde menos que SPY); se mide ahora porque
la cola del catálogo hive V3 la priorizó y cerrar el espacio con
números también es avance. Cuenta en multiplicidad como variante
adyacente, no como familia independiente.

**Screener (añadido de Csar 2026-12-18).** Filtros mecánicos
point-in-time previos a la señal, sobre universo fundamental QC
punto-en-el-tiempo (sin supervivientes a posteriori):
- Liquidez: dollar volume ≥ USD 50 M (último publicado por QC).
- Precio mínimo ≥ USD 10.
- Volatilidad realizada 60d anualizada en [10 %, 60 %] (rango
  operable: fuera tanto el nombre muerto como el explosivo).
- Calidad de tendencia: cierre > SMA200 y SMA50 > SMA200.

**Revisión del screener-protocol-v3 del repo** (rama lateral
`codex/day1-screener-protocol-v3`, `ibkr_paper_30d/screener_trial/`):
se toma (1) la idea de filtros deterministas mecánicos previos al
ranking (precio mínimo USD 5, spread máximo 15 pb en el protocolo);
(2) penalizar fricción en la selección; (3) la comparación pareada
contra un brazo mecánico/control con denominadores e indeterminados
retenidos, que aquí se traduce en la corrida control sin screener y en
logs SCREEN con excluidos por motivo. Se descarta: ranking intradía
por retorno de 1 día menos spread (perseguir el movimiento de ayer, lo
contrario de una señal mensual), brazos LLM A/B, maquinaria de sleeves
y presupuestos de peticiones, y la exigencia de quotes en vivo con
frescura de 120 s (intradía; aquí la señal es mensual y QC da el
universo PIT). El spread en vivo no es medible en la selección diaria
de QC sin coste de cómputo desproporcionado: se sustituye por el filtro
de dollar volume, declarado.

**Comparación controlada secundaria pre-registrada.** Dos corridas
idénticas salvo el flag SCREENER (`momentum_xs_mensual_qc.py` True;
`momentum_xs_sin_screener_qc.py` False; diff verificado: solo flag y
título): mismo periodo, señal, tamaño y costos. El screener se gana su
sitio solo si, frente al control, mejora Sharpe neto **y** CAGR ×2 sin
empeorar el DD más de 3 pp. Si no, el screener se descarta tal cual
(sin retocar umbrales) y la familia se juzga por la mejor de las dos
solo a efectos de descarte — nunca se elige la ganadora como «la spec»
sin nuevo pre-registro, para no convertir la comparación en selección.

**Expectativa numérica antes de correr.** CAGR neto 6–12 %, Sharpe
neto 0,4–0,8, vol 13–18 %, DD −25 % a −40 % (crash de momentum
incluido), corr con 85/15 0,4–0,6 → descarte probable por
correlación aunque el Sharpe aguante. Screener: efecto esperado
pequeño (±0,1 de Sharpe); si el screener «mejora» mucho, sospechar
artefacto antes que celebrar.

**Spec congelada** (ambos archivos, diaria):
- Universo: fundamental QC, dollar volume > USD 20 M, precio > USD 10,
  máximo 100 por dollar volume. Cierres diarios acumulados en corrida.
- Señal 12-1 = retorno de t−252 a t−21. Primer día hábil de mes: top
  20 elegibles a USD 500/nombre; venta de posiciones fuera del
  objetivo; los que quedan no se re-ponderan (baja rotación declarada).
  Solo largo, sin stops. Calentamiento ~13 meses sin operar.
- Logs: SCREEN con elegibles y excluidos por motivo; COMPRA/VENTA/
  SKIP_CAJA; REBAL mensual con equity y fees.

**Costos.** Rotación mensual esperada 25–45 % del libro: ~8–16
órdenes/mes ≈ 100–190/año; mínimos USD 1 sobre USD 500 = 20 pb/orden
≈ 2–3,8 %/año en base antes de spread. En ×2 puede comerse la prima en
universo mega-líquido, y así está escrito.

## Familia D — PUTSPREAD_IVR: venta de vol solo con IV rank alto

**Elección entre las dos ideas nuevas de Muse.** Se elige venta de
volatilidad condicionada por IV rank sobre roll yield en futuros de
materias primas, por medibilidad en QC: la infraestructura de combo de
opciones ya funcionó el 2026-12-18 (orden única `Leg.create` ratio
−1/+1, asignación limpiada, 77 entradas medidas), las cadenas
históricas con bid/ask e IV existen en la cuenta, y la única
diferencia frente a la familia ya descartada es una condición con
mecanismo — falsificable en una corrida. **Roll yield queda registrado
como no elegido**: exige estructura temporal completa por materia prima
(front vs siguiente) con snapshots de cadena de futuros en QC de
calidad no verificada, contabilidad de roll y mapeo de contratos que
introducen artefactos difíciles de auditar desde el laboratorio web,
micros de materias primas limitados (MCL/MGC) que a USD 10.000
concentran el libro en 2–3 nombres, y margen de futuros sin datos en
vivo en IBKR para contrastar. No se descarta como hipótesis; se aparca
hasta verificar datos de cadena de futuros en QC, y contaría como
familia nueva con su propio pre-registro.

**Hipótesis.** La prima de varianza (VRP) no es constante: vender
seguro cuando está caro frente a su propio año (IV rank alto) captura
la prima donde existe y evita vender barato en regímenes de vol baja,
donde la familia incondicional ya demostró no ganar (CAGR 1,98 %,
Sharpe −0,063). Es variante condicionada de un descarte y cuenta en
multiplicidad como tal; el mecanismo es la única justificación.

**Expectativa numérica antes de correr.** Entradas solo en ~35–55 %
de los viernes elegibles (IVR ≥ 0,50 y sin posición): ~25–40 spreads
en la ventana tras calentamiento. CAGR neto 2–5 %, Sharpe neto 0,1–0,5,
DD −10 % a −25 %, corr 0,3–0,45. Mejor que la incondicional en Sharpe
por construcción de la hipótesis, pero por debajo del perfil necesario
y probablemente del criterio 0,6. Esperado: descarte, con valor de
cerrar la vía «vender vol siempre» y su variante condicionada.

**Spec congelada** (`putspread_ivr_qc.py`, minuto, SPY):
- IV ATM diaria 15:30 ET: vencimiento ~30 días (20–50), strike más
  cercano a spot, media de IV put/call. IV rank = percentil de la IV
  de hoy en las últimas 252 observaciones (mínimo 60 para operar,
  ~3 meses de calentamiento declarado).
- Viernes 15:30, sin posición y IVR ≥ 0,50: credit put spread
  vencimiento ~30 días, corta delta −0,25, larga ancho 1,5 % del spot,
  tamaño por pérdida máxima ≤ 10 % del equity (mínimo 1), orden combo
  única. Sin cierre anticipado, stop ni roll. Asignación → venta
  inmediata de acciones.
- Logs: ENTRY con IV/IVR/delta/ancho/crédito; SKIP_IV con motivo;
  ASSIGNMENT_CLEANUP.

**Costos.** Los de la medición anterior (fees QC por pata + spread de
opciones en la fricción del análisis; ×2 doble). Menos trades que la
incondicional ⇒ menos arrastre absoluto, pero cada spread paga el
mismo spread relativo.

---

## Descartadas en diseño (multiplicidad honesta: cuentan como intentos)

1. **Roll yield materias primas**: no elegida esta tanda por
   medibilidad en QC (ver Familia D); aparcada, no falsificada.
2. **MR intradía en ES en vez de MES**: nocional ~USD 350k y margen
   superior al capital de medición; inmedible a USD 10.000 sin
   apalancamiento absurdo. MES o nada.
3. **MR intradía con lado corto / RSI2 simétrico**: el corto intradía
   en índice tiene deriva en contra y la literatura Connors es
   asimétrica; añadirlo tras ver el largo sería selección. Solo largo.
4. **ORB réplica exacta universo amplio (miles de nombres)**: a
   USD 10.000 los mínimos de comisión y el tamaño por nombre lo hacen
   inmedible; la adaptación a 30 nombres/2 por día ya está declarada
   como tal, y si falla no se «arregla» ampliando universo.
5. **ORB en ETF apalancados (TQQQ/SOXL)**: decay diario + spread; otra
   fuente de retorno (beta apalancada) disfrazada de breakout.
6. **Momentum XS semanal o 6-1**: más rotación = más mínimos; cambiar
   el horizonte tras el sectorial de Fase 4 es selección de variante.
   Se mide el 12-1 mensual canónico o no se mide.
7. **Momentum XS long-short**: préstamo, squeeze y margen a
   USD 10.000; la versión solo-largo captura la hipótesis medible.
8. **Screener con score compuesto optimizable** (pesos por filtro):
   cada peso es un parámetro minable; filtros binarios mecánicos o
   nada. El score retorno−spread del protocolo v3 es intradía y no se
   trasplanta a señal mensual.
9. **Venta de vol IVR con strangle desnudo / iron condor**: cola y
   margen a USD 10.000 (ya hubo un margin call en la corrida de
   opciones); el put spread definido es la versión medible. Nivel 4 de
   opciones en IBKR no verificado por API y no se necesita para esto.
10. **IVR con umbral distinto (0,30/0,70) o entrada diaria**: un solo
    umbral canónico 0,50 y chequeo semanal; barrer umbrales sería
    minería sobre un descarte.

## Orden de corrida sugerido y contabilidad

D (putspread IVR: un instrumento, infraestructura probada, minutos de
cómputo aunque cadena de opciones) → A (MR MES: minuto, un contrato,
ventana efectiva 2019+) → C con screener y C control (diaria,
universo fundamental; la pareja se corre junta para que la comparación
sea limpia) → B (ORB: minuto × 30 nombres, la más pesada en cómputo).
Inventario acumulado tras esta tanda: 21+ de Fases 2/4 + opciones QC +
tanda 2 (3 medidas + 10 en diseño) + tanda 3 (4 medidas + 1 control +
10 en diseño). Ningún resultado se presenta como válido por debajo de
P > 0,90 base y ×2, ni como «positiva» por debajo de P ≥ 0,80,
Sharpe neto ≥ 0,8 y esperanza positiva en ×2.

## PUTSPREAD_IVR corrida 1 (2026-12-18, QC 41248953): ARTEFACTO, no medición
Equity final −USD 17.029 por doble conteo de la limpieza de asignación:
vende las acciones asignadas y al día siguiente recompra la cantidad
negativa cuando la pata larga ejerce (2025-04 y 2026-11). Antes del
artefacto final equity ~USD 18.300, también contaminada por el de 2025.
Corrección de implementación (spec intacta): limpiar solo sin opciones
en cartera y tras un día de espera para que asignación y ejercicio neteen.

## Resultado PUTSPREAD_IVR válido (2026-12-18, QC 41248953)
Retorno neto +9,12 %, CAGR 0,80 %, Sharpe QC −0,273, DD 20,8 %, 60
entradas, win rate 44 %, fees USD 236,25. Peor que vender siempre
(CAGR 1,98 %): condicionar por IV rank no rescata la familia.
DESCARTADA sin retocar.

## Resultado MR_INTRADIA_MES (2026-12-18, QC 41250491)
Retorno neto −65,1 %, CAGR −9,19 %, Sharpe QC −0,468, DD 72,4 %, 1.678
trades, win rate 64 %, fees USD 1.912. Ventana efectiva 2019-05→2026.
Caveat: posiciones arrastradas en rolls/fines de semana (cierre EOD no
siempre plano), pero la magnitud no deja duda. DESCARTADA sin retocar.

## Resultado MOMENTUM_XS pareja controlada (2026-12-18, QC 41250602/41250723)
Con screener: CAGR 8,98 %, Sharpe QC 0,419, DD 18,2 %, fees USD 1.160.
Sin screener: CAGR 10,52 %, Sharpe QC 0,453, DD 22,0 %, fees USD 1.277.
Ambas Sharpe <0,6: familia DESCARTADA. El screener no se gana su sitio
(peor Sharpe y CAGR, mejor DD, 11 meses saltados extra): screener
descartado sin retocar umbrales, según criterio pre-registrado.

## Resultado ORB_RVOL (2026-12-18, QC 41250892)
Retorno neto −25,37 %, CAGR −2,64 %, Sharpe QC −0,855, DD 40,3 %,
3.630 órdenes, fees USD 3.916 (bruto ≈ +USD 1.379: la fricción se lo
come, como anticipaba la expectativa). DESCARTADA sin retocar.

## Cierre tanda 3
Las 4 familias medidas y descartadas por el criterio pre-registrado;
el screener tampoco se ganó su sitio en la comparación controlada.
Ninguna entra a combinación ni al nivel «positiva». El 85/15 sigue
siendo la única positiva. Siguiente valor: evidencia en vivo (protocolo
paper + shadow) y asignación aprendida entre fuentes débiles, no más
backtests de la misma clase.
