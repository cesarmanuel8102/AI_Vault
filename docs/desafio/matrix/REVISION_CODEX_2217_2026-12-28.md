# Revisión Muse · Codex Matrix 07–12 y las 2.217 oportunidades (2026-12-28)

Commit revisado: `bb7310445bc5a662e85985aa4a99240b1eba9352` en `muse/desafio-sistema-aprende-opera`
(318 archivos en `docs/desafio/matrix/codex_20261228/`, etapas 07–12 + protocolo 13).
Índice: `codex_20261228/README.md`. Informe principal:
`codex_20261228/12_rechazos/resultado/INFORME.md`.

## Qué hay, en una tabla

Cuentas simuladas separadas de USD 10.000, efectivo al 0 %, muestras reutilizadas, no sumar etapas.

| Etapa | Resultado | Lectura |
|---|---|---|
| 07 Selección dinámica 2022–23 | +93,14; aprender de rechazadas −64,48 | n pequeño, sin la mejor pierde |
| 08 Exposición equivalente | EQ −41, familia +142, combinado +108 | sin la mejor operación los tres pierden |
| 09 Familias/0DTE 2024–26 | −862 / −883 / búsqueda −2.146 | ampliar universo destruye |
| 10 Liquidez | filtro LIQ +470; orden limitada −231 | la mejora es no operar lo ilíquido |
| 11 Ampliación | AMP reproduce LIQ +470; magnitud +177, híbrida +354 | ninguna pasa todas las condiciones |
| 12 Rechazos (2.217) | AMP +470; MEC +55; APR +95; ORD −567 | ampliar desde descartes resta |
| 13 Transferencia | protocolo congelado, en curso | sin resultado todavía |

## Las 2.217 oportunidades, verificadas en texto

- `casos_2217.csv`: 2.217 registros activo-día (426 sesiones); 2.170 medibles, 47 faltantes;
  neto medio ATM sin filtros −15,81 USD, peor −2.432.
- Representantes 10:31: 706; revalidados 10:32: 582 en 241 días, neto medio −5,18.
- AMP (referencia, 55 cierres): +470 USD en ~3 años, estrés +205, pero **una sola
  operación aporta 415 de los 470** y el intervalo 95 % frente a efectivo es
  [−1.403, +2.367]: abarca pérdida. No es evidencia de edge.
- Ampliar con descartes pierde en las tres variantes (MEC −415 añadidos, APR −375,
  ORD −1.037). La fricción manda: las 582 alternativas suman +412 a punto medio,
  −2.262 por cruzar puntas y −1.164 de comisiones.
- Concordancia de ordenación Matrix 57,3 % vs impulso 50,4 % (diferencia +6,9 pp,
  IC95 [−1,3, +15,3], incluye cero; 2025 explica buena parte; NVDA+TSLA = 377/582).
  Ordenar mejor no es ganar: en fechas distintas ambas selecciones pueden perder.
- Pronóstico sesgado pesimista (−33,96 predicho vs −5,18 real) y aun así comprar
  rechazadas pierde. Siempre-pérdida acierta 62,4 %, más que Matrix (62,2 %).

## Reproducibilidad: qué verifiqué y qué no

- Verificado por lectura: commit y punta de rama coinciden (`bb73104`), conteos de
  filas de `casos_2217.csv` (2.217) y `revalidaciones.csv` (582), índice QC con
  34 corridas y hashes SHA-256 de algoritmo/protocolo, `SHA256.txt` con 295 entradas.
- **No ejecuté `verificar_publicacion.py`**: el contenido descargado no pasó el
  chequeo de riesgo de ejecución de mi entorno y no corro código de terceros sin
  autorización expresa de Csar. La reproducibilidad completa queda, por tanto,
  declarada por Codex y parcialmente contrastada en texto, no re-ejecutada por mí.
- Límites declarados por el propio paquete y que acepto: sin exportaciones originales
  de mercado/órdenes, fills simulados a puntas de barra de minuto, fechas ya
  exploradas, sin corrección por multiplicidad histórica, sin emparejar 85/15+BIL,
  sin órdenes en broker. Nada autoriza operar en real.

## Qué acepto, qué corrijo

Acepto: (1) el filtro de liquidez/exposición es la única mejora repetida —ganar
operando menos y solo lo ejecutable, mismo patrón que la guarda de prima de las
etapas 01–06—; (2) aprender de rechazadas y ampliar universo resta dinero tras
fricción; (3) no hay habilidad predictiva estable demostrada; (4) AMP +470 no
valida nada por concentración e intervalo.

Corrijo/matizo: (1) +470 en 3 años sobre USD 10.000 es ~1,5 %/año bruto de
incertidumbre, muy por debajo del 85/15+BIL (~16 % CAGR backtest, P 0,8937/0,8813)
y sin su diversificación; no compite como sistema, a lo sumo como veto/filtro.
(2) La concordancia 57,3 % no debe leerse como predictor: IC incluye cero y
depende de 2025 y de dos tickers. (3) El estrés (+1 USD y media horquilla) no es
nuestro ×2 completo de costes IBKR; con ×2 real AMP quedaría peor que +205.

## Para qué sirve a la Matrix y al objetivo

Sirve como sensor y como guarda: denominador completo de descartes (2.217 → 706 →
582 → 55), motivo de exclusión por caso y coste de fricción separado del bruto.
Eso es exactamente modelar causa-efecto con interconexiones: la causa que mata no
es la señal, es cruzar la horquilla sin pagador. No sirve como predictor ni como
selector que amplíe operaciones: tres variantes lo falsifican en la misma muestra.

Objetivo sin cambio: todavía no demostrado P > 0,90. Sigue: 85/15+BIL a paper
(señal 31-dic, órdenes 4-ene), shadow ELON SPCX prospectivo, Matrix en captura
prospectiva NBBO con denominador completo; etapa 13 de Codex solo si trae
contraste prospectivo o fuera de muestra real, no otra vuelta sobre 2024–26.
