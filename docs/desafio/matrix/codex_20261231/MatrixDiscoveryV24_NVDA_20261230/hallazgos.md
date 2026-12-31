# NVDA Matrix Discovery V24 · Resultado de los cuatro experimentos

**No adoptar V24.** El especialista deja 1.232 USD frente a 1.271 del modelo de frecuencias y 4.439 de la espera de cinco minutos. Se reproducen los controles históricos y se conserva V23. Las muestras se reutilizaron. Los USD son netos simulados de carteras internas en LEAN, sin órdenes nativas.

[Comité final](../FALLO.md) · [Resumen](resumen.csv) · [Diagnóstico de cruces](diagnostico.csv) · [Contribución de grupos](ablacion.csv) · [Comparaciones pareadas](pares.csv) · [Carteras](carteras.csv) · [Predicción](prediccion.csv) · [Trayectorias](trayectoria.csv)

## Lectura conjunta

Los tres tramos suman 148 ventanas admitidas, 367 alternativas contando los contratos originales y 136 pronósticos con historial. El efectivo por falta de historial o por decisión se conserva en el resultado. Cada tramo comienza en 10.000 USD. Se suman resultados monetarios sin componer. DD es la mayor caída de saldos cerrados dentro de un tramo. No hay ajuste por exposición equivalente.

|Cartera|Cierres|Acierto %|Neto|Peor|Mayor DD %|Estrés|
|---|---:|---:|---:|---:|---:|---:|
|Espera cinco minutos|142|45,77|4.439|−322|12,86|2.748,50|
|V13-A|132|43,94|3.969|−344|11,64|2.477|
|V22|135|40,00|1.285|−322|11,03|−232,50|
|V23 E2|70|48,57|124|−344|6,08|−558,50|
|V23 E3|69|34,78|−1.315|−344|8,30|−1.977|
|Frecuencia histórica|34|50,00|1.271|−248|4,34|889|
|Todos los grupos|33|48,48|675|−248|4,34|307|
|Mínimo|34|50,00|1.150|−248|4,34|766|
|V24 especialista|33|51,52|1.232|−248|4,00|858|
|Efectivo|0|—|0|—|0|0|
|Clase futura conocida, imposible en vivo|26|88,46|6.361|−46|0,55|5.871,50|

## Qué se consiguió y qué falló

1. **Trayectorias.** Las 136 pronosticadas incluyen 96 casos de rango y 40 cruces. V24 eligió rango como clase más probable en todas. El 70,59 % de acierto idéntico a la regla trivial se reduce a 20 % al dar el mismo peso a cada una de las cinco clases agrupadas. Incluso en las 4.359 predicciones de la población amplia se obtuvo siempre rango. Ello no implica que la probabilidad combinada de las otras cuatro clases fuera siempre inferior a 50 %. La regla de compra utiliza todo el vector. En el tramo reciente hubo 25 cruces entre las 92 admitidas con pronóstico. Los cinco casos de alza sostenida tocaron la barrera al minuto 33 de mediana y las nueve bajas sostenidas al 28. Son descripciones de muestras pequeñas. Sigue sin haber pronóstico independiente del pico, la duración ni de una causa económica.
2. **Relaciones.** El error de probabilidad Brier ponderado por ventana fue 0,51173 en el prior, 0,49947 con todos los grupos y 0,52109 en el especialista. Menor es mejor. El modelo global redujo el error un 2,40 % frente al prior pero dejó 596 USD menos. El especialista empeoró un 1,83 %. Ninguna banda corregida avala su superioridad. Los datos de NVDA mejoraron individualmente frente al prior y al agregarlos al resto en los tres tramos admitidos. La aportación al agregarlos al final fue de 0,01651, 0,02516 y 0,00539 en orden reciente a antiguo. Esto no prueba rentabilidad de una cartera solo NVDA. El grupo contiene dos retornos redundantes que reciben así más peso. Esa duplicación se conservó para no cambiar el modelo tras medir.
3. **Selección mínima.** La máscara utilizada fue vacía 114 veces y completa 22. La máscara completa también es la referencia de arranque. No se probó que el conjunto vacío sea óptimo. El criterio aprendía en una población con aproximadamente 58,5 % de rango frente al 70,6 % en admitidas. Esta diferencia sugiere comprobar el efecto del selector. No identifica por sí sola una causa.
4. **Especialistas.** V24 supera al global en 557 USD y al mínimo en 82, pero cede 39 respecto al prior. Solo compró 33 de las 148 ventanas, 31 en el tramo reciente. Frente a la espera se perdieron 389 USD en posiciones comunes y 2.818 en la diferencia de cobertura, el 87,9 % del déficit. En 2022–26 V24 dio 1.594 USD y sin su mejor día quedaron 816. En 2019–21 estuvo en efectivo y en 2016–18 perdió 362 en dos cierres. Limitar las operaciones reduce exposición. No prueba superioridad a igual riesgo.

## Contrafactual decisivo

Conocer de antemano la categoría correcta, pero usar exclusivamente pagos estimados con datos anteriores, produce 6.361 USD. Esto incluye 716 USD en 2019–21 y 466 en 2016–18, dos compras en cada caso. En 2022–26 produjo 5.179 USD frente a 5.721 de la espera, y con estrés 4.828 frente a 4.780. La representación no queda eliminada por el criterio estresado del oráculo, aunque la ventaja reciente bajo estrés fue apenas 48 USD. Ningún modelo anticipó con suficiente fiabilidad esas clases. Usar el resultado del oráculo para escoger nuevas reglas convertiría la siguiente prueba sobre estas fechas en exploración.

## Verificación

La [primera corrida reciente](https://www.quantconnect.com/project/41965389/ed93f40fc77e2366710156c3cb7322e6) se conservó en inicial/. La réplica corrigió el denominador del remuestreo y añadió descomposición de cobertura. Se verificó igualdad exacta de todos los resúmenes comparables salvo la banda modificada. Los resultados siguientes utilizan la réplica y los otros dos tramos con el mismo código de cálculo. Ver REVISION.md para las objeciones anteriores a la corrección.
