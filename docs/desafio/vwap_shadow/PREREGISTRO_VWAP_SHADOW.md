# Prerregistro — VWAP shadow SPY/IWM (sin órdenes)

**Fecha de redacción:** 2026-12-20. **Para:** Csar. **Estado:** shadow de
medición; no autoriza órdenes paper ni dinero real.
**HASH_SHA256_DOCUMENTO:** `c554dc6ba591e09e982fa3c11d8dc3d8fd4a6264a3334bdc45d2e9d88673711f`
(hash canónico: SHA-256 de los bytes de este archivo sustituyendo ese
valor por el literal `HASH`; un documento no puede contener el hash de sí
mismo sin esa normalización. El mismo hash y el comando de verificación
están en el `README.md` de esta carpeta.)

No se han consultado resultados nuevos para redactar este prerregistro:
ninguna cifra de rentabilidad de esta señal, en ninguna ventana, ha
influido en las definiciones siguientes. Todo umbral de abajo es una
definición previa, no un parámetro ajustado a datos.

## 1. Hipótesis

En SPY e IWM, cuando una tendencia intradía ya está establecida respecto
al VWAP de sesión, un retroceso hasta el VWAP seguido de una recuperación
en la dirección de la tendencia anticipa continuación durante la hora
siguiente, en magnitud suficiente para pagar los costos de ejecución.
La versión bajista es exactamente simétrica (tendencia bajo el VWAP,
retroceso al alza hasta el VWAP, recuperación a la baja).

Predicción escrita antes de medir (no es una puerta de paso, es lo que
la hipótesis afirma): el retorno direccional medio del subyacente en
60 minutos, de mid a mid, será positivo y superará al del control sin
señal emparejado (§7) en al menos 5 pb; y la esperanza neta por evento
de al menos un brazo ejecutable (ETF o vertical) será positiva con
costos ×1 y ×2 (§10). Si la diferencia señal−control es ≤ 0 en la
muestra prospectiva, la hipótesis queda falsada para esta definición
única y se descarta sin retocar umbrales.

## 2. Datos y reloj

- Instrumentos señal: SPY e IWM. Opciones sobre el mismo ETF de la señal.
- Barras de 5 minutos de la sesión regular, etiquetadas por su hora de
  inicio en `America/New_York`. Solo se usan **barras completas**
  (cerradas); ninguna decisión usa la barra en curso.
- VWAP de sesión, acumulado desde las 09:30 ET con barras completas
  incluida la barra evaluada, con precio típico `TP = (H+L+C)/3`:
  `V_t = Σ(vol·TP) / Σ(vol)`.
- Dispersión VWAP de sesión: `s_t = sqrt( Σ vol·(TP−V_t)² / Σ vol )`,
  con las mismas barras. Si `s_t = 0`, no hay señal en esa barra.
- Posición normalizada: `z_t = (C_t − V_t) / s_t`, con `C_t` el cierre.
- Una barra ausente, con volumen ≤ 0 o con OHLC incoherente invalida la
  secuencia en curso de ese ETF y se registra; el día se marca
  incompleto para ese ETF y no se generan señales tras el hueco en esa
  sesión. No se rellenan barras.
- Precios intradía sin ajustar (el VWAP es de sesión; no cruza días).

## 3. Definición única de la señal

Dirección `d = +1` (alcista) o `d = −1` (bajista). Para cada ETF, día y
dirección corre una máquina de estados determinista sobre barras
completas en orden cronológico: `IDLE → ESTABLECIDA → RETROCESO →
señal o reinicio`. No hay definiciones alternativas ni parámetros por
ETF: SPY e IWM comparten cada umbral.

### 3.1 Tendencia establecida

En `IDLE` se evalúa la tripleta de las tres últimas barras completas
consecutivas `(a, a+1, a+2)`, todas posteriores al último reinicio
(§3.4). La tendencia queda establecida al cierre de `a+2` si se cumple
todo:

1. `d·z > 0` en las tres barras (cierres al lado de la tendencia);
2. `d·z ≥ 1,0` en al menos dos de las tres (extensión real desde VWAP);
3. progreso de precio: `d·(C_{a+2} − C_a) > 0`;
4. pendiente VWAP a favor: `d·(V_{a+2} − V_a) > 0`.

### 3.2 Retroceso al VWAP

En `ESTABLECIDA`, el retroceso es la **primera** barra `b` dentro de las
6 barras siguientes a `a+2` (30 min) que cumple todo:

1. cercanía al VWAP: `−0,50 ≤ d·z_b ≤ 0,25`;
2. toque de la zona: `d·(extremo_b − V_b) ≤ 0,25·s_b`, donde
   `extremo_b` es el mínimo si `d=+1` y el máximo si `d=−1`;
3. retroceso efectivo: `d·(C_b − C_{a+2}) < 0`.

Orden de comprobación por barra en `ESTABLECIDA`: primero invalidación
(`d·z < −0,50` ⇒ reinicio, §3.4), después retroceso; si en 6 barras no
hay retroceso ni invalidación, la tendencia expira y se reinicia tras
la sexta barra.

### 3.3 Recuperación (la señal)

En `RETROCESO`, la recuperación es la **primera** barra `r` entre las 3
barras siguientes a `b` que cumple todo:

1. alejamiento del VWAP a favor: `d·z_r ≥ 0,50`;
2. cierre más allá del extremo del retroceso en dirección de la
   tendencia: `C_r > H_b` si `d=+1`; `C_r < L_b` si `d=−1`;
3. volumen de recuperación: `vol_r ≥ mediana(vol)` de las 12 barras
   completas inmediatamente anteriores a `r` (si hay menos de 12 en la
   sesión, todas las anteriores; mínimo 6, garantizado por el horario);
4. VWAP no en contra durante la recuperación: `d·(V_r − V_b) ≥ 0`.

Invalidación en `RETROCESO`: cualquier barra con `d·z < −0,50` reinicia
antes de evaluar recuperación en esa barra. Si en 3 barras no hay
recuperación ni invalidación, la secuencia expira y se reinicia tras la
tercera barra.

### 3.4 Horario, primera entrada ejecutable y repetidas

- Barra de señal `r`: hora de inicio entre **10:00 y 14:50 ET**
  inclusive. Una secuencia que se completa fuera de esa ventana se
  registra como suprimida (`suppressed_early`/`suppressed_late`) y
  reinicia; no se «guarda» para después.
- **Momento de entrada `E`** = cierre de `r` = inicio de la barra
  siguiente. La primera entrada ejecutable es la primera cotización
  NBBO válida con marca temporal en `[E, E+60 s)` (§8). No se espera un
  precio mejor, no hay orden límite simulada ni entrada en el cierre de
  `r` (eso sería usar el precio que define la señal).
- **Horizonte principal único: 60 minutos** desde `E`, común a ETF,
  vertical, efectivo y control. Momento de salida `E+60 min`; precio de
  salida = primera cotización NBBO válida en `[E+60, E+61 min)`. Sin
  salidas anticipadas, stops, trailing ni toma de beneficios en el
  análisis principal.
- En días de cierre anticipado, la última entrada permitida es
  `cierre_de_sesión − 65 min`; si eso recorta la ventana, manda el
  recorte.
- **Repetidas:** tras una señal, el siguiente `E` del mismo ETF (en
  cualquier dirección) debe estar al menos 65 min después del `E`
  anterior, y hay un máximo de **2 eventos por ETF y día**. Los
  candidatos que choquen con el enfriamiento o el tope se registran
  como `suppressed_repeat` y no son eventos. Tras una señal, la nueva
  tripleta de establecimiento debe empezar después de la barra `r`.
- Tras cualquier reinicio (invalidación o expiración), la nueva tripleta
  debe empezar después de la barra que causó el reinicio.

### 3.5 Ejemplos reconstruibles (sintéticos)

Cifras inventadas solo para fijar la aritmética; no son datos de
mercado. `V` y `s` son los valores acumulados de sesión que en el
registro real se archivan con todas las barras desde las 09:30; aquí se
muestra el extracto que decide. Horas = inicio de barra.

**Alcista, SPY, `d=+1`.**

| Barra | C | V | s | z=(C−V)/s | Comprobación |
|---|---|---|---|---|---|
| 10:00 | 600,90 | 600,00 | 0,60 | +1,50 | tripleta: z>0 |
| 10:05 | 601,50 | 600,30 | 0,60 | +2,00 | z≥1 en ≥2 |
| 10:10 | 602,10 | 600,60 | 0,60 | +2,50 | C sube, V sube ⇒ ESTABLECIDA |
| 10:15 | 600,75 | 600,60 | 0,60 | +0,25 | retroceso: z∈[−0,50;0,25], L=600,55 ⇒ L−V=−0,05≤0,15, C<602,10 |
| 10:20 | 601,20 | 600,75 | 0,60 | +0,75 | recuperación: z≥0,50, C>H_b=601,00, vol 1,20 M ≥ mediana previa 1,00 M, V no baja ⇒ señal |

`E` = 10:25. NBBO ETF en `[E, E+60 s)`: bid 601,24 / ask 601,26.
Brazo ETF: 16 acciones = ⌊10.000/601,26⌋, nocional 9.620,16 USD.
Salida 11:25: bid 602,44 / ask 602,46. Bruto ejecutable
`(602,44−601,26)·16 = +18,88 USD`; comisiones ×1 = 2,00 USD (mínimo
1 USD/lado, §10); neto ≈ **+16,88 USD** (más el devengo BIL del
residual, §6, ≈ 0,00 USD a esta escala). Retorno direccional mid→mid:
`(602,45−601,25)/601,25 = +19,96 pb`.
Brazo vertical: spot mid 601,25 ⇒ call larga K=601 (strike más cercano),
ancho objetivo `0,5 %·601,25 = 3,01` ⇒ call corta K=604, ancho 3.
Cotizaciones: larga bid 1,18/ask 1,22; corta bid 0,42/ask 0,46. Débito
mid `1,20−0,44 = 0,76`; débito ejecutable `1,22−0,42 = 0,80`
(26,7 % del ancho). Contratos `⌊200/(80+1,30)⌋ = 2`; débito pagado
160 USD. Salida: larga bid 1,55/ask 1,59; corta bid 0,55/ask 0,59;
crédito ejecutable `1,55−0,59 = 0,96` ⇒ 192 USD. Bruto +32 USD;
comisiones `2 contratos·2 patas·2 lados·0,65 = 5,20 USD`; neto
≈ **+26,80 USD**. Riesgo planificado `R = 200 USD` (§5): ETF
+0,084 R, vertical +0,134 R.

**Bajista, IWM, `d=−1`.**

| Barra | C | V | s | z | Comprobación (`d·z`) |
|---|---|---|---|---|---|
| 13:00 | 248,10 | 249,00 | 0,60 | −1,50 | tripleta: d·z>0 |
| 13:05 | 247,50 | 248,70 | 0,60 | −2,00 | d·z≥1 en ≥2 |
| 13:10 | 246,90 | 248,40 | 0,60 | −2,50 | C baja, V baja ⇒ ESTABLECIDA |
| 13:15 | 248,25 | 248,40 | 0,60 | −0,25 | retroceso: d·z=0,25, H=248,45 ⇒ d·(H−V)=−0,05≤0,15, C>246,90 |
| 13:20 | 247,80 | 248,25 | 0,60 | −0,75 | recuperación: d·z=0,75≥0,50, C<L_b=248,00, vol 0,90 M ≥ mediana 0,75 M, V no sube ⇒ señal |

`E` = 13:25. NBBO: bid 247,74 / ask 247,76. Brazo ETF corto: 40
acciones = ⌊10.000/247,74⌋, nocional 9.909,60 USD, solo si el préstamo
es verificable (§5); en el ejemplo, disponible ≥40 acciones a una tasa
del 0,30 % anual. Salida 14:25: bid 246,54 / ask 246,56. Bruto
`(247,74−246,56)·40 = +47,20 USD`; comisiones 2,00 USD; costo de
préstamo devengado 1 h ≈ 0,00 USD; neto ≈ **+45,20 USD**.
Brazo vertical: spot mid 247,75 ⇒ put larga K=248; ancho objetivo
`0,5 %·247,75 = 1,24` ⇒ put corta K=247, ancho 1. Larga bid 0,85/ask
0,89; corta bid 0,38/ask 0,42. Débito mid 0,47; ejecutable 0,51
(51 % del ancho). Contratos `⌊200/(51+1,30)⌋ = 3`; débito 153 USD.
Salida: larga bid 1,25/ask 1,29; corta bid 0,50/ask 0,54; crédito
ejecutable `1,25−0,54 = 0,71` ⇒ 213 USD. Bruto +60 USD; comisiones
`3·2·2·0,65 = 7,80 USD`; neto ≈ **+52,20 USD** (+0,261 R; ETF
+0,226 R).

## 4. Tres brazos, un mismo evento

Cada señal crea un `event_id` único
(`VWAP-YYYYMMDD-ETF-HHMM-d`, hora de `E` en ET) y tres brazos shadow
sobre el mismo evento, el mismo `E` y el mismo horizonte de 60 min.
Capital de referencia por brazo: **USD 10.000**. Cada evento es una
medición independiente con su propio capital hipotético: los eventos
solapados no comparten capital ni forman una curva de cartera (§9).

1. **Brazo ETF:** posición larga (`d=+1`) o corta (`d=−1`) en el ETF.
2. **Brazo vertical:** spread vertical a débito 7–14 DTE (§6).
3. **Brazo efectivo:** USD 10.000 en efectivo remunerado BIL (§6.3).

## 5. Brazo ETF: sizing, préstamo y ejecutabilidad

- **Riesgo planificado por evento: `R = USD 200`** (2 % del capital),
  común a ETF y vertical (§6.2). En el ETF, `R` es la pérdida ante un
  movimiento adverso del 2 % del subyacente; no es una pérdida máxima
  (el ETF no tiene tope de pérdida en el horizonte). En la vertical,
  `R` acota el débito, que sí es la pérdida máxima del spread antes de
  costos de cierre. Se declara la asimetría: riesgo comparable en
  planificación, cola distinta.
- Acciones: `⌊10.000 / precio_ejecutable_entrada⌋` (ask si largo, bid
  si corto). Nocional ≈ USD 10.000; el residual queda en efectivo BIL.
- Entrada ejecutable: largo compra al ask, corto vende al bid, de la
  primera cotización NBBO válida en `[E, E+60 s)`. Salida: largo vende
  al bid, corto recompra al ask, primera NBBO válida en
  `[E+60, E+61 min)`. Cotización válida: bid > 0, ask ≥ bid, tamaños
  > 0, marca temporal dentro de la ventana. Cruzada (ask < bid) =
  inválida.
- Liquidez de entrada ETF: spread ≤ máx(USD 0,10; 10 pb del mid). Si una
  cotización válida incumple esto, el brazo es **no ejecutable por
  ilíquido/caro** y queda en efectivo (§8); no se busca otro momento.
  En la salida no hay filtro de liquidez: si hay cotización válida se
  sale a ese precio y se marca `wide_exit` si el spread supera el
  umbral de entrada.
- **Corto solo con préstamo verificable.** Antes de `E` se captura y
  archiva: indicador de prestabilidad/localización, acciones
  disponibles ≥ acciones necesarias, tasa de préstamo anualizada y
  marca temporal de la misma sesión. Si falta cualquier campo, está
  caducado o la disponibilidad es insuficiente, el brazo ETF es
  **no ejecutable (`borrow_unverified`)** y queda en efectivo; nunca se
  asume préstamo. El costo de préstamo se devenga pro-rata por la hora
  de tenencia: `nocional · tasa / (365·24)`.

## 6. Brazo vertical y brazo efectivo

### 6.1 Selección única de la vertical a débito

- Tipo: `d=+1` ⇒ call spread (larga call baja, corta call alta);
  `d=−1` ⇒ put spread (larga put alta, corta put baja). Siempre a
  débito, siempre en la dirección de la señal.
- **Vencimiento:** entre los vencimientos listados con **7–14 días
  calendario** hasta el vencimiento (DTE = fecha de vencimiento −
  fecha del evento), el de DTE más cercano a 10; desempate: el
  vencimiento más temprano. Si no hay ninguno en 7–14 DTE, brazo no
  ejecutable (`no_expiry_7_14`), queda en efectivo.
- Spot de referencia: mid del ETF en la cotización de entrada de §5.
- **Pata larga:** strike listado que minimiza `|K − spot|`; desempate:
  el strike más ITM (menor K en calls, mayor K en puts).
- **Ancho:** objetivo `W* = 0,5 % · spot`. Pata corta: strike listado
  en el lado del beneficio que minimiza `||K_corta − K_larga| − W*|`;
  desempate: el ancho menor. El ancho resultante debe estar entre
  USD 1 y USD 5; fuera de ahí, no ejecutable (`width_out_of_range`).
- No se prueban strikes alternativos: si las patas elegidas por esta
  regla son ilíquidas o caras, el brazo queda en efectivo. Buscar otro
  strike sería otra definición.

### 6.2 Liquidez, precio y sizing de la vertical

Con la primera NBBO válida de cada pata en `[E, E+60 s)` (misma ventana
que el ETF; se archivan ambas marcas temporales):

- Liquidez por pata: bid > 0, ask ≥ bid, tamaños > 0, spread de pata
  ≤ máx(USD 0,10; 10 % del mid de la pata) e interés abierto ≥ 100 en
  cada pata (campo capturado en la sesión; si el campo no existe, es
  fallo de captura, §8, no cero).
- Caro: débito mid > 60 % del ancho, o débito ejecutable
  (`ask_larga − bid_corta`) > 65 % del ancho ⇒ no ejecutable
  (`expensive`), queda en efectivo.
- **Sizing por riesgo:** contratos =
  `⌊R / (débito_ejecutable·100 + comisión_entrada_por_contrato)⌋` con
  `R = USD 200`. Si da 0, no ejecutable (`debit_over_risk`), efectivo.
  El capital no comprometido (10.000 − débito − comisiones de entrada)
  devenga BIL.
- Cierre al horizonte como unidad: en `[E+60, E+61 min)`, primera NBBO
  válida de cada pata; crédito ejecutable =
  `bid_larga − ask_corta`. Sin cierre anticipado ni gestión de patas
  por separado. Si falta la cotización de una pata, el resultado del
  brazo es desconocido (§8), no se mantiene hasta vencimiento en el
  análisis principal ni se marca a mid como sustituto.
- Se archivan por pata: strike, vencimiento, bid/ask/tamaños, interés
  abierto, volumen del día si existe, y delta/IV si la fuente los da
  (para atribución, §11; su ausencia no bloquea el brazo, pero limita
  la atribución y se declara).

### 6.3 Efectivo BIL (convención)

El brazo efectivo no simula una compraventa intradía de BIL (el spread
de una hora dominaría el devengo y no es lo que se compara). Convención
de efectivo remunerado: devengo a la tasa anualizada del BIL capturada
en `E` (yield SEC a 30 días de la fuente; si falta, el último valor
archivado de las 5 sesiones anteriores, marcado `stale_yield`; si no
hay ninguno, resultado del brazo desconocido, §8):

`PnL_efectivo = 10.000 · tasa_BIL / (365·24)` por la hora de horizonte.

La misma convención devenga el residual en efectivo de los brazos ETF
y vertical. Se archiva también la cotización BIL en `E` y `E+60` para
auditoría, pero no entra en el PnL principal.

## 7. Control sin señal emparejado

Para aislar la señal del simple «estar en dirección de la tendencia»,
cada evento busca **un control** sin señal, emparejado en ETF, franja,
dirección y volatilidad, con regla fijada aquí y usando solo datos
disponibles en el momento de cada candidato:

- **Candidatos:** en cada barra completa con inicio entre 10:00 y
  14:50 ET, un ETF genera candidato de control si, con datos de ese
  momento: (a) no es barra de señal ni está en estado `RETROCESO` para
  la dirección asignada; (b) no hubo evento de ese ETF en los 60 min
  anteriores; (c) han pasado ≥ 60 min desde el último candidato
  registrado de ese ETF; (d) dirección asignada
  `d_c = signo(C − V)` con `|z| ≥ 0,50` (lado de tendencia sin la
  secuencia retroceso→recuperación; si `C = V`, no hay candidato).
  El candidato se archiva al cierre de su barra, **antes** de su
  horizonte, con su `E_c` (inicio de la barra siguiente), franja,
  dirección y cubeta de volatilidad.
- **Franja** por hora de entrada: 10:00–11:00, 11:00–12:00,
  12:00–13:00, 13:00–14:00, 14:00–15:00 ET.
- **Volatilidad en el momento:** `RV60 = sqrt(Σ log-retornos²)` de las
  12 barras completas anteriores a la barra del candidato/evento
  (la misma fórmula y ventana para ambos). Cubetas fijas:
  `< 0,25 %`, `0,25–0,45 %`, `> 0,45 %`.
- **Asignación:** los eventos esperan control en orden cronológico
  (FIFO). Cada candidato registrado se asigna al evento en espera más
  antiguo que cumpla: mismo ETF, misma franja, misma dirección, misma
  cubeta RV60, `E_c ≥ E_evento + 65 min` (sin solapar el horizonte del
  evento) y `E_c` dentro de las 5 sesiones siguientes al evento. Un
  candidato sirve a un solo evento. La asignación se archiva al
  registrarse el candidato, antes de conocer su resultado. Si en 5
  sesiones no aparece candidato válido (en el diagnóstico, solo dentro
  de la ventana diagnóstica; nunca se toma un control prospectivo para
  un evento diagnóstico ni al revés): `control_missing`; el evento
  se conserva y la comparación emparejada usa el subconjunto con
  control, declarando la fracción emparejada. No se relaja ningún
  criterio de emparejamiento a posteriori.
- El control se mide como una posición ETF shadow con las mismas reglas
  de §5 (sizing, préstamo verificable si corto, costos, horizonte
  60 min) y su propio `control_id` enlazado al `event_id`. No se crea
  control vertical: la pregunta de señal (§12) es sobre el subyacente.

## 8. No ejecutable, caro/ilíquido y fallos de captura

Tres estados distintos, nunca mezclados:

1. **Ejecutable:** hay cotización válida y pasa liquidez/precio/
   préstamo. PnL con precios ejecutables (§10).
2. **No ejecutable con causa observada** (`illiquid`, `expensive`,
   `borrow_unverified`, `no_expiry_7_14`, `width_out_of_range`,
   `debit_over_risk`): el evento **se conserva**, el brazo queda en
   efectivo BIL esa hora y su PnL es el devengo §6.3. Esto es
   intención-de-tratar: la señal no se beneficia de descartar los
   eventos caros.
3. **Fallo de captura** (`capture_failure`): no hay cotización válida
   en la ventana de entrada o de salida, cotización cruzada/caducada,
   o falta un campo obligatorio (p. ej. interés abierto, tasa BIL sin
   respaldo). El PnL del brazo es **desconocido (NA), nunca cero** y
   nunca efectivo encubierto. El evento cuenta en el denominador, se
   excluye de las medias de PnL y la tasa de fallos se reporta por
   brazo. Si los fallos superan el 20 % de los eventos en un brazo, o
   el emparejamiento de control cae bajo el 50 %, el veredicto de ese
   brazo/pregunta es «inconcluso por captura», no negativo.

Comparaciones: principal **todos los eventos** (intención-de-tratar,
brazo no ejecutable = efectivo, fallos NA fuera de la media con su
conteo); secundaria **ambos ejecutables** (ETF y vertical ejecutables
en el mismo evento) para el cara a cara ETF vs vertical; y por brazo
ejecutable. Cada cifra declara su denominador.

## 9. Solapamientos y dependencia

- El enfriamiento (§3.4) impide solape del mismo ETF. SPY e IWM pueden
  solapar entre sí, y un control puede solapar con eventos de otro ETF:
  se permite, se marca con `overlap_group` (día + intervalos de
  horizonte que se cruzan) y **no** se suma capital como si fuera una
  cartera: la unidad de análisis es el evento con USD 10.000
  hipotéticos. Ninguna curva de equity de cartera se deriva de este
  shadow sin un prerregistro de cartera aparte.
- La dependencia se trata agrupando por día (§12): eventos del mismo
  día, y en especial solapados SPY/IWM, no son observaciones
  independientes.

## 10. Costos ×1 y ×2

- **×1 (principal):** precios ejecutables NBBO (el spread ya está
  pagado al cruzar bid/ask; no se cobra dos veces) más comisiones del
  modelo congelado: ETF USD 0,005/acción/lado, mínimo USD 1/lado;
  vertical USD 0,65/contrato/pata/lado. Préstamo según §5. Devengo BIL
  del residual según §6.3.
- **×2 (estrés):** se recalcula el mismo evento empeorando cada precio
  de entrada y salida en medio spread cotizado de ese lado/pata (el
  costo de spread frente a mid se duplica) y duplicando comisiones y
  tasa de préstamo. Mismos contratos/acciones que en ×1 (el sizing no
  se reoptimiza bajo estrés).
- Se reportan por separado, por evento y brazo: PnL mid→mid, costo de
  spread (mid→ejecutable), comisiones, préstamo y devengo BIL, para
  que ×1/×2 sean reconstruibles y la atribución (§11) no mezcle
  señal con fricción.
- Diagnóstico 2026 sin archivo de cotizaciones (§13): el brazo ETF usa
  apertura de la barra de `E` y de la barra de `E+60` como proxy de
  mid, con medio spread modelado de 1 pb/lado en ×1 (2 pb en ×2) más
  las comisiones de arriba, etiquetado `bar_proxy`. La vertical en
  diagnóstico solo se mide donde exista NBBO de opciones archivado;
  donde no, es `capture_failure`/no reconstruible. Nunca se modela la
  vertical con Black-Scholes ni precios teóricos.

## 11. Reporte por evento, tabla agregada y atribución

Por evento se archiva: `event_id`, ETF, dirección, barras de la
secuencia (establecimiento, retroceso, recuperación) con C/V/s/z y
volumen, `E`, franja, RV60 y cubeta, cotizaciones de entrada/salida de
ETF, patas, BIL y control, préstamo (si corto), sizing de cada brazo,
estado de cada brazo (ejecutable/no ejecutable + causa/fallo), PnL
bruto y neto ×1/×2 en USD, en pb sobre capital (10.000), en múltiplos
de `R` y en pb sobre nocional (ETF: nocional de acciones; vertical:
débito comprometido y, aparte, nocional delta = `|delta_neta|·100·
contratos·spot` si hay delta), costos desglosados, `overlap_group`,
`control_id` y resultado del control.

**Tabla agregada** (una fila por: diagnóstico/prospectivo ×
señal−control, ETF ×1, ETF ×2, vertical ×1, vertical ×2, efectivo BIL,
vertical−ETF ambos-ejecutables; y cortes secundarios SPY/IWM y
largo/corto, sin afirmaciones de subgrupo sin contraste de interacción):

| Columna | Contenido |
|---|---|
| `n_eventos`, `n_dias` | eventos y días distintos con evento |
| `n_ejecutable`, `%_ejecutable` | por brazo; causas de no ejecutable desglosadas |
| `n_fallo_captura`, `%_fallo` | NA de §8, nunca ceros |
| `media_USD`, `mediana_USD`, `total_USD` | PnL neto por evento |
| `media_pb_capital` | media sobre USD 10.000 |
| `media_R` | media en múltiplos de R = USD 200 |
| `media_pb_nocional` | media sobre nocional del brazo |
| `win_%`, `media_ganancia`, `media_perdida` | distribución, no solo media |
| `IC90_bloques_media_USD` | bootstrap por días, §12 |
| `mejor_dia_%_total` | peso del mejor día en el PnL total |
| `sin_mejor_dia_media_USD` | media excluyendo el mejor día |
| `signo_sin_un_dia` | ¿algún leave-one-day-out voltea el signo? |

**Atribución de la diferencia vertical − ETF** (subconjunto ambos
ejecutables, por evento y en media):

```
vertical_neto − ETF_neto
  = (vertical_mid − ETF_mid) − (costos_vertical − costos_ETF)
vertical_mid = delta_implicado + residuo
delta_implicado = delta_neta_entrada·100·contratos·d·(spot_mid_salida − spot_mid_entrada)
```

Se reportan: diferencia total, parte de costos (spread + comisiones +
préstamo), `delta_implicado` frente a PnL mid del ETF (efecto de
exposición delta distinta: se publica el ratio nocional-delta
vertical / nocional ETF), y el residuo (gamma/theta/vega/IV/skew
combinados; no se etiqueta como «theta» sin un repricing con modelo e
inputs archivados, que sería análisis secundario declarado). También:
débito/ancho, DTE, delta neta de entrada y spread total pagado por
brazo. Sin delta archivada, la atribución se limita a
mid vs costos y se declara la limitación.

## 12. Tres preguntas, incertidumbre y dependencia de un día

Tres preguntas separadas, en este orden; ninguna respuesta sustituye a
otra:

1. **¿Hay señal?** Diferencia emparejada evento−control del retorno
   direccional mid→mid del subyacente en 60 min (pb), y nivel del
   evento solo. Bruto de costos a propósito: mide continuación, no
   ejecutabilidad.
2. **¿El ETF la cobra?** Esperanza neta por evento del brazo ETF,
   USD y R, ×1 y ×2, todos-los-eventos y ejecutables.
3. **¿La vertical la cobra mejor?** Esperanza neta del brazo vertical
   ×1/×2 y diferencia vertical−ETF en ambos-ejecutables con la
   atribución de §11.

Incertidumbre: **bootstrap por bloques de día** — remuestrear días con
reemplazo llevando todos sus eventos y controles, 10.000 réplicas,
semilla fija `20261220`, IC percentil 90 % para medias y diferencias
emparejadas. Se reportan además `n_dias`, eventos/día y la fracción de
días con PnL medio positivo. Un P de bootstrap no es una probabilidad
calibrada de ganar dinero en el futuro y no se presentará como tal.

Dependencia de un día: leave-one-day-out completo (media sin cada día),
peso del mejor día en el total y media sin el mejor día (tabla §11). Si
quitar un solo día voltea el signo de una respuesta, o el mejor día
aporta > 25 % del PnL total absoluto, esa respuesta se declara
**frágil** aunque la media sea positiva.

Lectura prospectiva principal: cuando haya ≥ 100 eventos prospectivos
y ≥ 40 días distintos con evento, o a los 6 meses del inicio
prospectivo, lo que ocurra más tarde. Antes de eso, los reportes son
descriptivos y no mueven ningún umbral. Si en 6 meses hay < 30 eventos,
el veredicto es de inviabilidad por frecuencia para esta definición.
Este shadow por sí solo no pasa ninguna estrategia a paper: cualquier
promoción requiere decisión de Csar con las puertas vigentes
(esperanza neta positiva ×1 y ×2 incluida).

## 13. Diagnóstico 2026 y periodo prospectivo

- **Diagnóstico 2026 (acercamiento):** aplicar esta definición tal cual
  a las sesiones de 2026 disponibles hasta el 2026-12-19, con las
  reglas de proxy/fallo de §10. Sirve para comprobar mecánica,
  frecuencia, tasas de ejecutabilidad/fallo y orden de magnitud. Es
  dentro de muestra respecto a cualquier decisión posterior: no valida,
  no se mezcla con lo prospectivo y ninguna cifra suya se presenta como
  evidencia de edge. Si el diagnóstico revela un bug de implementación,
  se corrige el código y se re-corre etiquetado; si se quisiera cambiar
  un umbral, eso es una versión nueva del prerregistro y el diagnóstico
  anterior queda como exploración.
- **Prospectivo:** empieza en la primera sesión posterior al **commit**
  de este prerregistro (no basta escribir el archivo). Todo evento
  anterior a ese commit es diagnóstico, aunque ocurra después de la
  redacción. El README de la carpeta anotará hash del documento, hash
  del commit y fecha de inicio prospectivo.
- **Archivo antes del desenlace:** el registro del evento (secuencia,
  inputs, brazos previstos) se escribe y sella con marca temporal al
  cierre de la barra de señal, antes de `E`; las cotizaciones de
  entrada se archivan antes de `E+60`; la asignación de control al
  registrarse el candidato (§7). Ningún registro se edita tras conocer
  el resultado: las correcciones son registros nuevos que referencian
  al original.
- **Días sin señal también se registran:** por sesión y ETF, un
  registro de sesión con completitud de barras, conteos de estados,
  candidatos de control, señales, suprimidas por causa y fallos de
  captura, incluidos los días con cero señales. Sin ese denominador no
  hay frecuencia ni tasa de fallo honestas. El registro de sesión se
  sella antes de la apertura de la sesión siguiente.
- Archivos previstos en esta carpeta: `eventos_YYYY-MM-DD.jsonl`,
  `controles_YYYY-MM-DD.jsonl`, `sesiones_YYYY-MM-DD.jsonl` y la tabla
  agregada de §11 por lectura. Primer corte publicado el 2026-12-20 en
  la rama `muse/desafio-sistema-aprende-opera` con autorización de Csar.

## 14. Qué falsaría o cerraría esta familia

- Diferencia señal−control ≤ 0 en la lectura prospectiva principal, o
  IC90 por bloques enteramente ≤ 0: familia cerrada sin retocar.
- Señal positiva pero ambos brazos con esperanza neta ≤ 0 a ×2:
  continuación real pero no cobrable a este horizonte/tamaño; cerrada
  como operable, sin cambiar horizonte ni strikes para «rescatarla»
  (eso sería otra hipótesis con su prerregistro).
- Frecuencia < 30 eventos en 6 meses prospectivos, fallos de captura
  > 20 % o emparejamiento < 50 % persistentes: inviable/inconcluso
  por medición, declarado como tal y no como ausencia de edge.
