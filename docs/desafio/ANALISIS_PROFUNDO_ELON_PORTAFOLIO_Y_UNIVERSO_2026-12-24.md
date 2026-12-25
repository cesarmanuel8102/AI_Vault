# Análisis profundo — veredicto ELON portafolio y universo ORB10

Fecha: 2026-12-24. Csar no aceptó la afirmación «la generalización
muere» y pidió justificarla con análisis profundo, investigar todas
las acciones/ETF aptos para ORB10 y correr BT por cada cual. Este
documento revisa el artefacto con números primarios y pre-registra el
universo y la medición por símbolo. No se corrió QC en este análisis.

## 1. Qué midió realmente el portafolio QC 41608321

Reconstrucción desde el CSV completo de órdenes (2.531 filas) y el log
(truncado a 100 KB el 2026-10-09; órdenes completas):

- Órdenes de entrada colocadas a las 09:40 ET: 1.820 = 910
  símbolo-días × 2 lados. Estado: **1.016 Invalid (55,8 %)**, 410
  Canceled, 394 Filled.
- Por símbolo-día: **508 de 910 (55,8 %) tuvieron AMBAS órdenes
  Invalid**; 394 tuvieron un fill y el contrario cancelado; 8 sin
  ruptura. Es decir: en más de la mitad de los símbolo-días la señal
  nunca llegó a existir como orden válida.
- Símbolos válidos por día: 4 en 73 de 91 días, 5 en 11, 6 en 3,
  7 en 1, 10 en 3. El portafolio operó, en la práctica, un
  subconjunto de ~4 nombres por día elegido por el margen.
- Invalid por símbolo: AAPL 122, SPCX 114, TSLA 112, NVDA 102,
  META 100, AMZN 98, AVGO/MSFT 94, GOOGL 92, AMD 88 — parejo entre
  long y short (508/508): la exclusión ocurrió **antes** de conocer
  el lado de la ruptura, no es selección por señal.
- Mecanismo, visible en el log: LEAN reserva margen inicial del 50 %
  del nocional por **cada** orden stop. Con nocional ~USD 4.900 por
  orden (mediana de fills USD 4.898), cada símbolo reserva
  ~USD 4.900 de margen entre sus dos lados; con equity USD 10.000
  solo caben ~4 símbolos. El resto se rechaza al colocar, a las
  09:41, antes de cualquier ruptura. Qué símbolos entran depende del
  orden de proceso de barras y del margen libre tras fills tempranos,
  no de la calidad de la señal.
- Sizing: el tope de nocional 50 % ató antes que el riesgo 0,5 %;
  riesgo real ~USD 20–25/op contra coste analítico medio
  USD 4,75/op. La fricción base sola es ~19–24 % del riesgo real;
  en ×2, ~40 %. Con rango mediano ~1 % en mega-caps, el TP bruto
  típico es ~USD 29 sobre nocional ~USD 4.800.

## 2. Números de lo ejecutado y qué sostienen

326 operaciones cerradas (394 fills de entrada menos 68 reversiones
por límite), bruto −USD 146,23 reconciliado al céntimo:

- Esperanza neta −USD 5,24/op base, −USD 10,00/op ×2; ex-SPCX
  −6,39/−11,16. Acierto neto 36,2 % contra equilibrio 40 %.
- **Bruto ex-SPCX: −USD 1,26/op**, con IC95 % por bootstrap en
  bloques de día [−4,56, +1,93] y P(media bruta > 0) ≈ 0,21. La
  señal ejecutada no ganó ni en bruto, pero el intervalo incluye
  cero: no está demostrado que el bruto sea negativo, y sí que es
  insuficiente contra un coste de USD 4,75/op base y 9,51 ×2.
- Bootstrap de la esperanza neta ×2 ex-SPCX: IC95 %
  [−13,88, −7,45], P(>0) = 0,000 en la muestra ejecutada. En lo
  ejecutado, el neto ×2 negativo es robusto.
- Para que el total de 805 señales hubiera salido positivo en ×2,
  las 479 señales no ejecutadas tendrían que promediar
  **+USD 6,80/op neto ×2**, cuando lo ejecutado promedió −10,00 y
  el control SPCX aislado equivale a unos +1,90/op en portafolio.
  Es posible solo si la selección por margen fue fuertemente
  adversa, y no hay mecanismo conocido que la haga adversa: excluye
  antes de la ruptura, sin mirar dirección ni resultado.

## 3. Veredicto matizado — en qué tenía razón Csar

La afirmación «la generalización muere» era demasiado fuerte tal
como se enunció. Lo correcto, con la evidencia:

1. **Murió esta implementación en portafolio con USD 10.000**: 10
   nombres con OCO simultáneas y nocional 50 % no caben en el
   margen; la selección resultante es arbitraria y la fricción
   sobre riesgo real es desproporcionada. Eso no se reabre tal cual.
2. **No quedó probada la señal por símbolo fuera de SPCX**: el
   55,8 % de símbolo-días fue excluido antes de la señal y ningún
   símbolo tuvo su BT individual limpio como el control SPCX
   (79 operaciones, +0,160R base). Declarar muerta la
   generalización con una muestra seleccionada por margen
   sobrepasa la evidencia.
3. **La evidencia disponible sigue siendo negativa en neto**: en lo
   ejecutado el bruto ex-SPCX es ~cero y el coste manda. La carga
   de la prueba está en quien afirme que otro símbolo paga: por eso
   la medición por símbolo debe hacerse con criterio de muerte
   pre-escrito y corrección por multiplicidad (42 símbolos: alguno
   saldrá positivo por azar; positivo suelto no valida nada).

## 4. Universo apto ORB10 — criterios objetivos, sin elegir por resultado

Criterios de aptitud declarados antes de medir, por mecánica de la
estrategia (rango de 10 min con recorrido, ruptura ejecutable,
salida sin mover el precio):

- Liquidez intradía extrema: volumen en dólares diario muy alto y
  spread típico ≤ ~2 pb, para que 5 pb/lado sea coste honesto.
- Volatilidad de apertura suficiente: beta alta o rango típico de
  10 min ≥ ~0,8 % del precio; con rango menor, TP 0,60×rango no
  paga la fricción (lección del portafolio).
- Precio ≥ USD 20, para que 1 tick sea despreciable frente al rango.
- Shorts normalmente disponibles en nombres grandes (préstamo a
  verificar antes de cualquier paper; no cobrado en BT, declarado).
- Sin ETFs apalancados/inversos en la lista principal (decay y
  mecánica distinta); ETFs líquidos sin apalancar sí.

Lista cerrada pre-registrada, 42 símbolos:

- **Acciones (33):** SPCX (referencia), NVDA, TSLA, AMD, META,
  AMZN, AAPL, MSFT, GOOGL, AVGO, PLTR, COIN, MSTR, ARM, MU, SMCI,
  NFLX, ORCL, CRM, UBER, SHOP, HOOD, APP, CRWD, PANW, LLY, JPM,
  BAC, XOM, CVX, UNH, COST, HD.
- **ETF (9):** QQQ, IWM, SPY, SMH, XLK, XLF, XLE, DIA, GLD.

Sesgo declarado: lista elegida el 2026-12-24 por liquidez/volatilidad
conocidas hoy, no point-in-time; ventana de acercamiento 2026, no
validación. Ningún símbolo entró o salió por su resultado ORB10,
que no se conoce para ninguno salvo SPCX y el subconjunto sesgado
del portafolio.

## 5. Medición por símbolo pre-registrada

- Código: `elon_orb10_por_simbolo_qc.py` (goal, hidden_files/qc_lab),
  parámetro de proyecto `simbolo`, una corrida por símbolo, spec
  ELON congelada idéntica al control, ventana 2026-08-17 a
  2026-12-23, capital de medición USD 100.000 exposición ~100 %
  como el control: mide la señal sin artefacto de margen. Conteo
  inherente: días con rango, sin ruptura y trades por lado.
- Reporte por símbolo: n, acierto, esperanza % y R en bruto, base
  5 pb y ×2 10 pb, compuesto, peor/mejor, DD, rango mediano.
- **Multiplicidad:** 42 símbolos × 2 lados; se reportan todos, sin
  esconder perdedores. Un símbolo solo «promete» si esperanza ×2
  > 0 **y** sobrevive lectura conjunta (fracción de símbolos
  positivos compatible con azar se declara). Prometer no es operar:
  siguiente paso sería shadow prospectivo, nunca paper directo.
- **Muerte:** si ningún símbolo ex-SPCX tiene esperanza ×2 > 0, o
  los positivos son los esperables por azar con esperanza conjunta
  ≤0, la generalización muere entonces sí, con medición limpia.
- Cuando los BT por símbolo estén y la Matrix n≥250 esté lista, se
  para todo para validar la Matrix, según orden de Csar.
