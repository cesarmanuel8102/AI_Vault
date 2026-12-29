# Matrix V9 · ¿la ampliación permite distinguir las recuperaciones?

**29/12/2026. El comité descarta esta versión sin ajustar sus parámetros.** V9 rescató 12 ganadoras de V4 que V7 liquidaba con pérdida. Para conseguirlo mantuvo 51 de las 75 posiciones cuestionadas. Retener al azar la misma cantidad por año y grupo NVDA/resto recuperaba en esperanza 12,06. La peor pérdida bajó en 51 USD frente a V4 y V8. El neto cayó 135 frente a V4 y 91 frente a V8.

## Resultado económico

Cuentas simuladas de 10.000 USD, una opción 0DTE, un contrato por entrada, desde el 02/01/2024 hasta el 24/12/2026, 749 sesiones. Son importes acumulados en USD. La peor pérdida es por operación. Una ganadora se sacrifica si V4 ganaba y la variante termina en cero o pérdida. Los rescates se cuentan respecto de las ganadoras que V7 sacrificó, 16 en total y siete fuera de NVDA. El cruce se incluye al comprar al ask y vender al bid. La comisión es un dólar por lado. El estrés suma otra media horquilla y un dólar adicional por lado.

| Universo | Método | Entradas | Ganan | Neto | Peor | Sacrificadas | Rescates frente a V7 | Neto estrés |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Todos | V4 | 163 | 71 | +1.070 | −204 | 0 | Referencia | +301,50 |
| Todos | V7 | 163 | 56 | +725 | −148 | 16 | 0 | −31 |
| Todos | V8 | 163 | 61 | +1.026 | −204 | 10 | 6 | +263,50 |
| Todos | V9 | 163 | 67 | +935 | −153 | 4 | 12 | +174,50 |
| Sin NVDA | V4 | 104 | 41 | −169 | −204 | 0 | Referencia | −707 |
| Sin NVDA | V7 | 104 | 35 | +38 | −148 | 7 | 0 | −496 |
| Sin NVDA | V8 | 104 | 37 | +243 | −204 | 4 | 3 | −296 |
| Sin NVDA | V9 | 104 | 38 | −130 | −153 | 3 | 4 | −662 |

V9 terminó con 10.935 USD o 9.870 sin NVDA. Su peor operación en ambos universos fue QQQ el 30/04/2026. La cuenta sin NVDA conserva el selector y las entradas originales de los demás activos. V9 excluye también las observaciones de NVDA al entrenar su nueva regla de salida. En el modelo completo, NVDA sumó 1.093 y el resto perdió 158. Eliminar NVDA solo del resultado daría −158. Al excluirla también del aprendizaje cambiaron tres decisiones en otros activos, por +28 netos, hasta −130. Esta comparación no reconstruye desde cero la selección histórica de entradas.

[Resumen](resumen.csv) · [Por año](anual.csv) · [Operación por operación](detalle.csv) · [Costes y latencia](estres.csv)

## Debate, diseño y cronología

[Protocolo previo](../PROTOCOLO.md), SHA256 3259d19d435b01a5b809a51dc437909ef68c378196b2e2414453f8fe8c95e447. Euler propuso estimar dólares incrementales con regresión ridge. Aristóteles exigió un solo representante revalidado por activo y día, y distancia al strike. Hume objetó que los candidatos del mismo día están correlacionados y que el universo ampliado puede comportarse de forma distinta. Copérnico fijó cinco factores, peso total uno por sesión, penalización 20 y controles antes de medir. Tras ver los resultados, el juez concluyó que la ampliación ayudó respecto al mismo modelo con poca información, pero no acreditó discriminación económica superior a V4, V8 o azar.

A las 10:47 ET, únicamente entre las posiciones que V7 cerraría, V9 estima el diferencial neto de esperar la salida H3 de V4 frente a vender al primer bid válido desde las 10:48. Predicción positiva implica mantener. De lo contrario se vende. H3 tiene prioridad si ya se activó. Se mantienen las compras de las 10:32 y toda la lógica de los demás casos. Se usaron movimientos firmados de 15 y 5 minutos normalizados por volatilidad histórica, cambio de bid frente al ask de cinco minutos antes relativo a la prima, horquilla relativa actual y distancia firmada al strike en unidades de volatilidad. Se ajustaron el promedio, la escala y los coeficientes exclusivamente con sesiones previas cerradas. Se exigieron 20 días de evidencia. La cartera principal pudo pronosticar en los 75 casos.

| Origen de las etiquetas | Casos | Días con casos | Uso |
|---|---:|---:|---|
| 2022–2023, SPY, QQQ e IWM | 562 | 290 | Calentamiento, sin órdenes |
| 2024–2026, alternativas no compradas | 250 | 174 | Observación en sombra y aprendizaje posterior |
| 2024–2026, salidas cuestionadas de V7 | 75 | 75 | Medición oficial y aprendizaje posterior |
| Total sin duplicar días | 887 | 497 | 19 símbolos |

Los días de las dos últimas filas de origen se solapan. No se entrenó con los 887 registros desde el comienzo. Antes del primer corte oficial había 292 días con datos. Las 887 observaciones son el registro acumulado al terminar. El calentamiento usó los tres ETF fijos con vencimiento disponible, el límite D más reciente conocido y los filtros de liquidez de V4. De 1.067 representantes revalidados, 562 cumplieron el corte. Entre 582 alternativas revalidadas del escaneo original se retiraron 108 que ya eran oficiales. De las 474 restantes quedaron 250 casos de corte, 157 en días con al menos tres alternativas y 93 en los demás. No se sumó su resultado al de la cuenta. No se usaron datos futuros ni se duplicó activo y día en el registro. La ampliación no aumenta los 75 casos oficiales, ni proporciona un periodo prospectivo independiente.

[Registro de aprendizaje](aprendizaje.csv) usa W para calentamiento, A y B para ambas clases de alternativas y O para la muestra oficial. H y F son netos al cierre H3 y a la salida temprana. El pronóstico de las sombras W queda vacío por diseño. El campo dias_anteriores se calcula para el periodo de evaluación de 2024 en adelante.

## Cuánto recuperó y qué cedió

- **Con NVDA.** V9 mantuvo 51 de 75. Recuperó 12 de 16, pero retuvo también 39 de 59 perdedoras. El beneficio de las recuperadas frente a V7 fue +870 USD y la diferencia en las perdedoras retenidas fue −660. Cambio neto +210 frente a V7. Esperar mejoró 27 casos, empeoró 23 y dejó uno igual. La precisión al elegir ganadoras fue 23,5 % frente a una frecuencia original de 21,3 %.
- **Comparación directa con V8.** Compartieron cuatro rescates. V9 recuperó ocho ganadoras que V8 sacrificaba, pero perdió dos que V8 conservaba, MSFT el 02/01/2026 y TSLA el 21/08/2026. Esas dos diferencias costaron 176 y 299 USD respectivamente. Frente a V4, V9 ahorró 488 en perdedoras pero cedió 623 en cuatro ganadoras. V8 ahorró 716 y cedió 760. Así V9 ganó 137 en la gestión de ganadoras y perdió 228 en la de perdedoras, para −91.
- **Sin NVDA.** Mantuvo 30 de 48, recuperó cuatro de siete y retuvo 26 de 41 perdedoras. Compartió un rescate con V8, añadió tres y cedió dos. Ganó 243 frente a V7 al recuperar ganadoras y cedió 411 en perdedoras. Quedó 168 por debajo de V7 y 373 por debajo de V8.
- **Estabilidad.** V9 hizo −54, +992 y −3 USD en 2024, 2025 y 2026 hasta el corte, respectivamente. Sin NVDA hizo −170, +438 y −398. En 2026 la diferencia frente a V8 fue −664. El conjunto de fechas se había explorado con versiones anteriores.

[Clasificación](clasificacion.csv) · [75 decisiones](casos75.csv) · [Trayectorias comparadas](contrafactual.csv). En estos dos últimos archivos H es V4, V es V7, W es V8, N es V9 y X es la regla reentrenada sin NVDA, que solo se evalúa sobre los demás símbolos.

## ¿Mejoró la predicción?

La decisión que interesa es si esperar aporta dólares a partir del corte. El resultado final desde la compra puede seguir siendo negativo aunque esperar sea mejor. El acierto del signo se mide como coincidencia entre predicción positiva o no positiva y el signo equivalente del diferencial observado.

- Sobre los 75, V9 acertó el 53,3 % frente al 46,7 % de la media histórica. El error absoluto medio de V9 fue 46,04 USD frente a 45,79 del promedio. Sin NVDA fue 49,20 frente a 48,96 en 48 casos. En la evaluación adicional de las 250 sombras, los 187 casos con pronóstico positivo perdieron en promedio 2,48 USD por esperar, y los 63 con pronóstico no positivo habrían ganado 8,21 USD por hacerlo. Estos datos son descriptivos y se solapan temporalmente con la cartera.
- Sobre los 55 casos con predicciones de ambos modelos ridge, el error absoluto bajó de 54,36 a 50,82 USD con la muestra ampliada. El promedio simple logró 50,59. El modelo sin ampliación siguió H3 en los primeros 20 casos. Su neto total fue +368 frente a +935 de V9. La ventaja de 567 tiene intervalo mensual del 95 % de +92 a +1.133. Sin NVDA la diferencia de +180 tiene intervalo de −459 a +859. Este contraste incluye el arranque y no aísla el valor de cada variable.
- El placebo conservó al azar la misma cantidad por año y NVDA/resto entre los cortes de V7. Su esperanza exacta fue +1.141,03 USD y 12,06 rescates con NVDA, +7,49 y 4,93 sin ella. De 10.000 sorteos, el 77,07 % igualó o superó el neto de V9 con NVDA, y el 71,65 % sin ella. Es un control estadístico condicionado, no una estrategia negociable.
- En 10.000 remuestreos de 36 meses pareados, la diferencia V9 menos V4 tiene intervalo del 95 % de −1.143 a +809 USD y frente a V8 de −1.228 a +992. Con retraso de una barra en las salidas, V9 dio +1.023 USD frente a +1.096 de V4 y +1.125 de V8. No cumple las condiciones de superioridad previamente fijadas.

[Errores](pronostico.csv) · [Placebo](placebo.csv) · [Intervalos](intervalos.csv)

## Evidencia de ejecución y limitaciones

Nueva corrida [V9 en QuantConnect](https://www.quantconnect.com/project/41877208/3be9b07505b49aa1099dd39e96be68ed). Referencias nativas [V4](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3), [V7](https://www.quantconnect.com/project/41876298/742ebbf9f2cdf66c1267786f59a68311) y [V8](https://www.quantconnect.com/project/41876671/4f6e1a79b5ccdf222529ce25b3f999d3). Se conciliaron los 1.304 fills simulados de las cuatro corridas, sobre las mismas compras. Sin órdenes inválidas, posiciones ni órdenes pendientes al final. Las cuentas sin NVDA y los controles de entrenamiento se reconstruyeron simultáneamente en sombra en LEAN. No son ejecuciones independientes. Se verificaron con los dos desenlaces de órdenes nativas y se contrastaron las predicciones del modelo con mínimos cuadrados aumentados, calculados localmente.

QC devolvió 64 indicadores de ejecución y omitió stale_universe en V9. No se pudo verificar ese contador directamente. Se compararon el código de selección, los recuentos disponibles, las decisiones anteriores y los contratos con V8, que sí registró cero. Coincidieron. Las barras de minuto no garantizan los precios en un mercado real. No se interactuó con el broker.

Para verificar sin red, desde la carpeta superior y con Python 3, NumPy y pandas, ejecutar `python -B verificar.py`, `python -B test9.py`, `python -B analisis.py` y `python -B control.py`. Para LEAN, V9.py es el main y los mf_signals_*.py de la raíz son sus módulos. Los archivos de referencia y recibos identifican los cuatro backtests.
