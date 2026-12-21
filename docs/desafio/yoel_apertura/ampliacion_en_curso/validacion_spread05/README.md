# Yoel 0DTE sobre grandes capitalizaciones. Validación del spread y sustitución de strike

El filtro de entrada redujo las pérdidas históricas, pero la cuenta perdió dinero en cinco de los seis años de 2020 a 2025. El beneficio de 2026 dependió de nueve operaciones y desapareció al aceptar el strike alternativo en AMD.

## Resultados simulados en LEAN

| Período y variante | Entradas | Ganadoras | Neto USD | Peor operación USD | Drawdown QC |
|---|---:|---:|---:|---:|---:|
| [2020–2025 original](https://www.quantconnect.com/project/41385219/63891dfd78aa66bc978a952d59d5061a) | 263 | 95 | −99.640,19 | −5.358,25 | 99,6 % |
| [2020–2025 máximo 5 %](https://www.quantconnect.com/project/41387459/e6a886ca13b3260bb7b2b8a5edbcec4f) | 68 | 33 | −34.074,64 | −5.467,99 | 34,2 % |
| [2020–2025 con sustitución](https://www.quantconnect.com/project/41392584/49499eea04d1be8dfe42f9ed8b6d1ae1) | 70 | 35 | −33.547,06 | −5.467,99 | 34,2 % |
| [2026 original](https://www.quantconnect.com/project/41385219/340703350e7a768005a9e7aa28b9b01d) | 143 | 29 | −98.934,02 | −7.114,13 | 98,9 % |
| [2026 máximo 5 %](https://www.quantconnect.com/project/41387459/b4f2d6f8778b44f364264e1b97acd0fc) | 9 | 8 | +3.898,94 | −538,16 | 0,5 % |
| [2026 con sustitución](https://www.quantconnect.com/project/41392584/8e6060b36cf382ae781386bd73a66581) | 10 | 8 | −5.510,00 | −9.408,94 | 9,3 % |

Cada fila empieza con 100.000 USD. La primera ventana abarca 1.508 sesiones continuas, la segunda 243 hasta el 18 de diciembre de 2026. El año 2026 motivó la investigación y ya se conocían los resultados del control histórico. Los resultados son retrospectivos. El efectivo sin remuneración habría dado 0 USD en ambas ventanas.

## Reglas

El universo incluye las acciones ordinarias estadounidenses con capitalización mínima de 10.000 millones USD en cada sesión, una clase por emisor. Todas las acciones del universo pueden emitir señales. El ranking de las 09:25 queda registrado. Se conserva el primer rebote de Yoel, el uso de la media al comprar, delta objetivo absoluta 0,70, 0DTE, máximo del 10 % del efectivo disponible, TP10 y los controles de minutos 5 y 15. La cantidad se limita a la profundidad disponible al bid y al ask en las barras de un minuto. Las órdenes simuladas no reproducen una cola real.

1. El [control](../control_amplio_v2.py) elige el contrato por delta.
2. El [filtro](../spread05.py) descarta la compra cuando (ask − bid) / ask supera el 5 % en la barra vigente. Se aplicó el mismo código compilado de 2026 a la ventana histórica.
3. La [sustitución](spread05_alterno.py) se activa exclusivamente por esa horquilla excesiva. Entre los contratos ya disponibles en el mismo minuto, del mismo subyacente, lado y vencimiento, exige delta absoluta de 0,60 a 0,80, horquilla máxima del 5 %, profundidad, presupuesto y filtro económico. Prioriza cercanía a 0,70, menor horquilla relativa y mayor profundidad.

## Atribución

En 2020–2025 el filtro mejoró el neto del control en 65.565,55 USD. Las 24 salidas por tiempo aportaron −22.895,18 USD, los nueve cierres anticipados por fallo −13.822,84 USD y el vencimiento con remanente −3.693,98 USD. Las 34 salidas por objetivo aportaron +6.337,36 USD. La etiqueta de salida identifica el motivo de la orden. El neto puede ser negativo después de costes y ventas parciales.

En 34 de las 68 posiciones hubo alguna venta con horquilla superior al 5 %. Aplicando los mismos horarios y cantidades, el coste de cruzar la horquilla fue de 4.072 USD al entrar y 11.733,50 USD al salir. Aun al punto medio la pérdida teórica fue de 12.037,50 USD, antes de restar horquillas, deslizamiento adicional y comisiones. La referencia al punto medio conserva las decisiones originales y carece de garantía de ejecución.

El 14 de febrero de 2020, la cotización de SIRI pasó de 3,70/3,80 al comprar a 1,60/5,70 al comenzar la venta por tiempo. La pérdida fue de 5.467,99 USD. Las sustituciones añadieron solo PLTR (+10,98 USD) y MSTR (+516,60 USD) en la primera ventana. En 2026 el call de AMD del 13 de julio bajó el spread de entrada del 5,75 % al 2,90 % al cambiar el strike de 542,50 a 540. Se vendieron siete contratos por centavos y dos vencieron sin valor. Esa operación costó 9.408,94 USD.

## Evidencia

[IDs, parámetros y métricas](qc.json) · [Comparativo](comparacion.csv) · [Atribución anual](anual.csv) · [Resultados por salida](salidas.csv) · [Operaciones](operaciones.csv) · [Controles de las entradas](entradas.csv) · [Fills](fills.csv)

Los seis resultados tienen estado Completed. Se comprobaron fecha de expiración, precio y tamaño al entrar, ejercicio, liquidaciones y cierre de posiciones, sumas de comisiones y neto frente a QC. En el control original los tamaños disponibles se verifican mediante las comprobaciones internas del algoritmo. El registro por entrada de profundidad y spread corresponde a las variantes filtradas. Las cifras por operación conservan decimales de LEAN y pueden producir diferencias de redondeo de un centavo.
