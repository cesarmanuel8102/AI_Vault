# Yoel 0DTE · Comparación para Muse

**Actualización para Muse, 21/12/2026.** [Resultados finales de Yoel 0DTE, historial de pruebas y evidencia por operación](../yoel_0dte_20261221/README.md).

El screener añadió nueve operaciones y siete sesiones con actividad. Las nueve entradas aportaron **−878,23 USD** netos. El cambio de tamaño en las 29 entradas comunes restó otros **157,80 USD**. La diferencia de patrimonio entre carteras fue **−1.036,03 USD**.

| QuantConnect, USD 100.000 iniciales por cuenta | Seis ETF | Seis ETF + screener |
|---|---:|---:|
| Operaciones cerradas | 29 | 38 |
| Ganadoras después de comisiones | 26 | 33 |
| Días con operaciones | 21 | 28 |
| Neto tras comisiones (USD) | +11.774,77 | +10.738,74 |
| Peor operación neta (USD) | −8.233,93 | −7.763,42 |
| Drawdown máximo | 9,6 % | 12,8 % |

El control incluye DIA, GLD, IWM, QQQ, SPY y USO. Del 1 de enero de 2025 al 25 de octubre de 2026 se reconstruyeron 454 listas diarias. Cada día se tomaron los 100 subyacentes con mayor volumen medio en dólares durante las 20 sesiones previas. En el período aparecieron 238 símbolos distintos. Para admitir un nombre adicional se exigió un contrato con vencimiento ese día, cotización bilateral con tamaño, delta absoluta entre 0,55 y 0,85 y costo estimado de ida y vuelta dentro del TP. Se verificó la cotización en la apertura y al seleccionar el contrato. Las rutas originales de los seis ETF conservaron sus controles históricos. La señal horaria de Yoel, delta objetivo 0,70, TP del 10 %, control de fallo al minuto 15 y cierre intradía fueron comunes. En un mismo instante se dio prioridad al menor coste estimado. La cartera ampliada llegó a tres posiciones simultáneas, por debajo del máximo de diez.

**Qué explica la diferencia.** En las nueve entradas adicionales, las siete ganadoras sumaron +7.915,37 USD netos. TQQQ perdió 4.437,60 USD y AMZN perdió 4.356,00 USD. La peor operación de ambas carteras fue la call 658 de SPY del 17 de septiembre de 2025. En los dos casos se compró y vendió al mismo precio simulado; el tamaño fue de 35 contratos en el control y 33 en la cartera ampliada. El periodo ya se había explorado y el grupo adicional tiene solo nueve observaciones. Estos resultados miden la simulación histórica con los fills de LEAN.

## Evidencia y reproducción

- [Control en QuantConnect](https://www.quantconnect.com/project/41352862/b053a74005689a4e8b52575382d782eb), [clasificación diaria](https://www.quantconnect.com/project/41354905/194ee3e84936aaf0d8e0fca8883eeb29) y [cartera dinámica](https://www.quantconnect.com/project/41355046/b340551ae49b87a40a069daf83f300ff).
- [Comparación](comparacion.csv), [operaciones y comisiones](operaciones.csv) y [parámetros, IDs y estadísticas de QC](corridas_qc.json). Las horas del CSV son UTC. Cada fila representa una operación cerrada en una cuenta simulada. Las filas comunes aparecen una vez por cuenta y se emparejan por contrato y hora de entrada. El neto por operación es el P&L de los fills menos las comisiones.
- Para verificar sin acceder a QC, ejecutar `python verificar.py` desde esta carpeta. El script reconstruye los dos patrimonios, verifica vencimientos y cierres intradía, y concilia la diferencia de resultados.
- [Fuentes de las instantáneas de LEAN](lean/). Para repetir en QC, crear proyectos Python separados con los archivos de cada subcarpeta y aplicar el `parameterSet` de cada brazo. Ejecutar primero `ranking`; escribe las listas diarias en el Object Store de la organización bajo `<projectId>/liquid100.json`. Si se crea un proyecto nuevo, sustituir en `dinamico/main.py` el prefijo original `41354905` por el ID de ese proyecto de ranking. El control se puede ejecutar independientemente. Se requiere acceso en QC a los datos históricos usados.
