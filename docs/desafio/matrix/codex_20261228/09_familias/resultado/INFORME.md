# Matrix · 2024–2026 · transferencia histórica en QC LEAN

Del 2 de enero de 2024 al 24 de diciembre de 2026. Cuentas separadas con USD 10.000 iniciales, importes acumulados en USD. Costes y ejecuciones simulados. Peor pérdida individual de una operación cerrada. El efectivo al 0 % es la referencia contable. Estudio retrospectivo sobre fechas reutilizadas.

| Método | Cerradas | Ganadas | Neto | Peor | Estrés | Sin_mejor |
| --- | --- | --- | --- | --- | --- | --- |
| VB | 16 | 7 | −522,00 | −257,00 | −641,50 | −756,00 |
| FAM | 43 | 22 | −862,00 | −312,00 | −1394,50 | −1190,00 |
| ZERO | 48 | 21 | −883,00 | −343,00 | −1328,50 | −1151,00 |
| SCAN | 148 | 62 | −2146,00 | −459,00 | −6124,50 | −2561,00 |
| CASH | 0 | 0 | 0,00 | — | 0,00 | 0,00 |

Cumplen las condiciones del [protocolo](../PROTOCOLO.md) para investigación adicional: ninguna de las tres variantes. La decisión requiere al menos 12 operaciones, beneficio al retirar la mejor, superar ambas referencias cada año con costes base y agravados y un límite inferior positivo en el remuestreo frente a ambas. No autoriza usar dinero real.

## Comparación de señales

VB aplica V3 y valoración conjuntamente en QC. FAM actualiza seis regresiones separadas por trimestre a partir de cierres anteriores, incluyendo las rechazadas. ZERO prueba solo opciones de vencimiento diario ATM o ITM. Combina la probabilidad de un desplazamiento favorable H3 con los retornos netos medios observados con y sin ese desplazamiento. SCAN mantiene todas las decisiones de ZERO y añade oportunidades en otras fechas. Los métodos se comparan por simulación y no se suman sus resultados.

La diferencia de cantidad entre carteras es nuevas menos omitidas. Las sustituciones son el mismo día con otro contrato. El intervalo del 95 % de la diferencia económica es descriptivo, con 10.000 remuestreos emparejados de 36 meses, incluido diciembre parcial.

| Método | Frente_a | Nuevas | Omitidas | Cambios | ΔN | ΔNeto | Inferior | Superior |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FAM | VB | 31 | 4 | 3 | 27 | −340,00 | −1724,00 | +977,08 |
| FAM | CASH | 43 | 0 | 0 | 43 | −862,00 | −2484,07 | +612,08 |
| ZERO | VB | 41 | 9 | 1 | 32 | −361,00 | −1841,03 | +1179,08 |
| ZERO | FAM | 25 | 20 | 11 | 5 | −21,00 | −1262,05 | +1296,05 |
| ZERO | CASH | 48 | 0 | 0 | 48 | −883,00 | −2454,00 | +721,02 |
| SCAN | VB | 141 | 9 | 1 | 132 | −1624,00 | −5038,15 | +1696,03 |
| SCAN | ZERO | 100 | 0 | 0 | 100 | −1263,00 | −4341,00 | +1454,03 |
| SCAN | CASH | 148 | 0 | 0 | 148 | −2146,00 | −5511,00 | +1096,05 |
| SCAN | FAM | 125 | 20 | 11 | 105 | −1284,00 | −4628,15 | +1875,03 |

El screener ordena alternativas por movimiento de apertura normalizado y penalizado por coste a las 10:31 ET. Considera IWM, QQQ, SPY, DIA, XLF, XLE, XLK, AAPL, MSFT, AMZN, GOOGL y META. Se amplían días, sin añadir símbolos. No se usa otra entrada si falla la revalidación de las 10:32. Se registra un solo candidato adicional por sesión, sin actualizar los modelos con el universo adicional.

* 749 sesiones. 105 señales principales y 96 superan el filtro sobre la opción original a las 10:31 y 10:32. 
* 644 fechas adicionales con candidato. 644 pasan exposición y cotización original. 100 entradas adicionales, −1263,00 neto, peor −459,00 y estrés −4796,00.
* Cierres H3 después de un avance favorable de una volatilidad diaria previa de 20 retornos multiplicada por raíz(60/390), o desde 11:32 ET. Compra al ask, venta al bid, cotizaciones del minuto y tamaño bilateral, comisión fija de USD 1 por pata y lado. Estrés sobre los mismos fills con otra comisión y media horquilla por extremo. Un contrato o estructura, o una acción, máximo una posición. No se verificó préstamo de acciones. El supuesto de ejecución no reproduce un libro de órdenes real.

## Resultados por año

| Método | Año | N | Ganadas | Neto | Peor | Estrés |
| --- | --- | --- | --- | --- | --- | --- |
| VB | 2024 | 9 | 4 | −233,00 | −167,00 | −300,50 |
| VB | 2025 | 4 | 2 | +3,00 | −257,00 | −38,50 |
| VB | 2026 | 3 | 1 | −292,00 | −182,00 | −302,50 |
| FAM | 2024 | 22 | 11 | −283,00 | −226,00 | −455,00 |
| FAM | 2025 | 9 | 4 | −321,00 | −282,00 | −474,00 |
| FAM | 2026 | 12 | 7 | −258,00 | −312,00 | −465,50 |
| ZERO | 2024 | 20 | 5 | −751,00 | −192,00 | −872,50 |
| ZERO | 2025 | 14 | 9 | −81,00 | −343,00 | −232,50 |
| ZERO | 2026 | 14 | 7 | −51,00 | −194,00 | −223,50 |
| SCAN | 2024 | 41 | 19 | −69,00 | −192,00 | −355,00 |
| SCAN | 2025 | 41 | 19 | −1066,00 | −343,00 | −2353,00 |
| SCAN | 2026 | 66 | 24 | −1011,00 | −459,00 | −3416,50 |
| CASH | 2024 | 0 | 0 | 0,00 | — | 0,00 |
| CASH | 2025 | 0 | 0 | 0,00 | — | 0,00 |
| CASH | 2026 | 0 | 0 | 0,00 | — | 0,00 |

## Dónde cambia la economía

| Método | Origen | Instrumento | N | Neto | Peor | Medio | Horquilla | Comisiones | Estrés |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| VB | P | ATM | 10 | −240,00 | −182,00 | −195,00 | +25,00 | +20,00 | −285,00 |
| VB | P | SEM | 6 | −282,00 | −257,00 | −207,50 | +62,50 | +12,00 | −356,50 |
| FAM | P | ATM | 6 | −168,00 | −182,00 | −138,50 | +17,50 | +12,00 | −197,50 |
| FAM | P | ITM | 15 | −243,00 | −312,00 | +50,00 | +263,00 | +30,00 | −536,00 |
| FAM | P | SEM | 22 | −451,00 | −257,00 | −241,00 | +166,00 | +44,00 | −661,00 |
| ZERO | P | ATM | 41 | −942,00 | −343,00 | −718,00 | +142,00 | +82,00 | −1166,00 |
| ZERO | P | ITM | 7 | +59,00 | −274,00 | +280,50 | +207,50 | +14,00 | −162,50 |
| SCAN | P | ATM | 41 | −942,00 | −343,00 | −718,00 | +142,00 | +82,00 | −1166,00 |
| SCAN | P | ITM | 7 | +59,00 | −274,00 | +280,50 | +207,50 | +14,00 | −162,50 |
| SCAN | S | ATM | 42 | −118,00 | −459,00 | +589,00 | +623,00 | +84,00 | −825,00 |
| SCAN | S | ITM | 58 | −1145,00 | −380,00 | +1681,00 | +2710,00 | +116,00 | −3971,00 |

P identifica las señales originales y S las adicionales. SUB es una acción, ATM e ITM son opciones de vencimiento diario, SEM es semanal y DEB y CRE son verticales de débito y crédito. El neto se obtiene del movimiento a punto medio menos el cruce de la horquilla y las comisiones.

## Costes de las 100 entradas añadidas

| Año | N | Medio | Horquilla_entrada | Horquilla_salida | Comisiones | Neto | Peor |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2024 | 21 | +846,50 | +54,00 | +68,50 | +42,00 | +682,00 | −69,00 |
| 2025 | 27 | +150,50 | +534,50 | +547,00 | +54,00 | −985,00 | −254,00 |
| 2026 | 52 | +1273,00 | +1031,00 | +1098,00 | +104,00 | −960,00 | −459,00 |

Los 2.270 USD de ganancia teórica al punto medio se reducen en 1.619,50 USD al comprar al ask, en 1.713,50 USD al vender al bid y en 200 USD por comisiones. El resultado es −1.263 USD. Las 58 ITM adicionales aportan −1.145 USD y las 42 ATM otros −118 USD. La horquilla media de ida y vuelta de todas las operaciones adicionales fue de 33,33 USD, con mediana de 15,25 USD. El deterioro en 2025 y 2026 requiere auditar la calidad de las cotizaciones antes de interpretarlo como comportamiento de mercado.

El 29 de abril de 2026 la call AMZN 265 tuvo puntas 2,70/6,70 al comprar y 2,13/6,30 al salir. El coste respecto al punto medio fue 408,50 USD. El movimiento de los puntos medios restó 48,50 USD y las comisiones 2 USD. Esta simulación usa puntas de barras de minuto, sin verificar que el libro real estuviera disponible al mismo instante. El punto medio es un diagnóstico contable, no un precio de ejecución demostrado. Los precios por operación están en [costes adicionales](costes_adicionales.csv).

La Matrix por familias por sí sola ya perdía 329,50 USD al punto medio, y el especialista perdía 437,50 USD. Mejorar la ejecución por sí sola no demuestra rentabilidad. La regla del screener penalizó el coste relativo al clasificar, pero no exigió que la ventaja sobreviviera a una horquilla máxima al ejecutar. Para una futura prueba se debería estudiar la calidad y persistencia de ambas puntas y la fricción esperada antes de entrar, en un periodo independiente. No se seleccionó ningún umbral después de medir.

## Calidad de la predicción del movimiento H3

Brier menor indica menor error cuadrático en la probabilidad de alcanzar el movimiento. Se compara con la frecuencia histórica de la misma familia disponible al inicio del trimestre. Cada candidato observado cuenta una vez. ATM e ITM pueden compartir día y resultado del movimiento. Se representa una sola vez el panel común y el adicional. Los resultados en sombra nunca entran en la rentabilidad.

| Origen | Año | Alternativas | Alcanzan_H3 | Brier | Modelo_frecuencia | Mejora_% |
| --- | --- | --- | --- | --- | --- | --- |
| P | 2024 | 43 | 5 | 0.134855 | 0.106246 | -26.9272 |
| P | 2025 | 39 | 19 | 0.286621 | 0.344219 | 16.732978 |
| P | 2026 | 25 | 7 | 0.206212 | 0.20902 | 1.343598 |
| S | 2024 | 301 | 49 | 0.134096 | 0.136448 | 1.724121 |
| S | 2026 | 439 | 95 | 0.186792 | 0.169976 | -9.89356 |

El resumen de SCAN en QC devolvió 64 estadísticas y omitió el Brier adicional de 2025. Se deja sin estimación. También faltan algunos contadores trimestrales, reconstruidos a partir de las etiquetas disponibles y comparados donde se publicaron. Los archivos entrenamiento_*.csv distinguen los dos orígenes. El contador de aperturas de SCAN se reconstruyó desde las órdenes de entrada, se emparejó cada una con su cierre y se contrastó con las 148 salidas reportadas. Los netos se verificaron contra el saldo de QC.

## Solapamiento

V2 ya utilizó 2024 como entrenamiento y 2025–18/12/26 como evaluación. De 749 fechas con candidato en esta prueba, 504 aparecen en la cinta de señales de V2 y 73 coinciden en fecha y símbolo, incluyendo registros posteriores a su corte. Esto no prueba que sean los mismos contratos. La ausencia de coincidencia no prueba independencia de otras investigaciones. El 21, 22 y 23 de diciembre hay también registros de ELON. El tramo posterior al 18 de diciembre es demasiado corto para validar.

| Método | Cerradas | Ganadas | Neto | Peor | Estrés | Sin_mejor |
| --- | --- | --- | --- | --- | --- | --- |
| VB | 0 | 0 | 0,00 | — | 0,00 | 0,00 |
| FAM | 0 | 0 | 0,00 | — | 0,00 | 0,00 |
| ZERO | 0 | 0 | 0,00 | — | 0,00 | 0,00 |
| SCAN | 2 | 1 | +200,00 | −33,00 | +36,00 | −33,00 |
| CASH | 0 | 0 | 0,00 | — | 0,00 | 0,00 |

## Evidencia técnica

* VB · proyecto 41782827 · [110a1bb79bdf485ba90ad80057e50355](https://www.quantconnect.com/project/41782827/110a1bb79bdf485ba90ad80057e50355)
* FAM · proyecto 41783231 · [870c3056e132234d7b4b43edc38077ce](https://www.quantconnect.com/project/41783231/870c3056e132234d7b4b43edc38077ce)
* ZERO · proyecto 41783329 · [561731fd34add251a07d2fa927bc3161](https://www.quantconnect.com/project/41783329/561731fd34add251a07d2fa927bc3161)
* SCAN · proyecto 41783419 · [fc85d8dd7570adabcce4a5247e29d1e1](https://www.quantconnect.com/project/41783419/fc85d8dd7570adabcce4a5247e29d1e1)

| Método | Sesiones | Órdenes | Saldo | Unidades_abiertas | Faltan_etiquetas | Cierres_tardíos | Sin_entrada |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VB | 749 | 32 | 9478 | 0 | 0 | 0 | 0.0 |
| FAM | 749 | 86 | 9138 | 0 | 0 | 0 | nan |
| ZERO | 749 | 96 | 9117 | 0 | 0 | 0 | nan |
| SCAN | 749 | 296 | 7854 | 0 | 0 | 0 | nan |

Cada fill se contrastó con la punta de la orden y la posición por pata. El número de etiquetas faltantes es el de alternativas sin desenlace, no operaciones abiertas. Las marcas de fallo de entrada incluyen candidatos originales sin precio, sin sustituir la señal. Los ajustes de FAM se contrastan con 2022–23 y se excluyen sus operaciones de los saldos del periodo nuevo.

[Operaciones](operaciones.csv) · [Señales](solapamiento.csv) · [Decisiones](decisiones.csv) · [Cambios](cambios.csv) · [Mensual](mensual.csv) · [IDs y hashes](corridas.csv)
