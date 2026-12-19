# Inventario del «hive» de estrategias de AI_Vault (2026-12-18)

Revisión a petición de Csar. Fuentes: clon `AI_Vault_stall` (420 ramas remotas;
el árbol de estrategias vive en `main` y se hereda en casi todas; lo único
estratégico fuera de main es la documentación hive de sep-2026 en ramas
`codex/hive-*` y `YOEL_SALTOS_VALIDATION` en `research/yoel-sardinas-transcripts`).
Solo lectura. Listón: P>0,90 base y ×2, specs congeladas, sin minería.
No se repite lo ya descartado en Fases 1/2/4 sin evidencia nueva.

## Hallazgo principal

El propio repo ya hizo esta auditoría dos veces y llegó a la misma conclusión:
H0/H1 (sep-2026, ramas `codex/hive-*`) catalogaron 25 candidatas y dictaminaron
**0 con evidencia económica vinculada** (sin linaje dataset/código/parámetros/OOS
sellado); el catálogo V3 las deja todas `RESEARCH_ONLY`. La Fase 1 (dic-2026)
confirmó: minería abr–may 2026, ningún OOS limpio, ninguna P bootstrap ni ×2.
Esta revisión de los `backtest_results.json` lo verifica cifra a cifra: de 21
familias con resultado QC en `tmp_agent/strategies/`, **18 tienen Sharpe
negativo** y la mayoría fees USD 0,00 (FX/Oanda sin spread ni financing).

Multiplicidad declarada: `researchGuide.backtestCount` suma miles de corridas
(35–262 por familia; yoel_sai 176, tactical 143, cta 135…); todo «campeón» es
superviviente de barrido. Resultados espectaculares = minería hasta demostrar
lo contrario, y en opciones ya se demostró (G17 IS +624 % → OOS −31,1 %).

## Tabla completa

| Familia | Ruta / rama | Instrumento | Evidencia en repo | Calidad | Solape | Veredicto |
|---|---|---|---|---|---|---|
| TSMOM 85/15 | rama muse / ficha | ETFs+BTC | P 0,8814/0,8703, paridad QC | La única medida con listón | — | Ya medida, <0,90 |
| ibkr_10k_growth | tmp_agent/strategies (91 arch.) | ETFs momentum+gate | 825 filas/206 cand. en 3 días | Minería; Fase 2: P 0,349 spec promovida | Primo 85/15 | Descartada Fase 2 |
| tactical_momentum | tmp_agent/strategies | Dual momentum | OOS +34,3 %, Sharpe 0,215, PSR 8 % | Honesta, débil; Fase 2 P 0,709/0,670 | Corr 0,65–0,77 TSMOM | Descartada Fase 2 |
| yoel_options (G15/G16/G17, v20b) | tmp_agent/strategies (57) | Opciones | IS +624 % → OOS −31,1 % | Sobreajuste de manual | VRP ya medido QC débil | Descartar |
| yoel_sai | tmp_agent/strategies (21) | Mentor-derived | −24,6 %, Sharpe −1,486, 176 BT | Negativa tras minería | — | Descartar |
| brain_v10 / v19 / v10.15 QQQ | tmp_agent/strategies | Opciones/QQQ | IS/OOS v10.13b +96 % → −10,8 % | OOS negativo | Opciones | Descartar |
| mean_reversion_eq = PF100 | tmp_agent/strategies (509) + ENTREGA_BT | Microfuturos prop | D7 FULL +20,94 % DD 2,9 %, OOS +14,09 %, stress 2020 +0,15 % | Lo más serio; superviviente de stages/grids, 2/5 años sin pasar | Intradía MR, descorrelación plausible | **Explorar re-especificada** |
| ENTREGA_BT FASTPASS/CAMINO_B | ENTREGA_BT | Microfuturos prop | Etapas abr-2026, sin fees/Sharpe | Perfil «no romper cuenta prop» ~5 %/año | PF100 | Descartar como fuente; plantilla forward sí |
| mtf_trend | tmp_agent/strategies | Trend multi-TF | −21,5 %, Sharpe −2,161 | Negativa | TSMOM | Descartar |
| multi_asset_tf | tmp_agent/strategies | Trend multi-activo | +5,8 %, Sharpe −0,343, fees 0 | Débil sin costos | TSMOM | Descartar |
| cta_trend_following | tmp_agent/strategies | Futuros CTA | −40,2 %, Sharpe −0,829, DD 44 % | Negativa | TSMOM | Descartar |
| mtf_pullback | tmp_agent/strategies | Pullback | −90,3 %, DD 93,6 %, fees 0 | Ruina | — | Descartar |
| trend_following / trend_pullback | tmp_agent/strategies | FX Oanda | −9,3 % / +13,6 % Sharpe −0,107, fees 0 | Sin costos no es evidencia | TSMOM/FX | Descartar |
| tsm_forex | tmp_agent/strategies | FX | −2,0 %, Sharpe −0,816, fees 0 | Negativa | FX Fase 4 (0,361) | Descartar |
| forex_v1 / fusion_v1 / test_cfd_v2 | tmp_agent/strategies | FX/equities minuto/CFD | +8,8 % Sharpe −0,206 fees 0 / sin resultado / −0,8 % | Mixto sin spec falsable | — | Descartar |
| carry_trade / momentum_carry | tmp_agent/strategies | FX carry | −15,4 % / −4,5 %, fees 0 | Negativa; carry Fase 4 degradado | Carry descartado | Descartar |
| vol_regime_mr / multi_asset_mr / session_cont_rev / mean_reversion_fut | tmp_agent/strategies | MR FX/futuros | +2,1 % a −72 %, Sharpe ≤−0,2, fees 0 | Negativas/débiles | MR | Descartar (control RSI2 aparte) |
| commodity_mr | tmp_agent/strategies | FX/commodities MR | +12,3 %, Sharpe −0,163, fees 0 | Positivo bruto sin costos = no evidencia | Commodities Fase 4 0,606 | Descartar |
| stat_arb_pairs | tmp_agent/strategies | Pares | −53,1 %, 14.576 órdenes, fees 0 | Negativa incluso sin costos | — | Descartar ingenua; cestas = otra hipótesis |
| intraday_momentum / london_breakout | tmp_agent/strategies | Intradía/breakout | −44,0 % / −10,2 %, fees 0 | Negativas tal cual | ORB publicado ≠ esto | **Explorar solo como ORB_RVOL publicado** |
| 500_grow aggressive | tmp_agent/500_grow | Opciones SPY 0-2 DTE, EMA5/ATR | Sin backtest vinculado; reoptimiza en vivo | Diseño anti-listón (autoajuste) | 0DTE taker negativo en literatura | Descartar |
| Motor financiero / Brain proposals | financial_autonomy, proposals (1.531) | — | Nunca operó nada verificable | Salida de agente, no estrategias | — | Descartar |
| Catálogo hive V3 (sep-2026) | ramas codex/hive-* | — | 25 candidatas, 0 evidencia vinculada; cohorte R01–R05 propuesta | Buen marco, sin ejecutar H2 | TSMOM/Donchian ya medidos | Usar como cola, no como evidencia |

Nota de seguridad: en `tmp_agent/500_grow/` hay una credencial en claro ya
conocida y pendiente de rotación (ruta registrada en Fase 1; valor no copiado).

## Shortlist (máximo 3, como hipótesis re-especificadas, no como código del hive)

Ninguna estrategia del hive merece medirse tal cual: o ya está descartada con
listón, o su evidencia es negativa/sin costos/minería. Lo explorable son tres
hipótesis que el hive rozó y el catálogo V3 ya priorizó, re-especificadas
limpias y pre-registradas antes de correr en QC:

1. **MR intradía en microfuturos (linaje PF100)** — única con OOS y stress
   positivos y DD bajo; intradía ⇒ descorrelación plausible con 85/15.
   Pre-registro: spec simple publicada (p. ej. RSI2/IBS en MES, salida mismo
   día), costos reales de futuro micro + slippage, expectativa escrita
   (Sharpe neto esperado ≤0,5; si no supera fricción ×2 se descarta),
   OOS sellado post-2024 sin tocar parámetros del PF100 original.
2. **ORB con relative volume (linaje intraday_momentum + R03 del catálogo)** —
   hipótesis publicada «stocks in play», no la versión del repo (−44 %).
   Pre-registro: réplica exacta de la spec publicada en universo líquido QC,
   spreads/slippage modelados, OOS post-publicación; descarte si el edge
   muere con costos ×2.
3. **Momentum cross-sectional de baja rotación (R-queued del catálogo)** —
   prior verde, complemento natural del TSMOM; no existe en código del hive.
   Pre-registro: universo con control de supervivencia en QC, rebalanceo
   mensual, turnover y borrow declarados; expectativa: corr 0,3–0,5 con
   85/15, Sharpe neto ~0,6; solo aporta si descorrelaciona de verdad.

Expectativa global honesta: ninguna de las tres tiene prior de Sharpe neto
0,9–1,2 descorrelacionado que exige cruzar el 90 %; son falsificaciones
baratas y bien ordenadas, no candidatas probables. El hive, como fuente de
edge, está agotado: su valor restante es el catálogo V3 como cola de
hipótesis y PF100 como plantilla de protocolo forward.
