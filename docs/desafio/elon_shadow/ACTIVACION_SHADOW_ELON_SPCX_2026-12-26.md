# Activación — Shadow prospectivo ELON ORB10 SPCX

Csar activó el 2026-12-26 el shadow prerregistrado el 2026-12-25.
Primera sesión medida: lunes 2026-12-28. Sin órdenes, sin dinero real,
sin tocar Day1. IBKR solo lectura (client ID 19762, Gateway paper 4002).

## Spec congelada
Solo SPCX, una operación/día, long/short simétricos. Rango 09:30-09:40 ET,
stop OCO hasta 10:25 ET, TP 0,60×rango, SL 0,40×rango, cierre 15:30 ET
(12:55 sesión corta). Capital shadow USD 10.000, riesgo 0,5 %/op.
Fill pesimista NBBO real (compra ask, venta bid), costes 5 pb/lado base
y 10 pb/lado ×2. Préstamo de shorts registrado a diario; no disponible =
no ejecutable contado, nunca cero. capture_failure nunca es cero señales.

## Mecanismo armado
Capturador `captura_elon.py` (barras 1 min IBKR, NBBO ruptura/salida,
shortable) con lógica verificada en sintético el 2026-12-26 (TP +0,60R,
sin ruptura y capture_failure correctos). Sello de sesión laborables
16:25 ET (`elon-shadow-spcx-sello-sesion`), registro append-only
`sesiones_registro.jsonl`.

## Muestra, muerte y éxito
Mínimo 60 operaciones ejecutables o 6 meses. Muerte sin retocar si
esperanza prospectiva ×2 ≤0, slippage borra el ×2 histórico, o shorts
no disponibles >20 % de señales short. Paper solo con P ≥0,85
prospectivo base y ×2 y decisión de Csar. Evidencia previa: 79 ops,
51,9 % vs equilibrio 40 %, +0,160R base / +0,028R ×2. Promete, no valida.
