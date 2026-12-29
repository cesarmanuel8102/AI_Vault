# Matrix V6 · ¿se puede salvar una mala entrada cambiando el strike?

**29 de diciembre de 2026 · Dictamen del comité y el juez.** Descartar este selector dinámico y el veto por beneficio pronosticado. Mantener V4 como control de investigación. El problema dominante fueron las direcciones adversas al salir. En ninguno de esos 65 casos otro strike admisible dejó beneficio en el mismo horizonte. Esto acota la próxima investigación, sin demostrar que esos casos se pudieran identificar al entrar.

## Prueba y resultado

[Control V4 TRES](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3) y [V6 DYN](https://www.quantconnect.com/project/41874372/222864d388b0b4015bfcea63474b04e3). Backtests LEAN con 10.000 USD por cuenta y un contrato por entrada. Del 2 de enero de 2024 al 24 de diciembre de 2026, 749 sesiones ya exploradas. Neto acumulado en USD tras cruzar ambas puntas y descontar un dólar por lado. El estrés añade otra media horquilla y otro dólar en cada extremo. Es una simulación con barras de un minuto y tarifas fijas. No prueba ejecución real ni incluye retrasos de enrutamiento.

| Variante | Operaciones | Ganadas / perdidas / cero | Neto | Frente a V4 | Peor | Neto con estrés |
|---|---:|---:|---:|---:|---:|---:|
| V4 QC nativo | 163 | 71 / 92 / 0 | +1.070 | 0 | −204 | +301,50 |
| V6 QC nativo | 155 | 68 / 87 / 0 | +277 | −793 | −312 | −643 |
| ATM fijo en sombra | 153 | 68 / 85 / 0 | +1.239 | +169 | −204 | +540 |
| ITM fijo en sombra | 100 | 47 / 52 / 1 | +494 | −576 | −312 | −278,50 |
| OTM fijo en sombra | 103 | 38 / 64 / 1 | +17 | −1.053 | −204 | −346 |
| V6 con veto tras calentamiento, sombra | 126 | 53 / 73 / 0 | −72 | −1.142 | −312 | −870,50 |
| Efectivo sin remunerar | 0 | — | 0 | −1.070 | — | 0 |

V6 terminó en 10.277 USD. V4 terminó en 11.070. La peor operación de V6 fue el put SPY 677 ITM del 03/03/2026, entrada 6,06 y salida 2,96, −312 USD. El put 670 ATM de V4 ese día perdió 128 USD. La peor de V4 fue AVGO el 13/12/2024. Al comparar 2024, 2025 y 2026 hasta el corte, V4 hizo −324, +1.003 y +391 USD. V6 hizo −627, +919 y −15. Ver [resumen](resumen.csv) y [órdenes V6](ordenes_DYN.csv).

## Diseño congelado y controles

[Protocolo](../PROTOCOLO.md) con SHA256 10e7d85c8b75ec7c5c761dd94e5aa8387c0517532e7fc0e7cf1d8a3d470ae14d registrado en DYN.id.json. Euler defendió estimar reventa menos coste. Hume exigió separar exposición, sustitución y omisión. Aristóteles exigió la atribución intrínseca y extrínseca. Copérnico juzgó con el criterio previo de superar V4 y al mejor fijo, también con estrés, incertidumbre pareada y sin concentración. V6 falla ya en el primer criterio.

Se recalcularon las 203 propuestas V4 de las 10:31 ET sin usar la etiqueta futura. V4 limita también la admisión de las 10:32. Quedaron fuera 40 propuestas en todos los brazos. Esto mide exclusivamente el reemplazo sobre señales admisibles. ATM próximo al spot de las 10:30, ITM y OTM más cercanos al 1 % dentro o fuera, 0DTE. Los tres tipos estuvieron disponibles en 75 casos al decidir y en 57 al entrar. Se aplicó revalidación sin suplente. Todas las alternativas ejecutadas tuvieron la misma hora de salida que V4. Se verificó la dirección del movimiento al salir contra V5. H3 sale en el siguiente minuto tras alcanzar un desplazamiento favorable de una volatilidad diaria por raíz de 60/390 o desde las 11:32, al primer bid válido.

Los primeros 20 cierres de V4 sirven de calentamiento. Después se actualiza una biblioteca de escenarios con cada cierre anterior de V4. Se usa el conjunto de desplazamiento firmado normalizado, duración y variación de volatilidad normal implícita. Se estima el valor futuro con modelo normal sin carry y se deducen fricción y costes. La estimación solo elige la pata. El saldo procede de ejecuciones simuladas. Las tres alternativas fijas y el veto son carteras en sombra del mismo algoritmo QC. Los saldos de V4 y DYN se reconciliaron por separado con 326 y 310 fills nativos, incluidos contrato, signo, cantidad, instante, punta, comisión y saldo. Cero órdenes inválidas o inventario residual. Las 153 entradas de ATM reproducen exactamente el subconjunto ATM de V4. Los 169 USD adicionales proceden de omitir diez ITM de V4 cuando ATM no cumplía. Muestra demasiado pequeña para generalizar esa diferencia.

## Dónde se pierde el dinero

| Grupo definido por V4 al cierre | Intrínseco | Extrínseco | Cruce + comisiones | V4 | V6 | Diferencia |
|---|---:|---:|---:|---:|---:|---:|
| 27 pérdidas con dirección favorable | +402,50 | −648,50 | −125 | −371 | −240 | +131 |
| 65 pérdidas con dirección adversa | −1.147 | −3.058 | −264 | −4.469 | −5.486 | −1.017 |
| 71 ganancias | +9.469 | −3.179,50 | −379,50 | +5.910 | +6.003 | +93 |

La variación del centro de la opción se divide en cambio del valor intrínseco y resto extrínseco. El segundo incluye tiempo, volatilidad, moneyness y ruido. Una atribución alternativa del modelo para las 27 da +410,20 por spot, −366,63 por tiempo y −289,57 por volatilidad y residuo, antes de fricción. El orden del cálculo importa. No se pueden sumar las dos atribuciones ni identificar causalmente todo el extrínseco como theta. [Atribución](atribucion.csv) y [grupos](perdidas.csv).

- **27 favorables.** Solo dos habrían ganado al centro sin fricción. Hubo más de una alternativa ejecutable en 23. Con información perfecta al cierre, apenas siete de las 27 podían terminar en verde cambiando de strike. V6 recuperó cinco, quedaron 22 pérdidas. Incluso el mejor contrato retrospectivo por operación habría sumado −171 USD entre las 27, sin opción de abstenerse.
- **65 adversas.** Hubo alternativas en 56. Cero elecciones posibles con neto positivo. El mejor strike retrospectivo reduciría el daño a −2.546 USD. V6 empeoró 1.054 USD por sustituciones y evitó 37 USD al no entrar en un caso. En 28 cambios a ITM perdió 1.222 USD adicionales. En tres cambios a OTM recuperó 168. Estas etiquetas solo existen tras salir.
- **71 ganadoras.** Conservó 63, convirtió una en pérdida y omitió siete. Las sustituciones aportaron 494 USD y las omisiones restaron 401. Ver [límite retrospectivo](techo_descriptivo.csv), que no constituye una estrategia.

V6 ejecutó 71 ATM, 68 ITM y 16 OTM. En los 76 cambios efectivos V4 ganó 849 frente a 420 USD de V6. Las ocho entradas que no revalidaron sumaban otros 364 netos para V4. Las 79 restantes fueron idénticas. En total, el cambio a precio medio fue −641,50 USD, el cruce adicional restó 167,50 y se ahorraron 16 en comisiones. Los 76 contratos sustituidos pasaron de 132,29 a 249,54 USD de prima media y de 0,47 a 0,65 de delta absoluta estimada. Normalizando linealmente a prima o delta de V4, quedaron 424,81 y 546,71 USD respectivamente en esas 76. Son diagnósticos con factores extremos hasta 115 y 20,99, sin contratos fraccionarios en QC. [Exposición](exposicion.csv) y [sustituciones](sustituciones.csv).

## Contraste adversarial

Desde el 05/07/2024, después del calentamiento, V4 ganó 1.324 USD, V6 ganó 531 y ATM 1.493. Para las 135 compras V6 posteriores a los 20 cierres iniciales, la estimación media fue +15,37 frente a +3,93 USD observados, con error absoluto medio 82,81 frente a 78,38 para pronosticar cero. Alcanzó el 45,2 % al clasificar beneficio positivo frente a no positivo. El objetivo de este selector es el neto del contrato, distinto de pronosticar la dirección del activo.

En 10.000 remuestreos de 36 meses pareados, el intervalo percentil 95 % de V6 menos V4 fue de −2.047 a +369 USD. El resultado puntual es peor y el intervalo incluye cero. Al quitar NVDA, su mejor aportación relativa, la diferencia cae a −1.013. En 10.000 permutaciones de mezcla tras los 20 cierres, el 99,09 % de las asignaciones aleatorias dentro de cada menú igualó o superó a V6. Aun restringiendo por menú, símbolo y lado, con 92 casos permutables, fue aproximadamente 99 %. Es una prueba de sensibilidad al reparto de strikes, sin interpretación de probabilidad futura. [Intervalos](intervalos.csv), [placebo](placebo.csv) y [pronósticos](prediccion.csv).

**Prioridad siguiente.** Someter a prueba prospectiva la continuidad direccional y la salida H3 por separado. Congelar un control ATM elegible y comparar qué pérdidas evita una invalidación temprana frente al coste de cortar recuperaciones, manteniendo el instante de entrada y riesgo comparable. Conservar V4 congelada. Ninguna de estas observaciones justifica aumentar contratos.

## Reproducir sin red

Con Python 3, NumPy y pandas, desde el directorio superior ejecutar en orden `python -B verificar.py`, `python -B tests.py`, `python -B estudio.py`, `python -B limite.py` y `python -B fiscal.py`. Los CSV se regeneran en resultado. DYN.py es el main de QC y mf_signals_*.py son sus módulos. ref contiene el origen V4, el control V5 y los datos para la comparación. Los archivos de órdenes corresponden a simulación. El paquete permite verificar las métricas con los registros guardados. Repetir las simulaciones en la nube requiere las fuentes de datos de QC y puede verse afectado por revisiones históricas.
