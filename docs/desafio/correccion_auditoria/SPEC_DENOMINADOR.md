# Spec — Registro denominador append-only (corrección auditoría 2026-12-26)

Objetivo: que ninguna ausencia se cuente como cero y que todo numerador
(señales, ciclos, operaciones) viaje con su denominador esperado.

## Archivo
`denominador_registro.jsonl` en esta carpeta. Append-only: nunca editar ni
borrar líneas selladas; una corrección es una línea nueva con
`tipo:"correccion"` y `corrige_a:"<registro_id>"`. La lectura válida de una
fecha/sistema es la última corrección que la referencia; las líneas
sustituidas quedan visibles para auditoría.

## Cuándo se escribe
1. **Antes** de la ventana (pre-registro del esperado): una línea
   `tipo:"esperado"` por sistema y sesión con `esperadas` calculadas del
   calendario NYSE (feriados/cierres anticipados verificados) y de la spec
   congelada. Si no hay línea de esperado, la sesión no existe a efectos de
   conteo: prohibido reconstruir el esperado después de ver el resultado,
   salvo línea `auditoria_retroactiva` declarada como tal.
2. **Al sellar** la sesión: una línea `tipo:"sello"` con capturadas,
   capture_failure y señales.
3. Sin sello al cierre del día hábil siguiente = `capture_failure`
   implícito que debe sellarse como tal (senales=null), nunca omitirse.

## Campos obligatorios
`registro_id` único, `tipo`, `sistema`
(shadow_llm|vwap_shadow|elon_shadow|paper), `fecha_o_rango`, `unidad`,
`esperadas`, `capturadas`, `capture_failure`, `senales`, `fuente`, `sellado`.

## Reglas duras (validadas por `validar_denominador.py`)
- `capture_failure > 0` en la unidad de sesión ⇒ `senales` debe ser `null`.
  Un cero solo es válido con captura completa (`capturadas == esperadas`
  en la unidad declarada, o desviación explicada en `senales_nota`).
- `capturadas <= esperadas`; `esperadas >= 0`.
- `senales` entero >=0 o `null`; nunca se imputa 0 a un null al agregar:
  los agregados reportan por separado n_completas, n_capture_failure y
  señales solo sobre completas.
- Degradación (fallback público, NBBO sin observación, préstamo sin
  observación) se cuenta en campos propios, no se mezcla con captura
  completa ni con capture_failure.
- Contraste degenerado se declara: si un brazo no varía (HOLD/NO_TRADE
  siempre), el denominador económico efectivo no es el n de ciclos.

## Unidades por sistema
- shadow_llm: ciclo 30 min en ventana NYSE (13 sesión completa, 7 cierre
  13:00 ET con ancla 09:41). Campos extra: degradadas_fallback_publico.
- vwap_shadow: barra 5 m × ETF (78/ETF sesión completa, 42 cierre 13:00;
  SPY+IWM ⇒ 156 / 84 por sesión) y sesión.
- elon_shadow: sesión SPCX; barras 1 min esperadas 09:30–15:30 (360) o
  09:30–12:55 corta; rango 10/10 obligatorio.
- paper: orden planificada vs enviada vs fill, por rebalanceo.
