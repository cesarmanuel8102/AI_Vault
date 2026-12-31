# Matrix Specialist · NVDA | 29 de diciembre de 2026

**La información intradía ayuda a estimar el tamaño del movimiento. Especializar el entrenamiento en NVDA no demostró mejorar la dirección o la duración.** El híbrido reduce el error de magnitud de 40,06 a 37,86 pb (5,48 % relativo). Frente al generalista y al especialista, la diferencia es demasiado pequeña para declarar su superioridad.

[Backtest QC](https://www.quantconnect.com/project/41900402/bc2680dc0a27cfd7a29837abd7eff04f) · [Protocolo fijo](../PROTOCOLO.md) · [Debate previo](../COMITE.md) · [Fuentes y cobertura](FUENTES.md) · [Código LEAN](../NVDA.py) · [Modelos](../mf_signals_model.py)

## Comparación

G aprende de siete acciones incluida NVDA. S aprende solo de NVDA. H combina al 50 % las curvas y las probabilidades de G y S antes de obtener medianas. B usa únicamente la distribución histórica de NVDA a la misma hora. T es el control generalista con igual número de filas que S. Todos pronostican la misma acción y las mismas horas. Los ajustes usan ocho trimestres completos anteriores, avanzan trimestralmente y se reestiman 20 veces. Entre 10423 y 10556 ejemplos por ajuste de G y entre 1489 y 1508 de S y T. El menor rendimiento de T frente a G es compatible con una ventaja por tamaño de muestra. T también cambia la mezcla y las fechas de entrenamiento.

| grupo | modelo | n | Brier | acierto | MAE_pb | MAE_min | MAE_cond | Brier_cruce | lado_acierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| total | B | 3730 | 0.250163 | 51.74% | 40.05664 | 6.780697 | 8.722617 | 0.188781 | 49.91% |
| total | G | 3730 | 0.250256 | 51.21% | 38.023033 | 6.733244 | 8.757383 | 0.164195 | 50.39% |
| total | S | 3730 | 0.253139 | 51.80% | 38.005199 | 6.698123 | 8.783551 | 0.161979 | 50.17% |
| total | H | 3730 | 0.251167 | 51.29% | 37.861409 | 6.700536 | 8.743925 | 0.159949 | 50.54% |
| total | T | 3730 | 0.260577 | 50.72% | 38.493262 | 6.808043 | 8.961121 | 0.16803 | 49.76% |

Menor Brier significa menor error cuadrático de las probabilidades de subida a 60 minutos. Acierto usa probabilidad superior a 0,5. Hubo 1.926 subidas (51,64 %) y cinco empates. El especialista acierta 1.932 y la referencia 1.930. En 2025 y 2026 S acierta el 50,81 % y el 48,65 % respectivamente. No se demuestra habilidad para elegir call o put. MAE_pb mide el error absoluto medio del tamaño del retorno final, en puntos básicos (100 pb = 1 %). No mide el máximo recorrido. Hubo ocho retornos absolutos superiores a 400 pb y se conservaron completos al puntuar.

MAE_min incluye ceros cuando no ocurrió el evento. MAE_cond mide solo los cruces, pronosticados desde el inicio. El movimiento empieza al primer cierre a 0,5 % o más del origen y termina cuando abandona ese lado de la banda o se agota la hora. Hubo 2.675 cruces (71.72 %), con 496 aún abiertos al minuto 60 (18.54 % de los cruces). La diferencia de S frente a B equivale a 4,95 segundos de error medio, con datos de resolución de un minuto. Entre los cruces, la referencia horaria fue la mejor. No podemos inferir la duración total más allá del horizonte.

Brier_cruce mide si se alcanza la banda en cualquier dirección. H reduce ese error un 15,27 % relativo frente a B. Su lado_acierto al primer cruce fue 50,54 %. Se trata de diagnósticos secundarios. Ser capaz de anticipar actividad no establece que el recorrido cubra prima, diferencial y comisiones.

### Cuándo importa más la señal de magnitud

El híbrido mejora respecto de B cada año y en las tres franjas. El cambio medio es de 3,00 pb a las 10:15, solo 0,77 pb a las 12:15 y 2,81 pb a las 14:15. Es un diagnóstico descriptivo que no selecciona horarios. Las mejoras absolutas son pequeñas frente al error restante.

La frecuencia real del cruce es 71,72 %. El promedio pronosticado por H fue 67,15 % y por S 71,50 %. Acercarse al promedio de eventos no garantiza distinguir cada ocasión. Esta diferencia de calibración merece seguimiento prospectivo. Para investigar opciones, la prueba siguiente podría comparar la distribución prevista de movimiento con el coste ejecutable de una estructura definida a 60 minutos y las alternativas de subyacente y efectivo. El error de magnitud del cierre y la probabilidad de cruzar la banda no determinan por sí solos el valor de una opción.

## Contrastes principales

Mejora = error del rival menos error del mejor modelo numérico de los tres. Los límites son simultáneos del 95 % para 18 contrastes. 50.000 réplicas emparejadas, cada una con 60 meses elegidos con reemplazo (último diciembre parcial), semilla 291226 y máximo absoluto estandarizado. Las ventanas de entrenamiento solapadas y la elección retrospectiva de NVDA limitan la interpretación.

| error | menor | rival | mejora | inf95 | sup95 | superior_todos |
| --- | --- | --- | --- | --- | --- | --- |
| Brier | G | B | -9.3e-05 | -0.00245 | 0.002264 | Sin demostrar |
| Brier | G | S | 0.002883 | 0.000777 | 0.004989 | Sin demostrar |
| Brier | G | H | 0.000911 | -0.000108 | 0.001931 | Sin demostrar |
| MAE_pb | H | B | 2.195231 | 1.003508 | 3.386954 | Sin demostrar |
| MAE_pb | H | G | 0.161624 | -0.040847 | 0.364095 | Sin demostrar |
| MAE_pb | H | S | 0.14379 | -0.074318 | 0.361897 | Sin demostrar |
| MAE_min | S | B | 0.082574 | -0.006131 | 0.171278 | Sin demostrar |
| MAE_min | S | G | 0.035121 | -0.023883 | 0.094125 | Sin demostrar |
| MAE_min | S | H | 0.002413 | -0.027719 | 0.032545 | Sin demostrar |

[Intervalos completos](intervalos.csv) · [Resumen](resumen.csv) · [Meses](meses.csv) · [Ajustes](ajustes.csv)

## Fallo del juez después de medir

**Ningún modelo supera simultáneamente al referente y a ambos rivales en ningún objetivo.**

**Magnitud.** En 3.730 pronósticos, los tres reducen significativamente el error absoluto medio frente al referente horario, entre 2,03 y 2,20 puntos básicos. La mejora se observa cada año y en cada franja. El híbrido obtiene el menor error (37,86), sin ventaja estadística sobre sus rivales.

**Dirección.** Queda refutada la superioridad del especialista. Su Brier es significativamente peor que el del referente, el generalista y el híbrido.

**Duración incondicional.** Todos los intervalos simultáneos incluyen cero. Quedaron censurados 496 de 2.675 cruces.

El Brier del cruce es secundario. La auditoría contrasta agregados y veinte ejemplos. La revisión del código no permite verificar independientemente cada barra ni su disponibilidad temporal. La selección retrospectiva de NVDA limita la generalización.


## Estabilidad

| grupo | modelo | n | Brier | acierto | MAE_pb | MAE_min | MAE_cond | Brier_cruce | lado_acierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2022 | B | 751 | 0.248656 | 53.40% | 56.93767 | 8.51265 | 8.891147 | 0.126562 | 52.83% |
| 2022 | G | 751 | 0.247184 | 53.66% | 53.431095 | 8.531292 | 8.936139 | 0.109157 | 50.94% |
| 2022 | S | 751 | 0.250198 | 55.39% | 53.238541 | 8.414115 | 8.899855 | 0.089539 | 51.81% |
| 2022 | H | 751 | 0.247963 | 55.53% | 53.130894 | 8.454061 | 8.914369 | 0.097909 | 52.25% |
| 2022 | T | 751 | 0.257939 | 51.66% | 53.717405 | 8.731025 | 9.184325 | 0.11646 | 51.38% |
| 2023 | B | 745 | 0.250176 | 52.62% | 35.570349 | 7.193289 | 9.271536 | 0.198235 | 47.57% |
| 2023 | G | 745 | 0.248995 | 52.21% | 34.36341 | 7.230872 | 9.241573 | 0.192089 | 53.00% |
| 2023 | S | 745 | 0.250039 | 52.62% | 34.509592 | 7.189262 | 9.376404 | 0.185473 | 51.12% |
| 2023 | H | 745 | 0.249236 | 51.95% | 34.243021 | 7.189262 | 9.279026 | 0.18402 | 51.69% |
| 2023 | T | 745 | 0.253909 | 51.28% | 34.6368 | 7.241611 | 9.303371 | 0.197384 | 47.75% |
| 2024 | B | 750 | 0.249903 | 50.27% | 39.808189 | 6.602667 | 8.441392 | 0.181631 | 49.08% |
| 2024 | G | 750 | 0.253028 | 48.27% | 38.453835 | 6.612 | 8.521978 | 0.165221 | 46.89% |
| 2024 | S | 750 | 0.255007 | 51.47% | 38.501043 | 6.569333 | 8.5 | 0.164925 | 48.72% |
| 2024 | H | 750 | 0.253684 | 48.93% | 38.308309 | 6.566667 | 8.47619 | 0.161271 | 47.80% |
| 2024 | T | 750 | 0.263402 | 48.80% | 39.624896 | 6.705333 | 8.923077 | 0.16894 | 50.00% |
| 2025 | B | 744 | 0.25008 | 52.69% | 35.210278 | 5.653226 | 8.152174 | 0.21684 | 48.70% |
| 2025 | G | 744 | 0.253142 | 51.34% | 32.225387 | 5.514785 | 8.276087 | 0.165286 | 49.13% |
| 2025 | S | 744 | 0.254375 | 50.81% | 32.580084 | 5.560484 | 8.313043 | 0.180342 | 47.61% |
| 2025 | H | 744 | 0.253257 | 50.67% | 32.290096 | 5.517473 | 8.263043 | 0.169252 | 49.13% |
| 2025 | T | 744 | 0.263518 | 51.61% | 32.374799 | 5.572581 | 8.508696 | 0.164153 | 50.65% |
| 2026 | B | 740 | 0.252027 | 49.73% | 32.565645 | 5.921622 | 8.737668 | 0.221442 | 50.45% |
| 2026 | G | 740 | 0.248931 | 50.54% | 31.462643 | 5.755405 | 8.686099 | 0.189831 | 52.02% |
| 2026 | S | 740 | 0.256109 | 48.65% | 31.016535 | 5.736486 | 8.726457 | 0.190395 | 50.90% |
| 2026 | H | 740 | 0.251711 | 49.32% | 31.15627 | 5.754054 | 8.663677 | 0.187985 | 51.35% |
| 2026 | T | 740 | 0.264145 | 50.27% | 31.929945 | 5.766216 | 8.719731 | 0.193791 | 48.43% |

| grupo | modelo | n | Brier | acierto | MAE_pb | MAE_min | MAE_cond | Brier_cruce | lado_acierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10:15 | B | 1250 | 0.250462 | 49.36% | 52.165739 | 9.2824 | 10.064516 | 0.096793 | 48.03% |
| 10:15 | G | 1250 | 0.251253 | 50.64% | 49.320396 | 9.3848 | 10.147849 | 0.093901 | 49.28% |
| 10:15 | S | 1250 | 0.255153 | 52.00% | 49.31935 | 9.2688 | 10.110215 | 0.085642 | 49.82% |
| 10:15 | H | 1250 | 0.252503 | 50.88% | 49.169317 | 9.3136 | 10.103047 | 0.087774 | 49.82% |
| 10:15 | T | 1250 | 0.267639 | 51.04% | 49.959476 | 9.48 | 10.282258 | 0.097999 | 49.64% |
| 12:15 | B | 1240 | 0.249756 | 52.74% | 33.370944 | 5.804839 | 7.832518 | 0.22685 | 50.98% |
| 12:15 | G | 1240 | 0.250163 | 52.82% | 32.88202 | 5.658871 | 7.817848 | 0.197221 | 50.86% |
| 12:15 | S | 1240 | 0.253116 | 51.85% | 32.57761 | 5.679839 | 7.913203 | 0.194004 | 50.00% |
| 12:15 | H | 1240 | 0.251162 | 51.45% | 32.599582 | 5.647581 | 7.844743 | 0.191528 | 49.63% |
| 12:15 | T | 1240 | 0.257778 | 51.37% | 33.198789 | 5.756452 | 8.155257 | 0.204501 | 52.32% |
| 14:15 | B | 1240 | 0.250268 | 53.15% | 34.535582 | 5.234677 | 7.684211 | 0.243442 | 51.55% |
| 14:15 | G | 1240 | 0.249343 | 50.16% | 31.775575 | 5.134677 | 7.700405 | 0.202029 | 51.55% |
| 14:15 | S | 1240 | 0.251131 | 51.53% | 32.027392 | 5.125 | 7.746289 | 0.206906 | 50.88% |
| 14:15 | H | 1240 | 0.249826 | 51.53% | 31.724134 | 5.119355 | 7.689609 | 0.201126 | 52.63% |
| 14:15 | T | 1240 | 0.256256 | 49.76% | 32.229053 | 5.166129 | 7.860999 | 0.202155 | 47.10% |

## Reproducibilidad y límites

Enero de 2020 a diciembre de 2021 para el primer entrenamiento. Las predicciones entre enero de 2022 y el 28/12/2026 abarcan 1.251 sesiones observadas y 3.753 instantes teóricos. Se excluyeron 22 por cierre anticipado y uno por datos de SPY incompletos en la franja de las 10:15 de 2023. Sin imputación. Tres instantes diarios ET. Todos los modelos usaron los mismos 3.730 instantes. Es una prueba retrospectiva de pronóstico del subyacente, con cero órdenes. No estima rentabilidad. Este diseño no evalúa la selección entre activos ni la inclusión de noticias propias del emisor.

La primera ejecución 3c00c75a09932a23cf860d5ad23ea219 falló el 02/01/2020 antes de pronosticar por un conflicto entre la hora de cierre y una función. Se renombró el atributo, se reprodujo el fallo en prueba aislada y se conservó el intento en fallo1. El módulo matemático y protocolo coinciden en ambos recibos. Se comprobaron cinco pruebas, integridad de los 53 fragmentos del log, agregados por mes y franja, cortes temporales, cobertura y veinte muestras del primer pronóstico válido de cada trimestre. Ver [muestras](muestras.csv).

* Protocolo SHA-256 8c4ff8726725e314200defbee8c4d7f717b615ae8d76b73a34bbef1d9697c608
* LEAN main SHA-256 9d0519589fc1859e5495d12968fae69aab8f3e230b87c0da8ee38dba8bd54900
* Modelo SHA-256 18a38ebb3d154c462e3897538e36b54552cc7f7fe78883ba2b8511a70ae04778
* Archivo extraído SHA-256 9617a53927c80f7106e1af81c87b9def8e40f833e597484f7780b40b6c78ef75
* Huella abreviada de predicciones en QC p3855072499135387. El log conserva agregados y muestras. Para regenerar todos los pronósticos individuales se necesita repetir el algoritmo sobre la misma versión de datos.

Desde la carpeta padre ejecutar python -B -X utf8 auditar.py para recalcular los contrastes con el log local. python -B -X utf8 informe.py además regenera este documento con el contraste externo guardado. Para repetir las cinco pruebas usar python -B -m pytest -q -p no:cacheprovider test_ms.py. Los archivos de datos agregados provienen exclusivamente de la corrida de QC. La comparación de Massive no interviene en los ajustes.
