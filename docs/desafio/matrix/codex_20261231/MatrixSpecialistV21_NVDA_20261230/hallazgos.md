# NVDA Specialist V21 · ¿Qué anticipa la recuperación de una opción?

**Decisión. Conservar el control de entrada con espera de cinco minutos y salida al minuto 60 de la señal como referencia de investigación.** La salida adaptativa estudiada recorta las ganadoras recientes y pierde frente a ese control en dos de tres periodos. Los tres backtests reutilizan historia ya examinada. La ventaja prospectiva sigue sin acreditarse.

[Panel interactivo](NVDA_V21.html) · [Dictamen del comité](../FALLO.md) · [Cuaderno y preguntas abiertas](../CUADERNO.md) · [Protocolo](../PROTOCOLO.md) · [Método](../METODO.md) · [Carteras](resumen.csv) · [Auditoría por indicador](auditoria_variables.csv) · [Consistencia](consistencia.csv) · [Dimensiones](dimensiones.csv)

## Lectura económica

* La hipótesis principal H4 combina las desviaciones inesperadas en presión de tamaños, volumen firmado aproximado, fuerza relativa frente a SMH y curvatura de la prima. Se evalúa primero. Con la compra demorada pasa de 5.721 a 2.474 USD en 2022–2026. Salió anticipadamente 52 veces. Ahorró 773 USD en operaciones sin ganancia bajo el control y sacrificó 4.020 USD de sus ganadoras. Recuperó dos y convirtió doce ganadoras en resultados sin beneficio.
* Sobre los mismos 81 retrocesos con pronóstico, H4 acertó la decisión de esperar o salir en 36, el mismo conjunto sin transformar en 40 y esperar en 50. Las otras 13 posiciones se conservaron por falta de pronóstico. H4 recuperó 2.963 USD frente a vender en todos los retrocesos. Quedó 187 USD por debajo del modelo de niveles. La diferencia estresada frente a +60 fue −3.227 USD, con banda simultánea del 95 % de −7.225 a +771. Hay perjuicio observado y amplio margen de incertidumbre.
* En 2019–2021, H4 frente a esperar acertó 8 frente a 5 decisiones de 16 y dejó 112 USD menos en la cartera. En 2016–2018 acertó 13 de 16 y añadió 285 USD, pero su neto estresado fue −114 USD. Esas diferencias tienen muestras pequeñas. Con las cuatro hipótesis juntas se perdieron 3.754, 267 y 98 USD frente al mismo control en los periodos reciente, intermedio y antiguo respectivamente.
* H1 evalúa la calidad del retroceso, H2 el liderazgo relativo y H3 la volatilidad y liquidez de la opción. El mejor conjunto reciente entre las 15 alternativas fue H1+H2+H3, con 3.609 USD. Es un máximo retrospectivo y aún cedió 2.112 USD frente a esperar. Ninguna variante superó las exigencias económicas conjuntas en cada tramo.

## Qué responde al dibujo

La variable observada tiene un nivel, una trayectoria y un contexto. El peso relevante para una salida mide lo que cambia la decisión y su resultado neto al incluirla. Ese peso puede depender del contrato y del escenario. V21 ensaya una parte del proceso. No ajusta todas las relaciones por parejas, distribuciones completas ni pesos económicos adaptativos por contrato.

* 175 indicadores dinámicos tuvieron error medible en los tres tramos. Frente a persistencia, 130 mejoraron el error agregado en los tres con muestreo programado, 134 en retroceso y 127 en ambas pruebas. De los 174 con diez años medibles, 104 mejoraron en cada uno de esos diez años programados. En 2016 no había historial suficiente para evaluar las ecuaciones. Hubo un caso amplio sin cierre en el tramo antiguo, fuera de las admisiones. Ninguna cartera admitida quedó abierta.
* En el periodo reciente mejoraron 141 ecuaciones en el momento programado. La velocidad mejoró un 48,52 % y la curvatura de la prima un 74,16 %. La propia cotización vendible relativa empeoró un 2,87 % y en retrocesos empeoró un 21,98 %. Los cambios de una medida derivada pueden resultar sencillos de anticipar aun cuando el siguiente precio sea incierto. Véase el ejemplo de independencia en el cuaderno.
* Con la entrada demorada, en 2022–2026 las 175 series generaron alguna salida usando cada sorpresa por separado. Todas restaron dinero frente a +60. Incluso la menos desfavorable restó 1.520 USD. En los tramos anteriores algunas sí aportaron. Ninguna sostuvo una diferencia positiva individual en los tres. El cero en un campo sin pronósticos nunca prueba ausencia de efecto.
* Las 18 variables de entrada se estudiaron por su nivel. V21 clasifica las analogías por estructura de opción. Una medida fijada en el instante de entrada, como la probabilidad de alza original, es distinta de una característica contractual inmutable y de una medida que se vuelve a estimar cada minuto.

### ¿Qué dimensión aporta más?

Descomposición exploratoria añadida tras ver el dibujo. Se calcula a partir de carteras ya ejecutadas, sin alterar los resultados de QC. El conjunto vacío conserva hasta +60. Cada bloque puede añadirse a ocho subconjuntos de los otros tres. El promedio marginal en los 24 órdenes posibles reparte la diferencia de la combinación completa frente al control. Incluye efectos de cobertura y cambios en vecinos. No es una medida causal, ni una optimización de pesos.

|Bloque en 2022–2026, compra demorada|Usado solo vs +60|Añadido a los otros tres|Contextos con mejora de 8|Aporte medio USD|
|---|---:|---:|---:|---:|
|H4|−3.247|−1.642|3|−1.248,00|
|H1|−3.589|−8|3|−828,67|
|H2|−3.191|−415|2|−963,67|
|H3|−3.870|−273|5|−713,67|

H3 añadió 1.918 USD a H1+H2 y restó 273 USD al incorporarse a H1+H2+H4. Esta dependencia del conjunto da una razón para estudiar interacciones. Ninguno de esos conjuntos mejoró el resultado de conservar la posición. Un peso fijo basado en el acierto por separado sería insuficiente.

## Cómo leer las tablas

Carteras simuladas internamente en QuantConnect LEAN con 10.000 USD iniciales, un contrato por pata, compra al ask, venta al bid y 1 USD por lado y contrato. Estrés añade otra comisión y media horquilla por ejecución. DD positivo representa la caída máxima entre saldos cerrados. Acierto es la proporción de operaciones netas positivas. Precisión mide decisiones de salida con pronóstico. Las filas +60 de entrada original y demorada reproducen V13-A y el control de cinco minutos respectivamente. Los dos relojes conservan la misma hora final. Sus conjuntos de compras pueden variar por la liquidez. No se suman los libros ni se duplican sus operaciones. Todas las cifras son históricas.
