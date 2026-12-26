# Prerregistro ciego — descuento transitorio de puts por rotación semanal WPUT

Fecha de congelación: 2026-12-26. Origen: propuesta del auditor externo en
el plan de corrección de auditoría aprobado por Csar ese día. Hipótesis
**no medida**. Estado al congelar: **sin fuente verificable de flujo**
(ver VERIFICACION_FUENTE_FLUJO_WPUT_2026-12-26.md en esta carpeta). Este
documento fija la prueba antes de mirar cualquier resultado; no autoriza
medir dinero hoy.

## Hipótesis y pagador (obligatorio)

- Mecanismo: replicadores reales del índice WPUT (Cboe S&P 500 One-Week
  PutWrite, hipotético) venderían mecánicamente cada viernes una put ATM
  de SPX a una semana, con poca sensibilidad al precio. Si ese tamaño es
  material frente a la liquidez del strike, la prima/IV de esa put quedaría
  transitoriamente descontada en la ventana de roll y revertiría en la
  sesión siguiente.
- Pagador: el vendedor mecánico forzado que acepta una prima menor que la
  de equilibrio para cumplir su regla/calendario. Sin replicadores de
  tamaño material **no hay pagador y la hipótesis muere a priori**, aunque
  el calendario del índice sea público.
- Lo que NO es la hipótesis: vender puts semanalmente (eso es el propio
  WPUT, familia put-write ya conocida), ni «los viernes las puts están
  baratas» sin flujo que lo cause.

## Puerta 0 — flujo verificable (antes que todo)

No se corre conteo como evidencia ni se mide dinero hasta tener una de:

1. Replicador identificado con AUM/holdings/operaciones que permitan
   estimar contratos por roll vs volumen/OI del strike objetivo; o
2. Tick OPRA con NBBO y condiciones, con clasificación de agresor
   pre-declarada: venta agresora si precio ≤ bid + 0,25×spread del NBBO
   vigente; excluidos prints de órdenes complejas/spread y condiciones
   tardías/canceladas; ventana roll viernes 15:30–16:00 ET vs control
   jueves 15:30–16:00 ET, mismo strike relativo (ATM) y tenor (7 días).

Materialidad mínima para seguir (congelada): ≥12 eventos de roll con dato
de flujo; mediana del nocional vendedor agresor en la ventana de roll
≥1,5× la del control pareado; y ese nocional ≥5 % del volumen diario del
contrato objetivo en la mediana. Si no se cumple: **familia muerta sin
retocar** ventana, strike ni umbrales.

## Spec congelada del candidato (solo si pasa la puerta 0)

Instrumento operable a USD 10.000: SPY (proxy declarado del SPX; el
descuento nace en SPX y puede no trasladarse entero a SPY: riesgo de base
explícito, no se cambia de subyacente tras ver resultados).

- Día: viernes de roll WPUT 2026; si el viernes es feriado de mercado
  (2026-04-03, 2026-07-03, 2026-12-25), el jueves anterior, como manda la
  metodología Cboe.
- Hora de foto/entrada: 15:45 ET (12:45 ET en cierres tempranos
  2026-11-27 y 2026-12-24). Una sola ventana; no se barren 15:30/15:55.
- Estructura definida: put debit spread.
  - Pata larga: primera put SPY con strike ≤ spot (réplica del strike
    WPUT), vencimiento DTE 6–8 días, el más cercano a 7.
  - Pata corta: put del mismo vencimiento con strike más cercano a
    0,99×spot y estrictamente menor que la larga (ancho ≈1 % del spot).
- Salida (fase dinero futura, no hoy): sesión siguiente 10:30 ET, sin
  stops ni take-profit intermedios. La reversión se cobra o no se cobra;
  theta de fin de semana es parte del coste declarado.
- Tamaño sombra: escala = min(1, 200 / pérdida máxima por contrato),
  pérdida máxima = débito cruzado ×100. Nada a paper sin cruzar puertas.

## Conteo ciego 2026 (sin mirar PnL)

Código listo, **sin correr** hasta que exista fuente de flujo:
`hidden_files/qc_lab/wput_roll_conteo_ciego_2026_qc.py`
(parámetro `modo=roll|control_jueves`; salida: JSON agregado en Object
Store, sin logs por operación ni exportar dataset).

El conteo registra por evento intentado: cadena presente, vencimiento
6–8 DTE, strikes según spec, bid/ask de ambas patas, delta de la larga,
IV de la larga y residuo de IV frente a puts vecinas del mismo
vencimiento (mecanismo, no dinero), volumen/OI si la cadena los trae
(contexto de liquidez, **no** flujo agresor).

Ejecutable solo si todo esto se cumple en la foto de las 15:45 ET:

1. Ambas patas con bid > 0 y ask > bid.
2. Delta de la larga entre −0,65 y −0,35 (chequeo ATM).
3. Débito cruzado (ask larga − bid corta) > 0 y < ancho.
4. **Guarda de spread**: suma de spreads de patas ≤
   min(0,30 × débito cruzado, 0,20 × ancho).
5. Pérdida máxima ≤ USD 400 por contrato (escala sombra ≥0,5); si no,
   inoperable por tamaño a USD 10.000.

Control pareado: mismo spec el día hábil anterior al roll (jueves en
semana normal; miércoles si el roll se desplazó a jueves por feriado),
tenor 7 días desde ese día, misma hora y guardas, para comparar
ejecutabilidad y residuo de IV sin confundir tenor. Roll y control no se
suman nunca.

Mínimo para pasar a dinero: **≥12 ejecutables de roll en 2026** y puerta 0
superada. Con 12–29 ejecutables solo cabe «promete»: ventana larga o
prospectivo según la regla de Csar, nada a paper (la puerta del 85 %
exige n ≥30).

## Muerte / descarte sin retocar

- Sin fuente de flujo: aparcada indefinidamente; no se sustituye por
  volumen QC, holdings de NBOS/PUTW ni intuición.
- Flujo presente pero inmaterial (puerta 0 no superada): muerta.
- Ejecutables de roll <12 en 2026, o guarda de spread rechaza >50 % de
  intentadas: inoperable en 2026, muerta sin aflojar guardas.
- Residuo de IV de la larga en roll no más negativo que en control
  (mediana roll ≥ mediana control): no hay descuento que cobrar, muerta
  antes de dinero.
- Fase dinero (solo tras todo lo anterior, acercamiento 2026 primero):
  esperanza neta ≤0 en base o en costes ×2, o no cruza la puerta del 85 %
  con n ≥30: descartada sin retocar ventana, strikes, salida ni guardas.
  Reporte obligatorio: intentadas vs ejecutadas, acierto, movimiento
  cuando acierta vs equilibrio del débito, esperanza neta base/×2,
  peor operación.

## Expectativa escrita antes de medir

Muse, 2026-12-26: lo más probable es que no exista flujo replicador
material atribuible (WPUT es benchmark hipotético; los productos
put-write reales usan otras reglas y calendarios), y que, aun existiendo,
el spread de dos patas más theta de fin de semana se coma un descuento de
fracciones de punto de IV. Probabilidad subjetiva de que supere puerta 0
+ conteo + dinero en 2026: <15 %. Se prerregistra igualmente porque el
auditor lo propuso y el coste de dejarlo fijado es cero; el coste de
medirlo sin flujo sería inventar la evidencia.
