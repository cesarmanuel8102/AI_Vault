# Implementación Matrix V3 pagador-primero — 2026-12-27

**Orden de Csar:** «Ok, hazlo» tras el panel de expertos Matrix V2/V3.
Implementado y listo para correr; todavía sin medir. Matrix en el
centro como sensor/filtro, deficiencias corregidas dentro:
denominador completo, NBBO ejecutable, riesgo igualado USD 100/op,
pagador identificado por ruta, fuera DIR/Yoel.

## Piezas

1. **Prerregistro congelado**
   (`PREREGISTRO_MATRIX_V3_PAGADOR_PRIMERO_2026-12-27.md`): specs,
   guardas de fricción, fases, criterios de muerte/éxito y predicción
   registrada antes de correr.
2. **Código QC** (`matrix_v3_pagador_primero_qc.py`, 12.016 bytes,
   compila): parámetros `ruta=seguro|term`, `fase=conteo|dinero`.
   - Ruta 1 seguro caro: put spread SPY corta δ −0,10 a −0,16,
     DTE 14–21, larga USD 5 debajo; IV30−RV20 ≥ 0,04, VIX 14–32;
     salida +5 sesiones. Pagador: coberturistas.
   - Ruta 2 term real: calendar puts SPY corta frontal δ −0,35 a
     −0,45 DTE 7–14, larga trasera mismo strike DTE 28–42;
     IV frente−trasera ≥ 0,03, VIX ≥ 16; salida +3 sesiones.
     Pagador: demanda de protección/evento.
   - Conteo 2026 ciego: JSON sin campos de dinero. Dinero solo si
     ejecutables ≥ 12. Agregados derivados en Object Store
     (`matrix_v3_<ruta>_<fase>_2026.json`), una línea FIN, sin
     órdenes LEAN, sin logs por operación, sin exportar dataset.
3. **Captura NBBO IBKR** (`captura_matrix_v3.py`): solo lectura,
   client ID 19764, Gateway paper 4002, cuenta DU verificada,
   `placeOrder` prohibido en código. Denominador completo
   append-only por sesión y ruta; `capture_failure` nunca cero;
   anti-duplicado. Test sintético 11/11 (selección por banda
   δ/DTE, guardas, denominador). Verificación en vivo pendiente
   de la primera sesión con Gateway encendido ~10:30 ET.

## Siguiente paso (navegador QC)

Proyecto nuevo `MATRIX_V3_PAGADOR_PRIMERO`, subir el `.py` como
`main.py` y correr primero las 2 corridas `fase=conteo` 2026
(`ruta=seguro`, `ruta=term`) sin descargar logs. `fase=dinero`
solo en rutas con ejecutables ≥ 12, según guardarraíl.

## Probabilidades (panel, registradas)

Ruta 1 cruzar puerta 12 m ≈12 %; ruta 2 ≈8 %; conjunto ~15 %;
validación P>0,90 ~3 %. Nada a paper por «casi».
