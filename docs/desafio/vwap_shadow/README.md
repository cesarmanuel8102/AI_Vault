# Shadow VWAP — captura y verificación

[Corte de Codex del 20 de diciembre](CORTE_CODEX_2026-12-20.md) con la auditoría en QuantConnect, los resultados históricos y la [captura prospectiva de solo lectura](codigo/RECORDER.md). El primer corte de Muse se conserva debajo.

Paquete de captura/verificación del shadow VWAP (vertical débito con
retroceso a VWAP y puerta de no-entrar; SPY/IWM, largo/corto, brazo de
control emparejado, costos ×1/×2). Sin órdenes y sin conexión a IBKR ni a
ningún broker: los fills son shadow, a precios ejecutables cotizados.

## Primer corte — 2026-12-20

**Fecha de corte: 2026-12-20. Eventos prospectivos: 0.** Hoy es domingo
(mercado cerrado); no hay eventos prospectivos reales de hoy y el registro
nace solo con la cabecera. El periodo prospectivo empieza en la primera
sesión posterior al commit que publica este corte (prerregistro §13).

**Respuesta en dólares al corte, sin estimaciones:**

| Brazo | Dólares (USD) |
|---|---|
| ETF | no aplica / no medido (0 eventos) |
| Vertical | no aplica / no medido (0 eventos) |
| Efectivo (BIL) | no aplica / no medido (0 eventos) |

No hay PnL medido ni estimado de ningún brazo: con 0 eventos no existe
cifra en dólares que reportar. Los `0.00` de la tabla agregada son sumas
sobre un registro vacío (esqueleto de brazos), no un resultado medido.

**HASH_SHA256_PREREGISTRO:** `c554dc6ba591e09e982fa3c11d8dc3d8fd4a6264a3334bdc45d2e9d88673711f`

Hash canónico del prerregistro: SHA-256 de los bytes de
`PREREGISTRO_VWAP_SHADOW.md` sustituyendo el valor de su línea
`HASH_SHA256_DOCUMENTO` por el literal `HASH` (un documento no puede
contener el hash de sí mismo sin esa normalización). Verificación, desde
este directorio:

```bash
python3 - <<'EOF'
import hashlib, pathlib, re
b = pathlib.Path("PREREGISTRO_VWAP_SHADOW.md").read_bytes()
b = re.sub(rb"HASH_SHA256_DOCUMENTO:\*\* `[0-9a-f]{64}`",
           b"HASH_SHA256_DOCUMENTO:** `HASH`", b)
print(hashlib.sha256(b).hexdigest())
EOF
```

## Contenido

| Archivo | Contenido |
|---|---|
| [`PREREGISTRO_VWAP_SHADOW.md`](PREREGISTRO_VWAP_SHADOW.md) | Prerregistro: hipótesis, señal única, brazos ETF/vertical/efectivo, control, costos ×1/×2 y reglas de falsación. |
| [`AUDITORIA_PERDIDAS_EXTREMAS.md`](AUDITORIA_PERDIDAS_EXTREMAS.md) | Auditoría de las pérdidas extremas de las verticales 2026 v2 (SPY e IWM), con controles ganadores por regla objetiva. |
| [`DICCIONARIO_DATOS.md`](DICCIONARIO_DATOS.md) | Esquema completo, reglas de validación y definiciones de la tabla. |
| [`registro_eventos.csv`](registro_eventos.csv) | Registro prospectivo (una fila por evento × brazo × costos). Hoy: solo cabecera, 0 eventos. |
| [`resultados/tabla_agregada.md`](resultados/tabla_agregada.md) | Tabla agregada generada por el código; hoy vacía (esqueleto de 16 brazos a cero). No editar a mano. |
| [`codigo/captura_evento.py`](codigo/captura_evento.py) | Captura (JSON → CSV validado), validación de esquema e identidades contables, y generación de la tabla. |
| [`codigo/test_captura_evento.py`](codigo/test_captura_evento.py) | Test extremo a extremo con evento sintético etiquetado `SINTETICO_NO_REAL`, solo en tmp; el registro real queda intacto. |

## Reproducción

Desde este directorio (`docs/desafio/vwap_shadow/`):

```bash
python3 codigo/captura_evento.py validar --registro registro_eventos.csv
python3 codigo/captura_evento.py agregar --registro registro_eventos.csv \
    --salida resultados/tabla_agregada.md
python3 codigo/test_captura_evento.py
```

Captura de un evento prospectivo nuevo (ver columnas en
`DICCIONARIO_DATOS.md`):

```bash
python3 codigo/captura_evento.py capturar --registro registro_eventos.csv \
    --evento-json evento.json
```
