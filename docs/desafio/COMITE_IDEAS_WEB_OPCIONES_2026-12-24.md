# Comité: ideas de opciones de alta rentabilidad buscadas en la web (2026-12-24)

Tres investigaciones web independientes encargadas por Csar: creadores/YouTube,
foros/competencias y literatura académica. Comité expandido: proponente,
escéptico, juez, market maker, quant, riesgo, ejecución, microestructura,
auditor. Reglas de Csar: causa-efecto, no minería; conteo 2026 sin mirar P&L
con mínimo 12 ejecutables; guardas spread<TP, cierre forzado y sizing ≤2 %;
nada a paper sin cruzar el estándar operativo; puerta del 85 % para familias
de eventos.

## Lo que trajo la web

1. **YouTube/creadores:** ninguna idea nueva no falsificada. La wheel rinde
   menos que buy-and-hold en comparaciones honestas; el condor 0DTE con
   quotes reales pierde; los minoristas perdieron ~USD 2.100 M en 2019-2021
   en opciones cortas según estudios de reguladores/académicos. El contenido
   rentable es marketing sin denominador, el mismo patrón Yoel/Cardona ya
   medido y cerrado.
2. **Foros/competencias:** única candidata, venta neutral en earnings con
   riesgo definido; bruto pequeño y los costes probablemente se lo comen.
   Kaggle no aporta señal transferible: las competiciones financieras
   premian regularización sobre señal débil, sin datos ejecutables.
3. **Papers:** tres candidatos no falsificados por nosotros:
   - (a) Straddle largo pre-earnings, entrada 3 días antes: Gao, Xing y
     Zhang reportan +3,34 % medio antes de spreads. Medible en QC con
     cadenas reales y calendario de earnings point-in-time.
   - (b) Pendiente de estructura temporal de IV en sección cruzada, solo
     pata larga: evidencia 1996-2007 fuerte, degradación probable desde
     entonces.
   - (c) Gamma de dealers como filtro de régimen: medibilidad pobre, datos
     de posicionamiento estimados, no observados.
   VRP, dispersión y skew: muertos según literatura reciente, coherente con
   nuestras rondas 18-20.

## Objeciones por rol

- **Proponente:** (a) tiene mecanismo —demanda de cobertura y atención antes
  de earnings infla la IV, pero el movimiento realizado medio supera lo
  pagado en la muestra del paper— y pagador identificable: quien vende
  volatilidad pre-evento por rutina. Es lo único de las tres investigaciones
  con cifra publicada, mecanismo y medibilidad.
- **Escéptico:** +3,34 % es antes de spreads. Un straddle cruza dos
  horquillas al entrar y dos al salir; en nombres líquidos eso puede ser
  2-4 % de la prima. El efecto puede ser exactamente el coste. Además la
  muestra del paper es anterior y el mercado de earnings se ha poblado.
- **Market maker:** en mega-caps líquidas el straddle ATM semanal tiene
  spreads de centavos; la guarda spread<TP en dólares dejará pasar solo
  nombres donde cruzar cuesta menos que el objetivo. Si el efecto existe,
  sobrevive ahí; si no, el conteo lo dirá sin gastar dinero.
- **Quant:** payoff simétrico con pérdida acotada a la prima; no exige
  85 % de aciertos, exige que la ganancia media supere la pérdida media.
  Con TP y stop simétricos el equilibrio ronda 50-55 % según costes. Es la
  primera idea de la lista cuyo payoff no está condenado por aritmética.
- **Riesgo:** sizing ≤2 % por evento y cierre antes del anuncio o al día
  siguiente según spec; sin ejercicios si se cierra pre-evento. Riesgo
  definido por construcción.
- **Ejecución:** dos patas, combo o verificación de fills; LEAN sobreestima
  ejecutabilidad, así que el resultado se lee como cota optimista y los
  costes ×2 mandan.
- **Microestructura:** el pagador es plausible —venta sistemática de
  volatilidad pre-earnings y creadores que cotizan con prima de inventario—
  pero es el mismo pagador que ya cobró en put earnings y venta neutral.
  La diferencia: aquí compramos el evento, no lo vendemos.
- **Auditor:** calendario de earnings debe ser point-in-time; si QC no lo
  garantiza, la corrida no vale. Multiplicidad declarada: es la candidata
  número uno de tres, elegida por mecanismo antes de medir, no por resultado.

## Veredicto del juez

Orden de prioridad y disposición:

1. **(a) Straddle largo pre-earnings: diagnóstico cerrado 2026**, con conteo
   previo sin mirar P&L. Spec congelada abajo. Si el conteo da <12
   ejecutables, inoperable y se cierra sin veredicto de dinero.
2. **(b) Pendiente IV sección cruzada pata larga: aparcar.** Evidencia vieja
   y degradación probable; solo se reabre si (a) muestra que el complejo
   earnings/volatilidad aún paga algo tras costes.
3. **Venta neutral earnings (foros): descartar.** Bruto pequeño contra
   costes conocidos; es la familia ya falsificada por put earnings y por la
   literatura VRP reciente.
4. **(c) Gamma dealers: descartar como estrategia**, admisible solo como
   contexto cualitativo. Sin dato observado no hay medición honesta.
5. **YouTube/wheel/0DTE condor/Kaggle: descartar.** Sin idea nueva; lo
   medido por nosotros y por terceros coincide.

### Spec congelada del diagnóstico (a)

- Universo: acciones líquidas con opciones semanales y earnings en 2026,
  calendario point-in-time de QC; si el calendario no es PIT, no se corre.
- Entrada: 3 sesiones antes del anuncio, straddle ATM (call+put mismo
  strike, vencimiento semanal posterior al anuncio más cercano), combo o
  fills verificados.
- Guardas: no entrar si el spread total en dólares ≥ objetivo TP en
  dólares; sizing ≤2 % del capital por evento; un evento por nombre y
  trimestre.
- Salida: cierre la sesión anterior al anuncio si el anuncio es tras el
  cierre, o la misma sesión si es antes de la apertura; en ningún caso se
  atraviesa el anuncio en la corrida principal. TP +50 % de prima y stop
  −50 % como salidas anticipadas declaradas.
- Conteo primero: ejecutables 2026 sin mirar P&L, mínimo 12. Después, una
  sola corrida de dinero 2026, neto base y costes ×2, esperanza/op, W/L,
  dependencia de una operación, ejercicios = 0.
- Descarte escrito: esperanza/op ≤0 en base o ×2 cierra la familia sin
  retocar. Solo si 2026 promete se pide ventana larga.

### Expectativa escrita

Probabilidad de esperanza positiva en 2026 tras costes: **~25 %**.
Probabilidad de cruzar la puerta del 85 % o el estándar operativo:
**<3 %**. Lo probable es que el spread se coma el +3,34 % bruto y cerremos
la última idea con mecanismo de la búsqueda web, con evidencia y sin
retocar. Lo ganado —85/15 + BIL y shadows— no se toca.
