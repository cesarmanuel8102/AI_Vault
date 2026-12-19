# Tanda de familias 3 — resultado (2026-12-18, noche)

Pre-registro: `TANDA_FAMILIAS_3_PREREGISTRO.md` (hipótesis, expectativa y
criterio de descarte escritos antes de correr). Ventana común
2016-01-01 → 2026-12-01, capital USD 10.000, una corrida por familia en
QuantConnect (más el control sin screener declarado). Criterio común de
descarte: Sharpe neto < 0,6, o corr con el 85/15 > 0,4, o CAGR neto ×2
≤ 0 → descartada como tercera fuente, sin variantes ni retoques.

**Veredicto: las cuatro familias descartadas.** Ninguna alcanza el nivel
«positiva» (P ≥ 0,80 y Sharpe ≥ 0,8) ni el perfil de tercera fuente
(Sharpe neto ~0,9–1,2 descorrelacionado). Como todas caen por Sharpe
< 0,6, la correlación con el 85/15 y el ×2 no se calcularon: el
criterio ya decide sin ellos. El tablero no cambia: el 85/15 sigue
siendo la única estrategia positiva (P honesta 0,8814/0,8703) y
ninguna está validada al 90 %.

## Resultados por familia

### D — PUTSPREAD_IVR (venta de volatilidad solo con IV rank ≥ 0,50)

Proyecto QC 41248953. Primera corrida descartada por artefacto de
implementación (la limpieza de asignación disparaba dos veces y
duplicaba acciones; equity final −USD 17.029, imposible). Segunda
corrida con solo las dos correcciones de implementación autorizadas,
spec intacta (60 entradas, 227 SKIP_IV, igual que la primera):

- Retorno neto +9,12 % en ~11 años; **CAGR 0,80 %; Sharpe −0,273**;
  drawdown máx. 20,8 %; 132 trades cerrados; fees USD 236,25.
- Expectativa pre-registrada: CAGR 2–5 %, Sharpe 0,1–0,5. Peor.
- Condicionar por IV rank no rescata la venta de volatilidad; peor que
  vender siempre (tanda anterior: CAGR 1,98 %, Sharpe −0,063).
  **Descartada.**

### A — MR_INTRADIA_MES (RSI(2) intradía, microfuturo MES)

Proyecto QC 41250491. Datos MES desde 2019-05 (declarado en el
pre-registro); 1.678 trades cerrados, 3.354 órdenes:

- Retorno neto **−65,11 %; CAGR −9,19 %; Sharpe −0,468**; drawdown
  máx. 72,4 %; fees USD 1.912,35; equity final USD 3.489,53.
- Expectativa pre-registrada: CAGR −2 % a +6 %, Sharpe −0,2 a 0,5.
  Muy por debajo.
- Artefacto declarado: el cierre EOD a veces no aplanaba en rolls/
  festivos y la posición cruzaba la noche (qty −2 al día siguiente en
  los logs retenidos). No se re-corre corregido: con −65 % el
  artefacto no explica el veredicto, y re-correr sería buscar el
  resultado. **Descartada, la peor de la tanda.**

### C — MOMENTUM_XS_MENSUAL con screener y control sin screener

Comparación controlada pedida por Csar (2026-12-18): misma spec, solo
cambia el flag del screener mecánico punto-en-el-tiempo (dollar volume
≥ USD 50M, precio ≥ USD 10, vol 60d en [10 %, 60 %], cierre > SMA200 y
SMA50 > SMA200). Proyectos QC 41250602 (con) y 41250723 (sin):

- **Con screener:** retorno +155,87 %; **CAGR 8,98 %; Sharpe 0,419**;
  DD 18,2 %; 1.160 órdenes; fees USD 1.160. El screener dejó 11 meses
  extra sin operar (2019/2020/2022, elegibles < 20).
- **Sin screener:** retorno +198,24 %; **CAGR 10,52 %; Sharpe 0,453**;
  DD 22,0 %; 1.277 órdenes; fees USD 1.277.
- Expectativa pre-registrada: CAGR 6–12 %, Sharpe 0,4–0,8, corr
  0,4–0,6. Dentro de expectativa, y aun así insuficiente.
- **El screener no se ganó su sitio** por el criterio pre-registrado
  (mejorar Sharpe neto y CAGR ×2 sin empeorar DD > 3 pp): peor Sharpe
  y CAGR, solo mejor drawdown. Descartado sin retocar umbrales. La
  familia gana dinero pero con demasiado riesgo por unidad: Sharpe
  0,42–0,45 < 0,6, no llega ni a positiva. **Descartada como tercera
  fuente** (queda como beta conocida, no como fuente nueva).

### B — ORB_RVOL (opening range breakout con relative volume)

Proyecto QC 41250892. ~1.815 entradas, 3.630 órdenes:

- Retorno neto **−25,37 %; CAGR −2,64 %; Sharpe −0,855**; drawdown
  máx. 40,3 %; fees **USD 3.916,17** sobre USD 10.000.
- En bruto ganaba ~USD 1.379; las comisiones se lo llevaron todo y
  más. Expectativa pre-registrada: CAGR −6 % a +4 %, Sharpe −0,4 a
  0,3, «la fricción probablemente se lo come». Confirmado.
- **Descartada.** A USD 10.000 el intradía amplio muere por fricción,
  como ya mostró el filtro de diseño de la tanda 2.

## Qué sigue

El espacio de backtests de esta clase (familias publicadas/hive
re-especificadas, spec congelada, una medición) está cerrado con
números: tandas 2 y 3 enteras descartadas, opciones descartadas,
Fases 2/4 descartadas. El siguiente valor no está en otra familia del
mismo tipo, sino en:

1. Evidencia en vivo: protocolo paper del 85/15 (decisión de arranque
   de Csar) y brazo shadow Etapa A en curso (13/100 el 2026-12-18).
2. Asignación aprendida entre fuentes débiles existentes, medida con
   la misma disciplina, si se formula como hipótesis nueva.
3. Roll yield en futuros de materias primas: aparcada en el diseño de
   esta tanda (cadena de futuros en QC no verificada), no falsificada;
   necesitaría su propio pre-registro.

Nada de esta tanda se despliega ni se presenta como válido: el listón
sigue siendo P_éxito > 0,90 base y ×2, y ninguna familia medida lo
cumple.
