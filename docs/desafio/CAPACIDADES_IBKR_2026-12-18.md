# Capacidades IBKR paper verificadas en solo lectura (2026-12-18)

Cuenta [cuenta paper redactada], INDIVIDUAL con margen (buying power 4× NetLiquidation),
NetLiquidation USD 255.490,70, sin posiciones ni órdenes. Sondas:
probe_2026-12-18.json y probe2_2026-12-18.json.

Datos de mercado:
- Acciones/ETF EE. UU. (SPY): TIEMPO REAL suscrito (marketDataType 1,
  bid/ask/last en vivo tras el cierre).
- Futuros ES/MES/CL/GC e índice VIX: NO suscritos en vivo; datos
  retrasados disponibles (marketDataType 3, error 10167).
- Opciones SPY: cadena accesible por contract details; snapshot de datos
  no verificado (contrato ambiguo, falta tradingClass/multiplier).
- Cripto BTC/ETH (Paxos) y FX EURUSD: contratos existen; snapshot falló
  por versión antigua de ibapi en PyPI (error 10285, fractional size),
  no por permisos. No verificado.

Instrumentos con contrato resoluble: acciones/ETF, opciones, futuros
(ES, MES, CL, GC), cripto Paxos, forex IDEALPRO, índices.

Nivel de opciones: no visible por API en solo lectura. Si es nivel 4,
permite todas las estrategias de opciones incluidas desnudas (naked
calls/puts), spreads, straddles/strangles y ratios. Confirmar en
Account Management → Trading Permissions.
