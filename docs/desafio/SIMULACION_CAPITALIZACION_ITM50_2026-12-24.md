# Simulación capitalización alto riesgo — mejor de opciones ITM50 (2026-12-24)

Pedido de Csar: probar la mejor estrategia de opciones demostrada en simulación de
capitalización: 50 % del capital por operación, una a la vez, QC 2025 hasta la fecha.

## Elección

ITM delta 0,70 del modelo D de Csar: +28,44 % total 2016-2026, Sharpe −0,083,
DD 21 %, 30 operaciones. Es la menos mala medida en opciones; no cruza el
estándar operativo ni la puerta del 85 %.

## Spec congelada (prerregistro previo a la corrida)

- Score diario ≥2 a 10:30 ET: MAs 20/40 y 100/200, suelo/techo 20 sesiones,
  volumen+ATR, RSI.
- Puerta alta volatilidad: ATR14 ≥ percentil 70 de 120 sesiones.
- Call/put según signo del score, delta 0,70, vencimiento ≤15 días.
- Una posición a la vez; prima ≤50 % del capital corriente, pares de
  contratos, mínimo 2 para poder vender mitad.
- Guarda spread en dólares < TP en dólares.
- TP +100 % vende mitad; resto trailing −20 % desde máximo o +200 %;
  stop −50 % de prima; salida por tiempo vencimiento−2 15:30 ET.
- Ventana 2025-01-01 a 2026-12-18, USD 10.000, warmup desde 2024-10-01.

Expectativa escrita antes de correr: 4-8 operaciones en 2 años; cada stop
cuesta ~25 % de la cuenta; probabilidad de duplicar ~10-15 %, de perder
>50 % ~35-50 %.

## Resultado

QuantConnect proyecto 41591093, backtest "Energetic Brown Caribou"
(ID 09c99e270b51e1d8e2c419109d71f7ed):

- **Neto −62,11 %**: equity final **USD 3.789** sobre USD 10.000.
- Fees USD 13. Win rate 0 %. Drawdown 62,3 %.
- **4 operaciones, todas perdedoras, en ene-feb 2025**; después sin entradas
  (la señal con puerta de alta volatilidad no volvió a disparar con prima que
  cupiera en el 50 % del capital ya reducido).

Conciliación desde órdenes descargadas, al centavo:

| Entrada | Contrato | Qty | Entrada | Salida | Bruto USD |
|---|---|---:|---:|---:|---:|
| 2025-01-06 | SPY 250117C00592000 | 4 | 10,66 | 5,31 | −2.140 |
| 2025-01-13 | SPY 250124P00586000 | 2 | 12,43 | 3,68 | −1.750 |
| 2025-01-22 | SPY 250204C00600000 | 2 | 10,39 | 4,41 | −1.196 |
| 2025-02-14 | SPY 250228C00603000 | 2 | 11,12 | 5,56 | −1.112 |

Bruto −USD 6.198 − fees USD 13 = **−USD 6.211**; equity 10.000 − 6.211 =
3.789. ✓

## Lectura

La mejor de opciones a tamaño de capitalización tampoco capitaliza: cuatro
stops seguidos a ~25 % de cuenta cada uno dejaron el capital en 38 % y la
estrategia dejó de operar porque la prima ITM ya no cabía en el 50 % del
remanente. Concentrar no crea esperanza; con esperanza no demostrada,
acelera la pérdida y además mata la frecuencia necesaria para recuperarse.

Nada a paper. Lo único que cruza el estándar operativo sigue siendo
85/15 + BIL, que no es de opciones.
