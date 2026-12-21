# Continuidad de ejecucion QC: proyecto 41399551

Estado de preparacion verificado el 21 de diciembre de 2026.

## Identidad

- Proyecto QC: https://www.quantconnect.com/project/41399551/code
- Nombre: `Yoel panel LIQ-01-all-20260101-20261218 98f5e8dc9a`.
- Fuentes: commit `1459022e0f26da26ed1c6334d277d9ad6f30ddb1`.
- Plan SHA256: `98f5e8dc9a10fc89abf13b761dded2008b56e01ca48266602f26050c4de44ac7`.
- Motor fijado: LEAN `2.5.0.0.18354`; Always use Master Branch desactivado.
- Compilacion observada: `950494-2f0557`.
- Cuatro archivos completos recuperados del editor mediante seleccion/copia y comparados exactamente con los originales preparados. No se atribuye esta comprobacion a una exportacion independiente de la API.
- Los 25 parametros recuperados del formulario coinciden exactamente con el plan.

## Primer intento de ejecucion

QuantConnect rechazo el inicio con `There are no spare nodes available in your cluster`. No se recibio un ID de backtest del panel y no se considera una corrida iniciada ni encolada.

El unico nodo B2-8 estaba ocupado por el proyecto `41392508`, `Yoel 0925 2020-26 control-etf-dinamico 1797878478`, backtest `74b59b75bbee4d289d188648cc16c5d1`, nombre `baseamplia-etf-20260101-20260131`. Se observo progreso del 89% al 92%. Este porcentaje es una observacion puntual, no un estado permanente.

Las identidades y la configuracion comprobada estan en `evidence/qc_browser_41399551/configuration_verification.json`. El estado de trabajo se conserva en `runs/liq_01_all.browser.state.json`; los recibos de navegador no son recibos del SDK LEAN y no deben hacerse pasar por ellos.

## Orden de continuidad

1. Leer el estado actual del proyecto y conciliar cualquier backtest existente antes de reintentar.
2. Cuando el nodo este libre, iniciar solo `control`, con `max_entry_spread_pct=disabled`.
3. Registrar ID real, nombre real, motor, parametros, hashes de entradas y exportaciones crudas.
4. Reconciliar 143 entradas y 338 eventos contra el libro canonico original; despues interpretar LIQ-01.

## Reconciliacion independiente

El libro de referencia del comparador es `../ampliacion_en_curso/fills_qc.csv`, cartera `baseamplia-cap-20260101-20261218`. El CSV derivado de contabilidad tiene otro esquema y no debe sustituirlo.

Se requieren 143 ENTRY, 85 FAILURE_EXIT, 31 TARGET, 67 TIME_EXIT, 4 VENCIMIENTO, 3 ENTREGA_ACCIONES, 2 Margin Call y 3 SETTLEMENT: 338 eventos en total. Hay siete eventos sin cotizacion: cuatro vencimientos/remociones y tres entregas de acciones.

El log BOOK contiene ID, simbolo, hora UTC, cantidad firmada, precio medio, bid, ask y profundidad; no incluye comisiones. Tampoco cubre automaticamente todos los ejercicios ni las liquidaciones de acciones. EXPIRY identifica las cadenas, pero su hora es de limpieza, no necesariamente la hora de ejercicio. La exportacion de ordenes debe completarse con eventos de ejecucion y comisiones reales antes de normalizar. No asignar comisiones a partir de totales ni copiar cotizaciones de la referencia a la replica. No deduplicar por ID de orden: un ejercicio puede producir remocion de opciones y entrega de acciones.

Las cadenas de entrega TGT, ALNY y DXCM, y el vencimiento WDC, deben conservarse. Comparar cantidades, multiplicadores, flujos de caja, comisiones y secuencia de eventos. La coincidencia de estadisticas es provisional y no demuestra paridad de ejecuciones.
