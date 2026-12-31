# La Matrix del cuaderno · correspondencia con V21

## Qué entiendo

La primera cuadrícula representa una sola variable. El ejemplo del peso X y comportamiento Y admite dos pesos distintos. Un componente puede influir fuertemente en Y y aportar muy poco a la decisión económica. También puede ocurrir lo contrario. Hay que distinguir el coeficiente que explica Y del valor de añadir esa predicción al decidir si se conserva una posición.

|Paso del cuaderno|Qué cubre V21|Qué queda abierto|
|---|---|---|
|Definir población y muestra representativa|Ventanas del selector amplio que permiten comprar más casos admitidos para evaluar la cartera. Una observación por ventana y un retroceso por ventana como máximo.|Comprobar representación por franja, estructura, noticias, vencimiento y régimen. Varias ventanas del mismo día no son réplicas independientes.|
|Determinar la ecuación y los elementos de cada variable|Una regresión por cambio a cinco minutos con su propio nivel y contexto anterior. Reestimación trimestral, prueba en el trimestre posterior.|Elegir antecedentes específicos de cada variable solo en entrenamiento. Probar relaciones no lineales y desfases creíbles contra modelos simples.|
|Verificar la distribución y estabilidad|Error comparado con persistencia por año y tramo, sorpresa escalada por el error histórico.|Una media y una escala no validan la distribución. Comprobar cuantiles, colas, cobertura e independencia de residuos por escenario.|
|Repetir con todas|175 series temporales y 18 descriptores de entrada, más el inventario de carencias en METODO.md.|Revisar cobertura y procedencia antes de incluir nuevas fuentes. Los descriptores constantes en la operación ayudan a condicionar el modelo.|
|Buscar relaciones todas con todas|V21 compara cuatro grupos y también el conjunto dinámico por semejanza.|Entre 175 series hay 15.225 pares y 30.450 sentidos a un único desfase. Aceptar una relación por mera correlación multiplicaría los falsos descubrimientos.|
|Identificar pesos|Coeficientes por indicador y distancias normalizadas. Igual peso por grupo.|Estimar el valor incremental y la estabilidad de cada familia en ventanas internas. Separar series redundantes y conservar el signo del efecto.|
|Entrenar la Matrix con muestra suficiente|Usa hasta ocho trimestres, mínimo 100 ejemplos válidos por ecuación y 30 vecinos comparables para decidir.|Fijar la precisión mínima necesaria para decidir, calcular potencia por bloques de días y medir en fechas intactas con parámetros congelados.|

## Propuesta para la siguiente prueba, pendiente de ejecución

1. Estimar por variable una distribución condicional del próximo cambio. Registrar percentiles 10, 50 y 90 y comprobar en bloques futuros si el intervalo central del 80 % cubre lo esperado en cada régimen. No imponer normalidad.
2. En los bloques de entrenamiento, retirar identidades contables y transformaciones que duplican información. Probar si el pasado de X reduce el error de Y más allá del propio pasado de Y y del mercado. Repetir en el sentido inverso, controlar multiplicidad y descartar enlaces inestables. Una asociación adelantada no establece causalidad.
3. Antes de mirar el siguiente bloque, fijar los enlaces, sus pesos y una regla de salida. Comparar el precio vendible siguiente con la distribución del valor vendible futuro de la misma opción, incluyendo costes y riesgo de cola. Medir el aporte de cada bloque retirándolo de uno en uno.
4. Auditar el tiempo por separado. V21 observa el primer retroceso. La hipótesis del cuaderno puede requerir reevaluar el estado durante la operación. Las decisiones repetidas deben valorarse sobre trayectorias completas, sin contar cada minuto como una operación ni utilizar el máximo futuro para disparar una salida.
5. Mantener separados el acierto al predecir el indicador, la calibración de su incertidumbre y los dólares adicionales frente a conservar. Una señal apta para describir el mercado puede no justificar pagar por operar.

## Cómo buscar los determinantes propios de una acción

Primero definiría el resultado objetivo. Para NVDA interesa la distribución del movimiento futuro del subyacente y el tiempo que dura. Para el tenedor de la opción interesa el cambio futuro del bid ejecutable. Un modelo por indicador es un paso intermedio.

* **Acción.** Empezar con una referencia que conozca solo el historial del activo y la franja horaria. Agregar el mercado, el sector sin el propio activo si su peso es material, los comparables y finalmente eventos y flujos propios disponibles al decidir. Medir también cuánto se pierde al quitar cada grupo del modelo completo. Si se invierte el orden y desaparece la diferencia, los grupos comparten información.
* **Opción.** Separar la revaloración atribuible al precio del activo, al tiempo restante, a variaciones de la volatilidad implícita y a la horquilla. La prima media ayuda a explicar el pasado. El bid de salida determina si se puede capturar esa ventaja. Los indicadores derivados de la misma prima deben estar fechados antes del movimiento que intentan anticipar.
* **Régimen.** Comparar escenarios fijados con información previa. En muestras pequeñas, aproximar el peso específico al peso común hasta que exista evidencia para separarlos. Conservar siempre las observaciones desfavorables y registrar abstenciones.
* **Prueba negativa.** Si un indicador X fluctúa independientemente cada cinco minutos, con media cero y varianza σ², pronosticar el siguiente X repitiendo el último da error cuadrático medio 2σ². Pronosticar cero da σ². Parece una reducción del 50 % aunque no haya información sobre la dirección. Es un ejemplo matemático, no una estimación de independencia de NVDA. Comparar también con la media histórica condicional y con un modelo del propio indicador. Esta referencia adicional no se usó para seleccionar reglas de V21.
* **Métrica de selección.** Medir el cambio en error fuera de entrenamiento y la mejora neta frente a la misma decisión sin esa familia en las mismas fechas. Rechazar un peso económico si solo mejora el ajuste de X. Las atribuciones predictivas siguen siendo asociaciones. Una afirmación causal requiere evidencia adicional.
