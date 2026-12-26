# Corrección auditoría 2026-12-26 — Denominador completo + salvaguardas paper

Sin órdenes, sin tocar Windows/base canónica, sin Gateway vivo: inspección
estática de código y registros (el dry-run del ejecutor conecta al Gateway,
así que no se corrió hoy). Fecha: 2026-12-26. Primer rebalanceo: 2027-01-04.

## 1. Denominadores reales

### Shadow LLM (`shadow/ciclos.jsonl`, `estado.json`)
| | n |
|---|---|
| Ciclos esperados 2026-12-18→24 (13+13+13+13+7 cierre 13:00) | 59 |
| Capturados | 59 |
| capture_failure | 0 |
| Degradados: fallback público declarado (13 del 18-dic + ciclos 22–52) | 44/59 |
| Con IBKR live (ciclos 14–21 y 53–59) | 15/59 |
| Determinista HOLD / LLM NO_TRADE / PROPOSE_TRADE | 59 / 59 / 0 |
| Contrafactuales puntuados / pendientes (53–59, cierre 24-dic) | 52 / 7 |

Hallazgo central (confirma auditoría): denominador de captura completo,
pero **contraste degenerado**: ningún brazo varía (determinista en cash sin
posiciones objetivo calculadas, LLM siempre abstención). 59 ciclos ≠ 59
observaciones económicas; Etapa A 59/100 mide supervivencia del registro,
no evidencia. No presentar como contraste pareado hasta que el
determinista lleve posiciones del 85/15 o el LLM proponga.

### VWAP shadow (`vwap_shadow/`)
| | n |
|---|---|
| Sesiones esperadas 21–24 dic / completas / capture_failure | 4 / 1 / 3 |
| Barras 5 m×ETF esperadas (156×3 + 84 cierre anticipado) | 552 |
| Capturadas (24-dic: SPY 42/42 + IWM 42/42, detector) | **84 (15,2 %)** |
| Barras en capture_failure (21–23 dic, senales=null, bien sellado) | 468 |
| Señales | 0 real solo el 24-dic (1 suprimida suppressed_late IWM) |

Discrepancia con la cifra citada en el encargo (73/552): el registro
primario da 84/552. 73 no se reproduce desde `detector_2026-12-24.json`
ni `sesiones_registro.jsonl`; queda corregida aquí. El sellado
capture_failure con senales=null ya era correcto desde el 23-dic.

### ELON shadow (`elon_shadow/`)
Activado 2026-12-26, primera sesión 2026-12-28: esperadas a hoy 0,
capturadas 0, capture_failure 0, senales=null. **No existe aún
`sesiones_registro.jsonl`**: la ausencia del archivo es ambigua (¿no tocaba
o falló el sello?). Riesgo de denominador antes de empezar.
Gaps del capturador (inspección estática de `captura_elon.py`):
- `reg["barras"]=len(app.bars)` cuenta barras de cualquier fecha (la
  ventana 1D puede traer la sesión anterior); no registra barras
  esperadas ni capturadas de la fecha sellada.
- Short con préstamo sin observación (`shortable=None`) se cuenta
  **ejecutada** con flag, igual que entrada/salida sin NBBO
  (`nbbo_estado=sin_observacion...` pero ejecutada con fill de referencia):
  degradación mezclada en el numerador de ejecutables. Debe contarse
  aparte o como no ejecutable, según decida Csar, antes del 28-dic.
- Sin ruptura no se exige completitud de barras hasta el cierre: una
  sesión truncada tras las 10:25 puede sellarse captura_completa 0.

## 2. Registro denominador creado
En esta carpeta: `SPEC_DENOMINADOR.md`, `denominador_registro.jsonl`
(seed retroactivo declarado de los tres sistemas) y
`validar_denominador.py` (solo lectura; probado: seed OK, caso sintético
senales=0 con capture_failure rechazado). Reglas: esperado pre-registrado
antes de la ventana, sello al cerrar, sin sello = capture_failure a sellar,
correcciones como líneas nuevas, null nunca se imputa 0 al agregar.
Pendiente de adopción por los crons (shadow/VWAP/ELON) — no se tocaron hoy.

## 3. Salvaguardas paper (`paper/ejecutor_paper_85_15.py`, estático)
Verificado presente: puerto fijo 4002, client 19763, cuenta única DU o
`problemas` ⇒ `--ejecutar` aborta, kill switch antes de conectar y en
`verificar_fail_closed`, doble llave (`--ejecutar` +
`PAPER_85_15_CONFIRMO=SI`), universo cerrado 9 ETF+BIL rol
CASH_REMUNERADO con asserts, total objetivo ≤10.000, tramos ≤USD 2.000,
limit DAY ±0,2 %, posiciones ajenas/órdenes previas/lecturas incompletas
bloquean, cuenta solo prefijo+hash en registros. Plan en seco 2026-12-19
coherente (BIL 88 en 5 tramos, SPY/QQQ 0 por enteras, desviación
declarada). Ninguna orden enviada consta.

### Hallazgos a corregir antes del 2027-01-04 (por gravedad)
1. **Fail-open parcial**: símbolo SIN_PRECIO se salta (`estado` en plan) y
   el resto de órdenes sí se envía; errores de lectura (`app.errors`) no
   entran en `problemas`. Rebalanceo parcial silencioso.
2. **Sin guarda de frescura del objetivo**: no valida `fecha_senal` del
   ledger; el 4-ene podría ejecutar el objetivo 2026-11-30 si la señal
   del 31-dic no se escribió. Exigir fecha esperada por argumento.
3. **Salidas imposibles**: símbolos con objetivo 0 no entran en
   `simbolos`, así que una posición previa en un ETF que sale de la señal
   (o BIL si el cash objetivo cae a 0) nunca se vende. BTC con peso >0
   tampoco se planifica (solo nota): desviación no bloqueante declarada
   en plan, pero no en el ledger de desviaciones.
4. **Ajenas por símbolo, no por tipo**: una opción sobre SPY pasa el
   filtro (secType ignorado); posición corta preexistente en el universo
   tampoco bloquea.
5. **Máx. por orden sobre precio de referencia**, no sobre el límite:
   compra a ask+0,2 % puede superar USD 2.000 de nocional al límite en
   el borde. `assert` desaparece con `python -O`.
6. Kill switch no se re-chequea justo antes de `placeOrder` (ventana
   entre verificación y envío); `next_id=None` no se comprueba.
7. No se contrasta NetLiquidation/buying power con el capital de
   medición USD 10.000; el plan del mismo día se sobrescribe
   (`plan_ordenes_<fecha>.json`) aunque el ledger sí es append-only.

Nada de esto se corrigió hoy en el ejecutor (fuera del alcance sin
órdenes de esta parte); queda como lista de corrección previa al
2027-01-04, con re-prueba en seco sintética de cada guarda.

## Rutas
- `hidden_files/correccion_auditoria/REPORTE_DENOMINADOR_Y_SALVAGUARDAS_2026-12-26.md` (este)
- `hidden_files/correccion_auditoria/SPEC_DENOMINADOR.md`
- `hidden_files/correccion_auditoria/denominador_registro.jsonl`
- `hidden_files/correccion_auditoria/validar_denominador.py`
