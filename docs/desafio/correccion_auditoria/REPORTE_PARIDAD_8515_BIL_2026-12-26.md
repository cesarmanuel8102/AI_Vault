# Paridad exacta 85/15+BIL (base y ×2) — corrección auditoría 2026-12-26

Script: `serie_8515_bil_exacta.py` · Serie: `serie_8515_bil_exacta.csv`
(2.817 días, 2015-10-02 → 2026-12-15) · Cifras: `resultados_8515_bil.json`
(con SHA-256 de los 5 inputs). Todo en esta carpeta
(`hidden_files/correccion_auditoria/`). Reproducible con
`python3 serie_8515_bil_exacta.py` (sin red).

## Resultado: reproducción exacta de la cifra vigente

| Serie | P | P exceso s/BIL | CAGR | Sharpe (rf=0) | maxDD | vol |
|---|---|---|---|---|---|---|
| 85/15 sin BIL base | 0,8814 | 0,8361 | 15,60 % | 1,316 | −15,65 % | 11,52 % |
| **85/15+BIL base** | **0,8937** | 0,8509 | **16,34 %** | **1,371** | **−14,93 %** | 11,52 % |
| 85/15 sin BIL ×2 | 0,8703 | 0,8235 | 14,86 % | 1,260 | −16,94 % | 11,53 % |
| **85/15+BIL ×2** | **0,8813** | 0,8355 | **15,53 %** | **1,310** | **−15,87 %** | 11,53 % |

ΔP pareado (mismos bloques): base +0,0123 ± 0,0011 MC; ×2 +0,0110 ± 0,0010 MC.
Equity final sobre USD 10.000: con BIL 54.286 (base) / 50.202 (×2);
sin BIL 50.545 / 47.060. La serie ×2 con BIL que faltaba queda construida
(columna `r_8515_con_bil_x2`, con su equity).

Bootstrap idéntico al vigente: bloques de 21 días, 10.000 réplicas, horizonte
252 días, semilla 123, éxito = compuesto > 0 y esperanza anualizada > 0.

## Cómo se deriva el peso de cash (recuperable, no implícito)

El peso **sí** está en archivos; no hubo que inferirlo:

- `qc_lab/pesos_objetivo_mensuales_local.csv`, columna `cash_combinado`
  (135 señales mensuales). Validado: `cash_combinado + ΣETF (9 tickers) +
  btc_combinado = 1` exacto en las 135 señales. (La columna `suma_regular`
  no es ΣETF — difiere en 0,15 — y no se usa.)
- Cada día rige la última señal mensual **estrictamente anterior** a ese día
  (método del panel 2026-12-19, `medir_panel_local.py`, celda `solo_cash`).
  Cash medio 34,68 % (mín ~0 %, máx 96,85 %).
- Fórmula diaria: `r_conBIL = r_8515_sinBIL + peso_cash·r_BIL − mult·costo`,
  con `r_BIL` del precio ajustado de `fase4/primas/data/BIL.csv` (total
  return; idéntico al BIL.csv del paquete v2 que usó el panel — diferencia
  máxima 0,0 y mismo SHA-256 — y coincidente con el adjclose de
  `panel/datos_bil_yahoo.json` en el solape 2010–2026). BIL CAGR en ventana
  2,13 %. Sin huecos: BIL tiene precio en los 2.817 días de la serie.
- Costo incremental del cash: 5 pb sobre |Δ peso_cash| mensual, cargado el
  primer día del mes; ×2 lo duplica a 10 pb. Sin costo de entrada inicial
  (igual que el panel; declarado, no corregido aquí).
- Base sin BIL: `qc_lab/equity_diaria_local_overlay.csv`
  (`retorno_neto_base`/`retorno_neto_x2`, nocional real overlay), que es la
  base de la cifra honesta 0,8814/0,8703.

## Puente 64/74 pb: no hay discrepancia, son dos medidas distintas

| pb/año | base | ×2 |
|---|---|---|
| Bruto: media(peso_cash·r_BIL)·252 | +69,9 | +69,9 |
| − costo de operar el cash | −6,1 | −12,1 |
| **= neto aritmético (media diaria ×252)** | **+63,9 ≈ 64** | +57,8 |
| Neto en log anualizado | +63,9 | +57,8 |
| **ΔCAGR (con − sin BIL)** | **+74,1 ≈ 74** | +66,6 |

El «+64 pb/año» es la aportación aritmética media; el «+74 pb» es la
diferencia de CAGR. Se reconcilian por identidad exacta:
ΔCAGR = (1 + CAGR_sinBIL)·(exp(Δlog anual) − 1)
= 1,1560 · (exp(0,006387) − 1) = 74,06 pb. Es decir, el mismo flujo de
~64 pb/año compone sobre una equity que ya crece al 15,6 %/año, y por eso
mueve el CAGR ~74 pb. Ninguna de las dos cifras está mal; hay que citar
cuál se usa. (En ×2: 57,8 aritmético → 66,6 de ΔCAGR, misma identidad.)

## Brecha de paridad encontrada (explícita, no resuelta aquí)

`fase2/combinacion/series_8515.csv` (`combo8515_base/x2`) **no es idéntica**
a la base oficial sin BIL (`equity_diaria_local_overlay.csv`), aunque cubre
las mismas 2.817 fechas: difieren en 2.711 días, con media +7,8 pb/año
(base) y +15,6 pb/año (×2) a favor de fase2, máx 1,35 pb/día (base) /
2,70 pb/día (×2). Es contabilidad distinta: fase2 (`series_base.py`)
simula dos sleeves 85/15 con deriva y rebalanceo mensual; la equity oficial
es el nocional real overlay. Si se aplicara BIL sobre fase2 se obtendría
P 0,8952/0,8841 y CAGR 16,43 %/15,71 % — **no** es la cifra vigente y no
debe citarse como tal; queda en el CSV solo como columna diagnóstica
(`r_fase2_con_bil_*_diagnostico`) y en el JSON (`brecha_paridad_fase2`).
La serie oficial con BIL de este reporte usa la base overlay, y por eso
reproduce 0,8937/0,8813 al cuarto decimal.

## Limitaciones declaradas

- El peso de cash es el objetivo mensual de la señal, no el cash realizado
  día a día con deriva entre rebalanceos (mismo supuesto del panel).
- Sin costo de entrada inicial a BIL ni banda de no-operación; costo plano
  5 pb/lado (10 en ×2) sobre el cambio mensual de peso.
- P es bootstrap por bloques sobre el pasado, no probabilidad calibrada de
  futuro; el cash remunerado es higiene de implementación, no edge
  (P de exceso sobre BIL: 0,8509/0,8355).
