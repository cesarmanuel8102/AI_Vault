# Revisión preparación — Señal 85/15 del 2026-12-31

Fecha revisión: 2026-12-25 (sin sesión NYSE, correcto no registrar).

## Checklist
- [x] Spec congelada: 9 ETFs fracción retornos 63/126/252d ÷9, vol target
  10 % tope 1; BTC 252 días calendario; BIL cash remunerado; USD 10.000.
- [x] Ledger inicial y reglas en hidden_files/paper/; posición vigente
  señal 2026-11-30: 18,89 % invertido, 81,11 % BIL, BTC flat (referencia).
- [x] Chequeos armados: 2026-12-31 ~17:15 ET señal+betas shadow+dry-run
  sin órdenes; 2027-01-04 ~09:45 primer rebalanceo solo si salvaguardas;
  2027-02-01 registro enero shadows JAAA/small-value.
- [x] Salvaguardas ejecutor: cuenta paper verificada cada sesión, universo
  cerrado 9 ETFs+BTC+BIL, máx USD 2.000/orden, kill switch, client ID
  separado Day1, fraccionarias no disponibles (SPY/QQQ desviación declarada).
- [ ] 31-dic: precios cierre con fuente/timestamp por instrumento, señal
  escrita antes de ejecutar, dry-run y aviso si Gateway no responde.
- [ ] 04-ene: verificar paper DU antes de cualquier orden; si falla,
  abortar sin ordenar y registrar fallo en serie económica sin borrar mes.

## Riesgos declarados
P 0,8937/0,8813 cruza estándar 0,85, no validación 0,90; bootstrap no es
probabilidad futura; overlay sin coste transferencia = pequeño optimismo.
Nada que Csar deba hacer hoy.
