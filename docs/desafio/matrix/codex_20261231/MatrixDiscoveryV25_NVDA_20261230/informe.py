from prep import *
p=Path('resultado')
s="""# Matrix Specialist V25 · NVDA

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

"""
(p/'INFORME.md').write_text(s+read(p/'tablas.md'),encoding='utf-8')

