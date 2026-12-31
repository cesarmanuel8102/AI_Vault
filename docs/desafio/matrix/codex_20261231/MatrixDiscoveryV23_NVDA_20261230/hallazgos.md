# Matrix Discovery V23 · NVDA

[Resumen CSV](resumen.csv) · [Carteras](libros.csv) · [Error y acierto](pronostico.csv) · [Referencia aleatoria](azar.csv) · [Debate y juez](../FALLO.md)

**Decisión. No sustituir las referencias existentes.** En 148 ventanas admitidas con 367 alternativas contando las originales, E3 pierde 1.315 USD y bajo estrés pierde 1.977. La pérdida adicional frente a espera5 es de 5.754 USD. En las operaciones comunes pierde 2.277 USD frente a ese control y la distinta cobertura resta 3.477. Se conservaron todas las ventanas, incluidas las que no compraron. Una candidata amplia antigua sin cierre se excluyó del entrenamiento y no pertenecía a las admitidas.

## Resultados acumulados descriptivos

|Política|Cierres|Acierto %|Neto USD|Peor USD|Mayor DD de un tramo %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|Espera 5 min|142|45,77|4.439|−322|12,86|2.748,50|
|V13-A|132|43,94|3.969|−344|11,64|2.477|
|V22|135|40,00|1.285|−322|11,03|−232,50|
|Regresión directa|80|37,50|783|−344|8,88|−117|
|E2 vecinos|70|48,57|124|−344|6,08|−558,50|
|E3 corregida|69|34,78|−1.315|−344|8,30|−1.977|
|Congelada por año|61|40,98|−217|−344|7,38|−774|
|Efectivo sin intereses|0|—|0|0|0|0|

Cada tramo arranca en 10.000 USD. Se suman dólares, sin componer retornos. El acierto acumulado divide todas las ganadoras por todos los cierres. El DD es la peor caída entre saldos cerrados dentro de un periodo, no el drawdown de una cuenta continua. Las filas de acierto predictivo por periodo evalúan todas las reglas con pronóstico, incluidas las descartadas. Las de acierto de cartera se limitan a las compras cerradas.

## Los cuatro experimentos

1. **E1.** Conocer el desenlace permite elegir 13.747 USD en la malla y 21.238 USD con el minuto de salida perfecto entre los observados. El efectivo elimina retrospectivamente las pérdidas. Son máximos condicionados al menú. En 2022–2026 el primero dio 11.046 USD frente a 7.888 de media aleatorizada. Ese contraste no se repite en 2019–2021 ni en 2016–2018, ni en 2026 aislado (p = 0,199). No se interpreta como probabilidad de éxito futuro.
2. **E2.** El error cuadrático de estimar las ventajas por vecinos mejoró frente al ajuste lineal directo en los tres periodos. En 2022–2026 acertó el signo del neto de las reglas un 58,04 % y el 49,09 % de sus operaciones cerró con beneficio. La ventaja económica no sobrevivió al estrés.
3. **E3.** Las correcciones aumentaron el error cuadrático frente a E2 un 3,76 % en el periodo reciente, 0,91 % en el intermedio y 11,36 % en el antiguo. El bloque completo restó 1.439 USD netos frente a E2. No se identifica el efecto particular de cada descriptor. En 2022–2026 hubo 94 ventanas, 55 intentos de compra y 54 compras. Los 40 casos en efectivo explican 3.987 USD de la desventaja reciente y las 54 compras compartidas otros 1.752 USD.
4. **E4.** En 2018, 2021 y 2026, el modelo de actualización trimestral dio respectivamente −567, −525 y −17 USD, frente a −262, −627 y +703 USD al congelar el descubrimiento al iniciar cada año. La actualización ganó solo en 2021. Ninguna política nueva demostró robustez prospectiva.

## Integridad

Tres corridas completadas y verificadas frente a los tres controles heredados. Los hashes de los módulos de V22 coinciden con los originales. La [primera corrida interrumpida](https://www.quantconnect.com/project/41963782/e3b06e7e730f7ec3d86186f7335ce1e2) detectó que el cálculo del techo libre omitía recuperaciones tras el primer retroceso. Se conservó en fallo01 y se añadió una regresión que exige incluir esas recuperaciones. El cambio amplía únicamente el diagnóstico hasta el cierre valorable +60. Se preservó el protocolo. Resultados internos de LEAN, sin órdenes nativas ni actividad del broker.
