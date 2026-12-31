# Matrix Specialist V25 · NVDA

**Rechazada.** La decisión dinámica secuencial conserva 762 USD netos de simulación, 470 menos que V24 y 3.677 menos que esperar cinco minutos. Menor caída que ambos controles, con mucho menos capital desplegado que la espera. Sin evidencia suficiente para promover o aumentar tamaño.

[Protocolo](../PROTOCOLO.md) · [Comité inicial](../COMITE.md) · [Revisión técnica](../REVISION.md) · [Cambios previos a medición](../NOTA.md) · [Juez](../FALLO.md) · [Controles y estrés](carteras.csv) · [Resumen](resumen.csv)

## 2. Selección

4.777 ventanas ya prefiltradas. Una rechazada en 2016–18 sin resolución, excluida y sin imputación. 4.776 resueltas, 148 admitidas y 4.628 rechazadas. Cruce en 27,70 % frente a 42,16 %, pico absoluto medio de 129,91 frente a 82,03 pb. La barrera se adapta a volatilidad reciente, así que cruzar con mayor frecuencia puede reflejar una barrera menor. Tiempo medio al cruce entre quienes cruzan 38,54 y 33,03 minutos. Tiempo más allá de barrera 3,65 y 6,67 minutos sobre todas.

Retorno neto de comprar la referencia al +6 por oportunidad admitida frente a rechazada, tras comparar dentro del mismo tramo, hora, estructura y régimen y ponderar por admitidas, +36,57 USD de diferencia. Diferencia de cruces −7,24 puntos. Son asociaciones. No hay emparejamiento exacto por fecha ni por exposición. Trimestres por separado. V25 aplicado solo a rechazadas produce 773 compras y −9.302 USD, una salida tardía. El conjunto ampliado suma −8.540 USD. No relajar el filtro.

[Selector](selector.csv) · [Estratos y trimestres](seleccion.csv) · [Celdas comunes](pareados.csv)

## 1. ¿Se detecta el movimiento?

Primer cruce en valor absoluto de √2 × norma de los últimos 30 retornos logarítmicos de un minuto, barrera fijada al origen, fin +60. No es un umbral de rentabilidad. 136 admitidas con historial, 40 cruces y 96 sin cruce. Seis cortes por ventana, sin primer cruce durante los cinco primeros minutos en esta muestra puntuable. 816 lecturas, peso acumulado de 136. Las demás ventanas cuentan económicamente. Brier, menor es mejor, de 0,221972 con frecuencia a 0,214503 con V25 (−3,36 %). Por tramo solo mejora en 2022–26. AP mejora en los tres frente a frecuencia. A umbral 0,50 el detector dinámico acierta el 69,36 % ponderado, inferior a decir siempre sin cruce (70,59 %). Al origen 2 verdaderos y 5 falsos positivos, al +5 son 4 y 1. Solo detecta 4 de 40 en ese corte. El umbral descriptivo no gobierna las órdenes. Dentro del intervalo de probabilidad inferior al 20 % se previeron 3,26 eventos equivalentes y ocurrieron 7,50. La media general cercana a la frecuencia observada oculta errores de calibración.

[Detalle](prediccion.csv) · [Cortes](detector.csv) · [Calibración](calibracion.csv)

## 3. Variables propias, contexto y reloj

El modelo estima logit = intercepto + efecto del reloj estandarizado + suma de (beta + interacción × reloj) × variable estandarizada. Se actualizan las observaciones y las pendientes efectivas cada minuto, y los coeficientes se reestiman por trimestre con ocho trimestres pasados como máximo. El soporte condicional exige al menos 20 observaciones efectivas ponderadas por clase, criterio conservador. El modelo local incluye la condición de admisión compartida, por tanto no aísla NVDA de todo el contexto. Brier local 0,217161, estático 0,215568 y dinámico 0,214503. Mejora dinámica relativa contra estática del 0,49 %. En 2022–26, a +5 el avance absoluto dividido por la barrera tiene pendiente media de +0,255 y la volatilidad de 15 minutos −0,182. Al origen el avance vale cero. [Pesos](pesos.csv) resume pendientes del detector sobre ambas cohortes, sin atribución causal o monetaria.

## 4. Qué se monetiza

La probabilidad de cruce se combina con dirección condicionada y mantenimiento al final. El modelo elige la primera esperanza positiva única según pagos de cinco clases por variante, estructura y minuto. Valoración en el minuto j, compra en j+1. Espera5 compra la referencia a +6. Solo5 usa el modelo una vez en +5. Origen lo usa una vez en 0. Compras fallidas a efectivo y sin reintento. Se conserva contrato por pata y salida desde +60.

De 42 elecciones dinámicas se ejecutan 40 sin retrasos de salida. Las 26 iniciales suman +1.090. Los minutos 1 a 5 aportan −216, −237, −83, −26 y +234. En 106 ventanas sin elección, la espera suma +3.635. En compras comunes V25 aporta +208 frente a espera5. La diferencia por cobertura es −3.885. En ventanas comunes frente a V24 aporta +176 y por cobertura pierde 646. Acierto económico es porcentaje de compras cerradas en positivo. V25 pierde 4 ganadoras de V24 y consigue 6 adicionales. La comparación secuencial frente a solo5 incluye diferencias de contrato y cobertura.

[Decisiones](tiempo.csv) · [Atribución por minuto](minutos.csv)

## Controles y límites

Libros internos de LEAN con cero órdenes nativas. Ask de entrada y bid de salida con cotizaciones por minuto y filtro de tamaño, horquilla de entrada ≤10 % del medio por pata y coste con comisión de entrada ≤1.000 USD. Un dólar por pata y sentido. Estrés duplica comisión y resta media horquilla adicional de entrada y salida. No acredita fills reales, latencia ni ejecución simultánea. Tres cuentas reiniciadas en 10.000 USD. Se suman dólares sin componer y se muestra el mayor drawdown de saldos cerrados de cada tramo. Efectivo sin remuneración equivale a cero. Los escenarios de rechazadas son diagnósticos sin restricción de solvencia de la trayectoria. Fechas repetidas, sin validación prospectiva.

HIST 2016–18, ANT 2019–21, DYN 2022–28 dic 2026. 30.000 remuestreos mensuales por tramo, bandas simultáneas de desviación máxima entre modelos dentro de cada familia de comparaciones y cohorte, sin corrección global por versiones ni garantía de independencia. No se supera la puerta de estrés. Para aislar tiempo, predefinir oportunidades y contratos idénticos, conservar compra a +6 si no se anticipó y contrastar en fechas reservadas. Esta propuesta queda sin probar.

Revisión reproducible local con python -B analizar.py HIST, ANT y DYN por separado, después python -B agregar.py y python -B informe.py. El lector exige hashes, IDs y finalización. Los agregados están en carpetas por tramo. El piloto excluido conserva ID y estado en piloto/. Suite local de 28 pruebas, omitiendo el directorio duplicado del piloto. Ningún cambio en V24.

## Suma de tramos

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|142|45.77|4439.00|-322.00|12.86|2748.50|
|V24|33|51.52|1232.00|-248.00|4.00|858.00|
|frecuencia|27|59.26|1989.00|-162.00|2.66|1678.50|
|NVDA|33|51.52|1207.00|-248.00|3.42|836.50|
|estatica|34|50.00|1096.00|-248.00|3.21|713.50|
|V25|40|47.50|762.00|-248.00|3.57|300.50|
|origen|26|53.85|1090.00|-236.00|2.79|798.50|
|solo5|31|58.06|1019.00|-322.00|4.13|662.00|

## HIST · [QC 41968164 / 81b4ac8e031a0b1d8c936532b90e3348](https://www.quantconnect.com/project/41968164/81b4ac8e031a0b1d8c936532b90e3348)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|29|44.83|-22.00|-322.00|7.97|-402.00|
|V24|2|0.00|-362.00|-248.00|3.62|-392.50|
|frecuencia|0|—|0.00|0.00|0.00|0.00|
|NVDA|2|0.00|-320.00|-248.00|3.20|-350.00|
|estatica|2|0.00|-320.00|-248.00|3.20|-350.00|
|V25|3|0.00|-350.00|-248.00|3.50|-397.50|
|origen|0|—|0.00|0.00|0.00|0.00|
|solo5|3|0.00|-413.00|-322.00|4.13|-463.00|

|Detector|Brier|AP|Límite inferior simultáneo de la ventaja de V25 en Brier|
|---|---:|---:|---:|
|frecuencia|0.22670|0.26376|-0.03227|
|NVDA|0.23202|0.39855|-0.02696|
|estatica|0.22939|0.43847|-0.02958|
|V25|0.22702|0.43751|-0.03195|

## ANT · [QC 41967942 / 585e0a302ed278eb60d34f772522d769](https://www.quantconnect.com/project/41967942/585e0a302ed278eb60d34f772522d769)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|19|15.79|-1260.00|-294.00|12.86|-1629.50|
|V24|0|—|0.00|0.00|0.00|0.00|
|frecuencia|0|—|0.00|0.00|0.00|0.00|
|NVDA|1|100.00|208.00|0.00|0.00|166.00|
|estatica|2|50.00|190.00|-18.00|0.18|139.00|
|V25|5|20.00|-240.00|-236.00|2.40|-322.50|
|origen|2|50.00|-28.00|-236.00|2.31|-79.00|
|solo5|1|0.00|-139.00|-139.00|1.39|-149.00|

|Detector|Brier|AP|Límite inferior simultáneo de la ventaja de V25 en Brier|
|---|---:|---:|---:|
|frecuencia|0.24089|0.25201|-0.08282|
|NVDA|0.26431|0.28686|-0.05940|
|estatica|0.26926|0.28161|-0.05445|
|V25|0.26521|0.31141|-0.05851|

## DYN · [QC 41967084 / 31c3b1aa410a2ff49241f204fa9b5c60](https://www.quantconnect.com/project/41967084/31c3b1aa410a2ff49241f204fa9b5c60)

|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|
|---|---:|---:|---:|---:|---:|---:|
|espera5|94|52.13|5721.00|-183.00|3.58|4780.00|
|V24|31|54.84|1594.00|-234.00|4.00|1250.50|
|frecuencia|27|59.26|1989.00|-162.00|2.66|1678.50|
|NVDA|30|53.33|1319.00|-214.00|3.42|1020.50|
|estatica|30|53.33|1226.00|-214.00|3.21|924.50|
|V25|32|56.25|1352.00|-214.00|3.57|1020.50|
|origen|24|54.17|1118.00|-162.00|2.79|877.50|
|solo5|27|66.67|1571.00|-227.00|2.78|1274.00|

|Detector|Brier|AP|Límite inferior simultáneo de la ventaja de V25 en Brier|
|---|---:|---:|---:|
|frecuencia|0.21662|0.23954|-0.00288|
|NVDA|0.20303|0.32862|-0.01646|
|estatica|0.20029|0.34598|-0.01921|
|V25|0.20022|0.34252|-0.01928|
