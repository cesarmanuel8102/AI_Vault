# Preregistro — paridad QuantConnect del 85/15 (antes de correr)

**Fecha:** 2026-12-18. **Autorización:** Csar, avance autónomo; paridad QC
como siguiente paso tras la medición de opciones.
**Objeto:** control cruzado de implementación y datos. QC valida mecánica,
no crea edge; el listón sigue P_éxito > 0,90 base y ×2, y esta corrida no
lo mueve ni lo sustituye: la cifra local honesta es 0,8814/0,8703
(nocional real overlay), por debajo del listón.

## Referencia local (serie exportada junto a este preregistro)

- `pesos_objetivo_mensuales_local.csv`: 135 señales de fin de mes
  (2015-09-30 → 2026-11-30), pesos combinados por ETF, BTC y cash.
  BTC largo en 99/135 meses; cash combinado medio 34,9 % (máx. 96,9 %);
  peso combinado máximo por ETF 0,0944 (= 0,85/9).
- `equity_diaria_local_overlay.csv`: equity diaria 2015-10-02 → 2026-12-15,
  nocional real overlay. Base: equity final USD 50.545, CAGR 15,60 %,
  Sharpe 1,316, DD máx. −15,65 %, vol 11,52 %. ×2: USD 47.060,
  CAGR 14,86 %, Sharpe 1,260, DD −16,94 %.

## Expectativa escrita antes de correr

La corrida QC (2015-10-01 → 2026-12-01, USD 10.000, diaria) debe mostrar:

1. **Pesos objetivo (logs REBAL):** coincidencia mes a mes con el CSV local
   salvo diferencias de redondeo de datos. En particular: BTC largo/flat
   idéntico en ≥ 95 % de los meses (solo meses con retorno 252d cercano a
   cero pueden voltear por fuente BTC distinta); pesos ETF dentro de
   ±0,01 del local en la gran mayoría de meses; escala de vol ≤ 1 siempre.
2. **Curva:** equity final en el entorno de USD 45.000–55.000 (la ventana
   QC termina 2026-12-01, dos semanas antes que la local, y los fills y
   comisiones difieren); CAGR 13–17 %; Sharpe 1,1–1,45; DD máximo entre
   −12 % y −20 %; vol 10–13 %.
3. **Órdenes:** del orden de 135 rebalanceos con hasta 10 órdenes cada uno;
   fees totales QC probablemente menores que el modelo local (sin los
   5 pb/lado de slippage asumidos).

## Diferencias esperables y legítimas (no son bug)

- Datos QC ajustados vs Yahoo adjclose: diferencias pequeñas de cierres,
  sobre todo en DBC/EEM/EFA y en fechas de dividendos.
- BTCUSD QC (exchange por defecto) vs BTC-USD Yahoo: nivel y cierres
  diarios distintos; puede voltear la señal en meses límite.
- Fills intradía del primer día hábil vs retorno cierre→cierre local.
- Comisiones QC por defecto vs modelo local (mín. USD 1 + 5 pb ETF;
  0,18 % mín. 1,75 + 5 pb cripto): la curva QC debería salir algo mejor
  por costos, no peor.
- Acciones enteras de ETF a USD 10.000: pesos efectivos desviados del
  objetivo, sobre todo con pesos combinados < 0,03.
- Ventana QC termina 2026-12-01; primer rebalanceo con señal 2015-09-30.

## Qué indicaría bug (parar y diagnosticar, no interpretar)

- Pesos REBAL sistemáticamente distintos del CSV (p. ej. suma regular
  > 1, escala > 1, BTC en meses claramente opuestos al local, o pesos
  ETF que nunca llegan a cero: reaparición de pesos «pegajosos»).
- Equity final fuera de USD 35.000–70.000, Sharpe < 0,8 o > 1,8, o DD
  peor que −30 %: algo no replica la spec.
- Cash negativo persistente, margen, liquidaciones o posiciones cortas.
- Rebalanceos ausentes o duplicados (conteo REBAL ≠ ~134).

## Qué no prueba esta corrida, salga como salga

Ni edge nuevo ni P > 0,90: es la misma spec sobre casi los mismos datos.
Si coincide, la implementación queda certificada por dos motores; si
diverge, encontramos un bug en uno de los dos. La validación sigue siendo
el protocolo paper pre-registrado y la evidencia en vivo.
