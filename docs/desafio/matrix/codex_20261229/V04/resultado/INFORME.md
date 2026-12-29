# Matrix V4 · 28 de diciembre de 2026

**Resultado.** TRES reproduce +600 USD sobre AMP y eleva el neto a +1.070 USD. No mejora el pronóstico del modelo. Cambia cuándo se permite operar la alternativa mejor clasificada. Las tres modificaciones de aprendizaje pierden frente a AMP. El resultado de TRES es exploratorio. El umbral se había identificado en estas mismas fechas.

## Simulación de órdenes en QuantConnect LEAN

Del 2 de enero de 2024 al 24 de diciembre de 2026. USD 10.000 iniciales por cartera. 749 sesiones, efectivo al 0 %, un contrato por compra y una entrada al día. Las 55 posiciones heredadas de AMP incluyen 27 ganadoras y 28 perdedoras. Las dos columnas de altas incluyen todo el periodo. Las dos columnas siguientes restringen esas operaciones a las 536 candidatas compartidas del diagnóstico anterior.

| Caso | Cierres | Altas + | Altas − | De 202 ganadoras | De 334 perdedoras | Neto frente a efectivo | Diferencia vs REF | Peor operación | Neto estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [REF original](https://www.quantconnect.com/project/41818891/eb1d2e9c807632065c8b8376dd302ef8) | 55 | 0 | 0 | 0 | 0 | +470 | 0 | −194 | +205 |
| [PRO recalibrar probabilidad](https://www.quantconnect.com/project/41822044/eee3f642a607b2ee6a93274ac2ba3f0e) | 70 | 7 | 8 | 7 | 8 | +324 | −146 | −204 | −44 |
| [PAG actualizar pagos](https://www.quantconnect.com/project/41822509/0c52ec139b8f3f51561f9586e6dece22) | 63 | 3 | 5 | 3 | 5 | +135 | −335 | −204 | −189,50 |
| [DOS ambas](https://www.quantconnect.com/project/41822943/5760145e110141abe0fc7ae15e280905) | 99 | 17 | 27 | 17 | 27 | −421 | −891 | −283 | −983,50 |
| [TRES amplitud](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) | 163 | 44 | 64 | 43 | 57 | +1.070 | +600 | −204 | +301,50 |

Las 202 ganadoras se distribuyeron en 137 días. TRES recuperó 43 de 202 (21,3 %) y añadió 57 de las 334 pérdidas. Esas cien compras dejaron +936 USD. Fuera del subconjunto común hubo una ganadora y siete perdedoras que restaron 336 USD. Las 55 de referencia pertenecen a jornadas distintas. No confundir pronóstico positivo, propuesta y ejecución.

## Por qué cambia el resultado

Se conservaron los 2.217 registros activo-día, 706 representantes admisibles a las 10:31 ET y 582 al revalidar. La recalibración usa solo trimestres anteriores de la ampliación, con peso previo equivalente a 20 sesiones. En REF, PRO, PAG y DOS se mantiene la exigencia original de superar el colchón adicional de coste. La corrección afecta solo a las candidatas adicionales.

- En los 536 casos comunes la probabilidad media de alcanzar el desplazamiento H3 pasó del 3,82 % al 14,42 % frente al 15,67 % observado. El error Brier de H3 mejoró de 0,1452 a 0,1322. H3 es alcanzar un movimiento favorable normalizado antes de la salida temporal. 84 alcanzaron H3 y las 84 ganaron. Otras 118 ganaron sin alcanzarlo. H3 no se conoce cuando se toma la decisión.
- REF, PRO, PAG y DOS pronosticaron beneficio en 3, 30, 16 y 75 casos, respectivamente. Ordenaron bien los pares ganadora/perdedora en el 48,25 %, 48,05 %, 47,65 % y 50,96 % de las comparaciones ponderadas por sesión. Mejorar la frecuencia media no resolvió qué opción comprar.
- TRES usa el mayor pronóstico original aun si es negativo cuando hay tres o más representantes físicos en la primera revisión. Se revalida a las 10:32 sin sustitución. La amplitud mide disponibilidad de contratos en este universo. No exige que los tres subyacentes vayan en la misma dirección. Hubo 140 propuestas y 108 cierres nuevos. El mismo ranking sin filtro de amplitud, [ORD anterior](https://www.quantconnect.com/project/41812397/9052d8c0e0f5c77653ddcf4413b79878), agregó 208 operaciones por −1.037 USD. Se verificó que TRES replicó exactamente el subconjunto previsto de ORD, evitando 100 entradas por −1.637 USD. Frente a AMP cambian a la vez el filtro de amplitud y la admisión de pronósticos negativos.

## Beneficio y fragilidad

Las 44 nuevas ganadoras de TRES dejaron +3.105 USD y las 64 pérdidas −2.505 USD. Ganancia media 70,57 USD y pérdida media 39,14. A punto medio el conjunto aportó +1.103,50, menos 287,50 de horquillas y 216 de comisiones. El estrés añade media horquilla y otro dólar por extremo, dejando +96,50 incrementales. Peor alta AVGO 13/12/2024. Caída máxima entre saldos de cierre de TRES 582 USD frente a 884 en REF, sin medir mínimos intradía.

Las altas de TRES aportaron −535 en 2024, +595 en 2025 y +540 en 2026 parcial. NVDA aportó +1.239, sin ella quedan −639 adicionales sin reemplazarla. Intervalo descriptivo del 95 % del incremento por 10.000 remuestreos emparejados de meses de −1.043 a +2.483 USD. El del total de TRES frente a efectivo va de −1.113 a +3.304. Los intervalos no corrigen la selección posterior del umbral. Faltan fechas nuevas y evidencia de transferencia.

## Ampliar capacidad · solo sombra

El código de QC registró el desenlace de la segunda elección simultánea si la primera entró, ambas eran ejecutables y cabían en el límite conjunto de prima. Se aplicaron los costes simulados por separado, sin cursar una segunda orden. El cálculo de la combinación se reconstruyó localmente.

- TRES con segunda entrada habría agregado otras 87 operaciones, 36 ganadoras y 51 perdedoras, por +704 USD. La combinación, incluidas las 55 iniciales, habría hecho 250 operaciones con +1.774 netos y +496,50 en estrés. Peor día cerrado y peor operación −204 USD. Recuperaría 77 de 202 y añadiría 104 de 334 pérdidas en el subconjunto común. De las 195 altas de toda la ventana, 80 ganadoras y 115 perdedoras.
- Incremento de las dos entradas frente a REF por año −373, +2 y +1.675 USD. Sin TSLA queda −71 USD de incremento. El intervalo descriptivo del incremento abarca de −1.765 a +4.684 USD. La segunda elección sola pierde 593 USD en 2025.
- Un segundo contrato del mismo activo en TRES tendría 84 casos medibles por +519 USD adicionales y dos casos con tamaño de salida insuficiente en la barra prevista. Se desconoce el neto completo. No imputar cierres ni comparar el parcial con una cartera realizable.
- Ninguna variante cumplió la condición de ampliación fijada antes del lote. Mantener AMP como referencia y congelar TRES para una comprobación en fechas nuevas antes de aumentar exposición.

## Verificación

[Protocolo](../PROTOCOLO.md) · [IDs QC](corridas.csv) · [Cartera](cartera.csv) · [Economía](economia.csv) · [Predicción](prediccion.csv) · [Capacidad](capacidad.csv) · [Detalle en sombra](sombra_dos_altas.csv).

Se cotejaron 900 órdenes simuladas, comisiones de un dólar por extremo, saldos, inventarios finales, datos de las cinco trazas y 55 cierres idénticos por brazo. Las barras de minuto con tamaño y cotización fresca no acreditan profundidad sostenida ni ejecución real. Las cuentas están cerradas sin órdenes inválidas ni posiciones remanentes. El desglose anual se recalculó usando el año entero y se verificó contra el total de altas. Los cálculos son retrospectivos y no se operó dinero real.
