# Comité expandido: todas las ideas y la Matrix — 2026-12-24

Csar aclara: no someter solo la Matrix, sino todas las ideas vivas y cerradas, para que salga lo mejor. Roles: proponente, escéptico, juez, market maker, quant, riesgo, ejecución, microestructura, auditor.

## Ideas sobre la mesa

1. **Matrix** (nueva, Csar): todas las variables internas y externas de una operación con opciones, correlación entre cada par y peso de cada variable sobre el resultado, para descubrir el patrón matemático si existe y generalizar reglas.
2. **85/15 + BIL**: única demostrada, P 0,8937/0,8813, CAGR ~16,3 %, Sharpe 1,37, DD −14,9 %. Paper desde 2027-01-04.
3. **Shadows**: JAAA contra BIL, small-value cubierto AVUV/AVDV/AVEM, VWAP tres brazos, LLM 59/100 Etapa A.
4. **Cerradas hoy**: Yoel direccional (diagnóstico con guardas −USD 102, esperanza negativa), straddle pre-earnings (inoperable a 2 %, −91,17 % a 50 %), ITM50 (−62,11 %), sintéticos Deriv (esperanza negativa por construcción, contraparte la casa).
5. **Aparcadas**: pendiente IV sección cruzada, risk reversal (capital ≥100k), gamma dealers como filtro de régimen.

## Objeciones por rol

- **Proponente:** la Matrix es el causa-efecto de Csar llevado a sistema; sin mapa de pesos seguiremos probando ideas sueltas y pagando fricción por descubrir lo mismo.
- **Escéptico:** con decenas de variables y cientos de operaciones, cualquier método encuentra pesos que explican el pasado. Sin validación fuera de muestra, la Matrix es minería con matriz de correlaciones.
- **Market maker:** el peso dominante ya lo conocemos y es el spread: en Yoel el coste de horquilla fue USD 94.430 contra +1.127 teórico al punto medio. La Matrix debe medir primero lo que cobra el mercado, no lo que promete la señal.
- **Quant:** correlación no es peso causal. Variables colineales (delta/gamma/DTE, IV/VIX) reparten peso arbitrariamente. Método válido: regresión regularizada con validación temporal purgada, importancia por permutación fuera de muestra y estabilidad de pesos entre ventanas; peso que cambia de signo entre ventanas es ruido.
- **Riesgo:** ninguna regla generalizada desde la Matrix opera sin cruzar puerta 85 % y estándar operativo. Concentrar al 50 % ya demostró que el tamaño acelera la esperanza, sea cual sea su signo.
- **Ejecución:** registrar variables en el instante de decisión, no reconstruidas después; NBBO, spread en dólares y profundidad reales o el peso del coste sale subestimado, como en LEAN.
- **Microestructura:** incluir pagador como variable: quién está al otro lado y por qué. Sin pagador, el peso positivo de una variable es probablemente selección.
- **Auditor:** prerregistro de variables, método y criterio de cierre antes de mirar resultados; datos point-in-time; multiplicidad declarada. Lo cerrado hoy no se reabre por la Matrix sin mecanismo nuevo.

## Método válido y eficiente para la Matrix (juez)

1. **Variables cerradas antes de medir** (~25, no 100): internas —delta, gamma, theta/día, vega, IV, IV vs realizada, skew, pendiente term structure, DTE, moneyness, spread en dólares y en % de prima, prima/capital, TP, stop, trailing, hora de entrada—; externas —VIX y su pendiente, régimen de tendencia del subyacente, ATR, distancia a VWAP, calendario (earnings/FOMC/expiración), liquidez del subyacente, tasas—; del operador —riesgo por operación, frecuencia—. Pagador identificado como campo obligatorio.
2. **Datos:** operaciones ya registradas en QC con reglas fijas (Yoel 143+31+23, verticales F1/F2/F3, modelo D 165, straddle 75, ITM) como primera población, declarando que son familias distintas: la Matrix mide pesos dentro de familia y entre familias por separado, nunca mezcladas sin variable de familia.
3. **Peso:** importancia por permutación fuera de muestra con validación temporal (entrenar en años anteriores, medir en el siguiente), regresión regularizada como contraste. Correlaciones se reportan como mapa, no como peso causal.
4. **Muestra mínima:** ≥10 operaciones por variable candidata a peso; con ~25 variables hacen falta ≥250 operaciones por familia o reducir variables. Hoy solo el conjunto agrupado lo alcanza; por familia, Yoel y modelo D se acercan.
5. **Validación:** peso estable en signo y orden entre ventanas y fuera de muestra. Regla generalizada solo si, aplicada como guarda o filtro prerregistrado, mejora esperanza ×2 en ventana no usada para estimar pesos.
6. **Cierre:** si ningún peso es estable fuera de muestra o el dominante es solo spread/theta, la Matrix concluye que no hay patrón explotable en estas familias y se cierra sin retocar variables.

## Ranking de ideas por evidencia y mecanismo (juez)

1. **85/15 + BIL** — demostrada, a paper 2027-01-04. Primero y sin discusión.
2. **Shadows JAAA y small-value** — mecanismo con pagador, midiendo; adopción solo a 12 meses con sí de Csar.
3. **Matrix** — herramienta de diagnóstico, no estrategia. Se construye sobre operaciones ya registradas, coste bajo, y su producto son guardas y descartes, no entradas.
4. **VWAP tres brazos y LLM shadow** — siguen su protocolo; el LLM no opera.
5. **Pendiente IV** — aparcada; solo si la Matrix muestra peso estable de term structure.
6. **Risk reversal y gamma dealers** — esperan capital y fuente de signo fiable, respectivamente.
7. **Cerradas** — Yoel, straddle, ITM50, sintéticos: no se reabren sin mecanismo nuevo.

## Qué se hace primero

1. Paper 85/15 según calendario (señal 2026-12-31, órdenes 2027-01-04 si verifican salvaguardas).
2. Matrix v1 sobre operaciones registradas, con prerregistro de variables y método, sin correr QC nuevo.
3. Shadows según plan. Nada nuevo a paper sin cruzar estándar.

Expectativa escrita: la Matrix probablemente confirmará que spread, theta y tamaño dominan el resultado y que la señal direccional pesa poco; probabilidad de que produzca una regla con esperanza positiva fuera de muestra, ~20 %; de cruzar la puerta del 85 %, <3 %.
