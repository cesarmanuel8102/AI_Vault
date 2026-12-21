# Diccionario de datos — shadow VWAP

Registro prospectivo en modo shadow (sin órdenes, sin conexión a IBKR ni a
ningún broker) de la familia vertical débito con retroceso a VWAP y puerta
de no-entrar, en SPY e IWM, dirección larga y corta, con brazo de control
emparejado y costos ×1/×2. Este documento define el esquema de
`registro_eventos.csv`; `codigo/captura_evento.py` lo valida y genera
`resultados/tabla_agregada.md` desde el registro.

**Estado al crear el paquete: eventos prospectivos reales = 0.** Hoy,
2026-12-20, es domingo (mercado cerrado), así que no hay eventos
prospectivos reales de hoy; el registro nace solo con la cabecera. Ningún
evento sintético entra en el registro real: el test extremo a extremo usa un
evento etiquetado `SINTETICO_NO_REAL` en un directorio temporal (tmp).

## Unidad de registro

Una fila = un evento × un brazo × un multiplicador de costos. El mismo
`event_id` puede aparecer hasta en 4 filas (VWAP/CONTROL × costos ×1/×2);
la clave única es `(event_id, brazo, multiplicador_costos)`. Así, la señal,
su control y la sensibilidad a costos ×2 quedan emparejados y comparables
sin duplicar eventos.

- `brazo = VWAP`: brazo de tratamiento (señal con retroceso a VWAP y puerta
  de no-entrar, según el prerregistro vigente).
- `brazo = CONTROL`: brazo de control emparejado, definido en el
  prerregistro; `control_id` enlaza cada fila con su contraparte de control
  (para una fila CONTROL, su propio identificador de control).
- `multiplicador_costos = 1 | 2`: escenario de costos. Las filas ×2 repiten
  el mismo evento con `costos_usd = 2 × costos_base_usd`; no son operaciones
  distintas.

## Columnas de `registro_eventos.csv`

| Columna | Tipo / valores | Definición |
|---|---|---|
| `event_id` | texto, obligatorio | Identificador único y estable del evento/señal prospectiva. |
| `brazo` | `VWAP` \| `CONTROL` | Brazo de tratamiento o de control emparejado. |
| `multiplicador_costos` | `1` \| `2` | Escenario de costos (×1 base, ×2 estrés). |
| `fecha_hora_ET` | ISO 8601 con offset ET, obligatorio | Momento de la señal, hora de Nueva York, p. ej. `2026-12-21T10:05:00-05:00`. El offset debe coincidir con EST/EDT de esa fecha. |
| `etf` | `SPY` \| `IWM` | Subyacente. |
| `direccion` | `LARGO` \| `CORTO` | Dirección de la tesis sobre el subyacente. |
| `control_id` | texto, obligatorio | Identificador del control emparejado con este evento. |
| `elegible` | `0` \| `1` | 1 si la señal cumple la elegibilidad del prerregistro (denominador de neto/señal). |
| `ejecutable` | `0` \| `1` | 1 si además pasó la puerta de no-entrar y hay fill shadow de entrada y salida. Exige `elegible=1`. |
| `motivo_rechazo_codigo` | ver lista abajo | `NINGUNO` si ejecutable; en caso contrario, el motivo. |
| `motivo_rechazo_detalle` | texto | Detalle libre del rechazo; obligatorio si no ejecutable. |
| `instrumento_descripcion` | texto | Estructura, p. ej. «vertical CALL SPY 680/681». Obligatorio si ejecutable. |
| `vencimiento` | `YYYY-MM-DD` | Vencimiento de las opciones. Obligatorio si ejecutable. |
| `tipo_opcion` | `CALL` \| `PUT` | Tipo de las patas. Obligatorio si ejecutable. |
| `strike_largo` | número | Strike de la pata comprada. |
| `strike_corto` | número | Strike de la pata vendida. |
| `contratos` | entero > 0 | Número de verticales (shadow). |
| `multiplicador_contrato` | número > 0 | Multiplicador por contrato (100 en opciones sobre ETF). |
| `capital_asignado_usd` | número > 0 | Capital asignado/riesgo máximo de la op; base del capital medio y del exceso BIL. |
| `entrada_fecha_hora_ET` | ISO 8601 ET | Momento del fill shadow de entrada. |
| `entrada_precio` | número firmado | Precio neto ejecutable de entrada: **positivo = débito pagado, negativo = crédito recibido**. |
| `entrada_bid` / `entrada_ask` | número | Bid/ask del vertical en la cotización de entrada (`bid ≤ ask`). |
| `entrada_quote_id` | texto | ID de la cotización de entrada en su fuente (trazabilidad). |
| `entrada_fill_shadow_id` | texto | ID del fill **shadow** (simulado) de entrada; nunca un fill de broker. |
| `salida_fecha_hora_ET` | ISO 8601 ET | Momento del fill shadow de salida (≥ entrada). |
| `salida_precio` | número firmado | Precio neto ejecutable de salida, misma convención de signo. |
| `salida_bid` / `salida_ask` | número | Bid/ask del vertical en la cotización de salida. |
| `salida_quote_id` | texto | ID de la cotización de salida en su fuente. |
| `salida_fill_shadow_id` | texto | ID del fill shadow de salida. |
| `motivo_salida` | texto | Regla que cerró la op (objetivo, invalidación, tiempo, vencimiento…). |
| `mov_fav_usd` | número ≥ 0 | Movimiento favorable máximo (MFE) en USD durante la op. |
| `mov_adv_usd` | número ≤ 0 | Movimiento adverso máximo (MAE) en USD, con signo negativo. |
| `mov_fav_pct_capital` | número | MFE como % del capital asignado. |
| `mov_adv_pct_capital` | número | MAE como % del capital asignado (negativo). |
| `pnl_bruto_usd` | número | `(salida_precio − entrada_precio) × contratos × multiplicador_contrato`, a precios ejecutables, antes de costos explícitos. |
| `costos_base_usd` | número ≥ 0 | Comisiones y costos explícitos estimados a ×1. |
| `costos_usd` | número ≥ 0 | `costos_base_usd × multiplicador_costos`. |
| `pnl_neto_usd` | número | `pnl_bruto_usd − costos_usd`. |
| `bil_retorno_usd` | número | Retorno que habría dado BIL (efectivo remunerado) con el mismo capital asignado y el mismo periodo entrada→salida. |
| `exceso_efectivo_usd` | número | Exceso sobre efectivo remunerado: `pnl_neto_usd − bil_retorno_usd`. |
| `fuente_cotizaciones` | texto | Fuente de las cotizaciones (p. ej. feed/CSV y su marca); obligatorio si ejecutable. |
| `notas` | texto libre | Observaciones; etiquetar aquí cualquier dato no prospectivo. |

### `motivo_rechazo_codigo`

`NINGUNO` (ejecutable) · `NO_ELEGIBLE` (obligatorio si `elegible=0`) ·
`SIN_COTIZACION` · `SPREAD_EXCESIVO` · `PUERTA_NO_ENTRAR` ·
`SIN_FILL_SHADOW` · `DATOS_INCOMPLETOS` · `OTRO`.

Las filas no ejecutables llevan `pnl_bruto_usd`, `costos_usd`,
`pnl_neto_usd` y `exceso_efectivo_usd` vacíos o a 0: cuentan en el
denominador de señales elegibles, nunca como PnL.

## Reglas de validación (las impone `captura_evento.py`)

1. Cabecera exactamente igual al esquema; sin campos desconocidos.
2. Clave `(event_id, brazo, multiplicador_costos)` sin duplicados.
3. Enumerados cerrados: brazo, ETF, dirección, multiplicador, motivo.
4. Fechas-hora ISO 8601 con el offset ET correcto para la fecha; salida no
   anterior a la entrada.
5. Ejecutable ⇒ instrumento, vencimiento, strikes, capital > 0, precios y
   bid/ask de entrada y salida, IDs de cotización y de fill shadow, motivo
   de salida y fuente de cotizaciones.
6. Identidades contables (tolerancia 0,011 USD por redondeo a centavos):
   bruto desde precios, costos = base × multiplicador, neto = bruto −
   costos, exceso = neto − retorno BIL.
7. Signos: `mov_fav_usd ≥ 0`, `mov_adv_usd ≤ 0`, costos ≥ 0.

## Tabla agregada (`resultados/tabla_agregada.md`)

Generada por el código desde el registro; no editarla a mano. Una fila por
brazo compuesto `BRAZO_x{1,2}_{SPY,IWM}_{LARGO,CORTO}` (16 filas de
esqueleto aunque el registro esté vacío):

| Columna | Definición |
|---|---|
| Brazo | Composición brazo × costos × ETF × dirección. |
| Señales elegibles | Filas del grupo con `elegible=1` (incluye rechazadas). |
| Ops ejecutables | Filas del grupo con `ejecutable=1`. |
| Capital medio (USD) | Media de `capital_asignado_usd` de las ops ejecutables (— si no hay). |
| Bruto / Costos / Neto (USD) | Sumas sobre ops ejecutables. |
| Exceso BIL (USD) | Suma de `exceso_efectivo_usd` (neto menos BIL, mismo capital y periodo). |
| Neto/señal (USD) | Neto ÷ señales elegibles: castiga los rechazos, mide la señal completa. |
| Neto/op (USD) | Neto ÷ ops ejecutables. |
| Drawdown (USD) | Peor caída (≤ 0) del PnL neto acumulado en orden cronológico de salida, desde su pico previo. |

## Comandos de reproducción

Desde `docs/desafio/vwap_shadow/`:

```bash
# Validar el esquema del registro real (hoy: 0 filas, solo cabecera)
python3 codigo/captura_evento.py validar --registro registro_eventos.csv

# Regenerar la tabla agregada desde el registro
python3 codigo/captura_evento.py agregar --registro registro_eventos.csv \
    --salida resultados/tabla_agregada.md

# Capturar un evento prospectivo nuevo (JSON con las columnas de arriba;
# se valida y se rechaza si duplica clave o rompe una identidad contable)
python3 codigo/captura_evento.py capturar --registro registro_eventos.csv \
    --evento-json evento.json

# Test extremo a extremo con evento sintético etiquetado, solo en tmp
python3 codigo/test_captura_evento.py
```

El código solo lee/escribe CSV, JSON y Markdown locales: no envía órdenes,
no se conecta a IBKR ni a ningún broker. Los fills registrados son shadow
(simulados a precios ejecutables cotizados), nunca fills reales.
