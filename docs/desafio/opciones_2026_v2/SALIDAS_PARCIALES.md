# Salidas parciales `tp_+50%_mitad` — original vs v2 (sinlockout2026)

Parte 2, 2026-12-20. Inspección de código y logs; **ambas versiones se
conservan sin tocar** (sin corrección aplicada, sin push). Los tests
deterministas están en `test_salidas_parciales.py` junto a este archivo.

Definición usada en todo el documento: **1 unidad = 1 spread = 1 contrato
por pata** (`pos["qty"]` = contratos por pata). Ojo con el vocabulario de
los logs: `pares=1` no es 1 unidad, es `qty=2` (ver sizing abajo).

## 1. Línea exacta que calcula cuántos spreads cerrar en el primer objetivo

Código inspeccionado (F1/F2/F3 idénticos salvo `VARIANT`/`TICKER`/
`BB_CONTEXTO`; mismas líneas en las tres variantes de cada versión), en
`hidden_files/qc_lab/` del goal:

Original (`sinlockout2026_f{1,2,3}_*_qc.py`), `_gestionar`, línea 217:

```python
                mitad = self.pos["qty"] // 2
                self.pos["tp_hecho"] = True
                self.pos["max_bid"] = bid
                self._salir(now, bid, "tp_+50%_mitad", qty=mitad)
```

v2 (`sinlockout2026_v2_f{1,2,3}_*_qc.py`), `_gestionar`, línea 375:

```python
                mitad = max(1, self.pos["qty"] // 2)
                cerrados = self._salir(now, bid, "tp_+50%_mitad", qty=mitad)
                if cerrados > 0 and self.pos:
                    self.pos["tp_hecho"] = True
```

Diferencias que importan, además del `max(1, …)`:

- Original: `tp_hecho=True` se marca **antes** de enviar órdenes y sin
  verificar fills; `_salir` (líneas 180-193) envía dos `market_order`
  separados (`-q` larga, `+q` corta), cuenta la salida y el PnL aprox. y
  descuenta `pos["qty"] -= q` pase lo que pase con los fills. No hay
  guarda `q <= 0`.
- v2: una sola orden combo `combo_market_order(legs, -qty)` (líneas
  209-211), guarda `if q <= 0: return 0` (línea 316), y `pos` solo se
  reduce/limpia tras verificar cantidades contra portfolio; si queda
  desparejada, `cerrados=0`, no cuenta salida ni PnL y deja
  `residual_long/residual_short` en `pos` + log
  `EXIT_PARCIAL_DESPAREJADA` (líneas 306-345). `tp_hecho` solo se marca
  si cerró limpio y queda posición.

Sizing de entrada (ambas): `pares = int(presupuesto // (debito*100*2))`
(original línea 145; v2 `_pares`, línea 203) y `n = 2 * pares` (original
línea 151; v2 línea 176), con veto si `pares < 1`. Es decir, la posición
nace siempre con `qty` par y ≥ 2: el diseño presupone cerrar la mitad en
contratos enteros. `qty=1` con `tp_hecho=False` solo puede aparecer por
fills parciales (en v2: entrada combo que empareja 1 de 2, o salida
parcial desparejada aplanada después dejando 1 con el TP aún sin marcar).
En el original ni siquiera eso: su `qty` interna solo baja en el propio
TP (2→1, 4→2, 6→3) y ya con `tp_hecho=True`.

## 2. Comportamiento con 1 unidad (1 contrato/pata) al llegar a +50 %

| | Original | v2 |
|---|---|---|
| `mitad` | `1 // 2 = 0` — **redondea a cero** | `max(1, 0) = 1` |
| Órdenes | dos `market_order` de cantidad **0** (una por pata) | un combo `quantity=-1` |
| ¿Cierra la unidad? | **No: la mantiene intacta** (+1/−1) | **Sí: cierra el 100 %**, `pos=None` |
| ¿Pata residual creada? | No (las órdenes cero no mueven nada) | No si llenan ambas patas |
| `tp_hecho` | `True` igualmente: el primer objetivo queda **consumido** sin cerrar nada; la unidad pasa a trailing −20 % / +100 % | Irrelevante: no queda resto para trailing/+100 % |
| Contabilidad | Cuenta 1 salida `tp_+50%_mitad` que no cerró nada; PnL aprox. +0 | Cuenta 1 salida y el PnL de la unidad completa |

Respuesta del motor QC a una orden de cantidad cero en el original: **no
observada** (nunca ocurrió en los logs, ver §3); el código la envía y no
mira el resultado. No se afirma que QC la rechace como inválida, solo que
es una orden sin efecto posible y que el estado avanza como si el TP se
hubiera ejecutado.

Consecuencia estratégica: la v2 se presenta en su cabecera como
«corrección SOLO de ejecución, gestión idéntica», pero con `qty=1` no lo
es: el original deja correr la unidad entera (trailing/+100 %) y la v2 la
cierra entera al +50 %. Con `qty≥2` ambas cierran `qty//2` (qty=3 → 1,
conservan 2, en las dos). La divergencia es exactamente `qty=1`.

## 3. Caso real de 1 unidad en los logs: no existe (denominador)

Logs inspeccionados en `~/workspace/browser_downloads/sess-2279982331/`
(6 archivos, F1/F2/F3 × original/v2). Cantidad inicial = `2*pares` del
`ENTRY`; intentos TP = líneas `EXIT`/`EXIT_INTENTO` con `tp_+50%_mitad`.

| Log | Variante | Entradas | qty inicial | Intentos TP+50 | qty pedida en TP |
|---|---|---|---|---|---|
| …0-Adaptable_Magenta_Seahorse | F1 original | 16 | 2×14, 4×2 | 7 | 1×6, 2×1 |
| …1-Pensive_Magenta_Chimpanzee | F2 original | 16 | 2×2, 4×13, 6×1 | 4 | 1×2, 2×2 |
| …2-Determined_Light_Brown_Panda | F3 original | 10 | 2×8, 4×2 | 5 | 1×4, 2×1 |
| …3-Square_Fluorescent_Yellow_Horse | F1 v2 | 10 | 2×10 | 3 | 1×3 |
| …4-Energetic_Brown_Alpaca | F2 v2 | 14 | 2×7, 4×7 | 6 | 1×3, 2×3 |
| …5-Crawling_Light_Brown_Salmon | F3 v2 | 9 | 2×1, 4×1 | 5 | 1×5 |

Total: **75 entradas, 30 intentos de TP+50, 0 con cantidad inicial 1,
0 salidas con `qty=0`**. En v2 además `parciales=0` y `rechazos_combo=0`
en los tres `FIN_DINERO` (33 `ENTRY_OK`, 0 `ENTRY_PARCIAL`), así que la
vía que podría crear un `qty=1` previo al TP tampoco ocurrió. Por tanto
no hay traza real de 1 unidad que mostrar: el comportamiento de §2 está
fijado por **test determinista etiquetado** (`TestQty1PrimerObjetivo` en
`test_salidas_parciales.py`, mocks locales, no es un log ni mide la
estrategia): débito 2.00, bid del spread 3.00 = 1.5×débito, qty=1 →
original envía `[("L",0),("S",0)]`, conserva +1/−1, `tp_hecho=True`,
cuenta la salida; v2 envía combo −1, queda 0/0, `pos=None`.

## 4. Caso real de 2 unidades: cierra 1, conserva la otra

Traza limpia v2 (log …5-Crawling_Light_Brown_Salmon, F3 v2, líneas
84-95):

- Inicial 2026-11-23 10:30: fills +2 `SPY 261204P00719000` @9.5 y
  −2 `SPY 261204P00705000` @5.88; `ENTRY … debito=3.62 pares=1 paired=2.0`
  (2 unidades).
- Objetivo 2026-11-25 09:31: `EXIT_INTENTO tp_+50%_mitad qty=1 bid=6.89
  debito=3.62` (6.89 ≥ 1.5×3.62=5.43).
- Solicitada: cerrar 1 unidad (combo −1). Respuesta del motor: fill
  −1 larga @21.03 y +1 corta @14.14, sin rechazos.
- Restante verificado: `EXIT_VERIFICADA … cerrados=1.0 quedan=1.0`. La
  unidad conservada salió después por `tp_+100%` el mismo día 09:35
  (bid 7.39 ≥ 2×3.62), fills −1/+1, `quedan=0.0`.

El mismo patrón 2→cierra 1→conserva 1 es el dominante en los 30 TP de
§3 (qty pedida 1 en 23 de 30; el resto son qty inicial 4 → cierra 2).

## 5. Fill de una sola pata: exposición pendiente

Caso real original (log …0-Adaptable_Magenta_Seahorse, F1, líneas 26-45),
2 unidades, débito 6.40 (`SPY 260320P00675000` larga / `P00653000` corta):

- 2026-03-13 11:28, bid 9.63 ≥ 1.5×6.40: `EXIT tp_+50%_mitad qty=1`.
- Motor: pata larga **INVALID** («Insufficient buying power…»), pata
  corta fill +1 @6.21. Portfolio real: **+2/−1** = 1 spread emparejado +
  **1 larga residual** desnuda. El estado interno no lo registra:
  `pos["qty"]` baja a 1, `tp_hecho=True`, salida y PnL contados como
  cierre limpio.
- 2026-03-16 trailing `qty=1`: llenan ambas (−1/+1) → queda **+1/0**, una
  larga huérfana con `pos=None`; venció ITM el 2026-03-21 (QCC −1 y
  asignación −100 acciones). La exposición pendiente solo era visible
  cruzando `ORDER_EVENT`/`FILL`, no en el estado de la estrategia.

En v2 ese mismo fill parcial queda visible por construcción:
`EXIT_PARCIAL_DESPAREJADA`, `pos["residual_long"]=1`, `cerrados=0` (ni
salida ni PnL ni `tp_hecho`), y `_aplanar_desparejado` intenta vender el
exceso al minuto siguiente antes de gestionar. Efecto secundario a tener
presente: aplanado el exceso queda `qty=1` con `tp_hecho=False`, así que
si el bid sigue ≥ +50 % el siguiente `_gestionar` cierra también esa
última unidad como «mitad» (`max(1, …)`).

Tests (`TestSoloUnaPataFill`, deterministas): original qty=2 con la larga
sin fill → portfolio +2/−1, residual larga 1 calculada desde portfolio,
`pos` sin campo residual, salida/PnL contados; v2 mismo escenario →
`residual_long=1` en `pos`, log `EXIT_PARCIAL_DESPAREJADA`, sin salida ni
PnL ni TP marcado; y la secuencia v2 de aplanar + reintentar TP sobre
qty=1 cerrando todo.

## 6. Corrección propuesta (no aplicada): versión/ID propio

Cerrar media unidad con `qty=1` es imposible en contratos enteros; hay
que elegir, y elegir cambia la distribución de resultados frente a al
menos una de las dos versiones. Por eso **no se corrige ninguna de las
dos en sitio**: cualquier cambio va con ID propio, pre-registrado y
medido aparte, previa decisión de Csar:

- `SINLOCKOUT2026_V3_TP50_QTY1_MANTIENE_TRAILING`: si `qty==1` al llegar
  a +50 %, no enviar orden (ni cero ni combo), marcar `tp_hecho=True`,
  `max_bid=bid`, registrar `tp50_omitida_qty1` sin contarla como salida,
  y dejar la unidad a trailing −20 % / +100 %. Es el resultado de
  portfolio que ya produce el original, sin la orden cero ni la salida
  fantasma; difiere de la v2.
- `SINLOCKOUT2026_V3_TP50_QTY1_CIERRA_TODO`: formaliza lo que la v2 ya
  hace con `max(1, …)` (cerrar la unidad entera al +50 %), con el ID
  declarando que es decisión de estrategia, no solo de ejecución.

La guarda de ejecución `q<=0` sin contar salida (ya en v2, línea 316) no
cambia estrategia por sí sola, pero aplicarla al original también sería
una versión nueva: el original se conserva como evidencia de lo medido.

## 7. Tests ejecutados

`python3 -m unittest test_salidas_parciales -v` desde este directorio:
**8 tests, OK** (qty=1 original/v2, qty=2 original/v2, qty=3 ambas,
una-sola-pata original/v2 y secuencia v2 aplanar+reintento). Cargan el
código real de `qc_lab` (original con stub de `AlgorithmImports`, v2 con
sus stubs propios) y conducen `_gestionar` con mocks; no ejecutan QC ni
miden edge. Sin push y sin modificar el código de ninguna versión.
