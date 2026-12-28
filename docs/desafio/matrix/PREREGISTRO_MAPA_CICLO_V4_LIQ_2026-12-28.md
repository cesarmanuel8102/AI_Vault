# Prerregistro Mapa Ciclo Matrix V4 LIQ — 2026-12-28

Orden de Csar: integrar el filtro de liquidez/exposición de Codex (informe
2.217 oportunidades, commit bb73104) y probarlo pareado on/off para
comparar, sin reabrir selector de instrumento, AMP ni brazos A/B.
Versión nueva, sin heredar evidencia de v1/v2/v3 guardas.

## Qué se incorpora (Codex etapa 10, LIQ)

LIQ dejó +470 USD 2024–26 con 55 cierres frente a −2.146 del screener;
evitar 93 operaciones explicó 2.569 de la mejora de 2.616. Es control de
fricción/exposición, no predicción: una operación aporta 415 de los 470
y el IC95 frente a efectivo incluye cero. AMP (ampliación de universo)
reprodujo LIQ sin operaciones nuevas y queda fuera por ser selector.

Definición LIQ original (contrato único 0DTE): puntas frescas con tamaño
≥1, horquilla ≤ USD 0,10 y ≤5 % del punto medio, volumen del contrato
≥1 en la barra, pronóstico neto > fricción de horquilla completa + USD 2,
revalidación en segunda barra con horquilla ≤2× la primera.

## Spec congelada

Base idéntica a mapa ciclo v2 (rutas postshock/skewsat/pinsem/liquidez,
universo SPY/QQQ/IWM, n efectivo = fechas-cluster, riesgo USD 100/op,
tarifa 1,30/pata base y ×2, sin órdenes, shadow NBBO pasivo/cruzado).
Único cambio, brazo pareado `liq=on|off` sobre las mismas señales.
Adaptación declarada de contrato único a estructura multipata:

- Por pata (motivos 11–13): tamaño bid/ask ≥1, horquilla ≤0,10 y
  ≤5 % del punto medio de la pata, volumen ≥1 en la barra.
- Fricción (motivo 14): en estructuras de crédito, crédito cruzado >
  horquilla total + 0,02 (proxy del pronóstico LIQ). En débito no hay
  crédito-pronóstico; solo aplican las patas.
- No se transfiere la revalidación en segunda barra: la decisión v2 es
  única a las 10:30 ET, sin par 10:31/10:32. Declarado, no oculto.

## Prueba según guardarraíl

1. Conteo ciego 2026 primero, 4 rutas × liq on/off (8 corridas), JSON
   sin dinero. Dinero solo en rutas con fechas-cluster ≥12 en brazo on.
2. Mejora declarada solo si, pareado on vs off en la misma ruta:
   esperanza pasiva ×2 mayor Y peor operación escalada menor, con
   cluster on ≥12. Si no, LIQ no se adopta y no hay v4.1.
3. Nada a paper por esta prueba sola; puerta 85 % y estándar operativo
   siguen gobernando. Predicción registrada: LIQ literal por pata es
   estricto en multipata; conteo on bajo o cero es resultado válido.

Código: `qc_lab/mapa_ciclo_matrix_v4_liq_qc.py` (12.969 bytes, compila).
Proyecto QC MAPA_CICLO_MATRIX (41756590), subir como main.py, parámetros
ruta/fase/liq, sin descargar logs. Claves Object Store
`mapa_ciclo_v4_<ruta>_<liq>_<fase>_2026.json`.
