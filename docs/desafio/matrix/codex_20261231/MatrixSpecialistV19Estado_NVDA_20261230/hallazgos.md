# NVDA Matrix Specialist V19 · ¿Qué avisa que conviene salir?

**Decisión de investigación. Conservar la entrada con espera de cinco minutos y la venta a +60 como referencia.** Entre 2022 y el 28 de diciembre de 2026 dejó 5.721 USD en 94 operaciones. La política prioritaria H1+H3 dejó 563 USD y las cuatro hipótesis juntas 1.616 USD. La peor operación mejoró con las cuatro, de −183 a −116 USD, pero el drawdown aumentó de 3,58 % a 4,41 %. Ninguna de las 16 políticas de estado batió a +60 con ninguna de las dos entradas en ese periodo. A doble coste, los tres resultados con espera de cinco minutos fueron 4.780, −289,50 y 755,50 USD, respectivamente.

[Panel de resultados](NVDA_Estado.html) · [Protocolo congelado](../PROTOCOLO.md) · [Debate previo](../COMITE.md) · [Dictamen posterior](../FALLO.md) · [Reproducir](../README.md)

## Qué sabía el modelo al vender

La primera pregunta es si la prima que se puede cobrar todavía sube. La segunda es si NVDA sigue empujando a favor de la posición y si la volatilidad implícita acompaña. La tercera es si esperar ofrece una mejora neta frente a liquidar en la siguiente cotización válida. Se usa el bid conjunto para vender las patas. La decisión usa datos disponibles hasta el minuto observado. El mejor bid posterior se calcula al final para diagnosticar errores.

* **H1** añade beneficio de liquidar, cambio del bid en 15 minutos y retroceso desde el mayor bid visto tras comprar, relativos a la prima inicial.
* **H3** incorpora al aprendizaje ventanas comparables de AMD y AVGO. Las operaciones de la cartera siguen siendo en NVDA. Su efecto mide la transferencia de ejemplos entre acciones. El modelo no observa en vivo un cruce de los tres activos como disparador.
* **H2** aproxima por pata qué parte del cambio puede provenir del subyacente, convexidad, volatilidad implícita y paso del tiempo. Las griegas se estiman con simplificaciones. No son una atribución exacta.
* **H4** mide la edad del último máximo del bid y el cambio de impulso del subyacente en dos tramos de cinco minutos, orientado según la posición.

La prueba evalúa el valor de continuar cada minuto desde +16 hasta +89 tras la señal. El primer pronóstico no positivo activa la venta al siguiente bid válido. La primera venta posible es +17 y el límite operativo +90 o antes del cierre. Hay variables de tiempo en el modelo. Sin pronóstico se espera hasta +59 y después se liquida si sigue faltando. Las dos entradas compran a +1 y +6. La segunda retrasa la primera cinco minutos, por lo que una venta en +17 supone once minutos en posición. El plazo de referencia +60 cuenta desde la señal.

## Qué falló en 2022–2026

En la compra demorada, H1+H3 liquidó 61 veces en la primera oportunidad. Esas ventas explican 4.580 de los 5.158 USD de deterioro. Hay 75 salidas anteriores a +60, 17 posteriores y dos a +60 sin previsión al decidir. Las anteriores mejoraron 27 casos por 1.427 USD y dañaron 48 por 6.504 USD. Las posteriores restaron otros 81 USD netos. Incluso quitando los dos errores tempranos más caros, el grupo de salidas tempranas pierde 3.208 USD frente a +60.

|En qué operaciones cambia el resultado frente a +60|H1+H3|Todas juntas|
|---|---:|---:|
|Mejora neta entre operaciones que a +60 no ganaban|+1.163|+1.277|
|Cambio neto en las ganadoras a +60|−6.321|−5.382|
|Resultado incremental|−5.158|−4.105|
|Ganadoras recuperadas / sacrificadas|5 / 21|8 / 16|

El impacto de las cuatro hipótesis juntas fue de −175 USD en 29 calls, −2.418 en 36 puts y −1.512 en 29 strangles. La mejora en la peor pérdida no compensa los beneficios interrumpidos. [Detalle por instrumento](DYN/mecanismo.csv) · [Impacto de vender en la primera oportunidad](DYN/coste_aviso.csv) · [Comparación emparejada](DYN/atribucion.csv).

## Señales de alerta y falsas alarmas

En las 75 salidas tempranas de H1+H3, la mediana del retroceso observado fue 11,34 % de la prima inicial cuando vender ayudó y 12,07 % cuando perjudicó. El tiempo desde el máximo fue de 6 y 4,5 minutos respectivamente. El diferencial pronosticado de continuación tuvo correlación de rangos de 0,05 con el beneficio de vender temprano frente a +60. Son descripciones condicionadas a los avisos generados. No identifican por sí solas el instante óptimo ni el rendimiento de una nueva política.

* El bid aún subía en la comparación de 15 minutos en 32 avisos. Vender perjudicó en 23 y ese subconjunto restó 3.872 USD. Cuando no subía también empeoró el resultado, en 1.205 USD. El caso más costoso fue el strangle del 23 de febrero de 2024. La señal apareció a las 10:15 ET. Al decidir, el bid estaba en el máximo observado desde la compra. Vender a +17 produjo +86 USD, frente a +1.295 a +60. El mejor bid observado a +52 habría dejado +1.520 USD.
* El 28 de marzo de 2024, en otro strangle con el bid en máximo desde compra al decidir, la salida a +17 dejó −44 USD frente a −169 a +60. La misma lectura aislada puede coincidir con desenlaces opuestos.
* 76 operaciones tuvieron algún bid rentable en la ventana observada entre +17 y el límite. El control conservó 49 ganadoras. H1+H3 conservó 33 y las cuatro juntas 41. La suma de máximos perfectos alcanzó 14.345 USD. Es un techo retrospectivo condicionado a la ventana y las cotizaciones disponibles. No mide beneficio recuperable. H1+H3 coincidió con el mejor precio en 4, salió antes en 68 y después en 22.

[Estado al decidir](DYN/estado13.csv) · [Señales contradictorias](DYN/contradicciones.csv) · [Medianas y correlaciones](DYN/variables.csv) · [Avisos](DYN/avisos.csv) · [Máximos](DYN/picos.csv).

## Capacidad predictiva y límites

En 92 operaciones con 6.702 minutos de cobertura común, el acierto del signo de esperar hasta el límite frente al siguiente bid pasó de 50,03 % en el núcleo a 52,82 % con H1+H3. Al equilibrar las dos clases, 46,98 % y 49,50 %. Las cuatro juntas alcanzaron 49,49 % equilibrado. El acierto de H1+H3 para su propia política de continuación fue 50,25 %. Los minutos de cada operación se solapan. La cifra de 6.702 no equivale a otras tantas operaciones independientes.

La diferencia de H1+H3 frente al control bajo estrés fue −5.069,50 USD. La banda simultánea de 95 % en 30.000 remuestreos de meses para ese tramo va de −9.867,52 a −271,48 USD. El ajuste cubre las variantes dinámicas y los controles previstos dentro del tramo, sin compensar la búsqueda en todas las versiones anteriores. Las cuatro juntas quedaron por debajo del control en cada uno de los cinco años. Todo es investigación histórica sobre fechas utilizadas previamente.
