# Dictamen de la revisión adversarial
## Revisión de implementación
Se comprobó la inversión de la prima al principio y al final, la identidad por pata, el gradiente del ajuste, la decisión con datos ya observados y la conservación de etiquetas aunque falte el bid a +75. Pasaron seis pruebas de código local. Los análisis predictivos agregados exigen cobertura común de todas las combinaciones. Una mayor exigencia de datos puede reducir esa muestra. Los libros económicos incluyen las abstenciones.
## Objeciones por especialidad
- B, valoración. La descomposición puede representar mejor lo sucedido y aun carecer de valor para predecir el siguiente tramo. AUC 0,472. Las 94 compras coinciden con V16. La pérdida de oportunidad se genera en la venta.
- C, trayectorias. Entre las 43 alertas recientes, ordenar los casos mejora ligeramente el AUC hasta 0,550, pero se confirman los 20 avisos perjudiciales. En 1.012 alertas adicionales se aprueban 1.004 y el acierto equilibrado cae al 49,97 %.
- A, contexto. La probabilidad más baja de las 43 decisiones fue 0,541. AUC 0,478 y Brier peor que el núcleo. No se observa separación transferible.
- D, estadística. Las interacciones por régimen estuvieron activas en 288 de 304 ajustes considerados en la ventana reciente. Cuatro de los ocho contrastes marginales no cambiaron ningún saldo y cuatro restaron 30 USD por la misma operación. 
## Juez
Rechazar la confirmación de V17, tanto la combinación primaria BC como las hipótesis individuales y el conjunto ABCD. El único incremento de BC frente a V16 en los tres tramos se concentra en un caso de 2020. El resultado de la espera fija sobre las 94 operaciones recientes merece comparación futura con V13-A. Su debilidad en 2019–2021 impide promoverla ahora. La puerta de validación sigue sin superarse.
