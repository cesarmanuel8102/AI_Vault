# Tanda de familias 2 — pre-registro para QuantConnect (2026-12-18)

Autorización: Csar, 2026-12-18 — incorporar estrategias libremente buscando
edge amplio, con la disciplina acordada: hipótesis y expectativa escritas
antes de correr, spec congelada, una medición por familia, descarte sin
retocar parámetros, listón P_éxito > 0,90 en base y con costos ×2.
QC valida implementación y mecánica con datos ejecutables; no crea edge.

Contexto que esta tanda no repite: Fases 2 y 4 descartaron 21+ candidatas
(carry con hurdle, tendencia en universos no solapados, sectorial, primas
factoriales/dividendo/low-vol/buyback, SCHD, TOM, Halloween, enero,
crédito relativo, MNA, candidatos históricos del repo) y la familia de
opciones put-spread se midió en QC el 2026-12-18: CAGR 1,98 %,
Sharpe −0,063, descartada. El 85/15 tiene paridad QC confirmada y
P honesta 0,8814/0,8703 < 0,90. La aritmética de la Fase 4 sigue vigente:
una tercera fuente a peso 20–25 % y corr ≤ 0,2 necesita Sharpe neto
sostenido ~0,9–1,2, por encima de lo que las primas publicadas entregan
tras costos y degradación. **Expectativa global de esta tanda, escrita
antes de correr: ninguna de las tres familias alcanza ese perfil; se miden
porque son las vías medibles restantes con descorrelación plausible y
literatura seria, y cerrar el espacio con números también es avance.**
Si alguna sorprende por encima de su expectativa, se trata como sospechosa
de artefacto/selección hasta demostrar lo contrario, no como descubrimiento.

Filtro de diseño aplicado a todas: a USD 10.000, la comisión mínima
(USD 1/orden en el modelo del experimento y en el fee model por defecto de
QC) mata cualquier familia con rotación diaria amplia: 20 nombres
rotando a diario son ~40 órdenes/día ≈ USD 40/día ≈ 100 %/año solo en
mínimos. Toda familia superviviente tiene ≤ ~600 órdenes/año y nocional
por orden ≥ ~USD 500.

Ventana común de medición: 2016-01-01 → 2026-12-01 (la de opciones),
capital USD 10.000, fees QC por defecto registrados aparte y fricción del
experimento (mín. USD 1 + 5 pb/lado) aplicada en el análisis posterior
sobre los logs; ×2 = doble fricción en ese análisis. Una corrida por
familia. Correlación con el 85/15: sobre retornos diarios contra la serie
local overlay exportada (`equity_diaria_local_overlay.csv`), en la ventana
común disponible.

---

## Familia A — STATARB_PARES_GATEV: pares por distancia (Gatev–Goetzmann–Rouwenhorst)

**Hipótesis.** Pares de acciones líquidas con precios históricamente
pegados revierten a su spread medio; una cartera long/short de pares es
aproximadamente neutral a mercado y por tanto descorrelacionada del 85/15
(corr objetivo < 0,25). Literatura: Gatev, Goetzmann & Rouwenhorst (2006,
RFS) — retorno excedente ~11 %/año en su muestra 1962–2002 con la regla de
distancia; degradación posterior documentada (Do & Faff 2010: la
rentabilidad cae tras 2002 con la competencia algorítmica; la versión con
cointegración rinde parecido o peor tras costos).

**Expectativa numérica antes de correr.** CAGR neto 0–4 %, Sharpe neto
0,0–0,5, vol 4–8 %, DD −8 % a −18 %, corr con 85/15 entre −0,1 y 0,25,
~150–350 órdenes/año. Por debajo del perfil necesario (Sharpe ~0,9–1,2):
lo esperado es descarte como tercera fuente, con valor de medición de la
única vía genuinamente neutral a mercado que nos queda por probar.

**Spec congelada** (`statarb_pares_gatev_qc.py`, diaria):
- Universo fijo de 40 mega-caps líquidas de hoy (lista en el código).
  Sesgo de supervivencia/selección declarado: la lista se conoce en 2026;
  la expectativa ya lo descuenta y cualquier resultado bueno se lee con
  ese descuento, no se «corrige» cambiando la lista después.
- Formación cada 6 meses (primer día hábil de enero y julio): precios
  normalizados a 1 al inicio de los 252 días previos; distancia = suma de
  diferencias cuadradas entre series normalizadas; se eligen los 10 pares
  de menor distancia sin repetir símbolo.
- Trading los 126 días hábiles siguientes: spread = precio normalizado A −
  precio normalizado B (normalización de formación); entrada cuando
  |spread| > 2σ del spread en formación (corto el caro, largo el barato,
  USD 500 por pata = 5 % del capital inicial por pata, bruto máximo
  100 %); salida cuando el spread cruza 0, o al fin del periodo de
  trading (cierre forzado de todo).
- Sin stops, sin re-entrada el mismo día de la salida, señal al cierre t,
  órdenes al día siguiente tras la apertura (30 min).
- Logs: FORMACION con los 10 pares y σ; ENTRADA/SALIDA por par con spread
  y z; resumen mensual de posiciones abiertas.

**Costos a USD 10.000.** Patas de USD 500: comisión mínima USD 1 = 20 pb
por orden, 40 pb ida y vuelta por pata antes de spread; con ~200–400
órdenes/año el arrastre es ~2–4 %/año en base y el doble en ×2. Es el
principal riesgo de la familia y está en la expectativa.

**Criterio de descarte.** Sharpe neto (tras fricción del experimento)
< 0,6, o corr con 85/15 > 0,4, o CAGR neto ×2 ≤ 0 → descartada como
tercera fuente, sin variantes (ni más pares, ni otro umbral, ni
cointegración «a ver si»).

## Familia B — PEAD_SUE_LARGO: drift post-earnings, solo largo

**Hipótesis.** Tras una sorpresa positiva de beneficios, el precio sigue
derivando al alza durante semanas (Bernard & Thomas 1989; revisión en
Kothari 2001; persistencia menor pero presente en muestras recientes,
concentrada en nombres menos seguidos). Un libro solo-largo de sorpresas
positivas extremas, renovado por cohortes, tiene beta pero su motor es
idiosincrásico por evento: corr plausible con el 85/15 de 0,3–0,5.

**Expectativa numérica antes de correr.** CAGR neto 4–10 %, Sharpe neto
0,3–0,7, vol 12–18 %, DD −20 % a −35 %, corr 0,3–0,5, ~200–400
órdenes/año. La literatura long-short clásica reporta ~0,7–1,0 de Sharpe
bruto en muestras antiguas; solo-largo, universo líquido, costos de
USD 10.000 y degradación lo dejan por debajo del perfil necesario.
Esperado: descarte, salvo sorpresa.

**Spec congelada** (`pead_sue_largo_qc.py`, diaria):
- Universo: fundamental QC (Morningstar), filtro en la selección:
  dollar volume > USD 20 M y precio > USD 10; máximo 500 nombres por
  dollar volume. Resolución diaria; el callback de selección acumula por
  símbolo el historial de `earning_reports` (file_date, period_ending,
  diluted_eps trimestral) tal como QC lo publica día a día — sin mirar
  hacia adelante: un evento existe cuando el file_date nuevo aparece.
- Sorpresa estacional (sin estimaciones de analistas en QC):
  SUE = (EPS_trimestre − EPS_mismo_trimestre_año_anterior) / precio al
  cierre del día del evento. Requiere 4 trimestres previos acumulados:
  el primer año es calentamiento sin operar (declarado; la ventana
  efectiva de trading empieza ~2017).
- Cada lunes: eventos de los últimos 7 días con SUE > 0; se compran los
  de SUE en el quintil superior de esa semana (mínimo 3, máximo 10
  nombres), USD 500 por nombre, a la apertura siguiente al evento ya
  conocido (nunca el mismo día del file_date). Tenencia 60 días hábiles
  y venta; cohortes solapadas permitidas; bruto máximo 100 % (si no hay
  caja, se salta la cohorte y se registra).
- Logs: EVENTO con símbolo, file_date, EPS, EPS año anterior, SUE;
  COMPRA/VENTA con cohorte y días de tenencia; SKIP_CAJA cuando aplique.

**Costos a USD 10.000.** Nombres de USD 500: mínimo USD 1 = 20 pb/orden;
~300 órdenes/año ≈ 3 %/año de arrastre base antes de spread (spread en
nombres líquidos 2–10 pb). En ×2, ~6 %/año: probablemente se come el drift
en universo líquido, y así está escrito antes de correr.

**Criterio de descarte.** Sharpe neto < 0,6, o corr > 0,4, o CAGR neto
×2 ≤ 0 → descartada. Si el campo `diluted_eps` de Morningstar no viene
poblado como se espera y no hay eventos, la corrida se declara
no-medición por datos (no se sustituye la señal por otra sobre la marcha).

**Riesgos de implementación declarados.** (1) El file_date de Morningstar
es fecha de presentación, posterior al anuncio: parte del drift ya ocurrió;
eso sesga contra la familia, no a favor. (2) La selección de universo
fundamental diaria sobre 500 nombres es la corrida más pesada de la tanda.
(3) Acceso defensivo a campos con getattr: si la ruta difiere, logs
CAMPO_AUSENTE y cero eventos = no-medición declarada.

## Familia C — OVERNIGHT_SPY: prima de sesión nocturna

**Hipótesis.** Casi toda la prima de renta variable de EE. UU. desde 2000
se ganó de cierre a apertura; la sesión intradía aportó ~0 (Cliff, Cooper
& Gulen 2008; Lou, Polk & Skouras 2019, «tug of war»). SPY solo-nocturno:
Sharpe bruto ~0,72, CAGR bruto ~7,1 %, vol ~9,8 % (2000–2025). Es beta de
índice concentrada en la sesión con menos varianza: corr con el 85/15
plausible 0,35–0,5.

**Expectativa numérica antes de correr.** Bruto: CAGR 5–8 %, Sharpe
0,55–0,8, vol 9–12 %, DD −25 % a −40 % (los gaps de 2020/2022 son
nocturnos). Neto a USD 10.000: 2 órdenes/día ≈ 504/año; mínimos
USD 504/año ≈ 5 % del capital inicial en base, 10 % en ×2, más spread de
subasta de apertura/cierre. CAGR neto esperado −1 % a +3 %, Sharpe neto
0,0–0,35. **Se espera descarte como familia**; su valor de medición es
doble: cuantificar la descomposición de sesión con fills ejecutables de
QC y decidir con datos la hora de ejecución de los rebalanceos del 85/15
(cierre vs apertura) en el protocolo paper. Se elige SPY, el instrumento
canónico de la literatura; QQQ muestra cifras brutas mejores en
publicaciones recientes y elegirlo ahora sería selección.

**Spec congelada** (`overnight_spy_qc.py`, minuto solo SPY):
- Compra a mercado 5 min antes del cierre cada día hábil con el 100 %
  del equity (acciones enteras); venta a mercado 1 min tras la apertura
  siguiente. Sin filtros de régimen, sin días excluidos, sin apalancar.
- Logs diarios: NOCHE con retorno cierre→apertura bruto calculado de
  precios, retorno intradía apertura→cierre (no operado, solo medición),
  fees del día. Esto separa prima bruta de fricción sin ambigüedad.

**Criterio de descarte.** Sharpe neto < 0,6 o corr > 0,4 → descartada como
familia (lo esperado). La descomposición bruta se reporta igualmente para
la decisión de hora de ejecución; no se convierte en variante
(condicional, QQQ, solo ciertos días) sin nuevo pre-registro y contando
multiplicidad.

---

## Descartadas en diseño (multiplicidad honesta: cuentan como intentos)

1. **Reversión cross-sectional semanal** (Jegadeesh 1990; Lehmann 1990):
   long-short semanal rota ~80 % del libro por semana; solo-largo de
   perdedores semanales es beta con rotación. A USD 10.000, mínimos de
   comisión > 20 %/año en cualquier versión diversificada. Muerta por
   costos antes de medir; la literatura moderna la da por arbitrada en
   nombres líquidos.
2. **Momentum overnight cross-sectional** (Lou–Polk–Skouras): comprar a
   diario el decil de ganadores nocturnos pasados y vender a la apertura.
   Efecto publicado real, pero exige 2 subastas diarias sobre ≥ 20
   nombres: ~40 órdenes/día, ~100 %/año en mínimos a USD 10.000.
   Inmedible a esta escala; resucitaría solo con capital ≥ USD 250k y
   comisiones por acción sin mínimo relevante.
3. **Momentum intradía última media hora** (Gao, Han, Li & Zhou 2018):
   2 órdenes/día en SPY como la familia C, pero con literatura más débil,
   decaimiento post-publicación documentado y sin el valor secundario de
   la descomposición de sesión. Elegir ambas sería gastar multiplicidad
   en la misma estructura de costos; se mide la de literatura más fuerte.
4. **Straddle delta-hedged largo** (comprar varianza): la prima de
   varianza es negativa para el comprador en promedio — es el espejo de
   la venta de vol ya medida y descartada (put-spread CAGR 1,98 %,
   Sharpe −0,063; proxy PUT corr 0,43). Esperanza bruta negativa antes
   de costos de cobertura diaria. No se mide el espejo de un descarte.
5. **Straddle corto delta-hedged / dispersión** (vender varianza,
   índice vs componentes): misma fuente que la familia de opciones ya
   descartada, con riesgo de cola y margen que a USD 10.000 deja el libro
   a un gap de un margin call (ya vimos uno en la corrida de opciones,
   2022-09-16). Dispersión además exige decenas de patas: mínimos de
   comisión por pata la matan a esta escala.
6. **Estacionalidad de dividendos / captura ex-dividendo**: el precio cae
   ~el dividendo en la fecha ex; sin ventaja fiscal ni de información no
   hay prima, y la rotación entre pagadores paga spread y mínimos por
   capturar un retorno que ya es del tenedor. Sin literatura de prima
   neta retail. Descartada.
7. **Tendencia intradía Donchian / ETF apalancados**: decay diario de los
   apalancados + rotación intradía; la tendencia ya está en el 85/15 en
   su escala con evidencia (mensual). Otra escala de la misma fuente no
   es tercera fuente.
8. **Momentum de noticias / sentimiento**: sin fuente de datos ejecutable
   en QC dentro de la cuenta actual (datasets de noticias de pago no
   verificados) y con el brazo shadow LLM ya midiendo juicio cualitativo
   por otra vía. No medible hoy sin inventar datos.
9. **Momentum cross-sectional de acciones individuales 12-1**: adyacente
   al sectorial top-3 ya medido y descartado en Fase 4 (P 0,792/0,783,
   corr 0,469, rinde menos que SPY). Cambiar sectores por acciones tras
   ese resultado es selección de variante, no familia nueva.
10. **PEAD long-short / quintil inferior corto**: cortos en nombres con
    sorpresa negativa añaden costo de préstamo y riesgo de squeeze a
    USD 10.000; la versión solo-largo ya captura la hipótesis medible.

## Orden de corrida sugerido y contabilidad

C (overnight, minutos de cómputo, un instrumento) → A (pares, diaria,
40 nombres) → B (PEAD, la pesada: universo fundamental diario).
Inventario acumulado tras esta tanda: 21+ de Fases 2/4 + opciones QC +
3 medidas aquí + 10 descartadas en diseño. Ningún resultado de esta tanda
se presenta como válido por debajo del listón P > 0,90 base y ×2; una
familia que pase su criterio de no-descarte (Sharpe neto ≥ 0,6 y
corr ≤ 0,4) solo gana el derecho a medirse combinada con el 85/15 en la
rejilla pre-declarada de pesos 10/15/20/25/30 %, no a desplegarse.

## Resultado OVERNIGHT_SPY (2026-12-18, QC proyecto 41245773)
Retorno neto +62,25 %, CAGR 4,53 %, Sharpe QC 0,098, DD 31,3 %, 5.487
órdenes, fees USD 5.487 (USD 1/orden), win rate 54 %. Mejor neto que la
expectativa (−1 % a +3 %) pero Sharpe muy por debajo del criterio 0,6 y
DD alto: DESCARTADA como familia, sin retocar. Valor secundario: la prima
nocturna bruta existe; para el protocolo paper conviene rebalancear cerca
del cierre, no en la apertura.

## Resultado STATARB_PARES_GATEV (2026-12-18, QC proyecto 41245839)
Retorno neto −4,42 %, CAGR −0,41 %, Sharpe QC −0,105, DD 11,5 %, 1.205
órdenes, fees USD 1.205, win rate 38 %, beta 0,033 (neutral como se
esperaba, pero sin prima). DESCARTADA sin retocar.

## Resultado PEAD_SUE_LARGO (2026-12-18, QC proyecto 41245947)
Medición válida (diluted_eps poblado, sin CAMPO_AUSENTE). Retorno neto
+77,98 %, CAGR 5,42 %, Sharpe QC 0,156, DD 32,4 %, 1.342 órdenes, fees
USD 1.338, win rate 54 %, beta 0,483. DESCARTADA sin retocar.

## Cierre tanda 2
Las 3 familias medidas y descartadas por el criterio pre-registrado
(Sharpe neto <0,6): overnight, pares, PEAD. Ninguna entra a combinación.
