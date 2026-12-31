# Comité adversarial previo V19

**H1 · Continuación condicionada.** En +59 exigir beneficio liquidable positivo tras ambas comisiones. Predecir mediante ridge trimestral λ=0,1 el diferencial de bid frente a +60, normalizado por prima inicial, para +75/+90/+120. Variables: beneficio relativo actual, pendiente de los últimos quince minutos y retroceso desde máximo observado. Ocho trimestres anteriores, mínimo 100 ejemplos ejecutables por horizonte. Elegir mayor incremento positivo, desempate más corto. Sin cobertura, +60.

Excluir horizontes posteriores al cierre o siguiente señal. Liquidar antes de abrir otra posición. Si falta bid, bloquear nueva entrada y contabilizar oportunidad perdida.

**Objeción a H4.** Identificar retrospectivamente agotamiento antes del máximo introduce selección favorable.

**Falsación.** Comparar contra +60 y extensiones incondicionales, ambas compras. Exigir mejora estresada ajustada, resistente sin mejor jornada ni mayor drawdown.

**H3 · Transferencia multisímbolo.** V18 permitió compras AMD en 1.967 de 2.651 ventanas. La cobertura es selectiva.

Entrenar ridge trimestral λ=0,1 por horizonte, ocho trimestres anteriores, mínimo 100 ejemplos válidos por activo. NVDA, AMD y AVGO con cadenas independientes, misma estructura, vencimiento y reloj. Estandarizar por activo, ponderar cada símbolo por igual. Incluir únicamente ganadoras liquidables en +59. Objetivo diferencial de bid frente a +60 dividido por prima inicial. Sin cobertura suficiente, conservar modelo NVDA.

**Objeción a H1.** +120 coincide con la siguiente señal. Una salida retrasada debe bloquear cualquier nueva compra mientras exista inventario.

**Falsación.** Comparar contra NVDA sola y transferencia exclusivamente externa, misma cobertura, MAE y neto estresado. Remuestrear meses conjuntamente. Correlación sectorial no demuestra causalidad.

**H2 · Persistencia económica.** En +59, únicamente con beneficio liquidable positivo, añadir cuatro variables normalizadas por prima inicial: delta por desplazamiento del subyacente durante quince minutos, media gamma por desplazamiento cuadrático, vega por cambio de IV y theta proyectada hasta cada horizonte. Sumar por patas, respetando unidades. IV contemporánea del contrato original.

Entrenar ridge trimestral por horizonte con ocho trimestres previos, objetivo diferencial de bid frente a +60 sobre prima inicial. Elegir máximo positivo admisible; empate favorece plazo menor. Sin cobertura, +60.

**Objeción a H1.** Una ganadora puede continuar direccionalmente y perder por contracción de IV. Bloquear solapamientos.

**Falsación.** Exigir mejora marginal estresada, menor error económico, resistencia sin mejor día y transferencia temporal.

**H4 — Agotamiento observable.** En +59 calcular tres variables: retroceso del bid conjunto desde su máximo observado entre +1 y +59, dividido por prima inicial; minutos desde ese máximo; diferencia entre retornos logarítmicos orientados del subyacente en +54→59 y +49→54. Para strangles, orientar según desplazamiento desde t.

Añadirlas al ridge trimestral por horizonte, entrenado exclusivamente con ocho trimestres anteriores. Extender ganadoras únicamente si el mayor diferencial previsto es positivo. Sin trayectoria completa, mantener +60.

**Objeción a H1.** +120 coincide con la siguiente señal. Si falta bid ejecutable, bloquear la nueva entrada hasta liquidar, sin imputación.

**Falsación.** Exigir mejora marginal estresada frente al modelo sin H4 y +60 fijo, sin mejor día, mayor drawdown ni deterioro temporal. Registrar ganancias devueltas.

**Fallo vinculante V19.** Apruebo 16 subconjuntos. Principal H1+H3, compras +1 y +6 independientes. Núcleo común V17. Entrenar exclusivamente ganadoras liquidables en +59, incluidas ventanas descartadas ejecutables. Ridge trimestral λ=0,1, ocho trimestres anteriores, mínimo 100 ejemplos por activo y horizonte.

H1 conserva beneficio relativo, pendiente y retroceso. H4 incorpora únicamente minutos desde el último máximo y desaceleración orientada. H2 según propuesta. H3 añade AMD y AVGO individualmente elegibles, ponderación equitativa. Control exclusivamente externo.

Elegir máximo diferencial positivo entre +75/+90/+120 compatibles, desempate temprano. Sin cobertura, +60. Admitir +120 si cabe antes del cierre. Inventario pendiente bloquea toda compra concurrente.

**Falsación.** Comparar contra +60 y extensión incondicional de ganadoras a cada plazo. Exigir menor error cuadrático, mejora estresada ajustada al 95 % por bloques mensuales, resistencia sin mejor jornada y drawdown no agravado.

**Objeción decisiva.** Maximizar tres pronósticos ruidosos introduce optimismo de selección. Registrar ganancias devueltas y oportunidades bloqueadas.
