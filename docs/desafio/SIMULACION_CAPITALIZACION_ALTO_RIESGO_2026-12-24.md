# Simulación de capitalización alto riesgo (2026-12-24)

Pedido de Csar: 50 % de todo el capital disponible en la mejor operación,
una a la vez, sin iniciar otra hasta cerrar la en curso. Simulación en
QuantConnect, no paper ni dinero real.

## Qué se corrió y por qué esa alternativa

Straddle largo pre-earnings (entrada 3 sesiones antes del anuncio, ATM,
primer vencimiento posterior, cierre sin atravesar el anuncio, TP/stop
±50 % de prima, guarda spread < TP, prima ≤50 % del capital corriente,
una posición a la vez). Es el único candidato con mecanismo y pagador
identificado (Gao/Xing/Zhang: el mercado subestima la incertidumbre 3
días antes, +3,34 % medio bruto) y payoff convexo que no exige 85-90 %
de aciertos. A 2 % de riesgo fue inoperable (0/120); a 50 % sí cabe.
Expectativa escrita antes de correr: esperanza probablemente negativa,
probabilidad de duplicar ~5-10 %, de perder >50 % ~60-75 %.

- Proyecto QC 41589606, backtest "Fat Tan Whale"
  (b1489d47c5b4d24e5bcdfdb9d7bac32c), 2025-01-01 a 2026-12-19.
- Capital USD 10.000. Desviación declarada: calendario de earnings
  embebido como fechas típicas; QC no ofrece calendario futuro PIT.

## Resultado

- **Neto −91,17 %; equity final USD 882,60.** Fees USD 852,40.
  Win rate QC 39 %, drawdown 94,7 %, 75 entradas, expectancy −0,120.
- Reconstrucción desde las 300 órdenes: bruto −USD 8.265,00 menos fees
  USD 852,40 = −USD 9.117,40, reconcilia al centavo con el neto.
  Las fees son el 9,3 % de la pérdida; el 90,7 % es prima perdida
  cruzando horquillas. No fue un problema de comisiones: fue el coste
  de entrada/salida más theta, exactamente la objeción del comité.
- Ganadoras brutas 22/75 (29 %), ganancia media +USD 502, pérdida
  media −USD 365. Racha ganadora máxima 3; racha perdedora máxima 11.
- Por año: 2025, 43 operaciones, bruto −USD 4.605 (13 ganadoras);
  2026, 32 operaciones, bruto −USD 3.660 (9 ganadoras).

## La curva y su dependencia de una operación

- Equity bruta máxima USD 16.659 tras la operación 13 (2025-04-21).
  El pico lo hizo una sola operación: UNH 2025-04-16, débito
  USD 3.280, crédito USD 11.195, **+USD 7.915 (+241 % de prima)**.
  Sin esa operación, el bruto total sería −USD 16.180 en vez de
  −USD 8.265: una operación aportó casi todo el lado bueno.
- Las 5 mejores suman +USD 9.460 brutos; las 5 peores, −USD 7.531.
- Tras el pico, sangría casi continua: bajo USD 7.500 en la
  operación 33 (2025-08-25), bajo USD 5.000 en la 46 (2026-01-19),
  bajo USD 2.500 en la 69 (2026-07-29). Al final el tamaño ya era
  de cientos de dólares por operación: la capitalización compuso
  en contra, como predice Kelly con esperanza negativa.

## Veredicto

La simulación confirma la expectativa escrita: a 50 % por operación
no capitaliza, arruina. El mecanismo pre-earnings no sobrevive a
cruzar dos horquillas dos veces, y concentrar el tamaño solo acelera
el resultado de una esperanza negativa. Nada a paper; la alternativa
queda descartada también como vehículo de capitalización. Lo que
sigue en pie es el 85/15 + BIL y los shadows.
