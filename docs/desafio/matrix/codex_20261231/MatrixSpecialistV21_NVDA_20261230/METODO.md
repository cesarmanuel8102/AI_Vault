# Guía de lectura · NVDA Specialist V21

## Qué aprende y qué observa

La unidad de observación es una ventana de NVDA. Las carteras se limitan a señales de V13-A reconstruidas por el selector de V16 que empleó V20. Para estimar las relaciones se conservan también propuestas amplias descartadas por ese selector que sí tuvieron compra admisible en al menos una de las dos modalidades. El propio filtro de precio y liquidez condiciona la muestra. No se extrapola a toda la cadena de opciones ni a otros activos. Los tres ensayos reinician su memoria. Las filas de calentamiento sin soporte caen en +60.

### Ecuaciones por indicador

Para cada serie dinámica x se estima por separado su variación en cinco minutos. La referencia de persistencia presupone variación cero. El modelo ajustado en cada trimestre usa hasta ocho trimestres terminados. Se requieren al menos 100 pares válidos por ecuación. Para evitar condicionar el ajuste a una caída, se elige previamente una observación por ventana entre +16 y +58 con la fórmula 16 + (fecha × 17 + minuto de señal) módulo 43. No se generan miles de observaciones casi idénticas por operación.

    yᵢ = xᵢ(t) − xᵢ(t−5)
    zᵢ = estandarizar([xᵢ(t−5), contexto(t−5)])
    predicciónᵢ = media(yᵢ) + zᵢ · βᵢ
    βᵢ = (ZᵀZ/n + 0,1 I)⁻¹ Zᵀ(yᵢ − media(yᵢ))/n
    sorpresaᵢ = (yᵢ − predicciónᵢ) / RMSE del ajuste previo

El contexto incluye put, strangle, dos franjas horarias, tiempo transcurrido, vencimiento en minutos en logaritmo, distancia al strike, variación realizada, cambios de NVDA, SMH y QQQ y horquilla relativa. Las variables de varianza nula, sin datos o sin escala útil no aportan vecinos válidos. La ecuación es asociativa. El ajuste lineal usa un contexto común. La contribución de una variable puede variar de forma no lineal con el régimen, algo que esta especificación no identifica.

Se prueba también una ecuación contemporánea con los movimientos de NVDA, SMH, QQQ, AMD y AVGO durante el intervalo y con velocidad y movimiento absoluto de NVDA. Sirve para describir la transmisión a la prima. En los propios retornos, transformaciones y otros indicadores que contienen esos movimientos hay circularidad. Nunca se emplea esta columna para predecir ni se interpreta como ventaja. Los parámetros del ajuste trimestral proceden de datos alojados en QC y se regeneran en LEAN con el código. Los resultados conservados son métricas agregadas.

La mejora de error es 100 × (1 − suma de errores cuadrados del modelo / suma de errores cuadrados de persistencia). La cobertura de cada ecuación exige que ambos modelos sean evaluables. Si el denominador es cero queda sin definir. Una mejora positiva en la observación de calendario puede desaparecer al evaluar el mismo modelo en el primer retroceso. Los años con mejora se refieren al calendario. Comparar siempre con la columna de años medibles. El signo de una variación literalmente nula no acredita dirección económica.

### De un estado a una salida

Cada ventana ofrece como máximo una decisión. El primer retroceso requiere que, frente a cinco minutos antes, caigan el bid y el precio medio conjuntos. Se consideran los minutos +16 a +58. Cada ejemplo histórico conserva la sorpresa obtenida entonces, con ajustes anteriores a su trimestre. El valor de esperar se mide por la diferencia entre el bid al minuto 60 y el bid siguiente a la señal de salida, dividida por la prima media en el instante de decisión. Se eligen 30 vecinos de la misma estructura a partir de al menos 100 retrocesos previos entre todas las estructuras. Las distancias usan desviación típica del grupo histórico. Si la media de las diferencias es negativa se vende al siguiente bid válido. Ante igualdad, ausencia de retroceso o falta de cobertura se conserva +60.

* H4 principal usa las sorpresas de presion, vol_firmado5, rel_SMH y curva_prima. H4 crudo usa los mismos cuatro indicadores en nivel y comparte con H4 las filas elegibles.
* H1 usa vol_slot, rec_bid y eficiencia. H2 usa rel_QQQ, rel_SMH, rel_AMD y rel_AVGO, dispersion y lider_previo. H3 usa iv_vega, spread y presion.
* Las combinaciones ponderan por igual las distancias de los grupos, tomando la media de las distancias cuadráticas de cada bloque. Algunas variables aparecen en dos bloques en diferentes formas. Los dos modelos de diccionario completo requieren al menos 80 % de coordenadas dinámicas comunes por vecino. Su cobertura puede diferir.
* En las pruebas individuales cada variable vota por separado. Las demás permanecen fuera de la distancia. El delta se estima en la compra +6 respecto de +60 y vale cero en ventanas sin cambio de decisión. Si no hay ventas o cobertura, ese cero significa ausencia de prueba económica efectiva. Las columnas de nivel y residuo pueden cubrir casos distintos. El delta carece de corrección múltiple por indicador y no designa candidatos verificados.
* Acierto de cartera mide operaciones cerradas con neto positivo. Precisión predictiva mide si convenía esperar en los casos con pronóstico y considera los empates como esperar. En esa misma muestra se calculan las políticas siempre vender y siempre esperar. No comparar precisiones de modelos con coberturas diferentes como si fueran emparejadas.

### Cobertura del inventario

Se reconstruyen familias de señales de precio, volumen, noticias, contexto, previsiones, costes y opciones de las versiones anteriores. Los precios absolutos y strikes definen la valoración y se expresan además como magnitudes relativas. Las curvas internas del selector se mantienen en el motor y se auditan como resúmenes de entrada. Los campos fijos al entrar no reciben una ecuación que trivialmente devolvería el mismo valor. Los identificadores, reloj, parámetros, etiquetas de resultado, máximos futuros y controles de contabilidad no son indicadores independientes. Los indicadores derivados y sus versiones por horizonte son correlacionados.

Las proporciones de volumen firmado aproximan dirección por el cambio de precio de cada minuto. No se observa intención de compra. La presión mide tamaños cotizados. Las opciones con dos patas usan agregaciones de la posición y los strikes vecinos se fijan al origen. La IV, griegas y descomposición usan una aproximación sin tipos ni dividendos y minutos de sesión simplificados. Las noticias se cuentan con un mínimo de 15 minutos de desfase y categorías por título. El calendario documental heredado es incompleto después de noviembre de 2025. La ausencia de titulares puede reflejar falta de cobertura.

### Límites materiales

No hay secuencia de órdenes, libro completo, cancelaciones, cruce de cada transacción con su agresor ni sincronía a nivel de tick. Tampoco se reconstruye de forma fiable el inventario de intermediarios, flujos de cobertura, sorpresa de resultados frente al consenso conocido entonces o la curva completa de volatilidad. No se asigna cero a esas fuentes. Los tamaños, el volumen aproximado y las diferencias entre strikes cercanos no las reemplazan. Se necesita una fuente histórica con marca de disponibilidad antes de atribuir poder a esos factores.

## Integridad y alcance económico

Los precios de entrada y salida y las cuotas del selector se cotejan dentro de QC con los registros V16 por fecha, minuto, estructura, vencimiento, strikes y cotizaciones de referencia disponibles. Los controles económicos se contrastan con los resúmenes de V20. Las cifras son de carteras internas en LEAN, sin órdenes nativas, financiación, latencia de red, prioridad en cola ni fills garantizados. Un contrato por pata, tamaño publicado mínimo de uno en ambos lados, precio de compra al ask y venta al bid, límite inicial de 1.000 USD y 1 USD de comisión por lado y contrato. Estrés resta otra comisión y semihorquilla. El drawdown se mide en saldos cerrados.

La banda simultánea utiliza 30.000 remuestreos mensuales dentro de cada periodo y el máximo desvío absoluto de los diferenciales estresados para 17 reglas, dos entradas y tres controles. Incluye meses sin operaciones. La última ventana acaba el 28 de diciembre. No corrige las iteraciones previas ni las búsquedas univariantes, y no demuestra validez prospectiva.
