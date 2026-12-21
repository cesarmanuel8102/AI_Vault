# Lista de las 09:25 ET

454 sesiones, 25.424 observaciones fecha–ticker. El premarket solo distinguió expansión en ETF y TOP50 en ambos años. El gráfico diario solo falló el criterio de expansión en el conjunto principal de ambos grupos. Los seis grupos de seleccionados dieron retorno medio neto negativo en el cruce indicativo de 09:31 a 10:01.

|Grupo y lista|Elegibles / posibles|Seleccionados|Δ excursión absoluta (pb)|Δ retorno firmado (pb)|Neto elegidos (pb)|Entrar antes − esperar (pb)|
|---|---:|---:|---:|---:|---:|---:|
|ETF gráfico|2.110 / 2.724|454|−1,93|−1,49|−6,25|−2,73|
|ETF confirmado|474 / 2.724|232|+0,99|−3,20|−6,83|−4,82|
|ETF premarket|2.719 / 2.724|454|+19,22|+0,97|−3,57|+1,20|
|TOP50 gráfico|16.267 / 22.700|4.540|−5,74|+1,53|−13,26|−5,16|
|TOP50 confirmado|2.659 / 22.700|2.342|+2,06|+6,04|−12,35|−4,02|
|TOP50 premarket|21.495 / 22.700|4.540|+58,15|+1,09|−14,99|−5,85|

Δ expresa la diferencia seleccionados menos resto elegible, primero por sesión y después entre sesiones con ambos conjuntos observables. Excursión es el mayor desplazamiento absoluto desde las 09:31 durante los 30 minutos siguientes. El diferencial de movimiento absoluto entre cierres para premarket fue +10,25 pb en ETF y +37,90 pb en TOP50. La última columna empareja los dos horarios para cada seleccionado con cotización válida en ambos, con dirección congelada y salida común a las 11:01. El neto usa el cruce de cotizaciones y comisión supuesta sobre el subyacente.

La confirmación dejó suficientes elegibles para comparar escogidos y resto en solo 129 sesiones ETF y 60 TOP50. El diferencial firmado TOP50 confirmado pasó de +10,60 pb en 2025 a +0,08 pb en 2026. La señal premarket TOP50 aumentó la excursión frente al resto en +48,94 y +69,43 pb respectivamente. Las magnitudes son descriptivas y 2026 termina en octubre.

## Nivel técnico de 20 sesiones

|Seleccionados|Superaron el nivel|Sostuvieron|Volvieron dentro|Sin cruce|Sin nivel o trayectoria completa|
|---|---:|---:|---:|---:|---:|
|ETF gráfico|158|120|38|295|1|
|ETF confirmado|103|80|23|128|1|
|ETF premarket|70|60|10|192|192|
|TOP50 gráfico|1.585|1.003|582|2.856|99|
|TOP50 confirmado|897|588|309|1.401|44|
|TOP50 premarket|869|581|288|2.703|968|

Se exige una trayectoria completa entre las 09:31 y las 10:01. Superar significa observar precio más allá del nivel técnico durante esa ventana, incluso cuando ya abrió fuera. Sostener significa cerrar a las 10:01 en el nivel o más allá. La referencia de las tres listas es la dirección del gráfico diario. En gráfico solo, volvieron dentro el 24,1 % de los ETF y el 36,7 % de las acciones que superaron su nivel.

## Cruce con la decisión independiente de las 10:30

En la lista premarket ETF, 335 de 454 selecciones tuvieron observación en ese archivo. De ellas, 62 activaron el filtro de las 10:30 y 58 tuvieron cotización económica válida, con +6,74 USD medios por oportunidad. En TOP50 hubo observación para 3.957 de 4.540 selecciones, 799 activaron el filtro y 769 tuvieron cotización válida, con −8,23 USD medios. Esta comparación usa la dirección del filtro de las 10:30. El propietario opera por separado el cruce con posiciones de cartera.

## Verificación QC

La fuente c847617f39399fb9cfe1c74d7fdea4a7 del proyecto 41378025 guardó y releyó el CSV íntegro. Terminó en Runtime Error al intentar guardar el segundo archivo de banderas. La analítica final b6eb6a5bdf007a87940f750f75050ac4 del proyecto 41378324 releyó el CSV, verificó unicidad, universo diario, sellos y selecciones, y terminó completada. La analítica 8c4ef1838e799770a8095cab727645e7 aportó cobertura y cruce 10:30. Sus estadísticas largas quedaron truncadas. Los resultados finales usan agregados compactos. La clave interna verificada para cruzar es 41378025/preapertura-v1/listas_por_fecha_ticker.csv.

Los denominadores por métrica, faltantes, diferencias anuales y cruce de las 10:30 están en los cuatro CSV de resumen de esta carpeta. Los archivos locales contienen los agregados de investigación y los resultados de ejecución. El archivo fecha–ticker permanece dentro de QC.
