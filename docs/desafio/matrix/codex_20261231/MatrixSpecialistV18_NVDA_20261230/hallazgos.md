# Matrix Specialist V18 · NVDA
## Veredicto
**Conservar las dos referencias y descartar el cambio de salida para adopción.** En las 94 operaciones de 2022 al 28 de diciembre de 2026, esperar cinco minutos adicionales para comprar al minuto 6 y vender al minuto 60 dejó 5.721 USD netos. V13-A dejó 5.107 USD. H1+H2, contraste principal fijado de antemano, dejó 3.999 USD con la compra demorada y 3.385 con la original. La pérdida relativa fue idéntica, 1.722 USD. Ambas series comparten las mismas decisiones de venta. No constituyen dos réplicas independientes.

La mejor variante V18 por neto en el tramo reciente fue H2+H4 con la compra demorada. Dejó 4.876 USD, 845 menos que esperar hasta +60, con un drawdown de 4,52 % frente a 3,58 %. Su selección por ranking es exploratoria. El año 2024 explica 2.567 USD y los dos últimos años juntos aportaron 222 USD. Espera5 obtuvo 495 USD en los dos últimos años. El resultado reciente depende en gran medida del periodo.

[Panel interactivo](NVDA_V18.html) · [Reglas fijadas](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Dictamen](../FALLO.md) · [Reproducir](../README.md)

## Qué se midió
El universo, la admisión, los instrumentos, los strikes y los momentos de compra de las referencias se verificaron contra V17. La prueba cambia la decisión de vender y mantiene una unidad por pata. A los 29 y 44 minutos desde la señal se decide si conviene vender al minuto siguiente o dejar abierta la posición. La primera orden de venta simulada es definitiva. Si ninguna se activa, el objetivo es +60. Esta vez cada ventana se evalúa, aunque V16 hubiera guardado silencio.

Se ajustan modelos por horizonte usando como máximo ocho trimestres anteriores, con datos de ventanas admitidas y descartadas que tienen precios válidos. Se exige al menos una compra posible y ambos bids de salida exactos para las etiquetas. Cada hipótesis se añadió por separado y junto a las demás para formar las 16 combinaciones, incluido el núcleo. Se comprueban dos compras fijas y la de V16 como diagnóstico. Las etiquetas de +44 quedan en sombra si ya se vendió. Las operaciones perdidas por falta de precio de compra se informan en cada tabla CSV, sin inventar fills.

## Qué aportó cada variable en el tramo reciente
Cada contraste marginal compara dos políticas idénticas salvo por el componente indicado. Se calculan ocho por componente. Los efectos no son sumables ni independientes.

|Factor|Qué observa|Δ medio USD al añadirlo con compra +6|Rango USD|
|---|---|---:|---:|
|H1|Tres tramos consecutivos de la prima y del precio orientado de NVDA|−316,50|−582 a −131|
|H2|Ahorro y sacrificio potenciales relativos a la prima|+1.186,50|+905 a +1.353|
|H3|Desequilibrio de tamaños y volumen firmado de cinco minutos|−132,00|−322 a +52|
|H4|Entrenamiento compartido con opciones de AMD|+338,75|+171 a +545|

**H1.** Exigir la trayectoria completa y resumirla en tercios no distinguió las recuperaciones grandes. Los movimientos de los tres tramos de la prima suman el cambio acumulado que ya está en el núcleo. La redundancia también afecta la regularización. Esta prueba no agota todas las formas de representar la trayectoria.

**H2.** Sustituir la decisión binaria por una que estima magnitudes redujo el coste de vender mal frente al núcleo. No llegó a batir la salida fija. H1+H2 generó las mismas ventas que una regresión directa en las 94 operaciones. Con diseño y penalización idénticos, la diferencia de los dos ajustes lineales equivale al ajuste directo antes de aplicar pisos de cero. El algoritmo comprobó esa identidad en cada ajuste.

**H3.** La cobertura de tamaños y volumen alcanzó las 188 preguntas de cartera. Los tamaños visibles de cierre de minuto y el volumen orientado por signo del cambio de cierre no identifican por sí solos quién inició la negociación. No se probó el libro completo de órdenes.

**H4.** De 2.651 ventanas NVDA con estructura, 1.967 tuvieron una compra equivalente en AMD en al menos uno de los momentos. H4 sola redujo la peor pérdida reciente de 183 a 102 USD con compra +6 y dejó 3.551 USD. Su incremento de 319 frente al núcleo depende de una jornada de 365. Entrenar H1+H2 en NVDA y aplicarlo a AMD dio 51,06 % de acierto equilibrado en 3.478 preguntas cubiertas. El modelo propio de AMD alcanzó 52,17 %. AMD comparte el sector y solo se estudia en fechas y estructuras ligadas a NVDA. La prueba no demuestra generalización a otros sectores ni ofrece un saldo de AMD.

## Dónde se cedió el dinero
Con compra +6, las 61 ventas anticipadas de H1+H2 mejoraron 32 resultados por 842 USD, empeoraron 28 por 2.564 USD y empataron uno. Transformaron dos operaciones no ganadoras en ganadoras y sacrificaron diez ganadoras. La operación de mayor sacrificio fue una call 192,50 del 4 de mayo de 2022 con dos días a vencimiento. La venta a +30 obtuvo 118 USD, frente a 633 a +60. En una put 497,50 del 29 de diciembre de 2023 se obtuvieron 196 en lugar de 561. Incluso quitando esos dos casos, el deterioro fue de 842 USD.

|Partición|Ventas anticipadas|Importe a favor USD|Importe en contra USD|Δ neto USD|
|---|---:|---:|---:|---:|
|Minuto 30|40|550|−2.138|−1.588|
|Minuto 45|21|292|−426|−134|
|Con alerta previa de V16|33|330|−1.157|−827|
|Sin alerta de V16|28|512|−1.407|−895|

Las dos primeras filas y las dos últimas son particiones alternativas de las mismas 61 salidas. No se deben sumar entre sí. El diferencial en los casos vendidos a +30 no estima lo que ocurriría con una nueva política que esperase hasta +45, porque cambiaría el conjunto que recibe esa segunda decisión.

## Capacidad predictiva
En 184 decisiones con cobertura común, el acierto equilibrado frente a +60 fue 52,88 % en el núcleo, 51,73 % en H1, 55,48 % en H2, 55,95 % en H1+H2 y 58,03 % al combinar las cuatro. El error cuadrático de magnitud aumentó de 0,5223 en H2 a 0,5438 en H1+H2. En 4.853 preguntas de NVDA fuera de cartera el acierto equilibrado de H1+H2 bajó a 52,15 %. Las preguntas por horizonte se solapan. El acierto de venta y la proporción de operaciones rentables tienen denominadores diferentes.

Con fricción duplicada, H1+H2 con espera dejó 3.090,50 USD frente a 4.780 USD de la espera fija. El diferencial fue −1.689,50, con banda simultánea histórica al 95 % de −4.245,50 a +866,50. La amplitud impide asegurar un perjuicio estadísticamente concluyente o sostener una mejora. Se usaron 30.000 remuestreos de meses operables completos, incluidos los que carecen de operaciones. El ajuste considera las variantes de esta versión y no la totalidad de decisiones de investigación anteriores.

