# Prerregistro — Shadow prospectivo ELON ORB10 SPCX (sin órdenes)

Fecha: 2026-12-25. Estado: diseño listo, pendiente decisión de Csar para activar.
No envía órdenes IBKR, no toca Day1, no dinero real.

## Hipótesis
La ruptura del rango 09:30–09:40 ET en SPCX continúa lo suficiente para
pagar fricción real: TP 0,60×rango, SL 0,40×rango, equilibrio 40 % acierto.
Evidencia previa OOS 2026-08-17→12-23: 79 ops, 51,9 %, +0,160R base,
+0,028R ×2, bootstrap P 0,86/0,57. Promete, no valida, no cruza puerta 85 %
ni estándar 0,85. Opciones delta 0,70 descartadas (×2 −0,202R).

## Spec congelada (idéntica al control)
- Universo: solo SPCX. Una operación/día, long y short simétricos.
- Rango: máximo/mínimo 09:30–09:40 ET. Entradas stop OCO hasta 10:25 ET.
- TP 0,60×rango, SL 0,40×rango desde fill shadow; cierre 15:30 ET
  (12:55 sesión corta). Sin filtros nuevos: minuto de ruptura y spread se
  registran como variables Matrix, nunca como filtro.
- Capital shadow USD 10.000, riesgo 0,5 %/op hasta SL, acciones enteras.

## Captura prospectiva (lo que el backtest no tenía)
- NBBO real IBKR solo lectura en ruptura y salida: bid/ask/tamaño/hora,
  slippage verdadero stop→fill shadow pesimista (compra ask, venta bid).
- Disponibilidad y fee de préstamo de shorts registrado a diario;
  si no disponible, short = no ejecutable, contado, nunca cero.
- Días sin ruptura, capture_failure y cero señales registrados como tales.
- Variables Matrix por evento: rango %, minuto ruptura, lado, spread pb,
  régimen SMA50, ATR14, VIX si disponible, pagador: no identificado
  (flujo apertura post-IPO, hipótesis).

## Muestra, muerte y éxito (pre-escritos)
- Mínimo: 60 operaciones ejecutables o 6 meses, lo primero que complete.
- Muerte sin retocar: esperanza prospectiva ×2 ≤0; o slippage real borra
  el ×2 histórico; o shorts no disponibles >20 % de señales short.
- Solo con P ≥0,85 prospectivo base y ×2 se plantea paper, con decisión
  de Csar. Expectativa previa: ~35 % confirma ×2 positivo, <10 % puerta.
- Reporte: intentadas/ejecutadas, acierto vs 40 %, esperanza R/USD
  base/×2, slippage medio, por lado y mitades, dependencia de pocas ops.
