# Cómo leer Matrix Specialist V22

## El problema que se intentó corregir

En V21 se congelaron dos formas de entrar y se intercambió la salida. Eso permite atribuir el resultado a la venta pero impide saber si el contrato original era la representación económica correcta. Aquí se conserva la señal que admite la ventana. Se optimiza una elección de strike dentro de esa dirección y vencimiento, la compra y el cierre. Por tanto, el estudio no evalúa la decisión inicial de operar NVDA, ni cambia a acciones, puts en lugar de calls, vencimientos diferentes u otras estrategias.

## Cómo se construye una observación

Los tres horarios de señal son las 10:15, 12:15 y 14:15 de Nueva York. Se conservan el selector heredado, su calendario, los contratos suscritos antes de la señal y el precio de origen. En calls y puts se ofrecen el contrato de referencia y un strike vecino en cada sentido. En el strangle se compara un escalón fuera del dinero por lado con dos. El strike se fijó al construir la cadena y puede haber cambiado su moneyness al momento de ejecutar. Se estudian exclusivamente opciones largas. El cálculo interno utiliza cotizaciones por minuto. Las dos patas se valoran juntas al bid y ask publicados. No se simulan la cola, fills parciales ni pérdidas de conectividad.

La decisión se hace en t. Se verifica el ask de t+1 o t+6. Exigimos ambos tamaños de al menos uno, horquilla de cada pata como máximo del 10 % de su medio y coste inicial total de hasta 1.000 USD con la comisión de 1 USD por pata. Una compra imposible devuelve efectivo, sin buscar un sustituto. Al cerrar se toma el bid con ambos tamaños disponibles, al siguiente minuto válido. El estrés añade de nuevo la comisión y media horquilla en cada ejecución. Es una prueba de costes y no una garantía de liquidez.

## Qué significan el modelo y los pesos

La Matrix usa varias ecuaciones. Cada una estima una diferencia futura con información anterior a la ejecución. En el trimestre de prueba solo se emplean hasta ocho trimestres completos anteriores. Se ponderan por igual las ventanas y dentro de ellas se distribuye el peso entre los candidatos observables. Mínimo de 100 ventanas por ecuación. Hay una población amplia para aprender y una submuestra admitida que forma las carteras. Las mediciones de predicción en esta última incluyen todas las alternativas elegibles de la decisión y no solo la elegida por el modelo. Las ventanas sin predicción conservan la referencia.

|Ecuación|Variable objetivo|Qué significa signo positivo|
|---|---|---|
|I|Neto del strike alternativo menos el original, ambos con +6 a +60|El alternativo habría dejado más dólares|
|E|Neto al comprar en +1 menos neto en +6 a idéntico cierre|Conviene adelantar la compra|
|S|Bid posterior al primer retroceso menos bid a +60|Conviene vender antes|
|NVDA|Cambio logarítmico en puntos básicos a 60 minutos|Sube la acción|
|Prima|Neto de la opción original a +6 con cierre +60|El resultado supera el efectivo|

Las dos últimas son diagnósticos, no filtros adicionales. Un empate cuenta como no positivo. Las tasas en I, E y S son ponderadas. Una diferencia correcta de un dólar y otra de cien pesan lo mismo en acierto. El error cuadrático medio da mucho peso a los extremos. Los dólares capturan la decisión realmente adoptada. Una mejora de error negativa indica deterioro.

El ajuste minimiza el error cuadrático medio ponderado más 0,1 veces la suma de coeficientes al cuadrado, dejando libre la constante. Estándares y medias se estiman dentro del entrenamiento. Cada vector se construye con sus datos observables. Un campo ausente invalida su predicción y conserva la decisión de referencia.

    M = media histórica
    A = constante + a·F + b·D + c·G
    X = A + Fᵀ W D
    R = X + G (d·D)

Cada modelo se ajusta desde cero. F contiene las banderas put y doble, el desplazamiento interior o exterior del strike, el logaritmo de minutos al vencimiento al origen y dos indicadores de franja horaria. G es la etiqueta de expansión al origen. Se compara la suma de cuadrados de los retornos de un minuto de los 15 minutos anteriores con la de los 15 previos a ellos. La etiqueta se mantiene durante la posición. «Estable» en tablas incluye contracción. La introducción de G en A permite un cambio de intercepto. R permite también cambiar las pendientes. X añade 105 cruces y R otros 15, varios redundantes o constantes. No se selecciona el mejor cruce por dinero.

D incluye retorno de NVDA de 5 y 15 minutos, variación realizada de 15 minutos, distancia a VWAP aproximado por cierres, volumen con signo aproximado, cambio de QQQ, diferencial SMH menos QQQ, diferencial medio AMD y AVGO menos SMH, horquilla relativa, presión de tamaños, prima sobre spot, distancia relativa al strike medio, cambio de prima en 5 minutos, retroceso frente al máximo del bid desde +6 y minuto de decisión. Las últimas tres coordenadas son cero al origen, cuando todavía no se ha formado una trayectoria posterior. El signo del volumen se estima a partir del cambio de precio y no identifica al agresor.

En pesos.csv cada fila de régimen es la pendiente por una desviación estándar de D en el contexto medio del contrato. Las filas de cada característica de F indican cuánto cambia la pendiente por desviación estándar de F. Para una observación concreta la pendiente es b más la suma de las interacciones de cada F estandarizada y el ajuste por régimen. El modelo produce USD o puntos básicos según la tarea. Se preservan la mediana trimestral, la frecuencia de signo positivo y el último coeficiente. Las medianas de distintos coeficientes no reproducen una misma ecuación. Los pesos son asociaciones condicionadas al conjunto incluido. No representan porcentajes de causalidad. El régimen y el contrato pueden indicar efectos opuestos.

## Qué controles se aplicaron

* Las columnas de riesgo delta y gamma son exposiciones aproximadas en USD a un 1 % del movimiento al origen para los casos con IV calculable. La gamma corresponde al término de segundo orden. Se usa una aproximación sin dividendos ni tipos. La pérdida potencial por compra larga es la prima más costes. Una unidad y el techo común no igualan el riesgo.
* Se compara el modelo R con X y A sobre las mismas observaciones con predicción. En las carteras se incluyen todas las ventanas admitidas. La pestaña de efectos compara las doce adiciones posibles de una decisión a otra combinación por modelo. El promedio sobre seis órdenes posibles reparte el cambio total frente a +6. El contrafactual de salida mantiene el contrato y la compra. El de entrada puede cambiar la ejecución. El de selección puede cambiar lo que deciden los pasos posteriores.
* En carteras.csv matched y coverage separan el diferencial en compras comunes y en ventanas que cambian ejecución frente a +6. La separación exacta R frente a A solo es deducible en general cuando todas las compras coinciden. No se debe atribuir la diferencia completa a pureza de señal si hay diferencias de cobertura. La tasa de acierto de cartera excluye el efectivo, el neto incluye todos los casos.
* La banda simultánea de netos toma el percentil 95 del máximo desvío absoluto de los contrastes estresados emparejados de cada política con +1, +6, A y X de la misma combinación. En predicción se hace lo propio sobre las cinco mejoras de error de R frente a A con denominador de la muestra original. Se remuestrean meses en cada ventana, incluyendo meses sin operaciones. Se trata de bandas históricas aproximadas. No corrigen investigaciones anteriores ni prueban validez futura.
* Las 175 ecuaciones de descripción de V21 motivaron esta investigación. V22 utiliza una selección estructural reducida para probar las tres decisiones. No se barrieron todas las relaciones posibles ni se asignaron pesos aprendidos a variables que faltan. V21 y V22 tienen objetivos de predicción distintos. Es válido comparar las carteras de control y medir el incremento predictivo dentro de V22.

## Límites de las fuentes

Las velas de mercado, cotizaciones y pasadas decisiones del selector se reconstruyen dentro de QuantConnect. No se recuperan series crudas. El escenario de volatilidad es una hipótesis sencilla. Riesgo de noticia, atribución a cobertura de intermediarios, libro profundo y presión iniciada por comprador no están identificados en este ensayo. Los resultados de exposición y tiempos son de simulación. Las ventanas históricas se reutilizaron y son exploratorias.
