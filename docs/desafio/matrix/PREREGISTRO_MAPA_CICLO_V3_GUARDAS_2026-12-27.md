# Prerregistro Mapa Ciclo Matrix V3 guardas — 2026-12-27

Orden de Csar: incorporar guarda de prima y alarma de cola como veto si
mejora la Matrix. Sin reabrir selector de instrumento ni brazos A/B de
Codex. Versión nueva, sin heredar evidencia de v1/v2.

## Qué se incorpora (de la serie Codex, etapa 5/6)

- Límite de prima como control de exposición: explicó 2,668 de 3,133 USD
  recuperados en su V3; la selección solo 0,465. Exposición, no edge.
- Alarma de cola como veto ex-ante, no como predicción: en Matrix V2
  detectó 101/105 pérdidas graves pero no evitó operaciones; aquí veta
  antes de entrar con proxies observables.

## Spec congelada

Base idéntica a mapa ciclo v2 (rutas postshock/skewsat/pinsem/liquidez,
universo SPY/QQQ/IWM, n efectivo = fechas-cluster, riesgo USD 100/op,
tarifa 1,30/pata base y ×2, sin órdenes, shadow NBBO pasivo/cruzado).
Único cambio, brazo pareado `guardas=on|off` sobre las mismas señales:

- Guarda prima (motivo 9): veto si débito neto cruzado > USD 0,50/acción
  o si la estructura exige escala < 0,5 para caber en riesgo USD 100
  (exposición excesiva para la cuenta).
- Veto cola (motivo 10): veto si VIX > 32, o IV30−RV20 > 0,12, o
  horquilla total > 35 % del crédito (estructuras de crédito) o > 0,30
  (débito). Proxies ex-ante observables; ninguna predicción.

## Prueba según guardarraíl

1. Conteo ciego 2026 primero, 4 rutas × guardas on/off (8 corridas),
   JSON sin dinero. Dinero solo en rutas con fechas-cluster ≥ 12 en el
   brazo on.
2. Mejora declarada solo si, pareado on vs off en la misma ruta:
   esperanza pasiva ×2 mayor Y peor operación escalada menor, con
   cluster on ≥ 12. Si no, las guardas no se adoptan y no hay v3.1.
3. Nada a paper por esta prueba sola; puerta 85 % y estándar operativo
   siguen gobernando.

Código: `qc_lab/mapa_ciclo_matrix_v3_guardas_qc.py` (12.428 bytes,
compila). Proyecto QC MAPA_CICLO_MATRIX (41756590), subir como main.py,
parámetros ruta/fase/guardas, sin descargar logs. Claves Object Store
`mapa_ciclo_v3_<ruta>_<guardas>_<fase>_2026.json`.
