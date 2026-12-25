# Comité — conclusiones positivas del video ELON (ORB 10 min en SPCX)

Fecha: 2026-12-24. Orden de Csar: someter al comité las conclusiones
positivas del video de Mariel Lang y decir a qué se llega. Comité
expandido: proponente, escéptico, market maker, quant, riesgo,
ejecución, microestructura, auditor y juez.

Base verificada: control en acciones OOS 2026-08-17→12-23 (QC
41598332), brazo B opciones delta 0,70 (QC 41599063) y verificación
Matrix pareada 79/79 (rama, SHA 10cd3b50). Cifras recomputadas desde
logs primarios al céntimo.

## Lo que el video afirma, en su versión defendible

ORB de 10 minutos, long y short, en SPCX: TP 0,60×rango, SL
0,40×rango (payoff 1,5:1, equilibrio 40 % de acierto). La conclusión
positiva a juzgar: la ruptura del rango inicial anticipa continuación
suficiente para ganar neto de costes en este activo.

## Proponente

- La señal aguantó fuera de la muestra de la autora: 79 operaciones,
  acierto 51,9 % contra equilibrio 40 % (p ≈ 0,021 bajo la nula).
- Neto acciones +10,75 % base / +2,35 % ×2; esperanza +0,160R /
  +0,028R; DD −7,1 %.
- Ambos lados positivos (long +0,13R, short +0,19R en base) y ambas
  mitades positivas (+5,8 % / +4,7 %): no es beta de un solo sentido
  ni un solo tramo, como sí parecía en la muestra de la autora.
- Sin las 5 mejores operaciones sigue positiva en base. Duración
  mediana 15 min: exposición corta, riesgo definido por operación.

## Escéptico

- La autora eligió activo y parámetros tras ver su muestra; nuestra
  ventana es OOS respecto a sus fechas, no respecto a su selección.
  SPCX es un solo activo post-IPO: el régimen que hace funcionar la
  ruptura puede ser el propio post-IPO y desvanecerse al madurar.
- Dos meses cargan el resultado (sep +7,5 %, nov +6,5 %; oct −3,5 %).
  Bootstrap P(esperanza>0) 0,86 base / 0,57 ×2: lejos de la puerta
  del 85 % de Csar y del estándar operativo 0,85. Promete, no valida.
- Matrix con n=79 no demuestra ningún peso; ruptura temprana y spread
  como régimen son hipótesis para registrar, no filtros aplicables.

## Market maker y ejecución

- Fills QC de barras de 1 minuto al precio exacto: sin slippage de
  ruptura ni gaps a través del stop. Una stop-market real en la
  ruptura de un nombre volátil puede pagar bastante más que los
  5–10 pb/lado analíticos. El ×2 (+0,028R) es frágil: un slippage
  medio adicional de ~3 pb/lado lo borra.
- Préstamo de los 41 shorts no verificado ni cobrado: si SPCX es
  caro o no disponible para corto, medio sistema no existe.
- La expresión en opciones ya respondió: fricción −0,115R/op contra
  su propio contrafactual en acciones, ×2 −USD 10.535 robustamente
  negativo. Delta 0,70 descartada; no retocar delta ni vencimiento
  sobre la misma ventana.

## Microestructura y pagador

- Pagador no identificado con obligación. La hipótesis es flujo de
  apertura post-IPO: participantes que entran tarde, coberturas y
  momentum de titulares nuevos empujando la continuación. Es
  plausible y a la vez transitoria por construcción: si el pagador es
  el régimen post-IPO, el edge tiene fecha de caducidad desconocida.
- Sin pagador obligado, esto es una regularidad empírica de un activo,
  no un mecanismo cobrable en general. No se generaliza a otros
  tickers sin medirlos como hipótesis nueva.

## Riesgo

- Riesgo por operación definido (stop 0,40×rango, stop medio 0,85 %
  del precio, peor operación −1,56 % neta) y DD observado −7,1 %:
  operable en tamaño si algún día cruza puerta. Hoy no la cruza.
- Concentración total en un activo: correlación con el 85/15 baja,
  pero riesgo idiosincrásico máximo. Nada a paper sin cruzar puerta.

## Auditor

- Cifras verificadas al céntimo desde logs; pareo 79/79 acciones vs
  opciones; una discrepancia entre brazos declarada (2026-10-15).
- La conclusión positiva del video se sostiene en su forma débil
  (la señal ganó neto en acciones en esta ventana OOS) y no en su
  forma fuerte (sistema demostrado, rentable en opciones o
  generalizable). El video no aporta denominador ni costes reales.

## Juez — veredicto

1. **Se sostiene:** la señal ORB10 en acciones ganó neto base y ×2 en
   ventana OOS, ambos lados y mitades, con payoff cuyo equilibrio
   (40 %) quedó claramente superado (51,9 %). Es la primera señal
   direccional intradía medida en casa que no muere en el control.
2. **No se sostiene:** que esté validada (P 0,86/0,57, ×2 frágil, dos
   meses cargan), que funcione en opciones (descartada, fricción
   −0,115R/op), ni que se generalice fuera de SPCX post-IPO.
3. **Decisión: shadow prospectivo en acciones, sin órdenes.** Cerrar
   ahora desperdiciaría la única señal direccional que sobrevivió al
   control; operarla violaría la puerta. Shadow es el punto medio
   que la evidencia paga.
4. **Diseño del shadow:** spec congelada idéntica (rango 10 min,
   TP 0,60 / SL 0,40, ventana y lados como en QC), registro
   prospectivo desde la primera sesión tras el prerregistro, captura
   NBBO real en ruptura y salida para medir slippage verdadero,
   disponibilidad y fee de préstamo de shorts registrados cada día,
   variables Matrix ruptura temprana y spread sin usarlas de filtro,
   costes base y ×2. Mínimo 60 operaciones prospectivas o 6 meses,
   lo que llegue después. Criterio de muerte pre-escrito: esperanza
   neta ×2 ≤ 0 al completar el mínimo, o slippage medio que borre
   el ×2 histórico, o shorts no disponibles de forma persistente →
   familia cerrada sin retocar. Solo si la esperanza prospectiva ×2
   es positiva con P ≥ 0,85 se plantea paper, y con decisión de Csar.
5. Expectativa escrita: ~35 % de que el shadow confirme esperanza ×2
   positiva; <10 % de cruzar puerta para paper. Si muere, muere con
   denominador completo, que es lo que el video no dio.
