# Comité previo de V18

**H1 · Recuperación conjunta.** En +29 y +44 dividir la trayectoria desde t en tres tramos consecutivos mediante cortes enteros. Para cada tramo calcular cambio del bid conjunto dividido por prima media inicial y retorno orientado de NVDA, positivo para call, negativo para put y cambio del desplazamiento absoluto desde t para strangle. Seis variables. Exigir trayectoria completa sin relleno.

Logística ridge trimestral λ=0,1 por horizonte, ocho trimestres previos, mínimo 100 ejemplos y 20 por clase. Vender al minuto siguiente si P(mejorar frente a +60)>0,50. Primera decisión irrevocable.

**Objeción a H3.** Los tamaños publicados no identifican agresores ni cancelaciones. El desequilibrio puede reflejar liquidez transitoria.

**Falsación.** Comparar contra núcleo y cierre fijo, ambas compras. Exigir mejora ajustada de Brier y neto estresado. QC viable con cotizaciones existentes.

**H2 · Asimetría monetaria.** V17 confirmó 23 ventas favorables por 686 USD y 20 perjudiciales por 1.473. Predecir frecuencia resulta insuficiente.

En +29/+44 definir etiqueta histórica \(d=(bid_{s+1}-bid_{60})/mid_t\). Ajustar dos ridge estandarizadas λ=0,1 sobre \(max(d,0)\) y \(max(-d,0)\), incluyendo ceros. Núcleo V17, ocho trimestres anteriores, mínimo 100 ventanas y 20 casos por signo. Aplicar piso cero. Vender si beneficio previsto supera sacrificio previsto. Primera decisión de venta irrevocable. Sin cobertura, mantener.

**Objeción a H3.** Tamaños publicados representan liquidez visible, no agresión ejecutada. El volumen agregado tampoco identifica comprador iniciador.

**Falsación.** Comparar con logística común y ridge directa, MAE monetario, ganancias sacrificadas y neto estresado ajustado, ambas compras y periodos. Viable en QC mediante cotizaciones existentes, sin nuevas cadenas.

**H3 · Presión observable.** En +29 y +44 añadir al clasificador común dos variables sobre los últimos cinco minutos completos:

1. Desequilibrio medio de tamaños de cada opción: (bidSize−askSize)/(bidSize+askSize), promediando patas.
2. Volumen firmado de NVDA: suma de volumen multiplicado por signo del cambio de cierre, dividida por volumen total. Orientar por call, put o desplazamiento desde origen para strangle.

Sin cobertura, conservar modelo común. Entrenar trimestralmente con ocho trimestres anteriores.

**Viabilidad QC.** V17.py:100,183 ya recoge tamaños y volumen. Conservar instantáneas históricas. Los tamaños publicados son indicios imperfectos, sin identificar agresor ni profundidad real.

**Objeción a H4.** AMD comparte exposición sectorial y puede introducir dependencia.

**Falsación.** Exigir mejora emparejada de Brier, acierto equilibrado y neto estresado, resistente al mejor día y replicada temporalmente.

**H4 — Transferencia AMD→NVDA.** Entrenar dos modelos por horizonte: NVDA exclusivamente y conjunto NVDA/AMD con peso total 50:50 por activo. Mantener arquitectura, regularización y ocho trimestres anteriores. Normalizar variables por activo con estadísticas históricas. Misma estructura, moneyness, horarios, liquidez y etiquetas relativas a prima. Exigir 100 ventanas válidas por activo y horizonte. Sin cobertura, conservar modelo NVDA.

**Viabilidad QC.** AMD ya pertenece al panel de acciones. Añadir suscripciones independientes únicamente a contratos necesarios, verificar cobertura histórica y mantener AMD fuera de la cartera económica.

**Objeción a H3.** Los tamaños publicados no identifican intención ni flujo agresor. Su persistencia puede reflejar liquidez compartida.

**Falsación.** Comparar ocho pares marginales sobre idénticas ventanas NVDA. Exigir mejora predictiva y económica estresada, estabilidad temporal y resistencia sin mejor día. Transferencia inversa como diagnóstico.

**Fallo vinculante V18.** Apruebo los 16 subconjuntos. Principal H1+H2, con compras +1 y +6 separadas. Núcleo V17, sin condicionar a alertas anteriores. Primera venta irrevocable. Sin activación en +29, reevaluar +44. Después, +60.

H1 añade seis variables. H2 sustituye logística por dos regresiones, incorporando las variables activas. Exijo control ridge directa idéntico. Antes del truncamiento, ambas formulaciones son algebraicamente equivalentes.

H3 sin cobertura se abstiene en ese horizonte. H4 exige 100 ventanas y 20 casos por signo y activo, ponderación 50:50, mismo DTE y posición relativa de strike. Insuficiencia conserva NVDA. Evaluar transferencia inversa independientemente.

**Falsación.** Clasificación mediante Brier, regresión mediante error cuadrático de la diferencia normalizada. Comparar cada familia contra su núcleo correspondiente. Exigir mejora predictiva y económica estresada frente al núcleo y +60, ajuste simultáneo mensual al 95 %, resistencia sin mejor día y drawdown no agravado.

AMD comparte régimen sectorial. Su incorporación no acredita generalización independiente.
