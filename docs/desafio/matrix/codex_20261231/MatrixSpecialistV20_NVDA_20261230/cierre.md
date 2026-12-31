## ¿Cuándo avisa realmente?

La [cuarta corrida de QC](https://www.quantconnect.com/project/41960266/6e450add87e68a4896687a1f3e05ebad) reconstruyó el selector desde 2020. Confirmó las 94 admisiones y coincidieron todos los campos de los 36 resúmenes de rendimiento de 2022–2026. Para el 29 de diciembre de 2026 se evaluaron las tres ventanas y no se admitió ninguna entrada. El selector registró 375 minutos de NVDA dentro de su ventana de seguimiento. No se obtuvo una muestra operada nueva.

Los siguientes conteos son un diagnóstico retrospectivo adicional de la cuarta corrida con compra +6. Se comparan los primeros avisos con la primera aparición del mejor bid conjunto entre +17 y el límite. Un aviso anterior puede coincidir con la mejor ejecución si el máximo ocurre al minuto siguiente. La columna central incluye el propio minuto de máximo.

|H1+H4|Avisos iniciales|Antes del máximo|Entre el máximo y 5 minutos después|Más tarde|
|---|---:|---:|---:|---:|
|Call|29|26|3|0|
|Put|36|32|3|1|
|Strangle|29|23|5|1|
|Total|94|81|11|2|

El pico estaba a entre uno y cinco minutos de distancia en 430 de 6.862 minutos de decisión posibles (6,27 %). Entre los 2.362 minutos que activaban H1+H4, solo 61 (2,58 %) precedían así al máximo. El máximo acababa de ocurrir o coincidía con el aviso en 151 (6,39 %), frente al 7,62 % de todos los minutos. El deterioro no localiza bien el máximo. Cada operación genera observaciones solapadas, incluidas observaciones en sombra posteriores a la venta. Estos porcentajes no son probabilidades futuras calibradas.

H3+H4 generó un primer aviso antes del límite en 18 de las 94 posiciones. Trece de esos 18 casos correspondían a strangles, tres a calls y dos a puts. Dejar correr por falta de señal explica buena parte de su diferencia frente a la política principal. [Conteos por familia](avisos.csv).

## Decisión

Mantener la espera de cinco minutos con referencia +60 como control de investigación. La política principal empeoró el neto en 6.387 USD en el tramo reciente, lo mejoró en 467 USD en 2019–2021 y lo empeoró en 524 USD en el histórico inicial. El propio control perdió en los dos tramos anteriores. No existe evidencia de que el horizonte fijo sea universalmente óptimo ni una prueba prospectiva de rentabilidad. Si se sigue explorando, la pregunta pendiente es qué distingue una pausa recuperable de la pérdida de la tesis de entrada. La política debe demostrar mejora neta contra un control de duración comparable.
