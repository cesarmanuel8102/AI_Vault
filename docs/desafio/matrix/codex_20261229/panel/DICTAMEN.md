# Matrix V15 · cuatro investigaciones independientes y contraste de interacciones

29/12/2026. Ver [fallo del juez](JUEZ.md), [prerregistro](../V15/PROTOCOLO.md), [informe original](../V15/resultado/INFORME.md) y [comparaciones emparejadas](../V15/resultado/contrastes.csv).

La referencia sigue siendo V14-E. Las cuatro revisiones vuelven a calcular los resultados de la misma corrida desde CSV. Las interpretaciones adicionales son posteriores al análisis inicial. No hay meses nuevos ni evidencia prospectiva.

## Qué ocurre al cambiar una sola decisión

- [R · régimen, Halley](R.md). El veto no cambió las operaciones originales del Scanner. Sobre QAP eliminó tres ganadoras por 317 USD en total.
- [Q · calidad, Curie](Q.md). Aplicar Q a AP evitó pérdidas por 157 USD y eliminó una ganadora de 114. Sin la mayor pérdida evitada, la diferencia cambia de +43 a −55.
- [A · anticipación, Gibbs](A.md). El aviso temprano permitió decidir antes. Comprar a las 10:36 con ese aviso en lugar de las 10:38 restó 256 USD con NVDA y 255 sin ella.
- [P · prima, Lovelace](P.md). Sobre las compras comunes, la entrada y salida juntas aportaron 33 USD con NVDA. Las operaciones omitidas costaron 203 en ganancias netas. Las esperas fijas de uno y dos minutos superaron el requisito de rebaja.

## Carteras

USD acumulados, 2024 a 24/12/2026, capital simulado de 10.000 por alternativa, un contrato 0DTE. Cada par representa con NVDA / sin NVDA directa, sin reemplazar los días omitidos. RQAP completo se ejecutó como cartera nativa de [QC V15](https://www.quantconnect.com/project/41888488/43adeb9dd5c35a16ffa8bed853ce25b4). Las otras carteras de esta comparación proceden de simulaciones paralelas de LEAN. La referencia completa concuerda con [QC V14](https://www.quantconnect.com/project/41881844/0afc402abfe24f0196c726af96c63729).

| Regla | Operaciones | Neto | Diferencia frente a V14-E | Peor operación | Neto con estrés |
|---|---|---|---|---|---|
| V14-E | 63 / 40 | 1589 / 951 | 0 / 0 | −168 / −168 | 1291 / 748 |
| R | 56 / 39 | 1202 / 791 | −387 / −160 | −168 / −168 | 933 / 593 |
| Q | 50 / 33 | 1396 / 905 | −193 / −46 | −153 / −153 | 1153 / 727,5 |
| A | 62 / 41 | 1557 / 692 | −32 / −259 | −204 / −204 | 1255,5 / 481 |
| P | 57 / 36 | 1419 / 739 | −170 / −212 | −153 / −153 | 1148 / 549,5 |
| AP | 56 / 36 | 1767 / 914 | +178 / −37 | −188 / −188 | 1490,5 / 723,5 |
| QAP | 52 / 32 | 1810 / 957 | +221 / +6 | −188 / −188 | 1549 / 782 |
| RQAP | 49 / 31 | 1493 / 797 | −96 / −154 | −188 / −188 | 1246 / 627 |
| E40 | 63 / 40 | 1626 / 983 | +37 / +32 | −153 / −153 | 1327,5 / 778 |
| A38 | 61 / 40 | 1813 / 947 | +224 / −4 | −168 / −168 | 1518,5 / 743 |

[Todas las reglas y controles](../V15/resultado/resumen.csv). Efectivo sin intereses, 0 USD. El estrés resta 2 USD extra por operación y media horquilla adicional por lado.

## Qué se pierde al estudiar las reglas aisladas

[Descomposición reproducible](interacciones.py) sobre los 36 meses, incluidos los que no tuvieron órdenes. La interacción AP se calcula como neto(AP) − neto(A) − neto(P) + neto(V14-E). Es +380 USD con NVDA y +434 sin ella. Es la diferencia frente a sumar los efectos aislados. La ganancia incremental real de la simulación frente a V14-E es +178 y −37, respectivamente. En 2026 la interacción aporta apenas +7 y +17. La prueba no identifica causalidad.

Al promediar el cambio marginal de cada regla en los 24 órdenes posibles de incorporación (valor de Shapley), R resta 285,83 USD con NVDA y 135,42 sin ella. A pasa de aportar 160 a restar 74,25. Las 24 permutaciones usan las mismas 16 carteras y no aumentan el tamaño muestral.

QAP mejora la exactitud equilibrada de la dirección de puts en 5,22 puntos porcentuales y empeora la de calls en 2,94 con NVDA. Al medir si el contrato deja beneficio neto con entrada común, el cambio es +4,10 y −0,55 puntos respectivamente. Los intervalos incluyen cero. [Tabla predictiva](../V15/resultado/prediccion.csv). El intervalo descriptivo mensual al 95 % del diferencial neto de QAP es [−270, +667] y sin NVDA [−406, +349]. Ninguna de las 15 variantes principales supera la puerta conjunta prerregistrada.

## Prioridad del juez

E40 conserva la confirmación de cinco minutos y espera hasta las 10:40 para los rescates. Reduce la peor pérdida de 168 a 153 USD, pero la caída máxima sube de 427 a 443 USD con NVDA y de 245 a 266 sin ella. Sin el mejor día diferencial, sus +37 / +32 se convierten en −123 / −128 USD. Es una propuesta de contraste prospectivo, elegida tras conocer los controles. Se conserva el criterio estadístico de V15 además de los requisitos del juez.

