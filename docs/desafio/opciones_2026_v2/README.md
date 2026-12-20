# Opciones 2026 v2 — paquete F1/F2/F3 (Parte 1)

Evidencia reproducible de las 6 corridas QuantConnect del 2026-12-20:
F1/F2/F3 originales (defectuosas) y v2 (corrección solo de ejecución).
Sin push ni cambios en `main` por esta entrega; sin credenciales ni datos
de cuenta en el paquete.

## Reconstruir desde clon limpio

```bash
git clone <repo> && cd docs/desafio/opciones_2026_v2
python3 reconstruir.py          # solo stdlib, sin red ni QuantConnect
python3 -m unittest test_reconstruir.py -v
```

`reconstruir.py` lee `exportaciones/` + `registro_corridas.json` y escribe
`resultados/` (tabla resumen, operaciones, atribución teórico→v2,
reconciliación). `exportar_logs.py <dir_logs>` regenera `exportaciones/`
desde los logs QC descargados (procedencia; no hace falta en el clon).

## Definiciones confirmadas contra el código

Entre variantes solo cambian `VARIANT`, `TICKER` y `BB_CONTEXTO`
(verificado por diff de los 3 archivos de cada versión):

| Variante | Subyacente | BB_CONTEXTO | Significado |
|---|---|---|---|
| F1 | SPY | `False` | SPY vertical débito **sin** filtro Bollinger (BB solo se registra en el log) |
| F2 | IWM | `False` | IWM vertical débito **sin** filtro Bollinger (BB solo registrado) |
| F3 | SPY | `True` | SPY vertical débito **con** Bollinger contexto: exige ancho BB(20) > mediana de 60 sesiones; sin ruptura |

## Configuración común (código exacto en `codigo/`, hashes en `codigo/SHA256SUMS`)

- **Período**: warmup/semilla desde 2025-06-01 (320 sesiones diarias);
  medición 2026-01-01 → **2026-12-18** (`TRADE_END`, `set_end_date`);
  `FIN_DINERO` se emite 2026-12-19 00:00. Corte de datos: la ventana
  2026 medida llega al 18-dic; las corridas se ejecutaron el 2026-12-20.
  Es decir: "2026" aquí es 2026-01-01→2026-12-18, no el año completo.
- **Capital**: USD 10.000 (`set_cash(10000)`), una posición a la vez,
  sin lockout de episodio.
- **Señal** (diaria 10:30 ET, idéntica original/v2): score de 5
  componentes (MA20/40, MA100/200, ruptura piso/techo 20, volumen+ATR,
  RSI) con |score| ≥ 2 y puerta alta volatilidad ATR14 ≥ p70 de 120;
  F3 añade el contexto BB de arriba.
- **Instrumento**: vertical a débito, vencimiento 7–15 días (objetivo 14),
  pata larga delta ≈0,50, corta delta ≈0,25 (calls si score>0, puts si <0);
  débito = ask larga − bid corta, >0 y <80 % del ancho; spread por pata
  ≤ USD 0,30. Filtro de cadena QC: strikes ±30, vencimientos 5–17 días.
- **Gestión** (idéntica): valor ejecutable bid larga − ask corta cada
  minuto; TP +50 % vende la mitad, luego trailing −20 % desde máximo o
  salida +100 %; stop −50 % antes del TP; salida temporal vto−2 15:30;
  cierre forzado fin de medición 2026-12-18 15:30.
- **Sizing — diferencia clave**:
  - Original: presupuesto **fijo** USD 1.500; `pares = 1500 // (débito·200)`,
    contratos por pata `n = 2·pares` (mínimo 2 spreads). No se reduce
    aunque el equity caiga.
  - v2: `FRACCION_EQUITY = 0,15` del **equity corriente**;
    `pares = int(0,15·equity // (débito·200))`, veto si no cabe 1 par.
- **Órdenes/fills — diferencia clave**:
  - Original: dos `market_order` separadas por pata en entrada y salida,
    estado `pos` sin verificar fills, limpieza de asignaciones solo si no
    hay nada abierto. Defecto: al salir, vender la larga dejando la corta
    exige margen de corta desnuda → rechazo INVALID de esa pata, la
    recompra de la corta sí llena → larga residual sin gestionar,
    asignaciones y margin calls. Por eso el equity original (−89,6 % /
    −91,7 % / −62,3 %) es artefacto de implementación, no la estrategia.
  - v2: orden **combo** (`Leg.create` + `combo_market_order`, quantity
    negativa al cerrar), estado reconciliado contra portfolio, limpieza
    incondicional de residuales/asignaciones, veto de entrada si quedan
    residuales. Señal/filtros/gestión sin cambios (diff en el historial
    de la corrección; `tp_hecho` solo tras fill verificado).
- **Comisiones**: modelo por defecto QC (sin fee model propio en código);
  en los fills del log: USD 0,65/contrato típico (1,30 por 2, 2,60 por 4,
  mínimo 1,00 por orden pequeña) y USD 0,005/acción aprox. en subyacente.
  Se restan **una vez**: el spread ya va en los precios ejecutables
  (ask/bid), no se descuenta slippage adicional.
- **Datos**: cadenas de opciones reales QC, resolución minuto, subyacente
  en modo raw. Ver `exportaciones/FALTANTES_Y_LICENCIA.md`.

## Registro de corridas

`registro_corridas.json` / `.csv`: proyecto QC, backtest, enlace de
proyecto (`https://www.quantconnect.com/project/<id>`, requiere sesión
de la cuenta propietaria), fecha 2026-12-20, estado completado,
retorno/equity/ops/fees/DD de QC y P&L teórico de las originales
(F1 −1.059, F2 −2.488, F3 +572 USD, redondeados).

## Resultados y reconciliación

Ver `resultados/tabla_resumen.md`. Resumen: 4 de 6 corridas reconcilian
al centavo desde los fills; F3-original difiere USD 0,01 (fees QC 67,13
vs 67,12 en fills); F1-original difiere USD 964,00 por 1 contrato largo
residual sin fill de cierre en el log, valorado a MTM por QC
(9,64×100) pese a `residuales=[]` en `FIN_DINERO`. Fees F1-original:
QC 98,95 vs 97,95 en fills (+1,00 sin explicación en el log). Todo
visible en la tabla, nada forzado.

F3: 10 ops en el original, 9 con cierre no externo en el teórico
(1 externa el 2026-11-20 con TP parcial +319 registrado y resto sin
registrar: el +639 teórico incluye ese parcial), 9 ops en v2.

## Contenido

- `codigo/original/`, `codigo/v2/` — código exacto corrido + `SHA256SUMS`.
- `registro_corridas.json/.csv`
- `exportaciones/` — eventos, señales, órdenes/eventos, fills por pata,
  operaciones, posiciones, equity diaria (CSV + JSON), con
  `operacion_id` en cada fila; `FALTANTES_Y_LICENCIA.md`.
- `exportar_logs.py`, `reconstruir.py`, `test_reconstruir.py`
- `resultados/` — salida de `reconstruir.py`.
