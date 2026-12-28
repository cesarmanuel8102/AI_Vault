# Matrix de Codex · expansión y precio de reventa

El panel fijó [las reglas](PROTOCOLO.md) en el [commit 8aa6d05](https://github.com/cesarmanuel8102/AI_Vault/tree/8aa6d05d79b963111ab2a1ff55313f7277389faa/docs/desafio/matrix/codex_20261227/06_expansion_valor). Los tres ensayos conservan las 63 oportunidades originales y el mismo límite de prima. Sobreviven 54 a este límite. Las hipótesis sustituyen la puntuación por régimen de V3. Al final se muestra qué ocurre al exigirla también. Fechas históricas ya estudiadas, 501 sesiones de 2022–2023. Una posición de un contrato, cuenta de 10.000 USD, efectivo sin intereses y ningún envío al broker.

## Resultados en USD

| Método | N | Ganadoras | Nuevas vs V3 | Omitidas vs V3 | Neto | Δ vs V3 | Peor | Tensión | 2022 | 2023 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|[V3](https://www.quantconnect.com/project/41772393/848c4ac970751fa85812cb925205b502)|11|7|0|0|−12,00|0,00|−97,00|−93,00|90,00|−102,00|
|Solo exposición|54|23|43|0|−487,00|−475,00|−135,00|−809,50|−581,00|94,00|
|[A · Expansión](https://www.quantconnect.com/project/41775740/da58c7c86164f00607fc9d0e40c600a2)|52|23|41|0|−405,00|−393,00|−135,00|−721,00|−581,00|176,00|
|[B · Precio relativo](https://www.quantconnect.com/project/41775993/7688369b281253288d6d75fbe0c1d158)|33|13|25|3|−424,00|−412,00|−135,00|−615,50|−282,00|−142,00|
|[A y B](https://www.quantconnect.com/project/41776253/f6c6f937505ba155b66add04ebb02a5f)|31|13|23|3|−342,00|−330,00|−135,00|−527,00|−282,00|−60,00|
|Efectivo|0|0|0|11|0,00|12,00|—|0,00|0,00|0,00|
|[H3 anterior](https://www.quantconnect.com/project/41766205/161a1136dbc80bfea6a38c1e90fcdecb)|27|13|25|9|82,00|94,00|−85,00|−36,00|−48,00|130,00|

E se reconstruye con fills de H123M. H3 es una referencia histórica con otro universo, por lo que sus diferencias de entradas se refieren solo a fechas. Las tres filas siguientes son intersecciones reconstruidas sobre el subconjunto que aceptaba V3, sin órdenes adicionales.

| Método | N | Ganadoras | Nuevas vs V3 | Omitidas vs V3 | Neto | Δ vs V3 | Peor | Tensión | 2022 | 2023 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|V3 + A|11|7|0|0|−12,00|0,00|−97,00|−93,00|90,00|−102,00|
|V3 + B|8|6|0|3|71,00|83,00|−62,00|8,50|91,00|−20,00|
|V3 + A y B|8|6|0|3|71,00|83,00|−62,00|8,50|91,00|−20,00|

## Dictamen del juez independiente

Los tres ensayos de QC fallaron. La combinación pierde 342 USD, 330 más que V3. El precio de reventa es una previsión económica a una hora y no acredita que una opción cotice por debajo de su valor teórico. Dentro de E, el error predictivo de las dos propuestas empeora los dos años, incluso donde A parece mejorar en el universo completo.

La intersección V3 con B pasa de −12 a +71 USD, con 6 ganadoras de 8, +8,50 bajo tensión y +13 sin la mejor entrada. B descartó IWM del 19/01/2022 (−1), AAPL del 05/05/2023 (+15) y META del 05/07/2023 (−97). La mejora de 83 USD frente a V3 se vuelve −14 al retirar esa última sesión de la comparación. Al exigir A también no cambia ninguna entrada. La intersección queda fuera de los tres contrastes de Holm, pierde 20 en 2023 y no alcanza el mínimo de 12. Mantenerla solo como hipótesis para fechas independientes.

El mismo subconjunto de ocho entradas deja −36 USD al horizonte fijo. La salida anticipada de IWM del 28/01/2022 cambió −64 por +52 y la de SPY del 24/01/2022 cambió +47 por +38. Por ello no se puede atribuir el saldo positivo a la valoración por sí sola.

[Comprobación aritmética sin conexión](verificacion_publica.py). Las tablas son resultados derivados. La identificación de los fills ejecutados en el simulador se verificó por separado con las órdenes nativas. La copia de repositorio incluye resultados derivados y referencias, sin el archivo privado de ejecución.

## Atribución y robustez

Tensión mantiene las mismas entradas y aplica el doble de comisión más media horquilla extra por lado. El resultado teórico a precio medio no es ejecutable por definición en este ensayo. El precio de cruce ya se ha descontado en los fills. No se cobra dos veces.

- **A · Expansión**. No pasa. A precio medio −89,00, menos 212,00 por cruce y 104,00 por comisiones. Neto a horizonte fijo de 60 minutos −900,00. Sin su mejor operación queda −558,00. Δ frente a E 82,00, intervalo de 95 % [0,00, 224,00], p ajustada por Holm 0,7490.
- **B · Precio relativo**. No pasa. A precio medio −232,50, menos 125,50 por cruce y 66,00 por comisiones. Neto a horizonte fijo de 60 minutos −623,00. Sin su mejor operación queda −535,00. Δ frente a E 63,00, intervalo de 95 % [−558,02, 638,02], p ajustada por Holm 1,0000.
- **A y B**. No pasa. A precio medio −157,00, menos 123,00 por cruce y 62,00 por comisiones. Neto a horizonte fijo de 60 minutos −541,00. Sin su mejor operación queda −453,00. Δ frente a E 145,00, intervalo de 95 % [−504,00, 751,02], p ajustada por Holm 1,0000.

La interacción mensual acumulada AB−A−B+E suma 0,00 USD. Intervalo descriptivo [0,00, 0,00]. Hay solo 24 meses. Los resultados no corrigen la selección histórica de la estrategia base.

## Diagnóstico predictivo

| Objetivo | Año | Observaciones | ECM modelo | ECM control | Reducción del error |
|---|---:|---:|---:|---:|---:|
|A|2022|2905|1,162891|1,339204|13,17 %|
|A|2023|2849|0,890587|0,968889|8,08 %|
|B|2022|3530|0,098128|0,096725|−1,45 %|
|B|2023|3678|0,129890|0,129541|−0,27 %|

Los errores se miden en todas las observaciones completas disponibles del universo, incluidas rechazadas. Varias corresponden al mismo día. En A el objetivo es desplazamiento absoluto normalizado, no dirección. La referencia constante 1 representa la mediana histórica. Con error cuadrático puede favorecer a un modelo que estime la media aunque apenas clasifique. En B se compara la razón de reventa con mantener la razón bid/ask al decidir. Una mejora aquí tampoco demostraría infravaloración teórica.

- A admite 52 de las 53 señales con exposición admisible y predictor disponible. Se excluye por falta de datos 1. Los 28 casos que luego se movieron por encima de la mediana dejaron −98,00 USD, frente a −307,00 en los otros 24. La etiqueta es retrospectiva y no decide la entrada.
- En 2022, movimiento normalizado medio de las admitidas por A 1,281 frente a — en las rechazadas observables. Para B, margen medio previsto con la mayor de las dos puntas de compra 12,20 USD y neto observado a 60 minutos −31,44 USD por entrada admitida.
- En 2023, movimiento normalizado medio de las admitidas por A 1,287 frente a 0,115 en las rechazadas observables. Para B, margen medio previsto con la mayor de las dos puntas de compra 7,75 USD y neto observado a 60 minutos −7,06 USD por entrada admitida.

### Objeción posterior del revisor de ejecución

El entrenamiento equilibra las sesiones. El error global promedia observaciones, muchas ajenas al conjunto de entradas admisibles. Como comprobación adicional, sin alterar las reglas, se repitió el diagnóstico dentro de E. La tabla de B reconstruye la razón de reventa a partir del margen pronosticado y el neto al horizonte fijo. En 15 de las 54 hubo salida anticipada, por lo que ese precio es contrafactual. B60 restringe el diagnóstico a las 39 salidas efectivas de 60 minutos y no se usa para seleccionar.

| Modelo | Año | n | Reducción del error en E |
|---|---:|---:|---:|
|A|2022|26|−3,95 %|
|B|2022|26|−28,59 %|
|B60|2022|21|−32,31 %|
|A|2023|27|−0,09 %|
|B|2023|28|−4,01 %|
|B60|2023|18|−22,84 %|

## Integridad

Las tres corridas nativas se cotejaron por fecha, contrato, cantidad, precios, comisiones, minuto de salida y saldo. Sin selección de reemplazo. Los registros de decisión y los errores de predicción son iguales entre corridas. La peor pérdida es individual. Una raya indica ausencia de observaciones. Los informes de QC pueden requerir acceso del propietario.

- EXP · 104 órdenes, saldo 9595 USD, residuo 0, SHA-256 del algoritmo 21e5e320176166cfa5d2b597b544432fc47be1fec67f7f1d771e38045b691fed.
- VAL · 66 órdenes, saldo 9576 USD, residuo 0, SHA-256 del algoritmo 4d7fd70479ffca4fc34629c0d1f5635e2e4539091bcec6509235b2e7920825c3.
- BOTH · 62 órdenes, saldo 9658 USD, residuo 0, SHA-256 del algoritmo e8fc8b8c545399f6435d23cf4083b67d72eddc251fb07d9c3fda1d8bc2e8b29f.

[Decisiones y resultados](sesiones.csv) · [Economía](economia.csv) · [Errores](errores.csv) · [Contrastes](contrastes.csv) · [Serie mensual](mensual.csv).
