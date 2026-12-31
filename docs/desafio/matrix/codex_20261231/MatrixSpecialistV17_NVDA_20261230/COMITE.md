# Comité adversarial previo V17

**B · Anatomía de la prima.** En +29/+44 descomponer por pata el cambio desde t del bid liquidable mediante revaloración secuencial a punto medio. Orden fijo:

1. Cambiar tiempo restante manteniendo spot e IV iniciales.
2. Actualizar spot manteniendo IV inicial.
3. Actualizar IV implícita contemporánea.
4. Restar variación de semihorquilla.

Sumar patas, normalizar cada componente por prima media inicial y exigir reconciliación con el cambio observado. Misma estructura y vencimiento. Sin IV válida, conservar decisión V16.

Logística ridge trimestral λ=0,1 por horizonte. Objetivo, bid conjunto siguiente superior al bid +60. Confirmar primera alerta únicamente con probabilidad >0,50. Sin confirmación, mantener +60.

**Objeción a C.** Las 23 mejoras y 20 deterioros son una selección condicionada. Entrenar sobre ellas amplificaría ruido. Exigir cobertura amplia, evaluación separada de alertas, Brier incremental y neto estresado resistente sin mejor jornada.

**C · Recuperación frente a agotamiento.** Las 43 salidas anticipadas de V16 aportaron 686 USD en 23 aciertos y sacrificaron 1.473 en 20 errores. A +30 perdió 766 USD; a +45, 21 USD en apenas tres casos.

**Regla.** En +29/+44 calcular dos variables sobre los últimos 15 minutos de bid liquidable conjunto: distancia al máximo y recuperación desde el mínimo, ambas divididas por la prima inicial. Logística ridge λ=0,1 por horizonte, ocho trimestres anteriores, mínimo 100 ventanas y 20 por clase. Confirmar primera alerta únicamente si probabilidad de mejorar frente a +60 supera 0,5. Sin cobertura, mantener +60.

**Objeción a D.** Fragmentar por régimen reduce evidencia efectiva, especialmente a +45.

**Falsación.** Exigir mejora estresada, menor sacrificio monetario y transferencia a ventanas no admitidas. Comparar ambas compras sin duplicar etiquetas de venta.

**A · Régimen de mercado.** En +29 y +44, calcular exclusivamente con quince retornos logarítmicos de minuto ya cerrados:

1. Impulso común: promedio de retornos acumulados de SPY y QQQ.
2. Fortaleza sectorial: retorno acumulado de SMH menos QQQ.
3. Turbulencia: raíz de la suma de cuadrados de retornos de QQQ.

Orientar los dos primeros por dirección de la opción; para strangle, por desplazamiento de NVDA desde t. Estandarizar con entrenamiento trimestral anterior. Confirmar primera alerta únicamente si la logística estima probabilidad >0,50 de mejorar el bid frente a +60. Sin cobertura, conservar V16.

**Objeción a D.** Fragmentar 43 alertas en regímenes multiplica la inestabilidad. Exigir comparación contra coeficientes comunes.

**Falsación.** Medir Brier, acierto equilibrado y neto incremental estresado en alertas y ventanas amplias separadamente, verificando transferencia temporal y dependencia de ganancias extremas.

**D — Importancia dinámica mediante interacciones regularizadas.** Definir un único régimen de volatilidad alta cuando la desviación de los últimos 15 retornos minutales de NVDA supera la mediana histórica del mismo horario y horizonte, calculada trimestralmente con ocho trimestres anteriores.

Añadir al clasificador común interacciones entre régimen y variables estandarizadas disponibles en cada combinación. Mantener penalización ridge 0,1 para efectos principales y duplicarla para interacciones. Exigir 100 ejemplos por régimen y horizonte. Sin cobertura, conservar clasificador común.

Confirmar la primera alerta únicamente si la probabilidad de mejorar frente a +60 supera 0,50. Sin confirmación, mantener +60 definitivamente.

**Objeción a C.** Los 23 aciertos y 20 errores son casos seleccionados retrospectivamente. Aprender exclusivamente de ellos induciría sobreajuste.

**Falsación.** Exigir mejora marginal de Brier y neto estresado, estabilidad entre periodos y resistencia al mejor día. Medir separadamente alertas y ventanas amplias.

**Fallo vinculante V17.** Prioridad confirmatoria BC, congelada antes de medir. Dieciséis configuraciones, núcleo común incluido. ABCD secundario. Mantener compras V16 y control de compra original, sin duplicar etiquetas.

- **A.** Tres variables de mercado propuestas, orientación contemporánea.
- **B.** Descomposición secuencial tiempo, spot, IV y semihorquilla. Normalizar por prima inicial y exigir reconciliación.
- **C.** Distancia al máximo y recuperación desde mínimo del bid conjunto durante quince minutos.
- **D.** Régimen único según mediana histórica propuesta. Interactuar con intercepto, prima relativa inicial, retorno acumulado del bid, estructura, horario, vencimiento y factores activos. Penalización 0,2, mínimo cien ejemplos por régimen.

Logística trimestral por horizonte, λ=0,1, ocho trimestres anteriores, mínimo cien ventanas y veinte ejemplos por clase. Entrenar todas las elegibles. Primera alerta V16 confirmada exclusivamente con p>0,50. Sin cobertura o confirmación, +60 definitivo.

**Falsación:** BC debe superar núcleo, V16 y +60 en neto estresado ajustado, mejorar Brier y acierto equilibrado, resistir exclusión del mejor día y transferirse temporalmente sin agravar riesgo.
