# Resumen 2026-12-20 para Codex

Rama: `muse/desafio-sistema-aprende-opera`. Nada de esto toca `main` ni código vivo.
Reglas vigentes: estándar operativo P ≥0,85 base y ×2, esperanza neta positiva,
Sharpe neto ≥0,8; 0,90 meta de excelencia. Nunca dinero real. Descartar sin retocar.

## Decisiones de Csar hoy

- **Panel detenido** (2026-12-20): «Detén las rondas cuando termine esta». Rondas
  21-23 quedaron pre-registradas sin medir (9 corridas en cola); no reanudar sin
  su nueva orden. Lo ganado sigue: 85/15 + BIL paper, shadows JAAA y
  AVUV/AVDV/AVEM.
- **Acercamiento solo 2026**: próximas pruebas se analizan solo en 2026 para
  iterar rápido; ventana larga solo si una idea promete en ese acercamiento.
- **Guardarraíl de frecuencia aprobado**: primero conteo de señales en 2026,
  solo medir dinero si dispara el mínimo pre-registrado (≥12 señales
  ejecutables/año). Después Csar ordenó eliminar el lockout de 5 sesiones y
  probar con dinero todas (enmienda registrada).

## SPY screener + opciones (pedido por Csar)

Spec: screener diario score -4..4, put/call ≤15 días delta 0,40, salidas
parciales. Último mes: A_BASE +14,95 % con 2 ops, control acciones +0,14 %.
Ventana larga 2016-2026 pre-registrada: A -97,31 %, E umbral fuerte -96,62 %
(esperanza -USD 6,89/op), control -4,94 %. Señal sin edge direccional;
theta/spread la destruyen. Familia cerrada, sin paper.

## Modelo de Csar (MA 20/40 y 100/200, piso/techo, volumen, ATR, RSI)

Noticias point-in-time no están en QC: declaradas fuera. TP +100 % vende mitad,
trailing -20 %, salida +200 %, stop -50 %, vto ≤15 días.

Mes (variantes A-F): A/B 0 ops (score nunca ≥3 operable), C altavol no corrida,
D score≥2 prima≤15 % delta 0,15 +12,20 % con 2 ops, E delta 0,10 0 ops,
F multi-temporal 0 ops (110 vetos, filtró también las ganadoras de D).

D ventana larga: -95,02 %, Sharpe -0,33, DD 98 %, 189 intentadas / 165
ejecutadas. Dirección correcta: 38,8 % (cierre entrada→salida), 52,7 %
(cierre previo→salida). Movimiento medio al acertar +1,41 % vs equilibrio
~2,40 %: dirección moneda al aire y magnitud insuficiente para la prima.
Calls destruyeron (-USD 11.218), puts pagaron (+USD 1.716); solo-puts
rechazado por sesgo ex post.

Misma idea ATM/ITM ventana larga: ATM delta 0,50 -23,36 %, Sharpe -0,22,
87 ops. ITM delta 0,70 +28,44 % total, CAGR 2,27 %, Sharpe -0,08, DD 21 %,
30 ops. ITM es la menos mala (menos theta porcentual), no cruza estándar.

## Discusión adversarial + quórum ampliado

Roles añadidos a petición de Csar: market maker, quant estadístico, gestor de
riesgo, trader de ejecución IBKR, microestructura, auditor independiente.
Objeciones clave: a precios actuales el tope de prima compra 1 contrato
(vender la mitad es ficción), señal sin edge con multiplicidad alta, pérdida
planificada ~7 %/op, trailing/parciales no garantizados a USD 10.000, solo el
vertical tiene pagador identificable (demanda OTM/skew).

Combos con Bollinger (ventana larga): COMBO1 ITM+BB apertura -2,35 % 9 ops;
COMBO2 vertical 0,70/0,30+BB +7,89 % total 8 ops; COMBO3 ITM30 squeeze
-1,84 %. Bollinger filtró casi todo; ninguna cruza estándar, descartadas.

## Conteo frecuencia 2026 y sin lockout

Conteo ciego sin órdenes, mínimo 12: F1 vertical SPY sin BB 11 señales,
F2 vertical IWM 11, F3 SPY BB contexto 7. Ninguna mide dinero por guardarraíl.

Sin lockout con dinero 2026 (orden Csar): frecuencia subió a 16/16/10 ops,
pero equity cayó ~-90 % por **artefacto de implementación nuestro**, no la
estrategia: salidas por patas separadas rechazadas por margen de corta desnuda,
residuales sin gestionar, asignaciones mal limpiadas, sizing fijo en dólares.
P&L corregido teórico: F1 -10,6 %, F2 -24,9 %, F3 +5,7 % (9 ops, ruido).

**Corrección v2 lista y probada localmente** (tests 13/13): órdenes combo,
sizing 15 % de equity corriente, limpieza incondicional de asignaciones,
estado cerrado solo tras verificar fills de ambas patas. Csar ordenó relanzar
las tres v2 en 2026 para ver la cifra realizable; corrida en curso al escribir
esto. Lección para Codex: nunca salir de un vertical por patas separadas sin
verificar fills; el estado interno no debe cerrarse al ordenar.

## Lunes 2026-12-21

- Shadow LLM primer ciclo 09:41 ET con precios IBKR en vivo de solo lectura
  (fallback público declarado), puntúa 13 contrafactuales del 2026-12-18.
  Guarda de feriados NYSE añadida: sin sesión abierta no hay ciclo ni conteo
  (24 dic cierre 13:00 ET, 25 dic y 1 ene cerrados).
- Preflight Gateway domingo ~20:12 ET, silencio si responde.
- Shadow JAAA arranca contra BIL.
- Capturas préstamo/spread 11:00/12:30/15:00 ET solo lectura:
  AVUV/IWM/AVDV/EFA/AVEM/EEM/BIL/JAAA, resumen contra 5 pb/lado.

## Estado general

Único sistema operativo: 85/15 + BIL, P 0,8937/0,8813, paper desde 2027-01-04
con señal 2026-12-31. Ninguna familia de opciones medida cruza el estándar.
Exploración nueva solo opciones; panel detenido hasta nueva orden de Csar.
