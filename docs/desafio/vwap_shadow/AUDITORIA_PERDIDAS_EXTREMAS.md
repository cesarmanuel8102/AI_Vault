# Auditoría de pérdidas extremas — verticales 2026 v2 (SPY e IWM)

Fecha de auditoría: 2026-12-20. Alcance: solo reconstrucción desde las
fuentes citadas. Publicada en el primer corte VWAP shadow del 2026-12-20;
sin cambios en `main`, sin reemplazar ni excluir ninguna pérdida de los
resultados.

## 0. Regla de control, declarada ANTES de inspeccionar cotizaciones

> **Regla objetiva de control (fijada antes de mirar bid/ask, fills por pata
> o precios de salida de cualquier candidata):** para cada caso, la
> ganadora de control es la operación v2 con neto de fills > 0, del mismo
> ETF y la misma variante, cuya **fecha de entrada** sea la más cercana en
> días calendario a la fecha de entrada del caso. Si hay empate en
> distancia, se incluyen **todas** las empatadas (no se desempata a mano).
> La selección usa solo fecha, ETF, variante y signo del neto ya
> reconstruido en `operaciones_reconstruidas.csv`; ninguna cotización
> interviene en elegirla.

Aplicación mecánica de la regla:

| Caso | Entrada | Ganadora(s) más cercana(s), mismo ETF/variante | Distancia |
|---|---|---|---|
| SPY F1-V2-05 | 2026-04-01 | F1-V2-04 (2026-03-23) **y** F1-V2-06 (2026-04-10) — empate | 9 y 9 días |
| SPY F3-V2-04 | 2026-04-01 | F3-V2-03 (2026-03-23) **y** F3-V2-05 (2026-04-10) — empate | 9 y 9 días |
| IWM F2-V2-10 | 2026-06-17 | F2-V2-11 (2026-06-18) | 1 día |

Las dos operaciones de control SPY son, además, idénticas entre F1 y F3
(mismos contratos y fills), igual que el caso auditado. Se auditan una vez
y se citan con ambos IDs.

## 1. Veredicto en breve

1. **SPY (F1-V2-05 = F3-V2-04, misma operación):** pérdida neta
   **−USD 957,20 por variante** (no es una pérdida de USD 1.914 en una
   cuenta: son dos corridas separadas que tomaron la misma señal). El stop
   de −50 % se disparó en el primer slice de minuto presentado al código
   el 2026-04-08 09:31 ET, cuando el bid liquidable del spread ya era
   0,71 frente a un umbral de 2,735. No hubo slippage detección→fill en
   LEAN (fill = bid de detección al centavo), ni rechazo, ni residual;
   las comisiones fueron USD 5,20. La causa confirmada es el **overshoot
   del disparador**: cuando el código vio el cruce, el precio ya estaba
   USD 405 por debajo del nivel del stop para la cantidad operada. Es
   probable un repricing nocturno/de apertura (las patas se movieron de
   forma coherente con una suba fuerte de SPY), pero con los logs no se
   puede descartar que un cruce anterior quedara sin observar
   (cadena/barra ausente, bid ≤ 0 o cotización vieja), ni repartir la
   pérdida entre spot, IV, theta y spread de salida.
2. **IWM (F2-V2-10):** pérdida neta **−USD 1.202,40**. El stop se disparó
   el mismo día de la entrada, 2026-06-17 14:01 ET, con bid del spread
   0,30 frente a umbral 1,64; fill LEAN idéntico al bid, sin rechazo ni
   residual; comisiones USD 10,40. El 84,9 % de la pérdida bruta viene de
   la **pata corta**: el call 303 vendido a 1,87 se recompró a 4,40
   (−USD 1.012), mientras la pata larga 295 apenas cayó de 5,15 a 4,70
   (−USD 180). Esa divergencia entre patas es incompatible con
   cotizaciones estrechas y sincronizadas de un vertical de calls; es
   **probable** un ask de la pata corta ancho, viejo/asíncrono o erróneo
   en los datos de minuto, pero **no está confirmado**: si ese ask 4,40
   era firme por 4 contratos, el valor liquidable real era 0,30 y la
   pérdida es de mercado (costo de spread de salida enorme). El dato que
   lo resuelve (bid/ask completos, tamaños y antigüedad por pata, spot a
   las 14:01) no está en los logs.
3. En ambos casos el «stop −50 %» es un **disparador por software**
   evaluado una vez por slice de minuto sobre el bid liquidable
   (bid larga − ask corta), seguido de una orden combo **a mercado**.
   No es una orden stop descansando en el broker ni un precio
   garantizado: garantiza, como mucho, *intentar* salir cuando un slice
   presentado al código muestra bid ≤ 50 % del débito. Entre slices
   (noche, apertura, huecos de datos) el precio puede saltar muy por
   debajo, y eso es exactamente lo que miden los USD 405 (SPY) y
   USD 536 (IWM) de overshoot bruto sobre el umbral.
4. **Las pérdidas se mantienen tal cual** en los resultados v2
   (−957,20 SPY por variante; −1.202,40 IWM). Esta auditoría no las
   reemplaza por el umbral del stop, no las excluye como artefacto y no
   propone un número alternativo. Cualquier sensibilidad futura debe ir
   aparte y etiquetada.

## 2. Fuentes y método

- Exportaciones: `docs/desafio/opciones_2026_v2/exportaciones/`
  (`operaciones.csv`, `fills.csv`, `eventos.csv`,
  `ordenes_eventos.csv`, `posiciones.csv`) y
  `resultados/operaciones_reconstruidas.csv`, `tabla_resumen.md`,
  `reconciliacion.md`; faltantes declarados en
  `exportaciones/FALTANTES_Y_LICENCIA.md`.
- Logs QC v2 crudos (descargas locales de la sesión de navegador, no
  versionados en el repo):
  F1-V2 = `...-3-Square_Fluorescent_Yellow_Horse_logs.txt`
  (backtest `c99aad53cb7dd6ad1c313cdb4fde8e04`), F2-V2 =
  `...-4-Energetic_Brown_Alpaca_logs.txt`
  (`2147c532a6da0eefd52f8317f850f04c`), F3-V2 =
  `...-5-Crawling_Light_Brown_Salmon_logs.txt`
  (`8832699fb6440202198243c246d4dd95`). Las líneas citadas abajo son de
  esos archivos.
- Código: `qc_lab/sinlockout2026_v2_f{1,2,3}_*_qc.py`, idéntico byte a
  byte al archivado en `opciones_2026_v2/codigo/v2/` (SHA-256
  verificados contra `codigo/SHA256SUMS`; entre variantes solo cambian
  `VARIANT`, `TICKER` y `BB_CONTEXTO`).
- Horas: los logs no traen offset; se tratan como hora de mercado ET,
  consistente con la evaluación de señal a las 10:30 y salidas desde las
  09:31. No hay timestamps sub-minuto ni IDs de orden en el log.
- IV/theta: **no se atribuye ningún dólar a IV o theta**. Para hacerlo
  haría falta, como mínimo, spot del ETF a la salida, bid/ask completos
  de ambas patas a entrada y salida (para mids), tasa, dividendo y un
  modelo (p. ej. Black-Scholes/American) declarado; ninguno de esos
  datos de salida está en las fuentes. Donde se habla de «coherente con
  suba de spot» es un juicio de signo entre patas, no una atribución.

## 3. Mecánica común (código v2)

- Suscripción: ETF y opciones a resolución minuto;
  `opt.set_filter(-30, 30, 5 días, 17 días)` (strikes ±30, vencimientos
  5–17 días).
- Entrada 10:30 ET si |score| ≥ 2 y puerta de alta volatilidad (F3 añade
  contexto Bollinger): vertical a débito, vencimiento objetivo 14 días
  (7–15), pata larga delta ≈ 0,50, corta delta ≈ 0,25; calls si
  score > 0, puts si score < 0. Débito ejecutable =
  ask larga − bid corta; veto si spread por pata > 0,30.
  El `spot` del log es el **cierre de la barra de minuto del ETF**, no
  un bid/ask del ETF (no se registra cotización del ETF en ningún
  momento).
- Sizing: presupuesto 15 % del equity corriente;
  `pares = presupuesto // (débito × 200)`; contratos por pata
  `n = 2 × pares` (cada «par» son 2 spreads). Ojo con la terminología:
  `pares=1` = 2 contratos por pata.
- Orden: combo a mercado, patas `Leg.create(larga, +1)` y
  `Leg.create(corta, −1)`, `combo_market_order(legs, +n)` al entrar
  (compra larga, vende corta) y `combo_market_order(legs, −n)` al salir
  (vende larga, recompra corta). Sin precio límite.
- Gestión, en cada `on_data` **solo si hay barra de minuto del ETF**:
  valor liquidable `bid = bid_larga − ask_corta` tomado de la cadena de
  ese slice (`_bid_actual`). Si falta la cadena o una pata, `bid=None`;
  si `bid ≤ 0`, se retorna sin actuar. TP +50 % vende la mitad (luego
  trailing −20 % desde `max_bid` o +100 %); antes del TP, stop si
  `bid ≤ 0,5 × débito`; salida temporal a vto−2 15:30.
  `max_bid` se actualiza solo en slices evaluados y no guarda su hora.
- Lo que el código **no** verifica al salir: antigüedad de cada
  cotización, tamaños bid/ask, que ambas patas se hayan actualizado en
  el mismo minuto, spread de cada pata a la salida, spot del ETF, IV ni
  greeks. Solo exige que ambas patas estén en la cadena del slice y que
  el bid agregado sea > 0.
- Secuencia en el log: al entrar, los `FILL` aparecen antes que
  `ENTRY_OK` y `ENTRY` (la orden se envía dentro de `_intentar_entrada`
  y el `debug` de ENTRY va después). Al salir: `EXIT_INTENTO` (con el
  bid de detección) → `FILL` por pata → `EXIT_VERIFICADA`, todo con el
  mismo timestamp de minuto. El envío de la orden ocurre entre el
  intento y los fills, dentro del mismo slice; no hay ack ni ID que
  permita separar detección, envío y fill en el tiempo.

## 4. Caso SPY — F1-V2-05 / F3-V2-04 (misma operación)

### 4.1 Contrato, dirección y cantidades

| Campo | Valor |
|---|---|
| Señal | 2026-04-01 (mié) 10:30 ET, dir = −1, score = −2, spot (cierre barra) 655,02 |
| Estructura | Vertical de **puts** a débito (bajista), ancho 20 |
| Pata larga | **+2** `SPY260414P00655000` (put 655, vto 2026-04-14, 13 DTE) |
| Pata corta | **−2** `SPY260414P00635000` (put 635, mismo vto) |
| Débito | 5,47 por spread; pagado USD 1.094,00 (2 spreads) |
| Equity / presupuesto | F1: 8.774,80 / 1.316,22 · F3: 9.008,80 / 1.351,32 → `pares=1` en ambas |
| BB (solo contexto F3) | bb_w 0,0830 > bb_med 0,0302 (pasa el filtro F3; por eso F1 y F3 coinciden) |

Cotizaciones de entrada derivadas (ask larga = fill, bid corta = fill;
el otro lado sale del spread registrado, redondeado a centavos):

| Pata | Bid | Ask | Spread | Fill entrada |
|---|---|---|---|---|
| Larga 655P | 9,50 | 9,55 | 0,05 | compra 2 @ 9,55, fee 1,30 |
| Corta 635P | 4,08 | 4,11 | 0,03 | venta 2 @ 4,08, fee 1,30 |

Débito ejecutable 9,55 − 4,08 = 5,47 = fill neto. Débito a mid:
5,47 − (0,05+0,03)/2 = 5,43. Sin bid/ask del ETF, sin tamaños, sin
antigüedad de cotización.

### 4.2 Secuencia ET y salida

Log F1-V2 líneas 40–47 (F3-V2 líneas 32–39, idéntico salvo
variante/equity/presupuesto):

```
2026-04-01 10:30  FILL larga +2 @ 9.55 · FILL corta −2 @ 4.08 · ENTRY_OK paired=2 · ENTRY debito=5.47
2026-04-08 09:31  EXIT_INTENTO stop_-50% qty=2 bid=0.71 debito=5.47 max_bid=8.00 tp_hecho=False
2026-04-08 09:31  FILL larga −2 @ 1.01 fee 1.30 · FILL corta +2 @ 0.30 fee 1.30
2026-04-08 09:31  EXIT_VERIFICADA cerrados=2 quedan=0
```

- Umbrales: stop 0,5 × 5,47 = **2,735**; TP +50 % = 8,205.
  `max_bid` alcanzado en slices evaluados: **8,00** (+46,2 % sobre el
  débito, ganancia bruta no realizada de USD 506 en ese punto), sin
  llegar al TP y sin hora registrada. La posición estuvo cerca del TP
  en algún momento entre el 1 y el 8 de abril y terminó en −87,5 % del
  débito neto de comisiones.
- Salida el mié 2026-04-08 **09:31 ET**, primer slice de minuto de la
  sesión (en estas corridas ninguna salida ocurre a las 09:30; 09:31 es
  el primer timestamp de barra), con 6 DTE. Bid liquidable de detección
  0,71 = bid larga 1,01 − ask corta 0,30 (lados opuestos no
  registrados: ask larga y bid corta a la salida se desconocen, igual
  que spot, tamaños y antigüedad).
- Fill LEAN = bid de detección al centavo (1,01 − 0,30 = 0,71), cantidad
  completa, sin rechazo ni parcial (`FIN_DINERO` v2: rechazos_combo=0,
  parciales=0, residuales=[]). Crédito de salida USD 142,00.
- Resultado: bruto −952,00; comisiones 2,60 entrada + 2,60 salida =
  5,20; **neto −957,20 por variante** (F1: −10,9 % del equity de
  entrada; F3: −10,6 %). Residual: ninguno, posición plana verificada.

### 4.3 Qué se puede afirmar y qué no

- **Confirmado:** ningún slice presentado al código antes del
  2026-04-08 09:31 mostró un bid positivo ≤ 2,735 con barra del ETF y
  ambas patas en cadena (si lo hubiera mostrado, el código habría
  salido en ese slice). El primer bid de stop observado ya era 0,71.
- **Probable:** repricing entre el cierre del 7-abr y la apertura del
  8-abr (o durante la primera barra) por suba de SPY: ambas patas
  cayeron de forma coherente (larga 9,55→1,01; corta 4,08→0,30) y dos
  días después la señal siguiente registra spot 681,52 (2026-04-10),
  +4,0 % sobre el spot de entrada. El overshoot es del tipo «gap contra
  un disparador por polling», no de slippage de ejecución en LEAN.
- **Indeterminado:** (a) si el bid cruzó 2,735 en slices no presentados
  o no evaluados (sin barra del ETF, pata fuera de la cadena por el
  filtro ±30 strikes / 5–17 días, bid agregado ≤ 0, cotización vieja
  por encima del umbral); (b) el reparto spot/IV/theta/spread de salida
  de los −952 brutos; (c) si 0,71 era liquidable en mercado real por
  2 spreads (tamaños y antigüedad desconocidos; el fill LEAN asume
  ejecución completa a la cotización del slice).

## 5. Caso IWM — F2-V2-10

### 5.1 Contrato, dirección y cantidades

| Campo | Valor |
|---|---|
| Señal | 2026-06-17 (mié) 10:30 ET, dir = +1, score = +2, spot (cierre barra) 294,37 |
| Estructura | Vertical de **calls** a débito (alcista), ancho 8 |
| Pata larga | **+4** `IWM260702C00295000` (call 295, vto 2026-07-02, 15 DTE) |
| Pata corta | **−4** `IWM260702C00303000` (call 303, mismo vto) |
| Débito | 3,28 por spread; pagado USD 1.312,00 (4 spreads) |
| Equity / presupuesto | 9.018,60 / 1.352,79 → `pares=2` |

Cotizaciones de entrada derivadas:

| Pata | Bid | Ask | Spread | Fill entrada |
|---|---|---|---|---|
| Larga 295C | 5,08 | 5,15 | 0,07 | compra 4 @ 5,15, fee 2,60 |
| Corta 303C | 1,87 | 1,92 | 0,05 | venta 4 @ 1,87, fee 2,60 |

Débito ejecutable 5,15 − 1,87 = 3,28 = fill neto. Débito a mid:
3,28 − (0,07+0,05)/2 = 3,22. Sin bid/ask del ETF, tamaños ni
antigüedad.

### 5.2 Secuencia ET y salida

Log F2-V2 líneas 92–99:

```
2026-06-17 10:30  FILL larga +4 @ 5.15 · FILL corta −4 @ 1.87 · ENTRY_OK paired=4 · ENTRY debito=3.28
2026-06-17 14:01  EXIT_INTENTO stop_-50% qty=4 bid=0.30 debito=3.28 max_bid=3.50 tp_hecho=False
2026-06-17 14:01  FILL larga −4 @ 4.70 fee 2.60 · FILL corta +4 @ 4.40 fee 2.60
2026-06-17 14:01  EXIT_VERIFICADA cerrados=4 quedan=0
```

- Umbrales: stop 0,5 × 3,28 = **1,64**; TP +50 % = 4,92.
  `max_bid` en slices evaluados: 3,50 (+6,7 %). Tenencia: 3 h 31 min,
  mismo día, 15 DTE a la salida.
- Bid de detección 0,30 = bid larga 4,70 − ask corta 4,40. Fill LEAN
  idéntico, cantidad completa, sin rechazo/parcial/residual. Crédito de
  salida USD 120,00.
- Resultado: bruto −1.192,00; comisiones 5,20 + 5,20 = 10,40;
  **neto −1.202,40** (−13,3 % del equity de entrada; −91,6 % del débito
  pagado).

### 5.3 La anomalía de la pata corta

Contribución por pata al bruto: larga (4,70 − 5,15) × 400 = **−180**;
corta (1,87 − 4,40) × 400 = **−1.012**. La pata corta explica el
84,9 % de la pérdida bruta en 3,5 horas, con la larga casi plana.

Con cotizaciones estrechas y sincronizadas eso no describe un vertical
de calls: si IWM sube, ambas patas suben y el spread se acerca al ancho
(8); si IWM baja, ambas bajan y la recompra de la corta es más barata
que 1,87, no 4,40. La pendiente entre strikes implícita en los fills de
salida es (4,70 − 4,40)/8 = 0,0375 por dólar, y el control del día
siguiente (sección 6) registra a las 10:30 del 18-jun, con spot 292,78,
el call 301 (strike menor, mismo vencimiento) a bid 1,79 / ask 1,83 —
menos de la mitad del ask 4,40 pagado por el 303 la tarde anterior.

Tres explicaciones compatibles con el log, no distinguibles sin más
datos:

1. **Ask ancho pero firme:** el bid de la corta a las 14:01 era mucho
   menor que 4,40 (spread de salida enorme) y el valor liquidable
   cruzando spreads era realmente 0,30. Entonces la pérdida es de
   mercado, concentrada en costo de spread de salida, y el mid del
   spread era bastante mayor que 0,30.
2. **Cotización vieja/asíncrona:** el ask 4,40 de la corta venía de un
   minuto anterior (p. ej. un pico de IWM) mientras el bid 4,70 de la
   larga era del slice de las 14:01, o viceversa; el código no registra
   ni verifica antigüedad, y LEAN llenó contra esa cotización.
3. **Dato erróneo de la cadena de minuto** para ese contrato en ese
   slice.

En los tres casos el backtest cobra −1.202,40 y así queda registrado.
Lo que cambia es la interpretación: (1) es un costo real de salir a
mercado cruzando un ask ancho; (2)/(3) serían un artefacto de datos que
un control de frescura/ancho de spread a la salida habría detectado.
**Probable:** (2) o (1) con spread extremo — en cualquier caso, no un
movimiento sincronizado del subyacente. **No confirmado** cuál.

## 6. Controles ganadores (regla de la sección 0)

Misma mecánica, mismos fills exactos al bid de detección, sin rechazos
ni residuales. La diferencia con los casos no es ejecución LEAN ni
comisiones: es el precio presentado al disparador.

| Control | Entrada (spot) | Estructura | Salidas ET (bid) | Neto |
|---|---|---|---|---|
| F1-V2-04 / F3-V2-03 | 2026-03-23 10:30 (660,99), dir −1, score −2 | +2 put 662 / −2 put 643, vto 2026-04-02, débito 5,43, spreads entrada 0,08/0,06 | 03-24 09:41 TP mitad bid 8,16 (fills 16,11/7,95); 03-24 10:53 trailing bid 6,63 (12,81/6,18), max_bid 8,37 | **+386,40** (bruto 393, fees 6,60) |
| F1-V2-06 / F3-V2-05 | 2026-04-10 10:30 (681,52), dir +1, score +2 | +2 call 682 / −2 call 694, vto 2026-04-24, débito 5,62, spreads 0,03/0,02 | 04-14 13:21 TP mitad bid 8,43 (15,52/7,09); 04-17 12:32 TP +100 % bid 11,24 (30,69/19,45) | **+836,40** (bruto 843, fees 6,60) |
| F2-V2-11 | 2026-06-18 10:30 (292,78), dir +1, score +3 | +2 call 293 / −2 call 301, vto 2026-07-02, débito 3,40, spreads 0,05/0,04 | 06-22 09:57 TP mitad bid 5,11 (8,94/3,83); 06-23 09:31 trailing bid 3,27 (4,93/1,66), max_bid 5,12 | **+151,40** (bruto 158, fees 6,60) |

Lecturas de control:

- El overshoot por gap también aparece a favor y en contra en
  ganadoras: el control IWM salió por trailing a las 09:31 con bid 3,27
  frente a un umbral trailing de 0,8 × 5,12 = 4,096 (overshoot de
  −USD 82,60 en el spread restante), y aun así la operación ganó. El
  disparador por polling no acota el precio de salida en ninguna
  dirección.
- El control SPY de abril confirma el contexto del caso SPY: spot
  681,52 el 10-abr y un vertical de calls que llegó a +100 %; el put
  spread auditado estaba contra ese movimiento.
- El control IWM del 18-jun es la referencia de cotización que hace
  anómalo el ask 4,40 del 303C la tarde anterior (sección 5.3), con la
  salvedad de que es otro strike (301), otro día y spot conocido
  292,78 frente a spot desconocido a las 14:01 del 17-jun.
- Spreads de entrada de los controles: 0,14 / 0,05 / 0,09 totales, del
  mismo orden que los casos (0,08 SPY; 0,12 IWM). Nada en la entrada
  distingue a las perdedoras extremas.

## 7. Atribución en dólares

Identidad exacta, sin forzar el reparto que los datos no permiten.
Sea X = medio spread de salida en dólares,
X = (spread_larga_salida + spread_corta_salida)/2 × contratos × 100,
desconocido porque el log no registra ask larga ni bid corta a la
salida. Entonces:

`neto = movimiento mid→mid − medio spread entrada − X − comisiones`,
con `movimiento mid→mid = bruto + medio spread entrada + X`. X se
cancela en el total: el neto es exacto, pero el reparto
movimiento/spread de salida **no es identificable** con estas fuentes.

| Componente | SPY (×2 spreads) | IWM (×4 spreads) |
|---|---|---|
| Débito pagado | −1.094,00 | −1.312,00 |
| Crédito de salida (fill = bid detección) | +142,00 | +120,00 |
| **Bruto** | **−952,00** | **−1.192,00** |
| — pata larga | −1.708,00 | −180,00 |
| — pata corta | +756,00 | −1.012,00 |
| Movimiento mid→mid | −944,00 + X | −1.168,00 + X |
| Costo medio spread entrada (conocido) | −8,00 | −24,00 |
| Costo medio spread salida | −X (desconocido) | −X (desconocido; sospechosamente grande si el ask 4,40 era ancho) |
| Detección → fill (LEAN, mismo slice) | 0,00 | 0,00 |
| Comisiones (entrada + salida) | −5,20 | −10,40 |
| Residual / asignación / rechazo | 0,00 | 0,00 |
| **Neto** | **−957,20** | **−1.202,40** |

Frente al umbral del stop (la comparación que el diseño sugiere pero
**no garantiza**):

| | SPY | IWM |
|---|---|---|
| Bruto si el fill hubiera sido al umbral −50 % | −547,00 | −656,00 |
| Overshoot bruto bajo el umbral | **−405,00** | **−536,00** |
| Pérdida neta / débito pagado | 87,5 % | 91,6 % |
| Swing bruto desde `max_bid` hasta la salida | +506 → −952 (−1.458) | +88 → −1.192 (−1.280) |

El overshoot no es slippage de la orden: en LEAN la orden se llenó
exactamente al bid que disparó el stop. Es la distancia entre el umbral
y el primer bid presentado al código que lo cruzó.

## 8. Sincronización, faltantes, reuso y barras de minuto

- **Sincronización entre patas:** no verificable. El log guarda un solo
  bid agregado por salida y los fills; no hay timestamp por cotización.
  El código toma bid larga y ask corta de la cadena del mismo slice,
  pero eso no prueba que ambas cotizaciones se hayan generado en el
  mismo minuto: una pata líquida puede actualizar cada minuto y la otra
  arrastrar su última cotización dentro de la cadena. El caso IWM es
  exactamente la firma de ese riesgo (o de un ask ancho).
- **Faltantes que silencian el stop:** sin barra de minuto del ETF no
  hay `on_data` útil; sin cadena o sin una pata, `bid=None`; con bid
  agregado ≤ 0, retorno sin actuar. Ninguno de estos eventos se
  registra en el log, así que su frecuencia durante la tenencia es
  desconocida. En particular, un bid ≤ 0 producido por cotizaciones
  cruzadas/viejas suprime el stop en vez de dispararlo, y el filtro de
  cadena (±30 strikes, 5–17 días) puede dejar fuera una pata si el
  subyacente se aleja — riesgo presente en el caso SPY (corta 635 con
  spot subiendo hacia ~680), no demostrado como causa.
- **Reuso de cotización en el fill:** detección y fill usan el mismo
  slice; el fill es, por construcción, el bid de detección (verificado
  al centavo en casos y controles). Eso mide la mecánica de LEAN, no la
  ejecutabilidad real: no hay tamaños, profundidad, latencia ni mejora
  de precio de combo. El valor «liquidable» del código (cruzar bid/ask
  de cada pata por separado) es además conservador frente a un combo
  real con precio neto, y a la vez optimista si el tamaño cotizado era
  menor que la cantidad o la cotización estaba vieja.
- **Limitación de barras de minuto:** el stop solo existe en los
  timestamps de barra presentados; entre el último slice de un día y el
  09:31 siguiente no hay evaluación posible, y dentro de un minuto no
  se conoce el orden de llegada de barra del ETF y cotizaciones de
  opciones. El `spot` de entrada es cierre de barra, no precio
  ejecutable del ETF. `max_bid` sin hora impide saber cuándo estuvo la
  posición en su mejor punto (SPY: 8,00 en algún slice entre el 1 y el
  8 de abril).
- **Datos que resolverían la indeterminación** (no están en las
  fuentes; ver `FALTANTES_Y_LICENCIA.md`): quote bars de minuto de
  ambas patas con bid/ask, tamaños y timestamp de última actualización;
  barra/cotización del ETF a la salida y durante la tenencia; serie del
  bid del spread y de la pertenencia de cada pata a la cadena por
  minuto; IDs y ack de órdenes; IV/greeks por pata. Con eso se podría
  separar gap real, supresión por faltante y cotización vieja/ancha, y
  atribuir spot/IV/theta con un modelo declarado.

## 9. Causa: confirmada / probable / indeterminada

| Caso | Confirmada | Probable | Indeterminada (dato faltante) |
|---|---|---|---|
| SPY F1-V2-05 / F3-V2-04 | Overshoot del disparador por polling: primer bid de stop presentado 0,71 vs umbral 2,735 (−USD 405 brutos bajo el umbral); fill LEAN = bid, sin slippage, rechazo ni residual; comisiones USD 5,20 | Repricing nocturno/apertura del 8-abr contra el put spread (patas coherentes; spot 681,52 el 10-abr) | Cruce anterior no observado por faltante/bid ≤ 0/cotización vieja; reparto spot/IV/theta/spread salida (X); liquidabilidad real por 2 spreads |
| IWM F2-V2-10 | Disparo intradía 14:01 con bid 0,30 vs umbral 1,64 (−USD 536 brutos bajo el umbral); 84,9 % del bruto por recompra de la corta 1,87→4,40; fill LEAN = bid, sin rechazo ni residual; comisiones USD 10,40 | Ask de la corta ancho, viejo/asíncrono o erróneo — no un movimiento sincronizado del subyacente (divergencia entre patas + control del 18-jun) | Si el ask 4,40 era firme por 4 contratos (pérdida de mercado vía spread) o artefacto de datos; spot y bid/ask completos a las 14:01; X |

## 10. Implicaciones (sin cambiar los resultados)

1. Nombrar el stop como lo que es en cualquier ficha: **disparador
   −50 % sobre bid liquidable en slices de minuto + orden a mercado**,
   pérdida realizada puede acercarse al débito completo (87,5 % y
   91,6 % aquí). El dimensionado por débito (15 % del equity) es la
   verdadera cota de pérdida por operación, no el −50 %.
2. Si se quiere acotar el overshoot, las palancas son de diseño, no de
   reinterpretación: orden límite/stop descansando en broker (con sus
   propios riesgos en opciones), chequeos de frescura y ancho de spread
   por pata antes de disparar **y** antes de llenar, y registro por
   minuto de bid del spread, patas, spot y antigüedad para que la
   próxima auditoría no dependa de `max_bid` sin hora.
3. El caso IWM justifica una **marca de calidad de dato** sobre ese
   slice (14:01 del 2026-06-17, ask del `IWM260702C00303000`) en
   cualquier análisis posterior, manteniendo la pérdida en el resultado
   principal. Sustituirla o excluirla sin la cotización completa sería
   minería a posteriori.
