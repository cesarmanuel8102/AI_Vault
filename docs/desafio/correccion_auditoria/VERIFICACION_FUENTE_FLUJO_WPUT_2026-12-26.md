# Verificación de fuente de flujo/rotación WPUT — 2026-12-26

Pregunta: ¿existe una fuente verificable y accesible hoy de flujo agresor o
de rotación real atribuible a WPUT, suficiente para correr el conteo ciego
2026 sin inventar el flujo?

## Veredicto

**No verificable con las fuentes accesibles hoy. No se mide dinero, no se
corre el conteo como si el flujo existiera y no se sustituye el flujo por
volumen genérico.** Queda prerregistro ciego + código QC de conteo listo
para cuando exista fuente (ver PREREGISTRO_CIEGO_WPUT_2026-12-26.md).

La razón central no es un detalle de datos: **WPUT no es un ETF. Es un
índice hipotético de Cboe.** Un índice hipotético no tiene holdings, no
opera y no genera flujo. El flujo solo existiría si hay replicadores
reales (fondos, swaps, mandatos) de tamaño material vendiendo esa put cada
viernes, y eso es exactamente lo que ninguna fuente accesible demuestra.

## Qué sí está verificado (calendario y regla, no flujo)

Metodología oficial Cboe PutWrite Indices v3.0, revisada 2026-11-13
(https://cdn-api.cboe.com/api/global/us_indices/governance/Cboe_PutWrite_Indices_Methodology.pdf):

- WPUT = Cboe S&P 500 One-Week PutWrite Index: estrategia **hipotética**
  que escribe una put ATM de SPX a una semana y colateraliza con T-bills.
- Roll cada viernes (si es feriado, día hábil anterior).
- Strike: primera put SPX disponible en o por debajo del SOQ del SPX
  (settlement AM) o por debajo del último valor antes de las 16:00 ET
  (settlement PM).
- Prima nocional: primer bid tras las 09:30 ET (AM) o último bid antes de
  las 16:00 ET (PM). Es una convención de cálculo del índice, no una
  operación: no hay contraparte, tamaño ni agresor.
- El propio documento declara que los índices no son productos
  invertibles directamente.

Esto verifica **cuándo y qué strike** vendería un replicador fiel. No
verifica **que alguien lo venda, cuánto, ni a qué precio agresor**.

## Fuentes revisadas y por qué no sirven como flujo WPUT

| Fuente | Qué da | Por qué no verifica flujo WPUT |
|---|---|---|
| Metodología Cboe WPUT | Regla, calendario, strike, convención de prima | Índice hipotético: sin holdings, sin operaciones, sin AUM replicador |
| Web pública (búsqueda 2026-12-26) | Ningún ETF con ticker WPUT ni holdings WPUT | No hay vehículo cotizado que replique WPUT 1:1 con holdings públicos |
| NBOS (Neuberger Option Strategy ETF) | ETF activo de venta de puts SPX; benchmark 50 % PUT + 50 % WPUT | Activo y discrecional, benchmark mezclado: sus holdings/flujo no son la rotación WPUT ni se le pueden atribuir |
| PUTW/WTPI (WisdomTree) | Put-write sobre índice Volos target prima 2,5 %, dos vencimientos separados 2 semanas, SPX/SPY | Otra regla (no ATM semanal WPUT), otro calendario: flujo de otra estrategia |
| QuantConnect, opciones SPY | Trades/quotes OPRA consolidados en barras de minuto, OI diario, griegas/IV de cadena | Sin flag de agresor, sin identidad de participante, barra de minuto pierde el lado del tick; además SPY ≠ SPX (el roll WPUT es SPX). Volumen ≠ venta agresora ≠ flujo WPUT |
| Proveedores tick de flujo (p. ej. QuantData, de pago) | Prints con bid/ask y lado inferido, histórico | No contratado ni autorizado por Csar; y aun así el lado es inferencia por quote-rule, sin identidad: demostraría desequilibrio vendedor en el strike, no que el vendedor sea un replicador WPUT |
| IBKR en vivo (cadena SPY accesible según revisión previa) | NBBO en vivo prospectivo | Sin histórico 2026; sería captura prospectiva nueva, decisión de Csar, no conteo 2026 |

## Qué contaría como fuente verificable (puerta de activación)

Cualquiera de estas dos, documentada antes de mirar dinero:

1. **Replicador identificado**: fondo/mandato/swap que replique WPUT con
   AUM y holdings u operaciones públicas que permitan estimar contratos
   vendidos por roll y compararlos con volumen/OI del strike objetivo.
2. **Tick OPRA con NBBO y condiciones de trade** (proveedor de pago o
   captura prospectiva propia) que permita clasificar agresor vendedor
   con regla pre-declarada, excluir órdenes complejas/spread, y comparar
   ventana de roll contra control (jueves, misma hora, mismo tenor).

Sin una de las dos, el pagador de la hipótesis («vendedor mecánico forzado
que acepta descuento») es una conjetura sin tamaño: no se mide.

## Consecuencia

- Hipótesis **aparcada, no falsificada y no validada**: el mecanismo
  depende de un flujo cuya existencia y tamaño no están demostrados.
- Nada a paper, nada de dinero, ningún conteo presentado como evidencia
  de flujo.
- Si aparece fuente: se corre primero el conteo ciego prerregistrado
  (ejecutables ≥12 en 2026, guarda de spread) y la prueba de materialidad
  del flujo; solo si ambas pasan se discute medir dinero.
