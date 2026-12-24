# Matrix — actualización MATRIX_POBLAR_2026 (2026-12-24)

QC proyecto 41593452, backtest Fat Tan Termite. Vehículo de medición, no estrategia:
rotación de celdas delta×DTE sobre SPY, 2026. Retorno −5,74 % sobre capital amplio,
135 entradas, fees USD 270. Neto reconstruido desde órdenes: bruto −USD 5.472,
neto −USD 5.742, win rate 40,0 %. Pagador declarado en cada fila: ninguno
identificado, compra de convexidad.

## Limitación material: log truncado

El log exportado se truncó a ~100 KB: contiene 69 entradas y 68 salidas
(seq 1–69), no las 135. Las 135 operaciones se reconstruyeron desde órdenes
(270 órdenes), pero las variables completas (griegas, IV, spread, VIX, régimen)
solo existen para 68 operaciones cerradas. No se inventó el resto. Skew put-call
salió constante 0,0 en las 68: variable no capturada de hecho, excluida.
Próxima corrida: registrar en Object Store o partir el log por trimestre.

## Registro único

841 operaciones previas + 135 MATRIX_POBLAR = **976** en
`registro_operaciones_v2.csv`. Detalle completo en `poblar_completas.csv` (68),
todas desde órdenes en `poblar_todas_ordenes.csv` (135).

## Pesos fuera de muestra (n=68, mitad temporal / mitad)

Objetivo: neto sobre prima. Media −6,9 %, win 39,7 % en las 68 completas.
Ridge con 15 variables: MSE OOS 0,0906 vs 0,0822 prediciendo la media,
**R² OOS = −0,10**: el modelo completo predice peor que la media. No hay
patrón explotable demostrado.

Importancia de permutación OOS (ΔMSE; negativo = ruido):
theta/prima 0,0263; vega/prima 0,0084; ATR% 0,0050; moneyness 0,0031;
dirección 0,0010; delta 0,0006; gamma·spot 0,0004; IV 0,0003; VIX y régimen
≈0,0001; DTE −0,0002; spread % prima −0,0025; pendiente term −0,0033;
prima −0,0055.

Correlaciones con neto/prima: theta/prima −0,31; gamma·spot +0,22;
celda −0,21; VIX −0,20; moneyness −0,19; ATR% −0,18; vega/prima +0,17;
DTE −0,16; pendiente term +0,13; régimen +0,13; IV −0,12; prima −0,09;
delta −0,08; dirección −0,08; spread % +0,05.

Estabilidad de signo entre mitades: estables theta, vega, gamma, moneyness,
ATR%, VIX, IV, prima, dirección; inestables delta, pendiente term, spread,
régimen. Correlación theta/prima por mitad: −0,18 / −0,44; gamma·spot
+0,17 / +0,27.

## Lectura honesta

Lo único con peso es el bloque coste/convexidad: theta relativo a prima
(confundido con DTE/celda por diseño de rotación) y, detrás, vega/gamma.
Dirección, delta, IV, VIX, régimen y spread no predicen fuera de muestra en
esta muestra. Spread % medio solo 1,0 % de prima en SPY líquido: aquí manda
theta, no la horquilla. Sigue sin aparecer patrón direccional ni de régimen;
manda el coste de la convexidad comprada sin pagador. n=68 completas está por
debajo del mínimo del comité (≥250 de una familia con captura completa):
esto es descriptivo, no causal. Nada a paper.
